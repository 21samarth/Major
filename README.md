# No Dues System (Flask with Bootstrap)

This is a Flask-based online no-dues system for educational institutions, featuring Role-Based Access Control (RBAC) for students, faculty, and administrators. Students can submit no-dues requests with file uploads, faculty can approve or reject these requests, and administrators have comprehensive management access. The UI is styled using Bootstrap 5.

## Features

*   **Role-Based Access Control (RBAC):** Separate dashboards and functionalities for Student, Faculty, and Admin roles.
*   **Student Module:**
    *   Fill and submit no-dues approval forms.
    *   Upload required files (e.g., clearance forms).
    *   View the status of their submitted requests.
*   **Faculty Module:**
    *   Review pending no-dues requests.
    *   Approve or reject requests.
*   **Admin Module:**
    *   CRUD (Create, Read, Update, Delete) operations for managing students, faculties, and no-dues requests (Read operations implemented, basic structure for others present).
*   **User Authentication:** Secure user registration, login, and logout.
*   **Responsive UI:** Styled with Bootstrap 5 for an attractive and responsive user experience.

## Setup Instructions

Follow these steps to set up and run the project locally.

### 1. Clone the repository (or extract the project files)

If you have Git, you can clone the repository:
```bash
git clone <repository_url>
cd NoDuesSystem
```
Otherwise, navigate to the `NoDuesSystem` directory where you extracted the project files.

### 2. Create and activate a Python Virtual Environment

It is highly recommended to use a virtual environment to manage project dependencies.

```bash
python -m venv venv
```

**Activate the virtual environment:**

*   **On Windows (PowerShell):**
    ```powershell
    .\venv\Scripts\activate
    ```
*   **On Windows (Command Prompt):**
    ```cmd
    .\venv\Scripts\activate.bat
    ```
*   **On macOS/Linux:**
    ```bash
    source venv/bin/activate
    ```

### 3. Install Python Dependencies

With your virtual environment activated, install the required Python packages:

```bash
pip install -r requirements.txt
```
*(Note: A `requirements.txt` file should be created based on the installed packages. For now, you can manually run `pip install Flask Flask-SQLAlchemy Flask-Migrate Flask-WTF python-dotenv Flask-Login email_validator`)*

### 4. Initialize and Migrate the Database

Flask-Migrate is used to handle database migrations.

```bash
set FLASK_APP=run.py  # On Windows CMD
# $env:FLASK_APP = "run.py" # On Windows PowerShell
# export FLASK_APP=run.py # On macOS/Linux

flask db init
flask db migrate -m "initial migration"
flask db upgrade
```

### 5. Insert Initial User Records (Admin, Faculty, Student)

You can insert sample user data using a Python script executed through the Flask shell.

```python
# Create a file named insert_users.py in the root directory of the project
# with the following content:

# from app import app, db
# from app.models import User, Student, Faculty
# from werkzeug.security import generate_password_hash
# import os

# with app.app_context():
#     # Admin User
#     admin_user = User(username='admin_user', email='admin@example.com', role='admin')
#     admin_user.set_password('AdminPass123')
#     db.session.add(admin_user)
#     db.session.commit()
#     print(f"Admin user '{admin_user.username}' created with ID: {admin_user.id}")

#     # Faculty User
#     faculty_user = User(username='faculty_user', email='faculty@example.com', role='faculty')
#     faculty_user.set_password('FacultyPass123')
#     db.session.add(faculty_user)
#     db.session.commit()
#     # Create a corresponding Faculty profile
#     faculty_profile = Faculty(user_id=faculty_user.id, department='Computer Science')
#     db.session.add(faculty_profile)
#     db.session.commit()
#     print(f"Faculty user '{faculty_user.username}' created with ID: {faculty_user.id}")

#     # Student User
#     student_user = User(username='student_user', email='student@example.com', role='student')
#     student_user.set_password('StudentPass123')
#     db.session.add(student_user)
#     db.session.commit()
#     # Create a corresponding Student profile
#     student_profile = Student(user_id=student_user.id, enrollment_no='2023001', branch='Information Technology', year=2023)
#     db.session.add(student_profile)
#     db.session.commit()
#     print(f"Student user '{student_user.username}' created with ID: {student_profile.id}")

#     db.session.close()

# Then run the script using the virtual environment's python interpreter
# .\venv\Scripts\python.exe insert_users.py (Windows)
# python venv/bin/python insert_users.py (macOS/Linux - verify path)
```
*(Note: This step was performed by the agent using a temporary script)*

### 6. Run the Application

With the virtual environment activated, run the Flask application:

```bash
flask run
# Or if `flask run` doesn't work directly:
python run.py
```

Open your web browser and navigate to `http://127.0.0.1:5000/`.

## Login Credentials for Testing

Use the following credentials to log in and test different roles:

*   **Admin:**
    *   Username: `admin_user`
    *   Email: `admin@example.com`
    *   Password: `AdminPass123`
*   **Faculty:**
    *   Username: `faculty_user`
    *   Email: `faculty@example.com`
    *   Password: `FacultyPass123`
*   **Student:**
    *   Username: `student_user`
    *   Email: `student@example.com`
    *   Password: `StudentPass123`

## Technologies Used

*   **Backend:** Flask (Python)
*   **Database:** SQLite (default for development), managed with Flask-SQLAlchemy and Flask-Migrate
*   **Frontend:** Jinja2 (templating engine), Bootstrap 5 (CSS Framework)
*   **Authentication:** Flask-Login
*   **Forms:** Flask-WTF
*   **Email Validation:** `email_validator`
