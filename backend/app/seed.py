from werkzeug.security import generate_password_hash

from .extensions import get_db
from .models import (
    COL_APPROVALS,
    COL_ATTENDANCE,
    COL_AUDIT_LOGS,
    COL_BRANCHES,
    COL_CATEGORIES,
    COL_DEPARTMENTS,
    COL_EVENT_ORGANIZERS,
    COL_EVENTS,
    COL_FACULTY_COORDS,
    COL_GALLERIES,
    COL_NOTIFICATIONS,
    COL_REGISTRATIONS,
    COL_ROLES,
    COL_SETTINGS,
    COL_TEAM_MEMBERS,
    COL_TEAMS,
    COL_USERS,
    ensure_indexes,
    next_seq,
    utcnow,
)
from .utils import (
    ROLE_COLLEGE_ADMIN,
    ROLE_DEPT_COORDINATOR,
    ROLE_FACULTY_COORDINATOR,
    ROLE_STUDENT,
    ROLE_STUDENT_ORGANIZER,
    ROLE_SUPER_ADMIN,
    generate_qr_base64,
    slugify,
)


# Seed initial VVITU roles, departments, branches, categories, demo accounts, campus events, and settings.
def seed_all(mdb=None) -> None:
    db = mdb if mdb is not None else get_db()
    ensure_indexes(db)
    if db[COL_ROLES].find_one() is not None:
        return

    roles_data = [
        (ROLE_SUPER_ADMIN, "Super Admin", "Full platform control, admin management, settings, and audit logs."),
        (ROLE_COLLEGE_ADMIN, "College Admin", "Campus-wide analytics, approvals, user/department management, and reports."),
        (ROLE_FACULTY_COORDINATOR, "Faculty Coordinator", "Review event proposals, approve/reject events, and assign organizers."),
        (ROLE_DEPT_COORDINATOR, "Department Event Coordinator", "Coordinate department-level events, approvals, and reports."),
        (ROLE_STUDENT_ORGANIZER, "Student Organizer", "Propose events, manage assigned participants, attendance verification, and highlights."),
        (ROLE_STUDENT, "Student / Participant", "Discover events, register solo or in teams, and receive email/site confirmations."),
    ]
    role_map = {}
    for name, label, desc in roles_data:
        r = {"id": next_seq(COL_ROLES, db), "name": name, "label": label, "description": desc}
        db[COL_ROLES].insert_one(r)
        role_map[name] = r

    departments_spec = [
        ("CSE", "Computer Science and Engineering", "Dr. V. Ram Chandran Bhatt", "ACM & ACM-W Student Chapter", "SPARDHA", [("CSE-CORE", "B.Tech Computer Science and Engineering")]),
        ("CSE-AIML", "CSE – Artificial Intelligence and Machine Learning (CSM)", "Dr. K. Suresh Babu", "ACM / AI & ML Guild", "SPARDHA", [("AIML", "B.Tech CSE (AI & ML)")]),
        ("CSE-AIDS", "CSE – Artificial Intelligence and Data Science (AID)", "Dr. T. Sudhir", "ACM / Data Science Chapter", "SPARDHA", [("AIDS", "B.Tech CSE (AI & DS)")]),
        ("IT", "Information Technology", "Dr. A. Kalavathi", "ACM & IT Innovation Cell", "SPARDHA / AAVEGA", [("IT-CORE", "B.Tech Information Technology")]),
        ("CIC", "CSE – IoT & Cyber Security incl. Blockchain (CIC)", "Dr. M. R. N. Tagore", "ACM Cyber & Blockchain Cell", "SPARDHA", [("CIC-CORE", "B.Tech CSE (IoT & Cyber Security)")]),
        ("CSO", "CSE – Internet of Things (CSO)", "Dr. Ch. V. Suresh", "ACM & IoT Makers Club", "SPARDHA", [("CSO-CORE", "B.Tech CSE (IoT)")]),
        ("ECE", "Electronics and Communication Engineering", "Dr. M. Yaswanth Bhanumurthy", "IETE Student Forum", "AIKYA", [("ECE-CORE", "B.Tech Electronics & Communication")]),
        ("EEE", "Electrical and Electronics Engineering", "Dr. A. V. Naresh Babu", "IEI Student Chapter", "EXOUSIA", [("EEE-CORE", "B.Tech Electrical & Electronics")]),
        ("MECH", "Mechanical Engineering", "Dr. T. Srinivasa Rao", "Mechanical Engineering Student Chapter", "AMEYA", [("MECH-CORE", "B.Tech Mechanical Engineering")]),
        ("CIVIL", "Civil Engineering", "Dr. T. Sreedhar Babu", "Civil Engineering Association", "Prayukti", [("CIVIL-CORE", "B.Tech Civil Engineering")]),
    ]
    dept_map = {}
    branch_map = {}
    for code, name, hod, chapter, fest, branches in departments_spec:
        dept = {
            "id": next_seq(COL_DEPARTMENTS, db),
            "code": code,
            "name": name,
            "hod_name": hod,
            "chapter_name": chapter,
            "flagship_fest": fest,
            "is_active": True,
            "created_at": utcnow(),
        }
        db[COL_DEPARTMENTS].insert_one(dept)
        dept_map[code] = dept
        for b_code, b_name in branches:
            br = {
                "id": next_seq(COL_BRANCHES, db),
                "department_id": dept["id"],
                "code": b_code,
                "name": b_name,
                "is_active": True,
            }
            db[COL_BRANCHES].insert_one(br)
            branch_map[b_code] = br

    categories_list = [
        "Technical Fests",
        "Hackathons",
        "Coding Competitions",
        "Workshops",
        "Seminars",
        "Project Expos",
        "Cultural Events",
        "Sports Events",
        "Entrepreneurship Events",
        "Club Activities",
        "Department Events",
        "National and International Celebrations",
    ]
    cat_map = {}
    for cname in categories_list:
        cat = {"id": next_seq(COL_CATEGORIES, db), "name": cname, "slug": slugify(cname)}
        db[COL_CATEGORIES].insert_one(cat)
        cat_map[cname] = cat

    users_spec = [
        ("Super Admin", "superadmin@vvitu.ac.in", "SuperAdmin@123", ROLE_SUPER_ADMIN, "CSE", "CSE-CORE", "Staff", "A", "VVITU-SA-01", "+91-9848011101"),
        ("College Admin", "admin@vvitu.ac.in", "Admin@123", ROLE_COLLEGE_ADMIN, "CSE", "CSE-CORE", "Staff", "A", "VVITU-ADM-01", "+91-9876543210"),
        ("Dr. Giri Babu Kande", "faculty@vvitu.ac.in", "Faculty@123", ROLE_FACULTY_COORDINATOR, "ECE", "ECE-CORE", "Faculty", "A", "VVITU-FAC-01", "+91-9848022202"),
        ("Dr. K. Suresh Babu", "deptcoord@vvitu.ac.in", "DeptCoord@123", ROLE_DEPT_COORDINATOR, "CSE-AIML", "AIML", "Faculty", "A", "VVITU-DC-01", "+91-9848033303"),
        ("Student Organizer", "organizer@vvitu.ac.in", "Organizer@123", ROLE_STUDENT_ORGANIZER, "CSE", "CSE-CORE", "4th Year", "A", "23BQ1A0501", "+91-9876501234"),
        ("Badrinath Goli", "student@vvitu.ac.in", "Student@123", ROLE_STUDENT, "CSE", "CSE-CORE", "3rd Year", "B", "24BQ1A0512", "+91-9811122233"),
        ("Lokesh Chappa", "lokesh@vvitu.ac.in", "Student@123", ROLE_STUDENT_ORGANIZER, "ECE", "ECE-CORE", "3rd Year", "A", "24BQ1A0418", "+91-9811144455"),
        ("Tejaswini Kakani", "tejaswini@vvitu.ac.in", "Student@123", ROLE_STUDENT, "IT", "IT-CORE", "3rd Year", "A", "24BQ1A1209", "+91-9811166677"),
    ]
    user_map = {}
    for full_name, email, pw, role_name, d_code, b_code, year, sec, sid, phone in users_spec:
        u = {
            "id": next_seq(COL_USERS, db),
            "full_name": full_name,
            "email": email,
            "password_hash": generate_password_hash(pw),
            "role_id": role_map[role_name]["id"],
            "department_id": dept_map[d_code]["id"],
            "branch_id": branch_map[b_code]["id"],
            "academic_year": year,
            "section": sec,
            "student_id": sid,
            "phone": phone,
            "is_active": True,
            "reset_token_hash": None,
            "reset_token_expires": None,
            "created_at": utcnow(),
        }
        db[COL_USERS].insert_one(u)
        user_map[email] = u

    events_spec = [
        {
            "title": "SPARDHA – ACM National Technical Fest",
            "description": "Flagship computing technical fest hosted by the ACM & ACM-W Student Chapter featuring CodeVerse, Prompt Realm, Tech Thesis, and hardware-software sprints.",
            "banner_url": "/assets/acm-vvitu.png",
            "category": "Technical Fests",
            "dept": "CSE",
            "branches": "CSE, IT, CSE-AIML, CSE-AIDS, CIC, CSO, AI & ML, AI & DS",
            "scope": "multi_department",
            "club": "ACM & ACM-W Student Chapter",
            "date": "2026-02-20",
            "start": "09:30",
            "end": "17:00",
            "venue": "VVITU Main Auditorium & Computing Block",
            "cap": 260,
            "ptype": "individual",
            "tmin": 1,
            "tmax": 1,
            "contact": "acm@vvitu.ac.in | Badrinath Goli, Tejaswini Kakani",
            "rules": "Carry valid VVITU Student ID. Free registration for all students.",
            "eligibility": "Open to CSE, IT, AI & ML, AI & DS, CIC, and CSO students.",
            "status": "registration_open",
            "featured": True,
            "created_by": "organizer@vvitu.ac.in",
            "faculty": "deptcoord@vvitu.ac.in",
            "organizers": [("organizer@vvitu.ac.in", "Lead Coordinator")],
        },
        {
            "title": "AI & DS Data Science Datathon (SPARDHA Track)",
            "description": "Department-specific applied machine learning, exploratory data analysis, and predictive modeling challenge for AI & Data Science students.",
            "banner_url": "/assets/acm-vvitu.png",
            "category": "Department Events",
            "dept": "CSE-AIDS",
            "branches": "CSE-AIDS, AI & DS",
            "scope": "department",
            "club": "ACM / Data Science Chapter",
            "date": "2026-02-24",
            "start": "09:30",
            "end": "16:30",
            "venue": "AI & DS Analytics Lab",
            "cap": 140,
            "ptype": "team",
            "tmin": 2,
            "tmax": 4,
            "contact": "aids@vvitu.ac.in | HOD: Dr. T. Sudhir",
            "rules": "Teams of 2–4 students. Python notebooks and evaluation metrics provided.",
            "eligibility": "CSE (AI & DS) students.",
            "status": "registration_open",
            "featured": False,
            "created_by": "organizer@vvitu.ac.in",
            "faculty": "deptcoord@vvitu.ac.in",
            "organizers": [("organizer@vvitu.ac.in", "DS Track Coordinator")],
        },
        {
            "title": "Prompt Realm & GenAI Studio (CSM Branch)",
            "description": "Branch-specific generative AI and neural engineering challenge organized for CSE (AI & ML) students under the ACM AI & ML Guild.",
            "banner_url": "/assets/acm-vvitu.png",
            "category": "Hackathons",
            "dept": "CSE-AIML",
            "branches": "CSE-AIML, AI & ML",
            "scope": "branch",
            "club": "ACM / AI & ML Guild",
            "date": "2026-02-27",
            "start": "10:00",
            "end": "16:30",
            "venue": "Computing Innovation Arena",
            "cap": 150,
            "ptype": "individual",
            "tmin": 1,
            "tmax": 1,
            "contact": "aiml@vvitu.ac.in | HOD: Dr. K. Suresh Babu",
            "rules": "Individual problem-solving rounds on prompt design and model evaluation.",
            "eligibility": "CSE (AI & ML) students.",
            "status": "registration_open",
            "featured": False,
            "created_by": "organizer@vvitu.ac.in",
            "faculty": "deptcoord@vvitu.ac.in",
            "organizers": [("organizer@vvitu.ac.in", "AI Guild Coordinator")],
        },
        {
            "title": "INNOSPIRIT – University Innovation Hackathon",
            "description": "24-hour inter-branch university hackathon organized by Entrepreneurship Council and IIC to solve campus sustainability, agritech, and smart systems challenges.",
            "banner_url": "/assets/innospirit.png",
            "category": "Hackathons",
            "dept": None,
            "branches": "All Branches",
            "scope": "college_wide",
            "club": "Institution's Innovation Council (IIC) & Entrepreneurship Council",
            "date": "2026-03-14",
            "start": "08:30",
            "end": "20:00",
            "venue": "CSE & AI Innovation Arena",
            "cap": 180,
            "ptype": "team",
            "tmin": 2,
            "tmax": 4,
            "contact": "iic@vvitu.ac.in | Reddem Sri Sowmya Reddy, Yeshitha Battu",
            "rules": "Teams of 2–4 students. Zero entry fee.",
            "eligibility": "All VVITU B.Tech & M.Tech students.",
            "status": "registration_open",
            "featured": True,
            "created_by": "organizer@vvitu.ac.in",
            "faculty": "faculty@vvitu.ac.in",
            "organizers": [("organizer@vvitu.ac.in", "Hackathon Lead")],
        },
        {
            "title": "AIKYA – ECE Technical Fest & 10 Spot Events",
            "description": "ECE department technical festival by the IETE Student Forum featuring circuit debugging, embedded IoT prototyping, paper presentations, and 10 spot events.",
            "banner_url": "/assets/aikya-ece.png",
            "category": "Department Events",
            "dept": "ECE",
            "branches": "ECE, EEE",
            "scope": "department",
            "club": "IETE Student Forum",
            "date": "2026-03-05",
            "start": "09:00",
            "end": "17:00",
            "venue": "APJ Abdul Kalam Seminar Hall",
            "cap": 240,
            "ptype": "individual",
            "tmin": 1,
            "tmax": 1,
            "contact": "iete@vvitu.ac.in | Lokesh Chappa, Harsha Vardhan | HOD: Dr. M. Yaswanth Bhanumurthy",
            "rules": "Bring lab calculators and student ID cards.",
            "eligibility": "ECE and allied circuit branches.",
            "status": "registration_open",
            "featured": True,
            "created_by": "lokesh@vvitu.ac.in",
            "faculty": "faculty@vvitu.ac.in",
            "organizers": [("lokesh@vvitu.ac.in", "Spot Events Lead")],
        },
        {
            "title": "AAVEGA – IT Software & Web Engineering Meet",
            "description": "Departmental coding, full-stack web challenge, and database sprint organized for Information Technology students.",
            "banner_url": "/assets/acm-vvitu.png",
            "category": "Coding Competitions",
            "dept": "IT",
            "branches": "IT, CSE",
            "scope": "branch",
            "club": "ACM & IT Innovation Cell",
            "date": "2026-03-18",
            "start": "10:00",
            "end": "16:00",
            "venue": "IT Programming Lab",
            "cap": 160,
            "ptype": "individual",
            "tmin": 1,
            "tmax": 1,
            "contact": "it@vvitu.ac.in | HOD: Dr. A. Kalavathi",
            "rules": "Languages allowed: C++, Java, Python, TypeScript.",
            "eligibility": "IT and CSE students.",
            "status": "registration_open",
            "featured": False,
            "created_by": "organizer@vvitu.ac.in",
            "faculty": "deptcoord@vvitu.ac.in",
            "organizers": [("organizer@vvitu.ac.in", "IT Coding Lead")],
        },
        {
            "title": "CodeVerse & TCS CodeVita Prep Sprint",
            "description": "High-intensity algorithmic coding contest and placement problem-solving clinic across graphs, dynamic programming, and system design.",
            "banner_url": "/assets/acm-vvitu.png",
            "category": "Coding Competitions",
            "dept": "CSE",
            "branches": "CSE, IT, CSE-AIML, CSE-AIDS, CIC, CSO",
            "scope": "multi_department",
            "club": "ACM Student Chapter & Placement Cell",
            "date": "2026-03-22",
            "start": "10:00",
            "end": "16:00",
            "venue": "Computing Lab Complex 1 & 2",
            "cap": 200,
            "ptype": "individual",
            "tmin": 1,
            "tmax": 1,
            "contact": "coding@vvitu.ac.in",
            "rules": "Zero plagiarism tolerance. Free entry.",
            "eligibility": "2nd, 3rd, and 4th Year Engineering Students.",
            "status": "registration_open",
            "featured": False,
            "created_by": "organizer@vvitu.ac.in",
            "faculty": "deptcoord@vvitu.ac.in",
            "organizers": [("organizer@vvitu.ac.in", "Problem Setter")],
        },
        {
            "title": "EXOUSIA – EEE Smart Grids & Power Expo",
            "description": "EEE department technical fest by the IEI Student Chapter exploring big data analytics for smart electrical grids, EV powertrains, and microgrid systems.",
            "banner_url": "/assets/exousia-eee.jpg",
            "category": "Workshops",
            "dept": "EEE",
            "branches": "EEE, ECE",
            "scope": "department",
            "club": "IEI Student Chapter",
            "date": "2026-04-04",
            "start": "09:30",
            "end": "16:30",
            "venue": "Block B Seminar Hall",
            "cap": 150,
            "ptype": "individual",
            "tmin": 1,
            "tmax": 1,
            "contact": "iei@vvitu.ac.in | HOD: Dr. A. V. Naresh Babu",
            "rules": "Free participation for EEE and ECE students.",
            "eligibility": "EEE and ECE students.",
            "status": "registration_open",
            "featured": True,
            "created_by": "organizer@vvitu.ac.in",
            "faculty": "faculty@vvitu.ac.in",
            "organizers": [("organizer@vvitu.ac.in", "Workshop Coordinator")],
        },
        {
            "title": "AMEYA – Mechanical Auto Expo & Robotics Challenge",
            "description": "Mechanical Engineering flagship fest featuring CAD modeling, Iron Giants machinery showcase, Auto Expo, and inter-college robotics demos.",
            "banner_url": "/assets/ameya-mech.png",
            "category": "Project Expos",
            "dept": "MECH",
            "branches": "MECH, CIVIL, EEE, ECE",
            "scope": "inter_college",
            "club": "Mechanical Engineering Student Chapter & Robotics Club",
            "date": "2026-04-12",
            "start": "09:30",
            "end": "17:00",
            "venue": "Core Engineering Workshop Bay",
            "cap": 160,
            "ptype": "team",
            "tmin": 2,
            "tmax": 5,
            "contact": "ameya@vvitu.ac.in | HOD: Dr. T. Srinivasa Rao",
            "rules": "Teams of 2–5 students. Free entry.",
            "eligibility": "VVITU and visiting engineering college teams.",
            "status": "registration_open",
            "featured": True,
            "created_by": "organizer@vvitu.ac.in",
            "faculty": "faculty@vvitu.ac.in",
            "organizers": [("organizer@vvitu.ac.in", "Expo Coordinator")],
        },
        {
            "title": "Prayukti – Civil Engineering & R&B Conclave",
            "description": "Civil Engineering department fest combining Nirmadrashta structural modeling challenges and Roads & Buildings (R&B) field engineering seminar.",
            "banner_url": "/assets/prayukti-civil.jpg",
            "category": "Seminars",
            "dept": "CIVIL",
            "branches": "CIVIL",
            "scope": "department",
            "club": "Civil Engineering Association",
            "date": "2026-04-19",
            "start": "10:00",
            "end": "16:00",
            "venue": "Civil Seminar Hall",
            "cap": 130,
            "ptype": "individual",
            "tmin": 1,
            "tmax": 1,
            "contact": "civil@vvitu.ac.in | HOD: Dr. T. Sreedhar Babu",
            "rules": "Formal dress code for technical seminar session.",
            "eligibility": "Civil Engineering students.",
            "status": "registration_open",
            "featured": False,
            "created_by": "organizer@vvitu.ac.in",
            "faculty": "faculty@vvitu.ac.in",
            "organizers": [("organizer@vvitu.ac.in", "Event Coordinator")],
        },
        {
            "title": "CyberShield CTF & Blockchain Lab (CIC)",
            "description": "Department capture-the-flag cybersecurity competition and smart contract auditing clinic for CIC students.",
            "banner_url": "/assets/acm-vvitu.png",
            "category": "Coding Competitions",
            "dept": "CIC",
            "branches": "CIC, CSE, IT",
            "scope": "branch",
            "club": "ACM Cyber & Blockchain Cell",
            "date": "2026-04-25",
            "start": "10:00",
            "end": "16:00",
            "venue": "Cyber Security Lab",
            "cap": 120,
            "ptype": "team",
            "tmin": 2,
            "tmax": 3,
            "contact": "cic@vvitu.ac.in | HOD: Dr. M. R. N. Tagore",
            "rules": "Teams of 2–3 students.",
            "eligibility": "CIC, CSE, and IT students.",
            "status": "registration_open",
            "featured": False,
            "created_by": "organizer@vvitu.ac.in",
            "faculty": "deptcoord@vvitu.ac.in",
            "organizers": [("organizer@vvitu.ac.in", "CTF Lead")],
        },
        {
            "title": "Smart IoT Makers Hardware Sprint (CSO)",
            "description": "Sensor-to-cloud embedded systems prototype sprint hosted for CSE (IoT) students.",
            "banner_url": "/assets/acm-vvitu.png",
            "category": "Workshops",
            "dept": "CSO",
            "branches": "CSO, ECE",
            "scope": "department",
            "club": "ACM & IoT Makers Club",
            "date": "2026-05-02",
            "start": "09:30",
            "end": "16:30",
            "venue": "IoT Hardware Studio",
            "cap": 100,
            "ptype": "team",
            "tmin": 2,
            "tmax": 4,
            "contact": "cso@vvitu.ac.in | HOD: Dr. Ch. V. Suresh",
            "rules": "Hardware kits provided at lab.",
            "eligibility": "CSO and ECE students.",
            "status": "registration_open",
            "featured": False,
            "created_by": "organizer@vvitu.ac.in",
            "faculty": "deptcoord@vvitu.ac.in",
            "organizers": [("organizer@vvitu.ac.in", "IoT Lead")],
        },
        {
            "title": "VIVA-VVITU – Annual Technical & Cultural Fest",
            "description": "Grand annual campus celebration uniting music, classical dance, theatre, literary competitions, and technical showcases across VVITU Namburu.",
            "banner_url": "/assets/campus-aerial.jpg",
            "category": "Cultural Events",
            "dept": None,
            "branches": "All Branches",
            "scope": "college_wide",
            "club": "Student Activity Council (SAC)",
            "date": "2026-05-08",
            "start": "09:00",
            "end": "21:00",
            "venue": "Central Open Air Amphitheatre",
            "cap": 900,
            "ptype": "individual",
            "tmin": 1,
            "tmax": 1,
            "contact": "sac@vvitu.ac.in | Dr. Giri Babu Kande, Dr. M. V. R. Narasimhan",
            "rules": "College ID mandatory at Amphitheatre entry gates. Free student entry.",
            "eligibility": "All VVITU students & faculty.",
            "status": "registration_open",
            "featured": True,
            "created_by": "admin@vvitu.ac.in",
            "faculty": "faculty@vvitu.ac.in",
            "organizers": [("organizer@vvitu.ac.in", "SAC Coordinator")],
        },
        {
            "title": "Sports Day & JNTUK Basketball Selections",
            "description": "Annual athletics meet, JNTUK basketball selections, and inter-department sports championship organized by SAC Sports Council.",
            "banner_url": "/assets/councils/19-sports-council.jpg",
            "category": "Sports Events",
            "dept": None,
            "branches": "All Branches",
            "scope": "college_wide",
            "club": "Sports Council",
            "date": "2026-05-16",
            "start": "07:00",
            "end": "17:30",
            "venue": "VVITU Athletics Ground & Indoor Stadium",
            "cap": 500,
            "ptype": "team",
            "tmin": 2,
            "tmax": 11,
            "contact": "sports@vvitu.ac.in",
            "rules": "Proper sports kit required. Free entry.",
            "eligibility": "All VVITU enrolled students.",
            "status": "registration_open",
            "featured": False,
            "created_by": "organizer@vvitu.ac.in",
            "faculty": "faculty@vvitu.ac.in",
            "organizers": [("organizer@vvitu.ac.in", "Sports Council Lead")],
        },
        {
            "title": "BRIGADE – VVITU Ideathon & Startup Expo",
            "description": "Flagship Entrepreneurship Council ideathon and startup pitch competition helping student founders refine business models.",
            "banner_url": "/assets/councils/07-entrepreneurship-council.jpg",
            "category": "Entrepreneurship Events",
            "dept": None,
            "branches": "All Branches",
            "scope": "college_wide",
            "club": "Entrepreneurship Council",
            "date": "2026-05-20",
            "start": "09:30",
            "end": "16:30",
            "venue": "VVITU Innovation Center",
            "cap": 200,
            "ptype": "team",
            "tmin": 2,
            "tmax": 4,
            "contact": "ecell@vvitu.ac.in",
            "rules": "Teams of 2–4 students. Free entry.",
            "eligibility": "All VVITU students.",
            "status": "registration_open",
            "featured": True,
            "created_by": "organizer@vvitu.ac.in",
            "faculty": "faculty@vvitu.ac.in",
            "organizers": [("organizer@vvitu.ac.in", "Entrepreneurship Council")],
        },
        {
            "title": "Student Leadership Summit & SAC Conclave",
            "description": "Campus vision meet and Student Parliament hosted by the Presidential Council bringing all 21 SAC councils together.",
            "banner_url": "/assets/councils/01-presidential-council.jpg",
            "category": "Seminars",
            "dept": None,
            "branches": "All Branches",
            "scope": "college_wide",
            "club": "Presidential Council",
            "date": "2026-05-22",
            "start": "10:00",
            "end": "15:30",
            "venue": "VVITU Main Auditorium",
            "cap": 350,
            "ptype": "individual",
            "tmin": 1,
            "tmax": 1,
            "contact": "sac@vvitu.ac.in",
            "rules": "Open to SAC members, class representatives, and students.",
            "eligibility": "All VVITU students.",
            "status": "registration_open",
            "featured": False,
            "created_by": "admin@vvitu.ac.in",
            "faculty": "faculty@vvitu.ac.in",
            "organizers": [("organizer@vvitu.ac.in", "SAC Coordinator")],
        },
        {
            "title": "Infosys Workshop & Placement Preparation Programme",
            "description": "Mock interviews, resume building workshop, and recruitment readiness clinic led by the Training & Placement Council.",
            "banner_url": "/assets/councils/21-training-placement-council.jpg",
            "category": "Workshops",
            "dept": None,
            "branches": "All Branches",
            "scope": "college_wide",
            "club": "Training & Placement Council",
            "date": "2026-05-28",
            "start": "09:30",
            "end": "16:30",
            "venue": "Training & Placement Auditorium",
            "cap": 300,
            "ptype": "individual",
            "tmin": 1,
            "tmax": 1,
            "contact": "tpo@vvitu.ac.in",
            "rules": "Carry two printed copies of your resume.",
            "eligibility": "2nd, 3rd, and 4th Year B.Tech Students.",
            "status": "registration_open",
            "featured": False,
            "created_by": "organizer@vvitu.ac.in",
            "faculty": "faculty@vvitu.ac.in",
            "organizers": [("organizer@vvitu.ac.in", "T&P Coordinator")],
        },
        {
            "title": "IIC Startup Pitch & Entrepreneurship Conclave",
            "description": "Student startup pitch deck evaluation, UIF D-Challenge mentoring, and founder fireside chat.",
            "banner_url": "/assets/innospirit.png",
            "category": "Entrepreneurship Events",
            "dept": "CSE-AIDS",
            "branches": "All Branches",
            "scope": "college_wide",
            "club": "Institution's Innovation Council (IIC)",
            "date": "2026-05-24",
            "start": "10:00",
            "end": "16:30",
            "venue": "APJ Abdul Kalam Seminar Hall",
            "cap": 150,
            "ptype": "team",
            "tmin": 2,
            "tmax": 4,
            "contact": "iic@vvitu.ac.in",
            "rules": "Pitch limit: 7 minutes + 3 minutes Q&A.",
            "eligibility": "Open to all VVITU aspiring founders.",
            "status": "pending_approval",
            "featured": False,
            "created_by": "organizer@vvitu.ac.in",
            "faculty": "deptcoord@vvitu.ac.in",
            "organizers": [("organizer@vvitu.ac.in", "E-Cell Lead")],
        },
        {
            "title": "IEEE Cybersecurity & Cloud VPN Club Session",
            "description": "Hands-on club meetup covering network defense, VPN tunneling, and ethical security testing.",
            "banner_url": "/assets/campus-block.png",
            "category": "Club Activities",
            "dept": "IT",
            "branches": "All Branches",
            "scope": "college_wide",
            "club": "IEEE Student Branch",
            "date": "2026-06-02",
            "start": "14:00",
            "end": "17:00",
            "venue": "Computing Seminar Room 204",
            "cap": 120,
            "ptype": "individual",
            "tmin": 1,
            "tmax": 1,
            "contact": "ieee@vvitu.ac.in",
            "rules": "Bring personal laptop.",
            "eligibility": "All branches.",
            "status": "pending_approval",
            "featured": False,
            "created_by": "lokesh@vvitu.ac.in",
            "faculty": "faculty@vvitu.ac.in",
            "organizers": [("lokesh@vvitu.ac.in", "Club Moderator")],
        },
        {
            "title": "International Yoga Day & NSS Campus Wellness Drive",
            "description": "Morning yoga protocol session, wellness talk, and NSS blood donation & green campus plantation drive.",
            "banner_url": "/assets/campus-front.jpg",
            "category": "National and International Celebrations",
            "dept": None,
            "branches": "All Branches",
            "scope": "college_wide",
            "club": "NSS & NCC Units",
            "date": "2026-06-21",
            "start": "06:30",
            "end": "10:30",
            "venue": "Central Quadrangle Lawn",
            "cap": 600,
            "ptype": "individual",
            "tmin": 1,
            "tmax": 1,
            "contact": "nss@vvitu.ac.in",
            "rules": "Bring yoga mat and water bottle.",
            "eligibility": "Students, faculty, and staff.",
            "status": "registration_open",
            "featured": False,
            "created_by": "admin@vvitu.ac.in",
            "faculty": "faculty@vvitu.ac.in",
            "organizers": [("organizer@vvitu.ac.in", "NSS Student Lead")],
        },
        {
            "title": "Balotsav – Telugu Arts & Heritage Festival",
            "description": "Iconic cultural festival celebrating Telugu literature, music, theatre, and youth arts at VVITU Namburu.",
            "banner_url": "/assets/campus-aerial.jpg",
            "category": "Cultural Events",
            "dept": None,
            "branches": "All Branches",
            "scope": "college_wide",
            "club": "Student Activity Council (SAC)",
            "date": "Annual Edition",
            "start": "09:00",
            "end": "18:30",
            "venue": "Central Open Air Amphitheatre",
            "cap": 1000,
            "ptype": "individual",
            "tmin": 1,
            "tmax": 1,
            "contact": "sac@vvitu.ac.in",
            "rules": "Completed annual cultural showcase.",
            "eligibility": "All students.",
            "status": "completed",
            "featured": False,
            "highlights": "Over 900 attendees, 35 classical & folk performances, and 120 student volunteers.",
            "winners_summary": "1st Place Classical Dance: CSE Team | 1st Place Debate: ECE Team",
            "created_by": "admin@vvitu.ac.in",
            "faculty": "faculty@vvitu.ac.in",
            "organizers": [("organizer@vvitu.ac.in", "Cultural Lead")],
        },
        {
            "title": "Vivinya – IEEE Technical Symposium",
            "description": "IEEE Student Branch symposium on edge AI, VLSI trends, and student research paper awards.",
            "banner_url": "/assets/aikya-ece.png",
            "category": "Technical Fests",
            "dept": "ECE",
            "branches": "ECE, CSE, IT",
            "scope": "multi_department",
            "club": "IEEE Student Branch",
            "date": "Annual Edition",
            "start": "09:30",
            "end": "16:30",
            "venue": "VVITU Main Auditorium",
            "cap": 300,
            "ptype": "individual",
            "tmin": 1,
            "tmax": 1,
            "contact": "ieee@vvitu.ac.in",
            "rules": "Completed IEEE technical showcase.",
            "eligibility": "All engineering branches.",
            "status": "completed",
            "featured": False,
            "highlights": "42 technical papers presented and 4 keynote industry sessions.",
            "winners_summary": "Best Paper: Badrinath Goli (CSE) | Runner-Up: Lokesh Chappa (ECE)",
            "created_by": "lokesh@vvitu.ac.in",
            "faculty": "faculty@vvitu.ac.in",
            "organizers": [("lokesh@vvitu.ac.in", "IEEE Coordinator")],
        },
    ]

    event_objs = []
    for item in events_spec:
        ev = {
            "id": next_seq(COL_EVENTS, db),
            "title": item["title"],
            "slug": slugify(item["title"]),
            "description": item["description"],
            "banner_url": item["banner_url"],
            "category_id": cat_map[item["category"]]["id"],
            "organizing_department_id": dept_map[item["dept"]]["id"] if item["dept"] else None,
            "participating_branches": item["branches"],
            "scope": item["scope"],
            "organizing_club": item["club"],
            "event_date": item["date"],
            "start_time": item["start"],
            "end_time": item["end"],
            "venue": item["venue"],
            "reg_start_date": "",
            "reg_end_date": "",
            "capacity": item["cap"],
            "participation_type": item["ptype"],
            "team_min_size": item["tmin"],
            "team_max_size": item["tmax"],
            "fee": 0.0,
            "contact_info": item["contact"],
            "rules": item["rules"],
            "eligibility": item["eligibility"],
            "status": item["status"],
            "is_featured": item["featured"],
            "highlights": item.get("highlights", ""),
            "winners_summary": item.get("winners_summary", ""),
            "created_by_id": user_map[item["created_by"]]["id"],
            "created_at": utcnow(),
            "updated_at": utcnow(),
        }
        db[COL_EVENTS].insert_one(ev)
        event_objs.append(ev)

        if item.get("faculty"):
            fac_user = user_map[item["faculty"]]
            db[COL_FACULTY_COORDS].insert_one(
                {
                    "id": next_seq(COL_FACULTY_COORDS, db),
                    "event_id": ev["id"],
                    "user_id": fac_user["id"],
                    "department_id": ev["organizing_department_id"],
                }
            )
        for org_email, desig in item.get("organizers", []):
            db[COL_EVENT_ORGANIZERS].insert_one(
                {
                    "id": next_seq(COL_EVENT_ORGANIZERS, db),
                    "event_id": ev["id"],
                    "user_id": user_map[org_email]["id"],
                    "designation": desig,
                }
            )
        if item["status"] in ("registration_open", "published", "completed"):
            db[COL_APPROVALS].insert_one(
                {
                    "id": next_seq(COL_APPROVALS, db),
                    "event_id": ev["id"],
                    "reviewer_id": user_map["faculty@vvitu.ac.in"]["id"],
                    "decision": "approved",
                    "remarks": "Approved for VVITU academic calendar.",
                    "decided_at": utcnow(),
                }
            )

    student_user = user_map["student@vvitu.ac.in"]
    tejaswini_user = user_map["tejaswini@vvitu.ac.in"]
    org_user = user_map["organizer@vvitu.ac.in"]
    faculty_user = user_map["faculty@vvitu.ac.in"]

    reg_code_1 = "VVITU-REG-1001"
    qr_payload_1 = f"VVITU|REG|{reg_code_1}|EVENT:{event_objs[0]['id']}|USER:{student_user['id']}"
    db[COL_REGISTRATIONS].insert_one(
        {
            "id": next_seq(COL_REGISTRATIONS, db),
            "registration_code": reg_code_1,
            "event_id": event_objs[0]["id"],
            "user_id": student_user["id"],
            "team_id": None,
            "qr_payload": qr_payload_1,
            "qr_image_base64": generate_qr_base64(qr_payload_1),
            "participant_count": 1,
            "status": "confirmed",
            "notes": "CodeVerse track",
            "registered_at": utcnow(),
        }
    )

    team = {
        "id": next_seq(COL_TEAMS, db),
        "event_id": event_objs[3]["id"],
        "name": "Namburu Innovators",
        "leader_id": student_user["id"],
        "team_code": "TEAM-INNO-01",
        "created_at": utcnow(),
    }
    db[COL_TEAMS].insert_one(team)
    db[COL_TEAM_MEMBERS].insert_many(
        [
            {
                "id": next_seq(COL_TEAM_MEMBERS, db),
                "team_id": team["id"],
                "user_id": student_user["id"],
                "member_name": student_user["full_name"],
                "member_email": student_user["email"],
                "student_id": student_user["student_id"],
                "role_in_team": "Leader",
            },
            {
                "id": next_seq(COL_TEAM_MEMBERS, db),
                "team_id": team["id"],
                "user_id": tejaswini_user["id"],
                "member_name": tejaswini_user["full_name"],
                "member_email": tejaswini_user["email"],
                "student_id": tejaswini_user["student_id"],
                "role_in_team": "Member",
            },
        ]
    )
    reg_code_2 = "VVITU-REG-1002"
    qr_payload_2 = f"VVITU|REG|{reg_code_2}|EVENT:{event_objs[3]['id']}|USER:{student_user['id']}"
    db[COL_REGISTRATIONS].insert_one(
        {
            "id": next_seq(COL_REGISTRATIONS, db),
            "registration_code": reg_code_2,
            "event_id": event_objs[3]["id"],
            "user_id": student_user["id"],
            "team_id": team["id"],
            "qr_payload": qr_payload_2,
            "qr_image_base64": generate_qr_base64(qr_payload_2),
            "participant_count": 2,
            "status": "confirmed",
            "notes": "Team: Namburu Innovators",
            "registered_at": utcnow(),
        }
    )

    archive_ev = event_objs[-1]
    reg_code_3 = "VVITU-REG-0881"
    qr_payload_3 = f"VVITU|REG|{reg_code_3}|EVENT:{archive_ev['id']}|USER:{student_user['id']}"
    reg3 = {
        "id": next_seq(COL_REGISTRATIONS, db),
        "registration_code": reg_code_3,
        "event_id": archive_ev["id"],
        "user_id": student_user["id"],
        "team_id": None,
        "qr_payload": qr_payload_3,
        "qr_image_base64": generate_qr_base64(qr_payload_3),
        "participant_count": 1,
        "status": "confirmed",
        "notes": "IEEE Paper Track",
        "registered_at": utcnow(),
    }
    db[COL_REGISTRATIONS].insert_one(reg3)

    db[COL_ATTENDANCE].insert_one(
        {
            "id": next_seq(COL_ATTENDANCE, db),
            "registration_id": reg3["id"],
            "event_id": archive_ev["id"],
            "user_id": student_user["id"],
            "marked_by_id": org_user["id"],
            "marked_at": utcnow(),
        }
    )

    gallery_specs = [
        (event_objs[0]["id"], "SPARDHA – ACM Computing Fest", "/assets/acm-vvitu.png", "CSE, IT, AI & ML, and AI & DS chapters"),
        (event_objs[4]["id"], "AIKYA – ECE IETE Tech Fest", "/assets/aikya-ece.png", "Electronics & Communication spot events and labs"),
        (event_objs[8]["id"], "AMEYA – Mechanical Auto Expo", "/assets/ameya-mech.png", "Mechanical CAD, robotics, and machinery showcases"),
        (event_objs[9]["id"], "Prayukti – Civil R&B Conclave", "/assets/prayukti-civil.jpg", "Civil structural modeling and field workshops"),
        (event_objs[7]["id"], "EXOUSIA – EEE Power Symposium", "/assets/exousia-eee.jpg", "Electrical smart grid and power systems"),
        (event_objs[3]["id"], "INNOSPIRIT – University Hackathon", "/assets/innospirit.png", "Campus-wide innovation hackathon"),
    ]
    db[COL_GALLERIES].insert_many(
        [
            {
                "id": next_seq(COL_GALLERIES, db),
                "event_id": eid,
                "title": title,
                "image_url": img_url,
                "caption": caption,
                "uploaded_by_id": org_user["id"],
                "created_at": utcnow(),
            }
            for eid, title, img_url, caption in gallery_specs
        ]
    )

    db[COL_NOTIFICATIONS].insert_many(
        [
            {
                "id": next_seq(COL_NOTIFICATIONS, db),
                "user_id": student_user["id"],
                "title": "Registration Confirmed: SPARDHA",
                "message": "Confirmation ID VVITU-REG-1001 for SPARDHA – ACM National Technical Fest is active. No fee required.",
                "category": "registration",
                "link": "/my-registrations",
                "is_read": False,
                "created_at": utcnow(),
            },
            {
                "id": next_seq(COL_NOTIFICATIONS, db),
                "user_id": faculty_user["id"],
                "title": "2 Event Proposals Pending Approval",
                "message": "IIC Startup Pitch and IEEE Cybersecurity Club Session are awaiting Faculty Coordinator review.",
                "category": "approval",
                "link": "/faculty/approvals",
                "is_read": False,
                "created_at": utcnow(),
            },
        ]
    )

    settings = [
        ("university_name", "Vasireddy Venkatadri International Technological University (VVITU)"),
        ("campus_location", "Namburu, Pedakakani Mandal, Guntur, Andhra Pradesh – 522508"),
        ("require_faculty_approval", "true"),
        ("email_notifications_enabled", "true"),
        ("contact_email", "events@vvitu.ac.in"),
        ("contact_phone", "+91-863-2293336"),
    ]
    db[COL_SETTINGS].insert_many([{"key": k, "value": v, "updated_at": utcnow()} for k, v in settings])

    db[COL_AUDIT_LOGS].insert_one(
        {
            "id": next_seq(COL_AUDIT_LOGS, db),
            "actor_id": user_map["superadmin@vvitu.ac.in"]["id"],
            "action": "SYSTEM_SEED",
            "entity_type": "platform",
            "entity_id": "init",
            "details": "Initialized VVITU EventHub with 10 departments, verified HODs, 12 categories, and free campus events.",
            "ip_address": "",
            "created_at": utcnow(),
        }
    )


# Ensure MongoDB indexes exist, seed empty databases, and synchronize updated VVITU department and event banners.
def ensure_schema_and_sync(mdb=None) -> None:
    """Ensure MongoDB indexes exist, seed if empty, and sync VVITU catalog data."""
    db = mdb if mdb is not None else get_db()
    ensure_indexes(db)
    if db[COL_ROLES].find_one() is None:
        seed_all(db)
        return

    dept_updates = [
        ("CSE", "Computer Science and Engineering", "Dr. V. Ram Chandran Bhatt", "ACM & ACM-W Student Chapter", "SPARDHA", "B.Tech Computer Science and Engineering"),
        ("CSE-AIML", "CSE – Artificial Intelligence and Machine Learning (CSM)", "Dr. K. Suresh Babu", "ACM / AI & ML Guild", "SPARDHA", "B.Tech CSE (AI & ML)"),
        ("CSE-AIDS", "CSE – Artificial Intelligence and Data Science (AID)", "Dr. T. Sudhir", "ACM / Data Science Chapter", "SPARDHA", "B.Tech CSE (AI & DS)"),
        ("IT", "Information Technology", "Dr. A. Kalavathi", "ACM & IT Innovation Cell", "SPARDHA / AAVEGA", "B.Tech Information Technology"),
        ("CIC", "CSE – IoT & Cyber Security incl. Blockchain (CIC)", "Dr. M. R. N. Tagore", "ACM Cyber & Blockchain Cell", "SPARDHA", "B.Tech CSE (IoT & Cyber Security)"),
        ("CSO", "CSE – Internet of Things (CSO)", "Dr. Ch. V. Suresh", "ACM & IoT Makers Club", "SPARDHA", "B.Tech CSE (IoT)"),
        ("ECE", "Electronics and Communication Engineering", "Dr. M. Yaswanth Bhanumurthy", "IETE Student Forum", "AIKYA", "B.Tech Electronics & Communication"),
        ("EEE", "Electrical and Electronics Engineering", "Dr. A. V. Naresh Babu", "IEI Student Chapter", "EXOUSIA", "B.Tech Electrical & Electronics"),
        ("MECH", "Mechanical Engineering", "Dr. T. Srinivasa Rao", "Mechanical Engineering Student Chapter", "AMEYA", "B.Tech Mechanical Engineering"),
        ("CIVIL", "Civil Engineering", "Dr. T. Sreedhar Babu", "Civil Engineering Association", "Prayukti", "B.Tech Civil Engineering"),
    ]
    dept_map = {}
    for code, name, hod, chapter, fest, branch_name in dept_updates:
        dept = db[COL_DEPARTMENTS].find_one({"code": code})
        if not dept:
            dept = {
                "id": next_seq(COL_DEPARTMENTS, db),
                "code": code,
                "name": name,
                "hod_name": hod,
                "chapter_name": chapter,
                "flagship_fest": fest,
                "is_active": True,
                "created_at": utcnow(),
            }
            db[COL_DEPARTMENTS].insert_one(dept)
            db[COL_BRANCHES].insert_one(
                {
                    "id": next_seq(COL_BRANCHES, db),
                    "department_id": dept["id"],
                    "code": f"{code}-CORE",
                    "name": branch_name,
                    "is_active": True,
                }
            )
        else:
            db[COL_DEPARTMENTS].update_one(
                {"id": dept["id"]},
                {"$set": {"name": name, "hod_name": hod, "chapter_name": chapter, "flagship_fest": fest}},
            )
        dept_map[code] = dept

    for ev in db[COL_EVENTS].find():
        updates: dict = {"fee": 0.0}
        title = ev["title"]
        for year_tag in (" 2K26", " 2K25", " 2026", " 2025"):
            if year_tag in title:
                title = title.replace(year_tag, "")
        updates["title"] = title
        if "2025" in (ev.get("event_date") or ""):
            updates["event_date"] = "Annual Edition"
        upper = title.upper()
        if "SPARDHA" in upper or "CODEVERSE" in upper or "AAVEGA" in upper:
            updates["banner_url"] = "/assets/acm-vvitu.png"
        elif "AMEYA" in upper:
            updates["banner_url"] = "/assets/ameya-mech.png"
        elif "AIKYA" in upper or "VIVINYA" in upper:
            updates["banner_url"] = "/assets/aikya-ece.png"
        elif "INNOSPIRIT" in upper or "STARTUP" in upper:
            updates["banner_url"] = "/assets/innospirit.png"
        elif "PRAYUKT" in upper:
            updates["banner_url"] = "/assets/prayukti-civil.jpg"
        elif "EXOUSIA" in upper:
            updates["banner_url"] = "/assets/exousia-eee.jpg"
        db[COL_EVENTS].update_one({"id": ev["id"]}, {"$set": updates})

    cat_dept = db[COL_CATEGORIES].find_one({"name": "Department Events"}) or db[COL_CATEGORIES].find_one()
    creator = db[COL_USERS].find_one({"email": "organizer@vvitu.ac.in"}) or db[COL_USERS].find_one()
    if cat_dept and creator and not db[COL_EVENTS].find_one({"organizing_department_id": dept_map["CSE-AIDS"]["id"], "scope": "department"}):
        db[COL_EVENTS].insert_one(
            {
                "id": next_seq(COL_EVENTS, db),
                "title": "AI & DS Data Science Datathon (SPARDHA Track)",
                "slug": "ai-ds-data-science-datathon-spardha-track",
                "description": "Department-specific applied machine learning and predictive modeling challenge for AI & Data Science students.",
                "banner_url": "/assets/acm-vvitu.png",
                "category_id": cat_dept["id"],
                "organizing_department_id": dept_map["CSE-AIDS"]["id"],
                "participating_branches": "CSE-AIDS, AI & DS",
                "scope": "department",
                "organizing_club": "ACM / Data Science Chapter",
                "event_date": "2026-02-24",
                "start_time": "09:30",
                "end_time": "16:30",
                "venue": "AI & DS Analytics Lab",
                "reg_start_date": "",
                "reg_end_date": "",
                "capacity": 140,
                "participation_type": "team",
                "team_min_size": 2,
                "team_max_size": 4,
                "fee": 0.0,
                "contact_info": "aids@vvitu.ac.in | HOD: Dr. T. Sudhir",
                "rules": "Teams of 2–4 students. Free entry.",
                "eligibility": "CSE (AI & DS) students.",
                "status": "registration_open",
                "is_featured": False,
                "highlights": "",
                "winners_summary": "",
                "created_by_id": creator["id"],
                "created_at": utcnow(),
                "updated_at": utcnow(),
            }
        )


