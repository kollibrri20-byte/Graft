"""Локації та реквізит. Світові координати: кадр 1920x1080, земля переднього плану y=930."""
import math
import random

import cairo

from .toon import (OL, clamp, ell, fill, fill_ol, hexc, rrect, smooth, star, stroke,
                   text_center)

GROUND_Y = 930


# ---------------------------------------------------------------- локація: подвір'я в селі
def draw_sky(ctx, t):
    g = cairo.LinearGradient(0, -400, 0, 700)
    g.add_color_stop_rgb(0, *hexc('#3f8fd8'))
    g.add_color_stop_rgb(0.6, *hexc('#8fcdf2'))
    g.add_color_stop_rgb(1, *hexc('#e4f4fb'))
    ctx.rectangle(-2000, -2000, 6000, 4000)
    ctx.set_source(g)
    ctx.fill()
    # сонце
    rg = cairo.RadialGradient(1640, 130, 10, 1640, 130, 330)
    rg.add_color_stop_rgba(0, 1, 0.97, 0.8, 0.9)
    rg.add_color_stop_rgba(1, 1, 0.97, 0.8, 0)
    ctx.set_source(rg)
    ctx.rectangle(1200, -300, 900, 800)
    ctx.fill()
    ell(ctx, 1640, 130, 58, 58)
    fill(ctx, hexc('#fff3b8'))
    # хмари
    rnd = random.Random(3)
    for i in range(7):
        cx = (rnd.uniform(-300, 2300) + t * rnd.uniform(6, 14)) % 2600 - 350
        cy = rnd.uniform(40, 330)
        sc = rnd.uniform(0.6, 1.3)
        for dx, dy, r in ((0, 0, 48), (50, -22, 58), (105, 0, 46), (60, 14, 50), (-40, 10, 36)):
            ell(ctx, cx + dx * sc, cy + dy * sc + 6, r * sc, r * sc * 0.8)
            fill(ctx, hexc('#cfe3f0'))
        for dx, dy, r in ((0, 0, 48), (50, -22, 58), (105, 0, 46), (60, 14, 50), (-40, 10, 36)):
            ell(ctx, cx + dx * sc, cy + dy * sc, r * sc, r * sc * 0.78)
            fill(ctx, (1, 1, 1), 0.95)


def draw_far(ctx, t):
    # далекі пагорби
    ctx.move_to(-1500, 640)
    for x in range(-1500, 3500, 40):
        ctx.line_to(x, 520 + 35 * math.sin(x * 0.004) + 18 * math.sin(x * 0.011 + 1))
    ctx.line_to(3500, 1600)
    ctx.line_to(-1500, 1600)
    ctx.close_path()
    fill(ctx, hexc('#8db8a4'))
    # церква на пагорбі
    cx, cy = 1470, 505
    ctx.rectangle(cx - 22, cy - 50, 44, 55)
    fill(ctx, hexc('#eef0ec'))
    ell(ctx, cx, cy - 58, 20, 22)
    fill(ctx, hexc('#e3b23c'))
    ctx.move_to(cx, cy - 92)
    ctx.line_to(cx, cy - 78)
    ctx.move_to(cx - 6, cy - 87)
    ctx.line_to(cx + 6, cy - 87)
    stroke(ctx, hexc('#b88a20'), 2.5)
    # тополі
    for x in (180, 230, 1120, 1170, 1840, 2000, -200):
        ell(ctx, x, 470, 16, 75)
        fill(ctx, hexc('#5d8f6b'))
    # ближчі поля
    ctx.move_to(-1500, 660)
    for x in range(-1500, 3500, 40):
        ctx.line_to(x, 600 + 20 * math.sin(x * 0.006 + 2))
    ctx.line_to(3500, 1600)
    ctx.line_to(-1500, 1600)
    ctx.close_path()
    fill(ctx, hexc('#9cc26a'))
    for i in range(14):
        y = 610 + i * 7
        ctx.move_to(-1500, y)
        ctx.line_to(3500, y + 4)
        stroke(ctx, hexc('#b6d47c'), 2, 0.4)


def draw_house(ctx):
    # хата-мазанка
    wall = hexc('#f4f0e3')
    ctx.rectangle(300, 515, 600, 190)
    fill_ol(ctx, wall, 4)
    ctx.rectangle(300, 675, 600, 30)
    fill_ol(ctx, hexc('#4a6fb0'), 4)
    ctx.rectangle(300, 515, 600, 30)
    fill(ctx, (0.5, 0.45, 0.4), 0.18)
    # вікна
    for wx in (360, 780):
        ctx.rectangle(wx - 6, 560, 92, 82)
        fill_ol(ctx, hexc('#3d66b5'), 4)
        ctx.rectangle(wx + 4, 570, 72, 62)
        fill(ctx, hexc('#2c3e55'))
        ctx.move_to(wx + 40, 570)
        ctx.line_to(wx + 40, 632)
        ctx.move_to(wx + 4, 598)
        ctx.line_to(wx + 76, 598)
        stroke(ctx, hexc('#f4f0e3'), 5)
        ctx.move_to(wx + 10, 576)
        ctx.line_to(wx + 30, 590)
        stroke(ctx, (1, 1, 1), 3, 0.4)
        for k in range(4):
            ell(ctx, wx + 8 + k * 22, 640, 9, 8)
            fill_ol(ctx, hexc('#d8323a'), 2)
        # візерунок довкола вікна
        for k in range(6):
            ell(ctx, wx - 16 + k * 22, 552, 4, 4)
            fill(ctx, hexc('#c0262d'))
    # двері
    ctx.rectangle(560, 568, 82, 137)
    fill_ol(ctx, hexc('#7a4a28'), 4)
    for k in range(3):
        ctx.move_to(560 + 20 + k * 21, 574)
        ctx.line_to(560 + 20 + k * 21, 700)
        stroke(ctx, hexc('#5a361e'), 3)
    ell(ctx, 628, 640, 5, 5)
    fill(ctx, hexc('#e2b13a'))
    # стріха
    ctx.move_to(255, 530)
    ctx.line_to(420, 335)
    ctx.line_to(780, 335)
    ctx.line_to(945, 530)
    ctx.curve_to(700, 548, 500, 548, 255, 530)
    ctx.close_path()
    ctx.save()
    ctx.clip_preserve()
    g = cairo.LinearGradient(0, 335, 0, 545)
    g.add_color_stop_rgb(0, *hexc('#e7c56e'))
    g.add_color_stop_rgb(1, *hexc('#b98d3b'))
    ctx.set_source(g)
    ctx.fill()
    rnd = random.Random(7)
    for i in range(140):
        x = rnd.uniform(260, 940)
        y = rnd.uniform(340, 530)
        ctx.move_to(x, y)
        ctx.line_to(x + rnd.uniform(-6, 6), y + rnd.uniform(18, 40))
        stroke(ctx, hexc('#8f6a2a'), 2, 0.5)
    ctx.restore()
    ctx.move_to(255, 530)
    ctx.line_to(420, 335)
    ctx.line_to(780, 335)
    ctx.line_to(945, 530)
    ctx.curve_to(700, 548, 500, 548, 255, 530)
    ctx.close_path()
    stroke(ctx, OL, 4)
    # димар
    ctx.rectangle(690, 290, 36, 70)
    fill_ol(ctx, hexc('#efe8da'), 4)


def draw_tree(ctx, x, y, t):
    ctx.move_to(x - 22, y)
    ctx.curve_to(x - 14, y - 90, x - 18, y - 160, x - 8, y - 220)
    ctx.line_to(x + 14, y - 220)
    ctx.curve_to(x + 10, y - 150, x + 18, y - 80, x + 26, y)
    ctx.close_path()
    fill_ol(ctx, hexc('#6b4a2d'), 4)
    sw = 4 * math.sin(t * 1.3)
    blobs = [(-120, -260, 95), (0, -330, 120), (120, -260, 100), (-60, -200, 80), (70, -190, 85)]
    for dx, dy, r in blobs:
        ell(ctx, x + dx + sw, y + dy, r + 4, r * 0.9 + 4)
        fill(ctx, OL)
    for dx, dy, r in blobs:
        ell(ctx, x + dx + sw, y + dy, r, r * 0.9)
        fill(ctx, hexc('#4f9a45'))
    for dx, dy, r in blobs:
        ell(ctx, x + dx + sw - r * 0.25, y + dy - r * 0.25, r * 0.55, r * 0.45)
        fill(ctx, hexc('#6cb85a'), 0.7)
    rnd = random.Random(11)
    for i in range(16):
        dx, dy, r = blobs[i % len(blobs)]
        ax = x + dx + sw + rnd.uniform(-r * 0.7, r * 0.7)
        ay = y + dy + rnd.uniform(-r * 0.6, r * 0.6)
        ell(ctx, ax, ay, 11, 11)
        fill_ol(ctx, hexc('#d93a32'), 2.5)


def draw_sunflower(ctx, x, y, h, t, ph):
    sw = 6 * math.sin(t * 1.1 + ph)
    ctx.move_to(x, y)
    ctx.curve_to(x + 4, y - h * 0.4, x - 4 + sw * 0.5, y - h * 0.7, x + sw, y - h)
    stroke(ctx, OL, 10)
    ctx.move_to(x, y)
    ctx.curve_to(x + 4, y - h * 0.4, x - 4 + sw * 0.5, y - h * 0.7, x + sw, y - h)
    stroke(ctx, hexc('#4f8a35'), 6)
    for sd in (-1, 1):
        ctx.save()
        ctx.translate(x + sd * 2, y - h * 0.45)
        ctx.rotate(sd * 0.8)
        ell(ctx, sd * 22, 0, 24, 10)
        fill_ol(ctx, hexc('#5a9a3c'), 3)
        ctx.restore()
    cx, cy = x + sw, y - h
    for i in range(16):
        a = i * math.pi / 8
        ctx.save()
        ctx.translate(cx, cy)
        ctx.rotate(a)
        ell(ctx, 30, 0, 18, 7)
        fill_ol(ctx, hexc('#f6c624'), 2.5)
        ctx.restore()
    ell(ctx, cx, cy, 22, 22)
    fill_ol(ctx, hexc('#5b3a1e'), 3)


def draw_fence(ctx):
    # тин із глечиками
    base, top = 775, 680
    for x in range(-200, 2200, 70):
        ctx.rectangle(x - 7, top - 25, 14, base - top + 25)
        fill_ol(ctx, hexc('#7d5634'), 3)
    for k in range(4):
        y = top + 14 + k * 22
        ctx.move_to(-200, y)
        for x in range(-200, 2200, 35):
            ctx.line_to(x + 35, y + (6 if (x // 35 + k) % 2 else -6))
        stroke(ctx, OL, 12)
        ctx.move_to(-200, y)
        for x in range(-200, 2200, 35):
            ctx.line_to(x + 35, y + (6 if (x // 35 + k) % 2 else -6))
        stroke(ctx, hexc('#a77a48'), 8)
    for x, col in ((-60, '#b5532f'), (220, '#c8743a'),
                   (1060, '#b5532f'), (1270, '#c8743a'), (1690, '#b5532f'), (1900, '#8a5a3a')):
        ctx.move_to(x - 22, top - 25)
        ctx.curve_to(x - 34, top - 60, x - 16, top - 78, x, top - 78)
        ctx.curve_to(x + 16, top - 78, x + 34, top - 60, x + 22, top - 25)
        ctx.close_path()
        fill_ol(ctx, hexc(col), 3)
        ctx.rectangle(x - 10, top - 86, 20, 10)
        fill_ol(ctx, hexc(col), 3)


def draw_ground(ctx):
    g = cairo.LinearGradient(0, 700, 0, 1200)
    g.add_color_stop_rgb(0, *hexc('#86b85a'))
    g.add_color_stop_rgb(1, *hexc('#5f9a3c'))
    ctx.rectangle(-2000, 700, 6000, 1400)
    ctx.set_source(g)
    ctx.fill()
    # втоптане подвір'я
    ell(ctx, 1000, 930, 1050, 120)
    fill(ctx, hexc('#c9a46e'))
    ell(ctx, 1000, 935, 900, 85)
    fill(ctx, hexc('#d4b07a'))
    rnd = random.Random(5)
    for i in range(70):
        x = rnd.uniform(-200, 2200)
        y = rnd.uniform(790, 1100)
        if abs(y - 930) < 90 and 100 < x < 1900:
            continue
        for k in (-1, 0, 1):
            ctx.move_to(x + k * 5, y)
            ctx.line_to(x + k * 9, y - rnd.uniform(10, 22))
        stroke(ctx, hexc('#3f7a2e'), 3, 0.8)


def draw_bench(ctx, x, y=GROUND_Y):
    wood, dark = hexc('#a0703f'), hexc('#7a5230')
    for sd in (-1, 1):
        ctx.rectangle(x + sd * 115 - 9, y - 210, 18, 210)
        fill_ol(ctx, dark, 3.5)
    rrect(ctx, x - 150, y - 210, 300, 22, 6)
    fill_ol(ctx, wood, 3.5)
    rrect(ctx, x - 150, y - 170, 300, 18, 6)
    fill_ol(ctx, wood, 3.5)
    rrect(ctx, x - 160, y - 135, 320, 22, 6)
    fill_ol(ctx, wood, 4)


def draw_table(ctx, x, y=GROUND_Y):
    wood, dark = hexc('#9a6a3a'), hexc('#6e4a2a')
    for sd in (-1, 1):
        ctx.rectangle(x + sd * 90 - 9, y - 150, 18, 150)
        fill_ol(ctx, dark, 3.5)
    ctx.rectangle(x - 80, y - 70, 160, 10)
    fill_ol(ctx, dark, 3)
    rrect(ctx, x - 115, y - 162, 230, 22, 5)
    fill_ol(ctx, wood, 4)
    for k in range(4):
        ctx.move_to(x - 110 + k * 60, y - 158)
        ctx.line_to(x - 110 + k * 60 + 40, y - 158)
        stroke(ctx, dark, 2, 0.6)


# ---------------------------------------------------------------- реквізит
def draw_meat(ctx, x, y, phase, sc=1.0, squash=1.0, drips=False):
    """Конус шаурми з центром (x, y)."""
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(sc, sc * squash)
    top, bot = -80, 80
    wt, wb = 64, 30

    def path():
        ctx.move_to(-wt, top)
        ctx.curve_to(-wt - 6, top + 50, -wb - 8, bot - 40, -wb, bot)
        ctx.curve_to(-wb * 0.4, bot + 10, wb * 0.4, bot + 10, wb, bot)
        ctx.curve_to(wb + 8, bot - 40, wt + 6, top + 50, wt, top)
        ctx.curve_to(wt * 0.4, top - 14, -wt * 0.4, top - 14, -wt, top)
        ctx.close_path()
    path()
    ctx.save()
    ctx.clip_preserve()
    g = cairo.LinearGradient(-wt, 0, wt, 0)
    g.add_color_stop_rgb(0, *hexc('#8a4a22'))
    g.add_color_stop_rgb(0.35, *hexc('#c27a3e'))
    g.add_color_stop_rgb(1, *hexc('#6a3418'))
    ctx.set_source(g)
    ctx.fill()
    for k in range(9):
        yy = top + 8 + k * 18
        ctx.move_to(-80, yy)
        ctx.curve_to(-30, yy + 6, 30, yy + 6, 80, yy)
        stroke(ctx, hexc('#5a2a12') if k % 2 else hexc('#e0a060'), 3, 0.55)
    for i in range(14):
        a = phase + i * 0.9
        if math.cos(a) <= 0:
            continue
        yy = top + 12 + (i * 37) % 150
        w = wt + (wb - wt) * (yy - top) / (bot - top)
        ell(ctx, math.sin(a) * w * 0.9, yy, 7 * math.cos(a) + 2, 5)
        fill(ctx, hexc('#3d1a0a'), 0.7)
    ctx.restore()
    path()
    stroke(ctx, OL, 4.5)
    if drips:
        for dx, L in ((-30, 40), (5, 60), (35, 30)):
            ctx.move_to(dx - 6, 70)
            ctx.line_to(dx - 5, 70 + L)
            ctx.line_to(dx + 5, 70 + L)
            ctx.line_to(dx + 6, 70)
            fill(ctx, hexc('#f4efe0'))
            ell(ctx, dx, 70 + L, 6, 7)
            fill(ctx, hexc('#f4efe0'))
    ctx.restore()


def draw_cabbage(ctx, x, y, sc=1.0, rot=0.0, squash=1.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    ctx.scale(sc, sc * squash)
    ell(ctx, 0, 0, 52, 46)
    fill_ol(ctx, hexc('#9fd26a'), 4.5)
    for sd in (-1, 1):
        ctx.move_to(sd * 50, 10)
        ctx.curve_to(sd * 60, -30, sd * 30, -52, sd * 2, -44)
        ctx.curve_to(sd * 26, -30, sd * 40, -5, sd * 50, 10)
        fill_ol(ctx, hexc('#78b84a'), 3.5)
    ctx.move_to(0, -44)
    ctx.curve_to(-10, -10, 8, 20, 0, 44)
    stroke(ctx, hexc('#e7f5c4'), 3)
    for sd in (-1, 1):
        ctx.move_to(0, 0)
        ctx.curve_to(sd * 18, -6, sd * 30, -20, sd * 40, -30)
        stroke(ctx, hexc('#e7f5c4'), 2.5)
    ctx.restore()


def draw_jar(ctx, x, y, sc=1.0, rot=0.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    ctx.scale(sc, sc)
    rrect(ctx, -38, -50, 76, 96, 16)
    ctx.set_source_rgba(0.75, 0.9, 0.95, 0.55)
    ctx.fill_preserve()
    ctx.save()
    ctx.clip()
    for i, (px, py) in enumerate(((-18, 28), (16, 26), (-4, 4), (-20, -18), (18, -16))):
        rrect(ctx, px - 16, py - 12, 32, 24, 5)
        fill_ol(ctx, hexc('#fbf6ec'), 2.5)
        ctx.rectangle(px - 16, py - 12, 32, 6)
        fill(ctx, hexc('#e8a6a0'))
    ctx.restore()
    rrect(ctx, -38, -50, 76, 96, 16)
    stroke(ctx, OL, 4)
    rrect(ctx, -28, -6, 56, 30, 3)
    fill_ol(ctx, hexc('#fff6d6'), 2.5)
    text_center(ctx, "СЕКРЕТНЕ", 0, 9, 10.5, hexc('#c0262d'))
    rrect(ctx, -32, -66, 64, 18, 5)
    fill_ol(ctx, hexc('#e0b03a'), 3.5)
    ctx.move_to(-24, -40)
    ctx.line_to(-24, 30)
    stroke(ctx, (1, 1, 1), 5, 0.5)
    ctx.restore()


def draw_placard(ctx, bx, by, flip=0.0, ang=0.0):
    """Табличка на палиці. (bx,by) — низ палиці. flip 0..1: розворот лицем."""
    ctx.save()
    ctx.translate(bx, by)
    ctx.rotate(ang)
    ctx.rectangle(-7, -340, 14, 340)
    fill_ol(ctx, hexc('#8a5c32'), 3.5)
    sx = abs(math.cos(math.pi * flip))
    front = flip > 0.5
    ctx.save()
    ctx.translate(0, -420)
    ctx.scale(max(sx, 0.02), 1)
    rrect(ctx, -175, -88, 350, 176, 8)
    fill_ol(ctx, hexc('#c99a5e') if front else hexc('#b98a52'), 5)
    if front:
        ctx.save()
        ctx.rotate(-0.04)
        text_center(ctx, "ШАВУРМА", -4, -26, 64, hexc('#c4262d'), ol=hexc('#6a1014'), olw=3)
        text_center(ctx, "у Дзідзя", 0, 38, 36, hexc('#2a1a12'))
        for dx in (-90, 40, 112):
            ctx.move_to(dx, 6)
            ctx.line_to(dx + 1, 20)
            stroke(ctx, hexc('#c4262d'), 4)
        ctx.restore()
        # пляма та «шаурмик»
        ell(ctx, 135, 50, 18, 11)
        fill(ctx, hexc('#8a6a3a'), 0.5)
    else:
        for a in (1, -1):
            ctx.save()
            ctx.rotate(a * 0.4)
            ctx.rectangle(-150, -10, 300, 20)
            fill(ctx, hexc('#d8c9a0'), 0.8)
            ctx.restore()
    ctx.restore()
    ctx.restore()


def draw_cloth(ctx, x, y_top_table, p):
    if p >= 1:
        return
    ctx.save()
    ctx.translate(x - p * 620, -p * 520 + p * p * 300)
    ctx.translate(0, y_top_table)
    ctx.rotate(-p * 2.4)
    a = 1 - clamp((p - 0.55) / 0.45)
    ctx.move_to(-110, 0)
    ctx.curve_to(-90, -120, -60, -400, 0, -440)
    ctx.curve_to(60, -400, 90, -120, 110, 0)
    ctx.curve_to(60, 12, -60, 12, -110, 0)
    ctx.close_path()
    fill_ol(ctx, hexc('#d9d6cc'), 4, alpha=a)
    for k in (-50, -10, 35):
        ctx.move_to(k, -20)
        ctx.curve_to(k * 0.6, -150, k * 0.4, -300, k * 0.1, -420)
        stroke(ctx, hexc('#a9a69c'), 3, a)
    ctx.restore()


def draw_grill(ctx, x, top_y, phase, meat=True, shake=0.0, t=0.0):
    """Саморобний вертикальний гриль: дриль + вила + конус м'яса."""
    sx = math.sin(t * 70) * shake
    ctx.save()
    ctx.translate(sx, 0)
    # дриль, що стоїть на акумуляторі
    rrect(ctx, x - 70, top_y - 30, 80, 30, 6)
    fill_ol(ctx, hexc('#262626'), 3.5)
    ctx.move_to(x - 58, top_y - 30)
    ctx.line_to(x - 46, top_y - 100)
    ctx.line_to(x - 20, top_y - 100)
    ctx.line_to(x - 22, top_y - 30)
    ctx.close_path()
    fill_ol(ctx, hexc('#f1b81f'), 3.5)
    rrect(ctx, x - 34, top_y - 160, 68, 70, 14)
    fill_ol(ctx, hexc('#f1b81f'), 4)
    for k in range(3):
        ctx.move_to(x - 18 + k * 14, top_y - 148)
        ctx.line_to(x - 18 + k * 14, top_y - 126)
        stroke(ctx, hexc('#262626'), 4)
    rrect(ctx, x - 50, top_y - 112, 14, 14, 3)
    fill_ol(ctx, hexc('#262626'), 2.5)
    rrect(ctx, x - 14, top_y - 180, 28, 22, 4)
    fill_ol(ctx, hexc('#9aa0a8'), 3.5)
    # держак від вил
    ctx.rectangle(x - 7, top_y - 430, 14, 252)
    fill_ol(ctx, hexc('#9a6a3a'), 3.5)
    for k in range(8):
        a = phase * 1.0 + k * 0.8
        yy = top_y - 200 - k * 28
        ctx.move_to(x + math.sin(a) * 5, yy)
        ctx.line_to(x + math.sin(a) * 5, yy - 14)
        stroke(ctx, hexc('#6e4a2a'), 2.5)
    if meat:
        draw_meat(ctx, x, top_y - 285, phase)
    # вила вгорі (зубці крутяться)
    ctx.rectangle(x - 9, top_y - 440, 18, 14)
    fill_ol(ctx, hexc('#8d949c'), 3)
    tines = sorted(((math.cos(phase + k * math.pi / 2), math.sin(phase + k * math.pi / 2))
                    for k in range(4)))
    for c, s in tines:
        xx = x + s * 34
        ctx.move_to(x, top_y - 432)
        ctx.curve_to(xx * 0.5 + x * 0.5, top_y - 440, xx, top_y - 450, xx, top_y - 470)
        ctx.line_to(xx, top_y - 505)
        stroke(ctx, OL, 9)
        ctx.move_to(x, top_y - 432)
        ctx.curve_to(xx * 0.5 + x * 0.5, top_y - 440, xx, top_y - 450, xx, top_y - 470)
        ctx.line_to(xx, top_y - 505)
        stroke(ctx, hexc('#b8bec6') if c > 0 else hexc('#7d838b'), 4.5)
    ctx.restore()


def speed_lines(ctx, x, y, r, phase, alpha):
    for k in range(6):
        a = phase * 0.6 + k * math.pi / 3
        ctx.new_sub_path()
        ctx.arc(x, y, r + (k % 3) * 14, a, a + 0.9)
        stroke(ctx, (1, 1, 1), 4, alpha * 0.8)


def comic_text(ctx, txt, x, y, size, p, rot=-0.08, col=None):
    """Звуконаслідування у стилі коміксу. p — прогрес 0..1 (поява/зникнення)."""
    if p <= 0 or p >= 1:
        return
    from .toon import ease_out_back
    sc = max(ease_out_back(min(p * 4, 1)), 1e-3)
    a = 1 - clamp((p - 0.75) / 0.25)
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    ctx.scale(sc, sc)
    star(ctx, 0, 0, size * 2.6, size * 1.6, 12, 0.2)
    fill_ol(ctx, hexc('#fff1a8'), 5, alpha=a)
    text_center(ctx, txt, 0, 0, size, col or hexc('#e0262d'), ol=OL, olw=size * 0.16, alpha=a)
    ctx.restore()


def dust(ctx, x, y, age):
    if age < 0 or age > 0.7:
        return
    r = 12 + age * 40
    ell(ctx, x, y - age * 20, r, r * 0.7)
    fill(ctx, hexc('#e8d8b8'), 0.7 * (1 - age / 0.7))


# ---------------------------------------------------------------- локація: ліс
def draw_forest_bg(ctx, t):
    g = cairo.LinearGradient(0, -300, 0, 900)
    g.add_color_stop_rgb(0, *hexc('#bfe3c8'))
    g.add_color_stop_rgb(1, *hexc('#e8f3d8'))
    ctx.rectangle(-2000, -2000, 6000, 4000)
    ctx.set_source(g)
    ctx.fill()
    rnd = random.Random(21)
    for layer, (col, n, wmin, wmax) in enumerate((('#9cc4a0', 26, 18, 34), ('#6f9f72', 18, 26, 46))):
        for i in range(n):
            x = rnd.uniform(-400, 2400)
            w = rnd.uniform(wmin, wmax)
            ctx.rectangle(x - w / 2, -400, w, 1300)
            fill(ctx, hexc(col))
        for i in range(10):
            ell(ctx, rnd.uniform(-400, 2400), rnd.uniform(-100, 150), rnd.uniform(160, 260),
                rnd.uniform(90, 140))
            fill(ctx, hexc('#7fb07a' if layer == 0 else '#4f8a4f'), 0.85)


def draw_forest_mid(ctx, t):
    g = cairo.LinearGradient(0, 640, 0, 1200)
    g.add_color_stop_rgb(0, *hexc('#5f9440'))
    g.add_color_stop_rgb(1, *hexc('#3f7330'))
    ctx.rectangle(-2000, 640, 6000, 1400)
    ctx.set_source(g)
    ctx.fill()
    rnd = random.Random(8)
    # барвінок / плющ на землі
    for i in range(420):
        x = rnd.uniform(-300, 2300)
        y = rnd.uniform(650, 1150)
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(rnd.uniform(0, 6.3))
        ell(ctx, 0, 0, rnd.uniform(7, 13), rnd.uniform(4, 7))
        fill(ctx, hexc(rnd.choice(['#6fae4a', '#4f8f36', '#87c25a'])), 0.9)
        ctx.restore()
    # промені сонця
    for k in range(5):
        x = 300 + k * 380 + 40 * math.sin(t * 0.3 + k)
        ctx.move_to(x, -200)
        ctx.line_to(x + 120, -200)
        ctx.line_to(x - 160, 1100)
        ctx.line_to(x - 330, 1100)
        ctx.close_path()
        fill(ctx, (1, 1, 0.85), 0.10)


def draw_big_tree(ctx, x, base_y, w=150):
    ctx.move_to(x - w / 2 - 30, base_y + 10)
    ctx.curve_to(x - w / 2, base_y - 60, x - w / 2 + 10, base_y - 500, x - w / 2 + 20, -400)
    ctx.line_to(x + w / 2 - 20, -400)
    ctx.curve_to(x + w / 2 - 10, base_y - 500, x + w / 2, base_y - 60, x + w / 2 + 30, base_y + 10)
    ctx.close_path()
    ctx.save()
    ctx.clip_preserve()
    g = cairo.LinearGradient(x - w / 2, 0, x + w / 2, 0)
    g.add_color_stop_rgb(0, *hexc('#8a7a5c'))
    g.add_color_stop_rgb(0.4, *hexc('#a6987a'))
    g.add_color_stop_rgb(1, *hexc('#5a4e3a'))
    ctx.set_source(g)
    ctx.fill()
    rnd = random.Random(int(x))
    for i in range(40):  # кора і мох
        yy = rnd.uniform(-400, base_y)
        xx = x + rnd.uniform(-w / 2, w / 2)
        ctx.move_to(xx, yy)
        ctx.line_to(xx + rnd.uniform(-4, 4), yy + rnd.uniform(30, 80))
        stroke(ctx, hexc('#4a3f2e'), 3, 0.5)
    for i in range(14):
        ell(ctx, x - w / 2 + rnd.uniform(0, w * 0.6), rnd.uniform(base_y - 420, base_y),
            rnd.uniform(12, 30), rnd.uniform(18, 40))
        fill(ctx, hexc('#6f8f3a'), 0.55)
    ctx.restore()
    ctx.move_to(x - w / 2 - 30, base_y + 10)
    ctx.curve_to(x - w / 2, base_y - 60, x - w / 2 + 10, base_y - 500, x - w / 2 + 20, -400)
    ctx.move_to(x + w / 2 - 20, -400)
    ctx.curve_to(x + w / 2 - 10, base_y - 500, x + w / 2, base_y - 60, x + w / 2 + 30, base_y + 10)
    stroke(ctx, OL, 4.5)


def draw_log(ctx, x, y=GROUND_Y, w=300, h=130):
    rrect(ctx, x - w / 2, y - h, w, h - 10, 40)
    fill_ol(ctx, hexc('#7a5a3a'), 4.5)
    for k in range(4):
        ctx.move_to(x - w / 2 + 30, y - h + 22 + k * 24)
        ctx.line_to(x + w / 2 - 40, y - h + 22 + k * 24)
        stroke(ctx, hexc('#5a3e26'), 3, 0.7)
    ell(ctx, x + w / 2 - 20, y - h / 2 - 5, 30, h / 2 - 8)
    fill_ol(ctx, hexc('#c9a06a'), 4)
    for r in (8, 16, 24):
        ell(ctx, x + w / 2 - 20, y - h / 2 - 5, r * 0.6, r * 1.2)
        stroke(ctx, hexc('#8a6a42'), 2)
