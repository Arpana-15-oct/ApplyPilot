import os
import sys
import tempfile
from pathlib import Path

os.environ["APPLYPILOT_DATA_DIR"] = tempfile.mkdtemp(prefix="applypilot-test-")
os.environ["JOB_REFRESH_HOURS"] = "0"
os.environ["ANTHROPIC_API_KEY"] = ""
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

RESUME = """Riya Sharma
riya@example.com | +91 98765 43210 | github.com/riya

SKILLS
Python, Java, Flask, MySQL, React, Git

EXPERIENCE
Software Intern, Acme Corp
Jun 2024 - Aug 2024
- Built backend endpoints with Flask and wrote pytest tests for 12 modules
- Fixed 20 bugs in the checkout flow and reviewed teammates' pull requests
- Worked in two-week sprints with a team of five

PROJECTS
Expense Tracker
- Developed a React dashboard that shows spending analysis charts for users

EDUCATION
B.Tech Computer Science, 2021 - 2025
"""

JD = """Backend Engineer Intern
We need Python, Django, PostgreSQL and Docker. You know REST APIs, CI/CD, Agile and unit testing.
Nice: AWS, Kubernetes. Needs 3+ years of experience. AWS Certified Solutions Architect preferred.
"""


@pytest.fixture(scope="session")
def client():
    from app.main import app
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def auth(client):
    """A fresh signed-in user. Returns (headers, email)."""
    import uuid
    email = f"user-{uuid.uuid4().hex[:8]}@example.com"
    r = client.post("/api/auth/register", json={"email": email, "password": "correct horse", "name": "Test"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}, email


@pytest.fixture()
def resume_id(client, auth):
    headers, _ = auth
    r = client.post("/api/resumes", files={"file": ("riya.txt", RESUME.encode(), "text/plain")}, headers=headers)
    assert r.status_code == 200, r.text
    return r.json()["id"]
