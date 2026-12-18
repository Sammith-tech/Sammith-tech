import json
import uuid
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from .config import DATA_DIR, env

FILE = DATA_DIR / "jobs.json"


def load() -> list[dict]:
    return json.loads(FILE.read_text()) if FILE.exists() else []


def save(jobs: list[dict]) -> None:
    FILE.write_text(json.dumps(jobs, indent=2))


def parse_when(s: str | None) -> datetime:
    if not s or s == "now":
        return datetime.now(timezone.utc)
    tz = ZoneInfo(env("TZ_NAME", "Asia/Kolkata"))
    return datetime.fromisoformat(s).replace(tzinfo=tz).astimezone(timezone.utc) if "+" not in s and "Z" not in s \
        else datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)


def now() -> datetime:
    return datetime.now(timezone.utc)


def new_job(**kw) -> dict:
    return {"id": uuid.uuid4().hex[:8], "created": now().isoformat(), **kw}


def delay() -> timedelta:
    return timedelta(hours=float(env("ANALYSIS_DELAY_HOURS", "6")))
