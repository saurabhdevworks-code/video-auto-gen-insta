"""
Generate a clean, 100% vocal-free upbeat 120 BPM instrumental BGM (bgm_clean.mp3)
for Kisan Badlega reels: warm Rhodes-style chords + soft sub-kick + subtle shaker.
"""
import math
import os
import struct
import subprocess
import wave

SR = 44100
DURATION = 32.0
BPM = 120.0
BEAT_SEC = 60.0 / BPM  # 0.5s

# Warm uplifting progression: Fmaj7 -> G6 -> Em7 -> Am7 (frequencies in Hz)
CHORDS = [
    [174.61, 220.00, 261.63, 329.63],  # Fmaj7
    [196.00, 246.94, 293.66, 329.63],  # G6
    [164.81, 196.00, 246.94, 293.66],  # Em7
    [220.00, 261.63, 329.63, 392.00],  # Am7
]

def generate_wav(wav_path: str):
    n_samples = int(SR * DURATION)
    samples = [0.0] * n_samples
    bar_sec = BEAT_SEC * 4  # 2.0s per chord

    # 1. Warm electric-piano pad chords
    for i in range(n_samples):
        t = i / SR
        chord_idx = int(t / bar_sec) % len(CHORDS)
        local_t = t % bar_sec
        env = min(1.0, local_t / 0.08) * math.exp(-local_t * 0.45)
        val = 0.0
        for f in CHORDS[chord_idx]:
            # fundamental + soft 2nd harmonic
            val += 0.65 * math.sin(2 * math.pi * f * t) + 0.2 * math.sin(2 * math.pi * (f * 2) * t)
        samples[i] += val * env * 0.14

    # 2. Soft muted kick on every beat (0.5s)
    total_beats = int(DURATION / BEAT_SEC)
    for b in range(total_beats):
        start_idx = int(b * BEAT_SEC * SR)
        kick_len = int(0.18 * SR)
        for j in range(kick_len):
            idx = start_idx + j
            if idx >= n_samples:
                break
            kt = j / SR
            freq = 110.0 * math.exp(-kt * 28.0) + 45.0
            env = math.exp(-kt * 20.0)
            samples[idx] += math.sin(2 * math.pi * freq * kt) * env * 0.32

    # 3. Soft off-beat pluck / marimba pulse for modern reel energy
    for b in range(total_beats * 2):
        start_idx = int((b * 0.25) * SR)
        chord_idx = int((b * 0.25) / bar_sec) % len(CHORDS)
        note_f = CHORDS[chord_idx][b % 4] * 2.0
        pluck_len = int(0.14 * SR)
        for j in range(pluck_len):
            idx = start_idx + j
            if idx >= n_samples:
                break
            pt = j / SR
            env = min(1.0, pt / 0.005) * math.exp(-pt * 18.0)
            samples[idx] += math.sin(2 * math.pi * note_f * pt) * env * 0.07

    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        buf = bytearray()
        for s in samples:
            clamped = max(-0.95, min(0.95, s))
            buf.extend(struct.pack("<h", int(clamped * 32767)))
        wf.writeframes(bytes(buf))

def main():
    raw_wav = "_tmp_bgm.wav"
    generate_wav(raw_wav)
    # Warm lowpass + gentle stereo chorus feel + loudnorm
    af = "lowpass=f=4500,aecho=0.8:0.88:35:0.25,loudnorm=I=-18:TP=-2.0:LRA=8"
    subprocess.run(
        ["ffmpeg", "-y", "-i", raw_wav, "-af", af, "-ar", "44100", "-b:a", "192k", "bgm_clean.mp3"],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    if os.path.exists(raw_wav):
        os.remove(raw_wav)
    print("Generated clean vocal-free bgm_clean.mp3!")

if __name__ == "__main__":
    main()
