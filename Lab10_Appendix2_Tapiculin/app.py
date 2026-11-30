"""Lab 10 Additional Exercise 2 - Profile Management with Image Upload (Flask + Flask-Login + SQLAlchemy)
Run: pip install -r requirements.txt ; python app.py   -> http://127.0.0.1:5000/
"""
import os

from flask import Flask, flash, redirect, render_template, url_for
from flask_login import LoginManager, current_user, login_required, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from forms import LoginForm, ProfileForm, RegisterForm
from models import User, db

app = Flask(__name__, instance_relative_config=True)
os.makedirs(app.instance_path, exist_ok=True)
UPLOAD_DIR = os.path.join(app.static_folder, 'uploads')            # /static/uploads
os.makedirs(UPLOAD_DIR, exist_ok=True)
ALLOWED_MIME = {'image/jpeg', 'image/png'}

app.config['SECRET_KEY'] = 'change-me'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(app.instance_path, 'profiles.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024                  # 2 MB

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def check_image(file_storage):
    """Validate extension, MIME type and the real file signature. Returns an error message or None."""
    name = file_storage.filename or ''
    ext = name.rsplit('.', 1)[-1].lower() if '.' in name else ''
    if ext not in ('jpg', 'jpeg', 'png'):
        return "Only .jpg, .jpeg and .png files are allowed."
    if file_storage.mimetype not in ALLOWED_MIME:
        return "Invalid file type (MIME)."
    head = file_storage.stream.read(8)
    file_storage.stream.seek(0)
    if not (head.startswith(b'\x89PNG\r\n\x1a\n') or head.startswith(b'\xff\xd8\xff')):
        return "The file content is not a real JPEG/PNG image."
    return None


@app.route('/')
def home():
    return redirect(url_for('dashboard') if current_user.is_authenticated else url_for('login'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data).first():
            flash("Email already registered.")
            return redirect(url_for('register'))
        db.session.add(User(email=form.email.data, display_name=form.display_name.data,
                            password=generate_password_hash(form.password.data)))
        db.session.commit()
        flash("Registration successful! Please log in.")
        return redirect(url_for('login'))
    return render_template('register.html', form=form)


@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            flash("Logged in successfully.")
            return redirect(url_for('dashboard'))
        flash("Invalid email or password.")
    return render_template('login.html', form=form)


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("You have been logged out.")
    return redirect(url_for('login'))


@app.route('/dashboard', methods=['GET', 'POST'])
@login_required
def dashboard():
    # The profile edited is always the logged-in user's own row (current_user.id): there is no id in the URL
    user = db.session.get(User, current_user.id)
    form = ProfileForm(display_name=user.display_name)
    if form.validate_on_submit():
        upload = form.image.data
        if upload and upload.filename:
            error = check_image(upload)
            if error:
                flash(error)
                return redirect(url_for('dashboard'))
            new_name = f"user{user.id}_{secure_filename(upload.filename)}"     # secure filename
            upload.save(os.path.join(UPLOAD_DIR, new_name))
            if user.image_filename and user.image_filename != new_name:
                old = os.path.join(UPLOAD_DIR, user.image_filename)
                if os.path.exists(old):
                    os.remove(old)
            user.image_filename = new_name
        user.display_name = form.display_name.data.strip()
        db.session.commit()
        flash("Profile updated successfully.")
        return redirect(url_for('dashboard'))
    return render_template('dashboard.html', form=form, user=user)


@app.errorhandler(413)
def too_large(e):
    flash("File too large (max 2 MB).")
    return redirect(url_for('dashboard'))


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
