"""Turn an uploaded file into text, then into lines tagged with the section they sit in."""
import io
import re
from dataclasses import dataclass

from fastapi import HTTPException

SECTION_WORDS = {
    "summary": ["summary", "profile", "objective", "about me", "about"],
    "experience": ["experience", "work experience", "professional experience", "employment", "internships", "internship", "work history"],
    "projects": ["projects", "personal projects", "academic projects", "key projects"],
    "skills": ["skills", "technical skills", "key skills", "core competencies", "technologies", "tech stack"],
    "education": ["education", "academics", "academic background", "qualifications"],
    "certifications": ["certifications", "certificates", "licenses", "courses"],
    "other": ["achievements", "awards", "publications", "activities", "extracurricular", "interests", "languages", "volunteering", "leadership"],
}
_HEADING_LOOKUP = {w: sec for sec, words in SECTION_WORDS.items() for w in words}
BULLET_RE = re.compile(r"^\s*([•●▪◦‣⁃\-\*–·▪►➢✓])\s+")


def extract_text(filename: str, data: bytes) -> str:
    name = filename.lower()
    try:
        if name.endswith(".pdf"):
            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(data))
            text = "\n".join((page.extract_text() or "") for page in reader.pages)
        elif name.endswith(".docx"):
            import docx

            doc = docx.Document(io.BytesIO(data))
            lines = [p.text for p in doc.paragraphs]
            for table in doc.tables:
                for row in table.rows:
                    lines.append(" | ".join(c.text.strip() for c in row.cells))
            text = "\n".join(lines)
        elif name.endswith(".txt"):
            text = data.decode("utf-8", errors="replace")
        else:
            raise HTTPException(400, "Please upload a PDF, DOCX or TXT file.")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(400, "We could not read that file. Try saving it again as PDF or DOCX.")
    text = text.replace("\r", "").replace("\x00", "")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if len(text) < 30:
        raise HTTPException(
            400, "That file has almost no readable text. If it is a scan, upload a text-based PDF or a DOCX instead."
        )
    return text


@dataclass
class Line:
    idx: int
    text: str
    section: str  # summary | experience | projects | skills | education | ... | header
    heading: str  # nearest short title line above, like a company name
    is_bullet: bool


def heading_section(line: str) -> str | None:
    clean = re.sub(r"[^a-z& ]", "", line.lower()).strip()
    if not clean or len(line) > 40:
        return None
    return _HEADING_LOOKUP.get(clean)


def parse_lines(text: str) -> list[Line]:
    section, heading = "header", ""
    out: list[Line] = []
    for idx, raw in enumerate(text.split("\n")):
        line = raw.strip()
        sec = heading_section(line.rstrip(":")) if line else None
        if sec:
            section, heading = sec, ""
            out.append(Line(idx, raw, "heading", "", False))
            continue
        marker = BULLET_RE.match(raw)
        is_bullet = False
        if line and section in ("experience", "projects", "other"):
            if marker:
                is_bullet = True
            elif len(line) >= 45 and not line.isupper():
                is_bullet = True
            elif len(line) < 80:
                heading = line
        out.append(Line(idx, raw, section, heading, is_bullet))
    return out


def bullet_body(raw: str) -> tuple[str, str]:
    """('  - ', 'Built a thing') -> split a raw line into its marker and its words."""
    m = BULLET_RE.match(raw)
    if m:
        return raw[: m.end()], raw[m.end():].strip()
    indent = raw[: len(raw) - len(raw.lstrip())]
    return indent, raw.strip()


def guess_name(text: str) -> str:
    for line in text.split("\n")[:5]:
        line = line.strip()
        if 2 <= len(line) <= 40 and re.fullmatch(r"[A-Za-z][A-Za-z .'-]+", line) and len(line.split()) <= 4:
            return line.title() if line.isupper() else line
    return ""


def guess_contacts(text: str) -> dict:
    email = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
    phone = re.search(r"(?:\+\d{1,3}[\s-]?)?(?:\(?\d{3,5}\)?[\s-]?)?\d{3,5}[\s-]?\d{4,5}", text)
    linkedin = re.search(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[\w-]+/?", text, re.I)
    github = re.search(r"(?:https?://)?(?:www\.)?github\.com/[\w-]+/?", text, re.I)
    return {
        "email": email.group(0) if email else "",
        "phone": phone.group(0).strip() if phone and len(re.sub(r"\D", "", phone.group(0))) >= 10 else "",
        "linkedin": linkedin.group(0) if linkedin else "",
        "github": github.group(0) if github else "",
    }


def estimate_years(text: str) -> float:
    """Rough years of work shown by date ranges like 'Jun 2021 - Aug 2023' or '2019 - Present'."""
    import datetime

    now = datetime.date.today().year + datetime.date.today().month / 12
    months = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}
    rx = re.compile(
        r"(?:(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+)?((?:19|20)\d{2})\s*(?:-|–|—|to)\s*"
        r"(?:(?:(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+)?((?:19|20)\d{2})|(present|current|now|ongoing))",
        re.I,
    )
    spans = []
    for m in rx.finditer(text):
        a = int(m.group(2)) + (months.get((m.group(1) or "jan").lower()[:3], 1) - 1) / 12
        if m.group(5):
            b = now
        else:
            b = int(m.group(4)) + (months.get((m.group(3) or "dec").lower()[:3], 12)) / 12
        if b > a and b - a < 50:
            spans.append((a, b))
    spans.sort()
    total, cur_end = 0.0, -1.0
    for a, b in spans:  # merge overlaps so two jobs at once do not double count
        if a > cur_end:
            total += b - a
            cur_end = b
        elif b > cur_end:
            total += b - cur_end
            cur_end = b
    return round(total, 1)
