"""
Generate 5 distinct, 100% copyright-free, vocal-free agriculture-niche BGM tracks
for Kisan Badlega reels:
  1. bgm_1_desi_morning.mp3      (96 BPM  - Bhupali flute + acoustic pluck)
  2. bgm_2_mandi_profit.mp3      (124 BPM - High-energy profit / hook beat)
  3. bgm_3_smart_agri_tech.mp3   (118 BPM - Modern drip/agri-tech Rhodes + arp)
  4. bgm_4_kisan_documentary.mp3 (84 BPM  - Warm cinematic strings + piano)
  5. bgm_5_desi_folk_groove.mp3  (112 BPM - Upbeat folk-tumbi riff + bounce)
"""
import math
import os
import struct
import subprocess
import wave

SR = 44100
DUR = 32.0
N = int(SR * DUR)

def write_and_master(samples, out_mp3: str, lowpass_hz: int = 5200):
    raw_wav = f"_tmp_{out_mp3}.wav"
    with wave.open(raw_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        buf = bytearray()
        for s in samples:
            c = max(-0.95, min(0.95, s))
            buf.extend(struct.pack("<h", int(c * 32767)))
        wf.writeframes(bytes(buf))

    af = f"lowpass=f={lowpass_hz},aecho=0.8:0.86:40:0.28,loudnorm=I=-18:TP=-2.0:LRA=8"
    subprocess.run(
        ["ffmpeg", "-y", "-i", raw_wav, "-af", af, "-ar", "44100", "-b:a", "192k", out_mp3],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    if os.path.exists(raw_wav):
        os.remove(raw_wav)
    print(f"OK: {out_mp3}")

def add_kick(samples, t_sec, amp=0.35, base_f=48.0, top_f=120.0):
    start = int(t_sec * SR)
    length = int(0.20 * SR)
    for j in range(length):
        idx = start + j
        if idx >= N:
            break
        kt = j / SR
        freq = top_f * math.exp(-kt * 26.0) + base_f
        env = math.exp(-kt * 18.0)
        samples[idx] += math.sin(2 * math.pi * freq * kt) * env * amp

def add_pluck(samples, t_sec, freq, dur_sec=0.35, amp=0.14, bright=0.3):
    start = int(t_sec * SR)
    length = int(dur_sec * SR)
    for j in range(length):
        idx = start + j
        if idx >= N:
            break
        pt = j / SR
        env = min(1.0, pt / 0.006) * math.exp(-pt * (6.0 / dur_sec * 0.45))
        tone = math.sin(2 * math.pi * freq * pt) + bright * math.sin(2 * math.pi * freq * 2 * pt)
        samples[idx] += tone * env * amp

def add_shaker(samples, t_sec, amp=0.05):
    start = int(t_sec * SR)
    length = int(0.045 * SR)
    # Deterministic pseudo-noise
    seed = int(t_sec * 1000) + 17
    for j in range(length):
        idx = start + j
        if idx >= N:
            break
        seed = (seed * 1103515245 + 12345) & 0x7fffffff
        noise = (seed / 0x3fffffff) - 1.0
        env = math.exp(-(j / SR) * 75.0)
        samples[idx] += noise * env * amp

# 1. Desi Morning Flute & Acoustic (96 BPM, Bhupali pentatonic: C4, D4, E4, G4, A4, C5)
def make_desi_morning():
    s = [0.0] * N
    beat = 60.0 / 96.0
    # Warm drone pad C3 + G3
    for i in range(N):
        t = i / SR
        s[i] += (0.08 * math.sin(2 * math.pi * 130.81 * t) + 0.05 * math.sin(2 * math.pi * 196.00 * t))
    # Bansuri-like gentle melody
    melody = [523.25, 659.25, 587.33, 523.25, 440.00, 392.00, 440.00, 523.25]
    steps = int(DUR / (beat * 2))
    for k in range(steps):
        t0 = k * beat * 2
        f = melody[k % len(melody)]
        start = int(t0 * SR)
        length = int(beat * 1.9 * SR)
        for j in range(length):
            idx = start + j
            if idx >= N:
                break
            pt = j / SR
            vib = 1.0 + 0.006 * math.sin(2 * math.pi * 5.2 * pt)
            env = min(1.0, pt / 0.12) * math.exp(-pt * 0.9)
            s[idx] += math.sin(2 * math.pi * f * vib * pt) * env * 0.14
    # Soft tabla-style low pulse + acoustic pluck
    total_beats = int(DUR / beat)
    for b in range(total_beats):
        if b % 2 == 0:
            add_kick(s, b * beat, amp=0.22, base_f=65.0, top_f=135.0)
        else:
            add_shaker(s, b * beat, amp=0.04)
        add_pluck(s, b * beat, [261.63, 329.63, 392.0, 329.63][b % 4], 0.4, 0.08, 0.2)
    write_and_master(s, "bgm_1_desi_morning.mp3", 4200)

# 2. 4X Mandi Profit (124 BPM - punchy upbeat reel beat)
def make_mandi_profit():
    s = [0.0] * N
    beat = 60.0 / 124.0
    chords = [
        [220.00, 261.63, 329.63],  # Am
        [174.61, 220.00, 261.63],  # F
        [261.63, 329.63, 392.00],  # C
        [196.00, 246.94, 293.66],  # G
    ]
    total_beats = int(DUR / beat)
    for b in range(total_beats):
        t0 = b * beat
        ch = chords[(b // 4) % 4]
        add_kick(s, t0, amp=0.36)
        add_shaker(s, t0 + beat * 0.5, amp=0.06)
        add_pluck(s, t0, ch[b % 3] * 2, 0.22, 0.12, 0.4)
        add_pluck(s, t0 + beat * 0.5, ch[(b + 1) % 3] * 2, 0.18, 0.08, 0.35)
    write_and_master(s, "bgm_2_mandi_profit.mp3", 5500)

# 3. Smart Agri-Tech (118 BPM - Rhodes + clean tech arp)
def make_smart_tech():
    s = [0.0] * N
    beat = 60.0 / 118.0
    chords = [
        [174.61, 220.00, 261.63, 329.63],  # Fmaj7
        [196.00, 246.94, 293.66, 329.63],  # G6
        [164.81, 196.00, 246.94, 293.66],  # Em7
        [220.00, 261.63, 329.63, 392.00],  # Am7
    ]
    bar = beat * 4
    for i in range(N):
        t = i / SR
        ci = int(t / bar) % 4
        lt = t % bar
        env = min(1.0, lt / 0.08) * math.exp(-lt * 0.45)
        v = sum(0.65 * math.sin(2 * math.pi * f * t) + 0.18 * math.sin(2 * math.pi * f * 2 * t) for f in chords[ci])
        s[i] += v * env * 0.12
    for b in range(int(DUR / beat)):
        t0 = b * beat
        ci = int(t0 / bar) % 4
        add_kick(s, t0, amp=0.28)
        add_pluck(s, t0 + beat * 0.5, chords[ci][b % 4] * 2, 0.16, 0.07, 0.2)
    write_and_master(s, "bgm_3_smart_agri_tech.mp3", 4600)

# 4. Kisan Documentary (84 BPM - Warm cinematic piano + strings)
def make_documentary():
    s = [0.0] * N
    beat = 60.0 / 84.0
    chords = [
        [146.83, 220.00, 293.66, 349.23],  # Dm
        [116.54, 174.61, 233.08, 293.66],  # Bb
        [130.81, 196.00, 261.63, 329.63],  # C
        [146.83, 220.00, 261.63, 329.63],  # Dm7
    ]
    bar = beat * 4
    for i in range(N):
        t = i / SR
        ci = int(t / bar) % 4
        lt = t % bar
        env = min(1.0, lt / 0.45) * math.exp(-lt * 0.28)
        v = sum(math.sin(2 * math.pi * f * t) for f in chords[ci])
        s[i] += v * env * 0.11
    for b in range(int(DUR / beat)):
        ci = int((b * beat) / bar) % 4
        add_pluck(s, b * beat, chords[ci][b % 4] * 2, 0.65, 0.10, 0.15)
    write_and_master(s, "bgm_4_kisan_documentary.mp3", 3800)

# 5. Desi Folk Groove (112 BPM - Tumbi-style bright riff + bouncy beat)
def make_folk_groove():
    s = [0.0] * N
    beat = 60.0 / 112.0
    riff = [392.00, 440.00, 523.25, 440.00, 392.00, 329.63, 392.00, 440.00]
    total_half_beats = int(DUR / (beat * 0.5))
    for k in range(total_half_beats):
        t0 = k * beat * 0.5
        if k % 2 == 0:
            add_kick(s, t0, amp=0.33, base_f=55.0, top_f=130.0)
        else:
            add_shaker(s, t0, amp=0.055)
        add_pluck(s, t0, riff[k % len(riff)], 0.18, 0.13, 0.55)
    write_and_master(s, "bgm_5_desi_folk_groove.mp3", 5200)

if __name__ == "__main__":
    make_desi_morning()
    make_mandi_profit()
    make_smart_tech()
    make_documentary()
    make_folk_groove()
    print("All 5 agriculture BGM tracks generated!")
