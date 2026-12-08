from fastapi import APIRouter, Depends

from ..db import DB
from ..security import current_user
from ..services import autofill, exporter
from .profile import read_profile
from .tailor import load

router = APIRouter(prefix="/api/autofill", tags=["autofill"])


@router.get("/{tid}")
def get(tid: int, user=Depends(current_user), db=DB):
    row, data, _, _ = load(db, user["id"], tid)
    job = data["job"]
    job_info = {"title": job["title"], "company": job["company"] or "the company", "source": job["source"],
                "url": job["url"], "skills": list(data["weights"].keys())}
    name = exporter.safe_filename(data.get("candidate", ""), job["company"] or job["title"], ext="pdf")
    fields = autofill.build(read_profile(db, user["id"]), row["resume_text"], job_info, row["resume_filename"], name)
    return {"job": {k: v for k, v in job_info.items() if k != "skills"}, "fields": fields,
            "resume_pdf": f"/api/tailor/{tid}/export.pdf"}
