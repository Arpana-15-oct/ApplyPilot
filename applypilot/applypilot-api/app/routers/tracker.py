from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from ..db import DB, loads
from ..security import current_user
from ..services import tailoring

router = APIRouter(prefix="/api/applications", tags=["tracker"])

STATUSES = ["saved", "applied", "callback", "interview", "offer", "rejected"]
COLUMNS = [
    ("saved", "Saved", ["saved"]),
    ("applied", "Applied", ["applied"]),
    ("callback", "Callback", ["callback"]),
    ("interview", "Interview", ["interview"]),
    ("closed", "Offer / Rejected", ["offer", "rejected"]),
]
REPLIED = {"callback", "interview", "offer"}
SHOW_PER_COLUMN = 8
FOLLOW_UP_DAYS = 10


class NewApplication(BaseModel):
    role: str
    company: str
    source: str = ""


class StatusChange(BaseModel):
    status: str


def _days_since(ts: str | None) -> int:
    if not ts:
        return 0
    try:
        then = datetime.strptime(ts[:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    except ValueError:
        return 0
    return (datetime.now(timezone.utc) - then).days


def _tailoring_facts(db, row) -> dict | None:
    if not row["tailoring_id"]:
        return None
    t = db.execute("SELECT t.*, r.text AS resume_text FROM tailorings t JOIN resumes r ON r.id = t.resume_id "
                   "WHERE t.id = ?", (row["tailoring_id"],)).fetchone()
    if not t:
        return None
    data, decisions, edits = loads(t["data"], {}), loads(t["decisions"], {}), loads(t["edits"], {})
    v = tailoring.view(data, decisions, edits, t["resume_text"], t["id"])
    accepted = sum(1 for d in decisions.values() if d == "accepted")
    return {"score": v["scoreNow"], "accepted": accepted}


def _card(db, row) -> dict:
    facts = _tailoring_facts(db, row)
    tags, note, alert, action_type, action = [], "", "", "", ""
    if facts:
        tags.append({"text": f"Match {facts['score']}", "tone": "ok" if facts["score"] >= 70 else "warn" if facts["score"] >= 50 else "neutral"})
        if facts["accepted"]:
            tags.append({"text": f"{facts['accepted']} edits accepted", "tone": "brand"})
    if row["status"] == "saved":
        note = "Not applied yet"
    elif row["applied_at"]:
        days = _days_since(row["applied_at"])
        note = f"Applied {row['applied_at'][:10]}"
        if row["status"] == "applied" and days >= FOLLOW_UP_DAYS:
            alert = f"No reply in {days} days. A short follow-up email can help."
            action_type, action = "reply", "I got a reply"
    return {"id": row["id"], "role": row["role"], "company": row["company"], "source": row["source"],
            "tags": tags, "note": note, "alert": alert, "actionType": action_type, "action": action,
            "status": row["status"], "url": row["url"], "tailoring_id": row["tailoring_id"]}


@router.get("")
def board(user=Depends(current_user), db=DB):
    rows = db.execute("SELECT * FROM applications WHERE user_id = ? ORDER BY updated_at DESC, id DESC", (user["id"],)).fetchall()
    cards = [_card(db, r) for r in rows]

    columns = []
    for cid, title, statuses in COLUMNS:
        mine = [c for c in cards if c["status"] in statuses]
        columns.append({"id": cid, "title": title, "count": len(mine), "cards": mine[:SHOW_PER_COLUMN],
                        "more": max(0, len(mine) - SHOW_PER_COLUMN)})

    sent = [r for r in rows if r["status"] != "saved"]
    replied = [r for r in sent if r["status"] in REPLIED or r["status"] == "offer"]
    interviews = [r for r in rows if r["status"] in ("interview", "offer")]
    stats = [
        {"label": "Applications", "value": len(rows)},
        {"label": "Applied", "value": len(sent)},
        {"label": "Reply rate", "value": f"{round(100 * len(replied) / len(sent))}%" if sent else "0%"},
        {"label": "Interviews", "value": len(interviews)},
    ]

    # "What is working": compare applications that got a reply against those that did not.
    groups: dict[str, list[bool]] = {}
    for r in sent:
        facts = _tailoring_facts(db, r)
        if not facts:
            continue
        got = r["status"] in REPLIED
        groups.setdefault("Match score 70 or higher" if facts["score"] >= 70 else "Match score under 70", []).append(got)
        groups.setdefault("Accepted 2 or more suggestions" if facts["accepted"] >= 2 else "Accepted 0-1 suggestions", []).append(got)
    insights = [{"label": k, "hit": sum(v), "total": len(v)} for k, v in sorted(groups.items())]
    return {"stats": stats, "columns": columns, "insights": insights}


@router.post("")
def add(body: NewApplication, user=Depends(current_user), db=DB):
    if not body.role.strip() or not body.company.strip():
        raise HTTPException(422, "Please fill in the role and the company.")
    cur = db.execute("INSERT INTO applications (user_id, role, company, source, status) VALUES (?, ?, ?, ?, 'saved')",
                     (user["id"], body.role.strip()[:120], body.company.strip()[:120], body.source.strip()[:80]))
    return {"id": cur.lastrowid}


@router.patch("/{app_id}")
def move(app_id: int, body: StatusChange, user=Depends(current_user), db=DB):
    if body.status not in STATUSES:
        raise HTTPException(422, "Unknown stage.")
    row = db.execute("SELECT * FROM applications WHERE id = ? AND user_id = ?", (app_id, user["id"])).fetchone()
    if not row:
        raise HTTPException(404, "That application was not found.")
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    applied_at = row["applied_at"] or (now if body.status != "saved" else None)
    db.execute("UPDATE applications SET status = ?, applied_at = ?, updated_at = ? WHERE id = ?",
               (body.status, applied_at, now, app_id))
    return {"ok": True}


@router.delete("/{app_id}")
def remove(app_id: int, user=Depends(current_user), db=DB):
    db.execute("DELETE FROM applications WHERE id = ? AND user_id = ?", (app_id, user["id"]))
    return {"ok": True}
