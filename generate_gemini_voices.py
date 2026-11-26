"""
Generate ultra-natural Indian Hindi voiceovers using Gemini 2.5 Flash TTS.
Includes rate-limit handling (free tier RPM) and auto-fit tempo adjustment per scene.
"""
import base64
import json
import os
import subprocess
import time
import urllib.error
import urllib.request

API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
MODEL = "gemini-2.5-flash-preview-tts"
VOICE = "Orus"

STYLE_PROMPT = (
    "Speak briskly and naturally in a warm, friendly Indian Hindi creator tone "
    "(like an Instagram Reel narrator, energetic and clear, no long pauses): "
)

# (filename, text, target_max_seconds)
CORIANDER_SCRIPT = [
    ("kb_coriander_v2_1.mp3", "राम-राम किसान भाइयों! सिर्फ़ तीस दिन में चार गुना कमाई! जानिए गर्मियों में हरे धनिए का असली फ़ॉर्मूला।", 6.2),
    ("kb_coriander_v2_2.mp3", "देखो भाई, सबसे पहले बलुई दोमट मिट्टी चुनें, और बुवाई से पहले ट्राइकोडर्मा से बीज उपचार ज़रूर करें।", 5.2),
    ("kb_coriander_v2_3.mp3", "तेज़ धूप और बारिश से बचाने के लिए पचास परसेंट ग्रीन शेड नेट और उठी हुई क्यारियों में बुवाई करें।", 5.6),
    ("kb_coriander_v2_4.mp3", "सिर्फ़ तीस दिन में पहली कटाई शुरू हो जाती है, और एक एकड़ से दो लाख तक की शुद्ध कमाई मिलती है।", 5.6),
    ("kb_coriander_v2_5.mp3", "तो भाई, ऐसी ही काम की जानकारी के लिए किसान बदलेगा को अभी फ़ॉलो कर लो!", 4.2),
]

DRIP_SCRIPT = [
    ("kb_drip_v2_1.mp3", "राम-राम किसान भाइयों! सत्तर परसेंट पानी और आधी खाद बचाना चाहते हो, तो आज ही ड्रिप सिंचाई लगवाओ।", 6.2),
    ("kb_drip_v2_2.mp3", "देखो भाई, इसमें पानी नाली में बेकार नहीं बहता, बल्कि बूंद-बूंद सीधा पौधे की जड़ में जाता है।", 5.2),
    ("kb_drip_v2_3.mp3", "बढ़िया बात ये है कि सरकारी योजना से आपको पचपन से सत्तर परसेंट तक सब्सिडी भी मिल जाती है।", 5.6),
    ("kb_drip_v2_4.mp3", "जहाँ पुरानी सिंचाई में आठ हज़ार लगते थे, वहाँ ड्रिप से खर्च घटकर सिर्फ़ दो हज़ार चार सौ रह जाता है।", 5.6),
    ("kb_drip_v2_5.mp3", "कम पानी में ज़्यादा मुनाफ़ा कमाने के लिए किसान बदलेगा को अभी फ़ॉलो कर लो!", 4.2),
]

def get_duration(path: str) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", path]
    ).decode().strip()
    return float(out)

def fit_tempo(path: str, max_sec: float):
    dur = get_duration(path)
    if dur <= max_sec:
        return dur
    tempo = min(1.35, round(dur / max_sec + 0.02, 2))
    tmp = f"_fit_{path}"
    subprocess.run(
        ["ffmpeg", "-y", "-i", path, "-af", f"atempo={tempo}", "-ar", "44100", "-b:a", "192k", tmp],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    os.replace(tmp, path)
    return get_duration(path)

def synthesize(text: str, out_mp3: str, max_sec: float):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={API_KEY}"
    payload = {
        "contents": [{"parts": [{"text": STYLE_PROMPT + text}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": VOICE}}},
        },
    }
    for attempt in range(4):
        req = urllib.request.Request(
            url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read())
            break
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 3:
                print(f"Rate limit 429 on {out_mp3}, waiting 32s...")
                time.sleep(32)
            else:
                raise

    b64 = data["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]
    pcm_bytes = base64.b64decode(b64)
    raw_pcm = f"_tmp_{out_mp3}.pcm"
    with open(raw_pcm, "wb") as f:
        f.write(pcm_bytes)

    af = "highpass=f=80,acompressor=threshold=-18dB:ratio=2.5:attack=15:release=120,loudnorm=I=-16:TP=-1.5:LRA=11"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", raw_pcm, "-af", af, "-ar", "44100", "-b:a", "192k", out_mp3],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    if os.path.exists(raw_pcm):
        os.remove(raw_pcm)

    dur = fit_tempo(out_mp3, max_sec)
    print(f"OK: {out_mp3} ({dur:.2f}s / max {max_sec}s)")

def main():
    if not API_KEY:
        raise SystemExit("GEMINI_API_KEY env var is required")

    # First fit tempo on already-generated v1..v4 coriander clips if present
    already_done = {"kb_coriander_v2_1.mp3", "kb_coriander_v2_2.mp3", "kb_coriander_v2_3.mp3", "kb_coriander_v2_4.mp3"}
    for fn, txt, max_sec in CORIANDER_SCRIPT + DRIP_SCRIPT:
        if fn in already_done and os.path.exists(fn):
            dur = fit_tempo(fn, max_sec)
            print(f"FIT EXISTING: {fn} ({dur:.2f}s / max {max_sec}s)")
            continue
        synthesize(txt, fn, max_sec)
        time.sleep(16)
    print("All 10 Gemini 2.5 Flash TTS voices ready!")

if __name__ == "__main__":
    main()
