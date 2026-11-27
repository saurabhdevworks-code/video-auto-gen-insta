"""
Generate warm, conversational Indian-style Hindi voiceovers for Kisan Badlega V2 videos.
Uses natural desi creator phrasing, relaxed pace (+2%), warm pitch (-4Hz), and mic-like EQ.
"""
import asyncio
import os
import subprocess
import edge_tts

VOICE = "hi-IN-MadhurNeural"
RATE = "+2%"
PITCH = "-4Hz"

CORIANDER_SCRIPT = [
    ("kb_coriander_v2_1.mp3", "राम-राम किसान भाइयों! सिर्फ़ तीस दिन में, चार गुना ज़्यादा कमाई... जानिए, गर्मियों में हरे धनिए का असली फ़ॉर्मूला।"),
    ("kb_coriander_v2_2.mp3", "देखो भाई, सबसे पहले बलुई दोमट मिट्टी चुनें... और बुवाई से पहले, बीज को ट्राइकोडर्मा से उपचार ज़रूर करें।"),
    ("kb_coriander_v2_3.mp3", "तेज़ धूप और बारिश से बचाने के लिए... पचास परसेंट ग्रीन शेड नेट, और उठी हुई क्यारियों में बुवाई करें।"),
    ("kb_coriander_v2_4.mp3", "सिर्फ़ तीस दिन में पहली कटाई शुरू... और एक एकड़ से, आराम से दो लाख तक की शुद्ध कमाई हो जाती है।"),
    ("kb_coriander_v2_5.mp3", "तो भाई, ऐसी ही काम की जानकारी के लिए... किसान बदलेगा को अभी फ़ॉलो कर लो!"),
]

DRIP_SCRIPT = [
    ("kb_drip_v2_1.mp3", "राम-राम किसान भाइयों! सत्तर परसेंट पानी, और आधी खाद बचाना चाहते हो... तो आज ही ड्रिप सिंचाई लगवाओ।"),
    ("kb_drip_v2_2.mp3", "देखो भाई, इसमें पानी नाली में बेकार नहीं बहता... बल्कि बूंद-बूंद, सीधा पौधे की जड़ में जाता है।"),
    ("kb_drip_v2_3.mp3", "बढ़िया बात ये है कि... सरकारी योजना से आपको पचपन से सत्तर परसेंट तक की सब्सिडी भी मिल जाती है।"),
    ("kb_drip_v2_4.mp3", "जहाँ पुरानी सिंचाई में आठ हज़ार लगते थे... वहाँ ड्रिप से खर्च घटकर, सिर्फ़ दो हज़ार चार सौ रह जाता है।"),
    ("kb_drip_v2_5.mp3", "कम पानी में ज़्यादा मुनाफ़ा कमाने के लिए... किसान बदलेगा को अभी फ़ॉलो कर लो!"),
]

def apply_indian_mic_chain(raw_path: str, out_path: str):
    """Warm conversational mic EQ: remove digital TTS hiss (>7.5kHz) and add chest warmth."""
    af = (
        "highpass=f=90,"
        "lowpass=f=7500,"
        "equalizer=f=150:width_type=o:width=1.3:g=3.0,"
        "equalizer=f=2800:width_type=o:width=1.5:g=1.4,"
        "acompressor=threshold=-18dB:ratio=3:attack=15:release=120,"
        "loudnorm=I=-16:TP=-1.5:LRA=11"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-i", raw_path, "-af", af, "-ar", "44100", "-b:a", "192k", out_path],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

async def generate_all():
    for filename, text in CORIANDER_SCRIPT + DRIP_SCRIPT:
        raw_file = f"_raw_{filename}"
        print(f"Generating {filename}...")
        comm = edge_tts.Communicate(text, VOICE, rate=RATE, pitch=PITCH)
        await comm.save(raw_file)
        apply_indian_mic_chain(raw_file, filename)
        if os.path.exists(raw_file):
            os.remove(raw_file)
    print("All conversational Indian-style voices generated!")

if __name__ == "__main__":
    asyncio.run(generate_all())
