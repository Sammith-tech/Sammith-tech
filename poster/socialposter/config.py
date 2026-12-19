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


def yt_client() -> tuple[str, str]:
    """YouTube OAuth client id/secret from .env, or from a client_secret*.json
    downloaded from Google Cloud and placed in the poster/ folder."""
    cid, sec = env("YT_CLIENT_ID"), env("YT_CLIENT_SECRET")
    if cid and sec:
        return cid, sec
    import json
    for f in sorted(ROOT.glob("client_secret*.json")):
        d = json.loads(f.read_text())
        d = d.get("installed") or d.get("web") or d
        return d["client_id"], d["client_secret"]
    raise SystemExit("No YouTube credentials. Put client_secret.json (downloaded from Google Cloud) in the poster folder.")
