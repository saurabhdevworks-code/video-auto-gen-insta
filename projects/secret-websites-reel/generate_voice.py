"""
Generate Voiceovers using Free Edge-TTS
Usage: python generate_voice.py
"""
import asyncio
import edge_tts

# Yahan apni script likhiye:
# format: (output_filename, text_to_speak)
SCRIPT = [
    ("audio/voice_1.mp3", "Ye teen secret websites tumse sab chhupate hain!"),
    ("audio/voice_2.mp3", "Number ek: OverAPI! Saari cheat sheets ek jagah."),
    ("audio/voice_3.mp3", "Number do: Roadmap dot sh! Step by step learning path."),
    ("audio/voice_4.mp3", "Number teen: DevDocs dot io! Saare docs offline."),
    ("audio/voice_5.mp3", "Abhi save kar lo aur follow karo!")
]

# Available voices:
# 'hi-IN-MadhurNeural' (Male Hindi/Hinglish - energetic)
# 'hi-IN-SwaraNeural'  (Female Hindi/Hinglish - clear & sweet)
# 'en-IN-PrabhatNeural' (Male Indian English)
# 'en-IN-NeerjaNeural'  (Female Indian English)
VOICE = "hi-IN-MadhurNeural"
SPEED = "+25%"  # Reels ke liye slightly fast & punchy

async def main():
    print(f"Generating voiceover using {VOICE} ({SPEED})...\n")
    for filename, text in SCRIPT:
        print(f"🎙️ Generating '{filename}' -> \"{text}\"")
        communicate = edge_tts.Communicate(text, VOICE, rate=SPEED)
        await communicate.save(filename)
    print("\n✅ Saari voice files generate ho gayi hain!")

if __name__ == "__main__":
    asyncio.run(main())
