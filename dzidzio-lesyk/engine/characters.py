"""Два постійні персонажі серіалу: Стефко та Ромцьо.

Кожен персонаж малюється з пози P (словник). Локальні координати: (0,0) — між ступнями,
вісь y вниз, +x — у бік партнера (персонаж дзеркалиться через face=-1).
Руки задаються цілями кистей hand_L / hand_R у «зовнішніх» координатах відносно плеча:
x>0 — від тіла назовні, y>0 — вниз. Лікті рахуються через IK.
"""
import math

from .toon import (OL, clamp, ell, fill, fill_ol, hexc, lerp, limb, offset_line, rrect,
                   shade, smooth, star, stroke)

DEFAULT_POSE = dict(
    x=0.0, y=930.0, s=1.0, face=1, bob=0.0, lean=0.0, sit=0.0, liftL=0.0, liftR=0.0,
    hand_L=(12.0, 140.0), hand_R=(12.0, 140.0), point_R=0.0, point_L=0.0,
    tilt=0.0, look=(0.6, 0.0), brow_angle=0.0, brow_raise=0.0, smile=0.2, mouth=0.0,
    eye_open=1.0, cross=0.0, glasses_tilt=0.0, hat_on_head=1.0, breathe=0.0,
    meat_hat=0.0, cabbage_hat=0.0, stars=0.0, t=0.0, beard=1.0, tattoo=0.0, upside=0.0,
)

EMOTIONS = {
    "neutral":  dict(brow_angle=0.0, brow_raise=0.0, smile=0.2, eye_open=1.0, cross=0.0),
    "excited":  dict(brow_angle=-0.3, brow_raise=9.0, smile=1.0, eye_open=1.15, cross=0.0),
    "angry":    dict(brow_angle=1.0, brow_raise=-3.0, smile=-0.8, eye_open=0.9, cross=0.0),
    "shocked":  dict(brow_angle=-0.6, brow_raise=13.0, smile=-0.5, eye_open=1.4, cross=0.0),
    "smug":     dict(brow_angle=0.25, brow_raise=3.0, smile=0.85, eye_open=0.55, cross=0.0),
    "deadpan":  dict(brow_angle=0.3, brow_raise=-2.0, smile=-0.15, eye_open=0.5, cross=0.0),
    "sleepy":   dict(brow_angle=0.0, brow_raise=-3.0, smile=0.0, eye_open=0.12, cross=0.0),
    "hurt":     dict(brow_angle=-1.0, brow_raise=5.0, smile=-0.85, eye_open=0.95, cross=0.0),
    "sheepish": dict(brow_angle=-0.8, brow_raise=4.0, smile=0.35, eye_open=0.8, cross=0.0),
    "proud":    dict(brow_angle=-0.3, brow_raise=6.0, smile=0.9, eye_open=0.7, cross=0.0),
    "annoyed":  dict(brow_angle=0.65, brow_raise=0.0, smile=-0.45, eye_open=0.72, cross=0.0),
    "stunned":  dict(brow_angle=-0.5, brow_raise=7.0, smile=-0.2, eye_open=1.1, cross=1.0),
}


def ik(sx, sy, tx, ty, a, b, out_sign):
    dx, dy = tx - sx, ty - sy
    d = math.hypot(dx, dy) or 1e-3
    dc = clamp(d, abs(a - b) + 1, a + b - 0.5)
    ux, uy = dx / d, dy / d
    hx, hy = sx + ux * dc, sy + uy * dc
    th = math.atan2(uy, ux)
    A = math.acos(clamp((a * a + dc * dc - b * b) / (2 * a * dc), -1, 1))
    e1 = (sx + a * math.cos(th + A), sy + a * math.sin(th + A))
    e2 = (sx + a * math.cos(th - A), sy + a * math.sin(th - A))
    e = e1 if (e1[0] - e2[0]) * out_sign >= 0 else e2
    return e, (hx, hy)


# ---------------------------------------------------------------- facial helpers
def draw_eye(ctx, cx, cy, rx, ry, o, look, side, skin, cross=0.0, pr=5.0):
    if o < 0.1:
        ctx.move_to(cx - rx, cy)
        ctx.curve_to(cx - rx * 0.4, cy + ry * 0.45, cx + rx * 0.4, cy + ry * 0.45, cx + rx, cy)
        stroke(ctx, OL, 3.5)
        return
    k = max(1.0, o)
    erx, ery = rx * min(1.2, k), ry * k
    ell(ctx, cx, cy, erx, ery)
    ctx.save()
    ctx.set_source_rgb(1, 1, 1)
    ctx.fill_preserve()
    ctx.clip()
    px = cx + look[0] * erx * 0.42 - side * cross * erx * 0.55
    py = cy + look[1] * ery * 0.42
    prr = pr * (0.8 if o > 1.25 else 1.0)
    ell(ctx, px, py, prr, prr)
    fill(ctx, (0.12, 0.08, 0.06))
    ell(ctx, px + prr * 0.35, py - prr * 0.4, prr * 0.35, prr * 0.35)
    fill(ctx, (1, 1, 1))
    if o < 1:
        lid = cy - ery + 2 * ery * (1 - o)
        ctx.rectangle(cx - erx - 2, cy - ery - 4, 2 * erx + 4, lid - (cy - ery - 4))
        fill(ctx, skin)
        ctx.move_to(cx - erx, lid)
        ctx.line_to(cx + erx, lid)
        stroke(ctx, OL, 3.5)
    ctx.restore()
    ell(ctx, cx, cy, erx, ery)
    stroke(ctx, OL, 3)


def draw_brow(ctx, cx, cy, w, angle, raise_, thick, side, col):
    inner_x, outer_x = cx - side * w / 2, cx + side * w / 2
    iy = cy - raise_ + angle * 9
    oy = cy - raise_ - angle * 3
    ctx.move_to(inner_x, iy)
    ctx.curve_to(lerp(inner_x, outer_x, 0.35), iy - 7 - raise_ * 0.2,
                 lerp(inner_x, outer_x, 0.75), oy - 6, outer_x, oy)
    stroke(ctx, col, thick)


def mouth_path(ctx, cx, cy, w, op, smile):
    hw = w / 2 * (1 - 0.12 * min(op, 1))
    cyc = cy - smile * 6
    h = 3 + op * w * 0.8
    ctx.move_to(cx - hw, cyc)
    ctx.curve_to(cx - hw * 0.5, cy - 2 + smile * 3, cx + hw * 0.5, cy - 2 + smile * 3, cx + hw, cyc)
    ctx.curve_to(cx + hw * 0.75, cy + h + smile * 3, cx - hw * 0.75, cy + h + smile * 3, cx - hw, cyc)
    ctx.close_path()
    return hw, h


def draw_mouth(ctx, cx, cy, w, op, smile):
    if op < 0.07:
        hw = w / 2
        ctx.move_to(cx - hw, cy - smile * 6)
        ctx.curve_to(cx - hw * 0.4, cy + smile * 7, cx + hw * 0.4, cy + smile * 7, cx + hw, cy - smile * 6)
        stroke(ctx, OL, 4)
        return
    hw, h = mouth_path(ctx, cx, cy, w, op, smile)
    ctx.save()
    ctx.set_source_rgb(0.33, 0.07, 0.09)
    ctx.fill_preserve()
    ctx.clip()
    ctx.rectangle(cx - hw, cy - 12, 2 * hw, 10 + h * 0.2)
    fill(ctx, (0.98, 0.97, 0.92))
    ell(ctx, cx, cy + h * 0.95, hw * 0.6, h * 0.42)
    fill(ctx, (0.85, 0.33, 0.38))
    ctx.restore()
    mouth_path(ctx, cx, cy, w, op, smile)
    stroke(ctx, OL, 3.5)


# ---------------------------------------------------------------- base
class Toon:
    LEG = 200
    SEAT = 135
    HIP_W = 25
    TORSO = 160
    SH = 60
    SH_DY = 12
    UA = 80
    FA = 76
    HEAD_UP = 70
    SKIN = hexc('#e9b089')

    def shoulder(self, side):
        return side * self.SH, -self.TORSO + self.SH_DY

    def hand_pos(self, P, side):
        """Кисть у локальних координатах тулуба (після IK)."""
        sx, sy = self.shoulder(side)
        ox, oy = P['hand_R'] if side > 0 else P['hand_L']
        tx, ty = sx + side * ox, sy + oy
        e, h = ik(sx, sy, tx, ty, self.UA, self.FA, side)
        return (sx, sy), e, h

    def draw(self, ctx, P, props=None):
        props = props or {}
        ctx.save()
        ctx.translate(P['x'], P['y'])
        ctx.scale(P['s'] * P['face'], P['s'])
        sit = P['sit']
        hip_y = -(self.LEG * (1 - sit) + self.SEAT * sit) + P['bob']
        for side in (-1, 1):
            lift = P['liftL'] if side < 0 else P['liftR']
            hx = side * self.HIP_W
            fx, fy = side * (self.HIP_W + 8 + 14 * sit), -lift
            fy = min(fy, 0)
            if P['bob'] < 0 and sit > 0.5:  # підстрибування сидячи — ноги теж
                fy += P['bob'] * 0.3
            sk = ((hx + fx) / 2 + side * (5 + lift * 0.5), (hip_y + fy) / 2)
            kk = (side * (self.HIP_W + 18), hip_y + 16)
            knee = (lerp(sk[0], kk[0], sit), lerp(sk[1], kk[1], sit))
            self.draw_leg(ctx, (hx, hip_y), knee, (fx, fy), side, sit)
        ctx.save()
        ctx.translate(0, hip_y)
        ctx.rotate(math.radians(P['lean']))
        br = 1 + 0.012 * math.sin(P['t'] * 2.4 + P['breathe'])
        ctx.scale(1, br)
        self.draw_torso(ctx, P)
        ctx.save()
        ctx.translate(0, -self.TORSO)
        ctx.rotate(math.radians(P['tilt']))
        ctx.translate(0, -self.HEAD_UP)
        self.draw_head(ctx, P)
        ctx.restore()
        for side in (-1, 1):
            s, e, h = self.hand_pos(P, side)
            self.draw_arm(ctx, s, e, h, side)
            pr = props.get('R' if side > 0 else 'L')
            if pr:
                ctx.save()
                # реквізит малюється без дзеркалення (щоб написи читались)
                pr(ctx, h, P)
                ctx.restore()
            self.draw_hand(ctx, e, h, side, P['point_R'] if side > 0 else P['point_L'])
        ctx.restore()
        ctx.restore()

    def draw_hand(self, ctx, e, h, side, point):
        r = self.HAND_R
        if point > 0.5:
            dx, dy = h[0] - e[0], h[1] - e[1]
            L = math.hypot(dx, dy) or 1
            ctx.move_to(*h)
            ctx.line_to(h[0] + dx / L * r * 1.9, h[1] + dy / L * r * 1.9)
            stroke(ctx, OL, 12)
            ctx.move_to(*h)
            ctx.line_to(h[0] + dx / L * r * 1.9, h[1] + dy / L * r * 1.9)
            stroke(ctx, self.SKIN, 6)
        ell(ctx, h[0], h[1], r, r * 0.95)
        fill_ol(ctx, self.SKIN, 4)
        ell(ctx, h[0] - side * r * 0.3, h[1] - r * 0.25, r * 0.35, r * 0.25)
        fill(ctx, (1, 1, 1), 0.25)


# ---------------------------------------------------------------- Стефко
class Dzidzio(Toon):
    LEG = 185
    SEAT = 130
    HIP_W = 30
    TORSO = 168
    SH = 74
    SH_DY = 14
    UA = 80
    FA = 76
    HEAD_UP = 64
    HAND_R = 18
    SKIN = hexc('#eab38b')
    SKIN_D = hexc('#cf8f66')
    BEARD = hexc('#4a3021')
    BEARD_D = hexc('#2f1e15')
    BEARD_L = hexc('#6e4a32')
    SHIRT = hexc('#f6f2e7')
    RED = hexc('#c0262d')
    PANTS = hexc('#30324a')

    def draw_leg(self, ctx, hip, knee, foot, side, sit):
        limb(ctx, [hip, knee, foot], 50, self.PANTS)
        ell(ctx, foot[0] + side * 12, foot[1] - 12, 34, 17)
        fill_ol(ctx, hexc('#1d1612'), 4)
        ell(ctx, foot[0] + side * 4, foot[1] - 20, 14, 5)
        fill(ctx, (1, 1, 1), 0.18)

    def embroidery(self, ctx, x0, x1, y, h, step=16):
        ctx.rectangle(x0, y - h / 2, x1 - x0, h)
        fill(ctx, self.RED)
        x = x0 + step / 2
        while x < x1:
            ctx.move_to(x, y - h * 0.38)
            ctx.line_to(x + h * 0.32, y)
            ctx.line_to(x, y + h * 0.38)
            ctx.line_to(x - h * 0.32, y)
            ctx.close_path()
            fill(ctx, (0.08, 0.06, 0.06))
            ell(ctx, x + step / 2, y, 2, 2)
            fill(ctx, hexc('#f2c84b'))
            x += step

    def torso_path(self, ctx):
        ctx.move_to(-62, 6)
        ctx.curve_to(-98, -40, -94, -122, -76, -150)
        ctx.curve_to(-60, -172, 60, -172, 76, -150)
        ctx.curve_to(94, -122, 98, -40, 62, 6)
        ctx.curve_to(30, 16, -30, 16, -62, 6)
        ctx.close_path()

    def draw_torso(self, ctx, P):
        self.torso_path(ctx)
        ctx.save()
        ctx.clip_preserve()
        ctx.set_source_rgb(*self.SHIRT)
        ctx.fill()
        # тінь справа (світло зліва-згори)
        ctx.move_to(40, 20)
        ctx.curve_to(80, -40, 85, -120, 60, -175)
        ctx.line_to(120, -175)
        ctx.line_to(120, 20)
        ctx.close_path()
        fill(ctx, (0.55, 0.55, 0.7), 0.22)
        # складки
        for x0 in (-40, 20):
            ctx.move_to(x0, -20)
            ctx.curve_to(x0 + 6, -50, x0 - 4, -80, x0 + 4, -110)
            stroke(ctx, (0.6, 0.6, 0.7), 2.5, 0.5)
        # вишивка: пазуха і низ
        ctx.save()
        ctx.translate(0, 0)
        ctx.rectangle(-11, -170, 22, 110)
        fill(ctx, self.RED)
        y = -164
        while y < -66:
            ctx.move_to(0, y)
            ctx.line_to(7, y + 7)
            ctx.line_to(0, y + 14)
            ctx.line_to(-7, y + 7)
            ctx.close_path()
            fill(ctx, (0.08, 0.06, 0.06))
            y += 16
        ctx.restore()
        self.embroidery(ctx, -110, 110, -34, 16)
        # пояс-крайка
        ctx.rectangle(-110, -22, 220, 22)
        fill(ctx, hexc('#9e1d24'))
        for x in range(-100, 110, 14):
            ctx.move_to(x, -20)
            ctx.line_to(x + 7, -2)
            stroke(ctx, hexc('#e9b949'), 2.5, 0.8)
        ctx.restore()
        self.torso_path(ctx)
        stroke(ctx, OL, 4.5)
        # вузол пояса
        ctx.move_to(-66, -10)
        ctx.curve_to(-78, 10, -70, 30, -80, 48)
        ctx.line_to(-66, 46)
        ctx.curve_to(-60, 25, -64, 10, -56, -10)
        ctx.close_path()
        fill_ol(ctx, hexc('#9e1d24'), 3)

    def draw_arm(self, ctx, s, e, h, side):
        limb(ctx, [s, e, h], 38, self.SHIRT)
        # тінь рукава
        ctx.move_to(*offset_line([s, e, h], -side * 9)[0])
        for p in offset_line([s, e, h], -side * 9)[1:]:
            ctx.line_to(*p)
        stroke(ctx, (0.55, 0.55, 0.7), 10, 0.18)
        dx, dy = h[0] - e[0], h[1] - e[1]
        L = math.hypot(dx, dy) or 1
        c0 = (h[0] - dx / L * 26, h[1] - dy / L * 26)
        c1 = (h[0] - dx / L * 12, h[1] - dy / L * 12)
        ctx.move_to(*c0)
        ctx.line_to(*c1)
        stroke(ctx, OL, 46, cap=0)
        ctx.move_to(*c0)
        ctx.line_to(*c1)
        stroke(ctx, self.RED, 38, cap=0)
        for k in (0.25, 0.5, 0.75):
            ell(ctx, lerp(c0[0], c1[0], k), lerp(c0[1], c1[1], k), 3, 3)
            fill(ctx, (0.08, 0.06, 0.06))

    def draw_head(self, ctx, P):
        fx = 7
        skin = self.SKIN
        # вуха
        for sd in (-1, 1):
            ell(ctx, sd * 62, 2, 13, 19)
            fill_ol(ctx, skin, 3.5)
        # голова
        ell(ctx, 0, 0, 64, 72)
        fill_ol(ctx, skin, 4.5)
        # рум'янець
        for sd in (-1, 1):
            ell(ctx, fx + sd * 40, 8, 13, 8)
            fill(ctx, (0.9, 0.35, 0.3), 0.28)
        # підборіддя (видно, коли борода поголена)
        if P['beard'] < 1:
            cpts = [(-64, -16), (-60, 40), (-40, 84), (-12, 104), (fx, 106), (30, 100), (52, 74),
                    (62, 30), (64, -16)]
            smooth(ctx, cpts, closed=False)
            ctx.close_path()
            fill_ol(ctx, skin, 4)
            smooth(ctx, cpts, closed=False)
            ctx.close_path()
            ctx.save()
            ctx.clip()
            ctx.rectangle(-70, 20, 140, 100)
            fill(ctx, (0.35, 0.3, 0.3), 0.12)
            if P['tattoo'] > 0:
                from .toon import text_center
                ctx.save()
                ctx.translate(fx, 0)
                ctx.rotate(-0.04)
                text_center(ctx, "РОМЦЬО —", -5, 70, 10.5, (0.12, 0.2, 0.45), alpha=0.9 * P['tattoo'])
                text_center(ctx, "ДОВБОЙОБ", -5, 86, 10.8, (0.12, 0.2, 0.45), alpha=0.9 * P['tattoo'])
                ctx.restore()
            ctx.restore()
        if P['beard'] > 0:
            ctx.save()
            if P['beard'] < 1:  # голимо справа наліво
                ctx.rectangle(-80, -40, 160 * P['beard'], 180)
                ctx.clip()
            # борода
            bpts = [(-64, -16), (-66, 24), (-60, 62), (-44, 96), (-20, 118), (8, 124), (34, 112),
                    (54, 88), (66, 52), (66, 14), (64, -16), (46, 6), (28, 24), (fx, 28),
                    (-20, 24), (-44, 6)]
            smooth(ctx, bpts)
            ctx.save()
            ctx.clip_preserve()
            ctx.set_source_rgb(*self.BEARD)
            ctx.fill()
            ell(ctx, 40, 70, 40, 60)
            fill(ctx, self.BEARD_D, 0.5)
            for i in range(12):
                x = -50 + i * 9
                ctx.move_to(x, 30 + (i % 3) * 8)
                ctx.curve_to(x + 4, 60, x - 3, 90, x + 2, 112)
                stroke(ctx, self.BEARD_L if i % 2 else self.BEARD_D, 2.5, 0.7)
            ctx.restore()
            smooth(ctx, bpts)
            stroke(ctx, OL, 4)
            ctx.restore()
        # рот
        draw_mouth(ctx, fx, 50, 40, P['mouth'], P['smile'])
        # вуса
        for sd in (-1, 1) if P['beard'] > 0.3 else ():
            ctx.move_to(fx, 33)
            ctx.curve_to(fx + sd * 14, 26, fx + sd * 34, 30, fx + sd * 42, 48)
            ctx.curve_to(fx + sd * 30, 44, fx + sd * 16, 44, fx, 40)
            ctx.close_path()
            fill_ol(ctx, self.BEARD_D, 2.5)
        # ніс
        ell(ctx, fx + 3, 14, 20, 17)
        fill_ol(ctx, self.SKIN_D, 4)
        ell(ctx, fx - 3, 8, 7, 5)
        fill(ctx, (1, 1, 1), 0.35)
        for sd in (-1, 1):
            ell(ctx, fx + 3 + sd * 8, 22, 3.5, 2.5)
            fill(ctx, (0.35, 0.15, 0.1))
        # очі
        ex, ey = 27, -16
        for sd in (-1, 1):
            draw_eye(ctx, fx + sd * ex, ey, 10, 11, P['eye_open'], P['look'], sd, skin,
                     P['cross'], 5.5)
        # окуляри
        ctx.save()
        ctx.translate(fx, ey)
        ctx.rotate(math.radians(P['glasses_tilt']))
        for sd in (-1, 1):
            ell(ctx, sd * ex, 0, 23, 22)
            ctx.set_source_rgba(0.8, 0.9, 1.0, 0.12)
            ctx.fill_preserve()
            stroke(ctx, (0.06, 0.05, 0.05), 6.5)
            ctx.move_to(sd * ex - 12, -12)
            ctx.line_to(sd * ex - 4, -16)
            stroke(ctx, (1, 1, 1), 2.5, 0.6)
        ctx.move_to(-ex + 22, -3)
        ctx.curve_to(-6, -10, 6, -10, ex - 22, -3)
        stroke(ctx, (0.06, 0.05, 0.05), 5)
        for sd in (-1, 1):
            ctx.move_to(sd * (ex + 22), -4)
            ctx.line_to(sd * 60, -2)
            stroke(ctx, (0.06, 0.05, 0.05), 4.5)
        ctx.restore()
        # брови
        for sd in (-1, 1):
            draw_brow(ctx, fx + sd * ex, -48, 34, P['brow_angle'], P['brow_raise'], 10, sd,
                      self.BEARD_D)
        # волосся з-під капелюха
        for sd in (-1, 1):
            smooth(ctx, [(sd * 50, -58), (sd * 66, -44), (sd * 70, -20), (sd * 62, -8),
                         (sd * 58, -30), (sd * 48, -46)])
            fill_ol(ctx, self.BEARD, 3)
        if P['hat_on_head'] > 0.5:
            self.draw_hat(ctx, P)
        if P['meat_hat'] > 0:
            from .world import draw_meat
            ctx.save()
            ctx.translate(-4, -100 - (1 - P['meat_hat']) * 40)
            ctx.rotate(math.radians(-14))
            draw_meat(ctx, 0, 0, 0.0, 0.62, squash=0.85, drips=True)
            ctx.restore()

    def draw_hat(self, ctx, P):
        brown, dark = hexc('#6d4524'), hexc('#2a1a10')
        # перо
        ctx.save()
        ctx.translate(40, -78)
        ctx.rotate(math.radians(-38 + 3 * math.sin(P['t'] * 3)))
        smooth(ctx, [(0, 0), (12, -30), (16, -70), (8, -105), (-2, -70), (-6, -30)])
        fill_ol(ctx, hexc('#2f7d4a'), 3)
        for k in range(5):
            ctx.move_to(-2, -18 - k * 17)
            ctx.line_to(12, -26 - k * 17)
            stroke(ctx, hexc('#f0c23a'), 3)
        ctx.move_to(4, 0)
        ctx.line_to(6, -98)
        stroke(ctx, OL, 1.8)
        ctx.restore()
        # тулія
        ctx.move_to(-54, -64)
        ctx.curve_to(-58, -96, -50, -124, -26, -126)
        ctx.curve_to(-8, -118, 8, -118, 26, -126)
        ctx.curve_to(50, -124, 58, -96, 54, -64)
        ctx.close_path()
        fill_ol(ctx, brown, 4)
        ctx.move_to(-56, -82)
        ctx.curve_to(-20, -76, 20, -76, 56, -82)
        ctx.line_to(56, -66)
        ctx.curve_to(20, -60, -20, -60, -56, -66)
        ctx.close_path()
        fill_ol(ctx, dark, 3)
        # криси
        ctx.move_to(-98, -60)
        ctx.curve_to(-60, -78, 60, -78, 98, -60)
        ctx.curve_to(80, -46, -80, -46, -98, -60)
        ctx.close_path()
        fill_ol(ctx, brown, 4)
        ctx.move_to(-60, -100)
        ctx.curve_to(-50, -118, -30, -120, -20, -118)
        stroke(ctx, (1, 1, 1), 3, 0.25)


# ---------------------------------------------------------------- Ромцьо
class _Slim(Toon):
    """Базова худорлява фігура (спортивний костюм) для Ромця та Владіка."""
    LEG = 232
    SEAT = 135
    HIP_W = 21
    TORSO = 158
    SH = 50
    SH_DY = 12
    UA = 82
    FA = 78
    HEAD_UP = 84
    HAND_R = 15
    SKIN = hexc('#f0c39c')
    SKIN_D = hexc('#d89a72')
    HAIR = hexc('#2a221e')
    BLUE = hexc('#1f4fb3')
    BLUE_D = hexc('#163a86')

    def draw_leg(self, ctx, hip, knee, foot, side, sit):
        pts = [hip, knee, foot]
        limb(ctx, pts, 34, self.BLUE)
        for d in (11, 6):
            o = offset_line(pts, -side * d)
            ctx.move_to(*o[0])
            for p in o[1:]:
                ctx.line_to(*p)
            stroke(ctx, (1, 1, 1), 2.6)
        ell(ctx, foot[0] + side * 10, foot[1] - 11, 30, 14)
        fill_ol(ctx, (0.97, 0.97, 0.97), 4)
        ctx.move_to(foot[0] + side * 10 - 28, foot[1] - 4)
        ctx.line_to(foot[0] + side * 10 + 28, foot[1] - 4)
        stroke(ctx, (0.6, 0.6, 0.65), 4)

    def torso_path(self, ctx):
        ctx.move_to(-40, 6)
        ctx.curve_to(-44, -40, -44, -100, -52, -140)
        ctx.curve_to(-42, -164, 42, -164, 52, -140)
        ctx.curve_to(44, -100, 44, -40, 40, 6)
        ctx.curve_to(20, 12, -20, 12, -40, 6)
        ctx.close_path()

    def draw_torso(self, ctx, P):
        # шия
        ctx.rectangle(-11, -192, 22, 46)
        fill_ol(ctx, self.SKIN, 3.5)
        ctx.move_to(-2, -172)
        ctx.curve_to(3, -176, 5, -170, 2, -166)
        stroke(ctx, OL, 2)
        self.torso_path(ctx)
        ctx.save()
        ctx.clip_preserve()
        ctx.set_source_rgb(*self.BLUE)
        ctx.fill()
        ctx.move_to(22, 20)
        ctx.curve_to(40, -40, 44, -120, 30, -170)
        ctx.line_to(80, -170)
        ctx.line_to(80, 20)
        ctx.close_path()
        fill(ctx, self.BLUE_D, 0.6)
        ctx.rectangle(-60, -8, 120, 20)
        fill(ctx, self.BLUE_D)
        ctx.move_to(0, -158)
        ctx.line_to(0, 6)
        stroke(ctx, (0.85, 0.87, 0.9), 3)
        ell(ctx, 0, -120, 4, 6)
        fill(ctx, (0.85, 0.87, 0.9))
        # лампаси на плечах
        for sd in (-1, 1):
            ctx.move_to(sd * 30, -160)
            ctx.curve_to(sd * 44, -150, sd * 48, -146, sd * 52, -138)
            stroke(ctx, (1, 1, 1), 3)
        ctx.restore()
        self.torso_path(ctx)
        stroke(ctx, OL, 4.5)
        # комір
        ctx.move_to(-24, -150)
        ctx.line_to(-20, -168)
        ctx.line_to(20, -168)
        ctx.line_to(24, -150)
        ctx.curve_to(8, -156, -8, -156, -24, -150)
        ctx.close_path()
        fill_ol(ctx, self.BLUE_D, 3.5)

    def draw_arm(self, ctx, s, e, h, side):
        pts = [s, e, h]
        limb(ctx, pts, 30, self.BLUE)
        for d in (10, 5):
            o = offset_line(pts, side * d)
            ctx.move_to(*o[0])
            for p in o[1:-1]:
                ctx.line_to(*p)
            dx, dy = h[0] - e[0], h[1] - e[1]
            L = math.hypot(dx, dy) or 1
            ctx.line_to(o[-1][0] - dx / L * 14, o[-1][1] - dy / L * 14)
            stroke(ctx, (1, 1, 1), 2.4)
        dx, dy = h[0] - e[0], h[1] - e[1]
        L = math.hypot(dx, dy) or 1
        c0 = (h[0] - dx / L * 16, h[1] - dy / L * 16)
        ctx.move_to(*c0)
        ctx.line_to(h[0] - dx / L * 8, h[1] - dy / L * 8)
        stroke(ctx, OL, 36, cap=0)
        ctx.move_to(*c0)
        ctx.line_to(h[0] - dx / L * 8, h[1] - dy / L * 8)
        stroke(ctx, self.BLUE_D, 28, cap=0)

    def face_path(self, ctx):
        smooth(ctx, [(0, -66), (36, -58), (50, -26), (48, 12), (38, 44), (18, 64), (0, 68),
                     (-18, 64), (-38, 44), (-48, 12), (-50, -26), (-36, -58)])

    def draw_head(self, ctx, P):
        fx = 7
        skin = self.SKIN
        for sd in (-1, 1):
            ell(ctx, sd * 49, 4, 11, 16)
            fill_ol(ctx, skin, 3.5)
        self.face_path(ctx)
        fill_ol(ctx, skin, 4.5)
        # щетина
        ctx.save()
        self.face_path(ctx)
        ctx.clip()
        ctx.move_to(-50, 18)
        ctx.curve_to(-30, 34, 30, 34, 50, 18)
        ctx.line_to(50, 80)
        ctx.line_to(-50, 80)
        ctx.close_path()
        fill(ctx, (0.35, 0.3, 0.3), 0.16)
        ctx.restore()
        draw_mouth(ctx, fx + 2, 38, 32, P['mouth'], P['smile'])
        # ніс
        ctx.move_to(fx + 1, -6)
        ctx.curve_to(fx + 4, 4, fx + 10, 12, fx + 10, 17)
        ctx.curve_to(fx + 8, 23, fx - 2, 23, fx - 4, 18)
        stroke(ctx, OL, 3.5)
        ex, ey = 20, -10
        for sd in (-1, 1):
            draw_eye(ctx, fx + sd * ex, ey, 8.5, 10, P['eye_open'], P['look'], sd, skin,
                     P['cross'], 4.6)
        ctx.save()
        ctx.translate(fx, ey)
        ctx.rotate(math.radians(P['glasses_tilt']))
        for sd in (-1, 1):
            rrect(ctx, sd * ex - 18, -14, 36, 27, 6)
            ctx.set_source_rgba(0.8, 0.9, 1.0, 0.12)
            ctx.fill_preserve()
            stroke(ctx, (0.06, 0.05, 0.05), 5)
            ctx.move_to(sd * ex - 11, -8)
            ctx.line_to(sd * ex - 4, -10)
            stroke(ctx, (1, 1, 1), 2.2, 0.6)
        ctx.move_to(-2, -4)
        ctx.line_to(2, -4)
        stroke(ctx, (0.06, 0.05, 0.05), 4)
        for sd in (-1, 1):
            ctx.move_to(sd * (ex + 18), -6)
            ctx.line_to(sd * 48, -4)
            stroke(ctx, (0.06, 0.05, 0.05), 4)
        ctx.restore()
        for sd in (-1, 1):
            draw_brow(ctx, fx + sd * ex, -36, 28, P['brow_angle'], P['brow_raise'], 7, sd,
                      self.HAIR)
        # волосся з чубом
        smooth(ctx, [(-50, -14), (-54, -46), (-36, -70), (-8, -82), (8, -96), (34, -94),
                     (52, -74), (54, -42), (50, -16), (44, -40), (24, -52), (-6, -54),
                     (-34, -46), (-46, -32)])
        fill_ol(ctx, self.HAIR, 4)
        ctx.move_to(4, -88)
        ctx.curve_to(18, -84, 30, -76, 40, -66)
        stroke(ctx, (1, 1, 1), 3, 0.22)
        if P['cabbage_hat'] > 0:
            from .world import draw_cabbage
            draw_cabbage(ctx, 0, -92 - (1 - P['cabbage_hat']) * 30, 1.0, squash=0.9)
        if P['stars'] > 0:
            for i in range(4):
                a = P['t'] * 5 + i * math.pi / 2
                star(ctx, 70 * math.cos(a), -110 + 18 * math.sin(a), 13, 6, 5, a)
                fill_ol(ctx, hexc('#ffd83a'), 2.5, alpha=P['stars'])


# ---------------------------------------------------------------- Ромцьо (шкірянка)
class Lesyk(_Slim):
    """Ромцьо: коротке темне волосся, прямокутні окуляри, шкіряна куртка поверх футболки."""
    SH = 54
    LEATHER = hexc('#26211f')
    LEATHER_L = hexc('#4a403b')
    TEE = hexc('#8d949c')
    JEANS = hexc('#2e3a55')

    def draw_leg(self, ctx, hip, knee, foot, side, sit):
        limb(ctx, [hip, knee, foot], 34, self.JEANS)
        ell(ctx, foot[0] + side * 10, foot[1] - 11, 30, 14)
        fill_ol(ctx, (0.97, 0.97, 0.97), 4)
        ctx.move_to(foot[0] + side * 10 - 28, foot[1] - 4)
        ctx.line_to(foot[0] + side * 10 + 28, foot[1] - 4)
        stroke(ctx, (0.6, 0.6, 0.65), 4)

    def draw_torso(self, ctx, P):
        ctx.rectangle(-11, -192, 22, 46)
        fill_ol(ctx, self.SKIN, 3.5)
        self.torso_path(ctx)
        ctx.save()
        ctx.clip_preserve()
        ctx.set_source_rgb(*self.LEATHER)
        ctx.fill()
        # футболка в розстебнутій куртці
        ctx.move_to(-20, -162)
        ctx.line_to(20, -162)
        ctx.line_to(16, 10)
        ctx.line_to(-16, 10)
        ctx.close_path()
        fill_ol(ctx, self.TEE, 3)
        # лацкани
        for sd in (-1, 1):
            ctx.move_to(sd * 20, -162)
            ctx.line_to(sd * 42, -150)
            ctx.line_to(sd * 22, -95)
            ctx.close_path()
            fill_ol(ctx, self.LEATHER_L, 3)
        ctx.move_to(-38, -120)
        ctx.curve_to(-34, -80, -36, -40, -30, -10)
        stroke(ctx, (1, 1, 1), 3, 0.18)
        ctx.rectangle(-60, -8, 120, 20)
        fill(ctx, self.LEATHER_L)
        ctx.restore()
        self.torso_path(ctx)
        stroke(ctx, OL, 4.5)

    def draw_arm(self, ctx, s, e, h, side):
        limb(ctx, [s, e, h], 30, self.LEATHER)
        ctx.move_to(s[0], s[1] + 4)
        ctx.line_to(*e)
        stroke(ctx, (1, 1, 1), 3, 0.15)
        dx, dy = h[0] - e[0], h[1] - e[1]
        L = math.hypot(dx, dy) or 1
        ctx.move_to(h[0] - dx / L * 16, h[1] - dy / L * 16)
        ctx.line_to(h[0] - dx / L * 8, h[1] - dy / L * 8)
        stroke(ctx, OL, 34, cap=0)
        ctx.move_to(h[0] - dx / L * 16, h[1] - dy / L * 16)
        ctx.line_to(h[0] - dx / L * 8, h[1] - dy / L * 8)
        stroke(ctx, self.LEATHER_L, 28, cap=0)


# ---------------------------------------------------------------- Владік
class Yulik(_Slim):
    """Владік: худорлявий, високий чуб, коротка борода, масивні темні окуляри,
    фірмовий синій спортивний костюм з білими лампасами, синтезатор на ремені."""
    LEG = 236
    SH = 48
    SKIN = hexc('#eec09a')
    HAIR = hexc('#1f1a18')

    def draw_torso(self, ctx, P):
        super().draw_torso(ctx, P)
        # ремінь синтезатора
        ctx.move_to(-44, -140)
        ctx.line_to(40, -30)
        stroke(ctx, OL, 9)
        ctx.move_to(-44, -140)
        ctx.line_to(40, -30)
        stroke(ctx, hexc('#c0262d'), 5)
        # кейтар по діагоналі
        ctx.save()
        ctx.translate(0, -40)
        ctx.rotate(-0.35)
        rrect(ctx, -78, -22, 156, 44, 12)
        fill_ol(ctx, (0.96, 0.96, 0.96), 4)
        for k in range(12):
            x = -64 + k * 10
            ctx.rectangle(x, -8, 9, 24)
            fill_ol(ctx, (1, 1, 1), 1.5)
            if k % 7 not in (2, 6):
                ctx.rectangle(x + 6, -8, 6, 14)
                fill(ctx, (0.1, 0.1, 0.1))
        rrect(ctx, 50, -18, 22, 10, 3)
        fill(ctx, hexc('#c0262d'))
        ctx.restore()

    def draw_head(self, ctx, P):
        fx = 7
        skin = self.SKIN
        for sd in (-1, 1):
            ell(ctx, sd * 49, 4, 11, 16)
            fill_ol(ctx, skin, 3.5)
        self.face_path(ctx)
        fill_ol(ctx, skin, 4.5)
        # тату на шиї (біля вуха)
        ctx.move_to(-40, 48)
        ctx.line_to(-34, 60)
        ctx.line_to(-44, 62)
        stroke(ctx, (0.2, 0.2, 0.3), 2.5, 0.7)
        # коротка борода по лінії щелепи + вуса
        ctx.save()
        self.face_path(ctx)
        ctx.clip()
        ctx.move_to(-52, 0)
        ctx.curve_to(-46, 30, -30, 30, fx - 16, 30)
        ctx.curve_to(fx - 6, 22, fx + 10, 22, fx + 20, 30)
        ctx.curve_to(34, 30, 46, 30, 52, 0)
        ctx.line_to(60, 90)
        ctx.line_to(-60, 90)
        ctx.close_path()
        fill(ctx, self.HAIR, 0.85)
        ctx.restore()
        self.face_path(ctx)
        stroke(ctx, OL, 4.5)
        draw_mouth(ctx, fx + 2, 40, 30, P['mouth'], P['smile'])
        ctx.move_to(fx - 14, 30)
        ctx.curve_to(fx - 4, 24, fx + 8, 24, fx + 18, 30)
        stroke(ctx, self.HAIR, 6)
        ctx.move_to(fx + 1, -6)
        ctx.curve_to(fx + 4, 4, fx + 10, 12, fx + 10, 17)
        ctx.curve_to(fx + 8, 23, fx - 2, 23, fx - 4, 18)
        stroke(ctx, OL, 3.5)
        ex, ey = 21, -10
        for sd in (-1, 1):
            draw_eye(ctx, fx + sd * ex, ey, 8.5, 10, P['eye_open'], P['look'], sd, skin,
                     P['cross'], 4.6)
        # масивні темні окуляри (очі ледь видно крізь скло)
        ctx.save()
        ctx.translate(fx, ey)
        ctx.rotate(math.radians(P['glasses_tilt']))
        for sd in (-1, 1):
            rrect(ctx, sd * ex - 21, -16, 42, 31, 9)
            ctx.set_source_rgba(0.08, 0.08, 0.12, 0.62)
            ctx.fill_preserve()
            stroke(ctx, (0.04, 0.04, 0.04), 8)
            ctx.move_to(sd * ex - 13, -9)
            ctx.line_to(sd * ex - 3, -12)
            stroke(ctx, (1, 1, 1), 3, 0.5)
        ctx.move_to(-2, -6)
        ctx.line_to(2, -6)
        stroke(ctx, (0.04, 0.04, 0.04), 7)
        ctx.restore()
        for sd in (-1, 1):
            draw_brow(ctx, fx + sd * ex, -40, 28, P['brow_angle'], P['brow_raise'] + 4, 7, sd,
                      self.HAIR)
        # фейд на скронях + високий чуб
        for sd in (-1, 1):
            smooth(ctx, [(sd * 50, -14), (sd * 53, -46), (sd * 40, -60), (sd * 42, -40)])
            fill(ctx, (0.45, 0.42, 0.42), 0.8)
        smooth(ctx, [(-44, -50), (-40, -78), (-20, -112), (10, -130), (40, -122),
                     (54, -98), (48, -58), (28, -62), (0, -64), (-24, -58)])
        fill_ol(ctx, self.HAIR, 4)
        for k in range(3):
            ctx.move_to(-20 + k * 16, -66)
            ctx.curve_to(-14 + k * 16, -96, 0 + k * 14, -116, 16 + k * 10, -122)
            stroke(ctx, (1, 1, 1), 2.5, 0.2)
        if P['stars'] > 0:
            for i in range(4):
                a = P['t'] * 5 + i * math.pi / 2
                star(ctx, 70 * math.cos(a), -130 + 18 * math.sin(a), 13, 6, 5, a)
                fill_ol(ctx, hexc('#ffd83a'), 2.5, alpha=P['stars'])


# ---------------------------------------------------------------- Поліцейські
class Cop(Toon):
    """Патрульний у темно-синій формі з написом «ПОЛІЦІЯ».
    variant='big'  — кремезний вусань із пузом; variant='small' — худий молодий."""
    NAVY = hexc('#1d2740')
    NAVY_L = hexc('#2c3a5c')
    BOOTS = hexc('#141414')

    def __init__(self, variant='big'):
        self.big = variant == 'big'
        if self.big:
            self.LEG, self.TORSO, self.SH, self.HIP_W = 180, 172, 76, 30
            self.UA, self.FA, self.HEAD_UP, self.HAND_R = 80, 76, 66, 18
            self.SKIN = hexc('#e8a985')
            self.HW, self.HH = 60, 66
        else:
            self.LEG, self.TORSO, self.SH, self.HIP_W = 225, 150, 46, 20
            self.UA, self.FA, self.HEAD_UP, self.HAND_R = 80, 76, 74, 15
            self.SKIN = hexc('#f2c6a2')
            self.HW, self.HH = 46, 58
        self.SEAT = 130
        self.SH_DY = 12

    def draw_leg(self, ctx, hip, knee, foot, side, sit):
        pts = [hip, knee, foot]
        limb(ctx, pts, 46 if self.big else 32, self.NAVY)
        o = offset_line(pts, -side * (10 if self.big else 7))
        ctx.move_to(*o[0])
        for p in o[1:]:
            ctx.line_to(*p)
        stroke(ctx, hexc('#d8b23a'), 2, 0.8)
        ell(ctx, foot[0] + side * 11, foot[1] - 12, 32 if self.big else 28, 15)
        fill_ol(ctx, self.BOOTS, 4)

    def torso_path(self, ctx):
        w, b = (66, 96) if self.big else (40, 42)
        s = self.SH
        T = self.TORSO
        ctx.move_to(-w, 6)
        ctx.curve_to(-b, -40, -b, -T * 0.7, -s, -T + 18)
        ctx.curve_to(-s * 0.8, -T - 4, s * 0.8, -T - 4, s, -T + 18)
        ctx.curve_to(b, -T * 0.7, b, -40, w, 6)
        ctx.curve_to(w * 0.5, 14, -w * 0.5, 14, -w, 6)
        ctx.close_path()

    def draw_torso(self, ctx, P):
        T = self.TORSO
        ctx.rectangle(-12, -T - 30, 24, 40)
        fill_ol(ctx, self.SKIN, 3.5)
        self.torso_path(ctx)
        ctx.save()
        ctx.clip_preserve()
        ctx.set_source_rgb(*self.NAVY)
        ctx.fill()
        ell(ctx, 50, -T / 2, 50, T)
        fill(ctx, (0, 0, 0), 0.18)
        # комір, гудзики, кишені
        for sd in (-1, 1):
            ctx.move_to(0, -T + 26)
            ctx.line_to(sd * 22, -T - 2)
            ctx.line_to(sd * 30, -T + 14)
            ctx.close_path()
            fill_ol(ctx, self.NAVY_L, 2.5)
        ctx.move_to(0, -T + 26)
        ctx.line_to(0, 0)
        stroke(ctx, self.NAVY_L, 3)
        for k in range(4):
            ell(ctx, 0, -T + 40 + k * 28, 3, 3)
            fill(ctx, hexc('#c9a640'))
        # жетон і напис
        x0 = -30 if self.big else -20
        ell(ctx, x0, -T + 58, 10, 12)
        fill_ol(ctx, hexc('#e0b83c'), 2.5)
        ctx.rectangle(4, -T + 50, 60 if self.big else 34, 16)
        fill(ctx, (0.05, 0.05, 0.08))
        from .toon import text_center
        if P['face'] > 0:
            text_center(ctx, "ПОЛІЦІЯ", 4 + (30 if self.big else 17), -T + 58,
                        11 if self.big else 7, (1, 1, 1))
        # ремінь із кобурою
        ctx.rectangle(-120, -24, 240, 18)
        fill(ctx, (0.08, 0.08, 0.08))
        rrect(ctx, -10, -27, 20, 24, 3)
        fill_ol(ctx, hexc('#b9bec6'), 2)
        ctx.restore()
        self.torso_path(ctx)
        stroke(ctx, OL, 4.5)
        hx = -(76 if self.big else 44)
        rrect(ctx, hx - 12, -34, 24, 44, 5)
        fill_ol(ctx, (0.1, 0.1, 0.1), 3)
        # шеврони на плечах
        for sd in (-1, 1):
            ell(ctx, sd * (self.SH - 6), -T + 28, 11, 14)
            fill_ol(ctx, hexc('#3a64c8'), 2.5)
            ell(ctx, sd * (self.SH - 6), -T + 32, 6, 6)
            fill(ctx, hexc('#f2cb3a'))

    def draw_arm(self, ctx, s, e, h, side):
        limb(ctx, [s, e, h], 34 if self.big else 26, self.NAVY)
        dx, dy = h[0] - e[0], h[1] - e[1]
        L = math.hypot(dx, dy) or 1
        ctx.move_to(h[0] - dx / L * 14, h[1] - dy / L * 14)
        ctx.line_to(h[0] - dx / L * 8, h[1] - dy / L * 8)
        stroke(ctx, self.NAVY_L, 30 if self.big else 24, cap=0)

    def draw_head(self, ctx, P):
        fx, hw, hh = 6, self.HW, self.HH
        skin = self.SKIN
        for sd in (-1, 1):
            ell(ctx, sd * hw, 4, 11, 16)
            fill_ol(ctx, skin, 3.5)
        ell(ctx, 0, 0, hw, hh)
        fill_ol(ctx, skin, 4.5)
        if self.big:
            ell(ctx, 0, hh * 0.55, hw * 0.75, hh * 0.35)
            fill(ctx, (0.5, 0.2, 0.15), 0.12)
            for sd in (-1, 1):
                ell(ctx, fx + sd * 34, 14, 11, 7)
                fill(ctx, (0.9, 0.3, 0.3), 0.3)
        mouth_y = 38 if self.big else 32
        draw_mouth(ctx, fx, mouth_y, 34 if self.big else 26, P['mouth'], P['smile'])
        if self.big:  # пишні вуса
            for sd in (-1, 1):
                ctx.move_to(fx, 22)
                ctx.curve_to(fx + sd * 18, 14, fx + sd * 44, 20, fx + sd * 50, 40)
                ctx.curve_to(fx + sd * 34, 32, fx + sd * 16, 32, fx, 30)
                ctx.close_path()
                fill_ol(ctx, hexc('#3a2a22'), 3)
        ell(ctx, fx + 3, 8, 13 if self.big else 9, 11 if self.big else 9)
        fill_ol(ctx, shade(skin, 0.9), 3.5)
        ex = 24 if self.big else 18
        for sd in (-1, 1):
            draw_eye(ctx, fx + sd * ex, -14, 9, 10, P['eye_open'], P['look'], sd, skin,
                     P['cross'], 4.8)
            draw_brow(ctx, fx + sd * ex, -32, 26, P['brow_angle'], P['brow_raise'],
                      8 if self.big else 6, sd, hexc('#3a2a22'))
        # кашкет
        top = -hh + 6
        ctx.move_to(-hw - 4, top + 26)
        ctx.curve_to(-hw - 6, top - 10, -hw * 0.6, top - 34, 0, top - 36)
        ctx.curve_to(hw * 0.6, top - 34, hw + 6, top - 10, hw + 4, top + 26)
        ctx.close_path()
        fill_ol(ctx, self.NAVY, 4)
        ctx.rectangle(-hw - 4, top + 14, 2 * hw + 8, 14)
        fill_ol(ctx, (0.06, 0.06, 0.08), 3)
        ctx.move_to(-hw * 0.2, top + 28)
        ctx.curve_to(hw * 0.4, top + 40, hw + 20, top + 42, hw + 34, top + 30)
        ctx.curve_to(hw + 10, top + 26, hw * 0.3, top + 24, -hw * 0.2, top + 28)
        ctx.close_path()
        fill_ol(ctx, (0.06, 0.06, 0.08), 3)
        ell(ctx, fx, top - 8, 12, 13)
        fill_ol(ctx, hexc('#e0b83c'), 2.5)
        ell(ctx, fx, top - 8, 6, 6)
        fill(ctx, hexc('#2f5fc4'))
        if P['stars'] > 0:
            for i in range(4):
                a = P['t'] * 5 + i * math.pi / 2
                star(ctx, 70 * math.cos(a), -100 + 18 * math.sin(a), 13, 6, 5, a)
                fill_ol(ctx, hexc('#ffd83a'), 2.5, alpha=P['stars'])


# ---------------------------------------------------------------- Гриць Павук
class Bodya(Toon):
    """Гриць Павук: засмаглий, жилавий, вуса підковою + щетина, кепка козирком назад,
    чорна майка, волохаті груди, сірі треники, шльопанці зі шкарпетками."""
    LEG, SEAT, HIP_W, TORSO, SH, SH_DY = 200, 130, 26, 165, 66, 14
    UA, FA, HEAD_UP, HAND_R = 82, 78, 70, 17
    SKIN = hexc('#d99a6c')
    SKIN_D = hexc('#b97a50')
    HAIR = hexc('#2b211b')
    TANK = hexc('#1b1b1e')
    PANTS = hexc('#7b7f88')
    CAP = hexc('#1f2a44')

    def draw_leg(self, ctx, hip, knee, foot, side, sit):
        limb(ctx, [hip, knee, foot], 40, self.PANTS)
        ell(ctx, foot[0] + side * 4, foot[1] - 22, 14, 10)
        fill_ol(ctx, (0.95, 0.95, 0.95), 3)  # шкарпетка
        ell(ctx, foot[0] + side * 10, foot[1] - 7, 32, 9)
        fill_ol(ctx, hexc('#2a6fd1'), 3.5)  # шльопанець
        ctx.move_to(foot[0] + side * 2 - 12, foot[1] - 14)
        ctx.line_to(foot[0] + side * 2 + 12, foot[1] - 14)
        stroke(ctx, hexc('#2a6fd1'), 7)

    def torso_path(self, ctx):
        ctx.move_to(-48, 6)
        ctx.curve_to(-56, -40, -60, -110, -66, -140)
        ctx.curve_to(-58, -168, 58, -168, 66, -140)
        ctx.curve_to(60, -110, 56, -40, 48, 6)
        ctx.curve_to(20, 14, -20, 14, -48, 6)
        ctx.close_path()

    def draw_torso(self, ctx, P):
        ctx.rectangle(-16, -190, 32, 40)
        fill_ol(ctx, self.SKIN, 3.5)
        self.torso_path(ctx)
        fill_ol(ctx, self.SKIN, 4.5)
        # майка
        ctx.move_to(-46, 6)
        ctx.curve_to(-52, -50, -50, -100, -44, -128)
        ctx.line_to(-36, -160)
        ctx.line_to(-26, -160)
        ctx.curve_to(-24, -128, 24, -128, 26, -160)
        ctx.line_to(36, -160)
        ctx.line_to(44, -128)
        ctx.curve_to(50, -100, 52, -50, 46, 6)
        ctx.curve_to(20, 14, -20, 14, -46, 6)
        ctx.close_path()
        fill_ol(ctx, self.TANK, 3.5)
        # волохаті груди
        for k in range(14):
            x = -22 + (k * 37) % 44
            y = -150 + (k * 13) % 22
            ctx.move_to(x, y)
            ctx.curve_to(x + 3, y - 4, x + 5, y - 2, x + 6, y - 6)
            stroke(ctx, self.HAIR, 2)
        # ланцюжок
        ctx.move_to(-20, -158)
        ctx.curve_to(-14, -130, 14, -130, 20, -158)
        stroke(ctx, hexc('#e0b83c'), 3)
        ctx.move_to(0, -60)
        ctx.curve_to(10, -40, 30, -30, 40, -10)
        stroke(ctx, (1, 1, 1), 3, 0.1)

    def draw_arm(self, ctx, s, e, h, side):
        limb(ctx, [s, e, h], 28, self.SKIN)
        for k in range(5):  # волосся на руках
            t = 0.2 + k * 0.15
            x, y = e[0] + (h[0] - e[0]) * t, e[1] + (h[1] - e[1]) * t
            ctx.move_to(x - 4, y)
            ctx.line_to(x + 2, y - 3)
            stroke(ctx, self.HAIR, 1.8, 0.7)

    def draw_head(self, ctx, P):
        fx = 7
        skin = self.SKIN
        for sd in (-1, 1):
            ell(ctx, sd * 56, 6, 12, 17)
            fill_ol(ctx, skin, 3.5)
        smooth(ctx, [(0, -66), (40, -58), (56, -24), (54, 18), (42, 50), (20, 68), (0, 72),
                     (-20, 68), (-42, 50), (-54, 18), (-56, -24), (-40, -58)])
        fill_ol(ctx, skin, 4.5)
        # щетина
        ctx.save()
        smooth(ctx, [(0, -66), (40, -58), (56, -24), (54, 18), (42, 50), (20, 68), (0, 72),
                     (-20, 68), (-42, 50), (-54, 18), (-56, -24), (-40, -58)])
        ctx.clip()
        ctx.rectangle(-60, 18, 120, 70)
        fill(ctx, self.HAIR, 0.35)
        ctx.restore()
        draw_mouth(ctx, fx, 42, 32, P['mouth'], P['smile'])
        # вуса підковою
        for sd in (-1, 1):
            ctx.move_to(fx, 28)
            ctx.curve_to(fx + sd * 16, 22, fx + sd * 26, 26, fx + sd * 26, 40)
            ctx.line_to(fx + sd * 24, 62)
            ctx.line_to(fx + sd * 17, 60)
            ctx.line_to(fx + sd * 17, 40)
            ctx.curve_to(fx + sd * 12, 34, fx + sd * 4, 34, fx, 34)
            ctx.close_path()
            fill_ol(ctx, self.HAIR, 2.5)
        ell(ctx, fx + 3, 10, 12, 13)
        fill_ol(ctx, self.SKIN_D, 3.5)
        ex = 22
        for sd in (-1, 1):
            draw_eye(ctx, fx + sd * ex, -12, 9, 9, P['eye_open'] * 0.85, P['look'], sd, skin,
                     P['cross'], 4.6)
            draw_brow(ctx, fx + sd * ex, -30, 28, P['brow_angle'] + 0.2, P['brow_raise'], 8, sd,
                      self.HAIR)
        # кепка козирком назад
        ctx.move_to(-58, -26)
        ctx.curve_to(-62, -70, -30, -92, 0, -92)
        ctx.curve_to(30, -92, 62, -70, 58, -26)
        ctx.curve_to(20, -36, -20, -36, -58, -26)
        ctx.close_path()
        fill_ol(ctx, self.CAP, 4)
        for d in (-10, 4):
            ctx.move_to(-20 + d, -88)
            ctx.curve_to(-14 + d, -70, -10 + d, -50, -8 + d, -36)
            stroke(ctx, (0.95, 0.95, 0.95), 5)
        ctx.move_to(-56, -30)
        ctx.curve_to(-80, -26, -96, -34, -100, -44)
        ctx.curve_to(-86, -50, -70, -46, -56, -42)
        ctx.close_path()
        fill_ol(ctx, self.CAP, 3.5)
        rrect(ctx, 6, -56, 40, 10, 2)
        fill(ctx, (0.95, 0.95, 0.95))
        if P['stars'] > 0:
            for i in range(4):
                a = P['t'] * 5 + i * math.pi / 2
                star(ctx, 70 * math.cos(a), -110 + 18 * math.sin(a), 13, 6, 5, a)
                fill_ol(ctx, hexc('#ffd83a'), 2.5, alpha=P['stars'])
