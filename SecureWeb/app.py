import hmac
import logging
import os
import secrets
import sqlite3
import time
from functools import wraps
from pathlib import Path

from flask import Flask, abort, current_app, g, make_response, redirect, render_template, request, session, url_for
from markupsafe import Markup, escape
from werkzeug.security import check_password_hash, generate_password_hash

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
LOG_PATH = DATA_DIR / "security.log"
SEED = {
    "alice": ("alice123", "user", "Bienvenue dans SecureWeb, Alice."),
    "bob": ("bob123", "user", "Bienvenue dans SecureWeb, Bob."),
    "admin": ("admin123", "admin", "Compte administrateur SecureWeb."),
}
DEMO_NOTES = {
    "alice": [
        "Préparer la revue de sécurité de SecureWeb.",
        "Essai d’accès privé : cette note appartient à Alice.",
        "LAB-DEMO-SOURCE: note temporaire utilisée pour tester une écriture contrôlée.",
        "LAB-DEMO-TARGET: valeur initiale de la note cible d’Alice.",
    ],
    "bob": [
        "Brouillon : compte rendu de la réunion d’équipe.",
        "Essai d’accès privé : cette note appartient à Bob.",
        "LAB-DEMO-SOURCE: note temporaire utilisée pour tester une écriture contrôlée.",
        "LAB-DEMO-TARGET: valeur initiale de la note cible de Bob.",
    ],
    "admin": [
        "Vérifier les comptes actifs depuis l’administration.",
        "LAB-DEMO-SOURCE: note temporaire utilisée pour tester une écriture contrôlée.",
        "LAB-DEMO-TARGET: valeur initiale de la note cible de l’administrateur.",
    ],
}
DEMO_COMMENTS = [
    ("alice", "Bienvenue sur SecureWeb. Ce fil contient des données de démonstration."),
    ("bob", "Le fil de commentaires est prêt pour les essais."),
    ("admin", "Les comptes fictifs peuvent être gérés depuis Administration."),
]
DEFENSES = {
    "hash_passwords": ("Hachage des mots de passe", "Les nouveaux mots de passe sont stockés avec scrypt et un sel."),
    "rate_limit_login": ("Limitation des connexions", "Bloque les tentatives répétées sur une courte fenêtre."),
    "param_queries": ("Requêtes SQL paramétrées", "Sépare les valeurs des requêtes SQL."),
    "escape_output": ("Échappement des sorties", "Traite les contenus utilisateur comme du texte HTML."),
    "csrf_tokens": ("Protection CSRF", "Exige un jeton valide sur les formulaires de modification."),
    "owner_authz": ("Contrôle de propriété", "Limite les ressources au propriétaire connecté."),
    "secure_sessions": ("Sessions protégées", "Révocation serveur, expiration et renouvellement."),
    "security_logging": ("Journalisation sécurité", "Enregistre les événements de sécurité."),
}


def _password_is_hashed(value):
    return value.startswith(("pbkdf2:", "scrypt:", "argon2:"))


def _hash_password(value):
    return generate_password_hash(value, method="scrypt", salt_length=16)


def _db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DB_PATH"])
        g.db.row_factory = sqlite3.Row
    return g.db


def _init_db(db_path):
    with sqlite3.connect(db_path) as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT, role TEXT, is_active INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY, user_id INTEGER, body TEXT);
        CREATE TABLE IF NOT EXISTS comments(id INTEGER PRIMARY KEY, username TEXT, body TEXT);
        CREATE TABLE IF NOT EXISTS active_sessions(sid TEXT PRIMARY KEY, user_id INTEGER, expires_at REAL);
        CREATE TABLE IF NOT EXISTS security_settings(setting_key TEXT PRIMARY KEY, enabled INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS app_meta(meta_key TEXT PRIMARY KEY, value TEXT NOT NULL);
        """)
        columns = {row[1] for row in db.execute("PRAGMA table_info(users)")}
        if "is_active" not in columns:
            db.execute("ALTER TABLE users ADD COLUMN is_active INTEGER NOT NULL DEFAULT 1")
        for key in DEFENSES:
            db.execute("INSERT OR IGNORE INTO security_settings(setting_key, enabled) VALUES(?, 1)", (key,))
        seeded = db.execute("SELECT 1 FROM app_meta WHERE meta_key='demo_data_v2'").fetchone()
        if not seeded:
            has_users = db.execute("SELECT 1 FROM users LIMIT 1").fetchone()
            if not has_users:
                for username, (password, role, welcome_note) in SEED.items():
                    stored = _hash_password(password)
                    uid = db.execute("INSERT INTO users(username,password,role) VALUES(?,?,?)", (username, stored, role)).lastrowid
                    db.execute("INSERT INTO notes(user_id,body) VALUES(?,?)", (uid, welcome_note))
            for username, sample_notes in DEMO_NOTES.items():
                row = db.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
                if not row:
                    continue
                for body in sample_notes:
                    exists = db.execute("SELECT 1 FROM notes WHERE user_id=? AND body=?", (row[0], body)).fetchone()
                    if not exists:
                        db.execute("INSERT INTO notes(user_id,body) VALUES(?,?)", (row[0], body))
            for username, body in DEMO_COMMENTS:
                if not db.execute("SELECT 1 FROM users WHERE username=?", (username,)).fetchone():
                    continue
                exists = db.execute("SELECT 1 FROM comments WHERE username=? AND body=?", (username, body)).fetchone()
                if not exists:
                    db.execute("INSERT INTO comments(username,body) VALUES(?,?)", (username, body))
            db.execute("INSERT INTO app_meta(meta_key,value) VALUES('demo_data_v2','complete')")


def create_app(database_path=None):
    app = Flask(__name__)
    db_path = Path(database_path) if database_path else DATA_DIR / "secureweb.sqlite3"
    app.secret_key = os.environ.get("SECUREWEB_SECRET_KEY", "dev-only-" + secrets.token_hex(24))
    app.config.update(DB_PATH=str(db_path), SESSION_COOKIE_HTTPONLY=True,
                      SESSION_COOKIE_SAMESITE="Lax",
                      SESSION_COOKIE_SECURE=False, PERMANENT_SESSION_LIFETIME=1800)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    _init_db(db_path)
    logger = logging.getLogger("secureweb.security")
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        handler = logging.FileHandler(LOG_PATH, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
        logger.addHandler(handler)

    def log_event(kind, **fields):
        if security_enabled("security_logging"):
            logger.info("%s %s", kind, fields)

    def security_enabled(key):
        row = _db().execute("SELECT enabled FROM security_settings WHERE setting_key=?", (key,)).fetchone()
        return bool(row and row[0])

    def all_security_settings():
        rows = _db().execute("SELECT setting_key, enabled FROM security_settings").fetchall()
        return {row["setting_key"]: bool(row["enabled"]) for row in rows}

    @app.teardown_appcontext
    def close_db(_=None):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    def current_user():
        if "uid" not in session:
            return None
        user = _db().execute("SELECT * FROM users WHERE id=?", (session["uid"],)).fetchone()
        if not user or not user["is_active"]:
            return None
        if security_enabled("secure_sessions"):
            valid = _db().execute("SELECT 1 FROM active_sessions WHERE sid=? AND user_id=? AND expires_at>?",
                                  (session.get("sid", ""), session["uid"], time.time())).fetchone()
            if not valid:
                log_event("invalid_or_expired_session", user_id=session["uid"])
                return None
        return user

    def login_required(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            if not current_user():
                return "Authentification requise", 401
            return fn(*args, **kwargs)
        return wrapped

    def admin_required(fn):
        @wraps(fn)
        @login_required
        def wrapped(*args, **kwargs):
            if current_user()["role"] != "admin":
                log_event("admin_access_denied", username=current_user()["username"])
                abort(403)
            return fn(*args, **kwargs)
        return wrapped

    def csrf_ok():
        token = request.form.get("csrf_token", "")
        return bool(token and hmac.compare_digest(token, session.get("csrf_token", "")))

    def csrf_guard():
        if security_enabled("csrf_tokens") and not csrf_ok():
            log_event("csrf_block", path=request.path, user=session.get("uid"))
            return "Jeton CSRF invalide", 403
        return None

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.before_request
    def configure_session_cookie():
        secure_sessions = security_enabled("secure_sessions")
        app.config["SESSION_COOKIE_HTTPONLY"] = secure_sessions
        app.config["SESSION_COOKIE_SAMESITE"] = "Lax" if secure_sessions else None

    @app.context_processor
    def inject_layout():
        settings = all_security_settings()
        return {
            "protected": all(settings.values()),
            "security_flags": settings,
            "current_user": current_user(),
            "csrf_token": session.setdefault("csrf_token", secrets.token_urlsafe(24)),
        }

    @app.get("/")
    def index():
        protections = [
            ("01", "Mots de passe", "scrypt + sel", "Identifiants", "hash_passwords"),
            ("02", "Limitation", "Fenêtre de 60 s", "Brute force", "rate_limit_login"),
            ("03", "Requêtes SQL", "Paramétrées", "Injection", "param_queries"),
            ("04", "Sorties HTML", "Échappées", "XSS", "escape_output"),
            ("05", "Jetons CSRF", "Par session", "Formulaires", "csrf_tokens"),
            ("06", "Autorisation", "Propriétaire vérifié", "IDOR", "owner_authz"),
            ("07", "Sessions", "Expiration + révocation", "Cookies", "secure_sessions"),
            ("08", "Journal", "Événements sécurité", "Détection", "security_logging"),
        ]
        return render_template("dashboard.html", protections=protections,
                               user_count=_db().execute("SELECT count(*) FROM users").fetchone()[0],
                               enabled_count=sum(all_security_settings().values()))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "GET":
            session.setdefault("csrf_token", secrets.token_urlsafe(24))
            return render_template("login.html", csrf_token=session["csrf_token"], error=None)
        if security_enabled("csrf_tokens") and not csrf_ok():
            return render_template("login.html", csrf_token=session.get("csrf_token", ""), error="Jeton CSRF invalide."), 403
        uname, password = request.form.get("username", ""), request.form.get("password", "")
        now = time.time()
        attempts = session.get("attempts", [])
        if security_enabled("rate_limit_login") and len([t for t in attempts if now - t < 60]) >= 5:
            log_event("login_rate_limited", username=uname)
            return render_template("login.html", csrf_token=session.get("csrf_token", ""), error="Trop de tentatives. Réessayez dans une minute."), 429
        if security_enabled("param_queries"):
            row = _db().execute("SELECT * FROM users WHERE username=?", (uname,)).fetchone()
        else:
            # L’entrée brute reste vulnérable aux injections, mais un compte normal
            # peut encore vérifier son hachage existant lorsque cette défense est coupée.
            row = _db().execute(f"SELECT * FROM users WHERE username='{uname}'").fetchone()
        injected_match = bool(row and not security_enabled("param_queries") and row["username"] != uname)
        stored_password = row["password"] if row else ""
        if injected_match:
            valid = bool(row["is_active"])
        else:
            if _password_is_hashed(stored_password):
                valid_password = check_password_hash(stored_password, password)
            else:
                valid_password = bool(row and stored_password == password)
                if valid_password and security_enabled("hash_passwords"):
                    _db().execute("UPDATE users SET password=? WHERE id=?", (_hash_password(password), row["id"]))
                    _db().commit()
            valid = bool(row and row["is_active"] and valid_password)
        if not valid:
            session["attempts"] = [t for t in attempts if now - t < 60] + [now]
            log_event("login_failure", username=uname)
            return render_template("login.html", csrf_token=session.get("csrf_token", ""), error="Identifiants incorrects."), 401
        session.clear()
        session["uid"] = row["id"]
        session["csrf_token"] = secrets.token_urlsafe(24)
        session.permanent = True
        if security_enabled("secure_sessions"):
            sid = secrets.token_urlsafe(32)
            session["sid"] = sid
            _db().execute("INSERT INTO active_sessions(sid,user_id,expires_at) VALUES(?,?,?)",
                          (sid, row["id"], time.time() + 1800))
            _db().commit()
        log_event("login_success", username=row["username"])
        return redirect("/notes")

    @app.post("/logout")
    def logout():
        denied = csrf_guard()
        if denied:
            abort(403)
        if security_enabled("secure_sessions") and session.get("sid"):
            _db().execute("DELETE FROM active_sessions WHERE sid=?", (session["sid"],))
            _db().commit()
        session.clear()
        return redirect("/")

    @app.route("/account", methods=["GET", "POST"])
    @login_required
    def account():
        error = None
        changed = request.args.get("changed") == "1"
        if request.method == "POST":
            denied = csrf_guard()
            password = request.form.get("password", "")
            confirm = request.form.get("confirm_password", "")
            if denied:
                error = denied[0]
            elif len(password) < 8:
                error = "Le mot de passe doit contenir au moins 8 caractères."
            elif password != confirm:
                error = "Les deux mots de passe ne correspondent pas."
            else:
                user = current_user()
                stored = _hash_password(password) if security_enabled("hash_passwords") else password
                _db().execute("UPDATE users SET password=? WHERE id=?", (stored, user["id"]))
                _db().execute("DELETE FROM active_sessions WHERE user_id=?", (user["id"],))
                if security_enabled("secure_sessions"):
                    sid = secrets.token_urlsafe(32)
                    session["sid"] = sid
                    _db().execute("INSERT INTO active_sessions(sid,user_id,expires_at) VALUES(?,?,?)",
                                  (sid, user["id"], time.time() + 1800))
                _db().commit()
                log_event("password_changed", user=user["username"])
                return redirect(url_for("account", changed="1"))
        return render_template("account.html", error=error, changed=changed)

    @app.post("/comments/<int:comment_id>/delete")
    @admin_required
    def admin_delete_comment(comment_id):
        denied = csrf_guard()
        if denied:
            abort(403)
        _db().execute("DELETE FROM comments WHERE id=?", (comment_id,))
        _db().commit()
        log_event("comment_deleted", actor=current_user()["username"], comment_id=comment_id)
        return redirect(url_for("comments"))

    @app.route("/notes", methods=["GET", "POST"])
    @login_required
    def notes():
        user = current_user()
        if request.method == "POST":
            denied = csrf_guard()
            if denied:
                abort(403)
            body = request.form.get("body", "").strip()[:1000]
            if body:
                _db().execute("INSERT INTO notes(user_id, body) VALUES(?, ?)", (user["id"], body))
                _db().commit()
            return redirect(url_for("notes"))
        requested = request.args.get("user_id", str(user["id"]))
        if security_enabled("owner_authz"):
            if requested != str(user["id"]):
                log_event("idor_attempt", user=user["username"], requested_user_id=requested)
            requested = str(user["id"])
        if security_enabled("param_queries"):
            rows = _db().execute("SELECT * FROM notes WHERE user_id=?", (requested,)).fetchall()
        else:
            rows = _db().execute("SELECT * FROM notes WHERE user_id=" + requested).fetchall()
        return render_template("notes.html", notes=rows)

    @app.post("/notes/<int:note_id>/edit")
    @login_required
    def edit_note(note_id):
        denied = csrf_guard()
        if denied:
            abort(403)
        user = current_user()
        body = request.form.get("body", "")[:1000]
        if security_enabled("param_queries"):
            if security_enabled("owner_authz"):
                _db().execute("UPDATE notes SET body=? WHERE id=? AND user_id=?", (body, note_id, user["id"]))
            else:
                _db().execute("UPDATE notes SET body=? WHERE id=?", (body, note_id))
        else:
            owner_clause = f" AND user_id={user['id']}" if security_enabled("owner_authz") else ""
            # Le champ body est volontairement vulnérable quand les requêtes paramétrées sont désactivées.
            _db().execute(f"UPDATE notes SET body='{body}' WHERE id={note_id}{owner_clause}")
        _db().commit()
        log_event("note_updated", user=user["username"], note_id=note_id)
        return redirect(url_for("notes"))

    @app.post("/notes/<int:note_id>/delete")
    @login_required
    def delete_note(note_id):
        denied = csrf_guard()
        if denied:
            abort(403)
        if security_enabled("owner_authz"):
            _db().execute("DELETE FROM notes WHERE id=? AND user_id=?", (note_id, current_user()["id"]))
        else:
            _db().execute("DELETE FROM notes WHERE id=?", (note_id,))
        _db().commit()
        return redirect(url_for("notes"))

    @app.route("/comments", methods=["GET", "POST"])
    @login_required
    def comments():
        if request.method == "POST":
            denied = csrf_guard()
            if denied:
                return render_template("comments.html", comments=[], csrf_token=session.get("csrf_token", ""), error=denied[0]), denied[1]
            body = request.form.get("body", "")[:500]
            _db().execute("INSERT INTO comments(username,body) VALUES(?,?)", (current_user()["username"], body))
            _db().commit()
            log_event("comment_created", user=current_user()["username"])
            return redirect("/comments")
        rows = _db().execute("SELECT * FROM comments ORDER BY id DESC").fetchall()
        token = session.setdefault("csrf_token", secrets.token_urlsafe(24))
        comments_view = [
            {"id": row["id"], "username": row["username"], "body": Markup(escape(row["body"])) if security_enabled("escape_output") else Markup(row["body"])}
            for row in rows
        ]
        return render_template("comments.html", comments=comments_view, csrf_token=token, error=None)

    @app.get("/search")
    def search():
        q = request.args.get("q", "")
        if security_enabled("param_queries"):
            rows = _db().execute("SELECT username FROM users WHERE username LIKE ?", ("%" + q + "%",)).fetchall()
        else:
            rows = _db().execute(f"SELECT username FROM users WHERE username LIKE '%{q}%'").fetchall()
        return render_template("search.html", query=q, users=rows)

    @app.get("/admin")
    @admin_required
    def admin():
        total = _db().execute("SELECT count(*) FROM users").fetchone()[0]
        active = _db().execute("SELECT count(*) FROM users WHERE is_active=1").fetchone()[0]
        enabled_count = sum(all_security_settings().values())
        return render_template("admin.html", total=total, active=active, enabled_count=enabled_count)

    @app.route("/admin/users", methods=["GET", "POST"])
    @admin_required
    def admin_users():
        error = None
        if request.method == "POST":
            denied = csrf_guard()
            if denied:
                error = denied[0]
            else:
                username = request.form.get("username", "").strip()
                password = request.form.get("password", "")
                role = request.form.get("role", "user")
                if not (3 <= len(username) <= 30) or not username.replace("_", "").isalnum():
                    error = "Le nom doit contenir 3 à 30 caractères (lettres, chiffres, _)."
                elif len(password) < 8:
                    error = "Le mot de passe doit contenir au moins 8 caractères."
                elif role not in {"user", "admin"}:
                    error = "Rôle invalide."
                else:
                    stored = _hash_password(password) if security_enabled("hash_passwords") else password
                    try:
                        _db().execute("INSERT INTO users(username,password,role) VALUES(?,?,?)", (username, stored, role))
                        _db().commit()
                        log_event("user_created", actor=current_user()["username"], username=username, role=role)
                        return redirect(url_for("admin_users"))
                    except sqlite3.IntegrityError:
                        error = "Ce nom d’utilisateur existe déjà."
        users = _db().execute("SELECT id, username, role, is_active FROM users ORDER BY id").fetchall()
        return render_template("admin_users.html", users=users, error=error, message=request.args.get("message"),
                               csrf_token=session.setdefault("csrf_token", secrets.token_urlsafe(24)))

    @app.post("/admin/users/<int:user_id>/update")
    @admin_required
    def admin_update_user(user_id):
        denied = csrf_guard()
        if denied:
            abort(403)
        target = _db().execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if not target:
            abort(404)
        username = request.form.get("username", target["username"]).strip()
        role = request.form.get("role", target["role"])
        active = request.form.get("is_active") == "1"
        if not (3 <= len(username) <= 30) or not username.replace("_", "").isalnum():
            return redirect(url_for("admin_users", message="Le nom doit contenir 3 à 30 caractères (lettres, chiffres, _)."))
        if role not in {"user", "admin"}:
            abort(400)
        if user_id == current_user()["id"] and (role != "admin" or not active):
            return redirect(url_for("admin_users", message="Vous ne pouvez pas désactiver ou rétrograder votre propre compte."))
        if target["role"] == "admin" and (role != "admin" or not active):
            remaining = _db().execute("SELECT count(*) FROM users WHERE role='admin' AND is_active=1 AND id<>?", (user_id,)).fetchone()[0]
            if remaining == 0:
                return redirect(url_for("admin_users", message="Gardez au moins un administrateur actif."))
        try:
            _db().execute("UPDATE users SET username=?, role=?, is_active=? WHERE id=?", (username, role, int(active), user_id))
        except sqlite3.IntegrityError:
            return redirect(url_for("admin_users", message="Ce nom d’utilisateur existe déjà."))
        if not active:
            _db().execute("DELETE FROM active_sessions WHERE user_id=?", (user_id,))
        _db().commit()
        log_event("user_updated", actor=current_user()["username"], user_id=user_id, role=role, active=active)
        return redirect(url_for("admin_users"))

    @app.post("/admin/users/<int:user_id>/password")
    @admin_required
    def admin_reset_password(user_id):
        denied = csrf_guard()
        if denied:
            abort(403)
        password = request.form.get("password", "")
        if len(password) < 8:
            return redirect(url_for("admin_users", message="Le nouveau mot de passe doit avoir au moins 8 caractères."))
        stored = _hash_password(password) if security_enabled("hash_passwords") else password
        cursor = _db().execute("UPDATE users SET password=? WHERE id=?", (stored, user_id))
        _db().execute("DELETE FROM active_sessions WHERE user_id=?", (user_id,))
        _db().commit()
        if not cursor.rowcount:
            abort(404)
        log_event("password_reset", actor=current_user()["username"], user_id=user_id)
        return redirect(url_for("admin_users"))

    @app.post("/admin/users/<int:user_id>/delete")
    @admin_required
    def admin_delete_user(user_id):
        denied = csrf_guard()
        if denied:
            abort(403)
        target = _db().execute("SELECT id, username, role FROM users WHERE id=?", (user_id,)).fetchone()
        if not target:
            abort(404)
        if target["id"] == current_user()["id"]:
            return redirect(url_for("admin_users", message="Vous ne pouvez pas supprimer votre propre compte."))
        if target["role"] == "admin":
            remaining = _db().execute("SELECT count(*) FROM users WHERE role='admin' AND is_active=1 AND id<>?", (user_id,)).fetchone()[0]
            if remaining == 0:
                return redirect(url_for("admin_users", message="Gardez au moins un administrateur actif."))
        _db().execute("DELETE FROM notes WHERE user_id=?", (user_id,))
        _db().execute("DELETE FROM active_sessions WHERE user_id=?", (user_id,))
        _db().execute("DELETE FROM users WHERE id=?", (user_id,))
        _db().commit()
        log_event("user_deleted", actor=current_user()["username"], username=target["username"])
        return redirect(url_for("admin_users"))

    @app.route("/admin/security", methods=["GET", "POST"])
    @admin_required
    def admin_security():
        error = None
        if request.method == "POST":
            denied = csrf_guard()
            if denied:
                error = denied[0]
            else:
                actor = current_user()
                old_session_state = security_enabled("secure_sessions")
                action = request.form.get("action", "individual")
                settings = {key: action == "all_on" for key in DEFENSES} if action in {"all_on", "all_off"} else {
                    key: key in request.form.getlist("enabled") for key in DEFENSES
                }
                for key, enabled in settings.items():
                    _db().execute("UPDATE security_settings SET enabled=? WHERE setting_key=?", (int(enabled), key))
                if not old_session_state and settings["secure_sessions"]:
                    sid = secrets.token_urlsafe(32)
                    session["sid"] = sid
                    _db().execute("INSERT INTO active_sessions(sid,user_id,expires_at) VALUES(?,?,?)",
                                  (sid, actor["id"], time.time() + 1800))
                _db().commit()
                log_event("security_settings_updated", actor=actor["username"], settings=settings)
                return redirect(url_for("admin_security"))
        settings = all_security_settings()
        entries = [(key, *DEFENSES[key], settings.get(key, False)) for key in DEFENSES]
        return render_template("admin_security.html", entries=entries, error=error,
                               csrf_token=session.setdefault("csrf_token", secrets.token_urlsafe(24)),
                               enabled_count=sum(settings.values()), message=request.args.get("message"))

    @app.errorhandler(403)
    def forbidden(_):
        return make_response("Accès interdit", 403)

    return app
