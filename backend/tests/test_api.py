import os
import mongomock
import pytest
from pymongo import MongoClient

from backend.app import create_app
from backend.app.models import COL_EVENTS
from backend.app.seed import seed_all


# Provision an isolated MongoDB/mongomock Flask application context seeded with VVITU data.
@pytest.fixture()
def app_ctx(tmp_path):
    upload_dir = tmp_path / "uploads"
    use_real_mongo = os.getenv("TEST_USE_REAL_MONGO") == "1"
    if use_real_mongo:
        uri = os.getenv("MONGO_URI", "mongodb://localhost:27017/vvitu_eventhub_test")
        client = MongoClient(uri, serverSelectionTimeoutMS=5000, tz_aware=True)
        db_name = "vvitu_eventhub_test"
        client.drop_database(db_name)
    else:
        client = mongomock.MongoClient(tz_aware=True)
        db_name = "vvitu_eventhub_test"

    app = create_app(
        {
            "TESTING": True,
            "MONGO_CLIENT": client,
            "MONGO_URI": "",
            "MONGO_DB_NAME": db_name,
            "MONGO_DB_NAME_OVERRIDE": True,
            "UPLOAD_FOLDER": str(upload_dir),
            "JWT_SECRET_KEY": "test-vvitu-jwt-secret-key-at-least-32-bytes",
        }
    )
    with app.app_context():
        seed_all(app.extensions["mongo_db"])
        yield app
        if use_real_mongo:
            client.drop_database(db_name)
        client.close()


# Provide a Flask test client backed by the seeded test database.
@pytest.fixture()
def client(app_ctx):
    return app_ctx.test_client()


# Authenticate a test user and return the bearer JWT access token.
def _login(client, email: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.get_json()
    return res.get_json()["access_token"]


# Build Authorization header dictionary for authenticated test API requests.
def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


# Verify account registration, admin role blocking, login, profile updates, and forgot/reset password flow.
def test_registration_login_forgot_reset_and_role_protection(client):
    forbidden_reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Evil User",
            "email": "evil@vvitu.ac.in",
            "password": "Password123",
            "role": "super_admin",
        },
    )
    assert forbidden_reg.status_code == 403

    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Kiranmai",
            "email": "kiranmai@vvitu.ac.in",
            "password": "Password123",
            "department_id": 1,
            "branch_id": 1,
            "academic_year": "3rd Year",
            "section": "A",
            "student_id": "24BQ1A0599",
            "role": "student",
        },
    )
    assert reg.status_code == 201
    token = reg.get_json()["access_token"]
    assert reg.get_json()["user"]["role"] == "student"

    me_patch = client.patch(
        "/api/auth/me",
        headers=_headers(token),
        json={"section": "C", "phone": "+91-9000012345"},
    )
    assert me_patch.status_code == 200
    assert me_patch.get_json()["section"] == "C"

    forgot = client.post("/api/auth/forgot-password", json={"email": "kiranmai@vvitu.ac.in"})
    assert forgot.status_code == 200
    reset_token = forgot.get_json()["dev_reset_token"]

    reset = client.post(
        "/api/auth/reset-password",
        json={"token": reset_token, "new_password": "NewPassword123"},
    )
    assert reset.status_code == 200
    assert _login(client, "kiranmai@vvitu.ac.in", "NewPassword123")


# Verify department HOD metadata, zero-fee enforcement, and event search/department filtering.
def test_filters_zero_fees_and_department_hods(client):
    depts = client.get("/api/departments").get_json()
    assert len(depts) == 10
    aids = next(d for d in depts if d["code"] == "CSE-AIDS")
    assert aids["hod_name"] == "Dr. T. Sudhir"

    res = client.get(f"/api/events?department_id={aids['id']}&scope=department&participation_type=team&sort=date_asc")
    assert res.status_code == 200
    items = res.get_json()["items"]
    assert len(items) >= 1
    assert all(ev["fee"] == 0.0 for ev in items)

    all_events = client.get("/api/events?per_page=50").get_json()["items"]
    assert all(ev["fee"] == 0.0 for ev in all_events)
    assert all("2025" not in ev["title"] for ev in all_events)


# Verify student organizer event proposal creation and faculty coordinator approval workflow.
def test_event_creation_approval_and_publication_workflow(client):
    org_token = _login(client, "organizer@vvitu.ac.in", "Organizer@123")
    faculty_token = _login(client, "faculty@vvitu.ac.in", "Faculty@123")

    create_res = client.post(
        "/api/events",
        headers=_headers(org_token),
        json={
            "title": "Prompt Realm AI Challenge",
            "description": "Structured prompt engineering and LLM evaluation contest for VVITU students.",
            "category_id": 2,
            "organizing_department_id": 2,
            "participating_branches": "CSE, CSE-AIML, CSE-AIDS",
            "scope": "multi_department",
            "organizing_club": "ACM Student Chapter",
            "event_date": "2026-07-10",
            "start_time": "10:00",
            "end_time": "16:00",
            "venue": "Computing Block Lab 3",
            "capacity": 60,
            "participation_type": "individual",
            "status": "published",
        },
    )
    assert create_res.status_code == 201
    event_data = create_res.get_json()
    assert event_data["status"] == "pending_approval"
    assert event_data["fee"] == 0.0
    event_id = event_data["id"]

    approve_res = client.post(
        f"/api/approvals/{event_id}",
        headers=_headers(faculty_token),
        json={"decision": "approved", "remarks": "Approved for AIML & CSE.", "publish": True},
    )
    assert approve_res.status_code == 200
    assert approve_res.get_json()["event"]["status"] == "registration_open"


# Verify participant count validation, duplicate checks, capacity enforcement, and team registration.
def test_registration_requires_participant_count_and_sends_confirmation(client):
    student_token = _login(client, "student@vvitu.ac.in", "Student@123")
    tejaswini_token = _login(client, "tejaswini@vvitu.ac.in", "Student@123")
    admin_token = _login(client, "admin@vvitu.ac.in", "Admin@123")

    missing_count = client.post(
        "/api/registrations",
        headers=_headers(tejaswini_token),
        json={"event_id": 5},
    )
    assert missing_count.status_code == 400

    reg_res = client.post(
        "/api/registrations",
        headers=_headers(tejaswini_token),
        json={"event_id": 5, "participant_count": 2, "notes": "Circuit Spot Event"},
    )
    assert reg_res.status_code == 201
    reg_body = reg_res.get_json()
    assert reg_body["participant_count"] == 2
    assert "Confirmation" in reg_body["confirmation_message"]

    dup = client.post(
        "/api/registrations",
        headers=_headers(tejaswini_token),
        json={"event_id": 5, "participant_count": 1},
    )
    assert dup.status_code == 409

    cap_event = client.post(
        "/api/events",
        headers=_headers(admin_token),
        json={
            "title": "Single Seat Masterclass",
            "description": "Limited single seat validation test event.",
            "category_id": 4,
            "event_date": "2026-08-01",
            "start_time": "10:00",
            "end_time": "12:00",
            "venue": "Seminar Room 1",
            "capacity": 1,
            "status": "registration_open",
        },
    ).get_json()
    assert client.post("/api/registrations", headers=_headers(student_token), json={"event_id": cap_event["id"], "participant_count": 1}).status_code == 201
    assert client.post("/api/registrations", headers=_headers(tejaswini_token), json={"event_id": cap_event["id"], "participant_count": 1}).status_code == 400

    ameya = next(e for e in client.get("/api/events?per_page=50").get_json()["items"] if "AMEYA" in e["title"])
    good_team = client.post(
        "/api/registrations",
        headers=_headers(tejaswini_token),
        json={
            "event_id": ameya["id"],
            "team_name": "VVITU Mecha Bots",
            "members": [{"member_name": "Arjun", "member_email": "arjun@vvitu.ac.in", "student_id": "24BQ1A0310"}],
        },
    )
    assert good_team.status_code == 201
    assert good_team.get_json()["team_name"] == "VVITU Mecha Bots"

    datathon = next(e for e in client.get("/api/events?per_page=50").get_json()["items"] if "Datathon" in e["title"])
    team_by_count = client.post(
        "/api/registrations",
        headers=_headers(student_token),
        json={
            "event_id": datathon["id"],
            "team_name": "Data Pioneers",
            "participant_count": 3,
        },
    )
    assert team_by_count.status_code == 201
    assert team_by_count.get_json()["participant_count"] == 3
    assert team_by_count.get_json()["team_name"] == "Data Pioneers"


# Verify attendance check-in scanning, duplicate prevention, CSV export, and public overview stats.
def test_attendance_notifications_and_achievements(client):
    student_token = _login(client, "student@vvitu.ac.in", "Student@123")
    org_token = _login(client, "organizer@vvitu.ac.in", "Organizer@123")

    my_regs = client.get("/api/registrations/my", headers=_headers(student_token)).get_json()
    spardha_reg = next(r for r in my_regs if r["event_id"] == 1)

    scan_ok = client.post(
        "/api/attendance/scan",
        headers=_headers(org_token),
        json={"registration_code": spardha_reg["registration_code"], "event_id": 1},
    )
    assert scan_ok.status_code == 201
    assert client.post(
        "/api/attendance/scan",
        headers=_headers(org_token),
        json={"registration_code": spardha_reg["registration_code"], "event_id": 1},
    ).status_code == 409

    csv_res = client.get("/api/organizer/events/1/participants/export", headers=_headers(org_token))
    assert csv_res.status_code == 200
    assert "VVITU-REG-1001" in csv_res.text

    overview = client.get("/api/public/overview").get_json()
    assert len(overview["achievements"]) >= 6
    assert len(overview["sac_councils"]) == 21
    assert overview["stats"]["sac_councils"] == 21
    assert overview["about"]["founded_year"] == 2007


# Verify admin overview analytics, audit logs, platform settings, and event gallery endpoints.
def test_admin_analytics_audit_settings_and_gallery(client):
    super_token = _login(client, "superadmin@vvitu.ac.in", "SuperAdmin@123")

    health = client.get("/api/health").get_json()
    assert health["status"] == "ok"
    assert health["database"] == "mongodb"

    overview = client.get("/api/admin/overview", headers=_headers(super_token))
    assert overview.status_code == 200
    body = overview.get_json()
    assert body["metrics"]["total_events"] >= 20
    assert len(body["department_analytics"]) == 11

    logs = client.get("/api/admin/audit-logs", headers=_headers(super_token))
    assert logs.status_code == 200
    assert logs.get_json()["total"] >= 1

    settings = client.patch(
        "/api/admin/settings",
        headers=_headers(super_token),
        json={"contact_email": "events@vvitu.ac.in"},
    )
    assert settings.status_code == 200
    assert settings.get_json()["contact_email"] == "events@vvitu.ac.in"

    gallery = client.get("/api/gallery")
    assert gallery.status_code == 200
    assert len(gallery.get_json()) >= 6


# Verify Render cloud startup falls back to in-memory mongomock when MONGO_URI is unset.
def test_render_fallback_without_mongo_uri(monkeypatch, tmp_path):
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.delenv("MONGO_URI", raising=False)
    app = create_app(
        {
            "MONGO_URI_EXPLICIT": False,
            "MONGO_URI": "mongodb://localhost:27017/vvitu_eventhub",
            "UPLOAD_FOLDER": str(tmp_path / "uploads"),
            "JWT_SECRET_KEY": "test-vvitu-jwt-secret-key-at-least-32-bytes",
        }
    )
    render_client = app.test_client()
    health = render_client.get("/api/health").get_json()
    assert health["status"] == "ok"
    assert health["storage"] == "mongomock-memory"
    events = render_client.get("/api/events?per_page=5").get_json()
    assert events["total"] >= 20


# Verify Google OAuth config endpoint, server-side token verification, existing login, and new student provisioning.
def test_google_oauth_config_and_login(app_ctx, client):
    cfg_off = client.get("/api/auth/google/config").get_json()
    assert cfg_off["enabled"] is False

    disabled_res = client.post("/api/auth/google", json={"credential": "dummy"})
    assert disabled_res.status_code == 503

    # Fake Google token verifier simulating valid & invalid tokens without outbound network calls.
    def fake_verifier(token: str, expected_client_id: str):
        if token == "valid-existing":
            return {"email": "student@vvitu.ac.in", "full_name": "Badrinath Goli", "sub": "google-sub-1"}
        if token == "valid-new":
            return {"email": "googleuser@vvitu.ac.in", "full_name": "Google Student", "sub": "google-sub-2"}
        raise ValueError("Invalid Google token.")

    app_ctx.config["GOOGLE_CLIENT_ID"] = "test-google-client-id.apps.googleusercontent.com"
    app_ctx.config["GOOGLE_TOKEN_VERIFIER"] = fake_verifier

    cfg_on = client.get("/api/auth/google/config").get_json()
    assert cfg_on["enabled"] is True

    bad_res = client.post("/api/auth/google", json={"credential": "bad-token"})
    assert bad_res.status_code == 401

    existing_res = client.post("/api/auth/google", json={"credential": "valid-existing"})
    assert existing_res.status_code == 200
    assert existing_res.get_json()["user"]["email"] == "student@vvitu.ac.in"

    new_res = client.post("/api/auth/google", json={"credential": "valid-new"})
    assert new_res.status_code == 201
    assert new_res.get_json()["user"]["role"] == "student"


# Verify real-time 6-digit OTP forgot-password flow, verification endpoint, and brute-force lockout.
def test_realtime_otp_forgot_password_and_attempt_limit(client):
    forgot = client.post("/api/auth/forgot-password", json={"email": "student@vvitu.ac.in"})
    assert forgot.status_code == 200
    body = forgot.get_json()
    otp = body["dev_reset_code"]
    assert len(otp) == 6 and otp.isdigit()

    bad_verify = client.post("/api/auth/verify-reset-code", json={"email": "student@vvitu.ac.in", "code": "000000"})
    assert bad_verify.status_code == 400

    good_verify = client.post("/api/auth/verify-reset-code", json={"email": "student@vvitu.ac.in", "code": otp})
    assert good_verify.status_code == 200
    assert good_verify.get_json()["valid"] is True

    reset = client.post(
        "/api/auth/reset-password",
        json={"email": "student@vvitu.ac.in", "code": otp, "new_password": "OtpResetPass123"},
    )
    assert reset.status_code == 200
    assert _login(client, "student@vvitu.ac.in", "OtpResetPass123")

    forgot2 = client.post("/api/auth/forgot-password", json={"email": "student@vvitu.ac.in"})
    assert forgot2.status_code == 200
    for _ in range(5):
        client.post("/api/auth/verify-reset-code", json={"email": "student@vvitu.ac.in", "code": "111111"})
    locked = client.post("/api/auth/verify-reset-code", json={"email": "student@vvitu.ac.in", "code": forgot2.get_json()["dev_reset_code"]})
    assert locked.status_code == 429


# Verify Google Apps Script HTTPS webhook email delivery without any API key on both dev and production modes.
def test_google_apps_script_webhook_email_delivery(app_ctx, client, monkeypatch):
    from backend.app.utils import is_email_configured, send_email

    sent_payloads: list[tuple[str, dict]] = []

    # Mock webhook sender simulating Google Apps Script HTTPS response without external network calls.
    def fake_webhook_sender(webhook_url: str, payload: dict) -> bool:
        sent_payloads.append((webhook_url, payload))
        return True

    app_ctx.config["GOOGLE_SCRIPT_WEBHOOK_URL"] = "https://script.google.com/macros/s/demo-vvitu-webhook/exec"
    with app_ctx.app_context():
        assert is_email_configured() is True

    app_ctx.config["EMAIL_WEBHOOK_SENDER"] = fake_webhook_sender
    app_ctx.config["TESTING"] = False
    try:
        res = client.post("/api/auth/forgot-password", json={"email": "student@vvitu.ac.in"})
        assert res.status_code == 200
        body = res.get_json()
        assert body["email_sent"] is True
        assert body["delivery_mode"] == "email"
        assert "dev_reset_code" not in body
        assert "dev_reset_token" not in body
        assert len(sent_payloads) == 1
        hook_url, mail_data = sent_payloads[0]
        assert hook_url == "https://script.google.com/macros/s/demo-vvitu-webhook/exec"
        assert mail_data["to"] == "student@vvitu.ac.in"
        assert "VVITU EventHub" in mail_data["subject"]
        assert "forgot-password" in mail_data["body"]
        assert "<span" in mail_data["html"]

        # Simulate webhook failure so forgot-password gracefully falls back to preview mode.
        app_ctx.config["EMAIL_WEBHOOK_SENDER"] = lambda _url, _payload: False
        fallback = client.post("/api/auth/forgot-password", json={"email": "student@vvitu.ac.in"})
        assert fallback.status_code == 200
        fb_body = fallback.get_json()
        assert fb_body["email_sent"] is False
        assert fb_body["delivery_mode"] == "preview"
        assert len(fb_body["dev_reset_code"]) == 6

        # Exercise real HTTPS webhook parsing path with mocked urllib responses.
        app_ctx.config.pop("EMAIL_WEBHOOK_SENDER", None)

        # Fake HTTP response context manager for urllib.request.urlopen tests.
        class _FakeResp:
            def __init__(self, status: int, body_text: str):
                self.status = status
                self._raw = body_text.encode("utf-8")

            def read(self) -> bytes:
                return self._raw

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

        with app_ctx.app_context():
            monkeypatch.setattr("urllib.request.urlopen", lambda *_a, **_kw: _FakeResp(200, '{"ok": true}'))
            assert send_email("student@vvitu.ac.in", "Subj", "Text body", "<b>HTML</b>") is True

            monkeypatch.setattr("urllib.request.urlopen", lambda *_a, **_kw: _FakeResp(200, '{"ok": false, "error": "bad"}'))
            assert send_email("student@vvitu.ac.in", "Subj", "Text body") is False

            monkeypatch.setattr("urllib.request.urlopen", lambda *_a, **_kw: _FakeResp(200, "<html>accounts.google.com</html>"))
            assert send_email("student@vvitu.ac.in", "Subj", "Text body") is False
    finally:
        app_ctx.config["TESTING"] = True
        app_ctx.config.pop("GOOGLE_SCRIPT_WEBHOOK_URL", None)
        app_ctx.config.pop("EMAIL_WEBHOOK_SENDER", None)


# Verify backend read cache hits for /api/events and immediate invalidation on event/registration writes.
def test_read_cache_hits_and_mutation_invalidation(client):
    first = client.get("/api/events?per_page=50&sort=date_asc")
    assert first.status_code == 200
    initial_total = first.get_json()["total"]

    cached = client.get("/api/events?per_page=50&sort=date_asc")
    assert cached.status_code == 200
    assert cached.get_json()["total"] == initial_total

    admin_token = _login(client, "admin@vvitu.ac.in", "Admin@123")
    created = client.post(
        "/api/events",
        headers=_headers(admin_token),
        json={
            "title": "VVITU Instant Cache Verification Event",
            "description": "Validates cache invalidation immediately after write operations.",
            "category_id": 1,
            "event_date": "2026-09-12",
            "start_time": "10:00",
            "end_time": "13:00",
            "venue": "Main Auditorium",
            "capacity": 60,
            "status": "registration_open",
        },
    )
    assert created.status_code == 201

    after_create = client.get("/api/events?per_page=50&sort=date_asc")
    assert after_create.status_code == 200
    assert after_create.get_json()["total"] == initial_total + 1
