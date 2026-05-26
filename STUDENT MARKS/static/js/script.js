document.addEventListener('DOMContentLoaded', function () {
    const studentSearch = document.getElementById('studentSearch');
    const studentsTable = document.getElementById('studentsTable');

    if (studentSearch && studentsTable) {
        studentSearch.addEventListener('input', function () {
            const filter = studentSearch.value.toLowerCase();
            const rows = studentsTable.querySelectorAll('tbody tr');
            rows.forEach(row => {
                const name = row.children[1].textContent.toLowerCase();
                const register = row.children[2].textContent.toLowerCase();
                const show = name.includes(filter) || register.includes(filter);
                row.style.display = show ? '' : 'none';
            });
        });
    }
});
