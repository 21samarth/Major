from flask_wtf import FlaskForm
from wtforms import BooleanField, PasswordField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional, ValidationError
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
    github_link = StringField("GitHub Link", validators=[DataRequired(), Length(max=500)])
    final_description = TextAreaField("Final Description", validators=[DataRequired(), Length(max=2000)])
    file = FileField('File', validators=[FileRequired()])
    submit = SubmitField('Apply')


class ActionForm(FlaskForm):
    submit = SubmitField('Submit')


class CommentForm(FlaskForm):
    body = TextAreaField("Comment", validators=[DataRequired(), Length(max=2000)])
    submit = SubmitField("Add Comment")


class AdminNoDuesEditForm(FlaskForm):
    student = SelectField('Student', coerce=int, validators=[DataRequired()])
    faculty = SelectField('Faculty', coerce=int, validators=[DataRequired()])
    status = SelectField(
        'Status',
        choices=[('Pending', 'Pending'), ('Approved', 'Approved'), ('Rejected', 'Rejected')],
        validators=[DataRequired()],
    )
    github_link = StringField("GitHub Link", validators=[Optional(), Length(max=500)])
    final_description = TextAreaField("Final Description", validators=[Optional(), Length(max=2000)])
    file = FileField('Replace File (Optional)', validators=[Optional()])
    submit = SubmitField('Update')


class AdminStudentForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password')
    enrollment_no = StringField('Enrollment No', validators=[DataRequired()])
    branch = StringField('Branch', validators=[DataRequired()])
    year = SelectField(
        'Year',
        choices=[(1, '1'), (2, '2'), (3, '3'), (4, '4')],
        coerce=int,
        validators=[DataRequired()],
    )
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
    github_link = StringField("GitHub Link", validators=[Optional(), Length(max=500)])
    final_description = TextAreaField("Final Description", validators=[Optional(), Length(max=2000)])
    file = FileField('File (Optional)', validators=[Optional()])
    submit = SubmitField('Create')
