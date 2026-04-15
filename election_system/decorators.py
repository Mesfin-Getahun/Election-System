from functools import wraps

from flask import abort
from flask_login import current_user


def admin_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated or getattr(current_user, "role", None) != "admin":
            abort(403)
        return view_func(*args, **kwargs)

    return wrapped


def voter_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated or getattr(current_user, "role", None) != "voter":
            abort(403)
        return view_func(*args, **kwargs)

    return wrapped
