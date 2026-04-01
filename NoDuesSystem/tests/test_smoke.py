import os
from io import BytesIO
from pathlib import Path


def expect(condition, message):
    if not condition:
        raise AssertionError(message)


def main():
    root = Path(__file__).resolve().parent / '.tmp_smoke'
    upload_dir = root / 'uploads'
    root.mkdir(parents=True, exist_ok=True)
    upload_dir.mkdir(parents=True, exist_ok=True)

    db_path = root / 'smoke.db'
    if db_path.exists():
        db_path.unlink()

    for file in upload_dir.glob('*'):
        if file.is_file():
            file.unlink()

    os.environ['DATABASE_URL'] = f"sqlite:///{db_path.as_posix()}"

    from app import app, db
    from app.models import Faculty, NoDues, NoDuesComment, PdfTemplateSettings, Student, User

    app.config.update(TESTING=True, WTF_CSRF_ENABLED=False, UPLOAD_FOLDER=str(upload_dir))

    with app.app_context():
        db.create_all()

        admin_user = User(username='admin1', email='admin1@example.com', role='admin')
        admin_user.set_password('adminpass')
        faculty_user = User(username='faculty1', email='faculty1@example.com', role='faculty')
        faculty_user.set_password('facultypass')
        seeded_student_user = User(username='student0', email='student0@example.com', role='student')
        seeded_student_user.set_password('studentpass')
        db.session.add_all([admin_user, faculty_user, seeded_student_user])
        db.session.flush()

        faculty = Faculty(user_id=faculty_user.id, department='CSE')
        seeded_student = Student(user_id=seeded_student_user.id, enrollment_no='ENR00001', branch='CSE', year=4)
        db.session.add_all([faculty, seeded_student])
        db.session.commit()

    client = app.test_client()

    response = client.get('/')
    expect(response.status_code == 200, 'GET / failed')

    response = client.post(
        '/register',
        data={
            'username': 'student1',
            'email': 'student1@example.com',
            'password': 'studentpass',
            'password2': 'studentpass',
        },
        follow_redirects=False,
    )
    expect(response.status_code == 302 and response.headers['Location'].endswith('/login'), 'POST /register failed')

    with app.app_context():
        student1 = User.query.filter_by(username='student1').first()
        expect(student1 is not None, 'Registered student not created')
        student_profile = Student.query.filter_by(user_id=student1.id).first()
        expect(student_profile is not None, 'Registered student profile not created')
        faculty = Faculty.query.join(User, Faculty.user_id == User.id).filter(User.username == 'faculty1').first()
        expect(faculty is not None, 'Seed faculty missing')
        faculty_id = faculty.id

    response = client.post('/login', data={'username': 'student1', 'password': 'studentpass'}, follow_redirects=False)
    expect(response.status_code == 302 and response.headers['Location'].endswith('/dashboard'), 'Student login failed')

    response = client.get('/student/dashboard')
    expect(response.status_code == 200, 'GET /student/dashboard failed')

    response = client.post(
        '/student/nodues/apply',
        data={
            'faculty': str(faculty_id),
            'subject_code': 'BT 101',
            'subject_name': 'Engineering Chemistry',
            'github_link': 'github.com/example/project',
            'final_description': 'Submission for final review',
            'file': (BytesIO(b'%PDF-1.4 test'), 'submission.pdf'),
        },
        content_type='multipart/form-data',
        follow_redirects=False,
    )
    expect(response.status_code == 302 and response.headers['Location'].endswith('/student/dashboard'), 'POST /student/nodues/apply failed')

    with app.app_context():
        nodues = NoDues.query.order_by(NoDues.id.desc()).first()
        expect(nodues is not None, 'No dues record not created')
        expect(nodues.github_link == 'https://github.com/example/project', 'GitHub URL normalization failed')
        nodues_id = nodues.id
        expect((upload_dir / nodues.file_path).exists(), 'Uploaded file missing')

    response = client.post(f'/nodues/{nodues_id}', data={'body': 'Student comment'}, follow_redirects=False)
    expect(response.status_code == 302 and response.headers['Location'].endswith(f'/nodues/{nodues_id}'), 'Student comment failed')

    response = client.get(f'/nodues/{nodues_id}')
    expect(response.status_code == 200, 'GET /nodues/<id> failed for student')

    response = client.get(f'/nodues/{nodues_id}/pdf')
    expect(response.status_code == 200 and response.mimetype == 'application/pdf', 'Student PDF download failed')
    expect(response.data.startswith(b'%PDF'), 'PDF response is not a PDF file')
    expect(b'ACADEMIC NO DUES FORM' in response.data, 'Template title missing from PDF')
    expect(b'BT 101: Engineering Chemistry' in response.data, 'Subject row missing from PDF')

    client.get('/logout', follow_redirects=False)

    response = client.post('/login', data={'username': 'faculty1', 'password': 'facultypass'}, follow_redirects=False)
    expect(response.status_code == 302 and response.headers['Location'].endswith('/dashboard'), 'Faculty login failed')

    response = client.get('/faculty/dashboard')
    expect(response.status_code == 200, 'GET /faculty/dashboard failed')

    response = client.post('/faculty/nodues/open', data={'nodues_id': str(nodues_id)}, follow_redirects=False)
    expect(response.status_code == 302 and response.headers['Location'].endswith(f'/nodues/{nodues_id}'), 'Faculty open failed')

    response = client.post(f'/nodues/{nodues_id}', data={'body': 'Faculty review note'}, follow_redirects=False)
    expect(response.status_code == 302 and response.headers['Location'].endswith(f'/nodues/{nodues_id}'), 'Faculty comment failed')

    response = client.post(f'/faculty/nodues/{nodues_id}/approve', data={}, follow_redirects=False)
    expect(response.status_code == 302 and response.headers['Location'].endswith('/faculty/dashboard'), 'Faculty approve failed')

    with app.app_context():
        nodues = db.session.get(NoDues, nodues_id)
        expect(nodues.status == 'Approved', 'Faculty approval did not persist')
        expect(NoDuesComment.query.filter_by(nodues_id=nodues_id).count() == 2, 'Comments not persisted')

    response = client.get(f'/nodues/{nodues_id}')
    expect(response.status_code == 200, 'Faculty GET /nodues/<id> failed')

    client.get('/logout', follow_redirects=False)

    response = client.post('/login', data={'username': 'admin1', 'password': 'adminpass'}, follow_redirects=False)
    expect(response.status_code == 302 and response.headers['Location'].endswith('/dashboard'), 'Admin login failed')

    response = client.get('/admin', follow_redirects=True)
    expect(response.status_code == 200, 'GET /admin failed')

    for path in ('/admin/students', '/admin/faculty', '/admin/nodues', '/admin/pdf-template'):
        response = client.get(path)
        expect(response.status_code == 200, f'GET {path} failed')

    response = client.post(
        '/admin/pdf-template',
        data={
            'institution_name': 'CHAMELI DEVI GROUP OF INSTITUTIONS, INDORE',
            'department_name': 'DEPARTMENT OF ENGINEERING SCIENCE & HUMANITIES',
            'form_title': 'ACADEMIC NO DUES FORM',
            'session_line': 'JAN-JUN 2026 SESSION',
            'set_line': 'SET-B',
            'course_line': 'B. TECH. (IT) VI SEMESTER',
            'student_name_label': 'Name of Students',
            'enrollment_label': 'Enrollment Number',
            'dues_heading': 'Current Dues',
            'subject_header': 'Subject',
            'faculty_header': 'Faculty Name',
            'assignment_header': 'Assignment / Presentation',
            'lab_header': 'Lab File / Report',
            'quiz_header': 'Quiz / Mini Project',
            'footer_label': 'Head of Department',
        },
        follow_redirects=False,
    )
    expect(response.status_code == 302 and response.headers['Location'].endswith('/admin/pdf-template'), 'Admin PDF template update failed')

    with app.app_context():
        template = PdfTemplateSettings.query.first()
        expect(template is not None, 'PDF template settings not created')
        expect(template.session_line == 'JAN-JUN 2026 SESSION', 'PDF template update did not persist')

    response = client.post(
        '/admin/students/create',
        data={
            'username': 'student2',
            'email': 'student2@example.com',
            'password': 'studentpass',
            'enrollment_no': 'ENR00002',
            'branch': 'ECE',
            'year': '3',
        },
        follow_redirects=False,
    )
    expect(response.status_code == 302 and response.headers['Location'].endswith('/admin/students'), 'Admin create student failed')

    response = client.post(
        '/admin/faculty/create',
        data={
            'username': 'faculty2',
            'email': 'faculty2@example.com',
            'password': 'facultypass',
            'department': 'ECE',
        },
        follow_redirects=False,
    )
    expect(response.status_code == 302 and response.headers['Location'].endswith('/admin/faculty'), 'Admin create faculty failed')

    with app.app_context():
        student2 = Student.query.join(User, Student.user_id == User.id).filter(User.username == 'student2').first()
        faculty2 = Faculty.query.join(User, Faculty.user_id == User.id).filter(User.username == 'faculty2').first()
        expect(student2 is not None and faculty2 is not None, 'Admin-created student/faculty missing')
        student2_id = student2.id
        faculty2_id = faculty2.id

    response = client.post(
        '/admin/nodues/create',
        data={
            'student': str(student2_id),
            'faculty': str(faculty2_id),
            'subject_code': 'BT 201',
            'subject_name': 'Discrete Mathematics',
            'status': 'Pending',
            'assignment_dues': 'Pending',
            'lab_dues': 'Clear',
            'quiz_dues': 'Pending',
            'github_link': 'https://example.com/repo',
            'final_description': 'Admin created request',
            'file': (BytesIO(b'test-doc'), 'notes.docx'),
        },
        content_type='multipart/form-data',
        follow_redirects=False,
    )
    expect(response.status_code == 302 and response.headers['Location'].endswith('/admin/nodues'), 'Admin create no dues failed')

    with app.app_context():
        admin_nodues = NoDues.query.filter(NoDues.student_id == student2_id, NoDues.faculty_id == faculty2_id).first()
        expect(admin_nodues is not None, 'Admin-created no dues missing')
        admin_nodues_id = admin_nodues.id

    response = client.get(f'/admin/students/{student2_id}/edit')
    expect(response.status_code == 200, 'Admin student edit GET failed')

    response = client.post(
        f'/admin/students/{student2_id}/edit',
        data={
            'username': 'student2x',
            'email': 'student2x@example.com',
            'password': '',
            'enrollment_no': 'ENR00002X',
            'branch': 'IT',
            'year': '2',
        },
        follow_redirects=False,
    )
    expect(response.status_code == 302 and response.headers['Location'].endswith('/admin/students'), 'Admin student edit POST failed')

    response = client.get(f'/admin/faculty/{faculty2_id}/edit')
    expect(response.status_code == 200, 'Admin faculty edit GET failed')

    response = client.post(
        f'/admin/faculty/{faculty2_id}/edit',
        data={
            'username': 'faculty2x',
            'email': 'faculty2x@example.com',
            'password': '',
            'department': 'IT',
        },
        follow_redirects=False,
    )
    expect(response.status_code == 302 and response.headers['Location'].endswith('/admin/faculty'), 'Admin faculty edit POST failed')

    response = client.get(f'/admin/nodues/{admin_nodues_id}/edit')
    expect(response.status_code == 200, 'Admin no dues edit GET failed')

    response = client.post(
        f'/admin/nodues/{admin_nodues_id}/edit',
        data={
            'student': str(student2_id),
            'faculty': str(faculty2_id),
            'subject_code': 'BT 201',
            'subject_name': 'Discrete Mathematics II',
            'status': 'Rejected',
            'assignment_dues': 'Rejected',
            'lab_dues': 'Approved',
            'quiz_dues': 'Pending',
            'github_link': 'example.org/repo',
            'final_description': 'Edited request',
        },
        follow_redirects=False,
    )
    expect(response.status_code == 302 and response.headers['Location'].endswith('/admin/nodues'), 'Admin no dues edit POST failed')

    response = client.post(f'/admin/nodues/{admin_nodues_id}/delete', data={}, follow_redirects=False)
    expect(response.status_code == 302 and response.headers['Location'].endswith('/admin/nodues'), 'Admin no dues delete failed')

    response = client.post(f'/admin/students/{student2_id}/delete', data={}, follow_redirects=False)
    expect(response.status_code == 302 and response.headers['Location'].endswith('/admin/students'), 'Admin student delete failed')

    response = client.post(f'/admin/faculty/{faculty2_id}/delete', data={}, follow_redirects=False)
    expect(response.status_code == 302 and response.headers['Location'].endswith('/admin/faculty'), 'Admin faculty delete failed')

    with app.app_context():
        expect(db.session.get(NoDues, admin_nodues_id) is None, 'Deleted no dues still exists')
        expect(db.session.get(Student, student2_id) is None, 'Deleted student still exists')
        expect(db.session.get(Faculty, faculty2_id) is None, 'Deleted faculty still exists')

    print('SMOKE_TEST_OK')


if __name__ == '__main__':
    main()
