import re
import sqlite3

import pytest
from werkzeug.security import check_password_hash

from target_app.app import create_app


def csrf_token(response):
    match = re.search(r"""name=[\"']csrf_token[\"'] value=[\"']([^\"']+)[\"']""", response.get_data(as_text=True))
    return match.group(1) if match else ""


@pytest.fixture
def lab_client(tmp_path):
    clients = []

    def make(profile=None):
        database = tmp_path / f"{profile or 'standalone'}.sqlite3"
        app = create_app(profile, database_path=database)
        client = app.test_client()
        if profile:
            client.post("/_lab/reset")
        clients.append((app, client))
        return app, client

    yield make
    for _, client in clients:
        if client.get("/health").json.get("profile") != "AUTONOME":
            client.post("/_lab/reset")


def login(client, username="alice", password="alice123"):
    page = client.get("/login")
    return client.post("/login", data={
        "username": username,
        "password": password,
        "csrf_token": csrf_token(page),
    }, follow_redirects=False)


def test_dashboard_and_application_pages_render(lab_client):
    _, client = lab_client("V1")
    dashboard = client.get("/")
    assert dashboard.status_code == 200
    assert b"Votre espace" in dashboard.data
    assert b"Protections" in dashboard.data
    assert b"static/style.css" in dashboard.data
    assert client.get("/login").status_code == 200


def test_v0_exposes_the_expected_training_flaws(lab_client):
    _, client = lab_client("V0")
    assert login(client, "' OR '1'='1' -- ", "x").status_code == 302

    _, client = lab_client("V0")
    assert login(client).status_code == 302
    assert "BOB-PRIVATE-9MX" in client.get("/notes?user_id=2").get_data(as_text=True)
    page = client.get("/comments")
    marker = "<img src=x onerror=alert(1)>"
    client.post("/comments", data={"body": marker, "csrf_token": csrf_token(page)})
    assert marker in client.get("/comments").get_data(as_text=True)
    assert client.post("/comments", data={"body": "sans-jeton"}).status_code == 302


def test_v1_applies_the_main_web_protections(lab_client):
    _, client = lab_client("V1")
    assert login(client, "' OR '1'='1' -- ", "x").status_code == 401

    _, client = lab_client("V1")
    assert login(client).status_code == 302
    assert "BOB-PRIVATE-9MX" not in client.get("/notes?user_id=2").get_data(as_text=True)
    page = client.get("/comments")
    marker = "<img src=x onerror=alert(1)>"
    client.post("/comments", data={"body": marker, "csrf_token": csrf_token(page)})
    assert marker not in client.get("/comments").get_data(as_text=True)
    assert client.post("/comments", data={"body": "sans-jeton"}).status_code == 403


def test_v1_rate_limit_and_session_revocation(lab_client):
    _, client = lab_client("V1")
    for password in ["password", "123456", "alice", "letmein", "welcome"]:
        response = login(client, password=password)
    assert response.status_code == 401
    assert login(client, password="qwerty").status_code == 429

    _, client = lab_client("V1")
    assert login(client).status_code == 302
    old_cookie = client.get_cookie("session")
    page = client.get("/comments")
    client.post("/logout", data={"csrf_token": csrf_token(page)})
    client.set_cookie("session", old_cookie.value)
    assert client.get("/notes").status_code == 401


def test_v1_passwords_are_hashed(lab_client):
    app, _ = lab_client("V1")
    with sqlite3.connect(app.config["DB_PATH"]) as db:
        stored = db.execute("SELECT password FROM users WHERE username='alice'").fetchone()[0]
    assert stored != "alice123"
    assert check_password_hash(stored, "alice123")


def test_standalone_admin_can_manage_users(lab_client):
    app, admin_client = lab_client()
    assert admin_client.post("/_lab/reset").status_code == 404
    assert login(admin_client, "admin", "admin123").status_code == 302
    page = admin_client.get("/admin/users")
    assert page.status_code == 200
    response = admin_client.post("/admin/users", data={
        "csrf_token": csrf_token(page),
        "username": "nadia",
        "password": "bonjour123",
        "role": "user",
    })
    assert response.status_code == 302
    with sqlite3.connect(app.config["DB_PATH"]) as db:
        user_id = db.execute("SELECT id FROM users WHERE username='nadia'").fetchone()[0]
    page = admin_client.get("/admin/users")
    admin_client.post(f"/admin/users/{user_id}/update", data={
        "csrf_token": csrf_token(page), "role": "user"
    })
    user_client = app.test_client()
    assert login(user_client, "nadia", "bonjour123").status_code == 401


def test_standalone_defenses_are_individual_and_persistent(lab_client):
    app, client = lab_client()
    assert login(client, "admin", "admin123").status_code == 302
    page = client.get("/admin/security")
    assert page.status_code == 200
    response = client.post("/admin/security", data={
        "csrf_token": csrf_token(page), "action": "individual", "enabled": ["escape_output"]
    })
    assert response.status_code == 302
    with sqlite3.connect(app.config["DB_PATH"]) as db:
        flags = dict(db.execute("SELECT setting_key, enabled FROM security_settings"))
    assert flags["escape_output"] == 1
    assert sum(flags.values()) == 1
    assert client.get("/").status_code == 200
    page = client.get("/admin/security")
    client.post("/admin/security", data={"csrf_token": csrf_token(page), "action": "all_off"})
    with sqlite3.connect(app.config["DB_PATH"]) as db:
        assert sum(dict(db.execute("SELECT setting_key, enabled FROM security_settings")).values()) == 0
    page = client.get("/admin/security")
    client.post("/admin/security", data={"csrf_token": csrf_token(page), "action": "all_on"})
    with sqlite3.connect(app.config["DB_PATH"]) as db:
        assert sum(dict(db.execute("SELECT setting_key, enabled FROM security_settings")).values()) == 8


def test_standalone_user_can_manage_notes_and_change_password(lab_client):
    app, client = lab_client()
    assert login(client, "alice", "alice123").status_code == 302
    page = client.get("/notes")
    created = client.post("/notes", data={"csrf_token": csrf_token(page), "body": "Ma note personnelle"})
    assert created.status_code == 302
    assert "Ma note personnelle" in client.get("/notes").get_data(as_text=True)
    with sqlite3.connect(app.config["DB_PATH"]) as db:
        note_id = db.execute("SELECT id FROM notes WHERE body='Ma note personnelle'").fetchone()[0]
    page = client.get("/notes")
    client.post(f"/notes/{note_id}/delete", data={"csrf_token": csrf_token(page)})
    assert "Ma note personnelle" not in client.get("/notes").get_data(as_text=True)
    page = client.get("/account")
    response = client.post("/account", data={
        "csrf_token": csrf_token(page), "password": "aliceNew123", "confirm_password": "aliceNew123"
    })
    assert response.status_code == 302
    new_client = app.test_client()
    assert login(new_client, "alice", "alice123").status_code == 401
    assert login(new_client, "alice", "aliceNew123").status_code == 302
