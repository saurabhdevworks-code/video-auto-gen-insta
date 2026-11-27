"""Generate Mushroom Farming Gemini 2.5 Flash TTS voices (Orus), skipping existing."""
import asyncio
import os
import subprocess
import time
import urllib.error
import edge_tts
from generate_gemini_voices import synthesize, fit_tempo

MUSHROOM_SCRIPT = [
    ("kb_mushroom_1.mp3", "राम-राम किसान भाइयों! बिना खेत के, सिर्फ़ एक कमरे से कमाएं डेढ़ लाख रुपये! जानिए मशरूम खेती का तरीका।", 6.2),
    ("kb_mushroom_2.mp3", "देखो भाई, दस बाई बारह के कमरे में बांस के रैक लगाकर, भूसे और स्पॉन के सौ बैग तैयार करें।", 5.2),
    ("kb_mushroom_3.mp3", "कमरे का तापमान पंद्रह से बाईस डिग्री रखें, दिन में दो बार पानी स्प्रे करें और पूरी सफ़ाई रखें।", 5.6),
    ("kb_mushroom_4.mp3", "पैंतालीस दिन में तुड़ाई शुरू हो जाती है, और मंडी में दो सौ रुपये किलो तक का भाव मिल जाता है।", 5.6),
    ("kb_mushroom_5.mp3", "ऐसी ही शानदार कमाई के लिए किसान बदलेगा को अभी फ़ॉलो कर लो!", 4.2),
]

async def edge_fallback(txt: str, fn: str, max_sec: float):
    raw = f"_raw_{fn}"
    await edge_tts.Communicate(txt, "hi-IN-MadhurNeural", rate="+4%", pitch="-4Hz").save(raw)
    af = "highpass=f=90,lowpass=f=7500,equalizer=f=150:width_type=o:width=1.3:g=3.0,acompressor=threshold=-18dB:ratio=3:attack=15:release=120,loudnorm=I=-16:TP=-1.5:LRA=11"
    subprocess.run(["ffmpeg", "-y", "-i", raw, "-af", af, "-ar", "44100", "-b:a", "192k", fn], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if os.path.exists(raw):
        os.remove(raw)
    dur = fit_tempo(fn, max_sec)
    print(f"FALLBACK EDGE-TTS: {fn} ({dur:.2f}s / max {max_sec}s)")

if __name__ == "__main__":
    for fn, txt, max_sec in MUSHROOM_SCRIPT:
        if os.path.exists(fn):
            print(f"SKIP EXISTING: {fn}")
            continue
        try:
            synthesize(txt, fn, max_sec)
            time.sleep(20)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                print(f"Gemini quota hit on {fn}, using Edge-TTS warm fallback...")
                asyncio.run(edge_fallback(txt, fn, max_sec))
            else:
                raise
    print("All 5 mushroom voices ready!")
