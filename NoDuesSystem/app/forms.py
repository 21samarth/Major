from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField, SelectField, IntegerField
from wtforms.validators import DataRequired, Email, EqualTo, ValidationError, NumberRange, Optional
from flask_wtf.file import FileField, FileRequired
from app.models import User

class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    remember_me = BooleanField('Remember Me')
    submit = SubmitField('Sign In')

class RegistrationForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    password2 = PasswordField(
        'Repeat Password', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Register')

    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user is not None:
            raise ValidationError('Please use a different username.')

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user is not None:
            raise ValidationError('Please use a different email address.')

class NoDuesForm(FlaskForm):
    faculty = SelectField('Faculty', coerce=int, validators=[DataRequired()])
    file = FileField('File', validators=[FileRequired()])
    submit = SubmitField('Apply')


class ActionForm(FlaskForm):
    submit = SubmitField('Submit')


class AdminNoDuesEditForm(FlaskForm):
    student = SelectField('Student', coerce=int, validators=[DataRequired()])
    faculty = SelectField('Faculty', coerce=int, validators=[DataRequired()])
    status = SelectField(
        'Status',
        choices=[('Pending', 'Pending'), ('Approved', 'Approved'), ('Rejected', 'Rejected')],
        validators=[DataRequired()],
    )
    file = FileField('Replace File (Optional)', validators=[Optional()])
    submit = SubmitField('Update')


class AdminStudentForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password')
    enrollment_no = StringField('Enrollment No', validators=[DataRequired()])
    branch = StringField('Branch', validators=[DataRequired()])
    year = IntegerField('Year', validators=[DataRequired(), NumberRange(min=1, max=8)])
    submit = SubmitField('Save')


class AdminFacultyForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password')
    department = StringField('Department', validators=[DataRequired()])
    submit = SubmitField('Save')


class AdminNoDuesCreateForm(FlaskForm):
    student = SelectField('Student', coerce=int, validators=[DataRequired()])
    faculty = SelectField('Faculty', coerce=int, validators=[DataRequired()])
    status = SelectField(
        'Status',
        choices=[('Pending', 'Pending'), ('Approved', 'Approved'), ('Rejected', 'Rejected')],
        validators=[DataRequired()],
    )
    file = FileField('File (Optional)', validators=[Optional()])
    submit = SubmitField('Create')
