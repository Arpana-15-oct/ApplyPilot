# ApplyPilot

Find jobs and internships, tailor your resume to each one without lying, and keep track of every application.

| Folder | What it is |
| --- | --- |
| `applypilot-api` | FastAPI backend: accounts, resume reading, tailoring and truthfulness check, job discovery, PDF export |
| `applypilot-web` | React app: sign in, find jobs, tailor, tracker, apply assist |
| `applypilot-extension` | Chrome extension that fills application forms. You press Submit |

## Run it
```bash
# terminal 1
cd applypilot-api && python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && uvicorn app.main:app --reload

# terminal 2
cd applypilot-web && npm install && npm run dev      # http://localhost:5173
```
Open http://localhost:5173, create an account, upload your resume, then use **Find jobs**.
Install the extension from `applypilot-extension/README.md` when you want form filling.

## What it does and does not do
- Finds jobs from public job APIs and company career boards, scored against your resume.
- Suggests resume edits, each marked verified, needs your confirmation, or blocked. It will not add skills,
  numbers, certifications or years you cannot back up, and it checks your own edits the same way.
- Does **not** scrape LinkedIn, Indeed or Naukri, and does **not** submit applications for you. Both would get
  accounts banned and could send wrong answers to employers.
