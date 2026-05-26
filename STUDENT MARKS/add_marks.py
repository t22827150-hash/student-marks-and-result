import mysql.connector
from mysql.connector import Error

DB_CONFIG = {
    'host': 'localhost',
    'user': 'appuser',
    'password': 'password',
    'database': 'student_results_db'
}

try:
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor(dictionary=True)
    
    # Get all students and subjects
    cursor.execute("SELECT student_id FROM students")
    students = cursor.fetchall()
    
    cursor.execute("SELECT subject_id FROM subjects")
    subjects = cursor.fetchall()
    
    print(f"Found {len(students)} students and {len(subjects)} subjects")
    
    # Insert marks for each student-subject combination
    marks_data = [
        (1, 1, 85),
        (1, 2, 90),
        (1, 3, 78),
        (1, 8, 88),
        (5, 1, 92),
        (5, 2, 87),
        (5, 3, 95),
        (5, 8, 89),
        (6, 1, 76),
        (6, 2, 82),
        (6, 3, 88),
        (6, 8, 79),
        (7, 1, 88),
        (7, 2, 91),
        (7, 3, 85),
        (7, 8, 93),
    ]
    
    # Clear existing marks first
    cursor.execute("DELETE FROM marks")
    
    # Insert marks
    for student_id, subject_id, marks in marks_data:
        cursor.execute(
            "INSERT INTO marks (student_id, subject_id, marks) VALUES (%s, %s, %s)",
            (student_id, subject_id, marks)
        )
    
    conn.commit()
    print(f"Successfully inserted {len(marks_data)} mark records")
    
    # Verify
    cursor.execute("SELECT COUNT(*) as total FROM marks")
    result = cursor.fetchone()
    print(f"Total marks in database: {result['total']}")
    
    cursor.close()
    conn.close()
    print("MARKS ADDED SUCCESSFULLY")
    
except Error as e:
    print(f"ERROR: {e}")
