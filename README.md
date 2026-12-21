# VVITU EVENTHUB – Smart Campus Event Management System

**Tagline:** *One Campus. Every Event. One Platform.*

A full-stack campus event management platform built for **Vasireddy Venkatadri International Technological University (VVITU), Namburu, Guntur, Andhra Pradesh**.

---

## Architecture & Tech Stack

- **Frontend (`frontend/`):** React 19, Vite 6, TypeScript, Tailwind CSS v4, React Router v7, TanStack Query v5, Lucide Icons, Recharts.
- **Backend (`backend/`):** Python Flask REST API, PyMongo, Flask-JWT-Extended, Flask-CORS, QRCode + Pillow (validated image uploads).
- **Database:** MongoDB (`MONGO_URI` in `.env`, defaulting to `mongodb://localhost:27017/vvitu_eventhub`; supports MongoDB Atlas `mongodb+srv://...`).

### Database Schema (18 MongoDB Collections)
`roles`, `departments`, `branches`, `users`, `event_categories`, `events`, `event_organizers`, `faculty_coordinators`, `teams`, `team_members`, `event_registrations`, `attendance`, `notifications`, `event_galleries`, `approvals`, `audit_logs`, `platform_settings`, `_counters`.

---

## Key Features Implemented

1. **Brand Identity:** Official VVITU logo (`frontend/public/assets/vvit-logo.png`), campus photography (`campus-front.jpg`, `campus-aerial.jpg`, `campus-block.png`), Coral Orange (`#E87555`), Deep Blue (`#174A80`), Dark Navy (`#172B45`), White (`#FFFFFF`), and Light Background (`#F3F6FA`).
2. **Google Sign-In, 6-Role RBAC & Forgot Password:** Google Identity Services login (`GOOGLE_CLIENT_ID`) + registered email/password login (`super_admin`, `college_admin`, `faculty_coordinator`, `dept_coordinator`, `student_organizer`, `student`), registration with Department/Branch/Year/Section/Student ID, real-time 6-digit OTP forgot/reset password flow via Google Apps Script HTTPS webhook (`GOOGLE_SCRIPT_WEBHOOK_URL`, zero API keys needed on local or Render, with SMTP/Resend fallback), profile editing, and rate limiting.
3. **10 Departments, 21 SAC Councils & 12 Event Categories:** CSE, CSE-AIML, CSE-AIDS, IT, CIC, CSO, ECE, EEE, MECH, CIVIL; all 21 VVITU Student Activity Council (SAC) councils with dedicated visuals and linked events; college-wide, department-specific, branch-specific, multi-department, and inter-college event scopes.
4. **Event Lifecycle & Faculty Approvals:** Draft → Pending Approval → Approved → Published / Registration Open / Closed / Completed / Cancelled.
5. **Solo & Team Registrations + Notifications:** Duplicate & capacity checks, participant count validation, unique registration confirmation IDs, attendance check-in, and CSV participant export.
6. **In-App Notifications, Event Galleries & Audit Logs:** Real-time read/unread alerts, validated multipart image uploads, department analytics charts, and audit logs.

---

## Setup & Execution

### 1. Environment Variables
Copy `.env.example` to `.env` and configure `SECRET_KEY`, `JWT_SECRET_KEY`, and `MONGO_URI` (local MongoDB or MongoDB Atlas):
```bash
cp .env.example .env
```

### 2. Backend Setup
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
flask --app backend.app seed
```

### 3. Frontend Setup & Build
```bash
cd frontend
npm install
npm run build
cd ..
```

### 4. Run the Application
- **Single-server production mode** (Flask serves API + built `frontend/dist` SPA on `http://127.0.0.1:5000`):
  ```bash
  python run.py
  ```
- **Two-server development mode** (Flask on `:5000` + Vite HMR on `:5173`):
  ```bash
  # Terminal 1
  python run.py
  # Terminal 2
  cd frontend && npm run dev
  ```

---

## Demo Accounts (Seeded Automatically)

| Role | Email | Password |
|---|---|---|
| Super Admin | `superadmin@vvitu.ac.in` | `SuperAdmin@123` |
| College Admin | `admin@vvitu.ac.in` | `Admin@123` |
| Faculty Coordinator | `faculty@vvitu.ac.in` | `Faculty@123` |
| Department Coordinator | `deptcoord@vvitu.ac.in` | `DeptCoord@123` |
| Student Organizer | `organizer@vvitu.ac.in` | `Organizer@123` |
| Student / Participant | `student@vvitu.ac.in` | `Student@123` |

---

## Running Automated Tests

```bash
.venv\Scripts\python.exe -m pytest backend\tests -v
```
