from flask import Flask, render_template, request, redirect, url_for, session, flash
import mysql.connector
from mysql.connector import Error
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'replace_with_a_secure_random_key'

DB_CONFIG = {
    'host': 'localhost',
    'user': 'appuser',
    'password': 'password',
    'database': 'student_results_db'
}


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


def login_required(role=None):
    def wrapper(func):
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                return redirect(url_for('login'))
            if role and session.get('role') != role:
                flash('Access denied.', 'error')
                return redirect(url_for('login'))
            return func(*args, **kwargs)
        decorated_function.__name__ = func.__name__
        return decorated_function
    return wrapper


@app.route('/')
def home():
    if 'user_id' in session:
        if session.get('role') == 'admin':
            return redirect(url_for('admin_dashboard'))
        return redirect(url_for('student_dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        conn = None
        cursor = None
        db_error = False

        if not username or not password:
            flash('Please enter both username and password.', 'error')
            return render_template('login.html')

        try:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute('SELECT * FROM users WHERE username = %s', (username,))
            user = cursor.fetchone()
        except Error:
            flash('Database connection failed.', 'error')
            user = None
            db_error = True
        finally:
            if cursor:
                cursor.close()
            if conn and conn.is_connected():
                conn.close()

        if db_error:
            return render_template('login.html')

        if user and (check_password_hash(user['password'], password) or user['password'] == password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('student_dashboard'))

        flash('Invalid username or password.', 'error' )

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('login'))


@app.route('/admin/dashboard')
@login_required(role='admin')
def admin_dashboard():
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
 
        # Basic statistics
        cursor.execute('SELECT COUNT(*) AS total_students FROM students')
        total_students = cursor.fetchone()['total_students']

        cursor.execute('SELECT COUNT(*) AS total_subjects FROM subjects')
        total_subjects = cursor.fetchone()['total_subjects']

        cursor.execute('SELECT COUNT(DISTINCT student_id) AS total_results FROM marks')
        total_results = cursor.fetchone()['total_results']

        cursor.execute(
            'SELECT COUNT(*) AS passed_students FROM ('
            ' SELECT student_id FROM marks GROUP BY student_id HAVING MIN(marks) >= 35'
            ') AS passed'
        )
        passed_students = cursor.fetchone()['passed_students']

        # Calculate pass rate percentage
        pass_rate = 0
        if total_results > 0:
            pass_rate = round((passed_students / total_results) * 100)

        # Recent students (last 3)
        cursor.execute('SELECT student_id, name, register_number FROM students ORDER BY student_id DESC LIMIT 3')
        recent_students = cursor.fetchall()

        # Recent subjects (last 3)
        cursor.execute('SELECT subject_id, subject_name, subject_code FROM subjects ORDER BY subject_id DESC LIMIT 3')
        recent_subjects = cursor.fetchall()

        # Count pending marks (students missing marks in any subject)
        cursor.execute('''
            SELECT COUNT(DISTINCT s.student_id) AS pending_count
            FROM students s
            WHERE NOT EXISTS (
                SELECT 1 FROM marks m 
                WHERE m.student_id = s.student_id
            ) OR s.student_id IN (
                SELECT DISTINCT s2.student_id FROM students s2
                WHERE (SELECT COUNT(*) FROM marks WHERE student_id = s2.student_id) < %s
            )
        ''', (total_subjects,))
        pending_marks_row = cursor.fetchone()
        pending_marks = pending_marks_row['pending_count'] if pending_marks_row else 0

    except Error:
        total_students = total_subjects = total_results = passed_students = 0
        pass_rate = 0
        recent_students = []
        recent_subjects = []
        pending_marks = 0
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

    return render_template(
        'admin_dashboard.html',
        total_students=total_students,
        total_subjects=total_subjects,
        total_results=total_results,
        passed_students=passed_students,
        pass_rate=pass_rate,
        recent_students=recent_students,
        recent_subjects=recent_subjects,
        pending_marks=pending_marks
    )



@app.route('/student/dashboard')
@login_required(role='student')
def student_dashboard():
    register_number = session.get('username')
    student = None
    marks = []
    summary = {
        'total': 0,
        'average': 0,
        'percentage': 0,
        'grade': 'N/A',
        'status': 'No marks entered yet'
    }

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT * FROM students WHERE register_number = %s', (register_number,))
        student = cursor.fetchone()

        if student:
            cursor.execute(
                'SELECT subjects.subject_name, subjects.subject_code, marks.marks '
                'FROM marks JOIN subjects ON marks.subject_id = subjects.subject_id '
                'WHERE marks.student_id = %s',
                (student['student_id'],)
            )
            marks = cursor.fetchall()

            if marks:
                total = sum(item['marks'] for item in marks)
                average = total / len(marks)
                percentage = average
                failed_subject = any(item['marks'] < 35 for item in marks)
                grade = calculate_grade(percentage)
                status = 'FAIL' if failed_subject else 'PASS'
                summary = {
                    'total': total,
                    'average': round(average, 2),
                    'percentage': round(percentage, 2),
                    'grade': grade,
                    'status': status
                }
    except Error:
        flash('Unable to load student dashboard.', 'error')
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

    return render_template('student_dashboard.html', student=student, marks=marks, summary=summary)


def calculate_grade(percentage):
    if percentage >= 90:
        return 'A+'
    if percentage >= 80:
        return 'A'
    if percentage >= 70:
        return 'B'
    if percentage >= 60:
        return 'C'
    if percentage >= 50:
        return 'D'
    return 'FAIL'


@app.route('/admin/add-student', methods=['GET', 'POST'])
@login_required(role='admin')
def add_student():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        register_number = request.form.get('register_number', '').strip()
        department = request.form.get('department', '').strip()
        student_class = request.form.get('student_class', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()

        if not name or not register_number or not department or not student_class:
            flash('Please fill in all required fields.', 'error')
            return render_template('add_student.html')

        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO students (name, register_number, department, class, email, phone) '
                'VALUES (%s, %s, %s, %s, %s, %s)',
                (name, register_number, department, student_class, email, phone)
            )
            # create a login for the student with a default password
            password_hash = generate_password_hash('password')
            cursor.execute(
                'INSERT INTO users (username, password, role) VALUES (%s, %s, %s)',
                (register_number, password_hash, 'student')
            )
            conn.commit()
            flash('Student added successfully.', 'success')
            return redirect(url_for('manage_students'))
        except Error:
            flash('Unable to add student. Please check the data and try again.', 'error')
        finally:
            if cursor:
                cursor.close()
            if conn and conn.is_connected():
                conn.close()

    return render_template('add_student.html')


@app.route('/admin/manage-students')
@login_required(role='admin')
def manage_students():
    students = []
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT * FROM students ORDER BY student_id DESC')
        students = cursor.fetchall()
    except Error:
        flash('Unable to load student list.', 'error')
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

    return render_template('manage_students.html', students=students)


@app.route('/admin/edit-student/<int:student_id>', methods=['GET', 'POST'])
@login_required(role='admin')
def edit_student(student_id):
    student = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT * FROM students WHERE student_id = %s', (student_id,))
        student = cursor.fetchone()

        if request.method == 'POST':
            name = request.form.get('name', '').strip()
            register_number = request.form.get('register_number', '').strip()
            department = request.form.get('department', '').strip()
            student_class = request.form.get('student_class', '').strip()
            email = request.form.get('email', '').strip()
            phone = request.form.get('phone', '').strip()

            if not name or not register_number or not department or not student_class:
                flash('Please fill in all required fields.', 'error')
            else:
                old_register = student['register_number']
                cursor.execute(
                    'UPDATE students SET name=%s, register_number=%s, department=%s, class=%s, email=%s, phone=%s '
                    'WHERE student_id=%s',
                    (name, register_number, department, student_class, email, phone, student_id)
                )
                if old_register != register_number:
                    cursor.execute(
                        'UPDATE users SET username=%s WHERE username=%s AND role = %s',
                        (register_number, old_register, 'student')
                    )
                conn.commit()
                flash('Student details updated.', 'success')
                return redirect(url_for('manage_students'))
    except Error:
        flash('Unable to update student details.', 'error')
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

    return render_template('add_student.html', student=student)


@app.route('/admin/delete-student/<int:student_id>')
@login_required(role='admin')
def delete_student(student_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT register_number FROM students WHERE student_id = %s', (student_id,))
        student_info = cursor.fetchone()
        cursor.execute('DELETE FROM marks WHERE student_id = %s', (student_id,))
        cursor.execute('DELETE FROM students WHERE student_id = %s', (student_id,))
        if student_info:
            cursor.execute('DELETE FROM users WHERE username = %s AND role = %s', (student_info[0], 'student'))
        conn.commit()
        flash('Student deleted successfully.', 'success')
    except Error:
        flash('Unable to delete student.', 'error')
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

    return redirect(url_for('manage_students'))


@app.route('/admin/add-subject', methods=['GET', 'POST'])
@login_required(role='admin')
def add_subject():
    subjects = []
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        if request.method == 'POST':
            subject_name = request.form.get('subject_name', '').strip()
            subject_code = request.form.get('subject_code', '').strip()
            if not subject_name or not subject_code:
                flash('Please fill in all fields.', 'error')
            else:
                cursor.execute(
                    'INSERT INTO subjects (subject_name, subject_code) VALUES (%s, %s)',
                    (subject_name, subject_code)
                )
                conn.commit()
                flash('Subject added successfully.', 'success')
                return redirect(url_for('add_subject'))
        cursor.execute('SELECT * FROM subjects ORDER BY subject_id DESC')
        subjects = cursor.fetchall()
    except Error:
        flash('Unable to load subjects.', 'error')
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

    return render_template('add_subject.html', subjects=subjects)


@app.route('/admin/edit-subject/<int:subject_id>', methods=['GET', 'POST'])
@login_required(role='admin')
def edit_subject(subject_id):
    subject = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT * FROM subjects WHERE subject_id = %s', (subject_id,))
        subject = cursor.fetchone()
        if request.method == 'POST':
            subject_name = request.form.get('subject_name', '').strip()
            subject_code = request.form.get('subject_code', '').strip()
            if not subject_name or not subject_code:
                flash('Please fill in all fields.', 'error')
            else:
                cursor.execute(
                    'UPDATE subjects SET subject_name=%s, subject_code=%s WHERE subject_id=%s',
                    (subject_name, subject_code, subject_id)
                )
                conn.commit()
                flash('Subject updated.', 'success')
                return redirect(url_for('add_subject'))
    except Error:
        flash('Unable to update subject.', 'error')
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

    return render_template('add_subject.html', subject=subject)


@app.route('/admin/delete-subject/<int:subject_id>')
@login_required(role='admin')
def delete_subject(subject_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM marks WHERE subject_id = %s', (subject_id,))
        cursor.execute('DELETE FROM subjects WHERE subject_id = %s', (subject_id,))
        conn.commit()
        flash('Subject deleted successfully.', 'success')
    except Error:
        flash('Unable to delete subject.', 'error')
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

    return redirect(url_for('add_subject'))


@app.route('/admin/enter-mark', methods=['GET', 'POST'])
@login_required(role='admin')
def enter_marks():
    students = []
    subjects = []
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT student_id, name, register_number FROM students ORDER BY name')
        students = cursor.fetchall()
        cursor.execute('SELECT subject_id, subject_name, subject_code FROM subjects ORDER BY subject_name')
        subjects = cursor.fetchall()

        if request.method == 'POST':
            student_id = request.form.get('student_id')
            subject_id = request.form.get('subject_id')
            marks_value = request.form.get('marks')
            if not student_id or not subject_id or marks_value == '':
                flash('Please fill in all fields.', 'error')
            else:
                try:
                    marks_value = int(marks_value)
                    if marks_value < 0 or marks_value > 100:
                        raise ValueError
                    cursor.execute(
                        'SELECT id FROM marks WHERE student_id = %s AND subject_id = %s',
                        (student_id, subject_id)
                    )
                    existing = cursor.fetchone()
                    if existing:
                        cursor.execute(
                            'UPDATE marks SET marks = %s WHERE student_id = %s AND subject_id = %s',
                            (marks_value, student_id, subject_id)
                        )
                        flash('Marks updated successfully.', 'success')
                    else:
                        cursor.execute(
                            'INSERT INTO marks (student_id, subject_id, marks) VALUES (%s, %s, %s)',
                            (student_id, subject_id, marks_value)
                        )
                        flash('Marks entered successfully.', 'success')
                    conn.commit()
                    return redirect(url_for('enter_marks'))
                except ValueError:
                    flash('Marks must be a number between 0 and 100.', 'error')
    except Error:
        flash('Unable to load marks entry form.', 'error')
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

    return render_template('enter_marks.html', students=students, subjects=subjects)


@app.route('/admin/results')
@login_required(role='admin')
def results():
    results = []
    search = request.args.get('search', '').strip()
    top_grade = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT student_id, name, register_number FROM students ORDER BY name')
        students = cursor.fetchall()
        for student in students:
            if search and search.lower() not in student['register_number'].lower():
                continue
            cursor.execute(
                'SELECT subjects.subject_name, marks.marks FROM marks '
                'JOIN subjects ON marks.subject_id = subjects.subject_id '
                'WHERE marks.student_id = %s',
                (student['student_id'],)
            )
            marks = cursor.fetchall()
            if not marks:
                continue
            total = sum(case['marks'] for case in marks)
            average = total / len(marks)
            failed = any(case['marks'] < 35 for case in marks)
            results.append({
                'student': student,
                'marks': marks,
                'total': total,
                'average': round(average, 2),
                'percentage': round(average, 2),
                'grade': calculate_grade(average),
                'status': 'FAIL' if failed else 'PASS'
            })

        if results:
            grade_order = ['FAIL', 'D', 'C', 'B', 'A', 'A+']
            top_grade = max(results, key=lambda item: grade_order.index(item['grade']))['grade']
    except Error:
        flash('Unable to load results.', 'error')
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

    return render_template('results.html', results=results, search=search, top_grade=top_grade)


@app.route('/admin/innovation')
@login_required(role='admin')
def innovation():
    return render_template('innovation.html')


if __name__ == '__main__':
    app.run(debug=True)
