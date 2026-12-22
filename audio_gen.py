"""Procedural fast, thrilling dark-fantasy battle BGM generator (no external assets required)."""
import os
import wave
import numpy as np


def ensure_mysterious_bgm(filepath="assets/mysterious_bgm.wav", duration=12.0, sample_rate=22050, force=False):
    if os.path.exists(filepath) and not force:
        return filepath
    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
    bpm = 140.0
    beat_dur = 60.0 / bpm          # ~0.4286s per beat
    eighth_dur = beat_dur / 2.0    # ~0.2143s per 8th note

    # 1. Driving 8th-note sub-bass pulse (D2 -> Bb1 -> C2 -> A1)
    bass_freqs = [73.42, 73.42, 58.27, 65.41, 55.00]
    bass_sig = np.zeros_like(t)
    n_eighths = int(duration / eighth_dur)
    for i in range(n_eighths):
        st = i * eighth_dur
        lt = t - st
        mask = (lt >= 0) & (lt < eighth_dur * 0.92)
        freq = bass_freqs[(i // 4) % len(bass_freqs)]
        env = np.exp(-9.0 * lt[mask]) * (1.0 - np.exp(-40.0 * lt[mask]))
        bass_sig[mask] += 0.34 * np.sin(2 * np.pi * freq * lt[mask]) * env

    # 2. Energetic war-drum kick + snare/hi-hat rhythm
    drum_sig = np.zeros_like(t)
    rng = np.random.default_rng(13)
    noise_full = rng.normal(0, 1.0, size=t.shape)
    n_beats = int(duration / beat_dur)
    for b in range(n_beats):
        st = b * beat_dur
        lt = t - st
        # Punchy kick on every beat
        kmask = (lt >= 0) & (lt < 0.18)
        kenv = np.exp(-18.0 * lt[kmask])
        kpitch = 95.0 * np.exp(-14.0 * lt[kmask]) + 42.0
        drum_sig[kmask] += 0.38 * np.sin(2 * np.pi * kpitch * lt[kmask]) * kenv

        # Crisp war-snare on off-beats (2 & 4)
        if b % 2 == 1:
            smask = (lt >= 0) & (lt < 0.14)
            senv = np.exp(-22.0 * lt[smask])
            drum_sig[smask] += 0.22 * noise_full[smask] * senv

    # 3. Fast, thrilling 16th-note D-minor / Phrygian battle arpeggio
    arp_notes = [293.66, 349.23, 440.00, 587.33, 554.37, 440.00, 349.23, 329.63]
    sixteenth_dur = beat_dur / 2.0
    arp_sig = np.zeros_like(t)
    n_arp = int(duration / sixteenth_dur)
    for i in range(n_arp):
        st = i * sixteenth_dur
        lt = t - st
        mask = (lt >= 0) & (lt < sixteenth_dur * 1.15)
        freq = arp_notes[i % len(arp_notes)]
        env = np.exp(-11.0 * lt[mask]) * (1.0 - np.exp(-50.0 * lt[mask]))
        tone = (
            0.22 * np.sin(2 * np.pi * freq * lt[mask])
            + 0.09 * np.sin(2 * np.pi * (freq * 2.0) * lt[mask])
        )
        arp_sig[mask] += tone * env

    signal = bass_sig + drum_sig + arp_sig
    peak = np.max(np.abs(signal))
    if peak > 0:
        signal = signal / peak * 0.78
    pcm = (signal * 32767).astype(np.int16)

    with wave.open(filepath, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())

    return filepath
