from flask import Blueprint, current_app, jsonify, request

from ..cache import cache_get, cache_set
from ..extensions import get_db
from ..models import (
    COL_DEPARTMENTS,
    COL_EVENTS,
    COL_REGISTRATIONS,
    COL_ROLES,
    COL_SETTINGS,
    COL_USERS,
)
from ..utils import ROLE_STUDENT, record_audit

public_bp = Blueprint("public", __name__, url_prefix="/api")

CLUBS_AND_CHAPTERS = [
    {
        "name": "ACM & ACM-W Student Chapter",
        "departments": "CSE, IT, CSE (AI & ML), CSE (AI & DS), CIC, CSO",
        "flagship": "SPARDHA",
        "focus": "CodeVerse competitive programming, Prompt Realm, and Tech Thesis.",
        "image_url": "/assets/acm-vvitu.png",
    },
    {
        "name": "IETE Student Forum",
        "departments": "ECE",
        "flagship": "AIKYA",
        "focus": "Embedded systems, circuit design, hardware hackathons, and spot events.",
        "image_url": "/assets/aikya-ece.png",
    },
    {
        "name": "IEI Student Chapter",
        "departments": "EEE",
        "flagship": "EXOUSIA",
        "focus": "Smart grids, big data analytics, power electronics, and technical expos.",
        "image_url": "/assets/exousia-eee.jpg",
    },
    {
        "name": "Mechanical Engineering Student Chapter",
        "departments": "Mechanical",
        "flagship": "AMEYA",
        "focus": "Auto Expo, Iron Giants Expo, CAD modeling, and thermal design.",
        "image_url": "/assets/ameya-mech.png",
    },
    {
        "name": "Civil Engineering Association",
        "departments": "Civil",
        "flagship": "Prayukti",
        "focus": "R&B infrastructure workshops, structural contests, and Nirmadrashta.",
        "image_url": "/assets/prayukti-civil.jpg",
    },
    {
        "name": "Institution's Innovation Council (IIC) & E-Cell",
        "departments": "All Branches",
        "flagship": "INNOSPIRIT & IIC Tech Fest",
        "focus": "University hackathons, UIF D-Challenge, startup pitching, and IPR.",
        "image_url": "/assets/innospirit.png",
    },
    {
        "name": "IEEE Student Branch",
        "departments": "All Branches",
        "flagship": "Vivinya & IEEE Day",
        "focus": "Cybersecurity sessions, technical talks, research papers, and networking.",
        "image_url": "/assets/campus-block.png",
    },
    {
        "name": "Student Activity Council (SAC)",
        "departments": "All Branches",
        "flagship": "VIVA-VVITU & Balotsav",
        "focus": "Cultural fests, Freshers, Theatre Day, Sports, and campus celebrations.",
        "image_url": "/assets/campus-aerial.jpg",
    },
    {
        "name": "VVITU Robotics & Innovation Labs",
        "departments": "All Branches",
        "flagship": "Siemens CoE & Robotics Challenges",
        "focus": "Autonomous bots, Siemens industry labs, and Google CodeLabs prototyping.",
        "image_url": "/assets/campus-front.jpg",
    },
]

SAC_COUNCILS = [
    {
        "number": 1,
        "name": "Presidential Council",
        "events": ["Student Leadership Summit", "Campus Vision Meet", "Student Parliament", "SAC Leadership Conclave"],
        "focus": "Apex student governance coordinating campus leadership summits, student parliament, and SAC council initiatives.",
        "image_url": "/assets/councils/01-presidential-council.jpg",
    },
    {
        "number": 2,
        "name": "Academics Council",
        "events": ["Academic Excellence Week", "Quiz Competition", "Vaad Vivaad – Debate Programme", "DISHA – A Stress-Free Exam Journey"],
        "focus": "Promotes scholarly excellence through debates, inter-branch quizzes, and academic mentoring.",
        "image_url": "/assets/councils/02-academics-council.jpg",
    },
    {
        "number": 3,
        "name": "Alumni Council",
        "events": ["Alumni Meet", "Alumni Connect", "Alumni Reconnect", "Career Journeys"],
        "focus": "Connects VVITU graduates worldwide with current students for mentorship, talks, and alumni reunions.",
        "image_url": "/assets/councils/03-alumni-council.jpg",
    },
    {
        "number": 4,
        "name": "Clubs Council",
        "events": ["Clubs Inauguration", "Club Carnival", "Club Expo", "Club Competitions"],
        "focus": "Coordinates campus hobby, cultural, literary, and special-interest clubs across VVITU.",
        "image_url": "/assets/councils/04-clubs-council.jpg",
    },
    {
        "number": 5,
        "name": "CR's Council",
        "events": ["CR Conclave", "Class Representatives Meet", "Student Voice Forum"],
        "focus": "Bridges class representatives from every branch and year with faculty and SAC leadership.",
        "image_url": "/assets/councils/05-crs-council.jpg",
    },
    {
        "number": 6,
        "name": "Discipline Council",
        "events": ["Campus Discipline Awareness", "Anti-Ragging Awareness", "Responsible Campus Drive"],
        "focus": "Upholds a welcoming, safe, ragging-free, and respectful campus environment during events and daily life.",
        "image_url": "/assets/councils/06-discipline-council.jpg",
    },
    {
        "number": 7,
        "name": "Entrepreneurship Council",
        "events": ["IIC Tech Fest", "BRIGADE – VVITU Ideathon", "Startup Expo", "Startup Pitch Competition"],
        "focus": "Drives student startups, ideathons, pitch competitions, and innovation challenges alongside IIC.",
        "image_url": "/assets/councils/07-entrepreneurship-council.jpg",
    },
    {
        "number": 8,
        "name": "Events Council",
        "events": ["VIVA-VVIT", "Freshers' Day", "Farewell Day", "Orientation Day", "Balotsav", "College Day"],
        "focus": "Plans and executes VVITU's marquee annual cultural festivals, Balotsav, Freshers', and Farewell celebrations.",
        "image_url": "/assets/councils/08-events-council.jpg",
    },
    {
        "number": 9,
        "name": "Examination Council",
        "events": ["Exam Awareness Programme", "Academic Integrity Week", "Exam Preparation Workshop"],
        "focus": "Guides students on examination procedures, preparation strategies, and academic integrity.",
        "image_url": "/assets/councils/09-examination-council.jpg",
    },
    {
        "number": 10,
        "name": "Food & Transport Council",
        "events": ["Food Fiesta", "Campus Food Carnival", "Road Safety Awareness", "Transport Awareness Drive"],
        "focus": "Oversees campus dining quality, food festivals, commuter transport coordination, and road safety drives.",
        "image_url": "/assets/councils/10-food-transport-council.jpg",
    },
    {
        "number": 11,
        "name": "Finance Council",
        "events": ["Financial Literacy Programme", "Budget Challenge", "Finance Awareness Workshop"],
        "focus": "Manages transparent student event budgeting while hosting financial literacy and budgeting workshops.",
        "image_url": "/assets/councils/11-finance-council.jpg",
    },
    {
        "number": 12,
        "name": "Grievance Council",
        "events": ["Student Grievance Forum", "Student Connect", "Open Grievance Meeting"],
        "focus": "Provides a fair, confidential, and responsive forum for resolving student concerns across campus.",
        "image_url": "/assets/councils/12-grievance-council.jpg",
    },
    {
        "number": 13,
        "name": "Hospitality Council",
        "events": ["Guest Hospitality Programme", "Welcome Week", "Guest Relations Workshop"],
        "focus": "Welcomes chief guests, industry delegates, and visiting college teams during fests and conclaves.",
        "image_url": "/assets/councils/13-hospitality-council.jpg",
    },
    {
        "number": 14,
        "name": "Hostel Council",
        "events": ["Hostel Day", "Hostel Premier League", "Hostel Cultural Night", "Hostel Activities"],
        "focus": "Organizes residential student celebrations, tournaments, and community life across VVITU hostels.",
        "image_url": "/assets/councils/14-hostel-council.jpg",
    },
    {
        "number": 15,
        "name": "Human Resources Council",
        "events": ["Leadership Workshop", "Team Building Activities", "Soft Skills Workshop", "HR Conclave"],
        "focus": "Builds volunteer teamwork, communication, leadership, and people management across SAC teams.",
        "image_url": "/assets/councils/15-hr-council.jpg",
    },
    {
        "number": 16,
        "name": "Lab Monitoring Council",
        "events": ["Lab Safety Awareness", "Lab Innovation Day", "Laboratory Inspection Drive"],
        "focus": "Supports laboratory safety standards, student lab upkeep, and hands-on innovation showcases.",
        "image_url": "/assets/councils/16-lab-monitoring-council.jpg",
    },
    {
        "number": 17,
        "name": "Social Media Council",
        "events": ["Campus Photography Contest", "Reel Making Contest", "Digital Creator Fest", "Campus Media Coverage"],
        "focus": "Captures campus festivals, event highlights, creative reels, and photography competitions.",
        "image_url": "/assets/councils/17-social-media-council.jpg",
    },
    {
        "number": 18,
        "name": "Social Welfare Council",
        "events": ["NSS Health Check-up Camp", "Blood Donation Camp", "Green Campus Drive", "Ganesh Idol Making & Distribution"],
        "focus": "Leads NSS outreach, blood donation camps, health check-ups, green drives, and social service.",
        "image_url": "/assets/councils/18-social-welfare-council.jpg",
    },
    {
        "number": 19,
        "name": "Sports Council",
        "events": ["Sports Day", "JNTUK Basketball Selections", "Inter-Department Tournament", "Athletics Meet"],
        "focus": "Conducts annual Sports Day, university selection trials, inter-branch leagues, and athletics meets.",
        "image_url": "/assets/councils/19-sports-council.jpg",
    },
    {
        "number": 20,
        "name": "Technical Council",
        "events": ["SPARDHA Tech Fest", "Creative Community Prompt Wars Hackathon", "AIKYA Tech Fest", "EXOUSIA Tech Fest", "AMEYA Tech Fest", "IIC Tech Fest", "Auto Expo"],
        "focus": "Unites department technical fests, hackathons, Prompt Wars, and engineering expos across VVITU.",
        "image_url": "/assets/councils/20-technical-council.jpg",
    },
    {
        "number": 21,
        "name": "Training & Placement Council",
        "events": ["Recruitment Drives", "Infosys Workshop", "Mock Interviews", "Resume Building Workshop", "Placement Preparation Programme"],
        "focus": "Prepares students for campus placements via recruitment drives, mock interviews, and industry workshops.",
        "image_url": "/assets/councils/21-training-placement-council.jpg",
    },
]

VVITU_ACHIEVEMENTS = [
    {
        "title": "NAAC 'A' Grade Institutional Accreditation",
        "metric": "CGPA 3.09 / 4.0",
        "category": "Accreditation",
        "summary": "Accredited by the National Assessment and Accreditation Council (NAAC) with 'A' Grade recognizing academic quality, governance, and campus infrastructure.",
        "evidence_label": "Official VVITU / Wikipedia Record",
        "evidence_url": "https://vvitu.ac.in/",
    },
    {
        "title": "NBA Accreditation for Core Engineering Programs",
        "metric": "CSE, ECE, EEE, ME, IT",
        "category": "Academic Excellence",
        "summary": "Core B.Tech undergraduate engineering branches accredited by the National Board of Accreditation (NBA) for outcome-based engineering education.",
        "evidence_label": "VVIT / VVITU Accreditation",
        "evidence_url": "https://vvitguntur.com/",
    },
    {
        "title": "Ministry of Education ARIIA Band-A National Ranking",
        "metric": "Ranked 6th–25th in India",
        "category": "Innovation & Startups",
        "summary": "Placed in Band-A among private/self-financed engineering institutions in the Atal Ranking of Institutions on Innovation Achievements (ARIIA).",
        "evidence_label": "VVIT Innovation & ARIIA Record",
        "evidence_url": "https://vvitguntur.com/",
    },
    {
        "title": "Siemens Centre of Excellence & Google CodeLabs",
        "metric": "Industry CoE Labs",
        "category": "Industry Partnership",
        "summary": "Established state-of-the-art Siemens Centre of Excellence (with SISW & APSSDC), Google CodeLabs, and Dassault Systèmes design labs on campus.",
        "evidence_label": "VVITU Centers of Excellence",
        "evidence_url": "https://vvitu.ac.in/",
    },
    {
        "title": "State Private University Status (VVITU)",
        "metric": "Founded 2007 → VVITU",
        "category": "University Milestone",
        "summary": "Founded in 2007 by Er. Vasireddy Vidya Sagar under Social Educational Trust; progressed from JNTUK Autonomous College to State Private University (VVITU).",
        "evidence_label": "VVITU Official Portal",
        "evidence_url": "https://vvitu.ac.in/",
    },
    {
        "title": "Top MNC Campus Placements & Career Drives",
        "metric": "TCS, Infosys, Wipro, HCL",
        "category": "Placements",
        "summary": "Consistent campus recruitment drives and skill certification programs connecting students with leading IT and core engineering recruiters.",
        "evidence_label": "VVITU News & Placements",
        "evidence_url": "https://vvitu.ac.in/VVITU-News",
    },
]

VVITU_ABOUT = {
    "university_name": "Vasireddy Venkatadri International Technological University (VVITU)",
    "short_name": "VVITU",
    "founded_year": 2007,
    "founder": "Er. Vasireddy Vidya Sagar (Social Educational Trust)",
    "location": "Namburu, Pedakakani Mandal, Guntur District, Andhra Pradesh – 522508",
    "region_note": "Situated in the Andhra Pradesh Capital Region between Guntur and Vijayawada.",
    "accreditation_summary": "NAAC 'A' Grade (3.09 CGPA), NBA-accredited core B.Tech programs, and ARIIA Band-A (6th–25th nationally).",
    "programs": "B.Tech, M.Tech, MBA, and Ph.D. programs across CSE, AI & ML, AI & DS, IoT & Cyber Security, IT, ECE, EEE, Mechanical, and Civil Engineering.",
    "industry_labs": "Siemens Centre of Excellence (SISW & APSSDC), Google CodeLabs, and Dassault Systèmes innovation labs.",
}


# Return service health and active MongoDB storage status for monitoring.
@public_bp.get("/health")
def health():
    return jsonify(
        {
            "status": "ok",
            "service": "vvitu-eventhub",
            "database": "mongodb",
            "storage": current_app.extensions.get("mongo_mode", "mongodb"),
        }
    )


# Return live campus metrics, clubs, 21 SAC councils, VVITU achievements, about info, and settings.
@public_bp.get("/public/overview")
def public_overview():
    db = get_db()
    cached = cache_get(db, "public_overview")
    if cached is not None:
        resp = jsonify(cached)
        resp.headers["Cache-Control"] = "public, max-age=30"
        return resp

    total_events = db[COL_EVENTS].count_documents({"status": {"$ne": "draft"}})
    open_events = db[COL_EVENTS].count_documents({"status": {"$in": ["published", "registration_open"]}})
    departments_count = db[COL_DEPARTMENTS].count_documents({"is_active": True})
    student_role = db[COL_ROLES].find_one({"name": ROLE_STUDENT})
    students_count = db[COL_USERS].count_documents({"role_id": student_role["id"]}) if student_role else 0
    registrations_count = db[COL_REGISTRATIONS].count_documents({"status": "confirmed"})
    settings = {r["key"]: r["value"] for r in db[COL_SETTINGS].find()}

    payload = {
        "stats": {
            "total_events": total_events,
            "open_events": open_events,
            "departments": departments_count,
            "students": students_count,
            "registrations": registrations_count,
            "clubs": len(CLUBS_AND_CHAPTERS),
            "sac_councils": len(SAC_COUNCILS),
            "achievements": len(VVITU_ACHIEVEMENTS),
        },
        "clubs": CLUBS_AND_CHAPTERS,
        "sac_councils": SAC_COUNCILS,
        "achievements": VVITU_ACHIEVEMENTS,
        "about": VVITU_ABOUT,
        "settings": settings,
    }
    cache_set(db, "public_overview", payload, ttl_seconds=45.0)
    resp = jsonify(payload)
    resp.headers["Cache-Control"] = "public, max-age=30"
    return resp


# Record a public campus inquiry message into the platform audit trail.
@public_bp.post("/contact")
def submit_contact():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip()
    message = (data.get("message") or "").strip()
    if len(name) < 2 or "@" not in email or len(message) < 5:
        return jsonify({"error": "Please provide your name, valid email, and message."}), 400

    record_audit(None, "CONTACT_MESSAGE", "contact", email, f"{name}: {message[:200]}")
    return jsonify({"message": "Thank you for contacting VVITU EventHub. Our campus team will respond shortly."}), 201
