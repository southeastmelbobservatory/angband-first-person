#!/usr/bin/env python3
"""Generate 10 deterministic CC0 medieval dungeon WAV sound effects for Angband: First Person.

Uses Python 3 standard library only (wave, math, struct, random) — zero external dependencies.
Output format: 22050 Hz, 16-bit signed PCM mono WAV (directly importable by Unreal Engine 5.x).
"""

import math
import random
import struct
import wave
from pathlib import Path

SR = 22050


def _write_wav(out_path: Path, samples: list[float]) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    peak = max((abs(s) for s in samples), default=1.0)
    scale = 0.88 / max(peak, 1e-6) if peak > 0.88 else 1.0
    pcm = bytearray()
    for s in samples:
        v = max(-1.0, min(1.0, s * scale))
        pcm += struct.pack("<h", int(v * 32767.0))
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(bytes(pcm))


def _lp_filter(samples: list[float], cutoff_hz: float) -> list[float]:
    rc = 1.0 / (2.0 * math.pi * max(20.0, cutoff_hz))
    dt = 1.0 / SR
    alpha = dt / (rc + dt)
    out = []
    y = 0.0
    for x in samples:
        y += alpha * (x - y)
        out.append(y)
    return out


def _hp_filter(samples: list[float], cutoff_hz: float) -> list[float]:
    rc = 1.0 / (2.0 * math.pi * max(20.0, cutoff_hz))
    dt = 1.0 / SR
    alpha = rc / (rc + dt)
    out = []
    y = 0.0
    prev_x = 0.0
    for x in samples:
        y = alpha * (y + x - prev_x)
        prev_x = x
        out.append(y)
    return out


def gen_door_open(out_path: Path) -> None:
    """Heavy oak door iron latch clank followed by low wood hinge creak."""
    rng = random.Random(101)
    n = int(SR * 0.50)
    buf = [0.0] * n
    # Iron latch click (0.00..0.09s)
    for i in range(int(SR * 0.09)):
        t = i / SR
        env = math.exp(-t * 48.0)
        metal = (
            math.sin(2.0 * math.pi * 640.0 * t) * 0.45
            + math.sin(2.0 * math.pi * 1190.0 * t) * 0.30
            + (rng.random() * 2.0 - 1.0) * 0.35
        )
        buf[i] += metal * env * 0.72
    # Slow timber creak (0.06..0.48s)
    phase = 0.0
    for i in range(int(SR * 0.06), n):
        t = (i - int(SR * 0.06)) / SR
        dur = 0.42
        u = min(1.0, t / dur)
        env = math.sin(u * math.pi) * (1.0 - 0.35 * u)
        freq = 115.0 + 48.0 * math.sin(u * math.pi * 1.4) + 18.0 * math.sin(t * 26.0)
        phase += 2.0 * math.pi * freq / SR
        creak = (
            math.sin(phase) * 0.55
            + math.sin(phase * 2.03) * 0.28
            + math.sin(phase * 3.07) * 0.14
            + (rng.random() * 2.0 - 1.0) * 0.12
        )
        # Grain stick-slip modulation
        stick = 0.55 + 0.45 * math.sin(t * 52.0 + math.sin(t * 17.0) * 2.0)
        buf[i] += creak * env * stick * 0.65
    _write_wav(out_path, _lp_filter(buf, 2800.0))


def gen_stairs(out_path: Path) -> None:
    """Four echoing boot steps descending/ascending stone steps."""
    rng = random.Random(202)
    n = int(SR * 0.68)
    buf = [0.0] * n
    step_times = (0.02, 0.17, 0.33, 0.49)
    for idx, st in enumerate(step_times):
        start = int(st * SR)
        pitch = 1.0 - idx * 0.06
        for i in range(int(SR * 0.16)):
            pos = start + i
            if pos >= n:
                break
            t = i / SR
            thud = math.sin(2.0 * math.pi * (95.0 * pitch) * t * math.exp(-t * 8.0)) * math.exp(-t * 28.0)
            grit = (rng.random() * 2.0 - 1.0) * math.exp(-t * 36.0) * 0.45
            buf[pos] += (thud * 0.72 + grit) * (0.95 - idx * 0.12)
    # Soft stone hall echo
    delay = int(SR * 0.085)
    for i in range(delay, n):
        buf[i] += buf[i - delay] * 0.34
    _write_wav(out_path, _lp_filter(buf, 2400.0))


def gen_pickup(out_path: Path) -> None:
    """Crisp leather satchel rustle with soft brass buckle tap."""
    rng = random.Random(303)
    n = int(SR * 0.24)
    raw = [(rng.random() * 2.0 - 1.0) for _ in range(n)]
    rustle = _hp_filter(_lp_filter(raw, 3600.0), 650.0)
    buf = [0.0] * n
    for i in range(n):
        t = i / SR
        env = math.sin(min(1.0, t / 0.22) * math.pi) * math.exp(-t * 7.0)
        chime = math.sin(2.0 * math.pi * 880.0 * t) * math.exp(-t * 26.0) * 0.25
        chime += math.sin(2.0 * math.pi * 1320.0 * t) * math.exp(-t * 30.0) * 0.16
        buf[i] = rustle[i] * env * 0.85 + chime
    _write_wav(out_path, buf)


def gen_gold_pickup(out_path: Path) -> None:
    """Bright metallic gold coin clink cascade."""
    n = int(SR * 0.38)
    buf = [0.0] * n
    clinks = [
        (0.00, 2640.0, 0.55),
        (0.045, 3136.0, 0.50),
        (0.095, 3520.0, 0.48),
        (0.145, 4186.0, 0.40),
    ]
    for st, freq, amp in clinks:
        start = int(st * SR)
        for i in range(n - start):
            t = i / SR
            env = math.exp(-t * 16.0)
            s = (
                math.sin(2.0 * math.pi * freq * t) * 0.55
                + math.sin(2.0 * math.pi * freq * 1.48 * t) * 0.28
                + math.sin(2.0 * math.pi * freq * 2.13 * t) * 0.17
            )
            buf[start + i] += s * env * amp
    _write_wav(out_path, buf)


def gen_spell_cast(out_path: Path) -> None:
    """Shimmering arcane chord swell + airy magical whoosh."""
    rng = random.Random(404)
    n = int(SR * 0.48)
    noise = _lp_filter([rng.random() * 2.0 - 1.0 for _ in range(n)], 2200.0)
    buf = [0.0] * n
    chord = (523.25, 659.25, 783.99, 1046.50, 1567.98)
    for i in range(n):
        t = i / SR
        u = t / 0.48
        whoosh_env = math.sin(u * math.pi) ** 1.3
        tone_env = (1.0 - math.exp(-t * 32.0)) * math.exp(-t * 5.2)
        shimmer = 0.0
        for k, f0 in enumerate(chord):
            freq = f0 * (1.0 + 0.06 * u + 0.012 * math.sin(t * (14.0 + k * 3.0)))
            shimmer += math.sin(2.0 * math.pi * freq * t) * (0.28 / (1.0 + k * 0.35))
        buf[i] = shimmer * tone_env * 0.80 + noise[i] * whoosh_env * 0.36
    _write_wav(out_path, buf)


def gen_potion_quaff(out_path: Path) -> None:
    """Cork pop followed by three bubbly potion gulps."""
    rng = random.Random(505)
    n = int(SR * 0.46)
    buf = [0.0] * n
    # Soft cork pop at 0.01s
    for i in range(int(SR * 0.05)):
        t = i / SR
        f = 320.0 + 480.0 * math.exp(-t * 60.0)
        buf[i] += math.sin(2.0 * math.pi * f * t) * math.exp(-t * 55.0) * 0.65
    # 3 glug-glug liquid bubbles
    for idx, st in enumerate((0.06, 0.18, 0.30)):
        start = int(st * SR)
        dur = 0.11
        for i in range(int(SR * dur)):
            pos = start + i
            if pos >= n:
                break
            t = i / SR
            u = t / dur
            env = math.sin(u * math.pi)
            freq = (240.0 + idx * 35.0) + 290.0 * (u ** 1.5)
            bub = math.sin(2.0 * math.pi * freq * t) * 0.65 + (rng.random() * 2.0 - 1.0) * 0.10
            buf[pos] += bub * env * 0.62
    _write_wav(out_path, _lp_filter(buf, 2600.0))


def gen_scroll_read(out_path: Path) -> None:
    """Crisp parchment unfurl rustle blending into a mystical whispered rune chime."""
    rng = random.Random(606)
    n = int(SR * 0.48)
    raw = [rng.random() * 2.0 - 1.0 for _ in range(n)]
    paper = _hp_filter(_lp_filter(raw, 4800.0), 1100.0)
    buf = [0.0] * n
    for i in range(n):
        t = i / SR
        p_env = math.exp(-t * 8.5) * (0.6 + 0.4 * math.sin(t * 42.0))
        c_env = max(0.0, t - 0.08) * math.exp(-max(0.0, t - 0.08) * 6.5) * 4.5
        chime = (
            math.sin(2.0 * math.pi * 698.46 * t) * 0.42
            + math.sin(2.0 * math.pi * 1046.5 * t) * 0.32
            + math.sin(2.0 * math.pi * 1396.9 * t) * 0.22
        )
        buf[i] = paper[i] * p_env * 0.78 + chime * c_env * 0.55
    _write_wav(out_path, buf)


def gen_level_up(out_path: Path) -> None:
    """Heroic medieval brass & bell fifth/octave level-up fanfare."""
    n = int(SR * 0.96)
    buf = [0.0] * n
    notes = [
        (0.00, 0.16, 440.00),  # A4
        (0.14, 0.16, 554.37),  # C#5
        (0.28, 0.18, 659.25),  # E5
        (0.44, 0.50, 880.00),  # A5
    ]
    for st, dur, freq in notes:
        start = int(st * SR)
        length = int(dur * SR)
        for i in range(length):
            pos = start + i
            if pos >= n:
                break
            t = i / SR
            env = (1.0 - math.exp(-t * 45.0)) * math.exp(-t * (2.6 if dur > 0.3 else 5.5))
            # Warm horn + bell overtone blend
            s = (
                math.sin(2.0 * math.pi * freq * t) * 0.52
                + math.sin(2.0 * math.pi * freq * 2.0 * t) * 0.26
                + math.sin(2.0 * math.pi * freq * 3.0 * t) * 0.12
                + math.sin(2.0 * math.pi * freq * 0.5 * t) * 0.22
            )
            buf[pos] += s * env * 0.65
    _write_wav(out_path, _lp_filter(buf, 4200.0))


def gen_trap_trigger(out_path: Path) -> None:
    """Sharp iron trap spring snap + stone impact."""
    rng = random.Random(707)
    n = int(SR * 0.32)
    buf = [0.0] * n
    for i in range(n):
        t = i / SR
        snap = (
            math.sin(2.0 * math.pi * (1420.0 * math.exp(-t * 14.0)) * t) * 0.55
            + math.sin(2.0 * math.pi * 2380.0 * t) * 0.30
            + (rng.random() * 2.0 - 1.0) * 0.55
        ) * math.exp(-t * 24.0)
        thud = math.sin(2.0 * math.pi * 110.0 * t) * math.exp(-t * 18.0) * 0.50
        buf[i] = snap * 0.72 + thud
    _write_wav(out_path, buf)


def gen_ambient_dungeon(out_path: Path) -> None:
    """Seamless 6.0-second subterranean cavern air resonance + distant soft water drop."""
    rng = random.Random(808)
    dur = 6.0
    n = int(SR * dur)
    raw = [rng.random() * 2.0 - 1.0 for _ in range(n)]
    wind = _lp_filter(raw, 180.0)
    # Make strictly periodic via crossfade wrap so UE looping has zero seam click
    fade = int(SR * 0.40)
    for i in range(fade):
        w = i / float(fade)
        wind[i] = wind[i] * w + wind[n - fade + i] * (1.0 - w)

    buf = [0.0] * n
    # Integer cycle counts over 6.0s guarantee mathematically seamless loop
    for i in range(n):
        t = i / SR
        drone = (
            math.sin(2.0 * math.pi * (48.0) * t) * 0.14
            + math.sin(2.0 * math.pi * (72.0) * t) * 0.08
        ) * (0.75 + 0.25 * math.sin(2.0 * math.pi * (1.0 / dur) * t))
        swell = 0.72 + 0.28 * math.sin(2.0 * math.pi * (2.0 / dur) * t)
        buf[i] = wind[i] * swell * 0.85 + drone * 0.45

    # One subtle distant cavern water droplet at t=3.2s
    drop_start = int(SR * 3.2)
    for i in range(int(SR * 0.12)):
        t = i / SR
        f = 760.0 + 980.0 * (t / 0.12)
        env = math.sin(min(1.0, t / 0.12) * math.pi) * math.exp(-t * 24.0)
        buf[drop_start + i] += math.sin(2.0 * math.pi * f * t) * env * 0.20

    _write_wav(out_path, buf)


def gen_bone_hit(out_path: Path) -> None:
    """Crisp hollow skeletal bone clack + brittle impact."""
    rng = random.Random(901)
    n = int(SR * 0.22)
    raw = [rng.random() * 2.0 - 1.0 for _ in range(n)]
    crisp = _lp_filter(raw, 2800.0)
    buf = [0.0] * n
    for i in range(n):
        t = i / SR
        # Dual woody/hollow resonant modes (skeleton rib/femur impact)
        clack = (
            math.sin(2.0 * math.pi * 680.0 * t) * 0.45
            + math.sin(2.0 * math.pi * 1190.0 * t) * 0.35
            + math.sin(2.0 * math.pi * 1840.0 * t) * 0.20
        ) * math.exp(-t * 34.0)
        rattle = crisp[i] * math.exp(-t * 26.0) * 0.45
        # Secondary tiny bone bounce at 55ms
        t2 = max(0.0, t - 0.055)
        bounce = (
            math.sin(2.0 * math.pi * 920.0 * t2) * math.exp(-t2 * 48.0) * 0.32
            if t >= 0.055
            else 0.0
        )
        buf[i] = clack + rattle + bounce
    _write_wav(out_path, buf)


def gen_bone_death(out_path: Path) -> None:
    """Cascading skeletal collapse: bones rattling and clattering onto stone flagstones."""
    rng = random.Random(902)
    n = int(SR * 0.58)
    raw = [rng.random() * 2.0 - 1.0 for _ in range(n)]
    noise = _lp_filter(raw, 2600.0)
    buf = [0.0] * n
    hits = [
        (0.00, 620.0, 1.00),
        (0.05, 980.0, 0.85),
        (0.11, 740.0, 0.78),
        (0.18, 1280.0, 0.65),
        (0.24, 540.0, 0.62),
        (0.32, 1060.0, 0.45),
        (0.40, 840.0, 0.30),
    ]
    for st, freq, amp in hits:
        s0 = int(st * SR)
        for i in range(int(SR * 0.14)):
            pos = s0 + i
            if pos >= n:
                break
            t = i / SR
            env = math.exp(-t * 36.0) * amp
            tone = (
                math.sin(2.0 * math.pi * freq * t) * 0.55
                + math.sin(2.0 * math.pi * (freq * 1.62) * t) * 0.30
                + noise[pos] * 0.35
            )
            buf[pos] += tone * env * 0.58
    _write_wav(out_path, buf)


def gen_magic_hit(out_path: Path) -> None:
    """Crackling elemental/arcane energy disruption impact."""
    rng = random.Random(903)
    n = int(SR * 0.28)
    raw = [rng.random() * 2.0 - 1.0 for _ in range(n)]
    spark = _lp_filter(raw, 3600.0)
    buf = [0.0] * n
    for i in range(n):
        t = i / SR
        f = 980.0 * math.exp(-t * 4.5) + 260.0
        env = (1.0 - math.exp(-t * 90.0)) * math.exp(-t * 14.0)
        ring = (
            math.sin(2.0 * math.pi * f * t) * 0.48
            + math.sin(2.0 * math.pi * (f * 1.5) * t + math.sin(2.0 * math.pi * 42.0 * t) * 1.8) * 0.34
        )
        buf[i] = (ring + spark[i] * 0.32) * env
    _write_wav(out_path, buf)


def gen_magic_death(out_path: Path) -> None:
    """Arcane implosion with descending harmonic shimmer & dissipating mist."""
    rng = random.Random(904)
    n = int(SR * 0.56)
    raw = [rng.random() * 2.0 - 1.0 for _ in range(n)]
    mist = _lp_filter(raw, 2200.0)
    buf = [0.0] * n
    for i in range(n):
        t = i / SR
        env = (1.0 - math.exp(-t * 38.0)) * math.exp(-t * 5.2)
        f1 = 760.0 * math.exp(-t * 2.4) + 140.0
        f2 = 1140.0 * math.exp(-t * 3.0) + 210.0
        shimmer = (
            math.sin(2.0 * math.pi * f1 * t) * 0.44
            + math.sin(2.0 * math.pi * f2 * t) * 0.32
            + math.sin(2.0 * math.pi * 92.0 * t) * math.exp(-t * 9.0) * 0.42
        )
        buf[i] = (shimmer + mist[i] * 0.30) * env
    _write_wav(out_path, buf)


def gen_roar_death(out_path: Path) -> None:
    """Deep cavernous monstrous roar collapsing into low subterranean growl."""
    rng = random.Random(905)
    n = int(SR * 0.72)
    raw = [rng.random() * 2.0 - 1.0 for _ in range(n)]
    gravel = _lp_filter(raw, 520.0)
    buf = [0.0] * n
    for i in range(n):
        t = i / SR
        env = (1.0 - math.exp(-t * 22.0)) * math.exp(-t * 3.6)
        # Falling vocal fundamental 135 Hz -> 52 Hz with coarse formant modulation
        f = 52.0 + 88.0 * math.exp(-t * 3.2)
        fm = math.sin(2.0 * math.pi * 24.0 * t) * 2.2
        roar = (
            math.sin(2.0 * math.pi * f * t + fm) * 0.48
            + math.sin(2.0 * math.pi * (f * 2.02) * t + fm * 0.6) * 0.30
            + math.sin(2.0 * math.pi * (f * 3.05) * t) * 0.16
        )
        buf[i] = (roar * 0.72 + gravel[i] * 0.52) * env
    _write_wav(out_path, _lp_filter(buf, 1600.0))


def gen_undead_hurt(out_path: Path) -> None:
    """Chilling hollow spectral hiss & ghostly vocal rasp."""
    rng = random.Random(906)
    n = int(SR * 0.30)
    raw = [rng.random() * 2.0 - 1.0 for _ in range(n)]
    hiss = _lp_filter(raw, 2400.0)
    buf = [0.0] * n
    for i in range(n):
        t = i / SR
        env = (1.0 - math.exp(-t * 45.0)) * math.exp(-t * 10.5)
        f = 460.0 + 180.0 * math.sin(2.0 * math.pi * 6.5 * t)
        wail = (
            math.sin(2.0 * math.pi * f * t) * 0.42
            + math.sin(2.0 * math.pi * (f * 1.49) * t) * 0.28
        )
        buf[i] = (wail * 0.62 + hiss[i] * 0.55) * env
    _write_wav(out_path, buf)


def gen_undead_death(out_path: Path) -> None:
    """Haunting descending ethereal wail fading into cold dungeon air."""
    rng = random.Random(907)
    n = int(SR * 0.66)
    raw = [rng.random() * 2.0 - 1.0 for _ in range(n)]
    breath = _lp_filter(raw, 1500.0)
    buf = [0.0] * n
    for i in range(n):
        t = i / SR
        env = (1.0 - math.exp(-t * 18.0)) * math.exp(-t * 4.2)
        f = 580.0 * math.exp(-t * 2.2) + 120.0
        vib = math.sin(2.0 * math.pi * 7.5 * t) * 1.4
        wail = (
            math.sin(2.0 * math.pi * f * t + vib) * 0.46
            + math.sin(2.0 * math.pi * (f * 1.505) * t - vib * 0.5) * 0.30
            + math.sin(2.0 * math.pi * (f * 2.01) * t) * 0.16
        )
        buf[i] = (wail * 0.68 + breath[i] * 0.46) * env
    _write_wav(out_path, buf)


def generate_all(raw_root: Path) -> int:
    audio_dir = raw_root / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    gen_door_open(audio_dir / "abfp_door_open.wav")
    gen_stairs(audio_dir / "abfp_stairs.wav")
    gen_pickup(audio_dir / "abfp_pickup.wav")
    gen_gold_pickup(audio_dir / "abfp_gold_pickup.wav")
    gen_spell_cast(audio_dir / "abfp_spell_cast.wav")
    gen_potion_quaff(audio_dir / "abfp_potion_quaff.wav")
    gen_scroll_read(audio_dir / "abfp_scroll_read.wav")
    gen_level_up(audio_dir / "abfp_level_up.wav")
    gen_trap_trigger(audio_dir / "abfp_trap_trigger.wav")
    gen_ambient_dungeon(audio_dir / "abfp_ambient_dungeon.wav")
    gen_bone_hit(audio_dir / "abfp_bone_hit.wav")
    gen_bone_death(audio_dir / "abfp_bone_death.wav")
    gen_magic_hit(audio_dir / "abfp_magic_hit.wav")
    gen_magic_death(audio_dir / "abfp_magic_death.wav")
    gen_roar_death(audio_dir / "abfp_roar_death.wav")
    gen_undead_hurt(audio_dir / "abfp_undead_hurt.wav")
    gen_undead_death(audio_dir / "abfp_undead_death.wav")
    return 17


if __name__ == "__main__":
    repo = Path(__file__).resolve().parent.parent
    n = generate_all(repo / "assets" / "raw")
    print(f"Generated {n} bespoke dungeon audio WAV files.")
