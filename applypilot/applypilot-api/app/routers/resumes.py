from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from .. import config
from ..db import DB
from ..security import current_user
from ..services.resume_parser import extract_text

router = APIRouter(prefix="/api/resumes", tags=["resumes"])


def _out(row) -> dict:
    return {"id": row["id"], "filename": row["filename"], "created_at": row["created_at"], "chars": len(row["text"])}


@router.post("")
async def upload(file: UploadFile = File(...), user=Depends(current_user), db=DB):
    data = await file.read(config.MAX_UPLOAD_BYTES + 1)
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise HTTPException(413, "That file is larger than 5 MB.")
    filename = (file.filename or "resume.txt")[:120]
    text = extract_text(filename, data)
    cur = db.execute("INSERT INTO resumes (user_id, filename, text) VALUES (?, ?, ?)", (user["id"], filename, text))
    return _out(db.execute("SELECT * FROM resumes WHERE id = ?", (cur.lastrowid,)).fetchone())


@router.get("/latest")
def latest(user=Depends(current_user), db=DB):
    row = db.execute("SELECT * FROM resumes WHERE user_id = ? ORDER BY id DESC LIMIT 1", (user["id"],)).fetchone()
    if not row:
        raise HTTPException(404, "No resume uploaded yet.")
    return _out(row)
