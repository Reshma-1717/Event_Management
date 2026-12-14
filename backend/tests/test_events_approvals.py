from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.pool import StaticPool

from backend.app import create_app
from backend.app.extensions import db
from backend.app.seed import seed_basics


@pytest.fixture()
def client():
    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "SQLALCHEMY_ENGINE_OPTIONS": {
                "connect_args": {"check_same_thread": False},
                "poolclass": StaticPool,
            },
        }
    )
    with app.app_context():
        db.create_all()
        seed_basics()
        yield app.test_client()
        db.session.remove()
        db.drop_all()


def _login(client, email: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200
    return res.get_json()["access_token"]


def test_categories_and_public_events(client):
    cats_res = client.get("/api/categories")
    assert cats_res.status_code == 200
    cats = cats_res.get_json()
    assert len(cats) == 12

    events_res = client.get("/api/events")
    assert events_res.status_code == 200
    events = events_res.get_json()
    # Seeded events include 2 public (registration_open, published) and 1 pending_approval
    assert len(events) == 2
    assert all(ev["status"] in {"published", "registration_open", "completed"} for ev in events)


def test_organizer_event_lifecycle_and_faculty_approval(client):
    student_token = _login(client, "student@vvitu.ac.in", "Student@123")
    organizer_token = _login(client, "organizer@vvitu.ac.in", "Organizer@123")
    faculty_token = _login(client, "faculty@vvitu.ac.in", "Faculty@123")

    cats = client.get("/api/categories").get_json()
    hackathon_cat = next(c for c in cats if c["slug"] == "hackathon")
    depts = client.get("/api/departments").get_json()
    cse = next(d for d in depts if d["code"] == "CSE")

    start = datetime.now(timezone.utc) + timedelta(days=5)
    end = start + timedelta(hours=8)

    # Students cannot propose events
    blocked = client.post(
        "/api/events",
        headers={"Authorization": f"Bearer {student_token}"},
        json={
            "title": "Unauthorized Student Event",
            "category_id": hackathon_cat["id"],
            "scope": "college_wide",
            "start_at": start.isoformat(),
            "end_at": end.isoformat(),
        },
    )
    assert blocked.status_code == 403

    # Organizer creates a draft
    create_res = client.post(
        "/api/events",
        headers={"Authorization": f"Bearer {organizer_token}"},
        json={
            "title": "VVITU Cloud & AI Sprint",
            "summary": "Full-day campus innovation sprint.",
            "category_id": hackathon_cat["id"],
            "department_id": cse["id"],
            "scope": "department_specific",
            "participation_mode": "team",
            "min_team_size": 2,
            "max_team_size": 4,
            "max_participants": 120,
            "venue": "VVITU Seminar Hall",
            "start_at": start.isoformat(),
            "end_at": end.isoformat(),
            "registration_deadline": (start - timedelta(days=1)).isoformat(),
            "submit": False,
        },
    )
    assert create_res.status_code == 201
    event_id = create_res.get_json()["id"]
    assert create_res.get_json()["status"] == "draft"

    # Submit draft for approval
    submit_res = client.patch(
        f"/api/events/{event_id}",
        headers={"Authorization": f"Bearer {organizer_token}"},
        json={"status": "pending_approval", "remarks": "Ready for faculty review."},
    )
    assert submit_res.status_code == 200
    assert submit_res.get_json()["status"] == "pending_approval"

    # Faculty sees it in approval queue
    queue_res = client.get("/api/approvals", headers={"Authorization": f"Bearer {faculty_token}"})
    assert queue_res.status_code == 200
    assert any(item["id"] == event_id for item in queue_res.get_json())

    # Faculty requests changes first
    changes_res = client.post(
        f"/api/approvals/{event_id}/review",
        headers={"Authorization": f"Bearer {faculty_token}"},
        json={"action": "changes_requested", "remarks": "Add faculty mentor room details."},
    )
    assert changes_res.status_code == 200
    assert changes_res.get_json()["status"] == "changes_requested"

    # Organizer updates venue and resubmits
    resubmit_res = client.patch(
        f"/api/events/{event_id}",
        headers={"Authorization": f"Bearer {organizer_token}"},
        json={"venue": "VVITU Seminar Hall & Lab 204", "status": "pending_approval"},
    )
    assert resubmit_res.status_code == 200
    assert resubmit_res.get_json()["status"] == "pending_approval"

    # Faculty approves and opens registration immediately
    approve_res = client.post(
        f"/api/approvals/{event_id}/review",
        headers={"Authorization": f"Bearer {faculty_token}"},
        json={"action": "approved", "remarks": "Looks great.", "publish_immediately": True},
    )
    assert approve_res.status_code == 200
    approved = approve_res.get_json()
    assert approved["status"] == "registration_open"
    assert len(approved["approvals"]) >= 3

    # Public listing now includes the approved event
    public_events = client.get("/api/events?q=Cloud").get_json()
    assert any(item["id"] == event_id for item in public_events)

    # Organizer can list their own events via mine=true
    mine_res = client.get("/api/events?mine=true", headers={"Authorization": f"Bearer {organizer_token}"})
    assert mine_res.status_code == 200
    assert any(item["id"] == event_id for item in mine_res.get_json())

    # Upcoming filter includes future events
    upcoming_res = client.get("/api/events?upcoming=true")
    assert upcoming_res.status_code == 200
    assert any(item["id"] == event_id for item in upcoming_res.get_json())
