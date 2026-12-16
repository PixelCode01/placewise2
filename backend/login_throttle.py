"""Limit failed logins per email and IP address.

After MAX_FAILURES wrong passwords within WINDOW_SECONDS, further attempts
for that email from that address get 429 until the window passes. Counts are
kept in Redis so every gunicorn worker sees them; without Redis (local runs,
tests) they're kept in this process.
"""
import threading
import time

from flask import current_app

MAX_FAILURES = 5
WINDOW_SECONDS = 15 * 60

_lock = threading.Lock()


def _key(email, ip):
    return f"login-fail:{email.strip().lower()}:{ip}"


def _redis():
    if current_app.config.get('TESTING'):
        return None
    try:
        from cache import get_redis
        r = get_redis()
        r.ping()
        return r
    except Exception:
        return None


def _memory():
    return current_app.extensions.setdefault('login_failures', {})


def retry_after(email, ip):
    """Seconds until this email/IP may try again, or 0 if it may try now."""
    key = _key(email, ip)
    r = _redis()
    if r is not None:
        count = int(r.get(key) or 0)
        return max(r.ttl(key), 1) if count >= MAX_FAILURES else 0
    with _lock:
        failures = [t for t in _memory().get(key, []) if t > time.time() - WINDOW_SECONDS]
        _memory()[key] = failures
        if len(failures) >= MAX_FAILURES:
            return int(failures[0] + WINDOW_SECONDS - time.time()) + 1
    return 0


def record_failure(email, ip):
    key = _key(email, ip)
    r = _redis()
    if r is not None:
        count = r.incr(key)
        if count == 1:
            r.expire(key, WINDOW_SECONDS)
        return
    with _lock:
        _memory().setdefault(key, []).append(time.time())


def clear(email, ip):
    key = _key(email, ip)
    r = _redis()
    if r is not None:
        r.delete(key)
        return
    with _lock:
        _memory().pop(key, None)
