from datetime import datetime, timedelta, timezone

from werkzeug.security import generate_password_hash

from .extensions import db
from .models import Approval, Branch, Department, Event, EventCategory, Role, User
from .utils import (
    ROLE_COLLEGE_ADMIN,
    ROLE_DEPT_COORDINATOR,
    ROLE_FACULTY_COORDINATOR,
    ROLE_STUDENT,
    ROLE_STUDENT_ORGANIZER,
    ROLE_SUPER_ADMIN,
)


def seed_basics() -> None:
    if Role.query.first() is None:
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
            ("Dr. K. Suresh Babu", "faculty@vvitu.ac.in", "Faculty@123", ROLE_FACULTY_COORDINATOR, "CSE-AIML", "AIML", "Faculty", "A", "VVITU-FAC-04"),
            ("Ananya Sharma", "organizer@vvitu.ac.in", "Organizer@123", ROLE_STUDENT_ORGANIZER, "CSE", "CSE-CORE", "3rd Year", "A", "24BQ1A0504"),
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
        db.session.flush()

    if EventCategory.query.first() is None:
        categories_spec = [
            ("technical-fest", "Technical Fest", "Flagship department and campus-wide engineering fests."),
            ("hackathon", "Hackathon", "24-hour and 36-hour team coding and product sprints."),
            ("workshop", "Workshop", "Hands-on technical labs, toolchains, and bootcamps."),
            ("seminar", "Seminar & Guest Lecture", "Industry expert talks and research colloquiums."),
            ("coding-contest", "Coding Contest", "Competitive programming and algorithmic challenges."),
            ("cultural", "Cultural Event", "Music, dance, theatre, and VIVA-VVIT showcases."),
            ("sports", "Sports & Athletics", "Inter-department tournaments and annual athletics."),
            ("innovation", "Innovation & Entrepreneurship", "Startup pitch decks, INNOSPIRIT, and ideation."),
            ("club-activity", "Student Club Activity", "ACM, IEEE, IETE, and department chapter meetups."),
            ("social-welfare", "Social Welfare & NSS", "Community outreach, blood camps, and sustainability drives."),
            ("symposium", "Symposium & Paper Presentation", "Technical paper presentations and poster expos."),
            ("sac-initiative", "SAC Council Initiative", "Student Activity Council governance and campus programs."),
        ]
        cat_map = {}
        for slug, name, desc in categories_spec:
            cat = EventCategory(slug=slug, name=name, description=desc, is_active=True)
            db.session.add(cat)
            cat_map[slug] = cat
        db.session.flush()

        organizer = User.query.filter_by(email="organizer@vvitu.ac.in").first() or User.query.first()
        faculty = User.query.filter_by(email="faculty@vvitu.ac.in").first() or organizer
        cse = Department.query.filter_by(code="CSE").first()
        cse_branch = Branch.query.filter_by(code="CSE-CORE").first()
        ece = Department.query.filter_by(code="ECE").first()
        now = datetime.now(timezone.utc)

        if organizer and cse:
            seeded_events = [
                {
                    "title": "SPARDHA 24-Hour Smart Campus Hackathon",
                    "slug": "spardha-24h-smart-campus-hackathon",
                    "summary": "Build AI, IoT, and civic-tech prototypes with mentorship from VVITU ACM Chapter.",
                    "description": "Flagship SPARDHA hackathon bringing student teams together across CSE, AI & ML, AI & DS, IT, CIC, and CSO to solve real campus and regional challenges.",
                    "category_id": cat_map["hackathon"].id,
                    "department_id": cse.id,
                    "branch_id": cse_branch.id if cse_branch else None,
                    "scope": "multi_department",
                    "allowed_department_codes": "CSE,CSE-AIML,CSE-AIDS,IT,CIC,CSO",
                    "sac_council": "Technical",
                    "participation_mode": "team",
                    "min_team_size": 2,
                    "max_team_size": 4,
                    "max_participants": 200,
                    "venue": "VVITU Innovation Block & Central Auditorium",
                    "start_at": now + timedelta(days=10),
                    "end_at": now + timedelta(days=11),
                    "registration_deadline": now + timedelta(days=8),
                    "status": "registration_open",
                    "created_by_id": organizer.id,
                    "approved_by_id": faculty.id if faculty else None,
                    "approval_remarks": "Approved for SPARDHA flagship schedule. Lab power backup confirmed.",
                },
                {
                    "title": "AIKYA Embedded Systems & Edge AI Workshop",
                    "slug": "aikya-embedded-systems-edge-ai-workshop",
                    "summary": "Hands-on microcontroller and TinyML deployment workshop hosted by IETE Student Forum.",
                    "description": "One-day practical bootcamp covering ESP32 sensor pipelines, Edge Impulse models, and hardware debugging for ECE and allied streams.",
                    "category_id": cat_map["workshop"].id,
                    "department_id": ece.id if ece else cse.id,
                    "branch_id": None,
                    "scope": "department_specific",
                    "allowed_department_codes": "ECE",
                    "sac_council": "Academics",
                    "participation_mode": "solo",
                    "min_team_size": 1,
                    "max_team_size": 1,
                    "max_participants": 90,
                    "venue": "ECE Embedded Systems Lab - Block C",
                    "start_at": now + timedelta(days=15),
                    "end_at": now + timedelta(days=15, hours=6),
                    "registration_deadline": now + timedelta(days=13),
                    "status": "published",
                    "created_by_id": organizer.id,
                    "approved_by_id": faculty.id if faculty else None,
                    "approval_remarks": "Approved with lab safety and kit allocation.",
                },
                {
                    "title": "VIVA-VVIT Annual Cultural & Literary Showcase",
                    "slug": "viva-vvit-annual-cultural-literary-showcase",
                    "summary": "University-wide music, classical dance, debate, and theatre auditions for VIVA-VVIT.",
                    "description": "Open across all VVITU departments and inter-college invitees under the SAC Events & Cultural Council.",
                    "category_id": cat_map["cultural"].id,
                    "department_id": None,
                    "branch_id": None,
                    "scope": "inter_college",
                    "allowed_department_codes": "",
                    "sac_council": "Events",
                    "participation_mode": "both",
                    "min_team_size": 1,
                    "max_team_size": 8,
                    "max_participants": 400,
                    "venue": "VVITU Open Air Theatre",
                    "start_at": now + timedelta(days=22),
                    "end_at": now + timedelta(days=23),
                    "registration_deadline": now + timedelta(days=19),
                    "status": "pending_approval",
                    "created_by_id": organizer.id,
                    "approved_by_id": None,
                    "approval_remarks": "",
                },
            ]
            for item in seeded_events:
                ev = Event(**item)
                db.session.add(ev)
                db.session.flush()
                if ev.approved_by_id:
                    db.session.add(
                        Approval(
                            event_id=ev.id,
                            reviewer_id=ev.approved_by_id,
                            action="approved",
                            remarks=ev.approval_remarks,
                        )
                    )
                else:
                    db.session.add(
                        Approval(
                            event_id=ev.id,
                            reviewer_id=organizer.id,
                            action="submitted",
                            remarks="Submitted for faculty review.",
                        )
                    )

    db.session.commit()
