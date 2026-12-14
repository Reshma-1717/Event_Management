# VVITU EVENTHUB – Smart Campus Event Management System

> **Tagline:** *One Campus. Every Event. One Platform.*

Official campus event management web application for **Vasireddy Venkatadri International Technological University (VVITU), Namburu, Guntur, Andhra Pradesh**.

---

## 1. Project Overview

VVITU EventHub centralizes all university-wide, department-specific, branch-specific, and inter-college events into one role-based platform. Students can discover technical fests, hackathons, workshops, and cultural programs; register solo or as teams with zero registration fee; and receive instant in-app and email confirmation notifications.

---

## 2. Brand Identity & Design System

Derived from the official VVITU university identity:

| Token | Hex | Usage |
| :--- | :--- | :--- |
| Coral Orange | `#E87555` | Primary action buttons, active highlights, badges |
| Deep Blue | `#174A80` | Navigation highlights, headings, secondary actions |
| Dark Navy | `#172B45` | Primary typography, footer, dashboard headers |
| White | `#FFFFFF` | Cards, forms, content containers |
| Light Background | `#F3F6FA` | Page canvas and section separation |

---

## 3. Technology Stack

- **Frontend:** React, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query, Lucide Icons, Recharts
- **Backend:** Python Flask REST API, Flask-SQLAlchemy, Flask-JWT-Extended, Flask-CORS
- **Database:** PostgreSQL (`DATABASE_URL`) with SQLite support for local development
- **Testing:** `pytest` (API & workflow tests)

---

## 4. User Roles & Permissions

1. **Super Admin** – Full system access, admin & role management, platform settings, and audit logs.
2. **College Admin** – Campus-wide analytics, department management, user governance, and approvals.
3. **Faculty Coordinator** – Review event proposals, approve/reject events with remarks, assign organizers.
4. **Department Event Coordinator** – Coordinate department events, participation tracking, and reports.
5. **Student Organizer** – Propose events, view participant rosters, export CSVs, check in attendance, upload event highlights.
6. **Student / Participant** – Discover events by department/branch/scope, register solo or in teams, and view notifications.

---

## 5. VVITU Departments, Chapters & Flagship Events

| Code | Department | Student Chapter | Flagship Fest |
| :--- | :--- | :--- | :--- |
| `CSE` | Computer Science and Engineering | ACM & ACM-W Student Chapter | SPARDHA |
| `CSE-AIML` | CSE – Artificial Intelligence & Machine Learning | ACM / AI & ML Guild | SPARDHA |
| `CSE-AIDS` | CSE – Artificial Intelligence & Data Science | ACM / Data Science Chapter | SPARDHA |
| `IT` | Information Technology | ACM & IT Innovation Cell | SPARDHA / AAVEGA |
| `CIC` | CSE – IoT & Cyber Security incl. Blockchain | ACM Cyber & Blockchain Cell | SPARDHA |
| `CSO` | CSE – Internet of Things | ACM & IoT Makers Club | SPARDHA |
| `ECE` | Electronics and Communication Engineering | IETE Student Forum | AIKYA |
| `EEE` | Electrical and Electronics Engineering | IEI Student Chapter | EXOUSIA |
| `MECH` | Mechanical Engineering | Mechanical Engineering Student Chapter | AMEYA |
| `CIVIL` | Civil Engineering | Civil Engineering Association | Prayukti |

University-wide initiatives & governance: **21 Student Activity Council (SAC) Councils** (`Presidential`, `Academics`, `Alumni`, `Clubs`, `CR's`, `Discipline`, `Entrepreneurship`, `Events`, `Examination`, `Food & Transport`, `Finance`, `Grievance`, `Hospitality`, `Hostel`, `Human Resources`, `Lab Monitoring`, `Social Media`, `Social Welfare`, `Sports`, `Technical`, and `Training & Placement`), **VIVA-VVIT**, **INNOSPIRIT**, **IEEE Student Branch**, and **Balotsav**.

---

## 6. Planned Modules & Development Roadmap

### Phase 1 – Foundation, Auth & Departments
- [x] Flask app factory, configuration, and SQLAlchemy database schema
- [x] Role-based authentication (`/register`, `/login`, `/forgot-password`, `/reset-password`, `/me`)
- [x] Department & branch structure with VVITU HOD records
- [x] React + Vite + Tailwind setup, VVITU logo/campus imagery, Navbar, Footer, and Auth screens

### Phase 2 – Events & Approval Workflow
- [x] 12 event categories and 5 participation scopes (`college_wide`, `department_specific`, `branch_specific`, `multi_department`, `inter_college`)
- [x] Multi-stage event lifecycle (`draft` -> `pending_approval` -> `approved` -> `published` / `registration_open` -> `completed` / `cancelled`)
- [x] Faculty Coordinator & Admin review workflow with approval remarks

### Phase 3 – Student Discovery, Teams & Notifications
- [ ] Filterable event discovery (search, department/branch, category, scope, solo/team, upcoming)
- [ ] Solo and team event registration with participant count validation, capacity guards, and duplicate checks
- [ ] Unique registration confirmation codes and automatic in-app + email confirmation notifications

### Phase 4 – Organizer, Faculty & Admin Dashboards
- [ ] Organizer dashboard: create proposals, track status, inspect participants, export CSV, mark attendance, manage event highlights
- [ ] Faculty & Admin console: live analytics charts, department metrics, user role management, audit logs, and platform settings
- [ ] VVITU achievements, institutional records, and previous event highlights

### Phase 5 – Verification & Testing
- [ ] Role-based access guards and registration validation
- [ ] End-to-end backend `pytest` test suite and responsive UI verification

---

## 7. Planned Repository Structure

```text
Event_Management/
├── backend/
│   ├── app/
│   │   ├── routes/         # auth, departments, events, registrations, organizer, faculty_admin, notifications, gallery, public
│   │   ├── config.py
│   │   ├── extensions.py
│   │   ├── models.py
│   │   ├── seed.py
│   │   └── utils.py
│   └── tests/
├── frontend/
│   ├── public/assets/      # Official VVITU logo, campus views, fest visuals
│   └── src/
│       ├── components/
│       ├── context/
│       ├── lib/
│       ├── pages/
│       └── types/
├── migrations/
├── .env.example
├── requirements.txt
└── run.py
```

---

## 8. Planned Database Schema & Core APIs

- **Core Tables:** `roles`, `departments`, `branches`, `users`, `event_categories`, `events`, `event_organizers`, `faculty_coordinators`, `teams`, `team_members`, `event_registrations`, `attendance`, `notifications`, `event_galleries`, `approvals`, `audit_logs`, `platform_settings`
- **API Groups:**
  - `/api/auth/*` – registration, JWT login, password reset, profile updates
  - `/api/departments`, `/api/categories`, `/api/public/overview` – campus & academic structure
  - `/api/events/*`, `/api/registrations/*`, `/api/teams/*` – event lifecycle, solo/team signup, confirmations
  - `/api/organizer/*`, `/api/approvals/*`, `/api/admin/*`, `/api/notifications/*`

---

## 9. Local Setup Guide

### Backend
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

### Seeded Demo Accounts
| Role | Email | Password |
| :--- | :--- | :--- |
| College Admin | `admin@vvitu.ac.in` | `Admin@123` |
| Faculty Coordinator | `faculty@vvitu.ac.in` | `Faculty@123` |
| Student Organizer | `organizer@vvitu.ac.in` | `Organizer@123` |
| Student / Participant | `student@vvitu.ac.in` | `Student@123` |
