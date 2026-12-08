"""Job discovery from sources that allow it.

We only use public job APIs and public company career boards. We do not scrape LinkedIn, Indeed or
Naukri: that breaks their terms and gets blocked. Every source is wrapped so one failing never stops
the others. Each fetcher returns a list of dicts:
  {source, title, company, location, url, description, job_type, remote, posted_at}
"""
import html
import re
from typing import Callable

import httpx

from .. import config

UA = {"User-Agent": "ApplyPilot/1.0 (personal job search tool)"}
TIMEOUT = 20


def _text(raw: str | None) -> str:
    """HTML -> readable text with line breaks kept."""
    if not raw:
        return ""
    raw = html.unescape(raw)
    raw = re.sub(r"(?i)<br\s*/?>|</p>|</li>|</h\d>|</div>", "\n", raw)
    raw = re.sub(r"(?i)<li[^>]*>", "- ", raw)
    raw = re.sub(r"<[^>]+>", "", raw)
    raw = re.sub(r"[ \t\r\f\v]+", " ", raw)
    return re.sub(r"\n\s*\n+", "\n", raw).strip()


def _kind(title: str, text: str = "") -> str:
    return "internship" if re.search(r"\bintern(ship|s)?\b|\btrainee\b|\bapprentice", f"{title}", re.I) else "fulltime"


def _matches(prefs: dict, job: dict) -> bool:
    """Light filter on top of whatever the source did itself."""
    kind = prefs.get("job_type", "any")
    if kind in ("internship", "fulltime") and job["job_type"] != kind:
        return False
    if prefs.get("remote_only") and not job["remote"]:
        return False
    words = [w.lower() for w in re.split(r"[,\n]+", prefs.get("keywords", "")) if w.strip()]
    if words:
        hay = f"{job['title']} {job['description'][:1500]}".lower()
        if not any(w.strip() in hay for w in words):
            return False
    loc = prefs.get("location", "").strip().lower()
    if loc and not job["remote"] and loc not in job["location"].lower():
        return False
    return True


# ------------------------------------------------------------------ sources

def remotive(prefs: dict, client: httpx.Client) -> list[dict]:
    keyword = (re.split(r"[,\n]+", prefs.get("keywords", ""))[0] or "").strip()
    r = client.get("https://remotive.com/api/remote-jobs", params={"search": keyword, "limit": 60})
    r.raise_for_status()
    out = []
    for j in r.json().get("jobs", []):
        out.append({
            "source": "Remotive", "title": j.get("title", ""), "company": j.get("company_name", ""),
            "location": j.get("candidate_required_location") or "Remote", "url": j.get("url", ""),
            "description": _text(j.get("description")), "job_type": _kind(j.get("title", "")),
            "remote": True, "posted_at": j.get("publication_date"),
        })
    return out


def arbeitnow(prefs: dict, client: httpx.Client) -> list[dict]:
    r = client.get("https://www.arbeitnow.com/api/job-board-api")
    r.raise_for_status()
    out = []
    for j in r.json().get("data", []):
        out.append({
            "source": "Arbeitnow", "title": j.get("title", ""), "company": j.get("company_name", ""),
            "location": j.get("location", ""), "url": j.get("url", ""), "description": _text(j.get("description")),
            "job_type": _kind(j.get("title", "")), "remote": bool(j.get("remote")), "posted_at": None,
        })
    return out


def adzuna(prefs: dict, client: httpx.Client) -> list[dict]:
    if not (config.ADZUNA_APP_ID and config.ADZUNA_APP_KEY):
        return []
    what = " ".join(w.strip() for w in re.split(r"[,\n]+", prefs.get("keywords", "")) if w.strip()) or "software"
    if prefs.get("job_type") == "internship" and "intern" not in what.lower():
        what += " intern"
    params = {"app_id": config.ADZUNA_APP_ID, "app_key": config.ADZUNA_APP_KEY, "results_per_page": 50,
              "what": what, "content-type": "application/json"}
    if prefs.get("location"):
        params["where"] = prefs["location"]
    r = client.get(f"https://api.adzuna.com/v1/api/jobs/{config.ADZUNA_COUNTRY}/search/1", params=params)
    r.raise_for_status()
    out = []
    for j in r.json().get("results", []):
        out.append({
            "source": "Adzuna", "title": j.get("title", ""), "company": (j.get("company") or {}).get("display_name", ""),
            "location": (j.get("location") or {}).get("display_name", ""), "url": j.get("redirect_url", ""),
            "description": _text(j.get("description")), "job_type": _kind(j.get("title", "")),
            "remote": "remote" in j.get("title", "").lower(), "posted_at": j.get("created"),
        })
    return out


def greenhouse(prefs: dict, client: httpx.Client) -> list[dict]:
    out = []
    for board in config.GREENHOUSE_BOARDS:
        r = client.get(f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs", params={"content": "true"})
        if r.status_code != 200:
            continue
        for j in r.json().get("jobs", []):
            loc = (j.get("location") or {}).get("name", "")
            out.append({
                "source": f"Greenhouse: {board}", "title": j.get("title", ""), "company": board.replace("-", " ").title(),
                "location": loc, "url": j.get("absolute_url", ""), "description": _text(j.get("content")),
                "job_type": _kind(j.get("title", "")), "remote": "remote" in loc.lower(), "posted_at": j.get("updated_at"),
            })
    return out


def lever(prefs: dict, client: httpx.Client) -> list[dict]:
    out = []
    for company in config.LEVER_COMPANIES:
        r = client.get(f"https://api.lever.co/v0/postings/{company}", params={"mode": "json"})
        if r.status_code != 200:
            continue
        for j in r.json():
            cats = j.get("categories") or {}
            loc = cats.get("location", "")
            out.append({
                "source": f"Lever: {company}", "title": j.get("text", ""), "company": company.replace("-", " ").title(),
                "location": loc, "url": j.get("hostedUrl", ""),
                "description": j.get("descriptionPlain") or _text(j.get("description")),
                "job_type": _kind(j.get("text", "")), "remote": "remote" in (loc + (j.get("workplaceType") or "")).lower(),
                "posted_at": None,
            })
    return out


SOURCES: dict[str, Callable] = {
    "Remotive": remotive, "Arbeitnow": arbeitnow, "Adzuna": adzuna, "Greenhouse": greenhouse, "Lever": lever,
}


def fetch_all(prefs: dict, client: httpx.Client | None = None) -> tuple[list[dict], dict[str, str]]:
    """Run every source. Returns (jobs, {source: 'ok N' | error message})."""
    own = client is None
    client = client or httpx.Client(headers=UA, timeout=TIMEOUT, follow_redirects=True)
    jobs, report = [], {}
    try:
        for name, fn in SOURCES.items():
            if name == "Adzuna" and not (config.ADZUNA_APP_ID and config.ADZUNA_APP_KEY):
                report[name] = "not set up (optional: add ADZUNA_APP_ID and ADZUNA_APP_KEY)"
                continue
            if name == "Greenhouse" and not config.GREENHOUSE_BOARDS:
                report[name] = "not set up (optional: add GREENHOUSE_BOARDS)"
                continue
            if name == "Lever" and not config.LEVER_COMPANIES:
                report[name] = "not set up (optional: add LEVER_COMPANIES)"
                continue
            try:
                found = [j for j in fn(prefs, client) if j["url"] and j["title"]]
                kept = [j for j in found if _matches(prefs, j)]
                jobs.extend(kept)
                report[name] = f"{len(kept)} matching of {len(found)}"
            except Exception as exc:  # one source down must not stop the rest
                report[name] = f"failed: {type(exc).__name__}"
    finally:
        if own:
            client.close()
    return jobs, report
