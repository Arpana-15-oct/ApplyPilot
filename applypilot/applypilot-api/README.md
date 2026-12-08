# ApplyPilot API

FastAPI backend for ApplyPilot. SQLite storage, sign-in with tokens, resume reading (PDF, DOCX, TXT),
the tailoring engine with its truthfulness check, job discovery, PDF export and the autofill data.

```bash
cd applypilot-api
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # optional, everything has a default
uvicorn app.main:app --reload   # http://localhost:8000  (API docs at /docs)
pytest                          # 21 tests
```

## How the tailoring works
1. Reads the resume into sections and bullets, and finds skills in the job description from a vocabulary of about 150 skills.
2. Every missing skill is checked against the resume and gets a status:
   - **verified**: a bullet already shows it (for example "endpoints with Flask" and the job wants REST APIs).
   - **needs_input**: plausible (a similar tool is listed) but only the person can confirm it.
   - **blocked**: years of experience, certifications or degrees the resume does not show. Cannot be added.
3. Edits typed by the person go through the same check: no new skills, no invented numbers.
4. The ATS score is the share of the job's skills the resume covers (85%) plus resume structure (15%).
   It is a guide, not what any real employer system computes.

Set `ANTHROPIC_API_KEY` to let Claude word the verified bullets more naturally. The result still has to pass the check.

## Job discovery
Uses sources that allow it: Remotive and Arbeitnow (no key), Adzuna (free key), and public Greenhouse and
Lever career boards for companies you list in `.env`. It does not scrape LinkedIn, Indeed or Naukri, which
forbid it and block it. Jobs are refreshed when the person presses the button and in the background every
`JOB_REFRESH_HOURS` hours (0 turns that off).

## Endpoints
`/api/auth/{register,login,me}` · `/api/resumes` · `/api/tailor` (+ `/{id}`, `/decisions`, `/export`, `/export.pdf`, `/apply`)
· `/api/applications` · `/api/profile` · `/api/autofill/{id}` · `/api/preferences` · `/api/jobs` (+ `/refresh`, `/{id}/tailor`)

## Before you put it on the internet
Set `JWT_SECRET`, put it behind HTTPS, set `CORS_ORIGINS` to your site, and add rate limiting on
`/api/auth/*`. SQLite is fine for one server and a few hundred people.
