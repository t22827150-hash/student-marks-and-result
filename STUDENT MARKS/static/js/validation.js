document.addEventListener('DOMContentLoaded', function () {
    const studentForm = document.getElementById('studentForm');
    const subjectForm = document.getElementById('subjectForm');
    const marksForm = document.getElementById('marksForm');
    const loginForm = document.getElementById('loginForm');

    if (studentForm) {
        studentForm.addEventListener('submit', function (event) {
            const name = studentForm.name.value.trim();
            const register = studentForm.register_number.value.trim();
            const department = studentForm.department.value.trim();
            const studentClass = studentForm.student_class.value.trim();
            if (!name || !register || !department || !studentClass) {
                event.preventDefault();
                alert('Please complete all required student fields.');
            }
        });
    }

    if (subjectForm) {
        subjectForm.addEventListener('submit', function (event) {
            const name = subjectForm.subject_name.value.trim();
            const code = subjectForm.subject_code.value.trim();
            if (!name || !code) {
                event.preventDefault();
                alert('Please complete all required subject fields.');
            }
        });
    }

    if (marksForm) {
        marksForm.addEventListener('submit', function (event) {
            const marks = marksForm.marks.value.trim();
            if (marks === '' || isNaN(marks) || marks < 0 || marks > 100) {
                event.preventDefault();
                alert('Please enter marks between 0 and 100.');
            }
        });
    }

    if (loginForm) {
        loginForm.addEventListener('submit', function (event) {
            const username = loginForm.username.value.trim();
            const password = loginForm.password.value.trim();
            if (!username || !password) {
                event.preventDefault();
                alert('Please enter both username and password.');
            }
        });
    }
});
