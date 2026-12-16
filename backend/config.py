import os
import secrets

basedir = os.path.abspath(os.path.dirname(__file__))


def _secret(name):
    """Use the environment variable if set, otherwise a random key saved in instance/.

    A per-process random key broke logins as soon as more than one process
    ran (several gunicorn workers, or the web app and Celery): a token signed
    by one was rejected by the other. The saved key is shared and survives
    restarts.
    """
    if os.environ.get(name):
        return os.environ[name]
    folder = os.path.join(basedir, 'instance')
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f'.{name.lower()}')
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w') as f:
            f.write(secrets.token_hex(32))
    except FileExistsError:
        pass
    with open(path) as f:
        return f.read().strip()


class Config:
    SECRET_KEY = _secret('SECRET_KEY')
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL', f"sqlite:///{os.path.join(basedir, 'ppa.db')}")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_SECRET_KEY = _secret('JWT_SECRET_KEY')
    JWT_ACCESS_TOKEN_EXPIRES = 900
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # resume uploads; larger requests get a 413
    JWT_REFRESH_TOKEN_EXPIRES = 604800
    CELERY_BROKER_URL = os.environ.get('CELERY_BROKER_URL', 'redis://localhost:6379/0')
    CELERY_RESULT_BACKEND = os.environ.get('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0')
    REDIS_URL = os.environ.get('REDIS_URL', 'redis://localhost:6379/1')

    MAIL_SERVER = 'smtp.gmail.com'
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME', '')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD', '')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_USERNAME', 'noreply@ppa.com')
    ADMIN_EMAIL = os.environ.get('ADMIN_EMAIL', 'admin@ppa.com')
    # Placed students can't apply to more drives. Set ONE_OFFER_POLICY=false to allow it.
    ONE_OFFER_POLICY = os.environ.get('ONE_OFFER_POLICY', 'true').lower() != 'false'

    CELERYBEAT_SCHEDULE = {
        'daily-reminders': {
            'task': 'tasks.reminders.send_deadline_reminders',
            'schedule': 86400.0,
        },
        'daily-interview-reminders': {
            'task': 'tasks.reminders.send_interview_reminders',
            'schedule': 86400.0,
        },
        'monthly-report': {
            'task': 'tasks.reports.generate_monthly_report',
            'schedule': 2592000.0,
        },
    }
