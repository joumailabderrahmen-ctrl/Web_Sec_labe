"""PDF export détaillé des rapports JSON du Lab."""

import html
import io
import os
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle, KeepTogether


GREEN = colors.HexColor("#587b27")
DARK = colors.HexColor("#26332a")
LIGHT = colors.HexColor("#edf2e9")
LINE = colors.HexColor("#d4ddd0")


def _fonts():
    fonts_dir = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    regular, bold = fonts_dir / "arial.ttf", fonts_dir / "arialbd.ttf"
    if regular.exists() and bold.exists():
        if "LabArial" not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont("LabArial", str(regular)))
            pdfmetrics.registerFont(TTFont("LabArial-Bold", str(bold)))
        return "LabArial", "LabArial-Bold"
    return "Helvetica", "Helvetica-Bold"


def _text(value):
    safe = html.escape(str(value if value is not None else "—"), quote=True)
    return safe.replace("\n", "<br/>")


def build_pdf(report):
    regular, bold = _fonts()
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="LabTitle", parent=styles["Title"], fontName=bold,
                              fontSize=21, leading=26, textColor=DARK, alignment=TA_LEFT, spaceAfter=7))
    styles.add(ParagraphStyle(name="LabSection", parent=styles["Heading2"], fontName=bold,
                              fontSize=12, leading=15, textColor=GREEN, spaceBefore=9, spaceAfter=5))
    styles.add(ParagraphStyle(name="LabBody", parent=styles["BodyText"], fontName=regular,
                              fontSize=8.5, leading=11, textColor=DARK, wordWrap="CJK"))
    styles.add(ParagraphStyle(name="LabSmall", parent=styles["BodyText"], fontName=regular,
                              fontSize=7, leading=9, textColor=DARK, wordWrap="CJK"))
    styles.add(ParagraphStyle(name="LabCellHead", parent=styles["BodyText"], fontName=bold,
                              fontSize=7.5, leading=9, textColor=colors.white))
    styles.add(ParagraphStyle(name="LabCell", parent=styles["BodyText"], fontName=regular,
                              fontSize=7, leading=9, textColor=DARK, wordWrap="CJK"))

    def p(value, style="LabCell"):
        return Paragraph(_text(value), styles[style])

    def table(rows, widths, header=True):
        cooked = [[p(cell, "LabCellHead" if header and row_index == 0 else "LabCell")
                   for cell in row] for row_index, row in enumerate(rows)]
        result = Table(cooked, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
        commands = [("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("GRID", (0, 0), (-1, -1), .35, LINE),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
        if header:
            commands.append(("BACKGROUND", (0, 0), (-1, 0), DARK))
            commands.append(("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]))
        else:
            commands.append(("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, LIGHT]))
        result.setStyle(TableStyle(commands))
        return result

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), rightMargin=14*mm, leftMargin=14*mm,
                            topMargin=14*mm, bottomMargin=16*mm, title="Rapport Security Lab",
                            author="Security Lab")
    story = [Paragraph("Rapport détaillé de campagne", styles["LabTitle"]),
             p("SECURITY LAB · rapport généré à partir des échanges HTTP observés.", "LabBody"), Spacer(1, 6)]

    story.append(Paragraph("Périmètre et horodatage", styles["LabSection"]))
    metadata = [
        ["Cible", report.get("base_url", "—"), "Configuration", report.get("configuration", "—")],
        ["Campagne UTC", report.get("timestamp_utc", "—"), "Origine", "Machine du Lab · boucle locale"],
        ["Portée", "Requêtes HTTP vers une cible locale autorisée", "Secrets", "Mots de passe et corps de connexion masqués"],
    ]
    story.append(table(metadata, [28*mm, 92*mm, 28*mm, 102*mm], header=False))

    metrics = report.get("metrics", {})
    story.append(Paragraph("Indicateurs de performance et sécurité", styles["LabSection"]))
    metric_rows = [
        ["Mesure", "Valeur", "Mesure", "Valeur"],
        ["Attaques réussies", f"{metrics.get('TSA_percent', '—')} %", "Attaques bloquées", f"{metrics.get('TB_percent', '—')} %"],
        ["Requêtes légitimes bloquées", f"{metrics.get('TFP_percent', '—')} %", "Durée totale", f"{metrics.get('campaign_duration_ms', '—')} ms"],
        ["Requêtes émises", metrics.get("requests_total", "—"), "Débit moyen", f"{metrics.get('request_rate_per_second', '—')} req/s"],
        ["Latence moyenne", f"{metrics.get('http_latency_mean_ms', '—')} ms", "Latence p50 / p95", f"{metrics.get('http_latency_p50_ms', '—')} / {metrics.get('http_latency_p95_ms', '—')} ms"],
        ["Latence maximale", f"{metrics.get('http_latency_max_ms', '—')} ms", "Réponses reçues", f"{metrics.get('response_bytes_total', '—')} octets"],
    ]
    story.append(table(metric_rows, [58*mm, 75*mm, 58*mm, 59*mm]))

    story.append(Paragraph("Résumé des scénarios", styles["LabSection"]))
    scenario_rows = [["Scénario", "Verdict", "Requêtes", "Durée", "Latence moyenne / p95", "Preuve observée"]]
    for item in report.get("results", []):
        scenario_rows.append([item.get("scenario", "—"), item.get("verdict", "—"), item.get("requests", "—"),
                              f"{item.get('duration_ms', '—')} ms",
                              f"{item.get('http_latency_mean_ms', '—')} / {item.get('http_latency_p95_ms', '—')} ms",
                              item.get("evidence", "—")])
    story.append(table(scenario_rows, [49*mm, 25*mm, 20*mm, 25*mm, 38*mm, 93*mm]))

    for item in report.get("results", []):
        mutation = item.get("mutation")
        if mutation:
            story.append(Paragraph("Écriture contrôlée · " + _text(item.get("scenario", "")), styles["LabSection"]))
            story.append(p(f"Utilisateur ciblé : {mutation.get('target_user')} · champ : {mutation.get('target_field')} · "
                           f"note source #{mutation.get('source_note_id')} · note cible #{mutation.get('target_note_id')} · "
                           f"restauration : {'réussie' if mutation.get('restored') else 'à vérifier'}", "LabBody"))
            story.append(p("Payload de test : " + str(mutation.get("payload", "—")), "LabSmall"))
            state_rows = [["Enregistrement", "Avant", "Pendant la tentative", "Après restauration"]]
            before, during, after = mutation.get("before", {}), mutation.get("during", {}), mutation.get("after", {})
            for key in sorted(set(before) | set(during) | set(after), key=str):
                state_rows.append([f"Note #{key}", before.get(key, "—"), during.get(key, "—"), after.get(key, "—")])
            story.append(table(state_rows, [25*mm, 67*mm, 102*mm, 67*mm]))

    story.append(Paragraph("Trace HTTP horodatée", styles["LabSection"]))
    for item in report.get("results", []):
        trace_rows = [["Heure UTC", "Méthode", "Chemin", "HTTP", "Latence", "Octets", "Contexte"]]
        for event in item.get("http_trace", []):
            trace_rows.append([event.get("timestamp_utc", "—"), event.get("method", "—"), event.get("path", "—"),
                               event.get("status") if event.get("status") is not None else "Échec",
                               f"{event.get('duration_ms', 0):.2f} ms", event.get("response_bytes", 0),
                               event.get("note", "") or item.get("scenario", "")])
        if len(trace_rows) > 1:
            story.append(KeepTogether([Paragraph(_text(item.get("scenario", "Scénario")), styles["LabBody"]),
                                       Spacer(1, 3), table(trace_rows, [38*mm, 15*mm, 76*mm, 15*mm, 20*mm, 17*mm, 78*mm]),
                                       Spacer(1, 7)]))

    story.append(Spacer(1, 8))
    story.append(p("Les latences sont mesurées par le Lab et comprennent l’aller-retour HTTP. Elles ne représentent pas le CPU ou la mémoire de la cible. "
                   "Le Lab conserve les rapports dans son dossier local ; les scénarios d’écriture enregistrent les valeurs avant, pendant et après restauration.", "LabSmall"))

    def footer(canvas, document):
        canvas.saveState()
        canvas.setFont(regular, 7)
        canvas.setFillColor(colors.HexColor("#718071"))
        canvas.drawString(14*mm, 8*mm, "Security Lab · rapport local")
        canvas.drawRightString(landscape(A4)[0] - 14*mm, 8*mm, f"Page {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    buffer.seek(0)
    return buffer
