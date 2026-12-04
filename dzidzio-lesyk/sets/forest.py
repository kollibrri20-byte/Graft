"""3D-локація «Лісова галявина» (Blender/bpy). Рендерить фонові плани (plates) для кожної камери
і зберігає проєкції «міток» (де стоять персонажі) у JSON, щоб 2D-героїв ставити точно на 3D-землю.

    python3 sets/forest.py                 # усі камери, день + захід
    python3 sets/forest.py wide med_d      # лише вибрані
    python3 sets/forest.py --fast          # швидкий чорновий рендер
"""
import json
import math
import os
import random
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "plates")
FAST = "--fast" in sys.argv
rnd = random.Random(42)

# ------------------------------------------------------------------ helpers
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, rgb, rough=0.8, emit=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def srgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def put(obj, m, name=None, flat=True):
    obj.data.materials.append(m)
    if name:
        obj.name = name
    if not flat:
        bpy.ops.object.shade_smooth()
    return obj


def cyl(r, h, loc, m, verts=10, r2=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2 if r2 is not None else r,
                                    depth=h, location=loc, rotation=rot)
    return put(bpy.context.object, m)


def blob(r, loc, m, sub=1, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc)
    o = bpy.context.object
    o.scale = scale
    return put(o, m)


def box(size, loc, m, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        md = o.modifiers.new("b", "BEVEL")
        md.width = bevel
        md.segments = 3
    return put(o, m)


# ------------------------------------------------------------------ scene
GREENS = [srgb(c) for c in ('#2f7a2a', '#3f8f2c', '#56a336', '#2a6a28', '#6ab83e')]


def tree(x, y, s=1.0, oak=False):
    bark = mat("bark", srgb('#5a4430'))
    h = (6.5 if oak else rnd.uniform(5, 9)) * s
    r = (0.55 if oak else rnd.uniform(0.18, 0.32)) * s
    cyl(r, h, (x, y, h / 2), bark, 9, r * 0.6)
    leaves = [mat(f"leaf{i}", c) for i, c in enumerate(GREENS)]
    n = 7 if oak else rnd.randint(3, 6)
    for k in range(n):
        a = rnd.uniform(0, 6.28)
        d = rnd.uniform(0.3, 1.6 if oak else 1.0) * s
        z = h * rnd.uniform(0.72, 1.02)
        rr = rnd.uniform(1.3, 2.2) * s * (1.4 if oak else 1)
        blob(rr, (x + d * math.cos(a), y + d * math.sin(a), z), rnd.choice(leaves), 1,
             (1, 1, rnd.uniform(0.7, 0.9)))
    return h


def build(police=False):
    reset()
    sc = bpy.context.scene
    # земля з горбиками
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=80, y_subdivisions=80, size=120)
    g = bpy.context.object
    for v in g.data.vertices:
        x, y = v.co.x, v.co.y
        d = math.hypot(x, y)
        v.co.z = (0.25 * math.sin(x * 0.35) * math.cos(y * 0.3) + 0.4 * math.sin(x * 0.11 + 1)
                  ) * min(1, max(0, (d - 6) / 10))
    gm = bpy.data.materials.new("ground")
    gm.use_nodes = True
    nt = gm.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.6
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*srgb('#3a7a22'), 1)
    ramp.color_ramp.elements[1].color = (*srgb('#6fae38'), 1)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.95
    g.data.materials.append(gm)
    # стежка / утоптана земля на галявині
    bpy.ops.mesh.primitive_circle_add(vertices=40, radius=4.5, fill_type='NGON', location=(0.5, 0.5, 0.02))
    put(bpy.context.object, mat("dirt", srgb('#a8865a')))
    bpy.context.object.scale = (1.3, 0.8, 1)

    # дуб Гриця
    tree(-3.2, 4.2, 1.0, oak=True)
    bark = mat("bark", srgb('#5a4430'))
    cyl(0.16, 2.6, (-2.0, 4.0, 3.0), bark, 8, 0.1, rot=(0, math.radians(75), math.radians(-8)))
    # гамак-сітка: вигнута площина з wireframe
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=14, y_subdivisions=6, size=1, location=(-1.6, 3.6, 2.35))
    hm = bpy.context.object
    hm.scale = (2.4, 1.1, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for v in hm.data.vertices:
        v.co.z -= 0.55 * (1 - (2 * v.co.x / 2.4) ** 2) + 0.15 * (1 - (2 * v.co.y / 1.1) ** 2)
    w = hm.modifiers.new("w", "WIREFRAME")
    w.thickness = 0.035
    put(hm, mat("net", srgb('#d9cfa8')))
    for sx in (-1.2, 1.2):  # мотузки
        cyl(0.02, 1.0, (-1.6 + sx, 3.6, 2.75), mat("rope", srgb('#c8b98a')), 6)
    # супутникова тарілка на верхівці
    cyl(0.05, 1.2, (-3.2, 4.2, 7.0), mat("metal", srgb('#b0b4ba'), 0.3), 8)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.55, location=(-3.0, 4.0, 7.6), rotation=(math.radians(60), 0, math.radians(30)))
    d = bpy.context.object
    d.scale = (1, 1, 0.3)
    put(d, mat("dish", srgb('#eef0f2'), 0.4))

    # бус
    bus = mat("bus", srgb('#9fcbb5'))
    box((4.6, 1.9, 1.9), (5.2, 5.0, 1.35), bus, rot=(0, 0, math.radians(-25)), bevel=0.25)
    box((4.65, 1.95, 0.35), (5.2, 5.0, 0.62), mat("bus2", srgb('#efe6cf')), rot=(0, 0, math.radians(-25)), bevel=0.12)
    glass = mat("glass", srgb('#2c3c4c'), 0.1)
    for k in range(3):
        ox = -1.2 + k * 1.1
        a = math.radians(-25)
        box((0.85, 1.98, 0.6), (5.2 + ox * math.cos(a), 5.0 + ox * math.sin(a), 1.75), glass, rot=(0, 0, a), bevel=0.08)
    tyre = mat("tyre", srgb('#1b1b1b'))
    for ox in (-1.5, 1.5):
        for oy in (-0.95, 0.95):
            a = math.radians(-25)
            x = 5.2 + ox * math.cos(a) - oy * math.sin(a)
            y = 5.0 + ox * math.sin(a) + oy * math.cos(a)
            cyl(0.42, 0.3, (x, y, 0.42), tyre, 16, rot=(math.radians(90), 0, a))
    bpy.ops.object.text_add(location=(5.2 - 0.0, 5.0 - 1.0, 1.25), rotation=(math.radians(90), 0, math.radians(-25)))
    tx = bpy.context.object
    tx.data.body = "DZ   O TOUR"
    tx.data.size = 0.45
    tx.data.align_x = 'CENTER'
    tx.data.extrude = 0.01
    put(tx, mat("paint", srgb('#c0262d')))
    tx.location = (5.2 + 1.0 * math.sin(math.radians(-25)) * 0, 5.0, 1.25)
    tx.location = (5.2 + 0.98 * math.sin(math.radians(25)), 5.0 - 0.98 * math.cos(math.radians(25)), 1.2)

    # пеньок
    cyl(0.38, 0.45, (0.2, 0.6, 0.22), mat("stump", srgb('#8a6440')), 12, 0.34)
    cyl(0.34, 0.02, (0.2, 0.6, 0.46), mat("rings", srgb('#d7b07a')), 12)

    # струмок
    bpy.ops.mesh.primitive_plane_add(size=1, location=(-12, -10, 0.03))
    cr = bpy.context.object
    cr.scale = (30, 2.2, 1)
    cr.rotation_euler = (0, 0, math.radians(12))
    put(cr, mat("water", srgb('#4a8fb8'), 0.05))
    for k in range(14):
        blob(rnd.uniform(0.2, 0.5), (-22 + k * 1.6 + rnd.uniform(-0.4, 0.4), -12.2 + k * 0.35 + rnd.choice((-1.3, 1.4)), 0.05),
             mat("stone", srgb('#8e8a84')), 1, (1, 1, 0.5))

    # ліс довкола (кільцем, з просвітом на галявину)
    for i in range(150):
        a = rnd.uniform(0, 6.28)
        d = rnd.uniform(9, 45)
        x, y = d * math.cos(a), d * math.sin(a) + 3
        if abs(y + 10 - x * 0.21) < 3:  # не саджаємо в струмок
            continue
        tree(x, y, rnd.uniform(0.8, 1.3))
    # кущі та папороть
    for i in range(90):
        a = rnd.uniform(0, 6.28)
        d = rnd.uniform(6.5, 16)
        x, y = d * math.cos(a), d * math.sin(a) + 2
        if y < -2 and abs(x) < 9:  # не перед камерою
            continue
        blob(rnd.uniform(0.3, 0.6), (x, y, 0.15), mat(f"leaf{i % 5}", GREENS[i % 5]), 2, (1.4, 1, 0.65))
    # дальній «щільний» ліс, щоб не було видно горизонту
    for i in range(60):
        a = i / 60 * 6.28
        tree(52 * math.cos(a), 52 * math.sin(a) + 3, 1.6)

    if police:
        car = mat("car", srgb('#f4f4f4'), 0.3)
        blue = mat("carblue", srgb('#1f4fb3'), 0.3)
        a = math.radians(30)
        box((4.2, 1.8, 0.9), (6.0, -1.5, 0.75), car, rot=(0, 0, a), bevel=0.2)
        box((2.2, 1.6, 0.7), (5.8, -1.6, 1.45), car, rot=(0, 0, a), bevel=0.15)
        box((4.25, 1.85, 0.22), (6.0, -1.5, 0.85), blue, rot=(0, 0, a), bevel=0.05)
        box((0.9, 0.35, 0.15), (5.8, -1.6, 1.88), mat("siren", srgb('#2b6cff'), 0.2, emit=4), rot=(0, 0, a))
        for ox in (-1.4, 1.4):
            for oy in (-0.9, 0.9):
                x = 6.0 + ox * math.cos(a) - oy * math.sin(a)
                y = -1.5 + ox * math.sin(a) + oy * math.cos(a)
                cyl(0.36, 0.28, (x, y, 0.36), tyre, 16, rot=(math.radians(90), 0, a))
    return sc


# ------------------------------------------------------------------ світло, рендер
def light(sc, mood):
    world = bpy.data.worlds.new("w")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    sky = world.node_tree.nodes.new("ShaderNodeTexSky")
    world.node_tree.links.new(sky.outputs["Color"], bg.inputs["Color"])
    if mood == "sunset":
        sky.sun_elevation = math.radians(5)
        sky.sun_rotation = math.radians(200)
        bg.inputs["Strength"].default_value = 0.6
        sun_e, sun_rot, col, strength = 8, 200, (1.0, 0.6, 0.35), 2.6
    else:
        sky.sun_elevation = math.radians(45)
        sky.sun_rotation = math.radians(150)
        bg.inputs["Strength"].default_value = 0.25
        sun_e, sun_rot, col, strength = 50, 150, (1.0, 0.95, 0.85), 1.2
    bpy.ops.object.light_add(type='SUN')
    s = bpy.context.object
    s.data.energy = strength
    s.data.color = col
    s.data.angle = math.radians(3)
    s.rotation_euler = (math.radians(90 - sun_e), 0, math.radians(sun_rot + 90))
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 16 if FAST else 32
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    sc.render.resolution_percentage = 50 if FAST else 100
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = -0.3 if mood == 'sunset' else -0.55
    # контур як у 2D-персонажів
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = 'ABSOLUTE'
    sc.render.line_thickness = 1.6
    fs = sc.view_layers[0].freestyle_settings
    ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new("lines")
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new("ink")
    ls.linestyle.color = (0.08, 0.06, 0.05)


# камера: (позиція, ціль, фокус мм, глибина різкості: f-stop або None)
CAMS = {
    "wide":    ((0.6, -11.5, 1.7), (0.4, 2.0, 1.3), 30, None),
    "med_d":   ((0.9, -3.6, 1.35), (0.2, 0.6, 1.05), 40, 2.8),
    "med_l":   ((-1.6, -2.6, 1.45), (1.7, 0.4, 1.2), 40, 2.8),
    "med_y":   ((2.6, -2.6, 1.45), (-1.3, 0.3, 1.2), 40, 2.8),
    "oak_up":  ((-0.6, -0.8, 0.8), (-1.8, 3.6, 2.2), 26, None),
    "oak":     ((0.8, -3.5, 1.9), (-2.0, 3.6, 2.0), 30, None),
    "bus":     ((2.6, 0.6, 1.5), (5.4, 4.0, 1.2), 32, 4.0),
    "creek":   ((-9.5, -14.5, 1.3), (-13.0, -10.6, 0.4), 32, 4.0),
    "police":  ((-2.5, -8.0, 1.6), (3.5, 0.0, 1.0), 28, None),
}
# мітки персонажів у світі (x, y, z підлоги)
MARKS = {
    "stump": (0.2, 0.6, 0.0), "D": (0.2, 0.45, 0.0), "L": (1.7, 0.2, 0.0), "Y": (-1.3, 0.0, 0.0),
    "B_ham": (-1.6, 3.6, 1.75), "B_ground": (-2.2, 2.6, 0.0), "cop1": (3.6, -0.6, 0.0),
    "cop2": (4.6, -0.2, 0.0), "bus_d": (4.0, 2.6, 0.0), "bus_l": (4.9, 2.3, 0.0),
    "creek_d": (-12.9, -10.9, 0.0), "creek_b": (-11.3, -11.9, 0.0), "light": (-0.4, -0.9, 0.0),
    "cocoon": (-1.6, 3.6, 0.9), "Y_near": (-0.5, 0.25, 0), "trunk": (-2.6, 3.7, 0),
}


def add_cam(sc, name):
    pos, tgt, lens, fstop = CAMS[name]
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cam = bpy.data.objects.new(name, cd)
    sc.collection.objects.link(cam)
    cam.location = pos
    d = Vector(tgt) - Vector(pos)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    if fstop:
        cd.dof.use_dof = True
        cd.dof.focus_distance = d.length
        cd.dof.aperture_fstop = fstop
    return cam


def project(sc, cam):
    out = {}
    for k, (x, y, z) in MARKS.items():
        a = world_to_camera_view(sc, cam, Vector((x, y, z)))
        b = world_to_camera_view(sc, cam, Vector((x, y, z + 1.8)))
        out[k] = dict(x=a.x * 1920, y=(1 - a.y) * 1080, h=(a.y - b.y) * -1080 * -1, depth=a.z)
        out[k]["h"] = abs((b.y - a.y) * 1080)
    return out


def main():
    names = [a for a in sys.argv[1:] if not a.startswith("--")] or list(CAMS)
    os.makedirs(OUT, exist_ok=True)
    meta_path = os.path.join(OUT, "marks.json")
    meta = json.load(open(meta_path)) if os.path.exists(meta_path) else {}
    for police in (False, True):
        for mood in ("day", "sunset"):
            sc = build(police)
            light(sc, mood)
            for n in names:
                if police and n not in ("police", "wide", "med_d", "oak"):
                    continue
                cam = add_cam(sc, n)
                sc.camera = cam
                tag = f"{n}_{mood}" + ("_police" if police else "")
                sc.render.filepath = os.path.join(OUT, tag + ".png")
                bpy.context.view_layer.update()
                meta[n] = project(sc, cam)
                print("render", tag, flush=True)
                bpy.ops.render.render(write_still=True)
            json.dump(meta, open(meta_path, "w"), indent=1)


if __name__ == "__main__":
    main()
