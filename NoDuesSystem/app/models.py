import os
from datetime import datetime

from app import db
from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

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


class NoDuesComment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nodues_id = db.Column(db.Integer, db.ForeignKey('no_dues.id'), nullable=False, index=True)
    author_user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    author = db.relationship('User', lazy=True)
