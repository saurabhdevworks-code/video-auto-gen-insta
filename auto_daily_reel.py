"""
100% Cloud Daily Reel Generator for Kisan Badlega.
Generates N (default 2) fresh 30s Hindi agriculture reels per run from kisan_pro_master_template.html,
synthesizes voiceovers (Gemini 2.5 Flash TTS 'Orus' with Edge-TTS warm fallback), and renders .mp4s.
"""
import argparse
import asyncio
import datetime
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import edge_tts

from generate_gemini_voices import synthesize as gemini_tts, fit_tempo

API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
OUT_DIR = os.path.join("output", "kisan-badlega", "daily")

CURATED_TOPICS = [
    {
        "slug": "vermicompost",
        "badge": "जैविक खाद बिज़नेस",
        "pill1": "#01 Hook • केंचुआ खाद कमाई",
        "title1": "केंचुआ खाद से लाखों कमाएं",
        "sub1": "गोबर और कचरे से 60 दिन में तैयार करें सोना:",
        "base_label": "सामान्य गोबर", "base_num": "₹1,000", "base_foot": "प्रति ट्रॉली",
        "hi_label": "वर्मीकंपोस्ट", "hi_num": "₹12,000", "hi_foot": "6X से 10X कमाई!",
        "pill2": "#02 Setup • बेड की तैयारी", "title2": "सही बेड और केंचुआ चुनाव", "sub2": "शुरुआत के 2 आसान कदम:",
        "s2r1_i": "🪱", "s2r1_t": "Eisenia Fetida केंचुआ", "s2r1_d": "1 बेड में 1 किलो लाल केंचुआ डालें",
        "s2r2_i": "💧", "s2r2_t": "ठंडा और छायादार शेड", "s2r2_d": "गोबर को 15 दिन ठंडा करके बेड बनाएं",
        "pill3": "#03 Care • देखभाल के नियम", "title3": "बंपर खाद के 3 नियम", "sub3": "सिर्फ़ इन 3 बातों का ध्यान रखें:",
        "s3r1_i": "🌡️", "s3r1_t": "25°C से 30°C तापमान", "s3r1_d": "रोज़ हल्का पानी छिड़ककर नमी रखें",
        "s3r2_i": "🌿", "s3r2_t": "जूट के बोरे से ढकें", "s3r2_d": "केंचुए अंधेरे में तेज़ी से काम करते हैं",
        "s3r3_i": "⏱️", "s3r3_t": "60 दिन में खाद तैयार", "s3r3_d": "छानकर 10–15 रुपये किलो बेचें",
        "pill4": "#04 Profit • मुनाफ़े का हिसाब", "title4": "लागत कम, मुनाफ़ा 6 गुना", "sub4": "10 बेड से हर 2 महीने की कमाई:",
        "profit_tag": "10 बेड से अनुमानित शुद्ध मुनाफा", "profit_digits": "₹80,000 - ₹1,20,000",
        "cl1": "✓ ₹15,000 की छोटी लागत से शुरुआत", "cl2": "✓ नर्सरी और किसानों में भारी डिमांड",
        "cap1": "गोबर से <span class='hl-gold'>₹1.2 लाख</span> कमाई! जानें <span class='hl-green'>वर्मीकंपोस्ट</span> बिज़नेस!",
        "cap2": "ठंडे गोबर के बेड में <span class='hl-gold'>लाल केंचुए</span> डालकर शुरुआत करें!",
        "cap3": "<span class='hl-green'>जूट बोरे</span> से ढकें और रोज़ हल्की नमी बनाए रखें!",
        "cap4": "60 दिन में खाद तैयार! <span class='hl-gold'>₹12–15 किलो</span> में सीधी बिक्री!",
        "bgm": "bgm_1_desi_morning.mp3",
        "voices": [
            ("राम-राम किसान भाइयों! बेकार गोबर से साठ दिन में कमाएं एक लाख रुपये! जानिए वर्मीकंपोस्ट का तरीका।", 6.2),
            ("देखो भाई, सबसे पहले गोबर को ठंडा करके बेड बनाएं, और उसमें लाल केंचुआ डालें।", 5.2),
            ("बेड को जूट के बोरे से ढककर रखें, और रोज़ हल्का पानी छिड़ककर नमी बनाए रखें।", 5.6),
            ("सिर्फ़ साठ दिन में काली चायपत्ती जैसी खाद तैयार, जो पंद्रह रुपये किलो तक बिकती है।", 5.6),
            ("ऐसी ही स्मार्ट खेती के लिए किसान बदलेगा को अभी फ़ॉलो कर लो!", 4.2),
        ],
    },
    {
        "slug": "black_wheat",
        "badge": "काला गेहूँ • 3X रेट",
        "pill1": "#01 Hook • काले गेहूँ का भाव",
        "title1": "काला गेहूँ — 3 गुना ज़्यादा भाव",
        "sub1": "सामान्य गेहूँ छोड़कर उगाएं औषधीय काला गेहूँ:",
        "base_label": "सामान्य गेहूँ", "base_num": "₹2,300", "base_foot": "प्रति क्विंटल",
        "hi_label": "काला गेहूँ", "hi_num": "₹7,000", "hi_foot": "3X से 4X मंडी भाव!",
        "pill2": "#02 Seed • बुवाई की जानकारी", "title2": "सही समय और बीज की मात्रा", "sub2": "नवंबर–दिसंबर में ऐसे करें बुवाई:",
        "s2r1_i": "🌾", "s2r1_t": "नाबी MG काला गेहूँ बीज", "s2r1_d": "एक एकड़ में 40 से 45 किलो बीज",
        "s2r2_i": "🌱", "s2r2_t": "जीवामृत और जैविक खाद", "s2r2_d": "कम रासायनिक खाद में ज़्यादा पोषण",
        "pill3": "#03 Care • सिंचाई और देखभाल", "title3": "सिंचाई और कटाई के नियम", "sub3": "सामान्य गेहूँ जैसी ही आसान खेती:",
        "s3r1_i": "💧", "s3r1_t": "4 से 5 हल्की सिंचाई", "s3r1_d": "21 दिन बाद पहली सिंचाई ज़रूरी",
        "s3r2_i": "🛡️", "s3r2_t": "रोग प्रतिरोधक किस्म", "s3r2_d": "कीट और मौसम की मार कम लगती है",
        "s3r3_i": "🏥", "s3r3_t": "डायबिटीज व दिल के लिए वरदान", "s3r3_d": "एंथोसायनिन से भरपूर सुपरफूड",
        "pill4": "#04 Profit • कमाई का हिसाब", "title4": "1 एकड़ में बंपर मुनाफ़ा", "sub4": "ऑनलाइन और मंडी में सीधी बिक्री:",
        "profit_tag": "1 एकड़ में अनुमानित शुद्ध मुनाफा", "profit_digits": "₹1,10,000 - ₹1,40,000",
        "cl1": "✓ खर्च सामान्य गेहूँ जितना ही, कमाई 3 गुना", "cl2": "✓ शहरों में ₹80 से ₹100 किलो सीधी मांग",
        "cap1": "सामान्य गेहूँ से <span class='hl-gold'>3X ज़्यादा कमाई!</span> उगाएं <span class='hl-green'>काला गेहूँ!</span>",
        "cap2": "एक एकड़ में <span class='hl-gold'>40 किलो बीज</span> और जैविक खाद से बुवाई करें!",
        "cap3": "<span class='hl-green'>21 दिन पर पहली सिंचाई</span> — खेती बिल्कुल सामान्य गेहूँ जैसी!",
        "cap4": "मंडी में <span class='hl-gold'>₹7,000 क्विंटल</span> तक का शानदार रेट मिलता है!",
        "bgm": "bgm_5_desi_folk_groove.mp3",
        "voices": [
            ("राम-राम किसान भाइयों! सामान्य गेहूँ से तीन गुना ज़्यादा कमाई करनी है, तो उगाएं काला गेहूँ।", 6.2),
            ("देखो भाई, एक एकड़ में चालीस से पैंतालीस किलो नाबी काला गेहूँ का बीज लगाएं।", 5.2),
            ("खेती बिल्कुल सामान्य गेहूँ जैसी है, बस इक्कीस दिन बाद पहली सिंचाई ज़रूर करें।", 5.6),
            ("जहाँ आम गेहूँ तेईस सौ बिकता है, वहीं काला गेहूँ सात हज़ार क्विंटल तक बिकता है।", 5.6),
            ("ज़्यादा मुनाफ़े वाली खेती के लिए किसान बदलेगा को अभी फ़ॉलो कर लो!", 4.2),
        ],
    },
]

async def edge_fallback(txt: str, fn: str, max_sec: float):
    raw = f"_raw_{os.path.basename(fn)}"
    await edge_tts.Communicate(txt, "hi-IN-MadhurNeural", rate="+4%", pitch="-4Hz").save(raw)
    af = "highpass=f=90,lowpass=f=7500,equalizer=f=150:width_type=o:width=1.3:g=3.0,acompressor=threshold=-18dB:ratio=3:attack=15:release=120,loudnorm=I=-16:TP=-1.5:LRA=11"
    subprocess.run(["ffmpeg", "-y", "-i", raw, "-af", af, "-ar", "44100", "-b:a", "192k", fn], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if os.path.exists(raw):
        os.remove(raw)
    fit_tempo(fn, max_sec)

def build_html(topic: dict, voice_files: list[str], out_html: str):
    with open("brands/kisan-badlega/pro-master-template.html", "r", encoding="utf-8") as f:
        html = f.read()

    replacements = {
        "bgm_2_mandi_profit.mp3": topic["bgm"],
        "kb_topic_1.mp3": voice_files[0],
        "kb_topic_2.mp3": voice_files[1],
        "kb_topic_3.mp3": voice_files[2],
        "kb_topic_4.mp3": voice_files[3],
        "kb_topic_5.mp3": voice_files[4],
        "टॉपिक टैग": topic["badge"],
        "#01 Hook • मुख्य लाभ": topic["pill1"],
        "मुख्य शीर्षक यहाँ लिखें": topic["title1"],
        "एक लाइन का आकर्षक सब-टाइटल यहाँ लिखें।": topic["sub1"],
        "सामान्य तरीका": topic["base_label"],
        "₹20": topic["base_num"],
        "कम मुनाफ़ा": topic["base_foot"],
        "स्मार्ट तरीका": topic["hi_label"],
        "4X बंपर कमाई": topic["hi_foot"],
        "textContent: '₹150'": f"textContent: '{topic['hi_num']}'",
        "#02 Step • पहला कदम": topic["pill2"],
        "तैयारी और तरीका": topic["title2"],
        "सही शुरुआत कैसे करें:": topic["sub2"],
        "पहला मुख्य पॉइंट": topic["s2r1_t"],
        "दूसरा मुख्य पॉइंट": topic["s2r2_t"],
        "#03 Tech • मुख्य तकनीक": topic["pill3"],
        "ज़रूरी तकनीक और देखभाल": topic["title3"],
        "बेहतर उत्पादन के 3 नियम:": topic["sub3"],
        "नियम नंबर 1": topic["s3r1_t"],
        "नियम नंबर 2": topic["s3r2_t"],
        "नियम नंबर 3": topic["s3r3_t"],
        "#04 Profit • कमाई का हिसाब": topic["pill4"],
        "कटाई और बंपर कमाई": topic["title4"],
        "अनुमानित मुनाफ़े का पूरा हिसाब:": topic["sub4"],
        "1 एकड़ में अनुमानित शुद्ध मुनाफा": topic["profit_tag"],
        "₹1,50,000 - ₹2,00,000": topic["profit_digits"],
        "✓ मुख्य फ़ायदा 1": topic["cl1"],
        "✓ मुख्य फ़ायदा 2": topic["cl2"],
        "सीन 1 का <span class=\"hl-gold\">कैप्शन</span> यहाँ लिखें!": topic["cap1"],
        "सीन 2 का <span class=\"hl-green\">कैप्शन</span> यहाँ लिखें!": topic["cap2"],
        "सीन 3 का <span class=\"hl-gold\">कैप्शन</span> यहाँ लिखें!": topic["cap3"],
        "सीन 4 का <span class=\"hl-gold\">कैप्शन</span> यहाँ लिखें!": topic["cap4"],
    }
    for k, v in replacements.items():
        html = html.replace(k, v)

    # Replace remaining duplicate placeholder strings sequentially
    html = html.replace("छोटा और स्पष्ट विवरण यहाँ लिखें", topic["s2r1_d"], 1)
    html = html.replace("छोटा और स्पष्ट विवरण यहाँ लिखें", topic["s2r2_d"], 1)
    html = html.replace("विवरण यहाँ लिखें", topic["s3r1_d"], 1)
    html = html.replace("विवरण यहाँ लिखें", topic["s3r2_d"], 1)
    html = html.replace("विवरण यहाँ लिखें", topic["s3r3_d"], 1)

    with open(out_html, "w", encoding="utf-8") as f:
        f.write(html)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=2)
    args = parser.parse_args()

    os.makedirs(OUT_DIR, exist_ok=True)
    today = datetime.datetime.utcnow().strftime("%Y%m%d")

    for idx in range(args.count):
        topic = CURATED_TOPICS[idx % len(CURATED_TOPICS)]
        slug = f"{today}_{idx+1}_{topic['slug']}"
        voice_files = []

        for vi, (txt, max_sec) in enumerate(topic["voices"], start=1):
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
        build_html(topic, voice_files, html_path)

        print(f"Rendering {mp4_path}...")
        subprocess.run(["node", "src/cli.js", "render", html_path, "-o", mp4_path], check=True)

        meta_path = os.path.splitext(mp4_path)[0] + ".json"
        with open(meta_path, "w", encoding="utf-8") as mf:
            json.dump({
                "title": f"{topic['title1']} | किसान बदलेगा #shorts",
                "description": f"{topic['title1']}\n{topic['sub1']}\n\nफॉलो करें @kisanbadlega\n#shorts #kisanbadlega #farming #agriculture #indianfarmer",
                "tags": ["shorts", "kisanbadlega", "farming", "agriculture", "indianfarmer"],
            }, mf, ensure_ascii=False, indent=2)
        print(f"DONE: {mp4_path}")

if __name__ == "__main__":
    main()
