"""Settings, read from environment variables. A .env file in this folder is loaded if present."""
import os
import secrets
from pathlib import Path


def _load_dotenv() -> None:
    path = Path(__file__).resolve().parent.parent / ".env"
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()


def _list(name: str) -> list[str]:
    return [x.strip() for x in os.getenv(name, "").split(",") if x.strip()]


DATA_DIR = Path(os.getenv("APPLYPILOT_DATA_DIR", "./data")).resolve()
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "applypilot.db"

CORS_ORIGINS = _list("CORS_ORIGINS") or ["http://localhost:5173"]
TOKEN_DAYS = int(os.getenv("TOKEN_DAYS", "7"))

ADZUNA_APP_ID = os.getenv("ADZUNA_APP_ID", "")
ADZUNA_APP_KEY = os.getenv("ADZUNA_APP_KEY", "")
ADZUNA_COUNTRY = os.getenv("ADZUNA_COUNTRY", "in")
GREENHOUSE_BOARDS = _list("GREENHOUSE_BOARDS")
LEVER_COMPANIES = _list("LEVER_COMPANIES")
JOB_REFRESH_HOURS = float(os.getenv("JOB_REFRESH_HOURS", "6"))

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-haiku-5-5")

MAX_UPLOAD_BYTES = 5 * 1024 * 1024


def jwt_secret() -> str:
    """Use JWT_SECRET if set, otherwise create a random one once and keep it on disk."""
    env = os.getenv("JWT_SECRET")
    if env:
        return env
    path = DATA_DIR / "secret.key"
    if not path.exists():
        path.write_text(secrets.token_hex(32))
        try:
            path.chmod(0o600)
        except OSError:
            pass
    return path.read_text().strip()
