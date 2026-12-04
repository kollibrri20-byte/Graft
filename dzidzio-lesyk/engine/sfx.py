"""Бібліотека процедурних звуків (numpy/scipy). Повторно використовується в усіх серіях."""
import wave
from types import SimpleNamespace

import numpy as np
from scipy.signal import butter, lfilter

SR = 44100
rng = np.random.default_rng(1)


def tt(d):
    return np.arange(int(d * SR)) / SR


def env(n, a=0.005, r=0.1):
    e = np.ones(n)
    na, nr = max(1, int(a * SR)), max(1, int(r * SR))
    e[:na] = np.linspace(0, 1, na)
    if nr < n:
        e[-nr:] *= np.linspace(1, 0, nr)
    return e


def lp(x, f, order=2):
    b, a = butter(order, min(f / (SR / 2), 0.99))
    return lfilter(b, a, x)


def hp(x, f, order=2):
    b, a = butter(order, f / (SR / 2), 'high')
    return lfilter(b, a, x)


def bp(x, f1, f2):
    b, a = butter(2, [f1 / (SR / 2), min(f2 / (SR / 2), 0.99)], 'band')
    return lfilter(b, a, x)


def osc_phase(freq):
    return 2 * np.pi * np.cumsum(freq) / SR


def saw(ph):
    return 2 * ((ph / (2 * np.pi)) % 1) - 1


def noise(d):
    return rng.standard_normal(int(d * SR))


def nf(n):
    return 440 * 2 ** ((n - 69) / 12)


# ---------------------------------------------------------------- музика
def accordion(f, d):
    t = tt(d)
    x = sum(saw(2 * np.pi * f * k * t) for k in (1.0, 1.006, 0.997)) / 3
    x = lp(x, 2600) * (1 + 0.15 * np.sin(2 * np.pi * 6 * t))
    return x * env(len(t), 0.02, min(0.08, d / 3))


def bass(f, d):
    t = tt(d)
    x = np.sin(2 * np.pi * f * t) + 0.4 * np.sin(4 * np.pi * f * t)
    return x * np.exp(-t * 5) * env(len(t), 0.004, 0.05)


MEL = [(71, 1), (74, 1), (79, 1), (74, 1), (71, 1), (74, 1), (79, 2),
       (69, 1), (72, 1), (78, 1), (72, 1), (69, 1), (74, 1), (78, 2),
       (81, 1), (78, 1), (74, 1), (72, 1), (69, 1), (71, .5), (72, .5), (74, 2),
       (79, 1), (74, 1), (71, 1), (74, 1), (67, 2), (0, 2)]
CH = ["G", "G", "D", "D", "D", "D", "G", "G"]
CHORDS = {"G": ([43, 38], [55, 59, 62]), "D": ([38, 33], [54, 57, 60])}


def polka(d, seed=0, tempo=132, final=False):
    beat = 60 / tempo
    out = np.zeros(int((d + 2) * SR))

    def put(x, t0):
        i = int(t0 * SR)
        if i >= len(out):
            return
        x = x[:len(out) - i]
        out[i:i + len(x)] += x
    if final:  # пробіжка + фінальний акорд
        for k, n in enumerate([67, 71, 74, 79, 83]):
            put(accordion(nf(n), 0.12) * 0.5, k * 0.09)
        for n in (55, 59, 62, 67, 71):
            put(accordion(nf(n), 2.6) * 0.3, 0.5)
        put(bass(nf(43), 2.0) * 1.2, 0.5)
        for k in range(3):
            put(drum_hit() * 0.5, 0.5 + k * 0.0)
        return out[:int(d * SR)]
    t0 = 0
    bar = 0
    while t0 < d:
        name = CH[bar % 8]
        bs, cs = CHORDS[name]
        for b in range(4):
            tb = t0 + b * beat
            if b % 2 == 0:
                put(bass(nf(bs[(b // 2)]), beat * 0.9) * 0.9, tb)
            else:
                for n in cs:
                    put(accordion(nf(n), beat * 0.45) * 0.22, tb)
            put(hat() * 0.15, tb + beat / 2)
        bar += 1
        t0 += 4 * beat
    tm, i = 0.0, (seed * 3) % len(MEL)
    i = 0
    while tm < d:
        n, l = MEL[i % len(MEL)]
        if n:
            put(accordion(nf(n), l * beat * 0.92) * 0.38, tm)
        tm += l * beat
        i += 1
    return out[:int(d * SR)]


def hat():
    x = hp(noise(0.05), 7000)
    return x * np.exp(-tt(0.05) * 80)


def drum_hit():
    t = tt(0.4)
    return np.sin(2 * np.pi * (60 + 80 * np.exp(-t * 30)) * t) * np.exp(-t * 8)


# ---------------------------------------------------------------- ефекти
def _rooster():
    segs = [(0.12, 600, 700), (0.12, 750, 800), (0.18, 820, 860), (0.55, 900, 600)]
    parts = []
    for d, f0, f1 in segs:
        f = np.linspace(f0, f1, int(d * SR)) * (1 + 0.03 * np.sin(np.arange(int(d * SR)) / SR * 2 * np.pi * 28))
        ph = osc_phase(f)
        x = sum(np.sin(k * ph) / k for k in range(1, 7))
        parts.append(bp(x, 500, 3500) * env(len(f), 0.02, 0.04))
    return np.concatenate(parts) * 0.6


def _bang():
    t = tt(0.5)
    return (lp(noise(0.5), 1500) * np.exp(-t * 18) + np.sin(2 * np.pi * 90 * t) * np.exp(-t * 14)) * 0.8


def _step():
    t = tt(0.12)
    return (lp(noise(0.12), 500) * 0.6 + np.sin(2 * np.pi * 70 * t)) * np.exp(-t * 40)


def _boing():
    t = tt(0.6)
    f = 220 + 160 * np.sin(2 * np.pi * 9 * t) * np.exp(-t * 3) + 200 * t
    return np.sin(osc_phase(f)) * np.exp(-t * 4)


def _thunk(v=1.0):
    t = tt(0.35)
    f = 140 * np.exp(-t * 6) + 50
    return (np.sin(osc_phase(f)) + 0.4 * lp(noise(0.35), 800)) * np.exp(-t * 14) * v


def _whoosh(d=0.4):
    t = tt(d)
    x = noise(d)
    x = np.concatenate([bp(x[i:i + 2205], 300 + 3000 * (i / len(x)), 800 + 4000 * (i / len(x)))
                        for i in range(0, len(x), 2205)])
    return x * np.sin(np.pi * t / d) ** 2 * 0.8


def _crickets(d):
    t = tt(d)
    am = (np.sin(2 * np.pi * 30 * t) > 0.3) * (np.sin(2 * np.pi * 2.5 * t) > 0)
    return np.sin(2 * np.pi * 4300 * t) * am * 0.3 * env(len(t), 0.1, 0.2)


def _tada():
    out = np.zeros(int(1.3 * SR))
    for k, (n, t0) in enumerate(((72, 0), (76, 0.12), (79, 0.24))):
        d = 1.0 - t0
        t = tt(d)
        x = sum(saw(2 * np.pi * nf(n) * h * t) for h in (1, 1.004)) / 2
        x = lp(x, 3000) * np.exp(-t * 2) * env(len(t), 0.01, 0.2)
        i = int(t0 * SR)
        out[i:i + len(x)] += x * 0.5
    return out


def _drumroll(d):
    out = np.zeros(int(d * SR))
    tm = 0
    while tm < d - 0.05:
        n = noise(0.08)
        x = bp(n, 1500, 6000) * np.exp(-tt(0.08) * 50)
        i = int(tm * SR)
        out[i:i + len(x)] += x[:len(out) - i] * (0.4 + 0.6 * tm / d)
        tm += 0.07 - 0.04 * tm / d
    return out


def _bell():
    t = tt(1.8)
    return sum(a * np.sin(2 * np.pi * 1320 * r * t) * np.exp(-t * dk)
               for a, r, dk in ((1, 1, 2.5), (0.5, 2.76, 4), (0.3, 5.4, 6))) * 0.5


def _sad_trombone():
    out = []
    for n, d in ((58, 0.35), (57, 0.35), (56, 0.35), (55, 1.0)):
        t = tt(d)
        f = nf(n - 12) * (1 + (0.02 * np.sin(2 * np.pi * 6 * t) if d > 0.5 else 0))
        x = lp(saw(osc_phase(np.full(len(t), 1.0) * f)), 1200) * env(len(t), 0.03, 0.08)
        out.append(x)
    return np.concatenate(out) * 0.6


def _sting():
    t = tt(1.4)
    x = sum(saw(2 * np.pi * nf(n) * t) for n in (50, 57, 62, 65))
    return lp(x, 1800) * np.exp(-t * 1.8) * env(len(t), 0.01, 0.3) * 0.25


def _click():
    t = tt(0.05)
    return hp(noise(0.05), 2000) * np.exp(-t * 150)


def _drill(d, wind):
    total = d + wind
    t = tt(total)
    u = np.clip(t / d, 0, 1)
    f = 120 + 900 * u ** 2
    f = np.where(t > d, (120 + 900) * np.exp(-(t - d) * 3) + 40, f)
    ph = osc_phase(f)
    x = saw(ph) * 0.5 + np.sin(2 * ph) * 0.3 + 0.25 * lp(noise(total), 3000) * (0.3 + u)
    rattle = (np.sin(2 * np.pi * 23 * t) > 0.7) * lp(noise(total), 1200) * u * 0.6
    return lp(x + rattle, 5000) * env(len(t), 0.05, 0.4) * 0.7


def _launch():
    t = tt(0.9)
    f = 200 + 1500 * t
    return (np.sin(osc_phase(f)) * 0.5 + _whoosh(0.9)) * np.exp(-t * 2)


def _birds(d):
    out = np.zeros(int(d * SR))
    for t0 in (0.2, 0.45, 1.3, 1.5, 2.2):
        tc = tt(0.12)
        f = 3200 + 1500 * np.sin(np.pi * tc / 0.12)
        x = np.sin(osc_phase(f)) * np.sin(np.pi * tc / 0.12)
        i = int(t0 * SR)
        out[i:i + len(x)] += x * 0.5
    return out


def _whistle(d):
    t = tt(d)
    f = 2200 - 1500 * (t / d)
    return np.sin(osc_phase(f)) * env(len(t), 0.05, 0.05) * 0.5


def _splat():
    t = tt(0.6)
    x = lp(noise(0.6), 900) * np.exp(-t * 10) * 1.2
    x += np.sin(osc_phase(300 * np.exp(-t * 6) + 60)) * np.exp(-t * 8)
    return x


def _bonk():
    t = tt(0.8)
    x = np.sin(osc_phase(700 * np.exp(-t * 2) + 200)) * np.exp(-t * 6)
    x += hp(noise(0.8), 1500) * np.exp(-t * 60) * 0.5
    return x


def _tweety(d):
    out = np.zeros(int(d * SR))
    for k in range(int(d / 0.35)):
        tc = tt(0.1)
        x = np.sin(osc_phase(2600 + 900 * np.sin(np.pi * tc / 0.1))) * np.sin(np.pi * tc / 0.1)
        i = int(k * 0.35 * SR)
        out[i:i + len(x)] += x * 0.4
    return out


def _glass():
    t = tt(0.7)
    x = hp(noise(0.7), 3000) * np.exp(-t * 7)
    x += sum(np.sin(2 * np.pi * f * t) * np.exp(-t * 9) for f in (2900, 4100, 5300)) * 0.2
    return x


sfx = SimpleNamespace(rooster=_rooster, bang=_bang, step=_step, boing=_boing, thunk=_thunk,
                      whoosh=_whoosh, crickets=_crickets, tada=_tada, drumroll=_drumroll,
                      bell=_bell, sad_trombone=_sad_trombone, sting=_sting, click=_click,
                      drill=_drill, launch=_launch, birds=_birds, whistle=_whistle,
                      splat=_splat, bonk=_bonk, tweety=_tweety, glass_crash=_glass)


class Mixer:
    def __init__(self, dur):
        self.buf = np.zeros((int(dur * SR), 2))

    def add(self, x, t0, vol=1.0, pan=0.0, fade=0.0):
        x = np.asarray(x, float) * vol
        if fade > 0:
            x = x * env(len(x), fade, fade)
        i = int(t0 * SR)
        if i >= len(self.buf):
            return
        x = x[:len(self.buf) - i]
        self.buf[i:i + len(x), 0] += x * (1 - max(pan, 0))
        self.buf[i:i + len(x), 1] += x * (1 + min(pan, 0))

    def write(self, path):
        y = self.buf / max(1e-6, np.abs(self.buf).max()) * 0.89
        with wave.open(path, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((y * 32767).astype(np.int16).tobytes())
