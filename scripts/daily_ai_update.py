"""Daily AI & Software Update video generator (stdlib-only).

Dual-API pipeline:
  - Grok (XAI_API_KEY): picks the hottest AI/dev story & writes the viral hook.
  - Gemini (GEMINI_API_KEY): structures technical details into #gm-data JSON.
  - Fallback: works without keys using top RSS item directly.
"""

import datetime as dt
import html
import json
import os
import re
import subprocess
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "brands" / "ai-software-update" / "editorial-update-reel.html"
FEEDS = [
    ("Hacker News AI", "https://hnrss.org/newest?q=AI+OR+LLM+OR+coding&points=50"),
    ("TechCrunch AI", "https://techcrunch.com/category/artificial-intelligence/feed/"),
]
HEADERS = {"User-Agent": "videoMaker-daily-update/1.0"}


def clean_text(raw: str, limit: int = 160) -> str:
    """Strip HTML tags, unescape entities, and clamp length."""
    text = re.sub(r"<[^>]+>", " ", html.unescape(raw or ""))
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= limit else text[: limit - 3].rstrip() + "..."


def post_json(url: str, body: dict, headers: dict) -> dict:
    """Send a JSON POST request using stdlib urllib."""
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", **headers},
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read())


def parse_json_block(text: str) -> dict:
    """Extract JSON object from markdown-fenced or raw model output."""
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    return json.loads(cleaned)


def fetch_stories(limit: int = 6) -> list[dict]:
    """Fetch top candidate stories from configured RSS feeds."""
    stories = []
    for source, url in FEEDS:
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=12) as resp:
                root = ET.fromstring(resp.read())
            for item in root.findall("./channel/item")[:4]:
                title = clean_text(item.findtext("title"), 95)
                desc = clean_text(item.findtext("description"), 180) or title
                if title:
                    stories.append({"source": source, "title": title, "desc": desc})
                    if len(stories) >= limit:
                        return stories
        except Exception:
            continue
    if not stories:
        raise RuntimeError("Could not fetch any story from RSS feeds.")
    return stories


def pick_hot_story_with_grok(stories: list[dict]) -> dict | None:
    """Use Grok (XAI_API_KEY) to pick the hottest story and craft the viral hook."""
    api_key = os.environ.get("XAI_API_KEY", "").strip()
    if not api_key:
        return None
    listing = "\n".join(f"{i}: [{s['source']}] {s['title']} — {s['desc']}" for i, s in enumerate(stories))
    prompt = (
        "Pick the single hottest, most viral AI/software engineering story for a 26s vertical reel.\n"
        "Return ONLY JSON with keys: index (int), hookPre (4-6 words), hookHl (2-3 punchy words), "
        "hookQuote (short 1-line quote).\n\nStories:\n" + listing
    )
    try:
        res = post_json(
            "https://api.x.ai/v1/chat/completions",
            {"model": "grok-3-mini", "messages": [{"role": "user", "content": prompt}], "temperature": 0.4},
            {"Authorization": f"Bearer {api_key}"},
        )
        return parse_json_block(res["choices"][0]["message"]["content"])
    except Exception:
        return None


def structure_with_gemini(story: dict) -> dict | None:
    """Use Gemini (GEMINI_API_KEY) to produce strictly structured #gm-data fields."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    prompt = (
        "Structure this AI/software update for a white editorial 9:16 video.\n"
        "Return ONLY valid JSON with keys: modelName (2-4 words), modelBench (3-5 words), "
        "hookSub (14-20 words), transcript (14-18 words), whyMatters (14-18 words), "
        "outroTitle (8-12 words), hookPre (4-6 words), hookHl (2-3 words).\n"
        f"Story: {story['title']} — {story['desc']}"
    )
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
    try:
        res = post_json(
            url,
            {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json"},
            },
            {},
        )
        return parse_json_block(res["candidates"][0]["content"]["parts"][0]["text"])
    except Exception:
        return None


def build_payload(stories: list[dict], today: str) -> dict:
    """Combine Grok (hot pick + hook) and Gemini (structured fields) with RSS fallback."""
    grok = pick_hot_story_with_grok(stories) or {}
    idx = grok.get("index", 0)
    story = stories[idx] if isinstance(idx, int) and 0 <= idx < len(stories) else stories[0]
    gem = structure_with_gemini(story) or {}

    words = story["title"].split()
    mid = max(1, len(words) - 2)
    return {
        "title": f"AI & Software Update — {today}",
        "badge": "AI // DEV BRIEFING",
        "handle": "@aidevbrief",
        "s1Badge": "DAILY UPDATE",
        "s1Meta": f"{today} • {story['source'].upper()}",
        "modelKicker": "HOT IN AI & DEV",
        "modelName": gem.get("modelName", clean_text(story["title"], 32)),
        "modelBench": gem.get("modelBench", story["source"]),
        "hookPre": grok.get("hookPre") or gem.get("hookPre", " ".join(words[:mid])),
        "hookHl": grok.get("hookHl") or gem.get("hookHl", " ".join(words[mid:])),
        "hookSub": gem.get("hookSub", story["desc"]),
        "hookQuote": grok.get("hookQuote", f"\"...{clean_text(story['title'], 72)}\""),
        "benchTitle": "Ecosystem Impact",
        "b1Name": "Today's Release",
        "b1Tag": "TRENDING",
        "b1Val": "LIVE",
        "b2Name": "Developer Adoption",
        "b2Val": "HIGH",
        "b3Name": "Legacy Workflow",
        "b3Val": "SLOW",
        "benchCost": "AI // SOFTWARE UPDATE",
        "transcript": gem.get("transcript", story["desc"]),
        "fileTab": "daily_brief.py",
        "whyMatters": gem.get("whyMatters", story["desc"]),
        "outroTitle": gem.get("outroTitle", "How will this change your dev workflow today?"),
        "outroSub": f"Source: {story['source']} • Daily 4PM Briefing",
        "loopQuote": f"\"...and that is why {clean_text(story['title'], 68)}.\"",
    }


def main() -> None:
    today = dt.date.today().isoformat()
    stories = fetch_stories()
    proj_dir = ROOT / "projects" / f"ai-update-{today}"
    proj_dir.mkdir(parents=True, exist_ok=True)
    data_path = proj_dir / "data.json"

    out_mp4 = ROOT / "output" / "ai-software-update" / f"ai_update_{today}.mp4"
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    payload = build_payload(stories, today)
    data_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    caption = (
        f"{payload['hookPre']} {payload['hookHl']}\n\n"
        f"{payload['whyMatters']}\n\n"
        f"{payload['outroTitle']}\n\n"
        "#AI #SoftwareEngineering #DevUpdates #TechNews #Coding #Reels"
    )
    meta_path = out_mp4.with_suffix(".json")
    meta_path.write_text(
        json.dumps({"title": payload["title"], "description": caption, "tags": ["ai", "software", "coding", "tech"]}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    subprocess.run(["node", "src/cli.js", "check", str(TEMPLATE), "--data", str(data_path)], cwd=ROOT, check=True)
    subprocess.run(["node", "src/cli.js", "render", str(TEMPLATE), "--data", str(data_path), "-o", str(out_mp4)], cwd=ROOT, check=True)
    print(f"Rendered: {out_mp4}")


if __name__ == "__main__":
    main()
