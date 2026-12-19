# socialposter

Your own free YouTube + Instagram Reels poster. Uploads, schedules, and pulls stats 6 hours after posting.

## Setup (one time)
```
cd poster
python -m venv .venv && .venv\Scripts\activate     # Windows (source .venv/bin/activate on Mac/Linux)
pip install -r requirements.txt
copy .env.example .env                              # then fill in .env (never share it)
```

### 1. YouTube
1. console.cloud.google.com -> new project -> APIs & Services -> enable **YouTube Data API v3**.
2. OAuth consent screen: External, add your own Google account under **Test users**.
3. Credentials -> OAuth client -> **Desktop app** -> click **Download JSON** and save it in the poster folder (any name starting with `client_secret`). No copy-pasting needed. (Or fill YT_CLIENT_ID/YT_CLIENT_SECRET in .env.)
4. Run `python -m socialposter auth-youtube` and approve in the browser.
5. Note: uploads from unaudited API projects may be forced private. Request the audit at
   https://support.google.com/youtube/contact/yt_api_form. Quota: 10,000 units/day, about 6 uploads/day.

### 2. Instagram
1. Instagram account must be **Business or Creator**, linked to a Facebook Page.
2. developers.facebook.com -> create app (Business type) -> add Instagram / Facebook Login products.
3. Use Graph API Explorer to get a token with `instagram_basic, instagram_content_publish, instagram_manage_insights, pages_show_list, pages_read_engagement`. Exchange it for a long-lived token (~60 days) and put it in `IG_ACCESS_TOKEN`. Find your IG user id via `GET /me/accounts?fields=instagram_business_account`.
4. Refresh before expiry: `python -m socialposter refresh-ig`, paste new token into `.env`.
5. In development mode you can post to your own account without app review.

### 3. Video hosting (Instagram needs a public URL)
Cloudflare R2 free tier: create a **private** bucket + an API token (Object Read & Write). Fill `R2_*` in `.env`. The tool uploads the video and gives Instagram a temporary signed link.

## Use
```
python -m socialposter post --video "G:\Stickman animations\part1.mp4" --title "Part 1: ..." --caption "... Follow for part 2!" --tags a,b --series stickman1 --part 1 --when "2026-12-19 18:00"
python -m socialposter run        # keep running; posts at the time, then analyses after 6h
python -m socialposter status
python -m socialposter report     # ranks posts by reach to guide the next content
python -m socialposter learn      # writes reports/next_content_guidance.md (best hour, best hooks, drop-off between parts)
```
`--when` is IST by default. YouTube is uploaded right away and made public at that time; Instagram is published at that time by `run`, so keep it running.
Reports are saved in `reports/<job>.json`.
