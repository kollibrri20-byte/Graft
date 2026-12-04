"""Звук серії 2: музика за станом бітів + ефекти + голоси (якщо є в TL)."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from engine.sfx import SR, Mixer, bp, env, hp, lp, nf, noise, osc_phase, polka, saw, sfx, tt  # noqa: E402

rng = np.random.default_rng(7)


def clipper(d=1.6):
    t = tt(d)
    x = saw(2 * np.pi * 118 * t) * 0.6 + np.sign(np.sin(2 * np.pi * 236 * t)) * 0.2
    x = bp(x + 0.15 * noise(d), 150, 3000)
    return x * env(len(t), 0.03, 0.08) * 0.6


def ding():
    t = tt(0.9)
    x = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * k) for f, k in ((1568, 5), (2093, 6), (3136, 9)))
    return x * 0.4


def donation():
    out = np.zeros(int(1.0 * SR))
    for i, n in enumerate((76, 79, 83, 88)):
        t = tt(0.5)
        s = (np.sin(2 * np.pi * nf(n) * t) + 0.3 * np.sin(4 * np.pi * nf(n) * t)) * np.exp(-t * 7)
        a = int(i * 0.09 * SR)
        out[a:a + len(s)] += s[:len(out) - a]
    return out * 0.45


def scratch():
    t = tt(0.45)
    f = 300 + 1600 * np.abs(np.sin(2 * np.pi * 3.3 * t))
    x = bp(noise(0.45), 200, 4000) * 0.4 + saw(osc_phase(f)) * 0.3
    return x * env(len(t), 0.005, 0.05)


def boom():
    t = tt(1.4)
    x = np.sin(osc_phase(70 * np.exp(-t * 2) + 30)) * np.exp(-t * 2.5)
    return x + lp(noise(1.4), 400) * np.exp(-t * 6) * 0.4


def crack():
    t = tt(0.35)
    x = hp(noise(0.35), 1200) * np.exp(-t * 25) + lp(noise(0.35), 500) * np.exp(-t * 10) * 0.5
    return x * 0.8


def tension(d=2.6):
    t = tt(d)
    x = sum(np.sin(2 * np.pi * f * t) for f in (55, 58.3, 110.5))
    x += 0.3 * np.sin(2 * np.pi * 880 * t + 2 * np.sin(2 * np.pi * 5 * t))
    return x * np.linspace(0.1, 1, len(t)) * env(len(t), 0.2, 0.2) * 0.3


def scream():
    t = tt(1.0)
    f = 700 + 300 * np.sin(2 * np.pi * 7 * t) + 400 * t
    x = saw(osc_phase(f))
    return bp(x, 500, 3500) * env(len(t), 0.02, 0.3) * 0.4


def thud():
    t = tt(0.5)
    return np.sin(osc_phase(90 * np.exp(-t * 6) + 40)) * np.exp(-t * 9) + lp(noise(0.5), 300) * np.exp(-t * 14)


def spin():
    t = tt(0.8)
    return np.sin(osc_phase(300 + 1500 * t)) * env(len(t), 0.05, 0.2) * 0.3


def laugh():
    out = np.zeros(int(1.6 * SR))
    for k in range(7):
        t = tt(0.16)
        s = saw(osc_phase(np.full(len(t), 210 - k * 6))) * np.sin(np.pi * np.linspace(0, 1, len(t)))
        a = int(k * 0.2 * SR)
        out[a:a + len(s)] += bp(s, 300, 2500)
    return out * 0.35


def splash():
    t = tt(0.9)
    return bp(noise(0.9), 300, 6000) * (np.exp(-t * 5) + 0.3 * np.exp(-((t - 0.25) * 8) ** 2)) * 0.6


def snap():
    t = tt(0.15)
    return hp(noise(0.15), 2500) * np.exp(-t * 60)


def grunt():
    t = tt(0.4)
    x = saw(osc_phase(130 - 30 * t))
    return lp(x, 900) * np.sin(np.pi * np.linspace(0, 1, len(t))) * 0.4


def fall():
    t = tt(0.6)
    return np.sin(osc_phase(1400 * np.exp(-t * 3) + 150)) * 0.25 + sfx.whoosh(0.6)[:len(t)] * 0.5


def siren(d=2.6):
    t = tt(d)
    f = 700 + 250 * np.sign(np.sin(2 * np.pi * 1.5 * t))
    x = saw(osc_phase(f))
    return lp(x, 2500) * env(len(t), 0.3, 0.4) * np.linspace(0.3, 1, len(t)) * 0.3


def shutter():
    t = tt(0.25)
    a = hp(noise(0.05), 2000) * np.exp(-tt(0.05) * 80)
    x = np.zeros(len(t))
    x[:len(a)] += a
    x[int(0.08 * SR):int(0.08 * SR) + len(a)] += a * 0.8
    return x


def cheer(d=2.2):
    t = tt(d)
    x = bp(noise(d), 400, 3500) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * t) ** 2)
    for k in range(12):
        a = rng.uniform(0, d - 0.4)
        w = sfx.whistle(0.3) if k % 4 == 0 else np.zeros(1)
        i = int(a * SR)
        x[i:i + len(w)] += w[:len(x) - i] * 0.3
    return x * env(len(t), 0.1, 0.5) * 0.7


def soft_pad(d):
    t = tt(d)
    x = np.zeros(len(t))
    chords = [(57, 60, 64), (53, 57, 60), (55, 59, 62), (52, 55, 59)]
    seg = len(t) // max(1, int(d / 2.4))
    for i in range(0, len(t), max(seg, 1)):
        ch = chords[(i // max(seg, 1)) % 4]
        n = min(seg, len(t) - i)
        if n < int(0.9 * SR):  # хвостик коротший за фейди — пропускаємо
            break
        tt_ = np.arange(n) / SR
        x[i:i + n] += sum(np.sin(2 * np.pi * nf(c) * tt_) for c in ch) * env(n, 0.4, 0.4)
    return lp(x, 1500) * 0.25


FX = dict(clipper=lambda: clipper(1.6), ding=ding, scratch=scratch, boom=boom, crack=crack,
          tension=lambda: tension(2.6), scream=scream, thud=thud, spin=spin, laugh=laugh, splash=splash,
          snap=snap, grunt=grunt, fall=fall, boing=sfx.boing, siren=lambda: siren(2.6), shutter=shutter,
          cheer=lambda: cheer(2.2), crickets=lambda: sfx.crickets(2.4), sting=sfx.sting,
          whoosh=lambda: sfx.whoosh(0.4))


def build_audio(path, TL, dur):
    m = Mixer(dur + 0.5)
    # музика: зливаємо послідовні біти з однаковим music у сегменти
    segs = []
    for e in TL:
        mu = e["music"]
        if segs and segs[-1][0] == mu:
            segs[-1][2] = e["t1"]
        else:
            segs.append([mu, e["t0"], e["t1"]])
    voiced = any("voice" in e for e in TL)
    for mu, a, b in segs:
        d = b - a + 0.15
        if mu == "polka":
            m.add(polka(d, seed=int(a)), a, 0.09 if voiced else 0.22, fade=0.3)
        elif mu == "soft":
            m.add(soft_pad(d), a, 0.5, fade=0.5)
        elif mu == "tension":
            m.add(tension(d), a, 0.5, fade=0.3)
        elif mu == "final":
            m.add(polka(d, seed=3, tempo=152, final=True), a, 0.45, fade=0.05)
    for e in TL:
        if "voice" in e:
            m.add(e["voice"], e["t0"] + 0.05, 1.0)
        for name, dt in e.get("sfx") or []:
            vol = 0.35 if name in ("clipper", "tension", "siren", "crickets") else 0.6
            if name == "clipper" and e.get("shave"):
                m.add(clipper(e["t1"] - e["t0"]), e["t0"] + dt, 0.4)
                continue
            m.add(FX[name](), e["t0"] + dt, vol)
        if e.get("subscribe"):
            d = e["t1"] - e["t0"]
            m.add(sfx.click(), e["t0"] + d * 0.45, 0.5)
        if e.get("don"):
            m.add(donation(), e["t0"], 0.55)
        if e.get("shake"):
            m.add(thud(), e["t0"], 0.25)
        # кліпер гуде весь час, поки він у кадрі увімкнений
        if "clipper" in (e.get("fx") or []) and not any(n == "clipper" for n, _ in e.get("sfx") or []):
            m.add(clipper(e["t1"] - e["t0"] + 0.15), e["t0"], 0.12)
        if e.get("chat"):
            for i in range(len(e["chat"])):
                m.add(sfx.click(), e["t0"] + 0.4 + i * 0.55, 0.15)
        if e.get("title") or e.get("cam") and e is not TL[0]:
            pass
    # переходи між камерами — легкий whoosh на зміні локації
    prev = None
    for e in TL:
        c = e["cam"][0] if e.get("cam") else None
        if prev and c and c != prev and ({c, prev} & {"creek", "bus", "police", "oak_up"}):
            m.add(sfx.whoosh(0.35), max(0, e["t0"] - 0.15), 0.25)
        prev = c or prev
    m.write(path)
