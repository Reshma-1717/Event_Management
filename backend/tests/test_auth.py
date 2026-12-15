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


def test_health_and_departments(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.get_json()["status"] == "ok"

    depts_res = client.get("/api/departments")
    assert depts_res.status_code == 200
    depts = depts_res.get_json()
    assert len(depts) == 10
    codes = {d["code"] for d in depts}
    assert {"CSE", "ECE", "EEE", "MECH", "CIVIL"}.issubset(codes)


def test_register_and_login_flow(client):
    depts = client.get("/api/departments").get_json()
    cse = next(d for d in depts if d["code"] == "CSE")

    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test VVITU Student",
            "email": "test.user@vvitu.ac.in",
            "password": "Password@123",
            "role": "student",
            "department_id": cse["id"],
            "branch_id": cse["branches"][0]["id"],
            "academic_year": "3rd Year",
            "section": "A",
            "student_id": "24BQ1A0599",
        },
    )
    assert reg.status_code == 201
    token = reg.get_json()["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.get_json()["email"] == "test.user@vvitu.ac.in"

    bad_role = client.post(
        "/api/auth/register",
        json={
            "full_name": "Blocked Admin",
            "email": "admin.hack@vvitu.ac.in",
            "password": "Password@123",
            "role": "super_admin",
        },
    )
    assert bad_role.status_code == 403
