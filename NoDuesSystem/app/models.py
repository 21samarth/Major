import os
from datetime import UTC, datetime

from app import db
from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash


PDF_TEMPLATE_DEFAULTS = {
    "institution_name": "CHAMELI DEVI GROUP OF INSTITUTIONS, INDORE",
    "department_name": "DEPARTMENT OF ENGINEERING SCIENCE & HUMANITIES",
    "form_title": "ACADEMIC NO DUES FORM",
    "session_line": "JUL-DEC 2022 SESSION",
    "set_line": "SET-A",
    "course_line": "B. TECH. (IT-E) I SEMESTER",
    "student_name_label": "Name of Students",
    "enrollment_label": "Enrollment Number",
    "dues_heading": "Current Dues",
    "subject_header": "Subject",
    "faculty_header": "Faculty Name",
    "assignment_header": "Assignment / Presentation",
    "lab_header": "Lab File / Report",
    "quiz_header": "Quiz / Mini Project",
    "footer_label": "Head of Department",
}

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), index=True, unique=True)
    email = db.Column(db.String(120), index=True, unique=True)
    password_hash = db.Column(db.String(128))
    role = db.Column(db.String(10), index=True)

    def __repr__(self):
        return '<User {}>'.format(self.username)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    user = db.relationship('User', backref=db.backref('student_profile', uselist=False), lazy=True)
    enrollment_no = db.Column(db.String(20), unique=True, nullable=False)
    branch = db.Column(db.String(50), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    nodues = db.relationship('NoDues', backref='student', lazy='dynamic')

class Faculty(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    user = db.relationship('User', backref=db.backref('faculty_profile', uselist=False), lazy=True)
    department = db.Column(db.String(50), nullable=False)
    nodues = db.relationship('NoDues', backref='faculty', lazy='dynamic')

class NoDues(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'))
    faculty_id = db.Column(db.Integer, db.ForeignKey('faculty.id'))
    status = db.Column(db.String(20), default='Pending')
    file_path = db.Column(db.String(200))
    subject_code = db.Column(db.String(50))
    subject_name = db.Column(db.String(200))
    assignment_dues = db.Column(db.String(120))
    lab_dues = db.Column(db.String(120))
    quiz_dues = db.Column(db.String(120))
    github_link = db.Column(db.String(500))
    final_description = db.Column(db.Text)
    comments = db.relationship(
        'NoDuesComment',
        backref=db.backref('nodues', lazy=True),
        lazy='dynamic',
        cascade='all, delete-orphan',
    )

    @property
    def file_name(self):
        return os.path.basename(self.file_path) if self.file_path else ''

    @property
    def subject_label(self):
        code = (self.subject_code or '').strip()
        name = (self.subject_name or '').strip()
        if code and name:
            return f"{code}: {name}"
        return code or name or 'N/A'


class NoDuesComment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nodues_id = db.Column(db.Integer, db.ForeignKey('no_dues.id'), nullable=False, index=True)
    author_user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(UTC).replace(tzinfo=None),
    )

    author = db.relationship('User', lazy=True)


class PdfTemplateSettings(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    institution_name = db.Column(db.String(200), nullable=False, default=PDF_TEMPLATE_DEFAULTS["institution_name"])
    department_name = db.Column(db.String(200), nullable=False, default=PDF_TEMPLATE_DEFAULTS["department_name"])
    form_title = db.Column(db.String(200), nullable=False, default=PDF_TEMPLATE_DEFAULTS["form_title"])
    session_line = db.Column(db.String(120), nullable=False, default=PDF_TEMPLATE_DEFAULTS["session_line"])
    set_line = db.Column(db.String(120), nullable=False, default=PDF_TEMPLATE_DEFAULTS["set_line"])
    course_line = db.Column(db.String(120), nullable=False, default=PDF_TEMPLATE_DEFAULTS["course_line"])
    student_name_label = db.Column(db.String(80), nullable=False, default=PDF_TEMPLATE_DEFAULTS["student_name_label"])
    enrollment_label = db.Column(db.String(80), nullable=False, default=PDF_TEMPLATE_DEFAULTS["enrollment_label"])
    dues_heading = db.Column(db.String(80), nullable=False, default=PDF_TEMPLATE_DEFAULTS["dues_heading"])
    subject_header = db.Column(db.String(80), nullable=False, default=PDF_TEMPLATE_DEFAULTS["subject_header"])
    faculty_header = db.Column(db.String(80), nullable=False, default=PDF_TEMPLATE_DEFAULTS["faculty_header"])
    assignment_header = db.Column(db.String(80), nullable=False, default=PDF_TEMPLATE_DEFAULTS["assignment_header"])
    lab_header = db.Column(db.String(80), nullable=False, default=PDF_TEMPLATE_DEFAULTS["lab_header"])
    quiz_header = db.Column(db.String(80), nullable=False, default=PDF_TEMPLATE_DEFAULTS["quiz_header"])
    footer_label = db.Column(db.String(120), nullable=False, default=PDF_TEMPLATE_DEFAULTS["footer_label"])

    @classmethod
    def with_defaults(cls):
        return cls(**PDF_TEMPLATE_DEFAULTS)
