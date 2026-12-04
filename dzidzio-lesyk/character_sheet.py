import sys, cairo
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from engine.characters import Dzidzio, Lesyk, Yulik, DEFAULT_POSE, EMOTIONS
from engine.toon import text_center, hexc, ell, fill
from engine import world as Wd
s = cairo.ImageSurface(cairo.FORMAT_RGB24, 1920, 1080); c = cairo.Context(s)
Wd.draw_sky(c, 0); Wd.draw_far(c, 0); Wd.draw_ground(c); Wd.draw_fence(c)
for i, (cls, x, name, emo, hR) in enumerate([(Dzidzio, 330, "ДЗІДЗЬО", "proud", (-24,118)),
        (Lesyk, 800, "ЛЕСИК", "annoyed", (-60,72)), (Yulik, 1270, "ЮЛІК", "smug", (60,-60))]):
    P = dict(DEFAULT_POSE, **EMOTIONS[emo]); P.update(x=x, y=980, t=1.0, hand_R=hR,
        hand_L=(-56,84) if cls is Lesyk else (-24,118) if cls is Dzidzio else (12,140))
    ell(c, x, 983, 80, 14); fill(c, (0.2,0.15,0.1), 0.25)
    cls().draw(c, P)
    text_center(c, name, x, 1040, 40, (1,1,1), ol=(0,0,0), olw=8)
# Бодя — поки силует
c.set_source_rgba(0.1,0.1,0.15,0.55); c.rectangle(1600,380,200,600); c.fill()
text_center(c, "?", 1700, 620, 150, (1,1,1))
text_center(c, "БОДЯ ПАВУК", 1700, 1040, 40, (1,1,1), ol=(0,0,0), olw=8)
s.write_to_png(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'out', 'characters_sheet.png'))
