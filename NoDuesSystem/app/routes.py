import os
import uuid
from io import BytesIO
from urllib.parse import urlsplit

from flask import abort, flash, redirect, render_template, request, send_file, url_for
from flask_login import current_user, login_required, login_user, logout_user
from werkzeug.utils import secure_filename

from app import app, db
from app.decorators import role_required
from app.forms import (
    ActionForm,
    AdminFacultyForm,
    AdminNoDuesCreateForm,
    AdminNoDuesEditForm,
    AdminStudentForm,
    CommentForm,
    LoginForm,
    NoDuesForm,
    PdfTemplateSettingsForm,
    RegistrationForm,
)
from app.models import Faculty, NoDues, NoDuesComment, PdfTemplateSettings, Student, User
from app.pdf_generator import generate_nodues_pdf

ALLOWED_UPLOAD_EXTENSIONS = {"pdf", "png", "jpg", "jpeg", "doc", "docx"}


def _role_dashboard_endpoint(user):
    if user.role == "student":
        return "student_dashboard"
    if user.role == "faculty":
        return "faculty_dashboard"
    if user.role == "admin":
        return "admin_nodues"
    return "index"


def _allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_UPLOAD_EXTENSIONS


def _normalize_http_url(value):
    if value is None:
        return None
    value = value.strip()
    if not value:
        return None
    if value.startswith(("http://", "https://")):
        return value
    return f"https://{value}"


def _clean_optional_text(value):
    if value is None:
        return None
    value = value.strip()
    return value or None


def _get_pdf_template_settings():
    settings = PdfTemplateSettings.query.order_by(PdfTemplateSettings.id.asc()).first()
    if settings is None:
        settings = PdfTemplateSettings.with_defaults()
        db.session.add(settings)
        db.session.commit()
    return settings


def _username_taken(username, exclude_user_id=None):
    query = User.query.filter_by(username=username)
    if exclude_user_id:
        query = query.filter(User.id != exclude_user_id)
    return query.first() is not None


def _email_taken(email, exclude_user_id=None):
    query = User.query.filter_by(email=email)
    if exclude_user_id:
        query = query.filter(User.id != exclude_user_id)
    return query.first() is not None


def _enrollment_taken(enrollment_no, exclude_student_id=None):
    query = Student.query.filter_by(enrollment_no=enrollment_no)
    if exclude_student_id:
        query = query.filter(Student.id != exclude_student_id)
    return query.first() is not None


@app.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    return render_template("index.html", title="Home")


@app.route("/dashboard")
@login_required
def dashboard():
    return redirect(url_for(_role_dashboard_endpoint(current_user)))


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user is None or not user.check_password(form.password.data):
            flash("Invalid username or password")
            return redirect(url_for("login"))

        login_user(user, remember=form.remember_me.data)
        next_page = request.args.get("next")
        if not next_page or urlsplit(next_page).netloc != "":
            return redirect(url_for("dashboard"))
        return redirect(next_page)

    return render_template("login.html", title="Sign In", form=form)


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("index"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(username=form.username.data, email=form.email.data, role="student")
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()

        # Default student profile for self-registration flow.
        student_profile = Student(
            user_id=user.id,
            enrollment_no=f"ENR{user.id:05d}",
            branch="Undeclared",
            year=1,
        )
        db.session.add(student_profile)
        db.session.commit()

        flash("Registration successful. You can now sign in.")
        return redirect(url_for("login"))

    return render_template("register.html", title="Register", form=form)


@app.route("/student/dashboard")
@login_required
@role_required("student")
def student_dashboard():
    student = Student.query.filter_by(user_id=current_user.id).first()
    nodues = []
    if student:
        nodues = NoDues.query.filter_by(student_id=student.id).order_by(NoDues.id.desc()).all()
    else:
        flash("Student profile not found. Contact admin.")
    return render_template("student_dashboard.html", title="Student Dashboard", nodues=nodues)


@app.route("/student/nodues/apply", methods=["GET", "POST"])
@login_required
@role_required("student")
def apply_nodues():
    student = Student.query.filter_by(user_id=current_user.id).first()
    if student is None:
        flash("Student profile not found. Contact admin.")
        return redirect(url_for("student_dashboard"))

    faculty_list = Faculty.query.all()
    if not faculty_list:
        flash("No faculty members are configured yet.")
        return redirect(url_for("student_dashboard"))

    faculty_choices = [(f.id, f.user.username) for f in faculty_list if f.user]
    if not faculty_choices:
        flash("No faculty members are properly configured yet.")
        return redirect(url_for("student_dashboard"))

    form = NoDuesForm()
    form.faculty.choices = faculty_choices

    if form.validate_on_submit():
        upload = form.file.data
        filename = secure_filename(upload.filename)
        if not _allowed_file(filename):
            flash("Unsupported file type. Upload PDF, image, or document files only.")
            return redirect(url_for("apply_nodues"))

        safe_name = f"{uuid.uuid4().hex}_{filename}"
        destination = os.path.join(app.config["UPLOAD_FOLDER"], safe_name)
        upload.save(destination)

        nodues = NoDues(
            student_id=student.id,
            faculty_id=form.faculty.data,
            subject_code=form.subject_code.data.strip(),
            subject_name=form.subject_name.data.strip(),
            file_path=safe_name,
            github_link=_normalize_http_url(form.github_link.data),
            final_description=form.final_description.data.strip(),
        )
        db.session.add(nodues)
        db.session.commit()
        flash("No dues request submitted successfully.")
        return redirect(url_for("student_dashboard"))

    return render_template("apply_nodues.html", title="Apply for No Dues", form=form)


@app.route("/faculty/dashboard")
@login_required
@role_required("faculty")
def faculty_dashboard():
    faculty = Faculty.query.filter_by(user_id=current_user.id).first()
    nodues = []
    if faculty:
        nodues = NoDues.query.filter_by(faculty_id=faculty.id).order_by(NoDues.id.desc()).all()
    else:
        flash("Faculty profile not found. Contact admin.")

    action_form = ActionForm()
    return render_template(
        "faculty_dashboard.html",
        title="Faculty Dashboard",
        nodues=nodues,
        action_form=action_form,
    )


@app.route("/faculty/nodues/open", methods=["POST"])
@login_required
@role_required("faculty")
def faculty_open_nodues():
    form = ActionForm()
    if not form.validate_on_submit():
        abort(400)

    selected = request.form.getlist("nodues_id")
    if len(selected) != 1:
        flash("Please select exactly one project to open.")
        return redirect(url_for("faculty_dashboard"))

    try:
        nodues_id = int(selected[0])
    except (TypeError, ValueError):
        abort(400)

    faculty = Faculty.query.filter_by(user_id=current_user.id).first()
    if faculty is None:
        abort(403)

    nodues = db.get_or_404(NoDues, nodues_id)
    if nodues.faculty_id != faculty.id:
        abort(403)

    return redirect(url_for("nodues_detail", nodues_id=nodues.id))


def _review_nodues_request(nodues_id, status):
    faculty = Faculty.query.filter_by(user_id=current_user.id).first()
    if faculty is None:
        abort(403)

    nodues = db.get_or_404(NoDues, nodues_id)
    if nodues.faculty_id != faculty.id:
        abort(403)

    if nodues.status != "Pending":
        flash("Only pending requests can be reviewed.")
        return redirect(url_for("faculty_dashboard"))

    nodues.status = status
    db.session.commit()
    flash(f"No dues request {status.lower()}.")
    return redirect(url_for("faculty_dashboard"))


@app.route("/faculty/nodues/<int:nodues_id>/approve", methods=["POST"])
@login_required
@role_required("faculty")
def approve_nodues(nodues_id):
    form = ActionForm()
    if not form.validate_on_submit():
        abort(400)
    return _review_nodues_request(nodues_id, "Approved")


@app.route("/faculty/nodues/<int:nodues_id>/reject", methods=["POST"])
@login_required
@role_required("faculty")
def reject_nodues(nodues_id):
    form = ActionForm()
    if not form.validate_on_submit():
        abort(400)
    return _review_nodues_request(nodues_id, "Rejected")


@app.route("/nodues/<int:nodues_id>", methods=["GET", "POST"])
@login_required
def nodues_detail(nodues_id):
    nodues = db.get_or_404(NoDues, nodues_id)
    back_url = url_for("dashboard")

    if current_user.role == "student":
        student = Student.query.filter_by(user_id=current_user.id).first()
        if student is None or nodues.student_id != student.id:
            abort(403)
        back_url = url_for("student_dashboard")
    elif current_user.role == "faculty":
        faculty = Faculty.query.filter_by(user_id=current_user.id).first()
        if faculty is None or nodues.faculty_id != faculty.id:
            abort(403)
        back_url = url_for("faculty_dashboard")
    elif current_user.role == "admin":
        back_url = url_for("admin_nodues")
    else:
        abort(403)

    comment_form = CommentForm()
    if comment_form.validate_on_submit():
        comment = NoDuesComment(
            nodues_id=nodues.id,
            author_user_id=current_user.id,
            body=comment_form.body.data.strip(),
        )
        db.session.add(comment)
        db.session.commit()
        flash("Comment added.")
        return redirect(url_for("nodues_detail", nodues_id=nodues.id))

    comments = nodues.comments.order_by(NoDuesComment.created_at.asc(), NoDuesComment.id.asc()).all()
    return render_template(
        "nodues_detail.html",
        title=f"Request #{nodues.id}",
        nodues=nodues,
        back_url=back_url,
        comments=comments,
        comment_form=comment_form,
    )


@app.route("/nodues/<int:nodues_id>/pdf")
@login_required
def nodues_pdf(nodues_id):
    nodues = db.get_or_404(NoDues, nodues_id)

    if current_user.role == "student":
        student = Student.query.filter_by(user_id=current_user.id).first()
        if student is None or nodues.student_id != student.id:
            abort(403)
    elif current_user.role == "faculty":
        faculty = Faculty.query.filter_by(user_id=current_user.id).first()
        if faculty is None or nodues.faculty_id != faculty.id:
            abort(403)
    elif current_user.role == "admin":
        pass
    else:
        abort(403)

    comments = nodues.comments.order_by(NoDuesComment.created_at.asc(), NoDuesComment.id.asc()).all()
    student_rows = (
        NoDues.query.filter_by(student_id=nodues.student_id)
        .order_by(NoDues.subject_code.asc(), NoDues.subject_name.asc(), NoDues.id.asc())
        .all()
    )
    settings = _get_pdf_template_settings()
    pdf_bytes = generate_nodues_pdf(
        nodues=nodues,
        student_rows=student_rows,
        comments=comments,
        settings=settings,
    )

    return send_file(
        BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"nodues_{nodues.student.enrollment_no if nodues.student else nodues.id}.pdf",
    )


@app.route("/admin")
@login_required
@role_required("admin")
def admin_index():
    return redirect(url_for("admin_nodues"))


@app.route("/admin/pdf-template", methods=["GET", "POST"])
@login_required
@role_required("admin")
def admin_pdf_template():
    settings = _get_pdf_template_settings()
    form = PdfTemplateSettingsForm(obj=settings)

    if form.validate_on_submit():
        form.populate_obj(settings)
        db.session.commit()
        flash("PDF template updated successfully.")
        return redirect(url_for("admin_pdf_template"))

    return render_template("admin/pdf_template.html", title="PDF Template", form=form)


@app.route("/admin/students")
@login_required
@role_required("admin")
def admin_students():
    students = Student.query.order_by(Student.id.desc()).all()
    action_form = ActionForm()
    return render_template("admin/students.html", title="Manage Students", students=students, action_form=action_form)


@app.route("/admin/students/create", methods=["GET", "POST"])
@login_required
@role_required("admin")
def admin_create_student():
    form = AdminStudentForm()
    if form.validate_on_submit():
        if not form.password.data:
            flash("Password is required for creating a student.")
            return redirect(url_for("admin_create_student"))
        if _username_taken(form.username.data):
            flash("Username already exists.")
            return redirect(url_for("admin_create_student"))
        if _email_taken(form.email.data):
            flash("Email already exists.")
            return redirect(url_for("admin_create_student"))
        if _enrollment_taken(form.enrollment_no.data):
            flash("Enrollment number already exists.")
            return redirect(url_for("admin_create_student"))

        user = User(username=form.username.data, email=form.email.data, role="student")
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.flush()

        student = Student(
            user_id=user.id,
            enrollment_no=form.enrollment_no.data,
            branch=form.branch.data,
            year=form.year.data,
        )
        db.session.add(student)
        db.session.commit()
        flash("Student created successfully.")
        return redirect(url_for("admin_students"))

    return render_template("admin/edit_student.html", title="Create Student", form=form, is_create=True)


@app.route("/admin/students/<int:student_id>/edit", methods=["GET", "POST"])
@login_required
@role_required("admin")
def admin_edit_student(student_id):
    student = db.get_or_404(Student, student_id)
    form = AdminStudentForm()

    if request.method == "GET":
        form.username.data = student.user.username if student.user else ""
        form.email.data = student.user.email if student.user else ""
        form.enrollment_no.data = student.enrollment_no
        form.branch.data = student.branch
        form.year.data = student.year

    if form.validate_on_submit():
        if student.user and _username_taken(form.username.data, exclude_user_id=student.user.id):
            flash("Username already exists.")
            return redirect(url_for("admin_edit_student", student_id=student.id))
        if student.user and _email_taken(form.email.data, exclude_user_id=student.user.id):
            flash("Email already exists.")
            return redirect(url_for("admin_edit_student", student_id=student.id))
        if _enrollment_taken(form.enrollment_no.data, exclude_student_id=student.id):
            flash("Enrollment number already exists.")
            return redirect(url_for("admin_edit_student", student_id=student.id))

        if student.user is None:
            new_user = User(username=form.username.data, email=form.email.data, role="student")
            if not form.password.data:
                flash("Password is required because this student has no linked user.")
                return redirect(url_for("admin_edit_student", student_id=student.id))
            new_user.set_password(form.password.data)
            db.session.add(new_user)
            db.session.flush()
            student.user_id = new_user.id
        else:
            student.user.username = form.username.data
            student.user.email = form.email.data
            if form.password.data:
                student.user.set_password(form.password.data)

        student.enrollment_no = form.enrollment_no.data
        student.branch = form.branch.data
        student.year = form.year.data
        db.session.commit()
        flash("Student updated successfully.")
        return redirect(url_for("admin_students"))

    return render_template("admin/edit_student.html", title="Edit Student", form=form, is_create=False)


@app.route("/admin/students/<int:student_id>/delete", methods=["POST"])
@login_required
@role_required("admin")
def admin_delete_student(student_id):
    form = ActionForm()
    if not form.validate_on_submit():
        abort(400)

    student = db.get_or_404(Student, student_id)
    user = student.user

    for nd in NoDues.query.filter_by(student_id=student.id).all():
        db.session.delete(nd)
    db.session.delete(student)
    if user:
        db.session.delete(user)
    db.session.commit()

    flash("Student deleted successfully.")
    return redirect(url_for("admin_students"))


@app.route("/admin/faculty")
@login_required
@role_required("admin")
def admin_faculty():
    faculty = Faculty.query.order_by(Faculty.id.desc()).all()
    action_form = ActionForm()
    return render_template("admin/faculty.html", title="Manage Faculty", faculty=faculty, action_form=action_form)


@app.route("/admin/faculty/create", methods=["GET", "POST"])
@login_required
@role_required("admin")
def admin_create_faculty():
    form = AdminFacultyForm()
    if form.validate_on_submit():
        if not form.password.data:
            flash("Password is required for creating faculty.")
            return redirect(url_for("admin_create_faculty"))
        if _username_taken(form.username.data):
            flash("Username already exists.")
            return redirect(url_for("admin_create_faculty"))
        if _email_taken(form.email.data):
            flash("Email already exists.")
            return redirect(url_for("admin_create_faculty"))

        user = User(username=form.username.data, email=form.email.data, role="faculty")
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.flush()

        faculty = Faculty(user_id=user.id, department=form.department.data)
        db.session.add(faculty)
        db.session.commit()
        flash("Faculty created successfully.")
        return redirect(url_for("admin_faculty"))

    return render_template("admin/edit_faculty.html", title="Create Faculty", form=form, is_create=True)


@app.route("/admin/faculty/<int:faculty_id>/edit", methods=["GET", "POST"])
@login_required
@role_required("admin")
def admin_edit_faculty(faculty_id):
    faculty = db.get_or_404(Faculty, faculty_id)
    form = AdminFacultyForm()

    if request.method == "GET":
        form.username.data = faculty.user.username if faculty.user else ""
        form.email.data = faculty.user.email if faculty.user else ""
        form.department.data = faculty.department

    if form.validate_on_submit():
        if faculty.user and _username_taken(form.username.data, exclude_user_id=faculty.user.id):
            flash("Username already exists.")
            return redirect(url_for("admin_edit_faculty", faculty_id=faculty.id))
        if faculty.user and _email_taken(form.email.data, exclude_user_id=faculty.user.id):
            flash("Email already exists.")
            return redirect(url_for("admin_edit_faculty", faculty_id=faculty.id))

        if faculty.user is None:
            new_user = User(username=form.username.data, email=form.email.data, role="faculty")
            if not form.password.data:
                flash("Password is required because this faculty has no linked user.")
                return redirect(url_for("admin_edit_faculty", faculty_id=faculty.id))
            new_user.set_password(form.password.data)
            db.session.add(new_user)
            db.session.flush()
            faculty.user_id = new_user.id
        else:
            faculty.user.username = form.username.data
            faculty.user.email = form.email.data
            if form.password.data:
                faculty.user.set_password(form.password.data)

        faculty.department = form.department.data
        db.session.commit()
        flash("Faculty updated successfully.")
        return redirect(url_for("admin_faculty"))

    return render_template("admin/edit_faculty.html", title="Edit Faculty", form=form, is_create=False)


@app.route("/admin/faculty/<int:faculty_id>/delete", methods=["POST"])
@login_required
@role_required("admin")
def admin_delete_faculty(faculty_id):
    form = ActionForm()
    if not form.validate_on_submit():
        abort(400)

    faculty = db.get_or_404(Faculty, faculty_id)
    user = faculty.user

    for nd in NoDues.query.filter_by(faculty_id=faculty.id).all():
        db.session.delete(nd)
    db.session.delete(faculty)
    if user:
        db.session.delete(user)
    db.session.commit()

    flash("Faculty deleted successfully.")
    return redirect(url_for("admin_faculty"))


@app.route("/admin/nodues")
@login_required
@role_required("admin")
def admin_nodues():
    nodues = NoDues.query.order_by(NoDues.id.desc()).all()
    action_form = ActionForm()
    return render_template("admin/nodues.html", title="Manage No Dues", nodues=nodues, action_form=action_form)


@app.route("/admin/nodues/create", methods=["GET", "POST"])
@login_required
@role_required("admin")
def admin_create_nodues():
    form = AdminNoDuesCreateForm()
    student_choices = [(s.id, s.user.username) for s in Student.query.order_by(Student.id).all() if s.user]
    faculty_choices = [(f.id, f.user.username) for f in Faculty.query.order_by(Faculty.id).all() if f.user]

    form.student.choices = student_choices
    form.faculty.choices = faculty_choices

    if not student_choices or not faculty_choices:
        flash("Students and faculty records are required before creating no dues.")
        return redirect(url_for("admin_nodues"))

    if form.validate_on_submit():
        file_name = None
        if form.file.data and form.file.data.filename:
            upload = form.file.data
            safe_original = secure_filename(upload.filename)
            if not _allowed_file(safe_original):
                flash("Unsupported file type.")
                return redirect(url_for("admin_create_nodues"))
            file_name = f"{uuid.uuid4().hex}_{safe_original}"
            upload.save(os.path.join(app.config["UPLOAD_FOLDER"], file_name))

        nodues = NoDues(
            student_id=form.student.data,
            faculty_id=form.faculty.data,
            subject_code=form.subject_code.data.strip(),
            subject_name=form.subject_name.data.strip(),
            status=form.status.data,
            assignment_dues=_clean_optional_text(form.assignment_dues.data),
            lab_dues=_clean_optional_text(form.lab_dues.data),
            quiz_dues=_clean_optional_text(form.quiz_dues.data),
            file_path=file_name,
            github_link=_normalize_http_url(form.github_link.data),
            final_description=(form.final_description.data or "").strip() or None,
        )
        db.session.add(nodues)
        db.session.commit()
        flash("No dues request created successfully.")
        return redirect(url_for("admin_nodues"))

    return render_template("admin/create_nodues.html", title="Create No Dues", form=form)


@app.route("/admin/nodues/<int:nodues_id>/edit", methods=["GET", "POST"])
@login_required
@role_required("admin")
def admin_edit_nodues(nodues_id):
    nodues = db.get_or_404(NoDues, nodues_id)
    student_choices = [(s.id, s.user.username) for s in Student.query.order_by(Student.id).all() if s.user]
    faculty_choices = [(f.id, f.user.username) for f in Faculty.query.order_by(Faculty.id).all() if f.user]
    if not student_choices or not faculty_choices:
        flash("Students and faculty records are required before editing no dues.")
        return redirect(url_for("admin_nodues"))

    form = AdminNoDuesEditForm(obj=nodues)
    form.student.choices = student_choices
    form.faculty.choices = faculty_choices

    if request.method == "GET":
        form.student.data = nodues.student_id
        form.faculty.data = nodues.faculty_id
        form.subject_code.data = nodues.subject_code or ""
        form.subject_name.data = nodues.subject_name or ""
        form.status.data = nodues.status
        form.assignment_dues.data = nodues.assignment_dues or ""
        form.lab_dues.data = nodues.lab_dues or ""
        form.quiz_dues.data = nodues.quiz_dues or ""
        form.github_link.data = nodues.github_link or ""
        form.final_description.data = nodues.final_description or ""

    if form.validate_on_submit():
        nodues.student_id = form.student.data
        nodues.faculty_id = form.faculty.data
        nodues.subject_code = form.subject_code.data.strip()
        nodues.subject_name = form.subject_name.data.strip()
        nodues.status = form.status.data
        nodues.assignment_dues = _clean_optional_text(form.assignment_dues.data)
        nodues.lab_dues = _clean_optional_text(form.lab_dues.data)
        nodues.quiz_dues = _clean_optional_text(form.quiz_dues.data)
        nodues.github_link = _normalize_http_url(form.github_link.data)
        nodues.final_description = (form.final_description.data or "").strip() or None
        if form.file.data and form.file.data.filename:
            upload = form.file.data
            safe_original = secure_filename(upload.filename)
            if not _allowed_file(safe_original):
                flash("Unsupported file type.")
                return redirect(url_for("admin_edit_nodues", nodues_id=nodues.id))
            file_name = f"{uuid.uuid4().hex}_{safe_original}"
            upload.save(os.path.join(app.config["UPLOAD_FOLDER"], file_name))
            nodues.file_path = file_name
        db.session.commit()
        flash("No dues request updated successfully.")
        return redirect(url_for("admin_nodues"))

    return render_template("admin/edit_nodues.html", title="Edit No Dues", form=form, nodues=nodues)


@app.route("/admin/nodues/<int:nodues_id>/delete", methods=["POST"])
@login_required
@role_required("admin")
def admin_delete_nodues(nodues_id):
    form = ActionForm()
    if not form.validate_on_submit():
        abort(400)

    nodues = db.get_or_404(NoDues, nodues_id)
    db.session.delete(nodues)
    db.session.commit()
    flash("No dues request deleted successfully.")
    return redirect(url_for("admin_nodues"))
