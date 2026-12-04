#!/usr/bin/env python3
"""Серія 1 «ШАУРМА БІЗНЕС» — уривок (без озвучення, із субтитрами, музикою та SFX).

    python3 excerpt.py                 # повний рендер -> out/ep01_excerpt.mp4 (1920x1080, 25 fps)
    python3 excerpt.py --preview 4 37 71 88   # PNG-кадри для перевірки
"""
import math
import os
import subprocess
import sys
from multiprocessing import Pool

import cairo

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from engine.characters import DEFAULT_POSE, EMOTIONS, Dzidzio, Lesyk  # noqa: E402
from engine.toon import (LipSync, Track, clamp, draw_subtitle, ease, ease_out_back, ell,  # noqa: E402
                         fill, fill_ol, hexc, lerp, pulse, rrect, star, text_center)
from engine import world as Wd  # noqa: E402

FPS = 25
DUR = 96.0
OUT = os.path.join(ROOT, "out")

D, L = Dzidzio(), Lesyk()
D_COL, L_COL = hexc('#ffa040'), hexc('#62b8ff')
GRILL_X, TABLE_X, TABLE_TOP = 960, 990, 768
BENCH_X, L_X = 1330, 1330
PLACARD_POS = (330, 945)

# ------------------------------------------------------------------ діалоги
LINES = [
    ("D", 3.0, 5.7, "Лесику! Вставай, бо проспиш, як ми стаємо мільйонерами!"),
    ("L", 5.9, 9.2, "Йобаний ти в рот… Знову? Минулого разу ми «ставали мільйонерами» на равликах."),
    ("D", 9.4, 11.5, "Равлики — то була стратегічна інвестиція!"),
    ("L", 11.7, 14.6, "Вони ВТЕКЛИ, Дзідзю! Равлики! Від нас! ВТЕКЛИ!"),
    ("D", 15.8, 17.6, "…Бо хтось ворота не закрив."),
    ("L", 17.8, 19.8, "Ой, іди ти в сраку зі своїми воротами."),
    ("D", 20.2, 25.4, "Шаурма, Лесику. Шау-р-ма. Люди жеруть її двадцять чотири на сім. "
                      "Навіть уночі. Особливо вночі."),
    ("L", 25.6, 27.2, "І хто її буде робити?"),
    ("D", 27.4, 30.4, "Ти. А я — мозок. Директор. Стратег. Обличчя бренду."),
    ("L", 30.6, 33.6, "Обличчя бренду… В тебе обличчя, як у Мойсея після запою."),
    ("D", 33.8, 35.4, "То не борода. То — довіра клієнта."),
    ("L", 37.5, 38.9, "Там «В» лишня."),
    ("D", 39.1, 44.5, "То не лишня, то фішка! Маркетинг, бляха! «Шаурму» ти забудеш, "
                      "а «ШАВУРМУ» запам'ятаєш на все життя!"),
    ("L", 44.7, 47.3, "Я запам'ятаю, як ми зганьбимося на все село."),
    ("D", 47.5, 49.3, "А тепер… секретний рецепт."),
    ("L", 51.3, 52.6, "…Це сало."),
    ("D", 52.8, 55.3, "То не сало. То — український апгрейд лаваша."),
    ("L", 55.5, 58.7, "Сало в лаваші. Ти щойно винайшов бутерброд, геній хуїв."),
    ("D", 59.6, 62.8, "Головне — гриль! Вертикальний! Сам зробив: з дриля і вил!"),
    ("L", 63.0, 64.4, "Дзідзю, не вмикай."),
    ("D", 64.6, 66.5, "Шо значить «не вмикай»? Я ж тестував!"),
    ("L", 66.7, 67.7, "На чому?!"),
    ("D", 67.9, 69.5, "…На капусті."),
    ("L", 76.0, 77.4, "І де капуста?"),
    ("D", 77.6, 79.4, "…Капуста теж полетіла."),
    ("L", 81.2, 83.4, "Пиздець. Бізнес року."),
    ("D", 83.6, 86.4, "Зате тепер я — справжнє обличчя бренду!"),
    ("D", 88.0, 89.8, "О! Капуста знайшлась!"),
]
LIPS = {"D": [], "L": []}
for i, (sp, a, b, txt) in enumerate(LINES):
    LIPS[sp].append(LipSync(txt, a, b, seed=i))

# ------------------------------------------------------------------ план кадрів (камера)
SHOTS = [
    (0.0, 960, 540, 1.0, 1.04), (3.0, 740, 500, 1.6, 1.65), (5.9, 1250, 600, 1.6, 1.62),
    (9.4, 760, 500, 1.6, 1.7), (11.7, 1300, 470, 2.1, 2.2), (14.6, 760, 480, 2.3, 2.3),
    (17.8, 1250, 560, 1.6, 1.6), (20.2, 960, 560, 1.0, 1.12), (25.6, 1250, 600, 1.6, 1.6),
    (27.4, 780, 500, 1.6, 1.65), (30.6, 1260, 590, 1.7, 1.75), (33.8, 760, 480, 2.3, 2.4),
    (35.4, 520, 520, 1.45, 1.5), (37.5, 1290, 560, 2.2, 2.2), (39.1, 500, 500, 1.45, 1.55),
    (44.7, 1250, 600, 1.6, 1.6), (47.5, 760, 500, 1.6, 1.95), (51.3, 1290, 560, 2.2, 2.2),
    (52.8, 760, 500, 1.6, 1.6), (55.5, 1250, 600, 1.6, 1.65), (58.7, 740, 480, 2.3, 2.3),
    (59.6, 980, 560, 1.12, 1.12), (63.0, 1300, 470, 2.1, 2.1), (64.6, 780, 500, 1.6, 1.6),
    (66.7, 1300, 470, 2.1, 2.1), (67.9, 820, 480, 2.0, 2.0), (69.5, 1000, 520, 1.15, 1.0),
    (76.0, 1270, 500, 1.6, 1.6), (77.6, 860, 470, 1.6, 1.6), (79.6, 960, 500, 1.1, 1.1),
    (81.2, 1270, 500, 1.6, 1.6), (83.6, 860, 450, 2.0, 2.05), (86.4, 1060, 520, 1.15, 1.15),
    (88.0, 1080, 500, 1.4, 1.45), (90.2, 960, 540, 1.0, 1.0),
]
TITLE_T = 90.2


def camera(t):
    for i in range(len(SHOTS) - 1, -1, -1):
        if t >= SHOTS[i][0]:
            break
    t0, cx, cy, z0, z1 = SHOTS[i]
    t1 = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else DUR
    z = lerp(z0, z1, ease((t - t0) / (t1 - t0)))
    shake = (14 * clamp((t - 69.8) / 2.8) if 69.8 <= t < 72.6 else 0)
    shake += 22 * pulse(t, 72.6, 0.02, 0.8) + 16 * pulse(t, 80.4, 0.02, 0.6)
    shake += 12 * pulse(t, 87.3, 0.02, 0.5) + 4 * (11.7 <= t < 14.6)
    sx = shake * math.sin(t * 61.0)
    sy = shake * math.cos(t * 47.0)
    return cx, cy, z, sx, sy


# ------------------------------------------------------------------ пози
def emo_track(keys):
    return Track([(k[0], EMOTIONS[k[1]], *k[2:]) for k in keys], 0.2)


REST, HIPS, WIDE = (12, 140), (-24, 118), (125, -55)
D_R = Track([(0, (30, 90)), (3.0, (45, -95)), (5.6, REST), (9.5, (30, -112)), (11.5, REST),
             (11.8, (70, -30)), (14.6, REST), (15.9, HIPS), (20.2, WIDE), (22.6, (30, -115)),
             (24.0, WIDE), (25.5, REST), (27.4, (150, -25)), (28.2, (-62, 38)), (29.4, HIPS),
             (33.9, (-70, 10)), (35.3, REST), (36.6, (110, -60)), (37.6, HIPS),
             (39.1, (110, -40)), (41.0, (35, -112)), (43.0, (120, -20)), (44.6, HIPS),
             (47.5, (-40, 110)), (50.9, (50, -95), 0.12), (58.7, (-58, 55)),
             (59.15, (-20, -60), 0.1), (59.3, (40, -120), 0.12), (59.6, (95, 40), 0.25),
             (60.0, (40, -80), 0.12), (60.4, (115, 0)), (62.9, HIPS), (64.6, (100, -40)),
             (66.6, REST), (67.9, (-55, 95)), (69.3, (3, 72), 0.3), (72.6, (45, -95), 0.15),
             (73.6, REST), (77.7, (-25, -125)), (79.3, REST), (80.4, (70, 30), 0.08),
             (81.6, REST), (83.6, HIPS), (86.5, REST), (87.4, (150, -25)), (89.9, REST)], 0.3)
D_L = Track([(0, (25, -125)), (5.4, REST, 0.3), (11.8, (70, -30)), (14.6, REST), (15.9, HIPS),
             (20.2, WIDE), (25.5, REST), (29.4, HIPS), (35.3, REST), (35.8, (95, 35), 0.2),
             (36.1, (100, 10)), (36.7, (115, -50)), (37.6, HIPS), (39.1, (100, -30)),
             (44.6, HIPS), (50.9, REST), (58.7, (-58, 70)), (59.2, REST), (64.6, (100, -40)),
             (66.6, REST), (67.9, (-55, 105)), (69.3, REST), (72.6, (45, -95), 0.15),
             (73.6, REST), (80.4, (70, 30), 0.08), (81.6, REST), (83.6, HIPS), (86.5, REST),
             (87.4, (-20, 100)), (89.9, REST)], 0.3)
D_POINT = Track([(0, 0), (9.6, 1), (11.4, 0), (22.6, 1), (23.9, 0), (27.4, 1), (28.2, 0),
                 (41.0, 1), (42.9, 0), (87.4, 1)], 0.01)
D_X = Track([(0, -300), (1.5, -300, 0), (1.55, 640, 1.45), (9.6, 720, 0.6), (35.0, 500, 0.7),
             (37.0, 700, 0.6), (67.6, 840, 0.8)])
D_EMO = emo_track([(0, "excited"), (9.4, "proud"), (11.7, "annoyed"), (14.6, "deadpan"),
               (15.8, "smug"), (20.2, "excited"), (25.6, "neutral"), (27.4, "proud"),
               (30.6, "annoyed"), (33.8, "smug"), (35.5, "excited"), (37.5, "proud"),
               (39.1, "excited"), (44.7, "annoyed"), (47.5, "smug"), (50.9, "excited"),
               (51.3, "proud"), (52.8, "smug"), (55.5, "neutral"), (57.4, "hurt"),
               (59.6, "excited"), (63.0, "annoyed"), (64.6, "angry"), (66.7, "neutral"),
               (67.9, "sheepish"), (69.8, "excited"), (71.0, "shocked"), (74.0, "deadpan"),
               (77.6, "sheepish"), (79.6, "shocked"), (80.4, "stunned", 0.05),
               (81.6, "deadpan"), (83.6, "proud"), (86.6, "neutral"), (87.3, "excited")])
D_LOOK = Track([(0, (0.65, 0)), (47.5, (0, 0)), (49.3, (0.65, 0)), (72.6, (0.1, -1), 0.2),
                (80.4, (0, 0), 0.1), (81.6, (0.65, 0)), (83.6, (0, 0)), (86.4, (0.65, 0))])
D_TILT = Track([(0, 0), (72.6, -9), (80.4, 0, 0.1)])
D_LEAN = Track([(0, 0), (72.6, -7, 0.15), (73.6, 0, 0.5), (80.4, 4, 0.1), (81.0, 0)])
D_GLASS = Track([(0, 0), (80.4, 12, 0.1)])

KNEE, LREST, LHIPS = (-6, 150), (8, 152), (-14, 138)
CROSS_R, CROSS_L, MOUTH = (-60, 72), (-56, 84), (-44, -52)
L_R = Track([(0, KNEE), (0.3, MOUTH), (0.9, KNEE), (1.9, MOUTH), (2.5, KNEE),
             (3.2, (45, -70), 0.1), (3.8, KNEE), (6.0, (70, 30)), (7.6, (120, -15)),
             (9.2, KNEE), (11.7, (45, -105), 0.2), (14.6, LHIPS), (17.9, (90, -40)),
             (19.5, CROSS_R), (27.4, (-46, 40)), (28.5, CROSS_R), (30.7, (120, -15)),
             (33.6, CROSS_R), (37.5, (125, -40)), (38.9, CROSS_R), (44.8, (-40, -110)),
             (47.3, CROSS_R), (55.6, (70, 20)), (57.0, (120, -15)), (58.7, CROSS_R),
             (60.1, LREST), (63.0, (100, -70)), (64.4, LREST), (66.7, (70, -10)),
             (67.8, LREST), (69.6, (-20, -95)), (72.6, LREST, 0.4), (76.0, LHIPS),
             (77.5, LREST), (80.4, (40, -60), 0.1), (81.2, CROSS_R), (83.4, LREST)], 0.3)
L_L = Track([(0, KNEE), (3.2, (45, -70), 0.1), (3.8, KNEE), (11.7, (45, -105), 0.2),
             (14.6, LHIPS), (19.5, CROSS_L), (60.1, LREST), (66.7, (70, -10)), (67.8, LREST),
             (69.6, (-20, -85)), (72.6, LREST, 0.4), (76.0, LHIPS), (77.5, LREST),
             (80.4, (40, -60), 0.1), (81.2, CROSS_L), (83.4, LREST)], 0.3)
L_POINT = Track([(0, 0), (7.6, 1), (9.2, 0), (30.7, 1), (33.6, 0), (37.5, 1), (38.9, 0),
                 (57.0, 1), (58.7, 0)], 0.01)
L_SIT = Track([(0, 1), (11.7, 0, 0.25), (19.5, 1, 0.3), (60.1, 0, 0.3)])
L_EMO = emo_track([(0, "sleepy"), (3.2, "shocked", 0.08), (3.9, "annoyed"), (9.4, "deadpan"),
               (11.7, "angry"), (15.8, "shocked"), (16.6, "angry"), (19.8, "annoyed"),
               (20.2, "deadpan"), (27.4, "shocked"), (28.5, "annoyed"), (30.6, "smug"),
               (33.8, "deadpan"), (36.2, "shocked"), (37.5, "deadpan"), (39.1, "annoyed"),
               (44.7, "deadpan"), (50.9, "shocked", 0.1), (51.3, "deadpan"),
               (52.8, "annoyed"), (55.5, "angry"), (58.7, "deadpan"), (60.0, "shocked"),
               (63.0, "hurt"), (66.7, "angry"), (67.9, "shocked"), (74.0, "deadpan"),
               (79.6, "shocked"), (81.2, "deadpan"), (83.6, "annoyed"), (86.4, "deadpan"),
               (87.3, "stunned", 0.05)])
L_LOOK = Track([(0, (0.65, 0)), (72.6, (0.1, -1), 0.2), (80.4, (0.65, 0)),
                (86.3, (0.1, -1), 0.15), (87.3, (0, 0), 0.05)])
L_TILT = Track([(0, 0), (72.6, -9), (80.4, 0), (86.3, -8, 0.15), (87.3, 6, 0.1)])


def blink(t, seed):
    period = 3.1 + seed * 0.7
    ph = (t + seed * 1.3) % period
    return 1 - pulse(ph, 0.0, 0.06, 0.08) if ph < 0.2 else 1.0


def talking(sp, t):
    return max((ls(t) > 0 or (ls.t0 <= t <= ls.t1)) * 1.0 for ls in LIPS[sp])


def grill_phase(t):
    if t < 69.8:
        return 0.0, 0.0
    if t < 72.6:
        u = (t - 69.8) / 2.8
        return 2 * (t - 69.8) + 58 * 2.8 * u ** 3 / 3, 14 * u
    base = 2 * 2.8 + 58 * 2.8 / 3
    dt = t - 72.6
    return base + 60 * 0.8 * (1 - math.exp(-dt / 0.8)), 6 * math.exp(-dt / 0.3)


def pose_d(t):
    P = dict(DEFAULT_POSE)
    P.update(D_EMO(t))
    x = D_X(t)
    spd = abs(D_X(t + 0.02) - D_X(t - 0.02)) / 0.04
    run = clamp(spd / 350)
    ph = t * 17
    P.update(x=x, face=1, t=t, hand_R=D_R(t), hand_L=D_L(t), point_R=D_POINT(t),
             look=D_LOOK(t), tilt=D_TILT(t), lean=D_LEAN(t), glasses_tilt=D_GLASS(t),
             breathe=0.0)
    P['liftL'] = run * 34 * max(0, math.sin(ph))
    P['liftR'] = run * 34 * max(0, -math.sin(ph))
    P['bob'] = -run * 12 * abs(math.sin(ph))
    if t < 3.0 and run > 0.1:  # біг: права рука махає
        P['hand_R'] = (30 + 25 * math.sin(ph), 90 + 15 * math.cos(ph))
    if 33.9 <= t < 35.2:  # гладить бороду
        hx, hy = P['hand_R']
        P['hand_R'] = (hx, hy + 12 * math.sin(t * 9))
    if 77.7 <= t < 79.2:  # чухає потилицю
        hx, hy = P['hand_R']
        P['hand_R'] = (hx + 8 * math.sin(t * 14), hy)
    if 87.4 <= t:  # регоче
        P['bob'] += -6 * abs(math.sin(t * 12))
        P['smile'] = 1.0
        P['mouth'] = max(P['mouth'], 0.5 + 0.4 * abs(math.sin(t * 12)))
    tk = talking("D", t)
    P['mouth'] = max(P['mouth'], max(ls(t) for ls in LIPS["D"]))
    P['tilt'] += tk * 2.5 * math.sin(t * 6.3)
    P['bob'] += tk * 2.0 * math.sin(t * 11)
    P['eye_open'] *= blink(t, 0)
    if t >= 80.4:
        P['meat_hat'] = ease_out_back(clamp((t - 80.4) / 0.3))
    return P


def pose_l(t):
    P = dict(DEFAULT_POSE)
    P.update(L_EMO(t))
    P.update(x=L_X, face=-1, t=t, hand_R=L_R(t), hand_L=L_L(t), point_R=L_POINT(t),
             look=L_LOOK(t), tilt=L_TILT(t), sit=L_SIT(t), breathe=1.7)
    P['bob'] = -45 * pulse(t, 3.2, 0.08, 0.4)
    if 11.7 <= t < 14.6:  # махає руками
        w = 25 * math.sin(t * 13)
        P['hand_R'] = (P['hand_R'][0] + w, P['hand_R'][1] - w * 0.6)
        P['hand_L'] = (P['hand_L'][0] - w, P['hand_L'][1] + w * 0.6)
        P['tilt'] += 3 * math.sin(t * 25)
    if 17.9 <= t < 19.4:
        hx, hy = P['hand_R']
        P['hand_R'] = (hx + 20 * math.sin(t * 16), hy)
    if t < 3.1:  # лузає насіння
        P['mouth'] = 0.25 * max(0, math.sin(t * 20)) * (0.3 < t % 1.6 < 0.8)
    tk = talking("L", t)
    P['mouth'] = max(P['mouth'], max(ls(t) for ls in LIPS["L"]))
    P['tilt'] += tk * 3.0 * math.sin(t * 7.1 + 1)
    P['bob'] += tk * 2.0 * math.sin(t * 12 + 1)
    P['eye_open'] *= blink(t, 1)
    if t >= 87.3:
        P['cabbage_hat'] = ease_out_back(clamp((t - 87.3) / 0.3))
        P['stars'] = clamp((t - 87.3) / 0.3)
        P['tilt'] += 6 * math.sin(t * 3)
    return P


# ------------------------------------------------------------------ реквізит у руках
def placard_in_hand(ctx, h, P):
    Wd.draw_placard(ctx, h[0], h[1] + 90)


def jar_in_hand(sc):
    def f(ctx, h, P):
        Wd.draw_jar(ctx, h[0], h[1] - 34, sc)
        if sc < 1.2:
            pass
    return f


def hand_world(char, P, side):
    s, e, h = char.hand_pos(P, side)
    hip_y = -(char.LEG * (1 - P['sit']) + char.SEAT * P['sit']) + P['bob']
    return P['x'] + P['face'] * h[0] * P['s'], P['y'] + (hip_y + h[1]) * P['s']


# ------------------------------------------------------------------ кадр
def apply_cam(ctx, cam, k):
    cx, cy, z, sx, sy = cam
    zz = 1 + (z - 1) * k
    ctx.translate(960 + sx * k, 540 + sy * k)
    ctx.scale(zz, zz)
    ctx.translate(-(960 + (cx - 960) * k), -(540 + (cy - 540) * k))


def draw_scene(ctx, t):
    cam = camera(t)
    pd, pl = pose_d(t), pose_l(t)
    ctx.save(); apply_cam(ctx, cam, 0.2); Wd.draw_sky(ctx, t); ctx.restore()
    ctx.save(); apply_cam(ctx, cam, 0.5); Wd.draw_far(ctx, t); ctx.restore()
    ctx.save()
    apply_cam(ctx, cam, 1.0)
    Wd.draw_ground(ctx)
    Wd.draw_house(ctx)
    Wd.draw_tree(ctx, 1720, 780, t)
    for i, (x, h) in enumerate(((1500, 230), (1560, 260), (1620, 215), (60, 240), (120, 210))):
        Wd.draw_sunflower(ctx, x, 775, h, t, i)
    Wd.draw_fence(ctx)

    # табличка, встромлена в землю
    if t >= 5.5:
        p = ease(clamp((t - 5.5) / 0.3))
        hx, hy = hand_world(D, pose_d(5.5), -1)
        bx = lerp(hx, PLACARD_POS[0], p)
        by = lerp(hy + 90, PLACARD_POS[1], p)
        flip = ease(clamp((t - 36.0) / 0.55))
        wob = 0.05 * math.sin((t - 5.8) * 20) * math.exp(-(t - 5.8) * 4) if t > 5.8 else 0
        Wd.draw_placard(ctx, bx, by, flip, wob)
        if 5.8 <= t < 6.6:
            for k in range(4):
                Wd.dust(ctx, PLACARD_POS[0] + (k - 1.5) * 30, PLACARD_POS[1], t - 5.8 - k * 0.04)

    Wd.draw_bench(ctx, BENCH_X)
    Wd.draw_table(ctx, TABLE_X)
    phase, shake = grill_phase(t)
    meat_on = t < 72.6
    Wd.draw_grill(ctx, GRILL_X, TABLE_TOP, phase, meat_on, shake, t)
    if 70.4 < t < 72.6:
        Wd.speed_lines(ctx, GRILL_X, TABLE_TOP - 285, 90, phase, clamp((t - 70.4) / 0.6))
    Wd.draw_cloth(ctx, GRILL_X, TABLE_TOP, clamp((t - 60.0) / 0.7) if t >= 60.0 else 0.0)

    # тіні
    for x, w in ((pd['x'], 85), (L_X, 70)):
        ell(ctx, x, 933, w, 14)
        fill(ctx, (0.2, 0.15, 0.1), 0.25)

    # пил під час бігу
    if 1.5 < t < 3.4:
        for k in range(8):
            tk = 1.6 + k * 0.18
            Wd.dust(ctx, D_X(tk) - 30, 930, t - tk)

    props_d = {}
    if t < 5.5:
        props_d['L'] = placard_in_hand
    if 50.9 <= t < 59.25:
        props_d['R'] = jar_in_hand(ease_out_back(clamp((t - 50.9) / 0.25)))
    D.draw(ctx, pd, props_d)
    L.draw(ctx, pl)

    # банка, що летить геть
    if 59.25 <= t < 60.2:
        p = (t - 59.25) / 0.95
        hx, hy = hand_world(D, pose_d(59.25), 1)
        Wd.draw_jar(ctx, lerp(hx, -300, p), hy - 34 - 500 * p + 420 * p * p, 1.0, -p * 9)
    if 50.9 <= t < 51.6:  # блиск
        hx, hy = hand_world(D, pd, 1)
        a = 1 - (t - 50.9) / 0.7
        for k in range(8):
            ang = k * math.pi / 4 + t
            r0, r1 = 60, 60 + 50 * (1 - a) + 20
            ctx.move_to(hx + r0 * math.cos(ang), hy - 34 + r0 * math.sin(ang))
            ctx.line_to(hx + r1 * math.cos(ang), hy - 34 + r1 * math.sin(ang))
            ctx.set_source_rgba(1, 0.95, 0.5, a)
            ctx.set_line_width(6)
            ctx.stroke()

    # м'ясо: зліт і падіння
    if 72.6 <= t < 73.6:
        p = (t - 72.6)
        Wd.draw_meat(ctx, GRILL_X + 60 * p, TABLE_TOP - 285 - 1400 * p, phase, 1.0)
    if 79.6 <= t < 80.4:
        p = ease((t - 79.6) / 0.8) ** 1.6
        Wd.draw_meat(ctx, pd['x'] - 4, lerp(-500, 400, p), t * 9, 0.62)
    if 86.6 <= t < 87.3:
        p = ((t - 86.6) / 0.7) ** 1.6
        Wd.draw_cabbage(ctx, L_X, lerp(-500, 362, p), 1.0, t * 10)

    # комікс-написи
    Wd.comic_text(ctx, "ТА-ДАМ!", 330, 300, 46, (t - 36.5) / 1.2)
    Wd.comic_text(ctx, "ДЗИНЬ!", 880, 300, 40, (t - 50.9) / 0.9, 0.1, hexc('#2a62c8'))
    Wd.comic_text(ctx, "ВЖЖЖЖЖЖ!", 1180, 300, 54, (t - 70.2) / 2.6, -0.06)
    Wd.comic_text(ctx, "ШМЯК!", 640, 330, 60, (t - 80.4) / 1.1, -0.12)
    Wd.comic_text(ctx, "БАМЦ!", 1520, 300, 60, (t - 87.3) / 1.0, 0.1)
    ctx.restore()


def draw_title(ctx, t):
    p = t - TITLE_T
    ctx.rectangle(0, 0, 1920, 1080)
    ctx.set_source_rgb(*hexc('#f39b1c'))
    ctx.fill()
    for k in range(16):
        a0 = k * math.pi / 8 + p * 0.25
        ctx.move_to(960, 420)
        ctx.arc(960, 420, 2400, a0, a0 + math.pi / 16)
        ctx.close_path()
        fill(ctx, hexc('#ffc23d'))
    g = cairo.RadialGradient(960, 540, 300, 960, 540, 1200)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0, 0, 0, 0.45)
    ctx.set_source(g)
    ctx.paint()
    # персонажі
    pd = dict(DEFAULT_POSE, **EMOTIONS["proud"])
    pd.update(x=420, y=1230, s=1.05, face=1, t=t, meat_hat=1.0, hand_R=(110, -70),
              hand_L=HIPS, glasses_tilt=12, look=(0.3, 0))
    pd['hand_R'] = (110 + 15 * math.sin(p * 9), -70)
    pd['eye_open'] *= blink(t, 0)
    pl = dict(DEFAULT_POSE, **EMOTIONS["stunned"])
    pl.update(x=1500, y=1230, s=1.05, face=-1, t=t, cabbage_hat=1.0, stars=1.0,
              hand_R=LREST, hand_L=LREST, tilt=6 * math.sin(t * 3), look=(0, 0))
    sc_in = ease_out_back(clamp(p / 0.5))
    ctx.save()
    ctx.translate(0, (1 - sc_in) * 500)
    D.draw(ctx, pd)
    L.draw(ctx, pl)
    ctx.restore()
    s = ease_out_back(clamp((p - 0.2) / 0.5))
    ctx.save()
    ctx.translate(960, 250)
    ctx.rotate(-0.03)
    ctx.scale(max(s, 1e-3), max(s, 1e-3))
    text_center(ctx, "ДЗІДЗЬО І ЛЕСИК", 0, 0, 118, (1, 1, 1), ol=hexc('#7a1a10'), olw=22)
    text_center(ctx, "ДЗІДЗЬО І ЛЕСИК", 0, 0, 118, (1, 1, 1), ol=(1, 1, 1), olw=0)
    ctx.restore()
    s2 = ease_out_back(clamp((p - 0.6) / 0.5))
    ctx.save()
    ctx.translate(960, 395)
    ctx.scale(max(s2, 1e-3), max(s2, 1e-3))
    rrect(ctx, -430, -48, 860, 96, 48)
    fill_ol(ctx, hexc('#c0262d'), 6)
    text_center(ctx, "СЕРІЯ 1 · ШАУРМА БІЗНЕС", 0, 0, 52, (1, 1, 1))
    ctx.restore()
    if p > 1.2:
        a = clamp((p - 1.2) / 0.4)
        text_center(ctx, "далі буде…", 960, 1010, 40, (1, 1, 1), ol=hexc('#7a1a10'), olw=8,
                    alpha=a)


def draw_badge(ctx, a):
    ell(ctx, 90, 80, 46, 46)
    fill_ol(ctx, hexc('#c0262d'), 5, ol=(1, 1, 1), alpha=a)
    text_center(ctx, "18+", 90, 80, 36, (1, 1, 1), alpha=a)


def render_frame(t, W=1920, H=1080):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    ctx = cairo.Context(surf)
    ctx.scale(W / 1920, H / 1080)
    if t < TITLE_T:
        draw_scene(ctx, t)
        # віньєтка
        g = cairo.RadialGradient(960, 540, 500, 960, 540, 1250)
        g.add_color_stop_rgba(0, 0, 0, 0, 0)
        g.add_color_stop_rgba(1, 0.1, 0.05, 0, 0.35)
        ctx.set_source(g)
        ctx.paint()
        if t < 4.5:
            draw_badge(ctx, clamp((t - 0.3) / 0.4) * (1 - clamp((t - 4.0) / 0.5)))
    else:
        draw_title(ctx, t)
    # субтитри
    for sp, a, b, txt in LINES:
        if a - 0.05 <= t <= b + 0.15:
            al = clamp((t - a + 0.05) / 0.12) * (1 - clamp((t - b) / 0.15))
            draw_subtitle(ctx, 1920, 1080, "Дзідзьо" if sp == "D" else "Лесик",
                          D_COL if sp == "D" else L_COL, txt, al)
    # спалах перед титром і затемнення
    fl = pulse(t, TITLE_T - 0.15, 0.15, 0.35)
    if fl > 0:
        ctx.set_source_rgba(1, 1, 1, fl)
        ctx.paint()
    fade = max(1 - clamp(t / 0.6), clamp((t - (DUR - 0.6)) / 0.6))
    if fade > 0:
        ctx.set_source_rgba(0, 0, 0, fade)
        ctx.paint()
    surf.flush()
    return surf


# ------------------------------------------------------------------ рендер
def render_segment(args):
    f0, f1, path, W, H = args
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
           "-crf", "18", "-pix_fmt", "yuv420p", path]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(f0, f1):
        surf = render_frame(f / FPS, W, H)
        pr.stdin.write(bytes(surf.get_data()))
    pr.stdin.close()
    pr.wait()
    return path


def main():
    os.makedirs(OUT, exist_ok=True)
    if "--preview" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--preview") + 1:]]
        for t in ts:
            render_frame(t, 960, 540).write_to_png(os.path.join(OUT, f"preview_{t:06.2f}.png"))
        return
    W, H = 1920, 1080
    nf = int(DUR * FPS)
    nseg = 8
    bounds = [nf * i // nseg for i in range(nseg + 1)]
    segs = [(bounds[i], bounds[i + 1], os.path.join(OUT, f"seg{i:02d}.mp4"), W, H)
            for i in range(nseg)]
    with Pool(os.cpu_count()) as pool:
        paths = pool.map(render_segment, segs)
    lst = os.path.join(OUT, "segs.txt")
    with open(lst, "w") as fh:
        fh.writelines(f"file '{p}'\n" for p in paths)
    video = os.path.join(OUT, "video_only.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c", "copy", video], check=True)
    for p in paths:
        os.remove(p)
    os.remove(lst)
    from audio import build_audio
    wav = os.path.join(OUT, "ep01_excerpt_audio.wav")
    build_audio(wav, DUR)
    final = os.path.join(OUT, "ep01_excerpt.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", wav, "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", final],
                   check=True)
    print("OK", final)


if __name__ == "__main__":
    main()
