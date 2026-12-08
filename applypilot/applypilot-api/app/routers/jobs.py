"""Job discovery: saved search preferences, fetching from the sources, and a match score per job."""
import json
import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from ..db import DB, loads
from ..security import current_user
from ..services import job_sources, tailoring
from ..services.skills import expand, find_skills
from .tailor import NewTailoring, create_tailoring

router = APIRouter(prefix="/api", tags=["jobs"])

DEFAULT_PREFS = {"keywords": "", "location": "", "job_type": "any", "remote_only": False}


class Preferences(BaseModel):
    keywords: str = ""
    location: str = ""
    job_type: str = "any"
    remote_only: bool = False


def read_prefs(db, user_id: int) -> dict:
    row = db.execute("SELECT data FROM preferences WHERE user_id = ?", (user_id,)).fetchone()
    return {**DEFAULT_PREFS, **(loads(row["data"], {}) if row else {})}


def refresh_for_user(db: sqlite3.Connection, user_id: int, client=None) -> dict:
    """Fetch jobs for this person's preferences and store the new ones."""
    prefs = read_prefs(db, user_id)
    jobs, report = job_sources.fetch_all(prefs, client)
    added = 0
    for j in jobs[:400]:
        cur = db.execute(
            "INSERT OR IGNORE INTO jobs (user_id, source, title, company, location, url, description, job_type, remote, posted_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user_id, j["source"], j["title"][:200], j["company"][:120], j["location"][:120], j["url"],
             j["description"][:20000], j["job_type"], int(j["remote"]), j["posted_at"]))
        added += cur.rowcount
    db.execute("DELETE FROM jobs WHERE user_id = ? AND fetched_at < datetime('now', '-45 days')", (user_id,))
    return {"added": added, "found": len(jobs), "sources": report}


@router.get("/preferences")
def get_prefs(user=Depends(current_user), db=DB):
    return read_prefs(db, user["id"])


@router.put("/preferences")
def put_prefs(body: Preferences, user=Depends(current_user), db=DB):
    if body.job_type not in ("any", "internship", "fulltime"):
        raise HTTPException(422, "Job type must be any, internship or fulltime.")
    clean = {"keywords": body.keywords.strip()[:300], "location": body.location.strip()[:100],
             "job_type": body.job_type, "remote_only": body.remote_only}
    db.execute("INSERT INTO preferences (user_id, data) VALUES (?, ?) ON CONFLICT(user_id) DO UPDATE SET data = excluded.data",
               (user["id"], json.dumps(clean)))
    return clean


@router.post("/jobs/refresh")
def refresh(user=Depends(current_user), db=DB):
    prefs = read_prefs(db, user["id"])
    if not prefs["keywords"].strip() and prefs["job_type"] == "any":
        raise HTTPException(422, "Add a few keywords first, for example: python, react, data analyst.")
    return refresh_for_user(db, user["id"])


@router.get("/jobs")
def list_jobs(q: str = "", type: str = Query("any"), source: str = "", limit: int = Query(60, le=200),
              user=Depends(current_user), db=DB):
    resume = db.execute("SELECT text FROM resumes WHERE user_id = ? ORDER BY id DESC LIMIT 1", (user["id"],)).fetchone()
    rows = db.execute("SELECT * FROM jobs WHERE user_id = ? ORDER BY fetched_at DESC, id DESC LIMIT 400", (user["id"],)).fetchall()
    have = expand(find_skills(resume["text"])) if resume else set()
    out = []
    for r in rows:
        if q and q.lower() not in f"{r['title']} {r['company']} {r['description'][:800]}".lower():
            continue
        if type in ("internship", "fulltime") and r["job_type"] != type:
            continue
        if source and not r["source"].lower().startswith(source.lower()):
            continue
        weights = tailoring.jd_weights(f"{r['title']}\n{r['description']}")
        match = None
        matched, missing = [], []
        if resume and weights:
            match = tailoring.score_text(resume["text"], weights)
            ordered = sorted(weights, key=lambda s: -weights[s])
            matched = [s for s in ordered if s in have][:5]
            missing = [s for s in ordered if s not in have][:5]
        out.append({"id": r["id"], "title": r["title"], "company": r["company"], "location": r["location"],
                    "source": r["source"], "url": r["url"], "job_type": r["job_type"], "remote": bool(r["remote"]),
                    "posted_at": r["posted_at"], "match": match, "matched": matched, "missing": missing,
                    "snippet": r["description"][:240]})
    out.sort(key=lambda j: (-(j["match"] if j["match"] is not None else -1)))
    return {"jobs": out[:limit], "total": len(out), "has_resume": resume is not None}


@router.post("/jobs/{job_id}/tailor")
def tailor_for_job(job_id: int, user=Depends(current_user), db=DB):
    job = db.execute("SELECT * FROM jobs WHERE id = ? AND user_id = ?", (job_id, user["id"])).fetchone()
    if not job:
        raise HTTPException(404, "That job was not found.")
    resume = db.execute("SELECT id FROM resumes WHERE user_id = ? ORDER BY id DESC LIMIT 1", (user["id"],)).fetchone()
    if not resume:
        raise HTTPException(409, "Upload your resume first, then tailor it for this job.")
    return create_tailoring(db, user["id"], NewTailoring(
        description=f"{job['title']}\n{job['description']}", resume_id=resume["id"], title=job["title"],
        company=job["company"], location=job["location"], source=job["source"], url=job["url"]))
