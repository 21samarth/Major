from app import app, db
from flask import render_template, flash, redirect, url_for, request
from app.forms import LoginForm, RegistrationForm, NoDuesForm
from flask_login import current_user, login_user, logout_user, login_required
from app.models import User, Faculty, NoDues, Student
from urllib.parse import urlsplit
from werkzeug.utils import secure_filename
import os
from app.decorators import role_required

@app.route('/')
@app.route('/dashboard')
@login_required
def index():
    return render_template('dashboard.html', title='Home')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user is None or not user.check_password(form.password.data):
            flash('Invalid username or password')
            return redirect(url_for('login'))
        login_user(user, remember=form.remember_me.data)
        next_page = request.args.get('next')
        if not next_page or urlsplit(next_page).netloc != '':
            next_page = url_for('dashboard')
        return redirect(next_page)
    return render_template('login.html', title='Sign In', form=form)

@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(username=form.username.data, email=form.email.data, role='student')
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash('Congratulations, you are now a registered user!')
        return redirect(url_for('login'))
    return render_template('register.html', title='Register', form=form)

@app.route('/dashboard')
@login_required
def dashboard():
    if current_user.role == 'student':
        nodues = NoDues.query.filter_by(student_id=current_user.id).all()
        return render_template('student_dashboard.html', title='Dashboard', nodues=nodues)
    elif current_user.role == 'faculty':
            nodues = NoDues.query.filter_by(faculty_id=current_user.id, status='Pending').all()
            return render_template('faculty_dashboard.html', title='Dashboard', nodues=nodues)   
    elif current_user.role == 'admin':
        return redirect('/admin')
    return render_template('admin_dashboard.html', title='Dashboard')

@app.route('/apply_nodues', methods=['GET', 'POST'])
@login_required
@role_required('student')
def apply_nodues():
    form = NoDuesForm()
    form.faculty.choices = [(f.id, f.user.username) for f in Faculty.query.all()]
    if form.validate_on_submit():
        f = form.file.data
        filename = secure_filename(f.filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        f.save(file_path)
        nodues = NoDues(student_id=current_user.id, faculty_id=form.faculty.data, file_path=file_path)
        db.session.add(nodues)
        db.session.commit()
        flash('No dues request submitted successfully!')
        return redirect(url_for('dashboard'))
    return render_template('apply_nodues.html', title='Apply for No Dues', form=form)

@app.route('/approve_nodues/<int:id>')
@login_required
@role_required('faculty')
def approve_nodues(id):
    nodues = NoDues.query.get_or_404(id)
    nodues.status = 'Approved'
    db.session.commit()
    flash('No dues request approved.')
    return redirect(url_for('dashboard'))

@app.route('/reject_nodues/<int:id>')
@login_required
@role_required('faculty')
def reject_nodues(id):
    nodues = NoDues.query.get_or_404(id)
    nodues.status = 'Rejected'
    db.session.commit()
    flash('No dues request rejected.')
    return redirect(url_for('dashboard'))

@app.route('/admin/dashboard')
@login_required
@role_required('admin')
def admin_dashboard():
    return render_template('admin_dashboard.html', title='Admin Dashboard')

@app.route('/admin/students')
@login_required
@role_required('admin')
def admin_students():
    students = Student.query.all()
    return render_template('admin/students.html', title='Manage Students', students=students)

@app.route('/admin/faculty')
@login_required
@role_required('admin')
def admin_faculty():
    faculty = Faculty.query.all()
    return render_template('admin/faculty.html', title='Manage Faculty', faculty=faculty)

@app.route('/admin/nodues')
@login_required
@role_required('admin')
def admin_nodues():
    nodues = NoDues.query.all()
    return render_template('admin/nodues.html', title='Manage No Dues', nodues=nodues)
