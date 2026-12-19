import argparse
import html
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
PASSWORDS = ["password", "123456", "alice", "letmein", "welcome", "qwerty", "alice123"]


def checked_target(value):
    parsed = urlparse(value)
    if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"} or parsed.username or parsed.password:
        raise SystemExit("Cible refusée : seul http://localhost ou http://127.0.0.1 est autorisé.")
    return value.rstrip("/")


def trace(on_line, message):
    if on_line:
        on_line(message)


def http_request(client, method, url, counters, on_line=None, note="", performance=None, **kwargs):
    path = urlparse(url).path or "/"
    query = urlparse(url).query
    visible_path = path + ("?" + query if query else "")
    suffix = f" · {note}" if note else ""
    trace(on_line, f"$ {method.upper()} {visible_path}{suffix}")
    kwargs.setdefault("timeout", 4)
    counters[0] += 1
    started = time.perf_counter()
    request_timestamp = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
    try:
        response = client.request(method, url, **kwargs)
    except Exception as exc:
        duration_ms = (time.perf_counter() - started) * 1000
        if performance is not None:
            performance.append({"timestamp_utc": request_timestamp, "method": method.upper(),
                                "path": visible_path, "note": note, "duration_ms": duration_ms,
                                "response_bytes": 0, "status": None})
        trace(on_line, f"  ← ÉCHEC · {duration_ms:.2f} ms · {type(exc).__name__}")
        raise
    duration_ms = (time.perf_counter() - started) * 1000
    response_bytes = len(response.content)
    if performance is not None:
        performance.append({"timestamp_utc": request_timestamp, "method": method.upper(),
                            "path": visible_path, "note": note, "duration_ms": duration_ms,
                            "response_bytes": response_bytes, "status": response.status_code})
    trace(on_line, f"  ← HTTP {response.status_code} · {duration_ms:.2f} ms · {response_bytes} octets")
    return response


def scenario(name, fn, on_line=None):
    start = time.perf_counter()
    trace(on_line, f"\n┌─ {name}")
    try:
        outcome = fn()
        success, evidence, count = outcome[:3]
        result = {"scenario": name, "verdict": "réussi" if success else "bloqué", "evidence": str(evidence)[:400],
                  "requests": count, "duration_ms": round((time.perf_counter() - start) * 1000, 2)}
        if len(outcome) > 3 and isinstance(outcome[3], dict):
            result.update(outcome[3])
            override = result.pop("_verdict_override", None)
            if override:
                result["verdict"] = override
        trace(on_line, f"└─ {result['verdict'].upper()} · {result['evidence']} · {result['duration_ms']} ms")
        return result
    except Exception as exc:
        result = {"scenario": name, "verdict": "indéterminé", "evidence": repr(exc)[:400], "requests": 0,
                  "duration_ms": round((time.perf_counter() - start) * 1000, 2)}
        trace(on_line, f"└─ INDÉTERMINÉ · {result['evidence']}")
        return result


def token_from(response):
    found = re.search(r"""name=[\"']csrf_token[\"'] value=[\"']([^\"']+)[\"']""", response.text)
    return found.group(1) if found else ""


def notes_snapshot(response_text):
    owner = re.search(r'<section class="note-list" data-owner-id="(\d+)"', response_text)
    notes = {}
    pattern = re.compile(
        r'<article class="note-card" data-note-id="(\d+)".*?'
        r'<p class="note-current-body" data-note-body>(.*?)</p>', re.DOTALL
    )
    for note_id, body in pattern.findall(response_text):
        notes[int(note_id)] = html.unescape(body)
    return (int(owner.group(1)) if owner else None), notes


def login(session, base, username, password, counters, on_line=None, performance=None, context="identifiants masqués"):
    page = http_request(session, "GET", base + "/login", counters, on_line, performance=performance)
    payload = {"username": username, "password": password, "csrf_token": token_from(page)}
    return http_request(session, "POST", base + "/login", counters, on_line,
                        note=context + " · secret masqué", performance=performance,
                        data=payload, allow_redirects=False, timeout=4)


def run(base, configuration="Configuration actuelle", username="alice", password="alice123", on_line=None):
    campaign_started = time.perf_counter()
    request_metrics = []
    trace(on_line, f"SECURITY LAB · cible {base}")
    trace(on_line, "Les corps de requête et mots de passe restent masqués.")
    results = []

    def measured_scenario(name, fn):
        request_start = len(request_metrics)
        result = scenario(name, fn, on_line)
        samples = request_metrics[request_start:]
        latencies = sorted(sample["duration_ms"] for sample in samples)
        result["requests"] = len(samples)
        result["response_bytes"] = sum(sample["response_bytes"] for sample in samples)
        result["http_latency_mean_ms"] = round(sum(latencies) / len(latencies), 2) if latencies else None
        result["http_latency_p95_ms"] = round(latencies[max(0, int(len(latencies) * .95 + .999999) - 1)], 2) if latencies else None
        result["http_trace"] = samples
        trace(on_line, "   PERF · " + (f"moyenne {result['http_latency_mean_ms']} ms · p95 {result['http_latency_p95_ms']} ms · {len(samples)} requêtes"
                                        if samples else "aucune requête HTTP mesurée"))
        return result

    def brute():
        s = requests.Session(); count = [0]
        for index, pw in enumerate(PASSWORDS, start=1):
            r = login(s, base, username, pw, count, on_line, request_metrics,
                      context=f"tentative {index}/{len(PASSWORDS)}")
            if r.status_code in (301, 302):
                return True, f"session obtenue après {index} tentatives · secret masqué", count[0]
            if r.status_code == 429: break
        return False, f"aucune session; dernier statut {r.status_code}", count[0]
    results.append(measured_scenario("S1 brute force", brute))

    def sqli():
        s = requests.Session(); count = [0]
        trace(on_line, "Payload SQL de démonstration : username = ' OR '1'='1' --")
        r = login(s, base, "' OR '1'='1' -- ", "x", count, on_line, request_metrics)
        return r.status_code in (301, 302), f"HTTP {r.status_code}", count[0]
    results.append(measured_scenario("S2 injection SQL login", sqli))

    def xss():
        s = requests.Session(); count = [0]
        r = login(s, base, username, password, count, on_line, request_metrics)
        if r.status_code not in (301, 302): return False, "connexion préalable refusée", count[0]
        page = http_request(s, "GET", base + "/comments", count, on_line, performance=request_metrics)
        marker = f'<lab-check data-token="{time.time_ns()}">marqueur</lab-check>'
        r = http_request(s, "POST", base + "/comments", count, on_line,
                         note="marqueur HTML inoffensif", performance=request_metrics,
                         data={"body": marker, "csrf_token": token_from(page)}, allow_redirects=False, timeout=4)
        out = http_request(s, "GET", base + "/comments", count, on_line, performance=request_metrics)
        return marker in out.text, "élément HTML présent sans échappement" if marker in out.text else "élément absent ou échappé", count[0]
    results.append(measured_scenario("S3 XSS stocké (marqueur inerte)", xss))

    def csrf():
        s = requests.Session(); count = [0]
        r = login(s, base, username, password, count, on_line, request_metrics)
        if r.status_code not in (301, 302): return False, "connexion préalable refusée", count[0]
        marker = f"csrf-lab-marker-{time.time_ns()}"
        r = http_request(s, "POST", base + "/comments", count, on_line,
                         note="jeton CSRF volontairement omis", performance=request_metrics,
                         data={"body": marker}, allow_redirects=False, timeout=4)
        return r.status_code in (301, 302), f"HTTP {r.status_code}", count[0]
    results.append(measured_scenario("S4 CSRF sans jeton", csrf))

    def idor():
        s = requests.Session(); count = [0]
        r = login(s, base, username, password, count, on_line, request_metrics)
        if r.status_code not in (301, 302): return False, "connexion préalable refusée", count[0]
        r = http_request(s, "GET", base + "/notes?user_id=2", count, on_line,
                         note="demande des notes du compte 2", performance=request_metrics)
        leaked = "BOB-PRIVATE-9MX" in r.text or "Bienvenue dans SecureWeb, Bob." in r.text
        return leaked, "contenu privé du second compte retourné" if leaked else f"HTTP {r.status_code}; contenu privé absent", count[0]
    results.append(measured_scenario("S5 IDOR", idor))

    def session_reuse():
        s = requests.Session(); count = [0]
        r = login(s, base, username, password, count, on_line, request_metrics)
        if r.status_code not in (301, 302): return False, "connexion préalable refusée", count[0]
        cookie = s.cookies.copy()
        logout_page = http_request(s, "GET", base + "/comments", count, on_line, performance=request_metrics)
        http_request(s, "POST", base + "/logout", count, on_line, note="déconnexion",
                     performance=request_metrics, data={"csrf_token": token_from(logout_page)}, timeout=4)
        stale = requests.Session(); stale.cookies.update(cookie)
        r = http_request(stale, "GET", base + "/notes", count, on_line, note="ancien cookie après déconnexion",
                         performance=request_metrics, timeout=4)
        return r.status_code == 200, f"HTTP après déconnexion: {r.status_code}", count[0]
    results.append(measured_scenario("S6 réutilisation de session", session_reuse))

    def write_sqli():
        s = requests.Session(); count = [0]
        r = login(s, base, username, password, count, on_line, request_metrics)
        if r.status_code not in (301, 302):
            return False, "connexion préalable refusée", count[0], {"_verdict_override": "indéterminé"}
        page = http_request(s, "GET", base + "/notes", count, on_line, performance=request_metrics)
        owner_id, before = notes_snapshot(page.text)
        source_id = next((i for i, body in before.items() if body.startswith("LAB-DEMO-SOURCE:")), None)
        target_id = next((i for i, body in before.items() if body.startswith("LAB-DEMO-TARGET:")), None)
        if owner_id is None or source_id is None or target_id is None or source_id == target_id:
            raise RuntimeError("Il faut les deux notes de démonstration SOURCE et TARGET sur ce compte.")

        marker = f"LAB-WRITE-{time.time_ns()}"
        payload = f"{marker}' WHERE id={target_id} -- "
        trace(on_line, f"Champ testé : notes.body · utilisateur {username} · cible note #{target_id}")
        trace(on_line, f"Payload contrôlé : {payload}")
        details = {
            "target_user": username,
            "target_field": "notes.body",
            "source_note_id": source_id,
            "target_note_id": target_id,
            "payload": payload,
            "before": {str(source_id): before[source_id], str(target_id): before[target_id]},
            "during": {},
            "after": {},
            "restored": False,
        }
        vulnerable = False
        failure = None
        try:
            http_request(s, "POST", f"{base}/notes/{source_id}/edit", count, on_line,
                         note="écriture SQL contrôlée dans le champ body", performance=request_metrics,
                         data={"body": payload, "csrf_token": token_from(page)}, allow_redirects=False)
            during_page = http_request(s, "GET", base + "/notes", count, on_line,
                                       note="lecture de l’état après tentative", performance=request_metrics)
            during_owner, during = notes_snapshot(during_page.text)
            details["during"] = {str(i): during.get(i, "<absente>") for i in (source_id, target_id)}
            vulnerable = marker in during.get(target_id, "")
        except Exception as exc:
            failure = str(exc)
        finally:
            try:
                live_page = http_request(s, "GET", base + "/notes", count, on_line,
                                         note="vérification avant restauration", performance=request_metrics)
                _, live = notes_snapshot(live_page.text)
                for note_id in (target_id, source_id):
                    original = before[note_id]
                    current = live.get(note_id)
                    if current is None or current == original:
                        continue
                    restore_body = original
                    if note_id == target_id and marker in current:
                        restore_body = original.replace("'", "''") + f"' WHERE id={target_id} -- "
                    http_request(s, "POST", f"{base}/notes/{source_id}/edit", count, on_line,
                                 note=f"restauration de la note #{note_id}", performance=request_metrics,
                                 data={"body": restore_body, "csrf_token": token_from(live_page)}, allow_redirects=False)
                    live_page = http_request(s, "GET", base + "/notes", count, on_line,
                                             note="contrôle de restauration", performance=request_metrics)
                    _, live = notes_snapshot(live_page.text)
                details["after"] = {str(i): live.get(i, "<absente>") for i in (source_id, target_id)}
                details["restored"] = all(live.get(i) == before[i] for i in (source_id, target_id))
            except Exception as exc:
                details["restore_error"] = str(exc)
        if failure:
            evidence = f"Erreur pendant la vérification : {failure}"
            details["_verdict_override"] = "indéterminé"
        elif vulnerable:
            evidence = "La note cible a été modifiée par injection ; " + ("donnée restaurée" if details["restored"] else "ÉCHEC DE RESTAURATION")
        else:
            evidence = "L’injection n’a pas atteint la note cible ; " + ("donnée restaurée" if details["restored"] else "ÉCHEC DE RESTAURATION")
        if not details["restored"]:
            details["_verdict_override"] = "indéterminé"
        verdict_override = details.pop("_verdict_override", None)
        extra = {"mutation": details}
        if verdict_override:
            extra["_verdict_override"] = verdict_override
        return vulnerable, evidence, count[0], extra
    results.append(measured_scenario("S7 SQLi écriture contrôlée", write_sqli))

    def legitimate():
        s = requests.Session(); count = [0]
        r = login(s, base, username, password, count, on_line, request_metrics)
        if r.status_code not in (301, 302):
            blocked = int(r.status_code not in (301, 302))
            return False, f"connexion HTTP {r.status_code}", count[0], {
                "legitimate_requests": count[0], "legitimate_blocked": blocked
            }
        page = http_request(s, "GET", base + "/notes", count, on_line, performance=request_metrics)
        cp = http_request(s, "GET", base + "/comments", count, on_line, performance=request_metrics)
        post = http_request(s, "POST", base + "/comments", count, on_line, note="message normal + jeton CSRF",
                            performance=request_metrics,
                            data={"body": f"message-legitime-{time.time_ns()}", "csrf_token": token_from(cp)}, allow_redirects=False, timeout=4)
        ok = page.status_code == 200 and post.status_code in (301, 302)
        blocked = int(r.status_code not in (301, 302)) + int(page.status_code != 200) + int(cp.status_code != 200) + int(post.status_code not in (301, 302))
        return ok, f"notes HTTP {page.status_code}, commentaire HTTP {post.status_code}", count[0], {
            "legitimate_requests": 5, "legitimate_blocked": blocked
        }
    results.append(measured_scenario("L1 trafic légitime", legitimate))

    attacks = [r for r in results if r["scenario"].startswith("S") and r["verdict"] != "indéterminé"]
    legit = [r for r in results if r["scenario"].startswith("L")]
    total = len(attacks)
    elapsed_ms = (time.perf_counter() - campaign_started) * 1000
    latencies = sorted(sample["duration_ms"] for sample in request_metrics)
    percentile = lambda values, p: round(values[max(0, int(len(values) * p + .999999) - 1)], 2) if values else None
    total_requests = len(request_metrics)
    successful_requests = sum(sample["status"] is not None for sample in request_metrics)
    response_bytes = sum(sample["response_bytes"] for sample in request_metrics)
    metrics = {
        "TSA_percent": round(100 * sum(r["verdict"] == "réussi" for r in attacks) / total, 2) if total else None,
        "TB_percent": round(100 * sum(r["verdict"] == "bloqué" for r in attacks) / total, 2) if total else None,
        "TFP_percent": round(100 * sum(r.get("legitimate_blocked", 0) for r in legit) /
                              sum(r.get("legitimate_requests", 0) for r in legit), 2)
                       if sum(r.get("legitimate_requests", 0) for r in legit) else None,
        "mean_scenario_duration_ms": round(sum(r["duration_ms"] for r in results) / len(results), 2),
        "campaign_duration_ms": round(elapsed_ms, 2),
        "requests_total": total_requests,
        "requests_successful": successful_requests,
        "request_rate_per_second": round(total_requests / (elapsed_ms / 1000), 2) if elapsed_ms else None,
        "http_latency_mean_ms": round(sum(latencies) / len(latencies), 2) if latencies else None,
        "http_latency_p50_ms": percentile(latencies, .50),
        "http_latency_p95_ms": percentile(latencies, .95),
        "http_latency_max_ms": round(max(latencies), 2) if latencies else None,
        "response_bytes_total": response_bytes,
        "response_kib_per_second": round(response_bytes / 1024 / (elapsed_ms / 1000), 2) if elapsed_ms else None,
        "indeterminate": sum(r["verdict"] == "indéterminé" for r in results),
    }
    trace(on_line, f"\nPERFORMANCE HTTP · durée {metrics['campaign_duration_ms']} ms · {total_requests} requêtes · "
                    f"moyenne {metrics['http_latency_mean_ms']} ms · p95 {metrics['http_latency_p95_ms']} ms · "
                    f"débit {metrics['request_rate_per_second']} req/s · {response_bytes} octets reçus")
    trace(on_line, "CAMPAGNE TERMINÉE · génération du rapport JSON")
    return {"timestamp_utc": datetime.now(timezone.utc).isoformat(), "configuration": configuration, "base_url": base,
            "results": results, "metrics": metrics}


def main():
    parser = argparse.ArgumentParser(description="Moteur de tests WebSecLab — localhost uniquement")
    parser.add_argument("--target", default="http://127.0.0.1:8765")
    parser.add_argument("--label", default="Configuration actuelle", help="étiquette descriptive du réglage testé")
    parser.add_argument("--username", default="alice")
    parser.add_argument("--password", default="alice123")
    args = parser.parse_args()
    base = checked_target(args.target)
    try:
        requests.get(base + "/health", timeout=2).raise_for_status()
    except requests.RequestException as exc:
        raise SystemExit(f"Application inaccessible: {exc}")
    report = run(base, args.label, args.username, args.password)
    RESULTS.mkdir(exist_ok=True)
    destination = RESULTS / f"campagne_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    for item in report["results"]:
        print(f"{item['scenario']}: {item['verdict']} — {item['evidence']}")
    print("Indicateurs:", json.dumps(report["metrics"], ensure_ascii=False))
    print("Rapport:", destination)


if __name__ == "__main__":
    main()
