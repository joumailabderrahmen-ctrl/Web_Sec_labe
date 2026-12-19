from pathlib import Path
import re
import sys

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "RAPPORT_PROJET_SECUREWEB_LAB.md"
OUTPUT = ROOT / "Rapport_Projet_SecureWeb_SecurityLab.docx"
LINES = SOURCE.read_text(encoding="utf-8").replace("\r", "").splitlines()
BODY_WIDTH = 6.27

doc = Document()
section = doc.sections[0]
section.page_width = Inches(8.27)
section.page_height = Inches(11.69)
section.top_margin = Inches(0.85)
section.bottom_margin = Inches(0.78)
section.left_margin = Inches(1.0)
section.right_margin = Inches(1.0)
section.header_distance = Inches(0.35)
section.footer_distance = Inches(0.35)

styles = doc.styles
normal = styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(11.5)
normal.font.color.rgb = RGBColor(32, 33, 36)
normal.paragraph_format.line_spacing = 1.12
normal.paragraph_format.space_after = Pt(6)
for name, size, color, before, after in [
    ("Heading 1", 16, "17365D", 20, 9),
    ("Heading 2", 13.5, "2F5597", 15, 6),
    ("Heading 3", 12, "486581", 11, 4),
]:
    style = styles[name]
    style.font.name = "Times New Roman"
    style.font.size = Pt(size)
    style.font.bold = True
    style.font.color.rgb = RGBColor.from_string(color)
    style.paragraph_format.space_before = Pt(before)
    style.paragraph_format.space_after = Pt(after)
    style.paragraph_format.keep_with_next = True
styles["Caption"].font.name = "Times New Roman"
styles["Caption"].font.size = Pt(9.5)
styles["Caption"].font.italic = True
styles["Caption"].font.color.rgb = RGBColor(82, 96, 109)
styles["Caption"].paragraph_format.keep_with_next = True

def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)

def set_cell_margins(cell, top=80, start=100, bottom=80, end=100):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for m, v in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{m}"))
        if node is None:
            node = OxmlElement(f"w:{m}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(v))
        node.set(qn("w:type"), "dxa")

def add_page_field(paragraph):
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar"); begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = " PAGE "
    separate = OxmlElement("w:fldChar"); separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t"); text.text = "1"
    end = OxmlElement("w:fldChar"); end.set(qn("w:fldCharType"), "end")
    run._r.extend([begin, instr, separate, text, end])
    run.font.name = "Times New Roman"; run.font.size = Pt(9); run.font.color.rgb = RGBColor(123, 135, 148)

header = section.header.paragraphs[0]
header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
r = header.add_run("SecureWeb et Security Lab — Rapport de projet")
r.font.name = "Times New Roman"; r.font.size = Pt(8.5); r.font.color.rgb = RGBColor(123, 135, 148)
footer = section.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = footer.add_run("Projet de fin d’études · 2026–2027    —    Page ")
r.font.name = "Times New Roman"; r.font.size = Pt(8.5); r.font.color.rgb = RGBColor(123, 135, 148)
add_page_field(footer)

def add_inline(paragraph, text):
    token_re = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)")
    pos = 0
    for match in token_re.finditer(text):
        if match.start() > pos:
            paragraph.add_run(text[pos:match.start()])
        token = match.group(0)
        if token.startswith("**"):
            run = paragraph.add_run(token[2:-2]); run.bold = True
        elif token.startswith("`"):
            run = paragraph.add_run(token[1:-1]); run.font.name = "Consolas"; run.font.size = Pt(9); run.font.color.rgb = RGBColor(56, 93, 56)
        else:
            run = paragraph.add_run(token[1:-1]); run.italic = True
        pos = match.end()
    if pos < len(text):
        paragraph.add_run(text[pos:])
    for run in paragraph.runs:
        if not run.font.name:
            run.font.name = "Times New Roman"

def add_body(text, align=None, style=None):
    p = doc.add_paragraph(style=style)
    if align is not None:
        p.alignment = align
    add_inline(p, text)
    return p

def add_heading(text, level, page_break=False):
    p = doc.add_heading(text, level=level)
    if page_break:
        p.paragraph_format.page_break_before = True
    p.paragraph_format.keep_with_next = True
    return p

def add_table(rows):
    ncols = max(len(row) for row in rows)
    table = doc.add_table(rows=0, cols=ncols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    widths = [BODY_WIDTH / ncols] * ncols
    for ri, row in enumerate(rows):
        cells = table.add_row().cells
        for ci in range(ncols):
            text = row[ci] if ci < len(row) else ""
            cell = cells[ci]
            cell.width = Inches(widths[ci])
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            set_cell_margins(cell)
            if ri == 0:
                set_cell_shading(cell, "17365D")
            elif ri % 2 == 0:
                set_cell_shading(cell, "F1F4F8")
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.0
            add_inline(p, text)
            for run in p.runs:
                run.font.name = "Times New Roman"
                run.font.size = Pt(8.2)
                if ri == 0:
                    run.font.bold = True
                    run.font.color.rgb = RGBColor(255, 255, 255)
        table.rows[-1]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    doc.add_paragraph().paragraph_format.space_after = Pt(3)
    return table

def add_code(lines):
    for line in lines:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.25)
        p.paragraph_format.right_indent = Inches(0.15)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        pPr = p._p.get_or_add_pPr()
        shd = OxmlElement("w:shd"); shd.set(qn("w:fill"), "F3F5F4"); pPr.append(shd)
        run = p.add_run(line if line else " ")
        run.font.name = "Consolas"; run.font.size = Pt(9); run.font.color.rgb = RGBColor(49, 78, 62)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)

def add_placeholder(raw):
    is_figure = raw.startswith("Figure")
    if is_figure:
        match = re.match(r"Figure\s+(\d+)\s*[—-]\s*([^.]*)\.?(.*)", raw)
        num = match.group(1) if match else ""
        caption = match.group(2).strip() if match else raw
        instruction = match.group(3).strip() if match else "Capture à insérer."
    else:
        num = ""
        caption = ""
        instruction = raw
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.columns[0].width = Inches(BODY_WIDTH)
    cell = table.cell(0, 0); cell.width = Inches(BODY_WIDTH)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    set_cell_shading(cell, "F3F5F7")
    set_cell_margins(cell, top=300, bottom=300, start=250, end=250)
    p = cell.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(12)
    rr = p.add_run("ZONE RÉSERVÉE — CAPTURE / PIÈCE À INSÉRER")
    rr.bold = True; rr.font.name = "Times New Roman"; rr.font.size = Pt(11); rr.font.color.rgb = RGBColor(72, 101, 129)
    p2 = cell.add_paragraph(); p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p2.paragraph_format.space_after = Pt(10)
    rr = p2.add_run(instruction or "Insérer ici une capture réelle de l’interface locale.")
    rr.font.name = "Times New Roman"; rr.font.size = Pt(9); rr.font.color.rgb = RGBColor(82, 96, 109)
    doc.add_paragraph()
    if is_figure:
        cap = doc.add_paragraph(style="Caption")
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.add_run(f"Figure {num} — " + caption)
        cap.paragraph_format.keep_with_next = False

def add_toc_field():
    p = doc.add_paragraph()
    run = p.add_run()
    begin = OxmlElement("w:fldChar"); begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = ' TOC \\o "1-3" \\h \\z \\u '
    separate = OxmlElement("w:fldChar"); separate.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t"); placeholder.text = "Ouvrir dans Word, sélectionner cette table puis choisir Mettre à jour les champs."
    end = OxmlElement("w:fldChar"); end.set(qn("w:fldCharType"), "end")
    run._r.extend([begin, instr, separate, placeholder, end])

# Cover page with unresolved academic identity fields left for the student.
title_idx = next(i for i, x in enumerate(LINES) if x.startswith("# "))
prelim_idx = LINES.index("## Pages préliminaires")
cover_meta_start = LINES.index("### Page de garde", prelim_idx) + 1
cover_meta_end = LINES.index("### Dédicaces", cover_meta_start)
report_title = LINES[title_idx][2:].strip()
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(50); p.paragraph_format.space_after = Pt(65)
r = p.add_run("[LOGO DE L’ÉTABLISSEMENT À INSÉRER]"); r.font.name="Times New Roman"; r.font.size=Pt(13); r.font.color.rgb=RGBColor(96,125,139)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("PROJET DE FIN D’ÉTUDES"); r.bold=True; r.font.name="Times New Roman"; r.font.size=Pt(15); r.font.color.rgb=RGBColor(53,80,112)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before=Pt(12); p.paragraph_format.space_after=Pt(18)
r = p.add_run(report_title); r.bold=True; r.font.name="Times New Roman"; r.font.size=Pt(20); r.font.color.rgb=RGBColor(23,54,93)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after=Pt(48)
r = p.add_run("SecureWeb et Security Lab"); r.italic=True; r.font.name="Times New Roman"; r.font.size=Pt(15); r.font.color.rgb=RGBColor(72,101,129)
for line in LINES[cover_meta_start:cover_meta_end]:
    if not line.strip(): continue
    p = doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after=Pt(10)
    add_inline(p, line.strip())
p = doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before=Pt(35)
r = p.add_run("Casablanca, Maroc — 10 décembre 2026"); r.font.name="Times New Roman"; r.font.size=Pt(10); r.font.color.rgb=RGBColor(82,96,109)
doc.add_page_break()

i = prelim_idx
while i < len(LINES):
    if cover_meta_start <= i < cover_meta_end:
        i += 1; continue
    line = LINES[i].strip()
    if i == prelim_idx:
        add_heading("Pages préliminaires", 1); i += 1; continue
    if line.startswith(":::capture"):
        block=[]; i+=1
        while i < len(LINES) and not LINES[i].strip().startswith(":::"):
            block.append(LINES[i].strip())
            i+=1
        add_placeholder(" ".join(block)); i+=1; continue
    if line.startswith("```"):
        code=[]; i+=1
        while i < len(LINES) and not LINES[i].strip().startswith("```"):
            code.append(LINES[i]); i+=1
        add_code(code); i+=1; continue
    if line.startswith("|"):
        rows=[]
        while i < len(LINES) and LINES[i].strip().startswith("|"):
            row=[x.strip() for x in LINES[i].strip().strip("|").split("|")]
            if not all(re.fullmatch(r":?-{3,}:?", x) for x in row): rows.append(row)
            i+=1
        if rows: add_table(rows)
        continue
    if line.startswith("# "):
        i+=1; continue
    if re.match(r"^#{2,4}\s", line):
        depth=len(line)-len(line.lstrip("#")); text=line[depth:].strip()
        if text == "Page de garde": i+=1; continue
        if text == "Sommaire":
            add_heading(text, 2); add_toc_field();
            p=doc.add_paragraph("Après insertion des captures, actualiser la table des matières dans Word (clic droit, Mettre à jour les champs).")
            p.paragraph_format.space_after=Pt(10)
            i+=1; continue
        level=max(1,depth-1)
        top_break=(depth==2 and text not in ("Pages préliminaires",))
        add_heading(text, level, page_break=top_break)
        i+=1; continue
    if not line:
        i+=1; continue
    if line.startswith("[TABLE DES MATIÈRES WORD"):
        i+=1; continue
    if line.startswith("- "):
        p=doc.add_paragraph(style="List Bullet"); add_inline(p,line[2:]); i+=1; continue
    if re.match(r"^\d+\.\s",line):
        p=doc.add_paragraph(); p.paragraph_format.left_indent=Inches(.22); add_inline(p,line); i+=1; continue
    p=doc.add_paragraph(); add_inline(p,line)
    i+=1

# Ensure Word refreshes TOC and page-number fields on opening.
settings = doc.settings.element
update = OxmlElement("w:updateFields"); update.set(qn("w:val"), "true"); settings.append(update)
doc.core_properties.title = report_title
doc.core_properties.subject = "Rapport scientifique de projet en sécurité Web"
doc.core_properties.author = "[Nom et prénom de l’étudiant]"
doc.save(OUTPUT)
print(f"Rapport créé : {OUTPUT} ({OUTPUT.stat().st_size} octets)")
