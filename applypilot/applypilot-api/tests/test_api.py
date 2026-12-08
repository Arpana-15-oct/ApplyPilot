import httpx
from conftest import JD, RESUME


def test_register_login_and_protection(client):
    assert client.get("/api/applications").status_code == 401
    r = client.post("/api/auth/register", json={"email": "a@b.co", "password": "short"})
    assert r.status_code == 422
    r = client.post("/api/auth/register", json={"email": "dup@b.co", "password": "long enough pw"})
    assert r.status_code == 200
    assert client.post("/api/auth/register", json={"email": "DUP@b.co", "password": "long enough pw"}).status_code == 409
    assert client.post("/api/auth/login", json={"email": "dup@b.co", "password": "wrong password"}).status_code == 401
    ok = client.post("/api/auth/login", json={"email": "dup@b.co", "password": "long enough pw"})
    assert ok.status_code == 200
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {ok.json()['token']}"})
    assert me.json()["email"] == "dup@b.co"
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer nonsense"}).status_code == 401


def test_resume_upload_rules(client, auth):
    headers, _ = auth
    assert client.get("/api/resumes/latest", headers=headers).status_code == 404
    bad = client.post("/api/resumes", files={"file": ("x.exe", b"hello world" * 10, "application/octet-stream")}, headers=headers)
    assert bad.status_code == 400
    empty = client.post("/api/resumes", files={"file": ("x.txt", b"hi", "text/plain")}, headers=headers)
    assert empty.status_code == 400
    ok = client.post("/api/resumes", files={"file": ("r.txt", RESUME.encode(), "text/plain")}, headers=headers)
    assert ok.status_code == 200
    assert client.get("/api/resumes/latest", headers=headers).json()["filename"] == "r.txt"


def test_docx_and_pdf_are_read(client, auth):
    import io, docx
    headers, _ = auth
    d = docx.Document()
    for line in RESUME.split("\n"):
        d.add_paragraph(line)
    buf = io.BytesIO(); d.save(buf)
    r = client.post("/api/resumes", files={"file": ("r.docx", buf.getvalue(), "application/vnd.openxmlformats")}, headers=headers)
    assert r.status_code == 200 and r.json()["chars"] > 200
    from app.services import exporter
    pdf = exporter.to_pdf(RESUME)
    r = client.post("/api/resumes", files={"file": ("r.pdf", pdf, "application/pdf")}, headers=headers)
    assert r.status_code == 200 and r.json()["chars"] > 200


def test_full_tailoring_flow(client, auth, resume_id):
    headers, _ = auth
    r = client.post("/api/tailor", json={"description": JD, "resume_id": resume_id, "company": "Globex"}, headers=headers)
    assert r.status_code == 200, r.text
    v = r.json()
    tid = v["id"]
    assert v["job"]["company"] == "Globex" and v["job"]["title"] == "Backend Engineer Intern"
    assert v["scoreNow"] == v["score"]["before"]
    kinds = {p["kind"] for para in v["job"]["description"] for p in para}
    assert {"text", "match", "gap"} <= kinds

    verified = next(s for s in v["suggestions"] if s["status"] == "verified")
    blocked = next(s for s in v["suggestions"] if s["status"] == "blocked")
    needs = next(s for s in v["suggestions"] if s["status"] == "needs_input")

    r = client.put(f"/api/tailor/{tid}/decisions", json={"suggestion_id": blocked["id"], "decision": "accepted"}, headers=headers)
    assert r.status_code == 422 and r.json()["detail"]["issues"]

    r = client.put(f"/api/tailor/{tid}/decisions", json={"suggestion_id": verified["id"], "decision": "accepted", "text": "Used Kafka"}, headers=headers)
    assert r.status_code == 422 and "Kafka" in r.json()["detail"]["issues"][0]["message"]

    r = client.put(f"/api/tailor/{tid}/decisions", json={"suggestion_id": verified["id"], "decision": "accepted"}, headers=headers)
    assert r.status_code == 200 and r.json()["scoreNow"] > v["score"]["before"]
    r = client.put(f"/api/tailor/{tid}/decisions", json={"suggestion_id": needs["id"], "decision": "accepted"}, headers=headers)
    assert r.json()["decisions"][needs["id"]] == "accepted"

    # the choice survives a reload
    again = client.get(f"/api/tailor/{tid}", headers=headers).json()
    assert again["decisions"] == r.json()["decisions"]

    exp = client.get(f"/api/tailor/{tid}/export", headers=headers).json()
    assert exp["filename"].endswith(".txt") and "demonstrating" in exp["text"]
    pdf = client.get(f"/api/tailor/{tid}/export.pdf", headers=headers)
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"

    board = client.get("/api/applications", headers=headers).json()
    saved = next(c for c in board["columns"] if c["id"] == "saved")
    assert saved["count"] == 1 and saved["cards"][0]["tailoring_id"] == tid

    assert client.post(f"/api/tailor/{tid}/apply", headers=headers).status_code == 200
    board = client.get("/api/applications", headers=headers).json()
    assert next(c for c in board["columns"] if c["id"] == "applied")["count"] == 1
    assert board["stats"][1]["value"] == 1


def test_tracker_manual_moves_and_insights(client, auth, resume_id):
    headers, _ = auth
    assert client.post("/api/applications", json={"role": "", "company": "x"}, headers=headers).status_code == 422
    app_id = client.post("/api/applications", json={"role": "Dev", "company": "Initech"}, headers=headers).json()["id"]
    assert client.patch(f"/api/applications/{app_id}", json={"status": "nonsense"}, headers=headers).status_code == 422
    assert client.patch(f"/api/applications/{app_id}", json={"status": "interview"}, headers=headers).status_code == 200
    b = client.get("/api/applications", headers=headers).json()
    assert next(c for c in b["columns"] if c["id"] == "interview")["count"] == 1
    assert b["stats"][2]["value"] == "100%"

    tid = client.post("/api/tailor", json={"description": JD, "resume_id": resume_id}, headers=headers).json()["id"]
    client.post(f"/api/tailor/{tid}/apply", headers=headers)
    b = client.get("/api/applications", headers=headers).json()
    assert b["insights"] and all(i["total"] >= 1 for i in b["insights"])


def test_people_cannot_see_each_others_data(client, auth, resume_id):
    headers, _ = auth
    tid = client.post("/api/tailor", json={"description": JD, "resume_id": resume_id}, headers=headers).json()["id"]
    other = client.post("/api/auth/register", json={"email": "intruder@example.com", "password": "long enough pw"}).json()["token"]
    oh = {"Authorization": f"Bearer {other}"}
    assert client.get(f"/api/tailor/{tid}", headers=oh).status_code == 404
    assert client.get(f"/api/tailor/{tid}/export.pdf", headers=oh).status_code == 404
    assert client.get(f"/api/autofill/{tid}", headers=oh).status_code == 404
    assert client.post("/api/tailor", json={"description": JD, "resume_id": resume_id}, headers=oh).status_code == 404
    assert client.get("/api/applications", headers=oh).json()["stats"][0]["value"] == 0


def test_profile_and_autofill(client, auth, resume_id):
    headers, _ = auth
    tid = client.post("/api/tailor", json={"description": JD, "resume_id": resume_id, "company": "Globex"}, headers=headers).json()["id"]
    a = client.get(f"/api/autofill/{tid}", headers=headers).json()
    by = {f["key"]: f for f in a["fields"]}
    assert by["email"]["value"] == "riya@example.com" and by["email"]["state"] == "filled"
    assert by["expected_ctc"]["state"] == "needs"      # never guessed
    assert by["why_this_role"]["state"] == "needs" and "Globex" in by["why_this_role"]["draft"]
    assert by["notice_period"]["state"] == "needs"

    saved = client.put("/api/profile", json={"full_name": "Riya S", "notice_period": "30 days"}, headers=headers).json()
    assert saved["notice_period"] == "30 days"
    assert client.get("/api/profile", headers=headers).json()["full_name"] == "Riya S"
    by = {f["key"]: f for f in client.get(f"/api/autofill/{tid}", headers=headers).json()["fields"]}
    assert by["notice_period"]["state"] == "filled" and by["full_name"]["value"] == "Riya S"


def test_job_discovery_flow(client, auth, resume_id, monkeypatch):
    from app.services import job_sources
    headers, _ = auth

    def handler(request):
        if request.url.host == "remotive.com":
            return httpx.Response(200, json={"jobs": [
                {"title": "Python Backend Intern", "company_name": "Acme", "url": "https://r/10",
                 "description": "<p>Python, Flask, REST APIs, Docker and PostgreSQL.</p>", "candidate_required_location": "Worldwide"}]})
        return httpx.Response(200, json={"data": []})
    real = httpx.Client
    monkeypatch.setattr(job_sources.httpx, "Client", lambda **kw: real(transport=httpx.MockTransport(handler)))

    assert client.post("/api/jobs/refresh", headers=headers).status_code == 422     # no preferences yet
    p = client.put("/api/preferences", json={"keywords": "python", "job_type": "internship", "location": "", "remote_only": False}, headers=headers)
    assert p.status_code == 200
    assert client.put("/api/preferences", json={"job_type": "weird"}, headers=headers).status_code == 422
    r = client.post("/api/jobs/refresh", headers=headers).json()
    assert r["added"] == 1 and "Remotive" in r["sources"]
    assert client.post("/api/jobs/refresh", headers=headers).json()["added"] == 0   # no duplicates

    jobs = client.get("/api/jobs", headers=headers).json()
    assert jobs["has_resume"] and jobs["total"] == 1
    job = jobs["jobs"][0]
    assert job["match"] is not None and "Python" in job["matched"] and "Docker" in job["missing"]
    assert client.get("/api/jobs?q=chef", headers=headers).json()["total"] == 0

    v = client.post(f"/api/jobs/{job['id']}/tailor", headers=headers)
    assert v.status_code == 200 and v.json()["job"]["company"] == "Acme"
    assert v.json()["job"]["url"] == "https://r/10"


def test_tailoring_a_job_without_a_resume_explains_what_to_do(client, auth, monkeypatch):
    from app.db import session
    headers, email = auth
    uid = client.get("/api/auth/me", headers=headers).json()["id"]
    with session() as db:
        db.execute("INSERT INTO jobs (user_id, source, title, url, description) VALUES (?, 'X', 'Dev', 'https://j/1', 'python developer needed')", (uid,))
        jid = db.execute("SELECT id FROM jobs WHERE user_id = ?", (uid,)).fetchone()["id"]
    r = client.post(f"/api/jobs/{jid}/tailor", headers=headers)
    assert r.status_code == 409 and "Upload your resume" in r.json()["detail"]
