#!/usr/bin/env python3
"""Generate a simple ambient tech background music bed for video editing.

This produces a ~90s synthesized background track suitable for tech promo reels.
It's meant as a PLACEHOLDER — replace with real royalty-free music for production.

Layers:
- Sub bass pulse (60-80 Hz, sidechained feel)
- Pad chord progression (warm synth chords)
- Hi-hat pattern (subtle, driving)
- Soft kick on downbeats
- Ambient texture (filtered noise)

Output: WAV 48kHz stereo
"""
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter
import sys

SR = 48000  # sample rate
BPM = 100
BEAT = 60.0 / BPM  # seconds per beat
DURATION = 90.0  # seconds
NUM_SAMPLES = int(DURATION * SR)

def sine(freq, duration, sr=SR):
    t = np.linspace(0, duration, int(duration * sr), endpoint=False)
    return np.sin(2 * np.pi * freq * t)

def envelope(length, attack=0.01, decay=0.05, sustain=0.7, release=0.1, sr=SR):
    """ADSR envelope."""
    env = np.ones(length)
    a = int(attack * sr)
    d = int(decay * sr)
    r = int(release * sr)
    # Attack
    if a > 0:
        env[:a] = np.linspace(0, 1, a)
    # Decay
    if d > 0 and a + d < length:
        env[a:a+d] = np.linspace(1, sustain, d)
    # Sustain
    if a + d < length - r:
        env[a+d:length-r] = sustain
    # Release
    if r > 0:
        env[length-r:] = np.linspace(sustain, 0, r)
    return env

def lowpass(data, cutoff, sr=SR, order=4):
    b, a = butter(order, cutoff / (sr / 2), btype='low')
    return lfilter(b, a, data)

def highpass(data, cutoff, sr=SR, order=4):
    b, a = butter(order, cutoff / (sr / 2), btype='high')
    return lfilter(b, a, data)

def generate():
    out = np.zeros(NUM_SAMPLES, dtype=np.float64)

    # --- Layer 1: Sub bass pulse ---
    # Plays on beats 1 and 3, pulsing low frequency
    bass_notes = [55, 55, 65.4, 55]  # A1, A1, C2, A1 — simple progression
    bar_len = int(4 * BEAT * SR)
    for bar_start in range(0, NUM_SAMPLES, bar_len):
        chord_idx = (bar_start // bar_len) % len(bass_notes)
        freq = bass_notes[chord_idx]
        for beat_offset in [0, 2]:  # beats 1 and 3
            pos = bar_start + int(beat_offset * BEAT * SR)
            note_len = int(BEAT * 1.5 * SR)
            if pos + note_len > NUM_SAMPLES:
                note_len = NUM_SAMPLES - pos
            if note_len <= 0:
                continue
            note = sine(freq, note_len / SR) * envelope(note_len, attack=0.005, decay=0.1, sustain=0.6, release=0.3)
            out[pos:pos+note_len] += note * 0.25
    out_bass = lowpass(out.copy(), 120)

    # --- Layer 2: Pad chords ---
    pad = np.zeros(NUM_SAMPLES, dtype=np.float64)
    # Am - F - C - G progression (every 2 bars = 8 beats)
    chord_freqs = [
        [220, 261.6, 329.6],   # Am (A3, C4, E4)
        [174.6, 220, 261.6],   # F (F3, A3, C4)
        [261.6, 329.6, 392],   # C (C4, E4, G4)
        [196, 246.9, 293.7],   # G (G3, B3, D4)
    ]
    chord_len = int(8 * BEAT * SR)  # 2 bars per chord
    for chord_start in range(0, NUM_SAMPLES, chord_len):
        chord_idx = (chord_start // chord_len) % len(chord_freqs)
        freqs = chord_freqs[chord_idx]
        end = min(chord_start + chord_len, NUM_SAMPLES)
        seg_len = end - chord_start
        if seg_len <= 0:
            continue
        env = envelope(seg_len, attack=0.5, decay=0.2, sustain=0.5, release=0.8)
        for f in freqs:
            pad[chord_start:end] += sine(f, seg_len / SR) * env * 0.08
    # Warm the pad with lowpass
    pad = lowpass(pad, 2000)

    # --- Layer 3: Hi-hat pattern ---
    hats = np.zeros(NUM_SAMPLES, dtype=np.float64)
    hat_interval = int(BEAT * 0.5 * SR)  # eighth notes
    for pos in range(0, NUM_SAMPLES, hat_interval):
        hat_len = int(0.03 * SR)
        if pos + hat_len > NUM_SAMPLES:
            break
        # Noise burst filtered high
        noise = np.random.randn(hat_len) * envelope(hat_len, attack=0.001, decay=0.01, sustain=0.1, release=0.015)
        # Accent on downbeats
        is_downbeat = (pos // int(BEAT * SR)) % 4 == 0
        vol = 0.06 if is_downbeat else 0.03
        hats[pos:pos+hat_len] += noise * vol
    hats = highpass(hats, 6000)

    # --- Layer 4: Soft kick ---
    kick_track = np.zeros(NUM_SAMPLES, dtype=np.float64)
    kick_interval = int(BEAT * SR)  # every beat
    for pos in range(0, NUM_SAMPLES, kick_interval):
        kick_len = int(0.15 * SR)
        if pos + kick_len > NUM_SAMPLES:
            break
        t = np.linspace(0, 0.15, kick_len, endpoint=False)
        # Pitch sweep from 150 to 50 Hz
        freq_sweep = 150 * np.exp(-t * 20) + 50
        kick = np.sin(2 * np.pi * np.cumsum(freq_sweep) / SR) * np.exp(-t * 15)
        # Stronger on 1 and 3
        beat_num = (pos // int(BEAT * SR)) % 4
        vol = 0.12 if beat_num in [0, 2] else 0.06
        kick_track[pos:pos+kick_len] += kick * vol

    # --- Layer 5: Ambient texture (filtered noise, very quiet) ---
    noise_bed = np.random.randn(NUM_SAMPLES) * 0.01
    noise_bed = lowpass(noise_bed, 800)
    noise_bed = highpass(noise_bed, 200)
    # Slow volume modulation
    mod = 0.5 + 0.5 * np.sin(2 * np.pi * 0.1 * np.linspace(0, DURATION, NUM_SAMPLES))
    noise_bed *= mod

    # --- Mix ---
    mix = out_bass + pad + hats + kick_track + noise_bed

    # Fade in first 2 seconds, fade out last 3 seconds
    fade_in = int(2 * SR)
    fade_out = int(3 * SR)
    mix[:fade_in] *= np.linspace(0, 1, fade_in)
    mix[-fade_out:] *= np.linspace(1, 0, fade_out)

    # Normalize to -20 dBFS (this is a background bed, should be quiet)
    peak = np.max(np.abs(mix))
    if peak > 0:
        target_peak = 10 ** (-20 / 20)  # -20 dBFS
        mix = mix * (target_peak / peak)

    # To stereo with slight widening
    left = mix + np.roll(mix, int(0.01 * SR)) * 0.1
    right = mix + np.roll(mix, int(0.015 * SR)) * 0.1
    stereo = np.column_stack([left, right])

    # Convert to 16-bit
    stereo = np.clip(stereo, -1, 1)
    stereo_16 = (stereo * 32767).astype(np.int16)

    return stereo_16

if __name__ == "__main__":
    out_path = sys.argv[1] if len(sys.argv) > 1 else "background_music.wav"
    print(f"Generating {DURATION}s tech background music at {BPM} BPM...")
    audio = generate()
    wavfile.write(out_path, SR, audio)
    print(f"Written to {out_path}")
    print(f"NOTE: This is a PLACEHOLDER track. Replace with real royalty-free music for production.")
    print(f"Recommended sources: Pixabay Music (free), ElevenLabs Music (free), Epidemic Sound (paid)")
