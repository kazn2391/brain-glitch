# Brain Glitch - telifsiz, koddan uretilen ses (ambient pad + tik + gecis efekti)
import wave

import numpy as np

SR = 44100


def _env(n, attack, release):
    e = np.ones(n, np.float32)
    a, r = int(attack * SR), int(release * SR)
    if a:
        e[:a] = np.linspace(0, 1, a, dtype=np.float32)
    if r:
        e[-r:] *= np.linspace(1, 0, r, dtype=np.float32)
    return e


def _add(buf, start, sig):
    i = int(start * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[:j - i]


def build_audio(path, duration, events, seed=0):
    rng = np.random.default_rng(seed)
    n = int(duration * SR)
    t = np.arange(n, dtype=np.float32) / SR
    out = np.zeros(n, np.float32)

    # ambient pad (her video farkli ton ve akor)
    root = float(rng.choice([98.0, 110.0, 116.54, 123.47, 130.81, 146.83]))
    chord = rng.choice([[1, 1.25, 1.5, 2], [1, 1.2, 1.5, 2], [1, 1.335, 1.5, 2.0], [1, 1.5, 2, 2.5]])
    for k, ratio in enumerate(chord):
        f = root * ratio
        lfo = 1 + 0.004 * np.sin(2 * np.pi * (0.1 + 0.05 * k) * t)
        amp = 0.05 / (1 + 0.35 * k)
        out += amp * np.sin(2 * np.pi * f * t * lfo + rng.uniform(0, 6.28))
        out += amp * 0.4 * np.sin(2 * np.pi * f * 2.003 * t + rng.uniform(0, 6.28))
    trem = 0.75 + 0.25 * np.sin(2 * np.pi * 0.18 * t)
    out *= trem * _env(n, 1.5, 1.8)

    # efektler
    for tm, kind in events:
        if kind in ("tick", "tick_hi"):
            f = 1400 if kind == "tick" else 1900
            L = int(0.06 * SR)
            tt = np.arange(L, dtype=np.float32) / SR
            _add(out, tm, 0.18 * np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.012))
        elif kind == "switch":
            L = int(0.5 * SR)
            noise = rng.standard_normal(L).astype(np.float32)
            noise = np.convolve(noise, np.ones(30, np.float32) / 30, mode="same")
            sw = noise * np.linspace(0, 1, L, dtype=np.float32) ** 2 * 0.5
            _add(out, max(0, tm - 0.5), sw)
            L = int(2.5 * SR)
            tt = np.arange(L, dtype=np.float32) / SR
            bell = sum(a * np.sin(2 * np.pi * f * tt) for f, a in
                       [(880, 0.22), (1320, 0.1), (1760, 0.06), (2640, 0.03)])
            _add(out, tm, bell * np.exp(-tt / 0.7))
        elif kind == "reveal":
            L = int(1.6 * SR)
            tt = np.arange(L, dtype=np.float32) / SR
            for d, f in enumerate([659.25, 783.99, 1046.5]):
                seg = 0.14 * np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.45)
                _add(out, tm + d * 0.09, seg)

    peak = float(np.max(np.abs(out))) or 1.0
    out = out / peak * 0.85
    pcm = (out * 32767).astype(np.int16)
    stereo = np.repeat(pcm[:, None], 2, axis=1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(stereo.tobytes())
