import argparse
import json
import time
from pathlib import Path

from . import instagram, jobs, storage, youtube
from .config import REPORT_DIR


def cmd_post(a):
    video = Path(a.video).expanduser()
    if not video.exists():
        raise SystemExit(f"No such file: {video}")
    when = jobs.parse_when(a.when)
    platforms = [p.strip() for p in a.platforms.split(",")]
    job = jobs.new_job(video=str(video.resolve()), title=a.title, caption=a.caption or a.title,
                       tags=[t for t in (a.tags or "").split(",") if t], platforms=platforms,
                       when=when.isoformat(), status="queued", results={}, series=a.series, part=a.part)
    j = jobs.load(); j.append(job); jobs.save(j)
    print(f"Queued job {job['id']} for {when.isoformat()} on {platforms}. Keep `python -m socialposter run` running.")


def _run_job(job: dict) -> None:
    video = Path(job["video"])
    res = job["results"]
    if "youtube" in job["platforms"] and "youtube" not in res:
        # YouTube schedules natively: upload now, goes public at `when` if in the future.
        when = jobs.parse_when(job["when"])
        pub = when.strftime("%Y-%m-%dT%H:%M:%SZ") if when > jobs.now() else None
        res["youtube"] = {"id": youtube.upload(video, job["title"], job["caption"], job["tags"], pub)}
        print(f"[{job['id']}] YouTube uploaded: https://youtu.be/{res['youtube']['id']}")
    if "instagram" in job["platforms"] and "instagram" not in res:
        key, url = storage.upload_and_sign(video)
        res["instagram"] = {"id": instagram.publish_reel(url, job["caption"]), "r2_key": key}
        print(f"[{job['id']}] Instagram reel published: {res['instagram']['id']}")
    job["posted_at"] = jobs.now().isoformat()
    job["analyze_at"] = (jobs.now() + jobs.delay()).isoformat()
    job["status"] = "posted"


def _analyze(job: dict) -> dict:
    rep = {"job": job["id"], "title": job["title"], "series": job.get("series"), "part": job.get("part"),
           "posted_at": job["posted_at"], "measured_at": jobs.now().isoformat()}
    if "youtube" in job["results"]:
        rep["youtube"] = youtube.stats(job["results"]["youtube"]["id"])
    if "instagram" in job["results"]:
        rep["instagram"] = instagram.insights(job["results"]["instagram"]["id"])
    (REPORT_DIR / f"{job['id']}.json").write_text(json.dumps(rep, indent=2))
    return rep


def tick() -> None:
    allj = jobs.load()
    for job in allj:
        try:
            if job["status"] == "queued" and jobs.parse_when(job["when"]) <= jobs.now():
                _run_job(job)
            elif job["status"] == "posted" and jobs.parse_when(job["analyze_at"]) <= jobs.now():
                rep = _analyze(job)
                job["status"] = "analyzed"
                print(f"[{job['id']}] 6h analysis saved: {json.dumps(rep)}")
        except Exception as e:  # keep the loop alive; retry next tick
            job["last_error"] = str(e)
            print(f"[{job['id']}] error: {e}")
        jobs.save(allj)


def cmd_run(a):
    print("Scheduler running. Ctrl+C to stop.")
    while True:
        tick()
        if a.once:
            return
        time.sleep(30)


def cmd_report(a):
    """Compare reports across posts so the next content can be tuned for more reach."""
    reps = [json.loads(p.read_text()) for p in sorted(REPORT_DIR.glob("*.json"))]
    if not reps:
        print("No reports yet."); return
    def score(r):
        return r.get("youtube", {}).get("views", 0) + r.get("instagram", {}).get("reach", 0)
    for r in sorted(reps, key=score, reverse=True):
        print(f"{score(r):>8}  {r['job']}  {r['title']}  yt={r.get('youtube')}  ig={r.get('instagram')}")


def cmd_learn(a):
    """Turn the 6-hour reports into guidance for the next content batch."""
    from collections import defaultdict
    from zoneinfo import ZoneInfo
    from .config import env
    tz = ZoneInfo(env("TZ_NAME", "Asia/Kolkata"))
    reps = [json.loads(p.read_text()) for p in sorted(REPORT_DIR.glob("*.json"))]
    if len(reps) < 2:
        print("Need at least 2 analysed posts to compare."); return
    sc = lambda r: r.get("youtube", {}).get("views", 0) + r.get("instagram", {}).get("reach", 0)
    by_hour, by_part = defaultdict(list), defaultdict(list)
    for r in reps:
        h = jobs.datetime.fromisoformat(r["posted_at"]).astimezone(tz).hour
        by_hour[h].append(sc(r))
        if r.get("part"):
            by_part[r["part"]].append(sc(r))
    avg = lambda v: sum(v) / len(v)
    ranked = sorted(reps, key=sc, reverse=True)
    best_h = max(by_hour, key=lambda h: avg(by_hour[h]))
    lines = ["# Guidance for the next content batch", "",
             f"- Best posting hour (local): **{best_h}:00** (avg reach {avg(by_hour[best_h]):.0f})",
             f"- Top post: \"{ranked[0]['title']}\" (reach {sc(ranked[0])}). Reuse its hook and title style.",
             f"- Weakest post: \"{ranked[-1]['title']}\" (reach {sc(ranked[-1])}). Change its hook.", ""]
    if by_part:
        drop = {k: avg(v) for k, v in sorted(by_part.items())}
        lines.append("- Reach by part number: " + ", ".join(f"part {k}: {v:.0f}" for k, v in drop.items()))
        if 1 in drop and max(drop) > 1 and drop[max(drop)] < drop[1] * 0.5:
            lines.append("  - Big drop-off in later parts: end each part on a stronger cliffhanger and say 'follow for next part' earlier.")
    ig = [r["instagram"] for r in reps if r.get("instagram")]
    if ig and any("ig_reels_avg_watch_time" in i for i in ig):
        lines.append("- Compare average watch time across posts; shorten or tighten the slow openings.")
    out = REPORT_DIR / "next_content_guidance.md"
    out.write_text("\n".join(lines) + "\n")
    print("\n".join(lines)); print(f"\nSaved to {out}")


def cmd_status(a):
    for j in jobs.load():
        print(j["id"], j["status"], j["when"], j["title"], j.get("last_error", ""))


def main():
    p = argparse.ArgumentParser(prog="socialposter")
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("auth-youtube").set_defaults(f=lambda a: youtube.authorize())
    s.add_parser("refresh-ig").set_defaults(f=lambda a: print("New token (put in .env):", instagram.refresh_token()))
    q = s.add_parser("post", help="queue a video")
    q.add_argument("--video", required=True); q.add_argument("--title", required=True)
    q.add_argument("--caption"); q.add_argument("--tags", help="comma separated")
    q.add_argument("--platforms", default="youtube,instagram")
    q.add_argument("--when", help='"now" or local time like "2026-12-19 18:00" (IST by default)')
    q.add_argument("--series"); q.add_argument("--part", type=int)
    q.set_defaults(f=cmd_post)
    r = s.add_parser("run"); r.add_argument("--once", action="store_true"); r.set_defaults(f=cmd_run)
    s.add_parser("learn", help="make guidance for next content from reports").set_defaults(f=cmd_learn)
    s.add_parser("status").set_defaults(f=cmd_status)
    s.add_parser("report").set_defaults(f=cmd_report)
    a = p.parse_args(); a.f(a)
