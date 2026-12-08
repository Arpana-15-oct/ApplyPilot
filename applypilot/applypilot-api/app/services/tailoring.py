"""The tailoring engine.

Given a resume and a job description it finds which skills the job asks for, which of them the resume
already shows, and proposes careful edits for the rest. Every proposal gets a truthfulness status:

  verified     the resume itself backs this up (the bullet already shows what the job asks for)
  needs_input  plausible but not proven; the person must confirm they really have the skill
  blocked      claims something the resume cannot support (years, certifications, degrees)

The same checker guards edits the person types in, so nobody can add a skill or a number the resume
does not support. Nothing here calls a network service except the optional wording helper in llm.py.
"""
import re
from collections import Counter

from . import llm
from .resume_parser import (
    Line, bullet_body, estimate_years, guess_name, heading_section, parse_lines,
)
from .skills import EVIDENCE, EVIDENCE_TOOLS, CERT_PATTERNS, expand, find_skills, find_spans, related_in

MAX_SUGGESTIONS = 8
MAX_BLOCKED = 3
NUM_RE = re.compile(r"\d+(?:[.,]\d+)?%?")


# ---------------------------------------------------------------- scoring

def structure_score(text: str) -> float:
    """0..1: does the resume have the parts an applicant tracking system looks for."""
    lines = parse_lines(text)
    sections = {l.section for l in lines}
    checks = [
        bool(re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)),
        bool(re.search(r"\d{10}|\d{3,5}[\s-]\d{4,5}", text)),
        bool(sections & {"experience", "projects"}),
        "skills" in sections,
        "education" in sections,
        sum(1 for l in lines if l.is_bullet) >= 3,
    ]
    return sum(checks) / len(checks)


def score_text(text: str, weights: dict[str, float]) -> int:
    have = expand(find_skills(text))
    total = sum(weights.values())
    coverage = sum(w for s, w in weights.items() if s in have) / total if total else 0.7
    return round(100 * (0.85 * coverage + 0.15 * structure_score(text)))


def jd_weights(jd: str) -> dict[str, float]:
    counts = Counter(name for name, _ in find_spans(jd))
    return {s: 1 + 0.5 * min(c - 1, 3) for s, c in counts.items()}


# ---------------------------------------------------------------- truthfulness

def check_text(new_text: str, original: str, resume_text: str, extra_allowed: str | None = None) -> list[str]:
    """Problems with a rewritten bullet. Empty list means it is safe."""
    issues = []
    if not new_text.strip():
        issues.append("The line is empty.")
    if len(new_text) > 400:
        issues.append("The line is too long for a resume bullet. Keep it under 400 characters.")
    allowed = expand(find_skills(resume_text))
    if extra_allowed:
        allowed |= {extra_allowed}
    for skill in sorted(find_skills(new_text) - allowed):
        issues.append(f"“{skill}” is not on your resume, so it cannot be added here. Remove it, or add it to your resume first.")
    known = set(NUM_RE.findall(original)) | set(NUM_RE.findall(resume_text))
    for num in sorted(set(NUM_RE.findall(new_text)) - known):
        issues.append(f"The number {num} is not in your resume. Invented figures are not allowed.")
    return issues


# ---------------------------------------------------------------- building suggestions

def _word_hits(text: str, terms: list[str]) -> list[str]:
    low = text.lower()
    return [t for t in terms if re.search(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", low)]


def _weave(body: str, skill: str) -> str:
    return f"{body.rstrip(' .;,')}, demonstrating {skill}."


def _skills_line(lines: list[Line]) -> Line | None:
    cands = [l for l in lines if l.section == "skills" and l.text.strip()]
    if not cands:
        return None
    return max(cands, key=lambda l: l.text.count(","))


def _years_required(jd: str) -> int:
    nums = [int(n) for n in re.findall(r"(\d{1,2})\s*\+?\s*(?:-\s*\d+\s*)?(?:years|yrs)", jd, re.I)]
    return max(nums) if nums else 0


def _blocked(jd: str, resume_text: str, lines: list[Line]) -> list[dict]:
    out = []
    low_resume = resume_text.lower()

    need = _years_required(jd)
    if need >= 2:
        exp_text = "\n".join(l.text for l in lines if l.section == "experience")
        have = estimate_years(exp_text)
        if have + 0.5 < need:
            out.append({
                "skill": f"{need}+ years of experience", "section": "Summary",
                "suggested": f"{need}+ years of professional experience.",
                "reason": f"The job asks for {need}+ years. Your resume shows about {have:g}. This line would claim more than your resume supports, so it is blocked.",
            })

    for pat in CERT_PATTERNS:
        m = re.search(pat, jd, re.I)
        if m:
            cert = re.sub(r"\s+", " ", m.group(0)).strip(" -")
            cert = re.split(r"\s+(?:preferred|required|desired|is|are|or|and|plus|a|an|will|would|can)\b", cert)[0].strip(" -")
            if cert.lower() not in low_resume and "certified" not in low_resume:
                out.append({
                    "skill": cert, "section": "Certifications", "suggested": cert.title() if cert.islower() else cert,
                    "reason": f"The job mentions {cert}, and your resume lists no such certification. You can only list a certification you hold.",
                })
        if len(out) >= MAX_BLOCKED:
            break

    deg = re.search(r"(master'?s|m\.?s\.?c?\b|ph\.?d|doctorate)", jd, re.I)
    if deg and not re.search(r"master|m\.?s\.?c?\b|ph\.?d|m\.?tech|mba", low_resume):
        out.append({
            "skill": deg.group(0), "section": "Education", "suggested": f"{deg.group(0).title()} degree",
            "reason": f"The job mentions a {deg.group(0)}, and your resume lists no degree at that level. It cannot be added.",
        })
    return out[:MAX_BLOCKED]


def build_suggestions(resume_text: str, jd: str, weights: dict[str, float]) -> list[dict]:
    lines = parse_lines(resume_text)
    bullets = [l for l in lines if l.is_bullet]
    skills_line = _skills_line(lines)
    have = expand(find_skills(resume_text))
    gaps = sorted((s for s in weights if s not in have), key=lambda s: -weights[s])

    used: set[int] = set()
    out: list[dict] = []
    skills_line_text = skills_line.text.strip() if skills_line else ""

    def where(line: Line) -> str:
        label = {"experience": "Experience", "projects": "Projects", "other": "Other"}.get(line.section, line.section.title())
        return f"{label} · {line.heading}" if line.heading and len(line.heading) < 60 else label

    for skill in gaps:
        if len([s for s in out]) >= MAX_SUGGESTIONS:
            break

        # 1. A bullet already describes this, so the wording can be made explicit.
        terms = EVIDENCE.get(skill)
        if terms and bullets:
            best, best_hits = None, []
            for b in bullets:
                if b.idx in used:
                    continue
                _, body = bullet_body(b.text)
                hits = _word_hits(body, terms)
                hits += sorted(find_skills(body) & EVIDENCE_TOOLS.get(skill, set()))
                if len(hits) > len(best_hits):
                    best, best_hits = b, hits
            if best:
                used.add(best.idx)
                _, body = bullet_body(best.text)
                suggested = _weave(body, skill)
                strong = len(best_hits) >= 2
                if strong:
                    suggested = llm.polish(body, skill, resume_text, check_text) or suggested
                item = {
                    "kind": "replace", "line": best.idx, "skill": skill, "section": where(best),
                    "status": "verified" if strong else "needs_input",
                    "original": body, "suggested": suggested,
                    "trace": f"Based on “{', '.join(best_hits)}” already in this bullet.",
                }
                if not strong:
                    item["warning"] = (f"This bullet hints at {skill} (it mentions “{best_hits[0]}”), "
                                       f"but only add it if you really did this work.")
                out.append(item)
                continue

        # 2. A similar tool is listed, so offer the missing one for the person to confirm.
        rel = related_in(skill, have)
        if rel and skills_line:
            new_line = skills_line_text.rstrip(" ,;.") + f", {skill}"
            out.append({
                "kind": "append", "line": skills_line.idx, "skill": skill, "section": "Skills",
                "status": "needs_input", "original": skills_line_text, "suggested": new_line,
                "warning": f"Your resume lists {rel}, which is similar, but not {skill}. Only add it if you have really used {skill}.",
            })

    for b in _blocked(jd, resume_text, lines):
        out.append({"kind": "none", "line": -1, "status": "blocked", **b})

    for i, item in enumerate(out, 1):
        item["id"] = f"s{i}"
    return out


# ---------------------------------------------------------------- the stored record

def _paragraphs(jd: str, have: set[str]) -> list[list[dict]]:
    paras = []
    for chunk in [c.strip() for c in re.split(r"\n+", jd) if c.strip()]:
        parts, pos = [], 0
        for skill, (a, b) in find_spans(chunk):
            if a > pos:
                parts.append({"kind": "text", "text": chunk[pos:a]})
            parts.append({"kind": "match" if skill in have else "gap", "text": chunk[a:b]})
            pos = b
        if pos < len(chunk):
            parts.append({"kind": "text", "text": chunk[pos:]})
        paras.append(parts)
    return paras


def _infer_title(jd: str) -> str:
    for line in jd.split("\n"):
        line = line.strip(" #*-\t")
        if line:
            return line[:90] if len(line) <= 90 else "Job posting"
    return "Job posting"


def create(resume_text: str, jd: str, title: str = "", company: str = "", location: str = "",
           source: str = "Pasted", url: str = "") -> dict:
    weights = jd_weights(jd)
    have = expand(find_skills(resume_text))
    suggestions = build_suggestions(resume_text, jd, weights)
    matched = [s for s in weights if s in have]

    everything = _render(resume_text, suggestions, {s["id"]: "accepted" for s in suggestions}, {})
    return {
        "job": {
            "title": title.strip() or _infer_title(jd), "company": company.strip(), "location": location.strip(),
            "source": source, "url": url, "raw": jd,
            "matchedCount": len(matched), "gapCount": len(weights) - len(matched),
            "description": _paragraphs(jd, have),
        },
        "weights": weights,
        "suggestions": suggestions,
        "score": {"before": score_text(resume_text, weights), "max": score_text(everything, weights)},
        "candidate": guess_name(resume_text),
    }


# ---------------------------------------------------------------- applying decisions

def _render(resume_text: str, suggestions: list[dict], decisions: dict, edits: dict) -> str:
    lines = resume_text.split("\n")
    for s in suggestions:
        if decisions.get(s["id"]) != "accepted" or s["status"] == "blocked":
            continue
        i = s["line"]
        if s["kind"] == "replace":
            marker, _ = bullet_body(lines[i])
            lines[i] = marker + (edits.get(s["id"]) or s["suggested"])
        elif s["kind"] == "append":
            lines[i] = lines[i].rstrip(" ,;.") + f", {s['skill']}"
    return "\n".join(lines)


def render_resume(data: dict, decisions: dict, edits: dict, resume_text: str) -> str:
    return _render(resume_text, data["suggestions"], decisions, edits)


def view(data: dict, decisions: dict, edits: dict, resume_text: str, tailoring_id: int) -> dict:
    """The JSON the web app draws."""
    current = _render(resume_text, data["suggestions"], decisions, edits)
    have_now = expand(find_skills(current))
    have_before = expand(find_skills(resume_text))
    weights = data["weights"]
    by_skill = {s["skill"]: s for s in data["suggestions"]}

    gaps = []
    for skill in sorted((s for s in weights if s not in have_now), key=lambda s: -weights[s]):
        sug = by_skill.get(skill)
        if sug and sug["status"] == "verified":
            hint = "Suggestion ready, backed by your resume"
        elif sug:
            hint = "Suggestion ready, needs your confirmation"
        elif (rel := related_in(skill, have_before)):
            hint = f"You list {rel}, which is similar"
        else:
            hint = "Not on your resume. Add only if you have used it"
        gaps.append({"name": skill, "hint": hint})
    for s in data["suggestions"]:
        if s["status"] == "blocked":
            gaps.append({"name": s["skill"], "hint": "Credential or level. Cannot be added unless you have it"})

    shown = []
    for s in data["suggestions"]:
        item = {k: s.get(k) for k in ("id", "section", "status", "original", "suggested", "trace", "warning", "reason") if s.get(k) is not None}
        shown.append(item)

    return {
        "id": tailoring_id,
        "job": {k: v for k, v in data["job"].items() if k != "raw"},
        "suggestions": shown,
        "score": data["score"],
        "scoreNow": score_text(current, weights),
        "skillGaps": gaps,
        "decisions": decisions,
        "edits": edits,
    }


class DecisionError(Exception):
    def __init__(self, message: str, issues: list[str] | None = None, status: int = 422):
        super().__init__(message)
        self.issues = issues or []
        self.status = status


def decide(data: dict, decisions: dict, edits: dict, resume_text: str, sid: str, decision: str, text: str | None) -> tuple[dict, dict]:
    """Validate and apply one decision. Returns the new (decisions, edits). Raises DecisionError."""
    sug = next((s for s in data["suggestions"] if s["id"] == sid), None)
    if not sug:
        raise DecisionError("That suggestion does not exist.", status=404)
    if decision not in ("accepted", "original", "skipped"):
        raise DecisionError("Unknown decision.", status=422)
    if sug["status"] == "blocked":
        raise DecisionError("This line is blocked.", [sug["reason"]])

    decisions, edits = dict(decisions), dict(edits)
    if decision == "accepted":
        if text is not None and sug["kind"] == "replace" and sug["status"] == "verified":
            clean = text.strip()
            issues = check_text(clean, sug["original"], resume_text, sug["skill"])
            if issues:
                raise DecisionError("That wording adds something your resume does not support.", issues)
            edits[sid] = clean
        elif sug["status"] == "needs_input" and sug["kind"] == "replace" and text is not None:
            clean = text.strip()
            issues = check_text(clean, sug["original"], resume_text, sug["skill"])
            if issues:
                raise DecisionError("That wording adds something your resume does not support.", issues)
            edits[sid] = clean
    decisions[sid] = decision
    return decisions, edits
