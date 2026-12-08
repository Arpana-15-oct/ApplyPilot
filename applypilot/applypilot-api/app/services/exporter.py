"""Plain text and PDF versions of the tailored resume."""
import re

from fpdf import FPDF

from .resume_parser import BULLET_RE, heading_section

_REPLACE = {"•": "-", "–": "-", "—": "-", "‘": "'", "’": "'", "“": '"', "”": '"',
            "…": "...", " ": " ", "●": "-", "▪": "-", "→": "->"}


def safe_filename(*parts: str, ext: str) -> str:
    base = "_".join(re.sub(r"[^A-Za-z0-9]+", "_", p).strip("_") for p in parts if p and p.strip())
    return f"{base or 'Resume'}_tailored.{ext}"[:100]


def _latin(text: str) -> str:
    for a, b in _REPLACE.items():
        text = text.replace(a, b)
    return text.encode("latin-1", "replace").decode("latin-1")


def to_pdf(text: str) -> bytes:
    pdf = FPDF(format="A4")
    pdf.set_margins(18, 16, 18)
    pdf.set_auto_page_break(True, 16)
    pdf.add_page()
    first = True
    for raw in text.split("\n"):
        line = raw.rstrip()
        if not line.strip():
            pdf.ln(2.5)
            continue
        clean = _latin(line.strip())
        if first:
            pdf.set_font("Helvetica", "B", 18)
            pdf.multi_cell(0, 8, clean, new_x="LMARGIN", new_y="NEXT")
            first = False
            continue
        if heading_section(line.strip().rstrip(":")):
            pdf.ln(2)
            pdf.set_font("Helvetica", "B", 11)
            pdf.multi_cell(0, 6, clean.upper(), new_x="LMARGIN", new_y="NEXT")
            y = pdf.get_y()
            pdf.set_draw_color(180, 180, 180)
            pdf.line(18, y, 192, y)
            pdf.ln(1.5)
            continue
        pdf.set_font("Helvetica", "", 10)
        if BULLET_RE.match(line):
            body = _latin(BULLET_RE.sub("", line).strip())
            pdf.set_x(22)
            pdf.multi_cell(0, 5, "- " + body, new_x="LMARGIN", new_y="NEXT")
        else:
            pdf.multi_cell(0, 5, clean, new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
