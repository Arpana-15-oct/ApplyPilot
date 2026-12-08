import json

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from ..db import DB, loads
from ..security import current_user

router = APIRouter(prefix="/api", tags=["profile"])
FIELDS = ["full_name", "email", "phone", "notice_period", "expected_ctc", "linkedin", "github"]


def read_profile(db, user_id: int) -> dict:
    row = db.execute("SELECT data FROM profiles WHERE user_id = ?", (user_id,)).fetchone()
    saved = loads(row["data"], {}) if row else {}
    return {k: saved.get(k, "") for k in FIELDS}


class Profile(BaseModel):
    full_name: str = ""
    email: str = ""
    phone: str = ""
    notice_period: str = ""
    expected_ctc: str = ""
    linkedin: str = ""
    github: str = ""


@router.get("/profile")
def get_profile(user=Depends(current_user), db=DB):
    return read_profile(db, user["id"])


@router.put("/profile")
def put_profile(body: Profile, user=Depends(current_user), db=DB):
    clean = {k: str(v).strip()[:200] for k, v in body.model_dump().items()}
    db.execute(
        "INSERT INTO profiles (user_id, data) VALUES (?, ?) ON CONFLICT(user_id) DO UPDATE SET data = excluded.data",
        (user["id"], json.dumps(clean)),
    )
    return clean
