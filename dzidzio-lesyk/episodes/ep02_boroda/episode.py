#!/usr/bin/env python3
"""Серія 2 «БОРОДА НА КОНУ»: 2D-персонажі на 3D-фонах (plates із sets/forest.py).

Голоси: out/voices/<номер біта>.mp3 (синтетичні, ElevenLabs; у git не входять). Є файл — тривалість
репліки й ліпсінк беруться з нього; нема — тривалість рахується з тексту.

    python3 episode.py                    # -> out/ep02_boroda.mp4
    python3 episode.py --preview 3 40 ... # PNG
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
from engine.characters import (DEFAULT_POSE, EMOTIONS, Bodya, Cop, Dzidzio, Lesyk,  # noqa: E402
                               Yulik)
from engine.toon import (OL, LipSync, clamp, draw_subtitle, ease, ease_out_back, ell, fill,  # noqa: E402
                         fill_ol, hexc, lerp, pulse, rrect, smooth, star, stroke, text_center,
                         FONT)

FPS = 25
PLATES = os.path.join(ROOT, "out", "plates")
MARKS = json.load(open(os.path.join(PLATES, "marks.json")))
CAST = {"D": Dzidzio(), "L": Lesyk(), "Y": Yulik(), "B": Bodya(), "S": Cop("big"), "T": Cop("small")}
NAMES = {"D": "Стефко", "L": "Ромцьо", "Y": "Владік", "B": "Гриць", "S": "Сержант", "T": "Стажер",
         "R": "Донат"}
COLS = {"D": hexc('#ffa040'), "L": hexc('#62b8ff'), "Y": hexc('#7ee0ff'), "B": hexc('#b6e35a'),
        "S": hexc('#ffd24a'), "T": hexc('#ffe9a0'), "R": hexc('#ff6b9a')}

# ------------------------------------------------------------------ сценарій як послідовність бітів
# кожен біт: sp (хто говорить) + text, або dur для дії без слів.
# cam: (камера, зум, на кого фокус). who: хто в кадрі і де (мітка). emo/hand: емоції і руки.
# counter: значення лічильника в кінці біта. chat: нові повідомлення. don: донат. fx: спецефекти.
BEATS = []


def B(sp=None, text="", dur=None, **kw):
    BEATS.append(dict(sp=sp, text=text, dur=dur, **kw))


CLEAR = {"D": "stump", "L": "L", "Y": "Y"}           # базова розстановка на галявині
CLEAR_B = dict(CLEAR, B="B_ham")
STAND = {"D": "D", "L": "L", "Y": "Y", "B": "B_ham"}

# ---- ХОЛОДНЕ ВІДКРИТТЯ
OPEN_FX = ["ringlight", "clipper"]
B(None, dur=1.6, cam=("med_d", 2.0, "D"), mood="sunset", who=dict(CLEAR, Y="Y_near"), ui=True, counter=99998,
  fx=OPEN_FX, emo={"D": "shocked", "Y": "neutral"}, sfx=[("clipper", 0)], hand={"Y": ((60, -10), None)})
B("D", "Владік… Якщо зараз хоч одна людина зайде — я тебе закопаю під тим дубом.",
  cam=("med_d", 2.2, "D"), emo={"D": "shocked"}, fx=OPEN_FX, hand={"Y": ((60, -10), None)})
B("Y", "Брате. То не я. То народ.", cam=("med_y", 1.7, "Y"), emo={"Y": "smug"}, fx=OPEN_FX,
  hand={"Y": ((60, -10), None)})
B(None, dur=0.8, cam=("med_d", 1.3, "D"), counter=99999, sfx=[("ding", 0.1)], fx=OPEN_FX,
  emo={"D": "shocked"}, hand={"Y": ((60, -10), None)})
B("L", "Ще один! Ще один, бля-а-а!", cam=("med_l", 1.7, "L"), emo={"L": "excited"}, fx=OPEN_FX,
  hand={"L": ((50, -110), (50, -110))})
B("D", "Людоньки… хто б ти не був… НЕ ЗАХОДЬ.", cam=("med_d", 2.6, "D"), emo={"D": "hurt"},
  look={"D": (0, 0)}, fx=OPEN_FX, hand={"Y": ((60, -10), None)})
B(None, dur=2.4, title="6 ГОДИН ТОМУ", sfx=[("scratch", 0), ("boom", 0.25)])

# ---- АКТ 1 · СТРІМ
B(None, dur=1.8, cam=("wide", 1.0, None), mood="day", who=CLEAR, ui=False, counter=0,
  music="polka", fx=["coins"], emo={"D": "neutral"})
B("D", "Тридцять сім гривень… і ґудзик. Ромцю, то твій ґудзик?", cam=("med_d", 1.6, "D"),
  fx=["coins"], emo={"D": "deadpan"}, hand={"D": ((-40, 70), (-40, 75))})
B("L", "То наш гонорар, Стефку. Нам за концерт у Кривому Розі заплатили ґудзиком.",
  cam=("med_l", 1.6, "L"), emo={"L": "annoyed"}, hand={"L": ((60, 20), None)})
B("D", "Бо ти не в ту ноту заспівав.", cam=("med_d", 1.6, "D"), emo={"D": "smug"}, fx=["coins"])
B("L", "Бо ти на сцену заїхав на тракторі! І завалив сцену! І звукача!", cam=("med_l", 1.8, "L"),
  emo={"L": "angry"}, hand={"L": ((80, -60), (60, -40))}, shake=4)
B("D", "Звукач сам ліг. Від захвату.", cam=("med_d", 1.8, "D"), emo={"D": "proud"}, fx=["coins"])
B("Y", "Пацани. Є рішення. Стрім.", cam=("med_y", 1.7, "Y"), emo={"Y": "smug"},
  hand={"Y": ((-30, 40), None)}, fx=["phone_y"])
B("D", "Шо — стрім?", cam=("med_d", 1.6, "D"), emo={"D": "neutral"})
B("Y", "Челендж. Наживо. Людям зараз не треба пісні. Людям треба, щоб хтось страждав. У прямому ефірі.",
  cam=("wide", 1.25, "Y"), emo={"Y": "smug"}, hand={"Y": ((-30, 40), None)}, fx=["phone_y"])
B("L", "То Стефко ідеальний. Він страждає наживо з дев'яносто третього року.",
  cam=("med_l", 1.7, "L"), emo={"L": "smug"}, hand={"L": ((120, -15), None)}, point={"L": 1})
B("Y", "Умова така: набираємо сто тисяч глядачів — Стефко голить бороду. В ефірі.",
  cam=("med_y", 1.8, "Y"), emo={"Y": "smug"}, fx=["phone_y"])
B("D", "Сто тисяч?! На наш стрім? Минулого разу нас дивилося сорок дві людини, і тридцять із них — "
       "то була мама Ромця з різних телефонів.", cam=("med_d", 1.6, "D"), emo={"D": "excited"},
  hand={"D": ((110, -40), (110, -40))}, sfx=[("laugh", 0.1)])
B("L", "Вона за нас переживала!", cam=("med_l", 2.0, "L"), emo={"L": "hurt"})
B("D", "Добре. Сто тисяч — голю. Нуль ризику. Вона зі мною двадцять років. Вона пережила три кризи, "
       "два розлучення — чужих — і одну пожежу.", cam=("med_d", 2.2, "D"), emo={"D": "proud"},
  hand={"D": ((-70, 10), (-24, 118))}, beard_stroke=True)
B("Y", "І донати. Хто донатить — той дає завдання.", cam=("med_y", 1.7, "Y"), fx=["phone_y"])
B("D", "Які ще завдання?", cam=("med_d", 1.7, "D"), emo={"D": "annoyed"})
B(None, dur=1.2, cam=("wide", 1.1, None), ui=True, counter=12, sfx=[("ding", 0.0)],
  fx=["ringlight", "phone_y"], golive=True)
B("R", "Донат. П'ятдесят гривень. Від Бабця_Ганя. «Хай Ромцьо скаже, що любить Стефка».",
  cam=("wide", 1.15, None), don=("50", "Бабця_Ганя", "Хай Ромцьо скаже, що любить Стефка"),
  emo={"L": "shocked"}, fx=["ringlight"])
B("L", "…Я цього казати не буду.", cam=("med_l", 2.0, "L"), emo={"L": "deadpan"},
  hand={"L": ((-60, 72), (-56, 84))})
B("R", "Донат. П'ятдесят гривень. «Хай скаже з почуттям».", cam=("med_l", 2.0, "L"),
  don=("50", "Бабця_Ганя", "Хай скаже з почуттям"), emo={"L": "angry"},
  hand={"L": ((-60, 72), (-56, 84))})
B("L", "Я… тебе… люблю… довбойобе.", cam=("med_l", 2.4, "L"), emo={"L": "angry"},
  hand={"L": ((-60, 72), (-56, 84))}, slow=1.6,
  chat=[("Оля_Тернопіль", "ХАХАХАХ"), ("vasyl228", "ми це скрінимо"), ("мама_Ромця", "синку, молодець")],
  counter=312)
B("D", "Бачиш? Триста дванадцять. До ста тисяч — як до Польщі пішки.", cam=("med_d", 1.7, "D"),
  emo={"D": "smug"}, hand={"D": ((-24, 118), (-24, 118))})
# заклик підписатись: у субтитрі «X», голос читає «ікс» (файл out/voices/sub.mp3)
B("Y", "Так, хто дивиться — підпишіться на канал X. Бо це тільки перша частина.",
  cam=("med_y", 1.7, "Y"), emo={"Y": "smug"}, fx=["phone_y"], subscribe=True, vkey="sub",
  sfx=[("ding", 0.3)])

# ---- АКТ 2 · ГРИЦЬ ПАВУК
B(None, dur=1.6, cam=("wide", 1.0, None), sfx=[("crack", 0.2), ("crack", 0.9)], music=None,
  emo={"D": "shocked", "L": "shocked", "Y": "shocked"}, look={"D": (-0.8, -0.3), "L": (-0.8, -0.3), "Y": (0.9, -0.3)})
B(None, dur=2.6, cam=("oak_up", 1.0, None), who=dict(CLEAR, B="B_ham"), pan_up=True, sfx=[("tension", 0)],
  fx=["helmet"])
B("B", "Брат. Ти мені стоїш на грибниці.", cam=("oak_up", 1.35, "B"), who=dict(CLEAR, B="B_ham"),
  emo={"B": "deadpan"}, fx=["helmet"])
B(None, dur=1.4, cam=("wide", 1.05, None), who=dict(STAND, L="D"), lesyk_jump=True,
  sfx=[("scream", 0.0)], emo={"D": "shocked", "L": "shocked", "Y": "shocked"}, music="polka")
B("D", "Ти хто такий?!", cam=("med_d", 1.5, "D"), who=dict(STAND, L="D"), lesyk_jump=True,
  emo={"D": "angry", "L": "shocked"}, look={"D": (-0.8, -0.6)})
B("B", "Гриць. Кажуть — Гриць Павук. Бо я тут сітки плету. І живу. Третій рік. Без світла, без жінки, без податкової.",
  cam=("oak", 1.5, "B"), who=STAND, emo={"B": "neutral"}, fx=["helmet"])
B("L", "Він живе на дереві, Стефку. Як павук. Пішли звідси, поки він нас у кокон не закрутив.",
  cam=("med_d", 1.5, "D"), who=dict(STAND, L="D"), lesyk_jump=True, emo={"L": "hurt", "D": "deadpan"})
B("D", "Злізь із мене.", cam=("med_d", 1.9, "D"), who=dict(STAND, L="D"), lesyk_jump=True,
  emo={"D": "deadpan", "L": "hurt"})
B("L", "Не злізу.", cam=("med_d", 1.9, "D"), who=dict(STAND, L="D"), lesyk_jump=True,
  emo={"D": "deadpan", "L": "angry"})
B("Y", "Стоп. Брате… Ти — той Гриць Павук? «Виживання за нуль гривень»?", cam=("med_y", 1.8, "Y"),
  who=STAND, emo={"Y": "shocked"}, fx=["phone_y"], look={"Y": (0.6, -0.6)})
B("B", "Ну.", cam=("oak", 1.6, "B"), who=STAND, emo={"B": "deadpan"}, fx=["helmet"])
B("Y", "У нього два мільйони підписників.", cam=("med_y", 2.1, "Y"), who=STAND,
  emo={"Y": "shocked"}, fx=["phone_y"])
B("D", "У НЬОГО?!", cam=("med_d", 2.3, "D"), who=STAND, emo={"D": "shocked"}, shake=8,
  sfx=[("thud", 0.0)])
B("B", "Я гречку в шоломі варю. Людям заходить.", cam=("oak", 1.6, "B"), who=STAND,
  emo={"B": "neutral"}, fx=["helmet"], counter=8400, sfx=[("spin", 0.3)],
  chat=[("Діма_Львів", "ЦЕ Ж ГРИЦЬ"), ("kozak_ua", "ГРИЦЬ В КОЛАБІ??"), ("Тарас", "лайк якщо з Грицем")])
B("Y", "Він у кадрі — і пішли люди. Гриць. Колаба?", cam=("med_y", 1.7, "Y"), who=STAND,
  emo={"Y": "excited"}, fx=["phone_y"])
B("B", "Колабу хочу. Пиво є?", cam=("oak", 1.6, "B"), who=STAND, emo={"B": "smug"}, fx=["helmet"])
B("D", "Владік. Прибери його з кадру.", cam=("med_d", 2.0, "D"), who=STAND, emo={"D": "smug"},
  whisper=True)
B("Y", "Нє. Він — контент.", cam=("med_y", 2.0, "Y"), who=STAND, emo={"Y": "smug"}, counter=15000,
  fx=["phone_y"])
B(None, dur=1.2, cam=("med_d", 2.2, "D"), who=STAND, emo={"D": "hurt"},
  hand={"D": ((-70, 10), (-24, 118))}, beard_stroke=True)

# ---- АКТ 3 · САБОТАЖ
B("D", "Дорогі глядачі. Зараз я дві години розповідатиму про податкову реформу дві тисячі одинадцятого року. Пункт перший…",
  cam=("med_d", 1.6, "D"), who=STAND, look={"D": (0, 0)}, emo={"D": "deadpan"}, counter=23000,
  chat=[("Іра", "ГОЛИ"), ("Богдан", "ГОЛИ!!!"), ("anon", "ГОЛИИИИИ"), ("Сашко", "податки на бороду")],
  fx=["ringlight"])
B("L", "Не працює, Стефку! Людям ще цікавіше!", cam=("med_l", 1.7, "L"), who=STAND,
  emo={"L": "excited"})
B("R", "Донат. Сто гривень. «Хай Гриць навчить Стефка ловити рибу руками».", cam=("wide", 1.1, None),
  who=STAND, don=("100", "рибак_Петро", "Хай Гриць навчить Стефка ловити рибу руками"),
  emo={"D": "shocked"})
B(None, dur=1.2, cam=("creek", 1.0, None), who={"D": "creek_d", "B": "creek_b"}, sfx=[("splash", 0.2)],
  fx=["water"], emo={"D": "annoyed", "B": "neutral"})
B("B", "Тихо, брат. Риба відчуває страх.", cam=("creek", 1.3, "B"), who={"D": "creek_d", "B": "creek_b"},
  fx=["water"], emo={"B": "neutral"}, hand={"B": ((60, 20), None)})
B("D", "Я нічого не відчуваю, крім того, що в мене в трусах жаба.", cam=("creek", 1.45, "D"),
  who={"D": "creek_d", "B": "creek_b"}, fx=["water"], emo={"D": "hurt"})
B(None, dur=1.0, cam=("creek", 1.6, "D"), who={"D": "creek_d", "B": "creek_b"}, fx=["water", "crayfish"],
  sfx=[("splash", 0.0), ("snap", 0.6)], emo={"D": "shocked"}, hand={"D": ((40, -60), (40, -60))})
B("D", "Ой бля-а-а-а! Він мене за ніс! Він мене за НІС!", cam=("creek", 1.6, "D"),
  who={"D": "creek_d", "B": "creek_b"}, fx=["water", "crayfish"], emo={"D": "shocked"}, shake=6,
  hand={"D": ((50, -100), (50, -100))}, flail="D")
B("B", "Не кричи. Він теж нервує.", cam=("creek", 1.3, "B"), who={"D": "creek_d", "B": "creek_b"},
  fx=["water", "crayfish"], emo={"B": "neutral"}, flail="D")
B("L", "Знімай, Владік! Знімай!", cam=("wide", 1.0, None), who={"L": "L", "Y": "Y"},
  emo={"L": "excited"}, lesyk_laugh=True, counter=41000,
  chat=[("Оксана", "РАК ГЕНІЙ"), ("vasyl228", "у рака більше підписників ніж у Стефка")], fx=["phone_y"])
B(None, dur=0.8, cam=("bus", 1.0, None), who={"D": "bus_d", "L": "bus_l"}, sfx=[("whoosh", 0)],
  emo={"D": "deadpan", "L": "neutral"}, rednose=True)
B("D", "Ромцю. Ми друзі тридцять років. Вимкни роутер.", cam=("bus", 1.4, "D"),
  who={"D": "bus_d", "L": "bus_l"}, emo={"D": "deadpan"}, rednose=True, whisper=True,
  hand={"D": ((40, -30), None)})
B("L", "Який роутер, ми в лісі!", cam=("bus", 1.4, "L"), who={"D": "bus_d", "L": "bus_l"},
  emo={"L": "annoyed"}, rednose=True)
B("D", "Тоді звідки інтернет?!", cam=("bus", 1.4, "D"), who={"D": "bus_d", "L": "bus_l"},
  emo={"D": "angry"}, rednose=True)
B(None, dur=2.4, cam=("oak_up", 1.0, None), who={"B": "B_ham"}, pan_up=True, fx=["dish", "helmet"],
  sfx=[("tension", 0)])
B("B", "То мій. Без світла живу, брат. Без інтернету — я ж не дикий.", cam=("oak", 1.5, "B"),
  who=dict(STAND, D="D"), emo={"B": "smug"}, fx=["helmet"], rednose=True)
B(None, dur=3.4, cam=("oak", 1.0, None), who={"L": "L", "Y": "Y", "B": "B_ham"}, climb=True,
  sfx=[("grunt", 0.3), ("crack", 1.6), ("grunt", 2.0)], emo={"L": "deadpan", "Y": "neutral"}, rednose=True)
B(None, dur=1.6, cam=("oak", 1.0, None), who={"L": "L", "Y": "Y", "B": "B_ham"}, fall=True,
  sfx=[("crack", 0.0), ("fall", 0.1), ("boing", 0.6)], emo={"L": "shocked", "Y": "shocked"}, shake=10)
B("D", "…Нікому ні слова.", cam=("oak", 2.0, "cocoon"), who={"B": "B_ham"}, cocoon=True,
  emo={"D": "deadpan"}, counter=67000,
  chat=[("Тарас", "СТЕФКО-ПАВУК"), ("Іра", "упіймали муху"), ("мама_Ромця", "синку, допоможи йому")])
B("L", "Ну шо, Стефку. Хто тепер павук?", cam=("oak", 1.35, "L"), who={"L": "L", "Y": "Y", "B": "B_ham"},
  cocoon=True, emo={"L": "smug"}, look={"L": (0.5, -0.7)})
B("B", "Не крутись, брат. Сітка від цього тільки міцніша. Як у житті.", cam=("oak", 1.6, "B"),
  who={"B": "B_ham"}, cocoon=True, emo={"B": "neutral"}, fx=["helmet"])

# ---- АКТ 4 · ПОЛІЦІЯ
B(None, dur=2.6, cam=("police", 1.0, None), police=True, who={"L": "L", "Y": "Y", "S": "cop1", "T": "cop2"},
  cop_arrive=True, sfx=[("siren", 0.0)], cocoon=True, music=None,
  emo={"L": "shocked", "Y": "shocked", "S": "angry", "T": "neutral"})
B("S", "Так. Громадяни. Надійшло повідомлення: в лісі мужики підвісили бородатого і показують це в інтернеті.",
  cam=("police", 1.3, "S"), police=True, who={"L": "L", "Y": "Y", "S": "cop1", "T": "cop2"},
  emo={"S": "angry"}, hand={"S": ((-24, 118), (-24, 118))}, cocoon=True)
B("L", "Він сам!", cam=("med_l", 1.8, "L"), police=True, who={"L": "L", "Y": "Y"}, emo={"L": "shocked"},
  hand={"L": ((60, -40), (60, -40))})
B("S", "Громадянине. Вас утримують силою?", cam=("oak", 1.3, "cocoon"), police=True,
  who={"S": "D", "B": "B_ham"}, cocoon=True, emo={"S": "neutral"}, look={"S": (0.4, -0.8)})
B("D", "ТАК! Арештуйте їх! Особливо оцього, з телефоном! І вимкніть інтернет! Це наказ!",
  cam=("oak", 2.0, "cocoon"), police=True, who={"B": "B_ham"}, cocoon=True, emo={"D": "angry"}, shake=3)
B("T", "Пане сержанте… це ж Гриць Павук. Наживо.", cam=("police", 1.5, "T"), police=True,
  who={"S": "cop1", "T": "cop2", "Y": "Y"}, emo={"T": "shocked"}, whisper=True, fx=["phone_t"])
B("S", "…Той самий? Що гречку в шоломі?", cam=("police", 1.6, "S"), police=True,
  who={"S": "cop1", "T": "cop2"}, emo={"S": "shocked"}, music="soft")
B("B", "Ну.", cam=("oak", 1.6, "B"), police=True, who={"B": "B_ham"}, cocoon=True, fx=["helmet"],
  emo={"B": "deadpan"})
B("S", "Брате… Я через тебе розлучення пережив. Тільки твої стріми й дивився. Ночами.",
  cam=("police", 1.7, "S"), police=True, who={"S": "cop1", "T": "cop2"}, emo={"S": "hurt"},
  capoff=True, hand={"S": ((-60, 40), None)})
B("T", "Він на вас підписаний з трьох акаунтів.", cam=("police", 1.5, "T"), police=True,
  who={"S": "cop1", "T": "cop2"}, emo={"T": "neutral"}, capoff=True, fx=["phone_t"])
B("S", "Стажер!", cam=("police", 1.7, "S"), police=True, who={"S": "cop1", "T": "cop2"},
  emo={"S": "angry"}, capoff=True, shake=3)
B("T", "Так точно, мовчу.", cam=("police", 1.6, "T"), police=True, who={"S": "cop1", "T": "cop2"},
  emo={"T": "sheepish"}, counter=88000, capoff=True,
  chat=[("Оля_Тернопіль", "ПОЛІЦІЯ ТЕЖ ФАНАТИ"), ("kozak_ua", "сержант плаче")])
B("S", "Так. Протокол оформлю. Потім. Спочатку — фото.", cam=("police", 1.4, "S"), police=True,
  who={"S": "cop1", "T": "cop2", "Y": "Y", "L": "L"}, emo={"S": "proud"}, music="polka")
B(None, dur=3.0, selfies=True, sfx=[("shutter", 0.3), ("shutter", 1.3), ("shutter", 2.3)])
B("D", "А МЕНЕ ХТОСЬ ЗНІМЕ З ДЕРЕВА?!", cam=("oak", 1.8, "cocoon"), police=True, who={"B": "B_ham"},
  cocoon=True, emo={"D": "angry"}, shake=4)
B("S", "Почекайте, громадянине. У нас тут контент.", cam=("police", 1.3, "S"), police=True,
  who={"S": "cop1", "T": "cop2", "B": "B_ground"}, emo={"S": "smug"}, fx=["phone_s"])

# ---- АКТ 5 · СТО ТИСЯЧ
FIN = {"D": "stump", "L": "L", "Y": "Y_near", "B": "B_ground"}
B(None, dur=2.0, cam=("wide", 1.05, None), mood="sunset", police=True, who=dict(FIN, S="cop1", T="cop2"),
  music="tension", counter=99998, fx=["ringlight", "clipper", "netbits"], emo={"D": "shocked"})
B("D", "Владік… Якщо зараз хоч одна людина зайде — я тебе закопаю під тим дубом.", cam=("med_d", 2.2, "D"),
  mood="sunset", who=FIN, emo={"D": "shocked"}, fx=["ringlight", "clipper", "netbits"],
  hand={"Y": ((60, -10), None)})
B("Y", "Брате. То не я. То народ.", cam=("med_y", 1.7, "Y"), mood="sunset", who=FIN, emo={"Y": "smug"},
  fx=["ringlight", "clipper"], hand={"Y": ((60, -10), None)})
B(None, dur=0.8, cam=("med_d", 1.3, "D"), mood="sunset", who=FIN, counter=99999, sfx=[("ding", 0.1)],
  fx=["ringlight", "clipper", "netbits"], emo={"D": "shocked"}, hand={"Y": ((60, -10), None)})
B("L", "Ще один! Ще один, бля-а-а!", cam=("med_l", 1.7, "L"), mood="sunset", who=FIN,
  emo={"L": "excited"}, hand={"L": ((50, -110), (50, -110))})
B("D", "Людоньки… хто б ти не був… НЕ ЗАХОДЬ.", cam=("med_d", 2.6, "D"), mood="sunset", who=FIN,
  emo={"D": "hurt"}, look={"D": (0, 0)}, fx=["ringlight", "clipper", "netbits"], hand={"Y": ((60, -10), None)})
B(None, dur=2.6, cam=("med_d", 2.6, "D"), mood="sunset", who=FIN, music=None, sfx=[("crickets", 0)],
  fx=["ringlight", "clipper", "netbits"], emo={"D": "smug"}, look={"D": (0, 0)}, hand={"Y": ((60, -10), None)})
B(None, dur=1.6, cam=("med_d", 1.6, "D"), mood="sunset", who=FIN, counter=100000, sfx=[("ding", 0)],
  chat=[("мама_Стефка", "Синочку, я тільки подивитись <3")], mamajoin=True,
  fx=["ringlight", "clipper", "netbits"], emo={"D": "shocked"})
B("D", "МАМО?!", cam=("med_d", 2.4, "D"), mood="sunset", who=FIN, emo={"D": "shocked"}, shake=6,
  fx=["ringlight", "clipper", "netbits"])
B(None, dur=3.2, cam=("med_d", 1.8, "D"), mood="sunset", who=FIN, shave=True, sfx=[("clipper", 0)],
  emo={"D": "hurt"}, fx=["ringlight", "netbits"], music="tension")
B(None, dur=1.2, cam=("med_d", 1.25, "D"), mood="sunset", who=FIN, beard=0.0, heap=True, capcover=True,
  emo={"D": "deadpan"}, fx=["ringlight"], sfx=[("thud", 0.2)])
B(None, dur=1.6, cam=("med_d", 3.0, "D"), mood="sunset", who=FIN, beard=0.0, tattoo=True,
  emo={"D": "deadpan"}, look={"D": (0, 0)}, sfx=[("sting", 0)], music=None)
B("L", "…Це шо?", cam=("med_l", 2.0, "L"), mood="sunset", who=FIN, beard=0.0, tattoo=True, emo={"L": "shocked"})
B("D", "Дві тисячі дев'ятий. Твоє весілля. Ти сказав, шо я не наберуся сміливості. Я набрався.",
  cam=("med_d", 2.4, "D"), mood="sunset", who=FIN, beard=0.0, tattoo=True, emo={"D": "proud"},
  look={"D": (0.6, 0)})
B("L", "То ти через це двадцять років бороду носиш?!", cam=("med_l", 1.8, "L"), mood="sunset", who=FIN,
  beard=0.0, tattoo=True, emo={"L": "angry"}, hand={"L": ((90, -40), (60, 10))})
B("D", "А ти думав, то стиль?", cam=("med_d", 2.2, "D"), mood="sunset", who=FIN, beard=0.0, tattoo=True,
  emo={"D": "smug"})
B("S", "Громадянине… То образа. На обличчі. Публічна. Мушу оформити.", cam=("wide", 1.3, "S"),
  mood="sunset", police=True, who=dict(FIN, S="cop1", T="cop2"), beard=0.0, tattoo=True,
  emo={"S": "neutral"}, fx=["ringlight"])
B(None, dur=2.2, cam=("wide", 1.1, None), mood="sunset", police=True, who=dict(FIN, S="cop1", T="cop2"),
  beard=0.0, tattoo=True, counter=1000000, flood=True, sfx=[("cheer", 0)], music="polka",
  emo={"D": "shocked", "L": "shocked", "Y": "excited", "S": "shocked", "T": "excited"}, fx=["ringlight"])
B("Y", "Пацани. Ми в трендах.", cam=("med_y", 1.8, "Y"), mood="sunset", who=FIN, beard=0.0,
  emo={"Y": "smug"}, flood=True)
B("B", "Брат. Тепер ти теж павук. Ласкаво просимо в ліс.", cam=("med_d", 1.5, "D"), mood="sunset",
  who=dict(FIN, B="B_ground"), beard=0.0, tattoo=True, emo={"B": "proud", "D": "sheepish"},
  hand={"B": ((70, -20), None)}, fx=["helmet"])
B(None, dur=4.0, endtitle=True, music="final", sfx=[("sting", 0)])
B(None, dur=1.2, black=True, music=None, sfx=[("ding", 0.6)])
B("R", "Донат. Тисяча гривень. Від мама_Ромця. «Синку, а шо таке довбойоб?»", black=True,
  don=("1000", "мама_Ромця", "Синку, а шо таке довбойоб?"))
B(None, dur=2.2, cam=("med_l", 2.6, "L"), mood="sunset", who=FIN, emo={"L": "deadpan"},
  look={"L": (0, 0)}, beard=0.0)
B(None, dur=0.8, black=True)


# ------------------------------------------------------------------ таймінг
def speech_dur(text, slow=1.0):
    return max(1.0, (0.45 + len(text) / 14.5) * slow)


VOICE_DIR = os.path.join(ROOT, "out", "voices")
VSR = 44100


def load_voice(i):
    """Голос репліки i (out/voices/<i>.mp3): обрізана тиша, моно 44.1 кГц, огинаюча для губ."""
    src = os.path.join(VOICE_DIR, f"{i}.mp3")
    if not os.path.exists(src):
        return None
    wav = os.path.join(VOICE_DIR, f"{i}.wav")
    if not os.path.exists(wav) or os.path.getmtime(wav) < os.path.getmtime(src):
        flt = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03,"
               "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,areverse")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", flt, "-ac", "1", "-ar",
                        str(VSR), wav], check=True)
    import wave
    import numpy as np
    with wave.open(wav) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    hop = VSR // 50
    n = len(x) // hop
    rms = np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1)) if n else np.zeros(1)
    env = np.clip(rms / (np.percentile(rms, 90) + 1e-6), 0, 1.2)
    return x, env


class VoiceLips:
    def __init__(self, env, t0):
        self.env, self.t0 = env, t0

    def __call__(self, t):
        k = int((t - self.t0) * 50)
        if k < 0 or k >= len(self.env):
            return 0.0
        v = float(self.env[k])
        return 0.0 if v < 0.12 else min(1.0, 0.15 + 0.85 * v)


def build_timeline():
    t = 0.0
    state = dict(cam=None, mood="day", who=CLEAR, ui=False, counter=0, police=False, music="polka",
                 beard=1.0)
    out = []
    counter_prev = 0
    for i, b in enumerate(BEATS):
        d = b["dur"] if b["dur"] else speech_dur(b["text"], b.get("slow", 1.0))
        voice = load_voice(b.get("vkey", i)) if b["sp"] else None
        if voice is not None:
            d = len(voice[0]) / VSR + 0.2
        for k in ("mood", "who", "ui", "police", "music", "beard"):
            if k in b:
                state[k] = b[k]
        if "cam" in b:
            state["cam"] = b["cam"]
        e = dict(b)
        e.update(t0=t, t1=t + d, idx=i, cam=state["cam"], mood=state["mood"], who=state["who"],
                 ui=state["ui"], police=state["police"], music=state["music"], beard=state["beard"],
                 c0=counter_prev, c1=b.get("counter", counter_prev))
        counter_prev = e["c1"]
        if voice is not None:
            e["voice"] = voice[0]
            e["lips"] = VoiceLips(voice[1], t + 0.05)
        elif b["sp"]:
            e["lips"] = LipSync(b["text"], t, t + d, seed=i)
        out.append(e)
        t += d + (0.15 if b["sp"] else 0.0)
    return out, t


TL, DUR = build_timeline()


def beat_at(t):
    lo = TL[0]
    for e in TL:
        if e["t0"] <= t:
            lo = e
        else:
            break
    return lo


# ------------------------------------------------------------------ фони
_PLATE_CACHE = {}


def plate(cam, mood, police):
    key = f"{cam}_{mood}" + ("_police" if police and cam in ("police", "wide", "med_d", "oak") else "")
    if key not in _PLATE_CACHE:
        path = os.path.join(PLATES, key + ".png")
        if not os.path.exists(path):
            path = os.path.join(PLATES, f"{cam}_day.png")
        if not os.path.exists(path):  # фон ще рендериться
            path = os.path.join(PLATES, "wide_day.png")
        _PLATE_CACHE[key] = cairo.ImageSurface.create_from_png(path)
    return _PLATE_CACHE[key]


def mark(cam, m):
    return MARKS[cam][m]


# ------------------------------------------------------------------ пози
def blink(t, seed):
    period = 3.1 + seed * 0.53
    ph = (t + seed * 1.3) % period
    return 1 - pulse(ph, 0.0, 0.06, 0.08) if ph < 0.2 else 1.0


REST = {"D": (12, 140), "L": (12, 152), "Y": (12, 140), "B": (12, 140), "S": (-24, 118), "T": (12, 140)}


def char_pose(k, e, t, sx, sy, scale, speaker_x):
    ch = CAST[k]
    P = dict(DEFAULT_POSE)
    emo = (e.get("emo") or {}).get(k)
    if emo is None:
        emo = "neutral"
    P.update(EMOTIONS[emo])
    P.update(x=sx, y=sy, s=scale, t=t, breathe=hash(k) % 7)
    P["face"] = 1 if (speaker_x is None or speaker_x >= sx) else -1
    if speaker_x is not None and abs(speaker_x - sx) < 5:
        P["face"] = 1 if sx < 960 else -1
    hr = REST[k]
    hl = REST[k]
    h = (e.get("hand") or {}).get(k)
    if h:
        hr = h[0] or hr
        hl = h[1] or hl
    P["hand_R"], P["hand_L"] = hr, hl
    P["point_R"] = (e.get("point") or {}).get(k, 0)
    lk = (e.get("look") or {}).get(k)
    if lk is not None:
        P["look"] = lk
    talking = e["sp"] == k
    if talking:
        P["mouth"] = e["lips"](t) * (0.6 if e.get("whisper") else 1.0)
        P["tilt"] += 3 * math.sin(t * 6.3 + len(k))
        P["bob"] += 2.2 * math.sin(t * 11)
        if hr == REST[k] and k != "S":  # жестикуляція
            P["hand_R"] = (40 + 30 * math.sin(t * 2.1), 60 + 40 * math.sin(t * 1.7))
    P["eye_open"] *= blink(t, ord(k[0]) % 5)
    if k == "D":
        P["beard"] = e["beard"]
        P["tattoo"] = 1.0 if e.get("tattoo") else 0.0
        if e.get("beard_stroke"):
            P["hand_R"] = (-70, 8 + 12 * math.sin(t * 9))
    if k in ("S",) and e.get("capoff"):
        P["hat_on_head"] = 0.0
    if e.get("flail") == k:
        w = 30 * math.sin(t * 14)
        P["hand_R"] = (P["hand_R"][0] + w, P["hand_R"][1] - w)
        P["hand_L"] = (P["hand_L"][0] - w, P["hand_L"][1] + w)
    if k == "L" and e.get("lesyk_laugh"):
        P["bob"] += -8 * abs(math.sin(t * 12))
        P["mouth"] = max(P["mouth"], 0.4 + 0.4 * abs(math.sin(t * 12)))
        P["lean"] = 8
    return P


# ------------------------------------------------------------------ 2D-реквізит
def draw_ringlight(ctx, x, y, s):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    for a in (-0.35, 0, 0.35):
        ctx.move_to(0, -300)
        ctx.line_to(math.sin(a) * 120, 0)
        stroke(ctx, OL, 9)
        ctx.move_to(0, -300)
        ctx.line_to(math.sin(a) * 120, 0)
        stroke(ctx, (0.25, 0.25, 0.28), 5)
    ctx.move_to(0, -300)
    ctx.line_to(0, -470)
    stroke(ctx, OL, 10)
    ctx.move_to(0, -300)
    ctx.line_to(0, -470)
    stroke(ctx, (0.3, 0.3, 0.33), 6)
    g = cairo.RadialGradient(0, -540, 40, 0, -540, 170)
    g.add_color_stop_rgba(0, 1, 1, 0.95, 0.0)
    g.add_color_stop_rgba(0.5, 1, 1, 0.95, 0.25)
    g.add_color_stop_rgba(1, 1, 1, 0.95, 0)
    ctx.set_source(g)
    ctx.arc(0, -540, 170, 0, 6.3)
    ctx.fill()
    ctx.new_sub_path()
    ctx.arc(0, -540, 75, 0, 6.3)
    stroke(ctx, OL, 26)
    ctx.new_sub_path()
    ctx.arc(0, -540, 75, 0, 6.3)
    stroke(ctx, (1, 1, 0.96), 18)
    rrect(ctx, -22, -580, 44, 80, 7)
    fill_ol(ctx, (0.1, 0.1, 0.12), 3)
    ctx.restore()


def draw_clipper(ctx, x, y, s, t, on=True):
    ctx.save()
    ctx.translate(x + (math.sin(t * 90) * 1.5 * s if on else 0), y)
    ctx.scale(s, s)
    ctx.rotate(-0.5)
    rrect(ctx, -16, -60, 32, 90, 12)
    fill_ol(ctx, (0.15, 0.15, 0.17), 3.5)
    rrect(ctx, -18, -74, 36, 18, 4)
    fill_ol(ctx, (0.75, 0.77, 0.8), 3)
    for k in range(6):
        ctx.move_to(-14 + k * 5.6, -74)
        ctx.line_to(-14 + k * 5.6, -82)
        stroke(ctx, (0.55, 0.57, 0.6), 2.5)
    ell(ctx, 0, -20, 5, 5)
    fill(ctx, (0.3, 1, 0.4) if on else (0.4, 0.4, 0.4))
    ctx.restore()


def draw_phone(ctx, x, y, s, screen=(0.35, 0.6, 1.0)):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    rrect(ctx, -14, -26, 28, 50, 5)
    fill_ol(ctx, (0.1, 0.1, 0.12), 3)
    rrect(ctx, -11, -22, 22, 42, 3)
    fill(ctx, screen)
    ctx.restore()


def draw_helmet(ctx, x, y, s):
    ctx.save()
    ctx.translate(x, y - 22 * s)
    ctx.scale(s, s)
    ctx.move_to(-38, 0)
    ctx.curve_to(-38, 40, 38, 40, 38, 0)
    ctx.close_path()
    fill_ol(ctx, hexc('#55603a'), 3.5)
    ell(ctx, 0, 0, 38, 9)
    fill_ol(ctx, hexc('#a5783e'), 3)
    for k in range(10):
        ell(ctx, -26 + k * 6, -2 + (k % 3) * 2, 3, 2)
        fill(ctx, hexc('#6a4520'))
    ctx.restore()


def draw_coins(ctx, x, y, s):
    for k in range(4):
        ell(ctx, x + (k - 1.5) * 9 * s, y - k * 3 * s, 9 * s, 4 * s)
        fill_ol(ctx, hexc('#e0b83c'), 2)
    ell(ctx, x + 22 * s, y + 2 * s, 7 * s, 7 * s)
    fill_ol(ctx, hexc('#7a4a28'), 2)
    for dx in (-2, 2):
        for dy in (-2, 2):
            ell(ctx, x + 22 * s + dx * s, y + 2 * s + dy * s, 1.2 * s, 1.2 * s)
            fill(ctx, (0.1, 0.05, 0))


def draw_crayfish(ctx, x, y, s, t):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    ctx.rotate(0.3 * math.sin(t * 20))
    for k in range(5):
        ell(ctx, 0, 14 + k * 11, 15 - k * 2, 7)
        fill_ol(ctx, hexc('#d2402c'), 2.5)
    for sd in (-1, 1):
        ctx.move_to(sd * 8, 4)
        ctx.curve_to(sd * 24, -6, sd * 26, -18, sd * 14, -26)
        stroke(ctx, OL, 7)
        ctx.move_to(sd * 8, 4)
        ctx.curve_to(sd * 24, -6, sd * 26, -18, sd * 14, -26)
        stroke(ctx, hexc('#d2402c'), 4)
        ell(ctx, sd * 10, -30, 9, 6)
        fill_ol(ctx, hexc('#d2402c'), 2.5)
    ell(ctx, 0, 2, 13, 11)
    fill_ol(ctx, hexc('#e0503a'), 3)
    for sd in (-1, 1):
        ell(ctx, sd * 5, -2, 3, 3)
        fill(ctx, (0, 0, 0))
    ctx.restore()


def draw_dish2d(ctx, x, y, s):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    ctx.move_to(0, 0)
    ctx.line_to(0, 80)
    stroke(ctx, OL, 10)
    ctx.move_to(0, 0)
    ctx.line_to(0, 80)
    stroke(ctx, (0.7, 0.72, 0.75), 6)
    ctx.save()
    ctx.rotate(-0.5)
    ell(ctx, 0, -10, 70, 28)
    fill_ol(ctx, (0.95, 0.96, 0.97), 4)
    ctx.move_to(0, -10)
    ctx.line_to(0, -60)
    stroke(ctx, OL, 4)
    ell(ctx, 0, -62, 7, 7)
    fill_ol(ctx, (0.3, 0.3, 0.3), 2)
    ctx.restore()
    text_center(ctx, "STARLINK?", 0, 110, 18, (1, 1, 1), ol=OL, olw=4)
    ctx.restore()


def head_world(k, P):
    ch = CAST[k]
    hip_y = -(ch.LEG * (1 - P["sit"]) + ch.SEAT * P["sit"]) + P["bob"]
    hy = hip_y - ch.TORSO - ch.HEAD_UP
    return P["x"], P["y"] + hy * P["s"]


def draw_cocoon(ctx, cx, cy, s, t, P):
    """Стефко, замотаний у сітку, вниз головою. (cx, cy) — точка підвісу."""
    sw = 0.08 * math.sin(t * 1.6)
    ctx.save()
    ctx.translate(cx, cy)
    ctx.rotate(sw)
    ctx.scale(s, s)
    ctx.move_to(0, -160)
    ctx.line_to(0, -40)
    stroke(ctx, hexc('#c8b98a'), 5)
    pts = [(0, -40), (70, 20), (95, 160), (80, 300), (50, 360), (-50, 360), (-80, 300), (-95, 160), (-70, 20)]
    smooth(ctx, pts)
    ctx.save()
    ctx.clip_preserve()
    ctx.set_source_rgb(*hexc('#f6f2e7'))
    ctx.fill()
    ctx.rectangle(-100, 230, 200, 60)
    fill(ctx, hexc('#9e1d24'))
    ctx.rectangle(-100, -40, 200, 120)
    fill(ctx, hexc('#30324a'))
    for k in range(-6, 7):
        ctx.move_to(k * 30 - 120, -40)
        ctx.line_to(k * 30 + 120, 380)
        ctx.move_to(k * 30 + 120, -40)
        ctx.line_to(k * 30 - 120, 380)
    stroke(ctx, hexc('#d9cfa8'), 4)
    ctx.restore()
    smooth(ctx, pts)
    stroke(ctx, OL, 5)
    # голова вниз
    ctx.translate(0, 440)
    ctx.rotate(math.pi)
    Q = dict(P)
    Q["hat_on_head"] = 0.0
    CAST["D"].draw_head(ctx, Q)
    ctx.restore()


def draw_beard_heap(ctx, x, y, s, cap=False):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    smooth(ctx, [(-70, 0), (-50, -40), (-10, -55), (30, -48), (65, -20), (70, 0)])
    fill_ol(ctx, hexc('#4a3021'), 3)
    for k in range(8):
        ctx.move_to(-50 + k * 13, -5)
        ctx.curve_to(-46 + k * 13, -20, -52 + k * 13, -30, -48 + k * 13, -40)
        stroke(ctx, hexc('#6e4a32'), 2.5, 0.8)
    if cap:
        ctx.move_to(-62, -18)
        ctx.curve_to(-60, -70, 60, -70, 62, -18)
        ctx.close_path()
        fill_ol(ctx, hexc('#1d2740'), 4)
        ctx.rectangle(-64, -24, 128, 12)
        fill_ol(ctx, (0.06, 0.06, 0.08), 3)
        ell(ctx, 0, -46, 10, 10)
        fill_ol(ctx, hexc('#e0b83c'), 2)
    ctx.restore()


# ------------------------------------------------------------------ інтерфейс стріму
CHAT_LOG = []
for e in TL:
    for i, (u, m) in enumerate(e.get("chat") or []):
        CHAT_LOG.append((e["t0"] + 0.4 + i * 0.55, u, m))
FLOOD_WORDS = ["АХАХАХ", "ЛЕГЕНДА", "ТАТУ ТОП", "Ромцьо плаче", "КЛАСИКА", "100к!!!", "ГОЛЕНИЙ",
               "ДОВБОЙОБ ХАХА", "мама рулить", "сержант топ", "ГРИЦЬ ПРЕЗИДЕНТ", "контент року"]
USERCOLS = [hexc(c) for c in ('#ff7a7a', '#7ad0ff', '#ffd36a', '#9cf07a', '#d49cff', '#ffa86a')]


def fmt_num(n):
    return f"{int(n):,}".replace(",", " ")


def counter_value(e, t):
    p = clamp((t - e["t0"]) / max(0.6, min(e["t1"] - e["t0"], 2.5)))
    if e["c1"] - e["c0"] > 5000:
        p = ease(p) ** 0.7
    return lerp(e["c0"], e["c1"], ease(p))


def draw_stream_ui(ctx, e, t):
    if not e["ui"]:
        return
    n = counter_value(e, t)
    big = e["c1"] >= 99998 and e["c0"] >= 99998
    rrect(ctx, 34, 30, 120, 48, 10)
    fill(ctx, hexc('#e0262d'))
    ell(ctx, 58, 54, 7, 7)
    fill(ctx, (1, 1, 1), 0.6 + 0.4 * math.sin(t * 6))
    text_center(ctx, "LIVE", 104, 54, 26, (1, 1, 1))
    w = 210 if n < 1e6 else 250
    rrect(ctx, 164, 30, w, 48, 10)
    fill(ctx, (0, 0, 0), 0.6)
    ell(ctx, 192, 54, 13, 8)
    stroke(ctx, (1, 1, 1), 3)
    ell(ctx, 192, 54, 4, 4)
    fill(ctx, (1, 1, 1))
    sc = 1.0 + (0.25 * pulse(t, e["t0"], 0.05, 0.4) if e["c1"] != e["c0"] else 0)
    ctx.save()
    ctx.translate(164 + w / 2 + 18, 54)
    ctx.scale(sc, sc)
    text_center(ctx, fmt_num(n), 0, 0, 28, (1, 0.35, 0.35) if big else (1, 1, 1))
    ctx.restore()
    # чат
    msgs = [(tm, u, m) for tm, u, m in CHAT_LOG if tm <= t][-6:]
    if e.get("flood"):
        rnd = random.Random(int(t * 8))
        msgs = [(t, f"user{rnd.randint(100, 9999)}", rnd.choice(FLOOD_WORDS)) for _ in range(9)]
    if msgs:
        y = 700 - 50 * len(msgs)
        ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        for tm, u, m in msgs:
            a = clamp((t - tm) / 0.2) * (1 - clamp((t - tm - 9) / 1.0))
            if a <= 0:
                continue
            ctx.set_font_size(26)
            wu = ctx.text_extents(u + ": ").x_advance
            ctx.set_font_size(26)
            wm = ctx.text_extents(m).x_advance
            rrect(ctx, 1880 - wu - wm - 24, y - 30, wu + wm + 24, 42, 10)
            fill(ctx, (0, 0, 0), 0.5 * a)
            ctx.move_to(1880 - wu - wm - 12, y)
            ctx.set_source_rgba(*USERCOLS[hash(u) % len(USERCOLS)], a)
            ctx.show_text(u + ": ")
            ctx.set_source_rgba(1, 1, 1, a)
            ctx.show_text(m)
            y += 50


def draw_donation(ctx, e, t):
    d = e.get("don")
    if not d:
        return
    p = (t - e["t0"])
    a = clamp(p / 0.25) * (1 - clamp((t - e["t1"]) / 0.3))
    if a <= 0:
        return
    sc = ease_out_back(clamp(p / 0.35))
    ctx.save()
    ctx.translate(960, 150)
    ctx.scale(max(sc, 1e-3), max(sc, 1e-3))
    rrect(ctx, -430, -70, 860, 140, 22)
    g = cairo.LinearGradient(-430, 0, 430, 0)
    g.add_color_stop_rgba(0, 0.85, 0.15, 0.45, 0.95 * a)
    g.add_color_stop_rgba(1, 0.45, 0.2, 0.9, 0.95 * a)
    ctx.set_source(g)
    ctx.fill()
    star(ctx, -370, -10, 34, 15, 5, t)
    fill(ctx, (1, 0.85, 0.2), a)
    text_center(ctx, f"{d[0]} ₴ від {d[1]}", 20, -30, 34, (1, 1, 0.7), alpha=a)
    text_center(ctx, f"«{d[2]}»", 20, 22, 28, (1, 1, 1), alpha=a)
    ctx.restore()


def draw_subscribe(ctx, e, t):
    """Плашка «підпишись на канал X · частина 1» з кнопкою, яку «натискає» курсор."""
    if not e.get("subscribe"):
        return
    p = t - e["t0"]
    a = clamp(p / 0.25) * (1 - clamp((t - e["t1"]) / 0.3))
    if a <= 0:
        return
    sc = ease_out_back(clamp(p / 0.35))
    dur = e["t1"] - e["t0"]
    pressed = p > dur * 0.45
    ctx.save()
    ctx.translate(960, 165)
    ctx.scale(max(sc, 1e-3), max(sc, 1e-3))
    rrect(ctx, -440, -85, 880, 170, 26)
    ctx.set_source_rgba(0.08, 0.08, 0.1, 0.92 * a)
    ctx.fill()
    # логотип каналу: велика X у колі
    ctx.arc(-350, 0, 58, 0, 2 * math.pi)
    fill(ctx, (0.95, 0.85, 0.2), a)
    text_center(ctx, "X", -350, 0, 70, (0.08, 0.08, 0.1), alpha=a)
    text_center(ctx, "КАНАЛ X", -110, -28, 46, (1, 1, 1), alpha=a)
    text_center(ctx, "ЧАСТИНА 1", -110, 30, 30, (0.95, 0.85, 0.2), alpha=a)
    # кнопка
    bx, bw = 230, 300
    rrect(ctx, bx - bw / 2, -40, bw, 80, 40)
    fill(ctx, (0.35, 0.35, 0.38) if pressed else (0.9, 0.12, 0.15), a)
    text_center(ctx, "ВИ ПІДПИСАНІ ✓" if pressed else "ПІДПИСАТИСЬ", bx, 0, 28, (1, 1, 1), alpha=a)
    # курсор під'їжджає й натискає
    q = clamp((p - dur * 0.15) / (dur * 0.3))
    cxp, cyp = lerp(420, bx + 40, ease(q)), lerp(150, 20, ease(q))
    k = 0.85 if abs(p - dur * 0.45) < 0.12 else 1.0
    ctx.save()
    ctx.translate(cxp, cyp)
    ctx.scale(k, k)
    ctx.move_to(0, 0)
    for x, y in ((0, 44), (11, 33), (20, 52), (28, 48), (19, 30), (34, 30)):
        ctx.line_to(x, y)
    ctx.close_path()
    ctx.set_source_rgba(1, 1, 1, a)
    ctx.fill_preserve()
    ctx.set_source_rgba(0, 0, 0, a)
    ctx.set_line_width(3)
    ctx.stroke()
    ctx.restore()
    ctx.restore()


# ------------------------------------------------------------------ кадр
def cam_transform(e, t):
    """2D-камера поверх 3D-плану: зум і центр на голові фокус-персонажа."""
    cam, zoom, focus = e["cam"]
    if cam.startswith("med_"):  # план і так середній: зум у бітах — відносний
        zoom = max(1.0, zoom * 0.62)
    dt = t - e["t0"]
    shot_len = max(e["t1"] - e["t0"], 0.5)
    zoom = zoom * (1 + 0.03 * dt / shot_len)
    cx, cy = 960, 540
    if focus:
        m = mark(cam, "cocoon" if focus == "cocoon" else e["who"].get(focus, focus)) \
            if (focus == "cocoon" or focus in e["who"]) else None
        if m:
            cx = m["x"]
            cy = m["y"] - m["h"] * (0.68 if focus != "cocoon" else -0.1)
    if e.get("pan_up"):
        p = ease(dt / shot_len)
        cy = lerp(700, 380, p)
        zoom = 1.3
    hw, hh = 960 / zoom, 540 / zoom
    cx = clamp(cx, hw, 1920 - hw)
    cy = clamp(cy, hh, 1080 - hh)
    sh = e.get("shake", 0) * pulse(t, e["t0"], 0.03, 0.6) * 2
    return zoom, cx + sh * math.sin(t * 57), cy + sh * math.cos(t * 43)


def draw_frame(ctx, t):
    e = beat_at(t)
    if e.get("title"):
        ctx.set_source_rgb(0.05, 0.05, 0.06)
        ctx.paint()
        s = ease_out_back(clamp((t - e["t0"]) / 0.4))
        ctx.save()
        ctx.translate(960, 540)
        ctx.scale(max(s, 1e-3), max(s, 1e-3))
        text_center(ctx, e["title"], 0, 0, 120, (1, 1, 1), ol=hexc('#c0262d'), olw=16)
        ctx.restore()
        return e
    if e.get("black"):
        ctx.set_source_rgb(0, 0, 0)
        ctx.paint()
        draw_donation(ctx, e, t)
        return e
    if e.get("endtitle"):
        draw_endtitle(ctx, t - e["t0"])
        return e
    if e.get("selfies"):
        draw_selfies(ctx, e, t)
        return e
    cam = e["cam"][0]
    zoom, cx, cy = cam_transform(e, t)
    ctx.save()
    ctx.translate(960, 540)
    ctx.scale(zoom, zoom)
    ctx.translate(-cx, -cy)
    img = plate(cam, e["mood"], e["police"])
    ctx.save()
    ctx.scale(1920 / img.get_width(), 1080 / img.get_height())
    ctx.set_source_surface(img, 0, 0)
    ctx.paint()
    ctx.restore()
    draw_actors(ctx, e, t, cam)
    ctx.restore()
    # тонування заходу
    if e["mood"] == "sunset":
        ctx.set_source_rgba(1, 0.55, 0.2, 0.08)
        ctx.paint()
    g = cairo.RadialGradient(960, 540, 520, 960, 540, 1200)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0, 0, 0, 0.35)
    ctx.set_source(g)
    ctx.paint()
    return e


def draw_actors(ctx, e, t, cam):
    who = dict(e["who"])
    if e.get("climb") or e.get("fall") or e.get("cocoon"):
        who.pop("D", None)
    items = []
    for k, mk in who.items():
        if k not in CAST:
            continue
        m = mark(cam, mk)
        if m["depth"] <= 0 or m["h"] > 1500 or not (-600 < m["x"] < 2520):
            continue
        items.append((m["depth"], k, mk, m))
    items.sort(reverse=True)
    speaker_x = None
    if e["sp"] in who:
        speaker_x = mark(cam, who[e["sp"]])["x"]
    fxs = set(e.get("fx") or [])
    # кільцева лампа за персонажами
    if "ringlight" in fxs:
        m = mark(cam, "light")
        if m["depth"] > 0:
            draw_ringlight(ctx, m["x"], m["y"], m["h"] / 540)
    if e.get("heap") or e["beard"] == 0.0:
        m = mark(cam, "stump")
        draw_beard_heap(ctx, m["x"] + m["h"] * 0.35, m["y"] + 4, m["h"] / 540, cap=bool(e.get("capcover")) or e["beard"] == 0.0)
    if e.get("cocoon"):
        m = mark(cam, "B_ham")
        P = char_pose("D", e, t, 0, 0, 1, None)
        draw_cocoon(ctx, m["x"] + m["h"] * 0.45, m["y"] - m["h"] * 0.05, m["h"] / 540 * 0.95, t, P)
    for depth, k, mk, m in items:
        s = m["h"] / 540
        x, y = m["x"], m["y"]
        P = char_pose(k, e, t, x, y, s, speaker_x)
        if k == "D" and mk == "stump":
            P["sit"] = 1.0
        if k == "B" and mk == "B_ham":
            P["sit"] = 1.0
            P["y"] = y + CAST["B"].SEAT * s * 0.9 + {"oak_up": 0.2, "oak": -0.12}.get(cam, 0) * m["h"]
            P["hand_R"] = P["hand_R"] if P["hand_R"] != REST["B"] else (-30, 60)
        if k == "L" and e.get("lesyk_jump") and mk == "D":
            P["y"] = y - 150 * s
            P["x"] = x + 40 * s
            P["sit"] = 0.6
            P["hand_R"], P["hand_L"] = (-60, -40), (-60, -40)
        if k == "D" and e.get("lesyk_jump"):
            P["hand_R"], P["hand_L"] = (40, -30), (40, -10)
        if k in ("S", "T") and e.get("cop_arrive"):
            p = ease(clamp((t - e["t0"] - 0.8) / 1.4))
            P["x"] = x + (1 - p) * 300
            P["liftL"] = (1 - p) * 20 * max(0, math.sin(t * 14))
            P["liftR"] = (1 - p) * 20 * max(0, -math.sin(t * 14))
        props = {}
        if k == "Y" and ("clipper" in fxs or e.get("shave")):
            props["R"] = lambda c, h, PP: draw_clipper(c, h[0], h[1], 1.0, t, True)
        if k == "Y" and "phone_y" in fxs:
            props["R"] = lambda c, h, PP: draw_phone(c, h[0], h[1] - 20, 1.2)
        if k == "T" and "phone_t" in fxs:
            props["R"] = lambda c, h, PP: draw_phone(c, h[0], h[1] - 20, 1.2)
        if k == "S" and "phone_s" in fxs:
            props["R"] = lambda c, h, PP: draw_phone(c, h[0], h[1] - 20, 1.2)
            P["hand_R"] = (60, -60)
        if k == "B" and "helmet" in fxs:
            props["R"] = lambda c, h, PP: draw_helmet(c, h[0], h[1], 1.0)
        if k == "D" and "coins" in fxs:
            props["R"] = lambda c, h, PP: draw_coins(c, h[0], h[1] - 18, 1.6)
        if k == "Y" and e.get("shave"):
            P["hand_R"] = (90 + 20 * math.sin(t * 6), -60 + 15 * math.sin(t * 4))
        if k == "D" and e.get("shave"):
            P["beard"] = 1 - clamp((t - e["t0"] - 0.3) / (e["t1"] - e["t0"] - 0.8))
            P["tilt"] += 3 * math.sin(t * 25)
        creek = "water" in fxs and k == "D"
        if creek:
            ctx.save()
            ctx.rectangle(-500, -500, 3000, y - m["h"] * 0.14 + 500)
            ctx.clip()
        CAST[k].draw(ctx, P, props)
        if creek:
            ctx.restore()
            for r in range(3):
                rr = (t * 0.8 + r / 3) % 1
                ell(ctx, x, y - m["h"] * 0.14, 60 * s * (1 + rr * 2), 12 * s * (1 + rr))
                stroke(ctx, (1, 1, 1), 3, 0.6 * (1 - rr))
        if k == "D" and "crayfish" in fxs:
            hx, hy = head_world("D", P)
            draw_crayfish(ctx, hx + P["face"] * 12 * s, hy + 30 * s, s * 0.9, t)
        if k == "D" and e.get("rednose"):
            hx, hy = head_world("D", P)
            ell(ctx, hx + P["face"] * 10 * s, hy + 14 * s, 20 * s, 17 * s)
            fill(ctx, (0.9, 0.15, 0.1), 0.55)
        if k == "D" and e.get("shave"):
            hx, hy = head_world("D", P)
            rnd = random.Random(int(t * 25))
            for _ in range(10):
                ang = rnd.uniform(0, 6.28)
                rr = rnd.uniform(60, 220) * s
                ctx.move_to(hx + rr * math.cos(ang), hy + 70 * s + rr * math.sin(ang))
                ctx.rel_line_to(rnd.uniform(-8, 8) * s, rnd.uniform(4, 14) * s)
                stroke(ctx, hexc('#4a3021'), 3 * s)
    if e.get("climb") or e.get("fall"):
        m = mark(cam, "B_ham")
        tr = mark(cam, "trunk")
        s = tr["h"] / 540
        p = clamp((t - e["t0"]) / (e["t1"] - e["t0"]))
        P = char_pose("D", e, t, 0, 0, s, None)
        top = m["y"] - 0.35 * m["h"]
        if e.get("climb"):
            # лізе по стовбуру ривками
            step = (p * 6) % 1
            q = (int(p * 6) + ease(step)) / 6
            P.update(**EMOTIONS["angry"])
            P.update(x=tr["x"] + 0.1 * tr["h"], y=lerp(tr["y"], top, q), face=-1,
                     hand_R=(30, -120 + 25 * math.sin(t * 8)), hand_L=(30, -110 - 25 * math.sin(t * 8)),
                     liftL=40 * max(0, math.sin(t * 8)), liftR=40 * max(0, -math.sin(t * 8)), tilt=-6)
        else:
            x1 = m["x"] + 0.45 * m["h"]
            q = ease(p) ** 2
            P.update(**EMOTIONS["shocked"])
            P.update(x=lerp(tr["x"] + 0.1 * tr["h"], x1, q), y=lerp(top, m["y"] + 0.5 * m["h"], q),
                     hand_R=(60, -100), hand_L=(60, -100), tilt=200 * q)
        CAST["D"].draw(ctx, P)
    if "dish" in fxs:
        p = ease(clamp((t - e["t0"]) / 1.5))
        draw_dish2d(ctx, 760, lerp(250, 150, p), 1.3)
    if e.get("mamajoin"):
        a = clamp((t - e["t0"]) / 0.3)
        text_center(ctx, "мама_Стефка приєдналася", 960, 300, 44, (1, 0.8, 0.9), ol=OL, olw=8, alpha=a)


def draw_selfies(ctx, e, t):
    ctx.set_source_rgb(*hexc('#203020'))
    ctx.paint()
    p = t - e["t0"]
    # (хто, x, масштаб, емоція) у кадрі «селфі»
    shots = [([("S", 650, "excited"), ("B", 1300, "deadpan")], -0.08),
             ([("T", 560, "excited"), ("B", 1200, "deadpan")], 0.07),
             ([("S", 330, "excited"), ("B", 960, "deadpan"), ("T", 1600, "excited")], -0.03)]
    img = plate("police", "day", True)
    for i, (people, rot) in enumerate(shots):
        tp = p - i * 1.0
        if tp < 0:
            continue
        sc = ease_out_back(clamp(tp / 0.35))
        ctx.save()
        ctx.translate([700, 1220, 960][i], [520, 480, 590][i])
        ctx.rotate(rot)
        ctx.scale(max(sc, 1e-3) * 0.5, max(sc, 1e-3) * 0.5)
        rrect(ctx, -1000, -620, 2000, 1400, 12)
        fill(ctx, (0.98, 0.98, 0.96))
        ctx.save()
        ctx.rectangle(-960, -580, 1920, 1080)
        ctx.clip()
        ctx.translate(-960, -580)
        ctx.save()
        ctx.translate(-1100, -700)
        ctx.scale(2.6 * 1920 / img.get_width(), 2.6 * 1080 / img.get_height())
        ctx.set_source_surface(img, 0, 0)
        ctx.paint()
        ctx.restore()
        for k, x, emo in people:
            P = dict(DEFAULT_POSE, **EMOTIONS[emo])
            P.update(x=x, y=1720, s=2.4, t=t, face=1 if x < 960 else -1)
            if k != "B":
                P.update(hand_R=(70, -120), point_R=1)
            CAST[k].draw(ctx, P)
        ctx.restore()
        text_center(ctx, ["#сержант_і_павук", "#стажер_щасливий", "#контент"][i], 0, 610, 64,
                    (0.15, 0.15, 0.3), bold=False)
        flash = pulse(tp, 0, 0.02, 0.25)
        if flash > 0:
            rrect(ctx, -1000, -620, 2000, 1400, 12)
            fill(ctx, (1, 1, 1), flash)
        ctx.restore()


def draw_endtitle(ctx, p):
    ctx.set_source_rgb(*hexc('#1d3a1d'))
    ctx.paint()
    for k in range(14):
        a0 = k * math.pi / 7 + p * 0.2
        ctx.move_to(960, 540)
        ctx.arc(960, 540, 2400, a0, a0 + math.pi / 14)
        ctx.close_path()
        fill(ctx, hexc('#2c5a2a'))
    s = ease_out_back(clamp(p / 0.5))
    ctx.save()
    ctx.translate(960, 420)
    ctx.scale(max(s, 1e-3), max(s, 1e-3))
    text_center(ctx, "СТЕФКО І РОМЦЬО", 0, 0, 110, (1, 1, 1), ol=hexc('#7a1a10'), olw=20)
    ctx.restore()
    s2 = ease_out_back(clamp((p - 0.4) / 0.5))
    ctx.save()
    ctx.translate(960, 570)
    ctx.scale(max(s2, 1e-3), max(s2, 1e-3))
    rrect(ctx, -400, -50, 800, 100, 50)
    fill_ol(ctx, hexc('#c0262d'), 6)
    text_center(ctx, "БОРОДА НА КОНУ", 0, 0, 56, (1, 1, 1))
    ctx.restore()


def render_frame(t, W=1920, H=1080):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    ctx = cairo.Context(surf)
    ctx.scale(W / 1920, H / 1080)
    e = draw_frame(ctx, t)
    if not (e.get("title") or e.get("endtitle") or e.get("black") or e.get("selfies")):
        draw_stream_ui(ctx, e, t)
        draw_donation(ctx, e, t)
        draw_subscribe(ctx, e, t)
    # субтитри
    if e["sp"] and e["sp"] != "R":
        al = clamp((t - e["t0"]) / 0.12) * (1 - clamp((t - e["t1"]) / 0.12))
        draw_subtitle(ctx, 1920, 1080, NAMES[e["sp"]], COLS[e["sp"]], e["text"], al)
    fade = max(1 - clamp(t / 0.4), clamp((t - (DUR - 0.5)) / 0.5))
    if fade > 0:
        ctx.set_source_rgba(0, 0, 0, fade)
        ctx.paint()
    surf.flush()
    return surf


# ------------------------------------------------------------------ рендер
def render_segment(args):
    f0, f1, path = args
    pr = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra",
                           "-s", "1920x1080", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset",
                           "medium", "-crf", "19", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for f in range(f0, f1):
        pr.stdin.write(bytes(render_frame(f / FPS).get_data()))
    pr.stdin.close()
    pr.wait()
    return path


def main():
    out = os.path.join(ROOT, "out")
    if "--preview" in sys.argv:
        for t in [float(x) for x in sys.argv[sys.argv.index("--preview") + 1:]]:
            render_frame(t, 960, 540).write_to_png(os.path.join(out, f"ep02_prev_{t:06.1f}.png"))
        return
    if "--beats" in sys.argv:
        for e in TL:
            print(f"{e['t0']:6.1f} {e['sp'] or '-':2} {e['text'][:60]}")
        print("DUR", DUR)
        return
    a0, a1, name = 0.0, DUR, "ep02_boroda"
    if "--beats-range" in sys.argv:
        i = sys.argv.index("--beats-range")
        a, b = int(sys.argv[i + 1]), int(sys.argv[i + 2])
        a0, a1, name = TL[a]["t0"], TL[b]["t1"], "ep02_urivok"
    if "--range" in sys.argv:
        i = sys.argv.index("--range")
        a0, a1, name = float(sys.argv[i + 1]), float(sys.argv[i + 2]), "ep02_urivok"
    f0, nf = int(a0 * FPS), int((a1 - a0) * FPS)
    nseg = 16
    b = [f0 + nf * i // nseg for i in range(nseg + 1)]
    segs = [(b[i], b[i + 1], os.path.join(out, f"e2seg{i:02d}.mp4")) for i in range(nseg)]
    with Pool(os.cpu_count()) as pool:
        paths = pool.map(render_segment, segs)
    lst = os.path.join(out, "e2segs.txt")
    open(lst, "w").writelines(f"file '{p}'\n" for p in paths)
    vid = os.path.join(out, "ep02_video.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c", "copy", vid], check=True)
    for p in paths + [lst]:
        os.remove(p)
    from audio2 import build_audio
    wav = os.path.join(out, "ep02_audio.wav")
    build_audio(wav, TL, DUR)
    final = os.path.join(out, name + ".mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vid, "-ss", f"{a0:.3f}", "-i", wav,
                    "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-shortest", "-movflags", "+faststart", final], check=True)
    os.remove(vid)
    print("OK", final, DUR)


if __name__ == "__main__":
    main()
