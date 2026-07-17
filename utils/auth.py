from functools import wraps
from flask import (
    session,
    redirect,
    flash
)

def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            flash(
                'Please login first.',
                'error'
            )
            return redirect('/login')
        return function(*args, **kwargs)
    return wrapper

def admin_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            flash(
                'Please login first.',
                'error'
            )
            return redirect('/login')
        if session.get('role') != 'admin':
            flash(
                'Admin access required.',
                'error'
            )
            return redirect('/')
        return function(*args, **kwargs)
    return wrapper

def staff_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            flash(
                'Please login first.',
                'error'
            )
            return redirect('/login')
        if session.get('role') not in [
            'admin',
            'staff'
        ]:
            flash(
                'Staff access required.',
                'error'
            )
            return redirect('/')
        return function(*args, **kwargs)
    return wrapper