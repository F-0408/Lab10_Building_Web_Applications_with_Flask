from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import PasswordField, StringField, SubmitField
from wtforms.validators import Email, InputRequired, Length


class RegisterForm(FlaskForm):
    display_name = StringField('Display name', validators=[InputRequired(), Length(max=100)])
    email = StringField('Email', validators=[InputRequired(), Email(), Length(max=150)])
    password = PasswordField('Password', validators=[InputRequired(), Length(min=4)])
    submit = SubmitField('Register')


class LoginForm(FlaskForm):
    email = StringField('Email', validators=[InputRequired(), Email()])
    password = PasswordField('Password', validators=[InputRequired()])
    submit = SubmitField('Login')


class ProfileForm(FlaskForm):
    display_name = StringField('Display name', validators=[InputRequired(), Length(max=100)])
    image = FileField('Profile picture (.jpg, .jpeg, .png)',
                      validators=[FileAllowed(['jpg', 'jpeg', 'png'], 'Images only: .jpg, .jpeg or .png')])
    submit = SubmitField('Save profile')
