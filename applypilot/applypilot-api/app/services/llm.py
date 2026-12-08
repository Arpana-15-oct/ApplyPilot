"""Optional: ask Claude to word a suggested bullet more naturally.

Off unless ANTHROPIC_API_KEY is set. The reply is only used if it passes the truthfulness check
(no new skills, no new numbers). On any problem we return None and the plain wording is used.
"""
import httpx

from .. import config


def polish(original: str, skill: str, resume_text: str, checker) -> str | None:
    if not config.ANTHROPIC_API_KEY:
        return None
    prompt = (
        "Rewrite this resume bullet so it naturally shows the skill \"" + skill + "\". "
        "Rules: do not add any tool, technology, number or achievement that is not already in the bullet. "
        "Keep it to one sentence under 220 characters. Reply with the bullet only.\n\nBullet: " + original
    )
    try:
        r = httpx.post(
            "https://api.anthropic.com/v1/messages",
            headers={"x-api-key": config.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"},
            json={"model": config.ANTHROPIC_MODEL, "max_tokens": 200, "messages": [{"role": "user", "content": prompt}]},
            timeout=20,
        )
        r.raise_for_status()
        text = "".join(b.get("text", "") for b in r.json().get("content", [])).strip().strip('"')
    except Exception:
        return None
    if not text or checker(text, original, resume_text, skill):
        return None
    return text
