"""
100% Cloud Daily Reel Generator for Kisan Badlega.
Two-way topic picker:
  Way 1: Picks next PENDING rows from topics.csv
  Way 2: If PENDING rows are exhausted and GEMINI_API_KEY is set, auto-generates new topics via Gemini Flash and appends to topics.csv.
Maintains status, rendered_at (IST), and video_file inside topics.csv.
"""
import argparse
import asyncio
import csv
import datetime
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
import edge_tts

from generate_gemini_voices import synthesize as gemini_tts, fit_tempo

API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
CSV_PATH = "topics.csv"
OUT_DIR = os.path.join("output", "kisan-badlega", "daily")
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

def now_ist() -> str:
    return datetime.datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST")

def load_csv(path: str) -> tuple[list[str], list[dict]]:
    with open(path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        return list(reader.fieldnames or []), list(reader)

def save_csv(path: str, fieldnames: list[str], rows: list[dict]):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

def generate_topic_via_gemini(existing_topics: list[str], next_id: int) -> dict | None:
    if not API_KEY:
        return None
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={API_KEY}"
    prompt = (
        "Generate 1 unique, high-profit Indian agriculture/farming topic for a 30-second Hindi Reel "
        f"(DO NOT repeat any of: {', '.join(existing_topics[-15:])}). "
        "Return ONLY valid JSON with exact keys: "
        "slug, topic_name, badge, hook_title, sub_title, base_label, base_num, base_foot, "
        "hi_label, hi_num, hi_foot, step1_t, step1_d, step2_t, step2_d, step3_t, step3_d, "
        "profit_tag, profit_digits, bgm (one of bgm_1_desi_morning.mp3, bgm_2_mandi_profit.mp3, bgm_3_smart_agri_tech.mp3, bgm_4_kisan_documentary.mp3, bgm_5_desi_folk_groove.mp3). "
        "All text except slug/topic_name/bgm must be concise Hindi."
    )
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = json.loads(resp.read())["candidates"][0]["content"]["parts"][0]["text"]
        raw = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        item = json.loads(raw)
        item["id"] = str(next_id)
        item["status"] = "PENDING"
        item["rendered_at"] = ""
        item["uploaded_at"] = ""
        item["platforms"] = ""
        item["video_file"] = ""
        item["notes"] = "auto-generated via Gemini"
        return item
    except Exception as e:
        print(f"Gemini topic gen skipped: {e}")
        return None

async def edge_fallback(txt: str, fn: str, max_sec: float):
    raw = f"_raw_{os.path.basename(fn)}"
    await edge_tts.Communicate(txt, "hi-IN-MadhurNeural", rate="+6%", pitch="-4Hz").save(raw)
    af = "highpass=f=90,lowpass=f=7500,equalizer=f=150:width_type=o:width=1.3:g=3.0,acompressor=threshold=-18dB:ratio=3:attack=15:release=120,loudnorm=I=-16:TP=-1.5:LRA=11"
    subprocess.run(["ffmpeg", "-y", "-i", raw, "-af", af, "-ar", "44100", "-b:a", "192k", fn], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if os.path.exists(raw):
        os.remove(raw)
    fit_tempo(fn, max_sec)

def build_voices_script(row: dict) -> list[tuple[str, float]]:
    return [
        (f"राम-राम किसान भाइयों! {row['hook_title']}! {row['sub_title']}", 6.2),
        (f"देखो भाई, {row['step1_t']}, {row['step1_d']}।", 5.2),
        (f"{row['step2_t']}, {row['step2_d']}। और {row['step3_t']}, {row['step3_d']}।", 5.6),
        (f"इससे {row['profit_tag']} {row['profit_digits']} तक हो जाता है।", 5.6),
        ("ऐसी ही स्मार्ट खेती की जानकारी के लिए किसान बदलेगा को अभी फ़ॉलो कर लो!", 4.2),
    ]

def build_html(row: dict, voice_files: list[str], out_html: str):
    with open("brands/kisan-badlega/pro-master-template.html", "r", encoding="utf-8") as f:
        html = f.read()

    replacements = {
        "bgm_2_mandi_profit.mp3": row["bgm"] or "bgm_2_mandi_profit.mp3",
        "kb_topic_1.mp3": voice_files[0],
        "kb_topic_2.mp3": voice_files[1],
        "kb_topic_3.mp3": voice_files[2],
        "kb_topic_4.mp3": voice_files[3],
        "kb_topic_5.mp3": voice_files[4],
        "टॉपिक टैग": row["badge"],
        "#01 Hook • मुख्य लाभ": f"#01 Hook • {row['badge']}",
        "मुख्य शीर्षक यहाँ लिखें": row["hook_title"],
        "एक लाइन का आकर्षक सब-टाइटल यहाँ लिखें।": row["sub_title"],
        "सामान्य तरीका": row["base_label"],
        "₹20": row["base_num"],
        "कम मुनाफ़ा": row["base_foot"],
        "स्मार्ट तरीका": row["hi_label"],
        "4X बंपर कमाई": row["hi_foot"],
        "textContent: '₹150'": f"textContent: '{row['hi_num']}'",
        "#02 Step • पहला कदम": "#02 Setup • शुरुआत",
        "तैयारी और तरीका": "कैसे शुरू करें",
        "सही शुरुआत कैसे करें:": "मुख्य स्टेप्स:",
        "पहला मुख्य पॉइंट": row["step1_t"],
        "दूसरा मुख्य पॉइंट": row["step2_t"],
        "#03 Tech • मुख्य तकनीक": "#03 Tech • मुख्य नियम",
        "ज़रूरी तकनीक और देखभाल": "बंपर उपज के 3 नियम",
        "बेहतर उत्पादन के 3 नियम:": "इन बातों का ध्यान रखें:",
        "नियम नंबर 1": row["step1_t"],
        "नियम नंबर 2": row["step2_t"],
        "नियम नंबर 3": row["step3_t"],
        "#04 Profit • कमाई का हिसाब": "#04 Profit • कमाई का हिसाब",
        "कटाई और बंपर कमाई": "पैदावार और शुद्ध मुनाफ़ा",
        "अनुमानित मुनाफ़े का पूरा हिसाब:": "कम खर्च में शानदार रिटर्न:",
        "1 एकड़ में अनुमानित शुद्ध मुनाफा": row["profit_tag"],
        "₹1,50,000 - ₹2,00,000": row["profit_digits"],
        "✓ मुख्य फ़ायदा 1": f"✓ {row['hi_label']}: {row['hi_num']} ({row['hi_foot']})",
        "✓ मुख्य फ़ायदा 2": f"✓ {row['profit_tag']}: {row['profit_digits']}",
        "सीन 1 का <span class=\"hl-gold\">कैप्शन</span> यहाँ लिखें!": f"<span class='hl-gold'>{row['hook_title']}!</span>",
        "सीन 2 का <span class=\"hl-green\">कैप्शन</span> यहाँ लिखें!": f"<span class='hl-green'>{row['step1_t']}</span> — {row['step1_d']}",
        "सीन 3 का <span class=\"hl-gold\">कैप्शन</span> यहाँ लिखें!": f"<span class='hl-gold'>{row['step2_t']}</span> और {row['step3_t']}!",
        "सीन 4 का <span class=\"hl-gold\">कैप्शन</span> यहाँ लिखें!": f"{row['profit_tag']}: <span class='hl-gold'>{row['profit_digits']}!</span>",
    }
    for k, v in replacements.items():
        html = html.replace(k, v)

    html = html.replace("छोटा और स्पष्ट विवरण यहाँ लिखें", row["step1_d"], 1)
    html = html.replace("छोटा और स्पष्ट विवरण यहाँ लिखें", row["step2_d"], 1)
    html = html.replace("विवरण यहाँ लिखें", row["step1_d"], 1)
    html = html.replace("विवरण यहाँ लिखें", row["step2_d"], 1)
    html = html.replace("विवरण यहाँ लिखें", row["step3_d"], 1)

    with open(out_html, "w", encoding="utf-8") as f:
        f.write(html)

def ensure_sfx():
    """Generate clean SFX files in assets/audio/sfx/ if missing (since *.mp3 is gitignored)."""
    sfx_dir = os.path.join("assets", "audio", "sfx")
    os.makedirs(sfx_dir, exist_ok=True)
    specs = {
        "sfx_slam.mp3": ["-f", "lavfi", "-i", "sine=frequency=90:duration=0.35", "-af", "afade=t=out:st=0.05:d=0.30,volume=0.8"],
        "sfx_whoosh.mp3": ["-f", "lavfi", "-i", "anoisesrc=color=pink:duration=0.30", "-af", "bandpass=f=900:width_type=h:w=800,afade=t=in:st=0:d=0.08,afade=t=out:st=0.12:d=0.18,volume=0.5"],
        "sfx_pop.mp3": ["-f", "lavfi", "-i", "sine=frequency=520:duration=0.12", "-af", "afade=t=out:st=0.02:d=0.10,volume=0.6"],
    }
    for name, args in specs.items():
        out = os.path.join(sfx_dir, name)
        if not os.path.exists(out):
            subprocess.run(["ffmpeg", "-y", *args, "-ar", "44100", "-b:a", "128k", out], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=2)
    args = parser.parse_args()

    ensure_sfx()
    os.makedirs(OUT_DIR, exist_ok=True)
    fieldnames, rows = load_csv(CSV_PATH)
    pending = [r for r in rows if r.get("status", "").strip().upper() == "PENDING"]

    # Way 2: Auto-generate extra topics via Gemini if PENDING rows < count
    while len(pending) < args.count:
        next_id = max([int(r["id"]) for r in rows if r.get("id", "").isdigit()] + [0]) + 1
        new_row = generate_topic_via_gemini([r["topic_name"] for r in rows], next_id)
        if not new_row:
            break
        rows.append(new_row)
        pending.append(new_row)
        save_csv(CSV_PATH, fieldnames, rows)

    selected = pending[:args.count]
    if not selected:
        print("No PENDING topics found in topics.csv.")
        return

    today = datetime.datetime.now(IST).strftime("%Y%m%d")
    for idx, row in enumerate(selected, start=1):
        slug = f"{today}_{row['id']}_{row['slug']}"
        voice_files = []
        for vi, (txt, max_sec) in enumerate(build_voices_script(row), start=1):
            vfile = f"_daily_{slug}_v{vi}.mp3"
            if API_KEY:
                try:
                    gemini_tts(txt, vfile, max_sec)
                    time.sleep(16)
                except urllib.error.HTTPError as e:
                    if e.code == 429:
                        asyncio.run(edge_fallback(txt, vfile, max_sec))
                    else:
                        raise
            else:
                asyncio.run(edge_fallback(txt, vfile, max_sec))
            voice_files.append(vfile)

        html_path = f"_daily_{slug}.html"
        mp4_path = os.path.join(OUT_DIR, f"kisan_{slug}.mp4")
        build_html(row, voice_files, html_path)

        print(f"Rendering {mp4_path}...")
        subprocess.run(["node", "src/cli.js", "render", html_path, "-o", mp4_path], check=True)

        meta_path = os.path.splitext(mp4_path)[0] + ".json"
        with open(meta_path, "w", encoding="utf-8") as mf:
            json.dump({
                "topic_id": row["id"],
                "title": f"{row['hook_title']} | किसान बदलेगा #shorts",
                "description": f"{row['hook_title']}\n{row['sub_title']}\n\nफॉलो करें @kisanbadlega\n#shorts #kisanbadlega #farming #agriculture #indianfarmer",
                "tags": ["shorts", "kisanbadlega", "farming", "agriculture", "indianfarmer"],
            }, mf, ensure_ascii=False, indent=2)

        row["status"] = "RENDERED"
        row["rendered_at"] = now_ist()
        row["video_file"] = mp4_path.replace("\\", "/")
        save_csv(CSV_PATH, fieldnames, rows)
        print(f"DONE: {mp4_path}")

if __name__ == "__main__":
    main()
