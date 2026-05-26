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
    
    print("=== STUDENTS ===")
    cursor.execute("SELECT * FROM students")
    for row in cursor.fetchall():
        print(row)
    
    print("\n=== SUBJECTS ===")
    cursor.execute("SELECT * FROM subjects")
    for row in cursor.fetchall():
        print(row)
    
    cursor.close()
    conn.close()
    
except Error as e:
    print(f"ERROR: {e}")
