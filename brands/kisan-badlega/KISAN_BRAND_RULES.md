# Kisan Badlega — Video Design Rule Book

Rules to follow for every **Kisan Badlega** (`@kisanbadlega`) video and template:

1. **Master Template**
   - Always start new reels from [kisan_pro_master_template.html](file:///C:/Users/itssa/OneDrive/Documents/Projects/Automation/videoMaker/kisan_pro_master_template.html).

2. **No Green Dot in Scene Pills**
   - Do **not** include a green dot (`.pill-dot` / `.scene-pill-dot`) inside `.scene-pill` badges. Keep pill text clean.

3. **No Neon / Glowing Text**
   - Do **not** use neon or colored glow `text-shadow` on captions, headlines, or highlight words (`.hl-green`, `.hl-gold`, `.hl-cyan`, etc.).
   - Use clean solid colors with a subtle dark readability shadow only (`text-shadow: 0 3px 10px rgba(0, 0, 0, 0.8)`).

4. **Logo & Brand Text Alignment**
   - Keep `किसान बदलेगा` and `@kisanbadlega` vertically centered and aligned cleanly beside the square brand logo (`.brand-text` with `justify-content: center`).

5. **Clean Card Stage (No Peeking Cards or Scanlines)**
   - Do **not** add ghost/peeking background cards behind the active hero card.
   - Do **not** add moving horizontal scanlines across the frame.

6. **Real Voice + Vocal-Free Agriculture BGM**
   - Generate voiceovers with **Gemini 2.5 Flash TTS** (`Orus`, conversational Indian Hindi style) via `generate_gemini_voices.py`, auto-fitted to each scene (`6.2s`, `5.2s`, `5.6s`, `5.6s`, `4.2s`).
   - Use **vocal-free agriculture BGM** from the 5-track pack (`bgm_1_desi_morning.mp3` to `bgm_5_desi_folk_groove.mp3`), never `ref_audio.mp3`.
