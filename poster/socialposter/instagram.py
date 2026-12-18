"""Instagram Graph API: publish Reels, read insights, refresh long-lived token."""
import time

import requests

from .config import env


def _base() -> str:
    return f"https://graph.facebook.com/{env('GRAPH_VERSION', 'v21.0')}"


def _check(r: requests.Response) -> dict:
    if not r.ok:
        raise RuntimeError(f"Instagram API error {r.status_code}: {r.text}")
    return r.json()


def publish_reel(video_url: str, caption: str, share_to_feed: bool = True, timeout_s: int = 600) -> str:
    uid, tok = env("IG_USER_ID", required=True), env("IG_ACCESS_TOKEN", required=True)
    c = _check(requests.post(f"{_base()}/{uid}/media", data={
        "media_type": "REELS", "video_url": video_url, "caption": caption,
        "share_to_feed": str(share_to_feed).lower(), "access_token": tok}, timeout=60))
    cid = c["id"]
    end = time.time() + timeout_s
    while time.time() < end:
        st = _check(requests.get(f"{_base()}/{cid}", params={
            "fields": "status_code,status", "access_token": tok}, timeout=30))
        if st["status_code"] == "FINISHED":
            break
        if st["status_code"] in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram processing failed: {st}")
        time.sleep(10)
    else:
        raise RuntimeError("Instagram processing timed out")
    return _check(requests.post(f"{_base()}/{uid}/media_publish", data={
        "creation_id": cid, "access_token": tok}, timeout=60))["id"]


METRICS = ["reach", "views", "likes", "comments", "shares", "saved", "total_interactions",
           "ig_reels_avg_watch_time", "ig_reels_video_view_total_time"]


def insights(media_id: str) -> dict:
    tok = env("IG_ACCESS_TOKEN", required=True)
    out: dict = {}
    # Request metrics one by one: some are unavailable depending on API version/media.
    for m in METRICS:
        r = requests.get(f"{_base()}/{media_id}/insights", params={"metric": m, "access_token": tok}, timeout=30)
        if r.ok:
            data = r.json().get("data", [])
            if data:
                out[m] = data[0]["values"][0]["value"]
    return out


def refresh_token() -> str:
    r = _check(requests.get(f"{_base()}/oauth/access_token", params={
        "grant_type": "fb_exchange_token", "client_id": env("META_APP_ID", required=True),
        "client_secret": env("META_APP_SECRET", required=True),
        "fb_exchange_token": env("IG_ACCESS_TOKEN", required=True)}, timeout=30))
    return r["access_token"]
