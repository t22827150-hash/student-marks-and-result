CREATE DATABASE IF NOT EXISTS student_results_db;
USE student_results_db;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    role ENUM('admin', 'student') NOT NULL
);

CREATE TABLE IF NOT EXISTS students (
    student_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    register_number VARCHAR(100) NOT NULL UNIQUE,
    department VARCHAR(100) NOT NULL,
    class VARCHAR(100) NOT NULL,
    email VARCHAR(150),
    phone VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS subjects (
    subject_id INT AUTO_INCREMENT PRIMARY KEY,
    subject_name VARCHAR(150) NOT NULL,
    subject_code VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS marks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    subject_id INT NOT NULL,
    marks INT NOT NULL,
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES subjects(subject_id) ON DELETE CASCADE,
    UNIQUE KEY student_subject_unique (student_id, subject_id)
);

INSERT IGNORE INTO users (username, password, role) VALUES
('admin', '$2b$12$KIXh2t8d4Jo4BfX3rKgk2u0g8cHwr7rNRDU1JN7IwBqEiu3cwXKka', 'admin');

INSERT IGNORE INTO students (name, register_number, department, class, email, phone) VALUES
('Student One', 'STU1001', 'Science', 'Class 10', 'student1@example.com', '1234567890');

INSERT IGNORE INTO users (username, password, role) VALUES
('STU1001', '$2b$12$KIXh2t8d4Jo4BfX3rKgk2u0g8cHwr7rNRDU1JN7IwBqEiu3cwXKka', 'student');

INSERT IGNORE INTO subjects (subject_name, subject_code) VALUES
('Mathematics', 'MATH101'),
('English', 'ENG102'),
('Science', 'SCI103');
