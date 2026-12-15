from functools import wraps

from flask import jsonify
from flask_jwt_extended import get_jwt, get_jwt_identity, verify_jwt_in_request

from extensions import db


def role_required(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            if get_jwt().get('role') not in roles:
                return jsonify({'error': 'forbidden'}), 403
            # Tokens stay valid until they expire, so check the account on
            # every request; otherwise blacklisting someone did nothing until
            # their refresh token ran out (7 days).
            from models import User
            user = db.session.get(User, int(get_jwt_identity()))
            if user is None or not user.is_active:
                return jsonify({'error': 'account is deactivated'}), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator
