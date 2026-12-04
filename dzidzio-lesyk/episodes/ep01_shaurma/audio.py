"""Звук уривка: процедурна «сільська» полька + комедійні ефекти. Голосів немає."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from engine.sfx import SR, Mixer, polka, sfx  # noqa: E402


def build_audio(path, dur):
    m = Mixer(dur)
    # музика сегментами (вимикається на паузах для комедійної тиші)
    for a, b, vol in ((1.4, 14.6, 0.32), (15.8, 69.8, 0.26), (81.2, 90.1, 0.26)):
        m.add(polka(b - a, seed=int(a)), a, vol, fade=0.25)
    m.add(polka(5.6, seed=7, tempo=150, final=True), 90.2, 0.45, fade=0.05)
    S = sfx
    m.add(S.rooster(), 0.25, 0.5)
    m.add(S.bang(), 1.5, 0.8)
    for k in range(8):
        m.add(S.step(), 1.6 + k * 0.18, 0.5)
    m.add(S.boing(), 3.2, 0.6)
    m.add(S.thunk(), 5.75, 0.8)
    for k in range(4):
        m.add(S.step(), 9.6 + k * 0.15, 0.35)
    m.add(S.whoosh(0.3), 11.65, 0.4)
    m.add(S.crickets(1.2), 14.6, 0.35)
    m.add(S.thunk(0.5), 19.7, 0.5)
    for k in range(4):
        m.add(S.step(), 35.0 + k * 0.16, 0.35)
        m.add(S.step(), 37.0 + k * 0.15, 0.35)
    m.add(S.whoosh(0.5), 36.0, 0.6)
    m.add(S.tada(), 36.55, 0.6)
    m.add(S.drumroll(1.6), 49.3, 0.6)
    m.add(S.bell(), 50.9, 0.6)
    m.add(S.sad_trombone(), 57.6, 0.45)
    m.add(S.whoosh(0.6), 59.25, 0.5)
    m.add(S.glass_crash(), 60.15, 0.35)
    m.add(S.whoosh(0.5), 60.0, 0.6)
    m.add(S.sting(), 60.1, 0.5)
    for k in range(5):
        m.add(S.step(), 67.6 + k * 0.16, 0.35)
    m.add(S.click(), 69.8, 0.7)
    m.add(S.drill(2.8, 1.4), 69.8, 0.55)
    m.add(S.launch(), 72.55, 0.7)
    m.add(S.birds(3.0), 73.2, 0.35)
    m.add(S.whistle(0.8), 79.6, 0.45)
    m.add(S.splat(), 80.4, 0.9)
    m.add(S.whistle(0.7), 86.6, 0.45)
    m.add(S.bonk(), 87.3, 0.9)
    m.add(S.tweety(2.5), 87.6, 0.25)
    m.write(path)
