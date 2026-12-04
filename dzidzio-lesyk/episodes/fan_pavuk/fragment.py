#!/usr/bin/env python3
"""Фан-уривок за мотивами фільму «Павук» (звук © DZIDZIOFILM) — пробна анімація під готову доріжку.

Таймінг реплік і розподіл між героями взято з автоматичного аналізу голосу (diarize.py -> diar_0430.json),
рот рухається за гучністю голосу. Тексту немає -> субтитрів немає.

    python3 fragment.py AUDIO.mp3            # -> out/pavuk_fragment.mp4
    python3 fragment.py AUDIO.mp3 --preview 5 20 40
"""
import json
import math
import os
import random
import subprocess
import sys
from multiprocessing import Pool

import cairo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
from engine.characters import DEFAULT_POSE, EMOTIONS, Dzidzio, Lesyk, Yulik  # noqa: E402
from engine.toon import Track, clamp, ease, ell, fill, lerp, lerpv, pulse, rrect, text_center, hexc  # noqa: E402
from engine import world as Wd  # noqa: E402

FPS = 25
DI = json.load(open(os.path.join(HERE, "diar_0430.json")))
SRC_T0 = DI["start"]
CLIP = DI["end"] - DI["start"]
END_CARD = 3.5
DUR = CLIP + END_CARD
ENV, THR = DI["env"], DI["thr"]
# Голос (кластер з diarize.py) -> герой. Поправте тут, якщо розподіл неправильний.
SPK_NAME = {0: "D", 1: "L", 2: "Y"}
# Хто і де стоїть: (персонаж, x, обличчям за замовчуванням)
CAST = {"Y": (Yulik(), 560, 1), "D": (Dzidzio(), 960, -1), "L": (Lesyk(), 1360, -1)}
# Окремі репліки, перепризначені вручну: (початок у сек від початку уривка, герой)
OVERRIDES = {}
TREE_X = 300

# --- репліки -> ходи (turns)
turns = []
for s in DI["segs"]:
    who = OVERRIDES.get(s["t0"], SPK_NAME[s["spk"]])
    if turns and turns[-1][0] == who and s["t0"] - turns[-1][2] < 1.2:
        turns[-1][2] = s["t1"]
    else:
        turns.append([who, s["t0"], s["t1"]])
SEGS = [(OVERRIDES.get(s["t0"], SPK_NAME[s["spk"]]), s["t0"], s["t1"]) for s in DI["segs"]]


def speaking(who, t):
    return any(w == who and a - 0.05 <= t <= b + 0.1 for w, a, b in SEGS)


def loud(t):
    i = int(t * 100)
    if i < 0 or i >= len(ENV):
        return 0.0
    v = max(ENV[max(0, i - 2):i + 3])
    return clamp((v - THR) / 14)


def mouth(who, t):
    if not speaking(who, t):
        return 0.0
    return clamp(loud(t) * 1.25)


def current_turn(t):
    best = None
    for w, a, b in turns:
        if a - 0.3 <= t:
            best = (w, a, b)
    return best


# --- жести: випадкові пози рук, що змінюються під час мовлення
GEST_B = [((12, 140), (12, 140)), ((90, -10), (12, 140)), ((60, 40), (60, 40)),
          ((-60, 30), (12, 140)), ((110, -40), (40, 60)), ((-24, 118), (-24, 118))]
GEST_D = [((12, 140), (12, 140)), ((120, -50), (120, -50)), ((35, -110), (12, 140)),
          ((-62, 38), (-24, 118)), ((100, 0), (12, 140)), ((-24, 118), (-24, 118)),
          ((150, -25), (12, 140))]


def gesture_track(who, gests, rest, seed):
    rnd = random.Random(seed)
    kR, kL, kP = [(0, rest[0])], [(0, rest[1])], [(0, 0)]
    for w, a, b in turns:
        if w != who:
            kR.append((a + 0.2, rest[0], 0.4))
            kL.append((a + 0.2, rest[1], 0.4))
            kP.append((a, 0, 0.01))
            continue
        tt = a
        while tt < b:
            g = rnd.choice(gests)
            kR.append((tt, g[0], 0.3))
            kL.append((tt, g[1], 0.3))
            kP.append((tt, 1 if g[0] == (150, -25) else 0, 0.01))
            tt += rnd.uniform(1.0, 2.0)
    return Track(kR), Track(kL), Track(kP)


GEST_L = [((12, 152), (12, 152)), ((90, -20), (12, 152)), ((-60, 72), (-56, 84)),
          ((60, 30), (60, 30)), ((-40, -110), (12, 152)), ((120, -15), (12, 152))]
REST = {"D": ((-24, 118), (-24, 118)), "L": ((-60, 72), (-56, 84)), "Y": ((12, 140), (12, 140))}
TRK = {who: gesture_track(who, g, REST[who], i + 1)
       for i, (who, g) in enumerate((("D", GEST_D), ("L", GEST_L), ("Y", GEST_B)))}


def emo_for(who, t):
    if speaking(who, t) or (current_turn(t) and current_turn(t)[0] == who):
        lv = max(loud(t + dt) for dt in (-0.4, -0.2, 0, 0.2, 0.4))
        if lv > 0.75:
            return {"D": "excited", "L": "angry", "Y": "excited"}[who]
        return {"D": "proud", "L": "neutral", "Y": "smug"}[who]
    return {"D": "neutral", "L": "deadpan", "Y": "smug"}[who]


def emo_blend(who, t):
    a = EMOTIONS[emo_for(who, t)]
    b = EMOTIONS[emo_for(who, t - 0.25)]
    return lerpv(b, a, 0.5)


def blink(t, seed):
    period = 3.3 + seed * 0.9
    ph = (t + seed * 1.7) % period
    return 1 - pulse(ph, 0.0, 0.06, 0.08) if ph < 0.2 else 1.0


def pose(who, t):
    P = dict(DEFAULT_POSE)
    P.update(emo_blend(who, t))
    tk = 1.0 if speaking(who, t) else 0.0
    ch, x, face = CAST[who]
    if who == "D":  # Дзідзьо в центрі повертається до того, хто говорить / до кого говорить
        prev = [w for w, a, b in turns if a <= t and w != "D"]
        face = 1 if prev and prev[-1] == "Y" else -1
    R, L_, Pt = TRK[who]
    P.update(x=x, face=face, hand_R=R(t), hand_L=L_(t), point_R=Pt(t), t=t,
             look=(0.6, 0), breathe={"D": 1.9, "L": 0.4, "Y": 3.1}[who])
    P["mouth"] = mouth(who, t)
    P["tilt"] += tk * 3 * math.sin(t * 6.1 + (who == "D")) + (1 - tk) * 1.5 * math.sin(t * 0.7)
    P["bob"] += tk * 2.5 * math.sin(t * 10.5)
    if not tk and current_turn(t) and current_turn(t)[0] != who:  # слухач інколи киває
        P["tilt"] += 4 * max(0, math.sin(t * 2.3)) ** 8
    P["eye_open"] *= blink(t, {"D": 0, "L": 1, "Y": 2}[who])
    return P


# --- камера: на початку ходу — середній план мовця, у довгих ходах чергуємо плани
SHOT = {"Y": [(680, 500, 1.7), (580, 460, 2.3)], "D": [(960, 500, 1.7), (960, 480, 2.3)],
        "L": [(1260, 500, 1.7), (1350, 460, 2.3)], "W": [(960, 540, 1.05)]}


def build_shots():
    shots = [(0.0, *SHOT["W"][0], 1.1)]
    for w, a, b in turns:
        if a < 2.5:
            continue
        seq = [SHOT[w][0], SHOT["W"][0], SHOT[w][1]]
        tt, k = a - 0.15, 0
        while tt < b - 0.8:
            cx, cy, z = seq[k % 3]
            shots.append((tt, cx, cy, z, z * 1.04))
            tt += 4.2
            k += 1
    shots.sort()
    return shots


SHOTS = build_shots()


def camera(t):
    i = max(k for k in range(len(SHOTS)) if SHOTS[k][0] <= t) if t >= 0 else 0
    t0, cx, cy, z0, z1 = SHOTS[i]
    t1 = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else DUR
    return cx, cy, lerp(z0, z1, ease((t - t0) / max(t1 - t0, 0.1))), 0, 0


def apply_cam(ctx, cam, k):
    cx, cy, z, sx, sy = cam
    zz = 1 + (z - 1) * k
    ctx.translate(960, 540)
    ctx.scale(zz, zz)
    ctx.translate(-(960 + (cx - 960) * k), -(540 + (cy - 540) * k))


def render_frame(t, W=1920, H=1080):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    ctx = cairo.Context(surf)
    ctx.scale(W / 1920, H / 1080)
    if t < CLIP:
        cam = camera(t)
        ctx.save(); apply_cam(ctx, cam, 0.4); Wd.draw_forest_bg(ctx, t); ctx.restore()
        ctx.save()
        apply_cam(ctx, cam, 1.0)
        Wd.draw_forest_mid(ctx, t)
        Wd.draw_big_tree(ctx, 1720, 800, 120)
        Wd.draw_big_tree(ctx, TREE_X, 840, 170)
        for who, (ch, x, face) in CAST.items():
            ell(ctx, x, 933, 80, 14)
            fill(ctx, (0.1, 0.15, 0.05), 0.3)
        for who, (ch, x, face) in CAST.items():
            ch.draw(ctx, pose(who, t))
        ctx.restore()
        g = cairo.RadialGradient(960, 540, 500, 960, 540, 1250)
        g.add_color_stop_rgba(0, 0, 0, 0, 0)
        g.add_color_stop_rgba(1, 0, 0.05, 0, 0.4)
        ctx.set_source(g)
        ctx.paint()
        if t < 4.0:
            a = clamp(t / 0.4) * (1 - clamp((t - 3.5) / 0.5))
            rrect(ctx, 460, 960, 1000, 70, 20)
            ctx.set_source_rgba(0, 0, 0, 0.55 * a)
            ctx.fill()
            text_center(ctx, "Фан-анімація за мотивами фільму «Павук» · звук © DZIDZIOFILM",
                        960, 995, 30, (1, 1, 1), alpha=a)
    else:
        p = t - CLIP
        ctx.set_source_rgb(0.06, 0.08, 0.06)
        ctx.paint()
        a = clamp(p / 0.5)
        text_center(ctx, "ПАВУК", 960, 450, 120, (1, 1, 1), ol=hexc('#2f6b2f'), olw=14, alpha=a)
        text_center(ctx, "фан-анімація · уривок", 960, 570, 44, (0.85, 0.9, 0.85), alpha=a)
        text_center(ctx, "Оригінальний фільм і звук © DZIDZIOFILM", 960, 650, 32,
                    (0.7, 0.75, 0.7), alpha=a)
    fade = max(1 - clamp(t / 0.5), clamp((t - (DUR - 0.6)) / 0.6))
    if fade > 0:
        ctx.set_source_rgba(0, 0, 0, fade)
        ctx.paint()
    surf.flush()
    return surf


def render_segment(args):
    f0, f1, path = args
    pr = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra",
                           "-s", "1920x1080", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                           "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", path],
                          stdin=subprocess.PIPE)
    for f in range(f0, f1):
        pr.stdin.write(bytes(render_frame(f / FPS).get_data()))
    pr.stdin.close()
    pr.wait()
    return path


def main():
    audio = sys.argv[1]
    out = os.path.join(ROOT, "out")
    os.makedirs(out, exist_ok=True)
    if "--preview" in sys.argv:
        for t in [float(x) for x in sys.argv[sys.argv.index("--preview") + 1:]]:
            render_frame(t, 960, 540).write_to_png(os.path.join(out, f"pavuk_prev_{t:05.1f}.png"))
        return
    nf = int(DUR * FPS)
    b = [nf * i // 8 for i in range(9)]
    segs = [(b[i], b[i + 1], os.path.join(out, f"pv{i}.mp4")) for i in range(8)]
    with Pool(os.cpu_count()) as pool:
        paths = pool.map(render_segment, segs)
    lst = os.path.join(out, "pv.txt")
    open(lst, "w").writelines(f"file '{p}'\n" for p in paths)
    vid = os.path.join(out, "pv_video.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c", "copy", vid], check=True)
    final = os.path.join(out, "pavuk_fragment.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vid, "-ss", str(SRC_T0), "-t", str(DUR),
                    "-i", audio, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-af",
                    f"afade=t=in:d=0.4,afade=t=out:st={CLIP - 0.5}:d={END_CARD}",
                    "-shortest", "-movflags", "+faststart", final], check=True)
    for p in paths + [lst, vid]:
        os.remove(p)
    print("OK", final)


if __name__ == "__main__":
    main()
