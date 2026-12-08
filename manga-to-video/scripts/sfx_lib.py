#!/usr/bin/env python3
"""Synthesized, royalty-free sound effects (numpy only).

  python sfx_lib.py --list
  python sfx_lib.py --render OUTDIR      # write every effect as a .wav for previewing
"""
import argparse
import wave
from pathlib import Path

import numpy as np

SR = 44100
rng = np.random.default_rng(7)


def _t(d):
    return np.linspace(0, d, int(SR * d), endpoint=False)


def _decay(d, k):
    return np.exp(-k * _t(d))


def _lp(x, fc):
    """One-pole low-pass; fc may be a scalar or per-sample array."""
    fc = np.broadcast_to(np.asarray(fc, dtype=np.float64), x.shape)
    a = 1 - np.exp(-2 * np.pi * fc / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc += a[i] * (x[i] - acc)
        y[i] = acc
    return y


def _hp(x, fc):
    return x - _lp(x, fc)


def _noise(d):
    return rng.uniform(-1, 1, int(SR * d))


def _fade(x, ms=4):
    n = min(int(SR * ms / 1000), len(x) // 2)
    x = x.copy()
    x[:n] *= np.linspace(0, 1, n)
    x[-n:] *= np.linspace(1, 0, n)
    return x


def whoosh(d=0.7):
    # Permanently disabled per user preference
    return np.zeros(1, dtype=np.float32)


def impact(d=0.7):
    t = _t(d)
    f = 40 + 110 * np.exp(-14 * t)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-6 * t)
    crack = _lp(_noise(d), 2500) * np.exp(-40 * t) * 0.8
    return _fade(body + crack)


def boom(d=1.8):
    t = _t(d)
    f = 30 + 70 * np.exp(-5 * t)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-2.2 * t)
    rum = _lp(_noise(d), 220) * np.exp(-2.5 * t) * 3
    return _fade(body + rum)


def ding(d=1.6):
    t, f0 = _t(d), 880
    x = sum(a * np.sin(2 * np.pi * f0 * r * t) * np.exp(-k * t)
            for r, a, k in [(1, 1, 3), (2.76, 0.5, 5), (5.4, 0.25, 8)])
    return _fade(x * 0.6)


def pop(d=0.18):
    t = _t(d)
    f = 200 + 700 * np.exp(-40 * t)
    return _fade(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-28 * t))


def click(d=0.06):
    return _fade(_hp(_noise(d), 1500) * np.exp(-90 * _t(d)))


def footsteps(d=2.0, n=4):
    out = np.zeros(int(SR * d))
    for i in range(n):
        s = int(SR * d * i / n)
        t = _t(0.18)
        thud = np.sin(2 * np.pi * 70 * t) * np.exp(-30 * t) + _lp(_noise(0.18), 900) * np.exp(-45 * t) * 0.6
        m = thud * (0.8 + 0.2 * rng.random())
        out[s:s + len(m)] += m[:len(out) - s]
    return out


def sparkle(d=1.0):
    out = np.zeros(int(SR * d))
    for _ in range(14):
        s = int(rng.random() * SR * d * 0.8)
        t = _t(0.25)
        f = rng.uniform(2200, 6500)
        ping = np.sin(2 * np.pi * f * t) * np.exp(-18 * t) * rng.uniform(0.25, 0.6)
        out[s:s + len(ping)] += ping[:len(out) - s]
    return _fade(out)


def magic(d=1.4):
    t = _t(d)
    notes = [523, 659, 784, 1047, 1319]
    out = np.zeros_like(t)
    for i, f in enumerate(notes):
        s = int(SR * 0.12 * i)
        tt = _t(d - 0.12 * i)
        val = np.sin(2 * np.pi * f * tt) * np.exp(-3.5 * tt) * 0.35
        out[s:s + len(val)] += val[:len(out) - s]
    return _fade(out + sparkle(d)[:len(out)] * 0.5)


def heartbeat(d=1.6):
    out = np.zeros(int(SR * d))
    for s0 in (0.0, 0.18, 0.8, 0.98):
        t = _t(0.16)
        thump = np.sin(2 * np.pi * 55 * t) * np.exp(-26 * t)
        s = int(SR * s0)
        out[s:s + len(thump)] += thump[:len(out) - s]
    return out


def slash(d=0.45):
    t = _t(d)
    n = _hp(_noise(d), np.linspace(6000, 1500, len(t))) * np.exp(-9 * t)
    ring = np.sin(2 * np.pi * 3100 * t) * np.exp(-12 * t) * 0.15
    return _fade(n * 1.5 + ring)


def rumble(d=2.5):
    # Permanently disabled per user preference
    return np.zeros(1, dtype=np.float32)


def wind(d=3.0):
    t = _t(d)
    fc = 500 + 400 * np.sin(2 * np.pi * 0.35 * t)
    x = _lp(_noise(d), fc) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.2 * t + 1)) * 3
    return _fade(x, 80)


def coin(d=0.7):
    t = _t(d)
    a = np.sin(2 * np.pi * 988 * t) * np.exp(-10 * t)
    b = np.zeros_like(t)
    s = int(SR * 0.08)
    b[s:] = (np.sin(2 * np.pi * 1319 * t[:-s]) * np.exp(-6 * t[:-s]))
    return _fade((a + b) * 0.5)


def splash(d=0.9):
    t = _t(d)
    x = _lp(_noise(d), np.linspace(5000, 800, len(t))) * np.exp(-5 * t) * 2.5
    return _fade(x)


def door(d=0.6):
    t = _t(d)
    knock = np.sin(2 * np.pi * 95 * t) * np.exp(-22 * t) + _lp(_noise(d), 600) * np.exp(-40 * t) * 0.7
    return _fade(knock)


def sword_clash(d=0.8):
    t = _t(d)
    strike = np.sin(2 * np.pi * 1450 * t) * np.exp(-18 * t) * 0.6
    ring1 = np.sin(2 * np.pi * 3120 * t) * np.exp(-7 * t) * 0.4
    ring2 = np.sin(2 * np.pi * 5800 * t) * np.exp(-12 * t) * 0.25
    spark = _hp(_noise(d), 4000) * np.exp(-25 * t) * 0.5
    return _fade(strike + ring1 + ring2 + spark)


def energy_charge(d=1.5):
    t = _t(d)
    freq = 120 + 750 * (t / d) ** 2
    hum = np.sin(2 * np.pi * np.cumsum(freq) / SR) * (0.3 + 0.7 * (t / d))
    pulse = hum * (0.8 + 0.2 * np.sin(2 * np.pi * 14 * t))
    shimmer = np.sin(2 * np.pi * np.cumsum(freq * 2.5) / SR) * 0.2 * (t / d)
    return _fade(pulse + shimmer)


def teleport(d=0.7):
    t = _t(d)
    sweep = 800 + 4200 * np.sin(np.pi * t / d)
    sw = _lp(_noise(d), sweep) * np.sin(np.pi * t / d) * 1.5
    chime = np.sin(2 * np.pi * 2200 * (1 - t / d) * t) * np.exp(-4 * t) * 0.4
    return _fade(sw + chime)


def level_up(d=1.8):
    t = _t(d)
    notes = [523.25, 659.25, 783.99, 1046.50]  # C5, E5, G5, C6
    out = np.zeros_like(t)
    for i, f in enumerate(notes):
        st = int(SR * 0.14 * i)
        tt = _t(d - 0.14 * i)
        chord = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * f * 2 * tt)) * np.exp(-3.5 * tt) * 0.35
        out[st:st + len(chord)] += chord[:len(out) - st]
    return _fade(out)


def shock(d=1.4):
    t = _t(d)
    low = np.sin(2 * np.pi * 45 * t) * np.exp(-2.5 * t) * 0.7
    dissonance = (np.sin(2 * np.pi * 370 * t) + np.sin(2 * np.pi * 392 * t)) * np.exp(-4 * t) * 0.4
    crack = _lp(_noise(d), 2000) * np.exp(-20 * t) * 0.8
    return _fade(low + dissonance + crack)


def fist_hit(d=0.45):
    t = _t(d)
    thud = np.sin(2 * np.pi * 85 * t) * np.exp(-22 * t) * 0.8
    crunch = _lp(_noise(d), 1600) * np.exp(-35 * t) * 0.9
    return _fade(thud + crunch)


def barrier_shatter(d=1.2):
    t = _t(d)
    shards = _hp(_noise(d), 2200) * np.exp(-4 * t) * 0.8
    tinkle = np.zeros_like(t)
    for _ in range(8):
        s = int(rng.random() * SR * 0.4)
        tt = _t(d - s / SR)
        f = rng.uniform(3000, 7000)
        tinkle[s:s + len(tt)] += np.sin(2 * np.pi * f * tt) * np.exp(-15 * tt) * 0.2
    return _fade(shards + tinkle[:len(t)])


def monster_roar(d=2.0):
    t = _t(d)
    mod = np.sin(2 * np.pi * 25 * t) * 20
    base = np.sin(2 * np.pi * (75 + mod) * t) * np.sin(np.pi * t / d) * 0.7
    grit = _lp(_noise(d), 450) * np.sin(np.pi * t / d) * 1.2
    return _fade(base + grit, 60)


def aura_flare(d=2.0):
    t = _t(d)
    pulse = (0.7 + 0.3 * np.sin(2 * np.pi * 6 * t))
    low_hum = np.sin(2 * np.pi * 65 * t) * pulse * 0.6
    sub = np.sin(2 * np.pi * 130 * t) * pulse * 0.3
    wind_bed = _lp(_noise(d), 250) * 0.4
    return _fade((low_hum + sub + wind_bed) * np.sin(np.pi * t / d), 80)


def page_turn(d=0.35):
    t = _t(d)
    rustle = _hp(_lp(_noise(d), 4000), 800) * np.exp(-12 * t) * 0.6
    return _fade(rustle)


# -------------------------------------------------------------
# Royalty-Free Procedural Atmospheric "Mini Audio" Music (BGM)
# -------------------------------------------------------------

def bgm_tension(d=15.0):
    """Low suspenseful cinematic drone with ominous pulse for dark dungeons & confrontations."""
    t = _t(d)
    sub = np.sin(2 * np.pi * 55 * t) * 0.35
    drone = np.sin(2 * np.pi * 110 * t) * 0.2 * (0.8 + 0.2 * np.sin(2 * np.pi * 0.4 * t))
    eerie = np.sin(2 * np.pi * 233.08 * t) * 0.1 * (np.sin(2 * np.pi * 0.2 * t) ** 2)  # Minor 2nd dissonance
    shimmer = _lp(_noise(d), 160) * 0.25
    return _fade((sub + drone + eerie + shimmer) * 0.8, ms=150)


def bgm_battle(d=15.0):
    """Driving rhythmic war-drum pulse and sub-impacts for action/fight scenes."""
    t = _t(d)
    out = np.zeros_like(t)
    bpm = 120
    beat_sec = 60.0 / bpm
    total_beats = int(d / beat_sec)
    for b in range(total_beats):
        st = int(b * beat_sec * SR)
        # Drum kick
        dt = _t(min(0.35, d - b * beat_sec))
        kick = (np.sin(2 * np.pi * (50 + 80 * np.exp(-25 * dt)) * dt) * np.exp(-12 * dt) * 0.5 +
                _lp(_noise(len(dt) / SR), 800) * np.exp(-30 * dt) * 0.3)
        out[st:st + len(kick)] += kick[:len(out) - st]
    # Driving bass line
    bass_freq = 65 + 15 * np.sin(2 * np.pi * (bpm / 120.0) * t)
    bass = np.sin(2 * np.pi * bass_freq * t) * 0.2
    return _fade(out + bass, ms=120)


def bgm_mystery(d=15.0):
    """Ethereal ambient celestial pads cycling slowly through minor harmonic chords."""
    t = _t(d)
    chord1 = (np.sin(2 * np.pi * 220 * t) + np.sin(2 * np.pi * 261.63 * t) + np.sin(2 * np.pi * 329.63 * t)) * 0.12  # Am
    chord2 = (np.sin(2 * np.pi * 196 * t) + np.sin(2 * np.pi * 246.94 * t) + np.sin(2 * np.pi * 293.66 * t)) * 0.12  # G
    # Crossfade chords every 4 seconds
    cycle = np.sin(2 * np.pi * t / 8.0) ** 2
    pad = chord1 * cycle + chord2 * (1 - cycle)
    air = _lp(_noise(d), 400) * 0.15
    return _fade((pad + air) * 0.85, ms=200)


def bgm_emotional(d=15.0):
    """Gentle melodic harp/bell chords with soft decay for sorrow, parting, romance."""
    t = _t(d)
    out = np.zeros_like(t)
    melody = [261.63, 329.63, 392.00, 523.25, 440.00, 392.00, 329.63]
    for i, freq in enumerate(melody * int(np.ceil(d / 4.0))):
        st = int(i * 0.8 * SR)
        if st >= len(out):
            break
        tt = _t(min(2.5, d - i * 0.8))
        note = (np.sin(2 * np.pi * freq * tt) + 0.3 * np.sin(2 * np.pi * freq * 2 * tt)) * np.exp(-2.2 * tt) * 0.25
        out[st:st + len(note)] += note[:len(out) - st]
    sub = np.sin(2 * np.pi * 65.4 * t) * 0.15  # C2 low anchor
    return _fade(out + sub, ms=200)


def bgm_cyber(d=15.0):
    """Futuristic 16th-note synth pulse with electronic dungeon system sweeps."""
    t = _t(d)
    # 16th note synth pulse at 130 BPM
    bpm = 130
    step = 60.0 / bpm / 4.0
    out = np.zeros_like(t)
    total_steps = int(d / step)
    notes = [130.81, 146.83, 164.81, 196.00]
    for s_idx in range(total_steps):
        st = int(s_idx * step * SR)
        f = notes[s_idx % len(notes)]
        tt = _t(min(0.12, d - s_idx * step))
        syn = np.sin(2 * np.pi * f * tt) * np.exp(-18 * tt) * 0.28
        out[st:st + len(syn)] += syn[:len(out) - st]
    sweep = np.sin(2 * np.pi * (300 + 400 * np.sin(2 * np.pi * 0.25 * t)) * t) * 0.1
    return _fade(out + sweep, ms=150)


def bgm_peaceful(d=15.0):
    """Calm, warm acoustic ambient bell chimes for humorous, relaxing, or gentle moments."""
    t = _t(d)
    out = np.zeros_like(t)
    scale = [523.25, 587.33, 659.25, 783.99, 880.00]  # Pentatonic major
    for i in range(int(d * 1.5)):
        st = int((i * 0.7 + (rng.random() * 0.3)) * SR)
        if st >= len(out):
            break
        tt = _t(min(1.8, d - st / SR))
        freq = rng.choice(scale)
        bell = np.sin(2 * np.pi * freq * tt) * np.exp(-3.0 * tt) * 0.2
        out[st:st + len(bell)] += bell[:len(out) - st]
    drone = np.sin(2 * np.pi * 130.81 * t) * 0.12
    return _fade(out + drone, ms=200)


def bgm_brazilian_phonk(d=15.0):
    """Brazilian Phonk: 135 BPM syncopated Tamborzao beat, saturated 808 cowbells & distorted sub-bass."""
    t = _t(d)
    bpm = 135
    step_sec = 60.0 / bpm / 4.0
    total_steps = int(d / step_sec)
    out = np.zeros_like(t)

    # Tamborzao 16-step funk rhythm
    snare_steps = {3, 6, 11, 14}
    kick_steps = {0, 8}
    cowbell_scale = [587.33, 698.46, 783.99, 880.0, 783.99, 698.46, 587.33, 523.25]

    for s in range(total_steps):
        st = int(s * step_sec * SR)
        pat_step = s % 16

        # Hard punchy 808 kick
        if pat_step in kick_steps:
            kt = np.linspace(0, 0.22, int(SR * 0.22), endpoint=False)
            k_freq = 55 + 95 * np.exp(-32 * kt)
            kick = np.sin(2 * np.pi * np.cumsum(k_freq) / SR) * np.exp(-12 * kt) * 0.75
            out[st:st + len(kick)] += kick[:len(out) - st]

        # Baile Funk Tambor rimshot / snare
        if pat_step in snare_steps:
            st_len = min(int(SR * 0.16), len(out) - st)
            s_t = np.linspace(0, st_len / SR, st_len, endpoint=False)
            snr = (np.sin(2 * np.pi * 330 * s_t) * np.exp(-24 * s_t) * 0.5 +
                   _noise(st_len / SR) * np.exp(-30 * s_t) * 0.55)
            out[st:st + len(snr)] += snr

        # Distorted Phonk Cowbell riff (every 2 steps)
        if s % 2 == 0:
            c_freq = cowbell_scale[(s // 2) % len(cowbell_scale)]
            ct_len = min(int(SR * 0.22), len(out) - st)
            ct = np.linspace(0, ct_len / SR, ct_len, endpoint=False)
            cb = (np.sin(2 * np.pi * c_freq * ct) +
                  0.5 * np.sin(2 * np.pi * c_freq * 1.5 * ct) +
                  0.28 * np.sin(2 * np.pi * c_freq * 2.76 * ct)) * np.exp(-18 * ct)
            cb_dist = np.tanh(cb * 2.3) * 0.32
            out[st:st + len(cb_dist)] += cb_dist

    # Saturated 808 Sub-bass with slight harmonic distortion
    bass_freq = 65.41  # C2
    bass_raw = np.sin(2 * np.pi * bass_freq * t)
    bass = np.tanh(bass_raw * 1.8) * 0.26
    return _fade(np.clip(out + bass, -1, 1) * 0.88, ms=100)


def bgm_hardtekk(d=15.0):
    """Hardtekk / Happy Hardcore: 165 BPM four-on-the-floor distorted kick, bouncy offbeat bass & rave saw lead."""
    t = _t(d)
    bpm = 165
    step_sec = 60.0 / bpm / 4.0
    total_steps = int(d / step_sec)
    out = np.zeros_like(t)

    rave_scale = [523.25, 659.25, 783.99, 1046.50, 880.00, 783.99, 659.25, 587.33]

    for s in range(total_steps):
        st = int(s * step_sec * SR)
        beat_step = s % 4

        # Hardtekk distorted punch kick (every 4 steps)
        if beat_step == 0:
            kt_len = min(int(SR * 0.16), len(out) - st)
            kt = np.linspace(0, kt_len / SR, kt_len, endpoint=False)
            k_freq = 60 + 180 * np.exp(-35 * kt)
            kick_raw = np.sin(2 * np.pi * np.cumsum(k_freq) / SR) * np.exp(-12 * kt) * 1.4
            kick = np.tanh(kick_raw * 2.5) * 0.78
            out[st:st + len(kick)] += kick

        # Bouncy offbeat bass (on step 2)
        elif beat_step == 2:
            bt_len = min(int(SR * 0.12), len(out) - st)
            bt = np.linspace(0, bt_len / SR, bt_len, endpoint=False)
            bass = np.sin(2 * np.pi * 110 * bt) * np.exp(-15 * bt) * 0.55
            out[st:st + len(bass)] += bass

        # Euphoric rave synth lead (every step)
        freq = rave_scale[s % len(rave_scale)]
        st_len = min(int(SR * 0.08), len(out) - st)
        st_t = np.linspace(0, st_len / SR, st_len, endpoint=False)
        saw = (np.sin(2 * np.pi * freq * st_t) +
               0.5 * np.sin(2 * np.pi * freq * 2 * st_t) +
               0.28 * np.sin(2 * np.pi * freq * 3 * st_t)) * np.exp(-12 * st_t) * 0.3
        out[st:st + len(saw)] += saw

    return _fade(np.clip(out, -1, 1) * 0.88, ms=100)


def bgm_asian_trap(d=15.0):
    """Asian / Samurai Trap: 140 BPM Japanese Koto pluck melody, sliding 808 trap kick & crisp snare."""
    t = _t(d)
    bpm = 140
    step = 60.0 / bpm / 4.0
    total_steps = int(d / step)
    out = np.zeros_like(t)
    koto_scale = [440.0, 493.88, 523.25, 659.25, 698.46, 880.0]  # Japanese Hirajoshi/Insen scale

    for s in range(total_steps):
        st = int(s * step * SR)
        # Koto pluck riff (every 2 steps)
        if s % 2 == 0:
            f = koto_scale[(s // 2) % len(koto_scale)]
            pl_len = min(int(SR * 0.32), len(out) - st)
            pl_t = np.linspace(0, pl_len / SR, pl_len, endpoint=False)
            pluck = (np.sin(2 * np.pi * f * pl_t) + 0.45 * np.sin(2 * np.pi * f * 2.76 * pl_t)) * np.exp(-14 * pl_t) * 0.42
            out[st:st + len(pluck)] += pluck

        # Punchy 808 Trap Kick (steps 0, 8, 12 in 16-step bar)
        if s % 16 in (0, 8, 12):
            kt_len = min(int(SR * 0.22), len(out) - st)
            kt = np.linspace(0, kt_len / SR, kt_len, endpoint=False)
            kick = np.sin(2 * np.pi * (50 + 95 * np.exp(-32 * kt)) * kt) * np.exp(-10 * kt) * 0.75
            out[st:st + len(kick)] += kick

        # Crisp Trap Snare (half-time step 8)
        if s % 16 == 8:
            sn_len = min(int(SR * 0.16), len(out) - st)
            sn_t = np.linspace(0, sn_len / SR, sn_len, endpoint=False)
            snr = (np.sin(2 * np.pi * 240 * sn_t) * np.exp(-22 * sn_t) * 0.4 +
                   _noise(sn_len / SR) * np.exp(-25 * sn_t) * 0.5)
            out[st:st + len(snr)] += snr

    # Sub-bass warmth
    bass = np.sin(2 * np.pi * 55.0 * t) * 0.22
    return _fade(np.clip(out + bass, -1, 1) * 0.88, ms=120)


def bgm_lofi_phonk(d=15.0):
    """Lo-Fi Wave Phonk: 120 BPM relaxed Tokyo aesthetic, smooth Rhodes chords, vinyl crackle & warm 808."""
    t = _t(d)
    bpm = 120
    step = 60.0 / bpm / 4.0
    out = np.zeros_like(t)

    # Warm Rhodes-style chords (Am9 -> Fmaj7)
    chord1 = (np.sin(2 * np.pi * 220 * t) + np.sin(2 * np.pi * 261.63 * t) + np.sin(2 * np.pi * 329.63 * t) + np.sin(2 * np.pi * 493.88 * t)) * 0.10
    chord2 = (np.sin(2 * np.pi * 174.61 * t) + np.sin(2 * np.pi * 220 * t) + np.sin(2 * np.pi * 261.63 * t) + np.sin(2 * np.pi * 329.63 * t)) * 0.10
    cycle = np.sin(2 * np.pi * t / 8.0) ** 2
    pad = chord1 * cycle + chord2 * (1 - cycle)

    # Chill Phonk beat
    for b in range(int(d / (60.0 / bpm))):
        st = int(b * (60.0 / bpm) * SR)
        # Soft Kick on 1 and 3
        if b % 2 == 0:
            kt_len = min(int(SR * 0.25), len(out) - st)
            kt = np.linspace(0, kt_len / SR, kt_len, endpoint=False)
            k = np.sin(2 * np.pi * (50 + 60 * np.exp(-20 * kt)) * kt) * np.exp(-8 * kt) * 0.6
            out[st:st + len(k)] += k
        # Rimshot on 2 and 4
        else:
            rt_len = min(int(SR * 0.12), len(out) - st)
            rt = np.linspace(0, rt_len / SR, rt_len, endpoint=False)
            rim = np.sin(2 * np.pi * 650 * rt) * np.exp(-35 * rt) * 0.35 + _noise(rt_len / SR) * np.exp(-40 * rt) * 0.2
            out[st:st + len(rim)] += rim

    # Vinyl tape crackle
    crackle = _lp(_noise(d), 1800) * 0.08
    bass = np.sin(2 * np.pi * 55.0 * t) * 0.25
    return _fade(np.clip(pad + out + bass + crackle, -1, 1) * 0.85, ms=200)


def bgm_cinematic_epic(d=15.0):
    """Cinematic Epic Braam: Solo Leveling dark fantasy, heavy Taiko war drums & Hans Zimmer brass pulse."""
    t = _t(d)
    out = np.zeros_like(t)

    # Heavy Taiko war drums every 1.5s
    interval = 1.5
    for tk in range(int(d / interval)):
        st = int(tk * interval * SR)
        tt_len = min(int(SR * 0.7), len(out) - st)
        tt = np.linspace(0, tt_len / SR, tt_len, endpoint=False)
        hit = (np.sin(2 * np.pi * 48 * tt) * np.exp(-5 * tt) * 0.8 +
               _lp(_noise(len(tt) / SR), 350) * np.exp(-8 * tt) * 0.45)
        out[st:st + len(hit)] += hit

    # Low Brass Braam Horn swell
    horn_cycle = np.sin(2 * np.pi * t / 6.0) ** 2
    f_horn = 55.0
    horn = (np.sin(2 * np.pi * f_horn * t) +
            0.6 * np.sin(2 * np.pi * f_horn * 2 * t) +
            0.4 * np.sin(2 * np.pi * f_horn * 3 * t)) * horn_cycle * 0.35

    # Sub-bass rumble
    sub = np.sin(2 * np.pi * 38.0 * t) * 0.3
    return _fade(np.clip(out + horn + sub, -1, 1) * 0.88, ms=250)


LIBRARY = {
    "whoosh": whoosh, "impact": impact, "boom": boom, "ding": ding, "pop": pop,
    "click": click, "footsteps": footsteps, "sparkle": sparkle, "magic": magic,
    "heartbeat": heartbeat, "slash": slash, "rumble": rumble, "wind": wind,
    "coin": coin, "splash": splash, "door": door,
    # Manga & Action Additions
    "sword_clash": sword_clash, "energy_charge": energy_charge, "teleport": teleport,
    "level_up": level_up, "shock": shock, "fist_hit": fist_hit,
    "barrier_shatter": barrier_shatter, "monster_roar": monster_roar,
    "aura_flare": aura_flare, "page_turn": page_turn,
}

MUSIC_LIBRARY = {
    "bgm_tension": bgm_tension,
    "bgm_battle": bgm_battle,
    "bgm_mystery": bgm_mystery,
    "bgm_emotional": bgm_emotional,
    "bgm_cyber": bgm_cyber,
    "bgm_peaceful": bgm_peaceful,
    "bgm_brazilian_phonk": bgm_brazilian_phonk,
    "bgm_phonk": bgm_brazilian_phonk,
    "bgm_hardtekk": bgm_hardtekk,
    "bgm_asian_trap": bgm_asian_trap,
    "bgm_lofi_phonk": bgm_lofi_phonk,
    "bgm_cinematic_epic": bgm_cinematic_epic,
}


def render_music(name, duration):
    """Render procedural royalty-free mini audio music for the specified duration."""
    clean_name = name.replace("builtin:", "")
    gen = MUSIC_LIBRARY.get(clean_name, bgm_tension)
    x = gen(d=max(2.0, duration))
    peak = np.max(np.abs(x)) or 1.0
    return (x / peak * 0.85).astype(np.float32)


def render(name):
    if name in MUSIC_LIBRARY:
        return render_music(name, 5.0)
    x = LIBRARY[name]()
    peak = np.max(np.abs(x)) or 1.0
    return (x / peak * 0.9).astype(np.float32)


def write_wav(path, x):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        chunk_size = 500000
        for i in range(0, len(x), chunk_size):
            chunk = np.clip(x[i : i + chunk_size], -1.0, 1.0)
            chunk = (chunk * 32767).astype(np.int16)
            w.writeframes(chunk.tobytes())



if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--render", metavar="OUTDIR")
    a = ap.parse_args()
    if a.list or not a.render:
        print("\n".join(sorted(LIBRARY)))
    if a.render:
        out = Path(a.render)
        out.mkdir(parents=True, exist_ok=True)
        for n in LIBRARY:
            write_wav(out / f"{n}.wav", render(n))
        print(f"wrote {len(LIBRARY)} wavs to {out}")
