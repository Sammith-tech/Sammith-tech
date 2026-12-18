"""YouTube Data API v3: OAuth (loopback), resumable upload, scheduling, stats."""
import json
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlencode, urlparse, parse_qs

import requests

from .config import TOKEN_DIR, env

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
SCOPES = "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly"
TOKEN_FILE = TOKEN_DIR / "youtube.json"
PORT = 8765


def authorize() -> None:
    cid = env("YT_CLIENT_ID", required=True)
    secret = env("YT_CLIENT_SECRET", required=True)
    redirect = f"http://localhost:{PORT}/"
    code_box: dict = {}

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            code_box.update({k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()})
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<h3>Done. You can close this tab.</h3>")

        def log_message(self, *a):
            pass

    url = AUTH_URL + "?" + urlencode({
        "client_id": cid, "redirect_uri": redirect, "response_type": "code",
        "scope": SCOPES, "access_type": "offline", "prompt": "consent",
    })
    print("Opening browser to authorize YouTube...\nIf it doesn't open, visit:\n", url)
    webbrowser.open(url)
    srv = HTTPServer(("localhost", PORT), H)
    srv.handle_request()
    if "code" not in code_box:
        raise SystemExit(f"Authorization failed: {code_box}")
    r = requests.post(TOKEN_URL, data={
        "code": code_box["code"], "client_id": cid, "client_secret": secret,
        "redirect_uri": redirect, "grant_type": "authorization_code"}, timeout=30)
    r.raise_for_status()
    tok = r.json()
    tok["obtained_at"] = time.time()
    TOKEN_FILE.write_text(json.dumps(tok))
    TOKEN_FILE.chmod(0o600)
    print("YouTube authorized. Token saved to .tokens/youtube.json")


def _access_token() -> str:
    if not TOKEN_FILE.exists():
        raise SystemExit("Not authorized. Run: python -m socialposter auth-youtube")
    tok = json.loads(TOKEN_FILE.read_text())
    if time.time() < tok["obtained_at"] + tok.get("expires_in", 0) - 60:
        return tok["access_token"]
    r = requests.post(TOKEN_URL, data={
        "client_id": env("YT_CLIENT_ID", required=True),
        "client_secret": env("YT_CLIENT_SECRET", required=True),
        "refresh_token": tok["refresh_token"], "grant_type": "refresh_token"}, timeout=30)
    r.raise_for_status()
    tok.update(r.json())
    tok["obtained_at"] = time.time()
    TOKEN_FILE.write_text(json.dumps(tok))
    return tok["access_token"]


def upload(video: Path, title: str, description: str, tags: list[str] | None = None,
           publish_at_utc: str | None = None, made_for_kids: bool = False) -> str:
    """Upload a video. publish_at_utc (ISO 8601, e.g. 2026-12-19T12:30:00Z) schedules it
    (video is uploaded private and goes public at that time). Returns the video id."""
    status = {"selfDeclaredMadeForKids": made_for_kids}
    if publish_at_utc:
        status.update(privacyStatus="private", publishAt=publish_at_utc)
    else:
        status.update(privacyStatus="public")
    meta = {"snippet": {"title": title[:100], "description": description,
                        "tags": tags or [], "categoryId": "22"}, "status": status}
    size = video.stat().st_size
    h = {"Authorization": f"Bearer {_access_token()}", "Content-Type": "application/json; charset=UTF-8",
         "X-Upload-Content-Length": str(size), "X-Upload-Content-Type": "video/*"}
    r = requests.post("https://www.googleapis.com/upload/youtube/v3/videos",
                      params={"uploadType": "resumable", "part": "snippet,status"},
                      headers=h, data=json.dumps(meta), timeout=60)
    r.raise_for_status()
    loc = r.headers["Location"]
    with open(video, "rb") as f:
        up = requests.put(loc, data=f, headers={"Content-Length": str(size)}, timeout=3600)
    up.raise_for_status()
    return up.json()["id"]


def stats(video_id: str) -> dict:
    r = requests.get("https://www.googleapis.com/youtube/v3/videos",
                     params={"part": "statistics,status", "id": video_id},
                     headers={"Authorization": f"Bearer {_access_token()}"}, timeout=30)
    r.raise_for_status()
    items = r.json().get("items", [])
    if not items:
        return {"error": "video not found"}
    s = items[0]["statistics"]
    return {"views": int(s.get("viewCount", 0)), "likes": int(s.get("likeCount", 0)),
            "comments": int(s.get("commentCount", 0)), "privacy": items[0]["status"]["privacyStatus"]}
