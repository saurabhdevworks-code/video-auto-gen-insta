"""
Case 1 Auto-Uploader + topics.csv Status Tracker:
Uploads rendered MP4 reels to YouTube Shorts, Instagram Reels, and Facebook Reels,
then updates topics.csv with status (UPLOADED/RENDERED), uploaded_at (IST), platforms, and notes.
"""
import csv
import datetime
import glob
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

GRAPH_API = "https://graph.facebook.com/v21.0"
CSV_PATH = "topics.csv"
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

def now_ist() -> str:
    return datetime.datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST")

def http_json(url: str, data: dict | None = None, headers: dict | None = None, method: str | None = None) -> dict:
    hdrs = headers or {}
    body = None
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=body, headers=hdrs, method=method or ("POST" if body else "GET"))
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        err = e.read().decode("utf-8", errors="replace")
        safe_url = url.split("?")[0]
        raise RuntimeError(f"HTTP {e.code} on {safe_url}: {err}")

def get_yt_access_token() -> str:
    cid = os.environ.get("YT_CLIENT_ID", "").strip()
    csec = os.environ.get("YT_CLIENT_SECRET", "").strip()
    rtok = os.environ.get("YT_REFRESH_TOKEN", "").strip()
    if not (cid and csec and rtok):
        return ""
    body = urllib.parse.urlencode({
        "client_id": cid, "client_secret": csec, "refresh_token": rtok, "grant_type": "refresh_token",
    }).encode("utf-8")
    req = urllib.request.Request("https://oauth2.googleapis.com/token", data=body, method="POST")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())["access_token"]

def upload_youtube(mp4_path: str, meta: dict) -> str:
    token = get_yt_access_token()
    if not token:
        print("SKIP YouTube: credentials not set.")
        return ""

    privacy = os.environ.get("YT_PRIVACY", "private").strip() or "private"
    snippet = {
        "snippet": {
            "title": meta["title"][:95],
            "description": meta["description"],
            "tags": meta.get("tags", ["shorts", "kisanbadlega", "farming"]),
            "categoryId": "22",
        },
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False},
    }
    file_size = os.path.getsize(mp4_path)
    init_req = urllib.request.Request(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        data=json.dumps(snippet).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Length": str(file_size),
            "X-Upload-Content-Type": "video/mp4",
        },
        method="POST",
    )
    with urllib.request.urlopen(init_req, timeout=60) as resp:
        upload_url = resp.headers["Location"]

    with open(mp4_path, "rb") as f:
        video_bytes = f.read()

    up_req = urllib.request.Request(
        upload_url, data=video_bytes,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "video/mp4", "Content-Length": str(file_size)},
        method="PUT",
    )
    with urllib.request.urlopen(up_req, timeout=300) as resp:
        res = json.loads(resp.read())
    yt_url = f"https://youtube.com/shorts/{res.get('id')}"
    print(f"UPLOADED YouTube Shorts: {yt_url}")
    return yt_url

def upload_instagram(public_video_url: str, caption: str) -> str:
    token = os.environ.get("META_ACCESS_TOKEN", "").strip()
    ig_id = os.environ.get("IG_USER_ID", "").strip()
    if not (token and ig_id and public_video_url):
        print("SKIP Instagram: credentials or public URL missing.")
        return ""

    create_url = f"{GRAPH_API}/{ig_id}/media?" + urllib.parse.urlencode({
        "media_type": "REELS", "video_url": public_video_url,
        "caption": caption[:2200], "share_to_feed": "true", "access_token": token,
    })
    creation_id = http_json(create_url, method="POST")["id"]
    for _ in range(30):
        st = http_json(f"{GRAPH_API}/{creation_id}?" + urllib.parse.urlencode({"fields": "status_code", "access_token": token})).get("status_code")
        if st == "FINISHED":
            break
        if st == "ERROR":
            raise RuntimeError(f"Instagram container {creation_id} failed.")
        time.sleep(5)

    pub = http_json(f"{GRAPH_API}/{ig_id}/media_publish?" + urllib.parse.urlencode({"creation_id": creation_id, "access_token": token}), method="POST")
    print(f"UPLOADED Instagram Reel: id={pub.get('id')}")
    return str(pub.get("id", ""))

def get_fb_page_token(fb_id: str, token: str) -> str:
    """Exchange a User Access Token for the Page Access Token if needed."""
    try:
        res = http_json(
            f"{GRAPH_API}/{fb_id}?" + urllib.parse.urlencode({"fields": "access_token", "access_token": token})
        )
        page_tok = (res.get("access_token") or "").strip()
        if page_tok:
            return page_tok
    except Exception:
        pass
    return token


def upload_facebook(mp4_path: str, description: str) -> str:
    token = os.environ.get("META_ACCESS_TOKEN", "").strip()
    fb_id = os.environ.get("FB_PAGE_ID", "").strip()
    if not (token and fb_id):
        print("SKIP Facebook: credentials not set.")
        return ""
    token = get_fb_page_token(fb_id, token)

    start_res = http_json(
        f"{GRAPH_API}/{fb_id}/video_reels?" + urllib.parse.urlencode({"upload_phase": "start", "access_token": token}),
        method="POST",
    )
    video_id, upload_url = start_res["video_id"], start_res["upload_url"]
    file_size = os.path.getsize(mp4_path)
    with open(mp4_path, "rb") as f:
        video_bytes = f.read()

    req = urllib.request.Request(
        upload_url, data=video_bytes,
        headers={"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(file_size)},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        _ = resp.read()

    http_json(
        f"{GRAPH_API}/{fb_id}/video_reels?" + urllib.parse.urlencode({
            "upload_phase": "finish", "video_id": video_id, "video_state": "PUBLISHED",
            "description": description[:2200], "access_token": token,
        }),
        method="POST",
    )
    print(f"UPLOADED Facebook Reel: video_id={video_id}")
    return str(video_id)

def update_csv_row(topic_id: str, platforms: list[str], notes: list[str]):
    if not (topic_id and os.path.exists(CSV_PATH)):
        return
    with open(CSV_PATH, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)
    for row in rows:
        if row.get("id") == str(topic_id):
            if platforms:
                row["status"] = "UPLOADED"
                row["uploaded_at"] = now_ist()
                row["platforms"] = ", ".join(platforms)
            if notes:
                row["notes"] = " | ".join(notes)
            break
    with open(CSV_PATH, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

def main():
    mp4_dir = os.environ.get("DAILY_OUT_DIR", os.path.join("output", "kisan-badlega", "daily"))
    repo = os.environ.get("GITHUB_REPOSITORY", "").strip()
    tag = os.environ.get("RELEASE_TAG", "").strip()

    mp4s = sorted(glob.glob(os.path.join(mp4_dir, "*.mp4")))
    if not mp4s:
        print(f"No MP4s found in {mp4_dir}")
        return

    for mp4_path in mp4s:
        base = os.path.splitext(mp4_path)[0]
        meta_path = base + ".json"
        if os.path.exists(meta_path):
            with open(meta_path, "r", encoding="utf-8") as f:
                meta = json.load(f)
        else:
            name = os.path.basename(base)
            meta = {"topic_id": "", "title": f"{name} #shorts", "description": f"{name} #shorts #kisanbadlega", "tags": ["shorts", "kisanbadlega"]}

        filename = os.path.basename(mp4_path)
        public_url = f"https://github.com/{repo}/releases/download/{tag}/{filename}" if (repo and tag) else ""
        platforms, notes = [], []

        print(f"\n=== Processing {filename} ===")
        try:
            yt = upload_youtube(mp4_path, meta)
            if yt:
                platforms.append("YouTube")
                notes.append(f"YT:{yt}")
        except Exception as e:
            notes.append(f"YT_ERR:{e}")

        try:
            ig = upload_instagram(public_url, meta["description"])
            if ig:
                platforms.append("Instagram")
                notes.append(f"IG:{ig}")
        except Exception as e:
            notes.append(f"IG_ERR:{e}")

        try:
            fb = upload_facebook(mp4_path, meta["description"])
            if fb:
                platforms.append("Facebook")
                notes.append(f"FB:{fb}")
        except Exception as e:
            notes.append(f"FB_ERR:{e}")

        update_csv_row(meta.get("topic_id", ""), platforms, notes)

if __name__ == "__main__":
    main()
