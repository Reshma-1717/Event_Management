from werkzeug.security import generate_password_hash

from .extensions import db
from .models import Branch, Department, Role, User
from .utils import (
    ROLE_COLLEGE_ADMIN,
    ROLE_DEPT_COORDINATOR,
    ROLE_FACULTY_COORDINATOR,
    ROLE_STUDENT,
    ROLE_STUDENT_ORGANIZER,
    ROLE_SUPER_ADMIN,
)


def seed_basics() -> None:
    if Role.query.first() is not None:
        return

    roles_data = [
        (ROLE_SUPER_ADMIN, "Super Admin", "Full platform configuration and role control."),
        (ROLE_COLLEGE_ADMIN, "College Admin", "Campus-wide administration and departments."),
        (ROLE_FACULTY_COORDINATOR, "Faculty Coordinator", "Faculty oversight for campus events."),
        (ROLE_DEPT_COORDINATOR, "Department Event Coordinator", "Department-level event coordination."),
        (ROLE_STUDENT_ORGANIZER, "Student Organizer", "Student organizer account for technical fests."),
        (ROLE_STUDENT, "Student / Participant", "Student account for joining campus events."),
    ]
    role_map = {}
    for name, label, desc in roles_data:
        r = Role(name=name, label=label, description=desc)
        db.session.add(r)
        role_map[name] = r
    db.session.flush()

    departments_spec = [
        ("CSE", "Computer Science and Engineering", "Dr. V. Ram Chandran Bhatt", "ACM & ACM-W Student Chapter", "SPARDHA", [("CSE-CORE", "B.Tech Computer Science and Engineering")]),
        ("CSE-AIML", "CSE - Artificial Intelligence and Machine Learning (CSM)", "Dr. K. Suresh Babu", "ACM / AI & ML Guild", "SPARDHA", [("AIML", "B.Tech CSE (AI & ML)")]),
        ("CSE-AIDS", "CSE - Artificial Intelligence and Data Science (AID)", "Dr. T. Sudhir", "ACM / Data Science Chapter", "SPARDHA", [("AIDS", "B.Tech CSE (AI & DS)")]),
        ("IT", "Information Technology", "Dr. A. Kalavathi", "ACM & IT Innovation Cell", "SPARDHA / AAVEGA", [("IT-CORE", "B.Tech Information Technology")]),
        ("CIC", "CSE - IoT & Cyber Security incl. Blockchain (CIC)", "Dr. M. R. N. Tagore", "ACM Cyber & Blockchain Cell", "SPARDHA", [("CIC-CORE", "B.Tech CSE (IoT & Cyber Security)")]),
        ("CSO", "CSE - Internet of Things (CSO)", "Dr. Ch. V. Suresh", "ACM & IoT Makers Club", "SPARDHA", [("CSO-CORE", "B.Tech CSE (IoT)")]),
        ("ECE", "Electronics and Communication Engineering", "Dr. M. Yaswanth Bhanumurthy", "IETE Student Forum", "AIKYA", [("ECE-CORE", "B.Tech Electronics & Communication")]),
        ("EEE", "Electrical and Electronics Engineering", "Dr. A. V. Naresh Babu", "IEI Student Chapter", "EXOUSIA", [("EEE-CORE", "B.Tech Electrical & Electronics")]),
        ("MECH", "Mechanical Engineering", "Dr. T. Srinivasa Rao", "Mechanical Engineering Student Chapter", "AMEYA", [("MECH-CORE", "B.Tech Mechanical Engineering")]),
        ("CIVIL", "Civil Engineering", "Dr. T. Sreedhar Babu", "Civil Engineering Association", "Prayukti", [("CIVIL-CORE", "B.Tech Civil Engineering")]),
    ]
    dept_map = {}
    branch_map = {}
    for code, name, hod, chapter, fest, branches in departments_spec:
        dept = Department(
            code=code,
            name=name,
            hod_name=hod,
            chapter_name=chapter,
            flagship_fest=fest,
            is_active=True,
        )
        db.session.add(dept)
        db.session.flush()
        dept_map[code] = dept
        for b_code, b_name in branches:
            br = Branch(department_id=dept.id, code=b_code, name=b_name, is_active=True)
            db.session.add(br)
            db.session.flush()
            branch_map[b_code] = br

    sample_users = [
        ("College Admin", "admin@vvitu.ac.in", "Admin@123", ROLE_COLLEGE_ADMIN, "CSE", "CSE-CORE", "Staff", "A", "VVITU-ADM-01"),
        ("Badrinath Goli", "student@vvitu.ac.in", "Student@123", ROLE_STUDENT, "CSE", "CSE-CORE", "3rd Year", "B", "24BQ1A0512"),
    ]
    for full_name, email, pw, role_name, d_code, b_code, year, sec, sid in sample_users:
        db.session.add(
            User(
                full_name=full_name,
                email=email,
                password_hash=generate_password_hash(pw),
                role_id=role_map[role_name].id,
                department_id=dept_map[d_code].id,
                branch_id=branch_map[b_code].id,
                academic_year=year,
                section=sec,
                student_id=sid,
                is_active=True,
            )
        )

    db.session.commit()
