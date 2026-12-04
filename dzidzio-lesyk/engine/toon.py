"""Базові інструменти: інтерполяція, треки анімації, примітиви малювання, ліпсінк, субтитри."""
import math
import random

import cairo

OL = (0.10, 0.07, 0.06)  # колір контуру
FONT = "DejaVu Sans"


# ---------------------------------------------------------------- math
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out_back(x, s=1.9):
    x = clamp(x) - 1
    return x * x * ((s + 1) * x + s) + 1


def lerp(a, b, t):
    return a + (b - a) * t


def lerpv(a, b, t):
    """Інтерполяція чисел, кортежів і словників (рекурсивно)."""
    if isinstance(a, dict):
        return {k: lerpv(a[k], b.get(k, a[k]), t) if k in b else a[k] for k in a} | {
            k: b[k] for k in b if k not in a}
    if isinstance(a, (tuple, list)):
        return tuple(lerpv(x, y, t) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        return a + (b - a) * t
    return b if t >= 0.5 else a


def pulse(t, t0, rise, fall):
    """Імпульс: швидко вгору, плавно вниз."""
    if t < t0:
        return 0.0
    if t < t0 + rise:
        return ease((t - t0) / rise)
    return max(0.0, 1 - (t - t0 - rise) / fall)


def window(t, a, b, f=0.2):
    """1 всередині [a,b] із плавними краями."""
    return ease((t - a) / f) * (1 - ease((t - b) / f))


class Track:
    """Ключі (t, value[, blend]): з моменту t значення плавно переходить до value за blend секунд."""

    def __init__(self, keys, blend=0.25, easing=ease):
        self.keys = sorted([(k[0], k[1], k[2] if len(k) > 2 else blend) for k in keys],
                           key=lambda k: k[0])
        self.easing = easing

    def __call__(self, t):
        val = self.keys[0][1]
        for kt, kv, kb in self.keys[1:]:
            if t < kt:
                break
            p = (t - kt) / kb if kb > 0 else 1.0
            val = kv if p >= 1 else lerpv(val, kv, self.easing(p))
        return val


def hexc(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def shade(c, k):
    return tuple(clamp(x * k) for x in c)


# ---------------------------------------------------------------- drawing
def ell(ctx, x, y, rx, ry):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(max(rx, 0.01), max(ry, 0.01))
    ctx.new_sub_path()
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()


def rrect(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def fill_ol(ctx, col, lw=4.0, ol=OL, alpha=1.0):
    if len(col) == 4:
        ctx.set_source_rgba(*col)
    else:
        ctx.set_source_rgba(*col, alpha)
    ctx.fill_preserve()
    ctx.set_source_rgba(*ol, alpha)
    ctx.set_line_width(lw)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke()


def fill(ctx, col, alpha=1.0):
    ctx.set_source_rgba(*col[:3], col[3] if len(col) == 4 else alpha)
    ctx.fill()


def stroke(ctx, col, lw, alpha=1.0, cap=cairo.LINE_CAP_ROUND):
    ctx.set_source_rgba(*col[:3], alpha)
    ctx.set_line_width(lw)
    ctx.set_line_cap(cap)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke()


def smooth(ctx, pts, closed=True, tension=1.0):
    """Catmull-Rom через точки -> безьє."""
    n = len(pts)
    ctx.move_to(*pts[0])
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if closed or i > 0 else pts[i]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if closed or i + 2 < n else p2
        k = tension / 6
        c1 = (p1[0] + (p2[0] - p0[0]) * k, p1[1] + (p2[1] - p0[1]) * k)
        c2 = (p2[0] - (p3[0] - p1[0]) * k, p2[1] - (p3[1] - p1[1]) * k)
        ctx.curve_to(*c1, *c2, *p2)
    if closed:
        ctx.close_path()


def limb(ctx, pts, width, col, olw=4.0):
    for w, c in ((width + 2 * olw, OL), (width, col)):
        ctx.move_to(*pts[0])
        for p in pts[1:]:
            ctx.line_to(*p)
        stroke(ctx, c, w)


def offset_line(pts, d):
    """Зсув ламаної вбік на d (для лампасів)."""
    out = []
    for i, p in enumerate(pts):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, len(pts) - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1
        out.append((p[0] - dy / L * d, p[1] + dx / L * d))
    return out


def star(ctx, x, y, r1, r2, n=5, rot=0.0):
    for i in range(2 * n):
        r = r1 if i % 2 == 0 else r2
        a = rot + i * math.pi / n - math.pi / 2
        (ctx.move_to if i == 0 else ctx.line_to)(x + r * math.cos(a), y + r * math.sin(a))
    ctx.close_path()


def text_center(ctx, txt, x, y, size, col, bold=True, ol=None, olw=0, alpha=1.0):
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    ext = ctx.text_extents(txt)
    ctx.move_to(x - ext.width / 2 - ext.x_bearing, y - ext.height / 2 - ext.y_bearing)
    ctx.text_path(txt)
    if ol is not None:
        ctx.set_source_rgba(*ol, alpha)
        ctx.set_line_width(olw)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke_preserve()
    ctx.set_source_rgba(*col, alpha)
    ctx.fill()


# ---------------------------------------------------------------- lip sync
VOWELS = set("аеєиіїоуюяАЕЄИІЇОУЮЯ")


class LipSync:
    """Відкриття рота за голосними тексту, рівномірно розкладеними по тривалості репліки."""

    def __init__(self, text, t0, t1, seed=0):
        rnd = random.Random(seed)
        weights = []
        for ch in text:
            if ch in ".!?…":
                weights.append(3.5)
            elif ch in ",—:;":
                weights.append(2.2)
            elif ch == " ":
                weights.append(0.7)
            elif ch.isalpha():
                weights.append(1.0)
            else:
                weights.append(0.3)
        total = sum(weights) or 1
        a, b = t0 + 0.05, t1 - 0.12
        self.peaks = []
        acc = 0
        words = text.split()
        loud = {i for i, w in enumerate(words) if sum(c.isupper() for c in w) > 2}
        wi = 0
        prev_space = True
        for ch, w in zip(text, weights):
            if ch == " ":
                if not prev_space:
                    wi += 1
                prev_space = True
            else:
                prev_space = False
            mid = a + (b - a) * (acc + w / 2) / total
            if ch in VOWELS:
                amp = rnd.uniform(0.55, 0.95) * (1.25 if wi in loud else 1.0)
                self.peaks.append((mid, amp))
            acc += w
        self.t0, self.t1 = t0, t1

    def __call__(self, t):
        if t < self.t0 - 0.2 or t > self.t1 + 0.2:
            return 0.0
        v = 0.0
        for tp, amp in self.peaks:
            d = (t - tp) / 0.07
            if -3 < d < 3:
                v = max(v, amp * math.exp(-d * d))
        return clamp(v, 0, 1.3)


# ---------------------------------------------------------------- subtitles
def wrap(ctx, text, maxw):
    lines, cur = [], ""
    for w in text.split():
        test = (cur + " " + w).strip()
        if ctx.text_extents(test).x_advance > maxw and cur:
            lines.append(cur)
            cur = w
        else:
            cur = test
    if cur:
        lines.append(cur)
    return lines


def draw_subtitle(ctx, W, H, name, name_col, text, alpha=1.0):
    u = W / 1920
    size = 44 * u
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    label = name.upper() + ":  "
    lw = ctx.text_extents(label).x_advance
    lines = wrap(ctx, text, 1500 * u - lw)
    lh = size * 1.3
    total_h = lh * len(lines)
    y0 = H - 60 * u - total_h
    widths = [ctx.text_extents(l).x_advance for l in lines]
    boxw = lw + max(widths) + 60 * u
    x0 = (W - boxw) / 2
    rrect(ctx, x0, y0 - 18 * u, boxw, total_h + 30 * u, 18 * u)
    ctx.set_source_rgba(0, 0, 0, 0.55 * alpha)
    ctx.fill()
    for i, line in enumerate(lines):
        y = y0 + lh * i + size * 0.95
        x = x0 + 30 * u
        if i == 0:
            ctx.move_to(x, y)
            ctx.text_path(label.strip())
            ctx.set_source_rgba(0, 0, 0, alpha)
            ctx.set_line_width(6 * u)
            ctx.stroke_preserve()
            ctx.set_source_rgba(*name_col, alpha)
            ctx.fill()
        ctx.move_to(x + lw, y)
        ctx.text_path(line)
        ctx.set_source_rgba(0, 0, 0, alpha)
        ctx.set_line_width(6 * u)
        ctx.stroke_preserve()
        ctx.set_source_rgba(1, 1, 1, alpha)
        ctx.fill()
