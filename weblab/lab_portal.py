"""Interface Web indépendante pour piloter les campagnes locales du Lab."""

import hmac
import json
import queue
import secrets
import threading
import uuid
from datetime import datetime
from pathlib import Path

from flask import Flask, Response, abort, jsonify, render_template, request, send_file, session, stream_with_context, url_for

from engine.runner import checked_target, run

REPORTS_DIR = Path(__file__).resolve().parent / "results"
CAMPAIGNS = {}
CAMPAIGNS_LOCK = threading.Lock()


def create_app():
    app = Flask(__name__, template_folder="lab_templates", static_folder="lab_static")
    app.secret_key = secrets.token_hex(32)
    app.add_template_filter(lambda value: datetime.fromtimestamp(value).strftime("%d/%m/%Y · %H:%M"), "datetimeformat")

    @app.get("/")
    def dashboard():
        reports = sorted(run_report_files(), key=lambda p: p.stat().st_mtime, reverse=True)[:12]
        return render_template("dashboard.html", reports=reports,
                               csrf_token=session.setdefault("csrf_token", secrets.token_urlsafe(24)),
                               default_target="http://127.0.0.1:8765")

    @app.post("/run")
    def launch_campaign():
        if not hmac.compare_digest(request.form.get("csrf_token", ""), session.get("csrf_token", "")):
            abort(403)
        try:
            target = checked_target(request.form.get("target", ""))
        except SystemExit as exc:
            return jsonify(error=str(exc)), 400
        with CAMPAIGNS_LOCK:
            if any(item["status"] == "running" for item in CAMPAIGNS.values()):
                return jsonify(error="Une campagne est déjà en cours."), 409
            campaign_id = uuid.uuid4().hex
            channel = queue.Queue()
            CAMPAIGNS[campaign_id] = {"queue": channel, "status": "running"}
            for old_id in list(CAMPAIGNS)[:-40]:
                if CAMPAIGNS[old_id]["status"] != "running":
                    CAMPAIGNS.pop(old_id, None)
        username = request.form.get("username", "alice")
        password = request.form.get("password", "alice123")
        threading.Thread(target=run_campaign, args=(campaign_id, target, username, password), daemon=True).start()
        return jsonify(campaign_id=campaign_id, stream_url=url_for("campaign_stream", campaign_id=campaign_id)), 202

    @app.get("/campaigns/<campaign_id>/stream")
    def campaign_stream(campaign_id):
        campaign = CAMPAIGNS.get(campaign_id)
        if not campaign:
            abort(404)
        channel = campaign["queue"]

        @stream_with_context
        def stream():
            while True:
                try:
                    event = channel.get(timeout=12)
                except queue.Empty:
                    yield ": activité en cours\n\n"
                    continue
                if event is None:
                    break
                yield "data: " + json.dumps(event, ensure_ascii=False) + "\n\n"

        return Response(stream(), mimetype="text/event-stream",
                        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    @app.get("/reports/<path:report_name>")
    def report_detail(report_name):
        path = (REPORTS_DIR / report_name).resolve()
        if path.parent != REPORTS_DIR.resolve() or not path.is_file() or path.suffix != ".json":
            abort(404)
        report = json.loads(path.read_text(encoding="utf-8"))
        return render_template("report.html", report=report, report_name=path.name)

    @app.get("/reports/pdf/<path:report_name>")
    def report_pdf(report_name):
        path = (REPORTS_DIR / report_name).resolve()
        if path.parent != REPORTS_DIR.resolve() or not path.is_file() or path.suffix != ".json":
            abort(404)
        report = json.loads(path.read_text(encoding="utf-8"))
        from lab_pdf import build_pdf
        pdf = build_pdf(report)
        return send_file(pdf, mimetype="application/pdf", as_attachment=True,
                         download_name=path.stem + ".pdf")

    @app.get("/health")
    def health():
        return {"status": "ok", "service": "Lab", "ui_version": 2}

    return app


def run_campaign(campaign_id, target, username, password):
    channel = CAMPAIGNS[campaign_id]["queue"]
    emit = lambda text: channel.put({"type": "line", "text": text})
    try:
        import requests
        emit(f"SECURITY LAB · vérification de {target}/health")
        health = requests.get(target + "/health", timeout=3)
        emit(f"  ← HTTP {health.status_code} · service joignable")
        health.raise_for_status()
        report = run(target, "Configuration actuelle", username, password, on_line=emit)
        destination = save_report(report)
        channel.put({"type": "done", "report_url": "/reports/" + destination.name,
                     "message": f"Rapport enregistré : {destination.name}"})
        CAMPAIGNS[campaign_id]["status"] = "complete"
    except Exception as exc:
        channel.put({"type": "error", "message": str(exc)})
        CAMPAIGNS[campaign_id]["status"] = "error"
    finally:
        channel.put(None)


def run_report_files():
    REPORTS_DIR.mkdir(exist_ok=True)
    return list(REPORTS_DIR.glob("*.json"))


def save_report(report):
    REPORTS_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    destination = REPORTS_DIR / f"campagne_{stamp}.json"
    suffix = 1
    while destination.exists():
        destination = REPORTS_DIR / f"campagne_{stamp}_{suffix}.json"
        suffix += 1
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return destination
