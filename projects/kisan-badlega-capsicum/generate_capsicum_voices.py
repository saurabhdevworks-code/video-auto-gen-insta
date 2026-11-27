"""Generate Colored Capsicum (Polyhouse) Hindi voiceovers."""
import asyncio
import os
import subprocess
import time
import urllib.error
import edge_tts
from generate_gemini_voices import synthesize, fit_tempo

CAPSICUM_SCRIPT = [
    ("kb_capsicum_1.mp3", "राम-राम किसान भाइयों! लाल और पीली शिमला मिर्च से, एक एकड़ में कमाएं दस लाख रुपये! जानिए पॉलीहाउस का तरीका।", 6.2),
    ("kb_capsicum_2.mp3", "देखो भाई, सामान्य हरी मिर्च बीस रुपये बिकती है, लेकिन रंगीन शिमला मिर्च सौ से एक सौ बीस रुपये किलो बिकती है।", 5.2),
    ("kb_capsicum_3.mp3", "पॉलीहाउस के अंदर उठी क्यारियां और ड्रिप सिंचाई लगाएं, ताकि तापमान और नमी बिल्कुल सही बनी रहे।", 5.6),
    ("kb_capsicum_4.mp3", "सत्तर से पचहत्तर दिन में तुड़ाई शुरू हो जाती है, और आठ महीने तक लगातार बंपर पैदावार मिलती रहती है।", 5.6),
    ("kb_capsicum_5.mp3", "ऐसी ही करोड़ों की खेती सीखने के लिए, किसान बदलेगा को अभी फ़ॉलो कर लो!", 4.2),
]

async def edge_fallback(txt: str, fn: str, max_sec: float):
    raw = f"_raw_{fn}"
    await edge_tts.Communicate(txt, "hi-IN-MadhurNeural", rate="+4%", pitch="-4Hz").save(raw)
    af = "highpass=f=90,lowpass=f=7500,equalizer=f=150:width_type=o:width=1.3:g=3.0,acompressor=threshold=-18dB:ratio=3:attack=15:release=120,loudnorm=I=-16:TP=-1.5:LRA=11"
    subprocess.run(["ffmpeg", "-y", "-i", raw, "-af", af, "-ar", "44100", "-b:a", "192k", fn], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if os.path.exists(raw):
        os.remove(raw)
    dur = fit_tempo(fn, max_sec)
    print(f"EDGE-TTS: {fn} ({dur:.2f}s / max {max_sec}s)")

if __name__ == "__main__":
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    for fn, txt, max_sec in CAPSICUM_SCRIPT:
        if os.path.exists(fn):
            print(f"SKIP: {fn}")
            continue
        if api_key:
            try:
                synthesize(txt, fn, max_sec)
                time.sleep(16)
                continue
            except urllib.error.HTTPError as e:
                if e.code != 429:
                    raise
                print(f"Gemini 429 on {fn}, using warm Edge-TTS...")
        asyncio.run(edge_fallback(txt, fn, max_sec))
    print("All 5 capsicum voices ready!")
