import importlib.util
import json
import re
import sys
import threading
from pathlib import Path

import requests
from werkzeug.serving import make_server

import lab_portal
from lab_portal import create_app


def csrf_from(response):
    match = re.search(r'name="csrf_token" value="([^"]+)"', response.get_data(as_text=True))
    return match.group(1) if match else ""


def test_dashboard_includes_live_console(monkeypatch, tmp_path):
    monkeypatch.setattr(lab_portal, "REPORTS_DIR", tmp_path / "reports")
    client = create_app().test_client()
    page = client.get("/")
    assert page.status_code == 200
    assert b"terminal-log" in page.data
    assert b"EventSource" in page.data
    assert client.get("/health").json == {"status": "ok", "service": "Lab", "ui_version": 2}


def test_campaign_stream_shows_steps_and_saves_report(monkeypatch, tmp_path):
    monkeypatch.setattr(lab_portal, "REPORTS_DIR", tmp_path / "reports")

    class HealthResponse:
        status_code = 200

        @staticmethod
        def raise_for_status():
            return None

    monkeypatch.setattr(requests, "get", lambda *_args, **_kwargs: HealthResponse())

    def fake_run(target, configuration, username, password, on_line):
        assert username == "alice"
        assert password == "alice123"
        on_line("$ POST /login · secret masqué")
        on_line("  ← HTTP 302 · 0 octets")
        return {
            "base_url": target,
            "timestamp_utc": "2026-12-10T12:00:00+00:00",
            "metrics": {"TSA_percent": 0, "TB_percent": 100, "TFP_percent": 0,
                        "http_latency_p95_ms": 18.2, "requests_total": 2},
            "results": [{"scenario": "S1 connexion", "verdict": "bloqué", "evidence": "HTTP 401",
                         "requests": 2, "duration_ms": 8.6, "http_latency_mean_ms": 4.3,
                         "http_latency_p95_ms": 5.1, "response_bytes": 120}],
        }

    monkeypatch.setattr(lab_portal, "run", fake_run)
    client = create_app().test_client()
    page = client.get("/")
    response = client.post("/run", data={
        "csrf_token": csrf_from(page), "target": "http://127.0.0.1:8765",
        "username": "alice", "password": "alice123",
    })
    assert response.status_code == 202
    events = client.get(response.json["stream_url"]).get_data(as_text=True)
    assert "POST /login" in events
    assert "secret masqué" in events
    assert "alice123" not in events
    done = [json.loads(line[6:]) for line in events.splitlines() if line.startswith("data: ")]
    final_event = next(event for event in done if event["type"] == "done")
    report_page = client.get(final_event["report_url"])
    assert report_page.status_code == 200
    assert b"S1 connexion" in report_page.data
    assert b"Performance de la campagne" in report_page.data
    assert b"18.20" in report_page.data
    report_name = final_event["report_url"].rsplit("/", 1)[-1]
    pdf = client.get(f"/reports/pdf/{report_name}")
    assert pdf.status_code == 200
    assert pdf.mimetype == "application/pdf"
    assert pdf.data.startswith(b"%PDF")


def test_campaign_rejects_non_local_target(monkeypatch, tmp_path):
    monkeypatch.setattr(lab_portal, "REPORTS_DIR", tmp_path / "reports")
    client = create_app().test_client()
    page = client.get("/")
    response = client.post("/run", data={
        "csrf_token": csrf_from(page), "target": "http://example.com",
        "username": "alice", "password": "alice123",
    })
    assert response.status_code == 400
    assert "Cible refusée" in response.json["error"]


def test_full_campaign_streams_secureweb_with_defenses_on_and_off(monkeypatch, tmp_path):
    monkeypatch.setattr(lab_portal, "REPORTS_DIR", tmp_path / "reports")
    secureweb_path = Path(__file__).resolve().parents[2] / "SecureWeb" / "app.py"
    spec = importlib.util.spec_from_file_location("secureweb_for_lab_test", secureweb_path)
    secureweb_module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = secureweb_module
    spec.loader.exec_module(secureweb_module)
    target_app = secureweb_module.create_app(database_path=tmp_path / "secureweb.sqlite3")
    server = make_server("127.0.0.1", 0, target_app)
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    target = f"http://127.0.0.1:{server.server_port}"

    def campaign(client):
        dashboard = client.get("/")
        response = client.post("/run", data={
            "csrf_token": csrf_from(dashboard), "target": target,
            "username": "alice", "password": "alice123",
        })
        assert response.status_code == 202
        stream = client.get(response.json["stream_url"]).get_data(as_text=True)
        events = [json.loads(line[6:]) for line in stream.splitlines() if line.startswith("data: ")]
        log = "\n".join(event.get("text", "") for event in events)
        assert "S1 brute force" in log and "S6 réutilisation de session" in log
        assert "L1 trafic légitime" in log
        final_event = next(event for event in events if event["type"] == "done")
        report_page = client.get(final_event["report_url"])
        assert report_page.status_code == 200
        report_html = report_page.get_data(as_text=True)
        assert "TRACE DE MODIFICATION" in report_html
        assert "Chronologie HTTP détaillée" in report_html
        report_name = final_event["report_url"].rsplit("/", 1)[-1]
        pdf = client.get(f"/reports/pdf/{report_name}")
        assert pdf.status_code == 200
        assert pdf.mimetype == "application/pdf"
        assert pdf.data.startswith(b"%PDF")
        return json.loads((lab_portal.REPORTS_DIR / report_name).read_text(encoding="utf-8"))

    try:
        portal_client = create_app().test_client()
        protected = campaign(portal_client)
        assert protected["metrics"]["requests_total"] > 0
        assert protected["metrics"]["http_latency_p95_ms"] is not None
        assert "alice123" not in json.dumps(protected)
        protected_verdicts = {item["scenario"]: item["verdict"] for item in protected["results"]}
        attack_names = [
            "S1 brute force", "S2 injection SQL login", "S3 XSS stocké (marqueur inerte)",
            "S4 CSRF sans jeton", "S5 IDOR", "S6 réutilisation de session",
            "S7 SQLi écriture contrôlée",
        ]
        assert all(protected_verdicts[name] == "bloqué" for name in attack_names)
        assert protected_verdicts["L1 trafic légitime"] == "réussi"
        protected_write = next(item["mutation"] for item in protected["results"] if item.get("mutation"))
        assert protected_write["restored"]
        assert protected_write["before"] == protected_write["after"]
        assert protected_write["during"][str(protected_write["target_note_id"])] == protected_write["before"][str(protected_write["target_note_id"])]

        admin = target_app.test_client()
        login_page = admin.get("/login")
        assert admin.post("/login", data={"username": "admin", "password": "admin123",
                                          "csrf_token": csrf_from(login_page)}).status_code == 302
        settings_page = admin.get("/admin/security")
        assert admin.post("/admin/security", data={"csrf_token": csrf_from(settings_page),
                                                   "action": "all_off"}).status_code == 302
        unprotected = campaign(portal_client)
        assert unprotected["metrics"]["request_rate_per_second"] > 0
        assert unprotected["metrics"]["response_bytes_total"] > 0
        assert "alice123" not in json.dumps(unprotected)
        unprotected_verdicts = {item["scenario"]: item["verdict"] for item in unprotected["results"]}
        assert all(unprotected_verdicts[name] == "réussi" for name in attack_names)
        assert unprotected_verdicts["L1 trafic légitime"] == "réussi"
        unprotected_write = next(item["mutation"] for item in unprotected["results"] if item.get("mutation"))
        assert unprotected_write["restored"]
        assert unprotected_write["before"] == unprotected_write["after"]
        assert unprotected_write["during"][str(unprotected_write["target_note_id"])].startswith("LAB-WRITE-")
    finally:
        server.shutdown()
        server_thread.join(timeout=3)
