import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel

from ..db import DB, loads
from ..security import current_user
from ..services import exporter, tailoring

router = APIRouter(prefix="/api/tailor", tags=["tailor"])


class NewTailoring(BaseModel):
    description: str
    resume_id: int
    title: str | None = None
    company: str | None = None
    location: str | None = None
    source: str | None = None
    url: str | None = None


class Decision(BaseModel):
    suggestion_id: str
    decision: str
    text: str | None = None


def create_tailoring(db, user_id: int, body: NewTailoring) -> dict:
    """Shared with the jobs router. Creates the tailoring and puts it in the tracker as Saved."""
    resume = db.execute("SELECT * FROM resumes WHERE id = ? AND user_id = ?", (body.resume_id, user_id)).fetchone()
    if not resume:
        raise HTTPException(404, "That resume was not found. Please upload it again.")
    jd = body.description.strip()
    if len(jd) < 20:
        raise HTTPException(422, "The job description is too short to work with.")
    if len(jd) > 30000:
        raise HTTPException(422, "The job description is too long. Paste just the posting.")
    data = tailoring.create(resume["text"], jd, body.title or "", body.company or "", body.location or "",
                            body.source or "Pasted", body.url or "")
    cur = db.execute("INSERT INTO tailorings (user_id, resume_id, data) VALUES (?, ?, ?)",
                     (user_id, resume["id"], json.dumps(data)))
    tid = cur.lastrowid
    job = data["job"]
    db.execute(
        "INSERT INTO applications (user_id, tailoring_id, role, company, source, url, status) VALUES (?, ?, ?, ?, ?, ?, 'saved')",
        (user_id, tid, job["title"], job["company"], job["source"], job["url"]),
    )
    return tailoring.view(data, {}, {}, resume["text"], tid)


def load(db, user_id: int, tid: int):
    row = db.execute(
        "SELECT t.*, r.text AS resume_text, r.filename AS resume_filename FROM tailorings t "
        "JOIN resumes r ON r.id = t.resume_id WHERE t.id = ? AND t.user_id = ?", (tid, user_id)).fetchone()
    if not row:
        raise HTTPException(404, "That tailored resume was not found.")
    return row, loads(row["data"], {}), loads(row["decisions"], {}), loads(row["edits"], {})


@router.post("")
def create(body: NewTailoring, user=Depends(current_user), db=DB):
    return create_tailoring(db, user["id"], body)


@router.get("/{tid}")
def get(tid: int, user=Depends(current_user), db=DB):
    row, data, decisions, edits = load(db, user["id"], tid)
    return tailoring.view(data, decisions, edits, row["resume_text"], tid)


@router.put("/{tid}/decisions")
def decide(tid: int, body: Decision, user=Depends(current_user), db=DB):
    row, data, decisions, edits = load(db, user["id"], tid)
    try:
        decisions, edits = tailoring.decide(data, decisions, edits, row["resume_text"], body.suggestion_id,
                                            body.decision, body.text)
    except tailoring.DecisionError as err:
        raise HTTPException(err.status, {"message": str(err), "issues": [{"message": m} for m in err.issues]})
    db.execute("UPDATE tailorings SET decisions = ?, edits = ? WHERE id = ?", (json.dumps(decisions), json.dumps(edits), tid))
    return tailoring.view(data, decisions, edits, row["resume_text"], tid)


def _export(db, user, tid):
    row, data, decisions, edits = load(db, user["id"], tid)
    text = tailoring.render_resume(data, decisions, edits, row["resume_text"])
    job = data["job"]
    return text, data, job


@router.get("/{tid}/export")
def export_text(tid: int, user=Depends(current_user), db=DB):
    text, data, job = _export(db, user, tid)
    return {"filename": exporter.safe_filename(data.get("candidate", ""), job["company"] or job["title"], ext="txt"), "text": text}


@router.get("/{tid}/export.pdf")
def export_pdf(tid: int, user=Depends(current_user), db=DB):
    text, data, job = _export(db, user, tid)
    name = exporter.safe_filename(data.get("candidate", ""), job["company"] or job["title"], ext="pdf")
    return Response(exporter.to_pdf(text), media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{name}"', "X-Filename": name,
                             "Access-Control-Expose-Headers": "X-Filename, Content-Disposition"})


@router.post("/{tid}/apply")
def mark_applied(tid: int, user=Depends(current_user), db=DB):
    load(db, user["id"], tid)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    cur = db.execute(
        "UPDATE applications SET status = 'applied', applied_at = COALESCE(applied_at, ?), updated_at = ? "
        "WHERE tailoring_id = ? AND user_id = ? AND status = 'saved'", (now, now, tid, user["id"]))
    return {"ok": True, "changed": cur.rowcount}
