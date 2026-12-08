"""What the browser extension should put into an application form."""
from .resume_parser import guess_contacts, guess_name
from .skills import find_skills


def build(profile: dict, resume_text: str, job: dict, resume_filename: str, tailored_name: str) -> list[dict]:
    contacts = guess_contacts(resume_text)
    name = profile.get("full_name") or guess_name(resume_text)
    email = profile.get("email") or contacts["email"]
    phone = profile.get("phone") or contacts["phone"]

    def field(key: str, label: str, value: str, draft: str = "") -> dict:
        value = (value or "").strip()
        item = {"key": key, "label": label, "state": "filled" if value else "needs",
                "value": value or "Not in your details yet"}
        if draft:
            item["draft"] = draft
        return item

    top = sorted(find_skills(resume_text) & set(job.get("skills", [])))[:4]
    skills_phrase = ", ".join(top) if top else "the skills in my resume"
    role = job.get("title") or "this role"
    company = job.get("company") or "your team"
    draft = (f"I am interested in the {role} role at {company}. My experience with {skills_phrase} matches what "
             f"the posting asks for, and I would like to keep building on it. [Review and make this your own before you submit.]")

    fields = [
        field("full_name", "Full name", name),
        field("email", "Email", email),
        field("phone", "Phone", phone),
        field("linkedin", "LinkedIn", profile.get("linkedin") or contacts["linkedin"]),
        field("github", "GitHub", profile.get("github") or contacts["github"]),
        field("notice_period", "Notice period", profile.get("notice_period", "")),
        {"key": "resume", "label": "Resume file", "state": "filled", "value": tailored_name},
        # Never guessed or filled: money and legal answers are always the person's own.
        {"key": "expected_ctc", "label": "Expected CTC", "state": "filled" if profile.get("expected_ctc") else "needs",
         "value": profile.get("expected_ctc") or "Your answer. We never guess salary"},
        {"key": "why_this_role", "label": "Why do you want this role?", "state": "needs",
         "value": "Open question. Answer in your own words", "draft": draft},
        {"key": "work_authorization", "label": "Work authorization", "state": "needs", "value": "Your answer"},
    ]
    return fields
