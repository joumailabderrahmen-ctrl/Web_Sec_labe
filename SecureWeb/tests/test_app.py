import re
import sqlite3

import pytest

from app import create_app


@pytest.fixture
def app_client(tmp_path):
    app = create_app(database_path=tmp_path / "secureweb.sqlite3")
    return app, app.test_client()


def csrf_token(response):
    match = re.search(r"""name=[\"']csrf_token[\"'] value=[\"']([^\"']+)[\"']""", response.get_data(as_text=True))
    return match.group(1) if match else ""


def login(client, username="alice", password="alice123"):
    page = client.get("/login")
    return client.post("/login", data={
        "username": username,
        "password": password,
        "csrf_token": csrf_token(page),
    }, follow_redirects=False)


def test_public_pages_and_application_status(app_client):
    _, client = app_client
    assert client.get("/").status_code == 200
    assert b"SecureWeb" in client.get("/").data
    assert client.get("/login").status_code == 200
    assert client.get("/health").json == {"status": "ok"}


def test_database_has_demo_accounts_notes_comments_and_defenses(app_client):
    app, _ = app_client
    with sqlite3.connect(app.config["DB_PATH"]) as db:
        users = dict(db.execute("SELECT username, role FROM users"))
        notes = dict(db.execute("SELECT users.username, count(notes.id) FROM users LEFT JOIN notes ON notes.user_id=users.id GROUP BY users.username"))
        comments = db.execute("SELECT count(*) FROM comments").fetchone()[0]
        defenses = db.execute("SELECT count(*) FROM security_settings").fetchone()[0]
    assert set(users) == {"alice", "bob", "admin"}
    assert notes["alice"] >= 3
    assert notes["bob"] >= 3
    assert comments >= 3
    assert defenses == 8


def test_demo_seeding_does_not_restore_deleted_accounts_or_content(app_client):
    app, _ = app_client
    with sqlite3.connect(app.config["DB_PATH"]) as db:
        db.execute("DELETE FROM users WHERE username='bob'")
        db.execute("DELETE FROM comments")
        db.execute("DELETE FROM notes WHERE body LIKE 'Essai d’accès privé:%'")
    create_app(database_path=app.config["DB_PATH"])
    with sqlite3.connect(app.config["DB_PATH"]) as db:
        assert db.execute("SELECT count(*) FROM users WHERE username='bob'").fetchone()[0] == 0
        assert db.execute("SELECT count(*) FROM comments").fetchone()[0] == 0
        assert db.execute("SELECT count(*) FROM notes WHERE body LIKE 'Essai d’accès privé:%'").fetchone()[0] == 0


def test_user_notes_and_password_change(app_client):
    app, client = app_client
    assert login(client).status_code == 302
    page = client.get("/notes")
    assert client.post("/notes", data={"csrf_token": csrf_token(page), "body": "Ma note"}).status_code == 302
    assert "Ma note" in client.get("/notes").get_data(as_text=True)
    with sqlite3.connect(app.config["DB_PATH"]) as db:
        note_id = db.execute("SELECT id FROM notes WHERE body='Ma note'").fetchone()[0]
    page = client.get("/notes")
    assert client.post(f"/notes/{note_id}/delete", data={"csrf_token": csrf_token(page)}).status_code == 302
    assert "Ma note" not in client.get("/notes").get_data(as_text=True)
    page = client.get("/account")
    response = client.post("/account", data={"csrf_token": csrf_token(page), "password": "aliceNew123", "confirm_password": "aliceNew123"})
    assert response.status_code == 302
    other = app.test_client()
    assert login(other, password="aliceNew123").status_code == 302


def test_user_can_edit_owned_note_and_owner_check_blocks_other_user(app_client):
    app, client = app_client
    assert login(client).status_code == 302
    with sqlite3.connect(app.config["DB_PATH"]) as db:
        alice_id = db.execute("SELECT id FROM users WHERE username='alice'").fetchone()[0]
        alice_note = db.execute("SELECT id FROM notes WHERE user_id=? LIMIT 1", (alice_id,)).fetchone()[0]
        bob_note = db.execute("SELECT id FROM notes WHERE user_id=2 LIMIT 1").fetchone()[0]
    page = client.get("/notes")
    edited = client.post(f"/notes/{alice_note}/edit", data={
        "csrf_token": csrf_token(page), "body": "Contenu modifié puis vérifié"
    })
    assert edited.status_code == 302
    assert "Contenu modifié puis vérifié" in client.get("/notes").get_data(as_text=True)
    page = client.get("/notes")
    client.post(f"/notes/{bob_note}/edit", data={
        "csrf_token": csrf_token(page), "body": "ne doit pas modifier Bob"
    })
    with sqlite3.connect(app.config["DB_PATH"]) as db:
        assert db.execute("SELECT body FROM notes WHERE id=?", (bob_note,)).fetchone()[0] != "ne doit pas modifier Bob"


def test_administrator_can_create_disable_and_delete_accounts(app_client):
    app, client = app_client
    assert login(client, "admin", "admin123").status_code == 302
    page = client.get("/admin/users")
    assert client.post("/admin/users", data={
        "csrf_token": csrf_token(page), "username": "nadia", "password": "bonjour123", "role": "user"
    }).status_code == 302
    with sqlite3.connect(app.config["DB_PATH"]) as db:
        user_id = db.execute("SELECT id FROM users WHERE username='nadia'").fetchone()[0]
    page = client.get("/admin/users")
    assert client.post(f"/admin/users/{user_id}/update", data={
        "csrf_token": csrf_token(page), "username": "nadia", "role": "user"
    }).status_code == 302
    other = app.test_client()
    assert login(other, "nadia", "bonjour123").status_code == 401
    page = client.get("/admin/users")
    assert client.post(f"/admin/users/{user_id}/delete", data={"csrf_token": csrf_token(page)}).status_code == 302


def test_defenses_can_be_toggled_individually_or_together(app_client):
    app, client = app_client
    assert login(client, "admin", "admin123").status_code == 302
    page = client.get("/admin/security")
    assert client.post("/admin/security", data={
        "csrf_token": csrf_token(page), "action": "individual", "enabled": ["escape_output"]
    }).status_code == 302
    with sqlite3.connect(app.config["DB_PATH"]) as db:
        flags = dict(db.execute("SELECT setting_key, enabled FROM security_settings"))
    assert flags["escape_output"] == 1
    assert sum(flags.values()) == 1
    page = client.get("/admin/security")
    client.post("/admin/security", data={"csrf_token": csrf_token(page), "action": "all_off"})
    with sqlite3.connect(app.config["DB_PATH"]) as db:
        assert sum(dict(db.execute("SELECT setting_key, enabled FROM security_settings")).values()) == 0
    page = client.get("/admin/security")
    client.post("/admin/security", data={"csrf_token": csrf_token(page), "action": "all_on"})
    with sqlite3.connect(app.config["DB_PATH"]) as db:
        assert sum(dict(db.execute("SELECT setting_key, enabled FROM security_settings")).values()) == 8


def test_settings_are_persisted_and_admin_routes_are_restricted(app_client):
    app, admin = app_client
    assert login(admin, "admin", "admin123").status_code == 302
    page = admin.get("/admin/security")
    admin.post("/admin/security", data={"csrf_token": csrf_token(page), "action": "individual", "enabled": ["csrf_tokens"]})
    restarted_app = create_app(database_path=app.config["DB_PATH"])
    with sqlite3.connect(restarted_app.config["DB_PATH"]) as db:
        flags = dict(db.execute("SELECT setting_key, enabled FROM security_settings"))
    assert flags["csrf_tokens"] == 1
    assert sum(flags.values()) == 1
    assert restarted_app.test_client().get("/admin/users").status_code == 401
