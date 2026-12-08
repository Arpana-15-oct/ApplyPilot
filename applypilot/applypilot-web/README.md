# ApplyPilot Web

React (Vite) + React Router + Tailwind frontend for ApplyPilot. It talks to the FastAPI backend in `applypilot-api`.

## Run both together

Terminal 1, backend:
```bash
cd applypilot-api
source .venv/bin/activate
uvicorn app.main:app --reload        # http://localhost:8000
```

Terminal 2, frontend:
```bash
cd applypilot-web
npm install
npm run dev                          # http://localhost:5173
```

If the backend is on another address, copy `.env.example` to `.env` and change `VITE_API_URL`.
The backend only allows `http://localhost:5173` by default (`CORS_ORIGINS` there).

## Screens

| Route | What it does |
| --- | --- |
| `/login` | Create an account or sign in |
| `/jobs` | Set what you want, fetch jobs from public boards, see a match score, tailor in one click |
| `/` | Upload a resume (or reuse your last one), paste a job description |
| `/tailor/:id` | Suggestions with truthfulness status, accept / edit / keep original, live ATS score, download, mark as applied |
| `/tracker` | Board of applications, move between stages, add by hand, "what is working" |
| `/assist/:id` | Preview of what the Chrome extension would fill, plus your details form |

## Where things live

```
src/lib/api.js        every backend call (one function per endpoint)
src/lib/useAsync.js   load data, with loading / error / reload
src/pages/            Upload, Tailor, Tracker, Assist
src/components/       Layout, SuggestionCard, small UI pieces
```

The score and the truthfulness check are calculated by the backend. The frontend only shows them.

## Not built yet

- Password reset and email verification
- Applying without the extension (by design the person always presses Submit)
