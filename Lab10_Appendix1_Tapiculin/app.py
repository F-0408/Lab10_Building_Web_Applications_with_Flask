"""Lab 10 Additional Exercise 1 - Role-Based Student Management System
Admins can add/delete students; viewers can only read the list.
Run: pip install -r requirements.txt ; python app.py
Demo accounts created on first run:  admin@tup.edu.ph / admin123   and   viewer@tup.edu.ph / viewer123
"""
import os
from functools import wraps

from flask import Flask, abort, flash, redirect, render_template, request, url_for
from flask_login import LoginManager, current_user, login_required, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash

from forms import LoginForm, RegisterForm, StudentForm
from models import Student, User, db

app = Flask(__name__, instance_relative_config=True)
os.makedirs(app.instance_path, exist_ok=True)
app.config['SECRET_KEY'] = 'change-me'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(app.instance_path, 'roles.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def admin_required(view):
    """Secures a route with @login_required logic plus a role check."""
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user.role != 'admin':
            flash("Permission denied: only administrators can do that.")
            return redirect(url_for('students'))
        return view(*args, **kwargs)
    return wrapped


@app.route('/')
def home():
    return redirect(url_for('students') if current_user.is_authenticated else url_for('login'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data).first():
            flash("Email already registered.")
            return redirect(url_for('register'))
        # new accounts are always 'viewer'; an admin is assigned through the database
        user = User(email=form.email.data, password=generate_password_hash(form.password.data), role='viewer')
        db.session.add(user)
        db.session.commit()
        flash("Registration successful! You were given the 'viewer' role.")
        return redirect(url_for('login'))
    return render_template('register.html', form=form)


@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and check_password_hash(user.password, form.password.data):   # credential validation
            login_user(user)
            flash(f"Logged in as {user.email} ({user.role}).")
            return redirect(url_for('students'))
        flash("Invalid email or password.")
    return render_template('login.html', form=form)


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("You have been logged out.")
    return redirect(url_for('login'))


@app.route('/students')
@login_required
def students():
    form = StudentForm() if current_user.role == 'admin' else None
    return render_template('students.html', students=Student.query.order_by(Student.full_name).all(), form=form)


@app.route('/students/add', methods=['POST'])
@admin_required
def add_student():
    form = StudentForm()
    if form.validate_on_submit():
        if Student.query.filter_by(email=form.email.data).first():
            flash("A student with that email already exists.")
        else:
            db.session.add(Student(full_name=form.full_name.data, email=form.email.data))
            db.session.commit()
            flash("Student added.")
    else:
        flash("Invalid student data.")
    return redirect(url_for('students'))


@app.route('/students/<int:student_id>/delete', methods=['POST'])
@admin_required
def delete_student(student_id):
    student = db.session.get(Student, student_id)
    if student is None:
        abort(404)
    db.session.delete(student)
    db.session.commit()
    flash("Student deleted.")
    return redirect(url_for('students'))


def seed():
    """Create tables and the demo admin/viewer accounts (roles are stored in the database)."""
    db.create_all()
    for email, pw, role in (("admin@tup.edu.ph", "admin123", "admin"), ("viewer@tup.edu.ph", "viewer123", "viewer")):
        if not User.query.filter_by(email=email).first():
            db.session.add(User(email=email, password=generate_password_hash(pw), role=role))
    if Student.query.count() == 0:
        db.session.add(Student(full_name="Fritz Jaden E. Tapiculin", email="fritz@tup.edu.ph"))
    db.session.commit()


if __name__ == '__main__':
    with app.app_context():
        seed()
    app.run(debug=True)
