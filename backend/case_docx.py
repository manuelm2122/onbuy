import re
from io import BytesIO
from datetime import datetime, timezone

from docx import Document
from docx.shared import Pt, RGBColor

INLINE_RE = re.compile(r"(\*\*.+?\*\*|(?<!\*)\*[^*\n]+\*(?!\*))")


def _runs(par, text: str, bold: bool = False):
    for part in INLINE_RE.split(text):
        if not part:
            continue
        if part.startswith("**"):
            par.add_run(part[2:-2]).bold = True
        elif part.startswith("*"):
            par.add_run(part[1:-1]).italic = True
        else:
            par.add_run(part).bold = bold


def _table(doc, lines: list):
    rows = []
    for line in lines:
        cells = [c.strip() for c in line.strip("|").split("|")]
        if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
            rows.append(cells)
    if not rows:
        return
    ncols = max(len(r) for r in rows)
    table = doc.add_table(rows=len(rows), cols=ncols)
    table.style = "Table Grid"
    for i, row in enumerate(rows):
        for j, cell in enumerate(row + [""] * (ncols - len(row))):
            par = table.cell(i, j).paragraphs[0]
            _runs(par, cell, bold=i == 0)
    doc.add_paragraph()


def build_docx(title: str, content: str, case_id: str) -> bytes:
    doc = Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)
    doc.add_heading(title, 0)
    meta = doc.add_paragraph().add_run(f"OnBuySolutions — Emitido el {datetime.now(timezone.utc).strftime('%d/%m/%Y')} — Expediente {case_id}")
    meta.font.size = Pt(9)
    meta.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

    lines = (content or "").split("\n")
    i = 0
    while i < len(lines):
        s = lines[i].strip()
        if not s or s == "---":
            i += 1
            continue
        if s.startswith("|"):
            block = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                block.append(lines[i].strip())
                i += 1
            _table(doc, block)
            continue
        heading = re.match(r"^(#{1,3})\s+(.*)", s)
        if heading:
            doc.add_heading(re.sub(r"\*+", "", heading.group(2)), len(heading.group(1)))
        elif re.match(r"^[-*]\s+", s):
            _runs(doc.add_paragraph(style="List Bullet"), re.sub(r"^[-*]\s+", "", s))
        else:
            _runs(doc.add_paragraph(), s)
        i += 1

    note = doc.add_paragraph().add_run(
        "Documento elaborado por el módulo de Consultoría de OnBuySolutions mediante Inteligencia Artificial con supervisión humana requerida "
        "(Ley N° 31814 y D.S. N° 115-2025-PCM). No sustituye el patrocinio de un abogado colegiado ni la firma de un contador público colegiado."
    )
    note.italic = True
    note.font.size = Pt(8)
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()
