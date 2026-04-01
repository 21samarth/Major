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
    subject_code = StringField("Subject Code", validators=[DataRequired(), Length(max=50)])
    subject_name = StringField("Subject Name", validators=[DataRequired(), Length(max=200)])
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
    subject_code = StringField("Subject Code", validators=[DataRequired(), Length(max=50)])
    subject_name = StringField("Subject Name", validators=[DataRequired(), Length(max=200)])
    status = SelectField(
        'Status',
        choices=[('Pending', 'Pending'), ('Approved', 'Approved'), ('Rejected', 'Rejected')],
        validators=[DataRequired()],
    )
    assignment_dues = StringField("Assignment / Presentation", validators=[Optional(), Length(max=120)])
    lab_dues = StringField("Lab File / Report", validators=[Optional(), Length(max=120)])
    quiz_dues = StringField("Quiz / Mini Project", validators=[Optional(), Length(max=120)])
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
    subject_code = StringField("Subject Code", validators=[DataRequired(), Length(max=50)])
    subject_name = StringField("Subject Name", validators=[DataRequired(), Length(max=200)])
    status = SelectField(
        'Status',
        choices=[('Pending', 'Pending'), ('Approved', 'Approved'), ('Rejected', 'Rejected')],
        validators=[DataRequired()],
    )
    assignment_dues = StringField("Assignment / Presentation", validators=[Optional(), Length(max=120)])
    lab_dues = StringField("Lab File / Report", validators=[Optional(), Length(max=120)])
    quiz_dues = StringField("Quiz / Mini Project", validators=[Optional(), Length(max=120)])
    github_link = StringField("GitHub Link", validators=[Optional(), Length(max=500)])
    final_description = TextAreaField("Final Description", validators=[Optional(), Length(max=2000)])
    file = FileField('File (Optional)', validators=[Optional()])
    submit = SubmitField('Create')


class PdfTemplateSettingsForm(FlaskForm):
    institution_name = StringField('Institution Name', validators=[DataRequired(), Length(max=200)])
    department_name = StringField('Department Name', validators=[DataRequired(), Length(max=200)])
    form_title = StringField('Form Title', validators=[DataRequired(), Length(max=200)])
    session_line = StringField('Session Line', validators=[DataRequired(), Length(max=120)])
    set_line = StringField('Set Line', validators=[DataRequired(), Length(max=120)])
    course_line = StringField('Course Line', validators=[DataRequired(), Length(max=120)])
    student_name_label = StringField('Student Label', validators=[DataRequired(), Length(max=80)])
    enrollment_label = StringField('Enrollment Label', validators=[DataRequired(), Length(max=80)])
    dues_heading = StringField('Dues Heading', validators=[DataRequired(), Length(max=80)])
    subject_header = StringField('Subject Column', validators=[DataRequired(), Length(max=80)])
    faculty_header = StringField('Faculty Column', validators=[DataRequired(), Length(max=80)])
    assignment_header = StringField('Assignment Column', validators=[DataRequired(), Length(max=80)])
    lab_header = StringField('Lab Column', validators=[DataRequired(), Length(max=80)])
    quiz_header = StringField('Quiz Column', validators=[DataRequired(), Length(max=80)])
    footer_label = StringField('Footer Label', validators=[DataRequired(), Length(max=120)])
    submit = SubmitField('Save Template')
