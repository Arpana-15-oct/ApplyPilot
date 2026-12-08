import pytest

from app.services import tailoring as t
from app.services.resume_parser import estimate_years, parse_lines
from app.services.skills import expand, find_skills
from conftest import JD, RESUME


def test_skill_matching_handles_edges():
    assert find_skills("Used Node.js, C++ and C# with Java but not JavaScript?") >= {"Node.js", "C++", "C#", "Java"}
    assert "Java" not in find_skills("Wrote JavaScript only")
    assert "Go" not in find_skills("Ready to go and grow")
    assert "Go" in find_skills("Wrote services in Golang")
    assert "Express" not in find_skills("We express interest")
    assert "Express" in find_skills("Built with Express and Node.js")
    assert "Excel" in find_skills("Advanced Microsoft Excel")
    assert "SQL" in expand(find_skills("PostgreSQL"))


def test_resume_is_split_into_sections_and_bullets():
    lines = parse_lines(RESUME)
    bullets = [l.text for l in lines if l.is_bullet]
    assert len(bullets) == 4
    assert all(l.section in ("experience", "projects") for l in lines if l.is_bullet)


def test_years_are_estimated_from_dates():
    assert estimate_years("Jan 2020 - Jan 2023") == pytest.approx(3.0, abs=0.2)
    assert estimate_years("2020 - 2022\n2021 - 2023") <= 4.0  # overlap is not double counted (a plain sum would be 6)


def test_suggestions_have_all_three_statuses():
    d = t.create(RESUME, JD, company="Globex")
    by = {s["status"] for s in d["suggestions"]}
    assert by == {"verified", "needs_input", "blocked"}
    blocked = [s for s in d["suggestions"] if s["status"] == "blocked"]
    assert any("years" in s["skill"] for s in blocked)
    assert any("AWS Certified" in s["skill"] for s in blocked)


def test_suggestions_never_add_unsupported_skills_silently():
    d = t.create(RESUME, JD)
    for s in d["suggestions"]:
        if s["status"] == "verified":
            assert t.check_text(s["suggested"], s["original"], RESUME, s["skill"]) == []


def test_score_goes_up_when_accepting_and_blocked_cannot_be_accepted():
    d = t.create(RESUME, JD)
    dec, ed = {}, {}
    start = t.view(d, dec, ed, RESUME, 1)["scoreNow"]
    for s in d["suggestions"]:
        if s["status"] != "blocked":
            dec, ed = t.decide(d, dec, ed, RESUME, s["id"], "accepted", None)
    assert t.view(d, dec, ed, RESUME, 1)["scoreNow"] == d["score"]["max"] > start
    blocked = next(s for s in d["suggestions"] if s["status"] == "blocked")
    with pytest.raises(t.DecisionError):
        t.decide(d, dec, ed, RESUME, blocked["id"], "accepted", None)


def test_edits_cannot_add_new_skills_or_numbers():
    d = t.create(RESUME, JD)
    verified = next(s for s in d["suggestions"] if s["status"] == "verified")
    with pytest.raises(t.DecisionError) as e:
        t.decide(d, {}, {}, RESUME, verified["id"], "accepted", "Built it with Kafka and Docker for 500% growth")
    msgs = " ".join(e.value.issues)
    assert "Kafka" in msgs and "Docker" in msgs and "500%" in msgs
    dec, ed = t.decide(d, {}, {}, RESUME, verified["id"], "accepted", "Built Flask endpoints and wrote pytest tests for 12 modules, demonstrating REST APIs.")
    assert ed[verified["id"]].startswith("Built Flask")


def test_rendered_resume_keeps_everything_else_untouched():
    d = t.create(RESUME, JD)
    out = t.render_resume(d, {s["id"]: "accepted" for s in d["suggestions"]}, {}, RESUME)
    assert out.splitlines()[0] == "Riya Sharma"
    assert "B.Tech Computer Science, 2021 - 2025" in out
    assert len(out.splitlines()) == len(RESUME.splitlines())


def test_empty_job_description_skills_does_not_crash():
    d = t.create(RESUME, "We are hiring a friendly person to join our office team.")
    assert d["suggestions"] == []
    assert 0 <= d["score"]["before"] <= 100
