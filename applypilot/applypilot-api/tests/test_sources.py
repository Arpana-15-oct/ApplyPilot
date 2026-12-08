import httpx

from app.services import job_sources


def fake_client():
    def handler(request: httpx.Request) -> httpx.Response:
        host = request.url.host
        if host == "remotive.com":
            return httpx.Response(200, json={"jobs": [
                {"title": "Python Intern", "company_name": "Acme", "url": "https://r/1", "description": "<p>Python and <b>Django</b></p>",
                 "candidate_required_location": "Worldwide", "publication_date": "2026-12-01"},
                {"title": "Senior Chef", "company_name": "Food", "url": "https://r/2", "description": "<p>Cooking</p>"}]})
        if host == "www.arbeitnow.com":
            return httpx.Response(200, json={"data": [
                {"title": "Backend Developer", "company_name": "Berlin GmbH", "url": "https://a/1", "description": "<li>python</li>",
                 "location": "Berlin", "remote": False}]})
        return httpx.Response(404)
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_sources_are_filtered_by_preferences():
    jobs, report = job_sources.fetch_all({"keywords": "python", "job_type": "any", "location": "", "remote_only": False}, fake_client())
    titles = {j["title"] for j in jobs}
    assert titles == {"Python Intern", "Backend Developer"}
    assert report["Remotive"].startswith("1 matching")
    intern = next(j for j in jobs if j["title"] == "Python Intern")
    assert intern["job_type"] == "internship" and intern["remote"] is True
    assert "Django" in intern["description"] and "<" not in intern["description"]


def test_internship_and_remote_filters():
    jobs, _ = job_sources.fetch_all({"keywords": "python", "job_type": "internship", "location": "", "remote_only": True}, fake_client())
    assert [j["title"] for j in jobs] == ["Python Intern"]


def test_one_failing_source_does_not_stop_the_others():
    def handler(request):
        if request.url.host == "remotive.com":
            raise httpx.ConnectError("down")
        return httpx.Response(200, json={"data": [{"title": "Dev", "company_name": "X", "url": "https://a/9", "description": "python", "location": "Pune", "remote": False}]})
    client = httpx.Client(transport=httpx.MockTransport(handler))
    jobs, report = job_sources.fetch_all({"keywords": "python"}, client)
    assert report["Remotive"].startswith("failed")
    assert len(jobs) == 1
