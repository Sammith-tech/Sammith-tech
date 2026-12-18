import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
TOKEN_DIR = ROOT / ".tokens"
DATA_DIR = ROOT / "data"
REPORT_DIR = ROOT / "reports"
for d in (TOKEN_DIR, DATA_DIR, REPORT_DIR):
    d.mkdir(exist_ok=True)


def env(name: str, default: str | None = None, required: bool = False) -> str:
    v = os.environ.get(name, default)
    if required and not v:
        raise SystemExit(f"Missing {name}. Set it in poster/.env (see .env.example).")
    return v or ""
