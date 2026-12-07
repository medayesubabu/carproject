from functools import wraps
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from config import Config

auth_bp = Blueprint('auth', __name__)


def login_required(f):
  @wraps(f)
  def decorated_function(*args, **kwargs):
    if 'logged_in' not in session:
      return redirect(url_for('auth.login'))
    return f(*args, **kwargs)

  return decorated_function


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
  if request.method == 'POST':
    username = request.form.get('username')
    password = request.form.get('password')

    if username == Config.USERNAME and password == Config.PASSWORD:
      session['logged_in'] = True
      return redirect(url_for('dashboard'))
    else:
      flash('Invalid username or password!', 'danger')

  return render_template('login.html')


@auth_bp.route('/logout')
def logout():
  session.clear()
  return redirect(url_for('auth.login'))
