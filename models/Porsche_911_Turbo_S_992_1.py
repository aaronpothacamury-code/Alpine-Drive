"""Alpine Drive | 2024 Porsche 911 Turbo S Coupé, 992.1 | Blender 4.3.2

blender -b --factory-startup --python-exit-code 1 --python Porsche_911_Turbo_S_992_1.py
Optional after -- : --out DIRECTORY --save-blend --game --paint blue
Exports Porsche-911-Turbo-S-992-1.glb, .fbx and .json to the current directory.
No external files needed. The new scene leaves existing objects intact.
The .blend has active aero drivers. Exchange formats contain neutral meshes.

Dimensions are in mm before mesh creation, Blender units are metres.
Origin at ground level between axles, +X rearward, +Y right, +Z up.
Data: https://www.carexpert.com.au/porsche/911/2024/dimensions
Reference elevations: https://www.stuttcars.com/porsche-911-turbo-s-992/
Reconstruction for visual use. Surface sections, overhang split and actuator
travel are estimates. The 126 mm undertray datum represents unladen clearance.
"""

import argparse
import json
import math
import sys
from pathlib import Path
from math import pi, sin, cos, sqrt, exp, radians, tau
import bpy
import bmesh
from mathutils import Vector, Matrix


def options():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path.cwd())
    ap.add_argument("--save-blend", action="store_true", help="Also save an editable Blender copy")
    ap.add_argument("--paint", choices=("silver", "blue"), default="silver")
    ap.add_argument("--game", action="store_true", help="Use the lower tessellation for Alpine Drive")
    return ap.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])


OPT = options()
LIGHT = OPT.game
BASE = OPT.out.resolve() / "Porsche-911-Turbo-S-992-1"
BASE.parent.mkdir(parents=True, exist_ok=True)
WB, LENGTH, WIDTH, HEIGHT, CLEARANCE = 2450, 4535, 1900, 1303, 126
OVERHANG = (993, 1092)
TRACK = (1583, 1600)
TYRE = (255, 315)
RIM = (20 * 25.4, 21 * 25.4)
RIM_WIDTH = (9.5 * 25.4, 12 * 25.4)
RAD = tuple(d / 2 + w * h for d, w, h in zip(RIM, TYRE, (0.35, 0.30)))
AXLE = (-WB / 2, WB / 2)
N, T = AXLE[0] - OVERHANG[0], AXLE[1] + OVERHANG[1]
assert T - N == LENGTH
SCALE = 0.001
V = Vector
D = bpy.data
C = bpy.context
if C.mode != "OBJECT":
    raise RuntimeError("Return to Object Mode before building the Turbo S.")
scene = D.scenes.new("Porsche 911 Turbo S | 2024")
C.window.scene = scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1.0
scene.unit_settings.length_unit = "METERS"


def collection(name):
    c = D.collections.new(name)
    scene.collection.children.link(c)
    return c


BODY, AERO, LAMP, GLASS, WH, CAB = groups = [
    collection(n)
    for n in (
        "Body_Chassis",
        "Aero_Bumpers",
        "Lighting_Assemblies",
        "Glass_Greenhouse",
        "Wheels_Brakes",
        "Interior_Base",
    )
]
objects = []


def pivot(name, c, at):
    ob = D.objects.new(name, None)
    c.objects.link(ob)
    ob.location = V(at) * SCALE
    ob.empty_display_type = "PLAIN_AXES"
    ob.empty_display_size = 0.075
    return ob


root = pivot("911 Turbo S | 992.1 | Controls", BODY, (0, 0, 0))
root["wheelbase_mm"] = WB
root["source"] = "992.1 Turbo S · CarExpert 2024 and Stuttcars"
root["variant"] = "Coupé · 992.1 · Turbo S Exclusive Design · PCCB · sports exhaust"


def rgb(web):
    def linear(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return tuple(linear(int(web[i : i + 2], 16)) for i in (0, 2, 4)) + (1.0,)


def material(label, web, metal=0.0, rough=0.38, coat=0.0, light=0.0, transparent=0.0):
    mat = D.materials.new(label)
    mat.use_nodes = True
    mat.diffuse_color = rgb(web)
    mat.metallic, mat.roughness = metal, rough
    p = mat.node_tree.nodes.get("Principled BSDF")
    for k, value in {
        "Base Color": rgb(web),
        "Metallic": metal,
        "Roughness": rough,
        "Coat Weight": coat,
        "Coat Roughness": 0.093,
        "IOR": 1.49,
        "Transmission Weight": transparent,
        "Emission Color": rgb(web),
        "Emission Strength": light,
    }.items():
        p.inputs[k].default_value = value
    if transparent:
        if hasattr(mat, "use_transparency_overlap"):
            mat.use_transparency_overlap = False
        if hasattr(mat, "use_raytrace_refraction"):
            mat.use_raytrace_refraction = True
        mat.diffuse_color = rgb(web)[:3] + (0.42,)
    return mat


paint = material("992 | GT Silver metallic", "aeb8c6", 0.76, 0.212, 1)
if OPT.paint == "blue":
    paint = material("992 | Gentian Blue", "143a69", 0.62, 0.209, 1)
piano = material("992 | piano black", "11131a", 0.34, 0.205, 0.85)
shadow = material("Intake shadow", "08090d", 0.02, 0.56)
seal = material("EPDM joint", "101317", 0.03, 0.63)
alloy = material("Brushed aluminium", "c0c6ce", 0.89, 0.26, 0.22)
smoke = material("Smoked chrome", "424955", 0.83, 0.24, 0.45)
carbon = material("Carbon twill", "20232b", 0.43, 0.34, 0.75)
glass = material("992 | smoked glass", "718596", 0.05, 0.051, 0.4, transparent=0.84)
backglass = material("992 | privacy glazing", "425468", 0.07, 0.055, 0.55, transparent=0.735)
lens = material("Polycarbonate optics", "cadbee", 0.04, 0.061, 0.7, transparent=0.91)
ruby = material("Ruby outer lens", "790312", 0.24, 0.165, 0.85)
tail = material("992 | Ruby lightbar", "ff1023", 0.08, 0.19, 0.2, 2.05)
white = material("PDLS matrix", "e1f5ff", 0.02, 0.16, 0.5, 3.9)
gold = material("Crest gold", "ce9a48", 0.67, 0.24, 0.38)
red = material("Sport Chrono red", "d51022", 0.26, 0.292, 0.7)
blue = material("Euro blue", "0966c3", 0.22, 0.25, 0.55)
enamel = material("Porcelain", "f4f6fa", 0.13, 0.235, 0.53)
rubber = material("Tire rubber", "17191c", 0, 0.71)
tread = material("Tyre channels", "090b0d", 0, 0.91)
rim = material("Platinum satin", "303239", 0.8, 0.204, 0.36)
steel = material("PCCB ceramic ring", "797c81", 0.84, 0.442)
leather = material("Anthracite grain", "191b24", 0.02, 0.57)
hide = material("Bordeaux leather", "672130", 0.02, 0.55)
thread = material("Contrast seam", "d8c7b5", 0.03, 0.48)
display = material("Instruments", "14283e", 0.2, 0.24, 0.45, 0.27)


def finish(mat, style):
    tree = mat.node_tree

    def node(kind, x, y):
        n = tree.nodes.new("ShaderNode" + kind)
        n.location = (x, y)
        return n

    link = tree.links.new
    p = tree.nodes.get("Principled BSDF")
    tex = node("TexCoord", -1190, 0)
    if style == "twill":
        mapping = node("Mapping", -952, 0)
        mapping.inputs["Rotation"].default_value[2] = pi / 4
        link(tex.outputs["Object"], mapping.inputs["Vector"])
        checker = node("TexChecker", -720, 0)
        checker.inputs["Scale"].default_value = 310.0
        checker.inputs["Color1"].default_value = rgb("12161c")
        checker.inputs["Color2"].default_value = rgb("333842")
        link(mapping.outputs[0], checker.inputs[0])
        link(checker.outputs[0], p.inputs["Base Color"])
        height = checker.outputs[1]
    else:
        noise = node("TexNoise", -680, -10)
        noise.inputs["Scale"].default_value = {"flake": 1680.0, "hide": 830.0, "brush": 230.0}[style]
        noise.inputs["Detail"].default_value = 2.0
        if style == "brush":
            (p.inputs.get("Anisotropic") or p.inputs["Anisotropic IOR Level"]).default_value = 0.49
            mapping = node("Mapping", -950, 0)
            mapping.inputs["Scale"].default_value = (1.0, 16.0, 24.0)
            link(tex.outputs["Object"], mapping.inputs["Vector"])
            link(mapping.outputs[0], noise.inputs[0])
        else:
            link(tex.outputs["Object"], noise.inputs[0])
        height = noise.outputs["Fac"]
    bump = node("Bump", -310, -90)
    bump.inputs["Strength"].default_value = 0.17 if style != "flake" else 0.082
    bump.inputs["Distance"].default_value = 0.000025 if style == "flake" else 0.000125
    link(height, bump.inputs["Height"])
    link(bump.outputs[0], p.inputs["Normal"])


for mat, kind in [(paint, "flake"), (alloy, "brush"), (carbon, "twill"), (leather, "hide"), (hide, "hide")]:
    finish(mat, kind)


def mix(a, b, t):
    return a + (b - a) * t


def smooth(v):
    t = min(1.0, max(0.0, v))
    return t * t * (3.0 - 2.0 * t)


def gauss(v, center, sigma):
    return exp(-(((v - center) / sigma) ** 2))


def sample(n, fn):
    return [fn(i / n) for i in range(n + 1)]


def res(n):
    return max(3, round(n * 0.55)) if LIGHT else n


def hermite(x, table):
    # Shape-preserving cubic interpolation. Zero slopes at local extrema.
    if x <= table[0][0]:
        return table[0][1]
    if x >= table[-1][0]:
        return table[-1][1]
    i = next(j for j in range(len(table) - 1) if x <= table[j + 1][0])

    def diff(j):
        return (table[j + 1][1] - table[j][1]) / (table[j + 1][0] - table[j][0])

    def slope(j):
        if j == 0:
            return diff(0)
        if j == len(table) - 1:
            return diff(j - 1)
        a, b = diff(j - 1), diff(j)
        return 2 * a * b / (a + b) if a * b > 0 else 0.0

    a, b = table[i], table[i + 1]
    h = b[0] - a[0]
    t = (x - a[0]) / h
    return mix(a[1], b[1], smooth(t)) + h * t * (1 - t) * ((1 - t) * slope(i) - t * slope(i + 1))


def mesh(
    col,
    name,
    mat,
    points,
    faces,
    *,
    parent=None,
    guide=None,
    closed=False,
    solid=0.0,
    bevel=0.0,
    sub=0,
    indices=None,
    signal=0,
    role="",
    sharp=42,
):
    """Vertices in global mm, local mesh in metres, object origin near each part."""
    me = D.meshes.new(name)
    vec = [V(x) * SCALE for x in points]
    mid = sum(vec, V()) / len(vec)
    me.from_pydata([v - mid for v in vec], [], faces)
    mats = list(mat) if isinstance(mat, (tuple, list)) else [mat]
    for m in mats:
        me.materials.append(m)
    if indices is not None:
        me.polygons.foreach_set("material_index", indices)
    me.update()
    if closed:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(me)
        bm.free()
    elif guide is not None:
        if sum(p.normal.dot(V(guide)) * p.area for p in me.polygons) < 0:
            me.flip_normals()
    if me.validate(verbose=False):
        raise ValueError("Invalid source topology: " + name)
    me.update()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.set_sharp_from_angle(angle=radians(sharp))
    ob = D.objects.new(name, me)
    col.objects.link(ob)
    ob.parent = parent if parent else shell
    ob.location = mid - ob.parent.location
    if signal:
        ob["indicator"] = signal
    if role:
        ob["part"] = role
    if sub and not LIGHT:
        mod = ob.modifiers.new("Surface refinement", "SUBSURF")
        mod.levels = min(1, sub)
        mod.render_levels = sub
        mod.boundary_smooth = "PRESERVE_CORNERS"
    if solid:
        mod = ob.modifiers.new("Return flange", "SOLIDIFY")
        mod.thickness = solid * SCALE
        mod.offset = -1.0
        mod.use_even_offset = False
    if bevel:
        mod = ob.modifiers.new("Edge highlight", "BEVEL")
        mod.width = bevel * SCALE
        mod.segments = 1 if LIGHT else 3
        mod.limit_method = "ANGLE"
        mod.angle_limit = radians(29.0)
        mod.harden_normals = True
        mod.use_clamp_overlap = True
    if bevel or solid:
        mod = ob.modifiers.new("Area weighted normals", "WEIGHTED_NORMAL")
        mod.keep_sharp = True
        mod.weight = 50
    objects.append(ob)
    return ob


def patch(col, name, mat, rows, *, loop=False, periodic=False, caps=False, bands=None, **kw):
    """Loft matching, evenly wound rings. The two parameters may be periodic."""
    w, h = len(rows[0]), len(rows)
    assert all(len(r) == w for r in rows) and w >= 2 and h >= 2
    vs = [p for row in rows for p in row]
    faces, ids = [], []
    for j in range(h if periodic else h - 1):
        for i in range(w if loop else w - 1):
            b = (i + 1) % w
            k = (j + 1) % h
            faces.append((j * w + i, j * w + b, k * w + b, k * w + i))
            ids.append(bands[j] if bands else 0)
    if caps:
        for j in [0, h - 1]:
            ring = [j * w + i for i in range(w)]
            if w == 4:
                faces.append(tuple(ring))
                ids.append(0)
            else:
                vs.append(sum((V(p) for p in rows[j]), V()) / w)
                for i in range(w):
                    faces.append((ring[i], ring[(i + 1) % w], len(vs) - 1))
                    ids.append(0)
    return mesh(
        col, name, mat, vs, faces, closed=loop and (caps or periodic), indices=ids if bands else None, **kw
    )


def surface(col, name, mat, n, m, fn, **kw):
    return patch(col, name, mat, [sample(n, lambda u: fn(u, v / m)) for v in range(m + 1)], **kw)


def block(col, name, mat, c, size, r=1.0, rotation=None, **kw):
    a, b, d = (v * 0.5 for v in size)
    rot = rotation if rotation is not None else Matrix.Identity(3)
    rows = [[V(c) + rot @ V((x, y, z)) for x, y in [(-a, -b), (a, -b), (a, b), (-a, b)]] for z in (-d, d)]
    return patch(col, name, mat, rows, loop=True, caps=True, bevel=r, **kw)


def basis(axis):
    v = V(axis).normalized()
    x = v.orthogonal().normalized()
    return x, v.cross(x), v


def turn(col, name, mat, c, axis, profile, n=48, *, capped=False, **kw):
    """Radial lathe, profile entries are (axial distance, radius) in mm."""
    x, y, z = basis(axis)
    unit = [x * cos(tau * i / n) + y * sin(tau * i / n) for i in range(n)]
    rows = [[V(c) + z * h + v * r for v in unit] for h, r in profile]
    return patch(col, name, mat, rows, loop=True, periodic=not capped, caps=capped, **kw)


def disc(col, name, mat, c, axis, r, d, n=32, **kw):
    return turn(col, name, mat, c, axis, [(-d / 2, r), (d / 2, r)], n, capped=True, **kw)


def sweep(col, name, mat, pts, r, *, repeat=False, n=8, **kw):
    """Parallel transport frames keep thin shutlines stable near inflection points."""
    pts = [V(p) for p in pts]
    rows = []
    a = None
    for i, p in enumerate(pts):
        v = (
            pts[(i + 1) % len(pts) if repeat else min(i + 1, len(pts) - 1)]
            - pts[(i - 1) % len(pts) if repeat else max(0, i - 1)]
        ).normalized()
        a = v.orthogonal().normalized() if a is None else (a - v * a.dot(v)).normalized()
        b = v.cross(a)
        rows.append([p + r * (a * cos(tau * j / n) + b * sin(tau * j / n)) for j in range(n)])
    return patch(col, name, mat, rows, loop=True, periodic=repeat, caps=not repeat, **kw)


def corners(pts, amount=0.16, n=4):
    """Round polygon corners by tangent quadratic arcs, leaving straight runs."""
    pts = [V(p) for p in pts]
    out = []
    for i, p in enumerate(pts):
        a = p.lerp(pts[i - 1], amount)
        b = p.lerp(pts[(i + 1) % len(pts)], amount)
        out += sample(n, lambda t: a * (1 - t) ** 2 + p * 2 * t * (1 - t) + b * t * t)
    return out


def oval(col, name, mat, c, radii, n=24, m=12, **kw):
    rows = []
    for j in range(m + 1):
        b = (j / m - 0.5) * (pi - 0.042)
        rows.append(
            [
                V(c)
                + V(
                    (
                        radii[0] * cos(b) * cos(tau * i / n),
                        radii[1] * cos(b) * sin(tau * i / n),
                        radii[2] * sin(b),
                    )
                )
                for i in range(n)
            ]
        )
    return patch(col, name, mat, rows, loop=True, caps=True, **kw)


# Curve-following inserts. Parallel rings provide support loops for the lip.
def surround(col, name, border, inset, pts, fn, depth, lip, rounding=0.19):
    contour = corners(pts, rounding, 3 if LIGHT else 5)
    contour = [
        a.lerp(b, t / n)
        for a, b in zip(contour, contour[1:] + contour[:1])
        for n in [max(1, math.ceil((a - b).length / 31))]
        for t in range(n)
    ]
    c = sum(contour, V((0, 0))) / len(contour)

    def row(k, d):
        return [fn(*c.lerp(v, k), d) for v in contour]

    rings = [
        row(1, -2),
        row(1, depth - 2),
        row(0.985, depth),
        row(0.917, depth + lip),
        row(0.882, depth + lip - 0.85),
        row(0.854, depth - 2),
        row(0.848, 2),
    ]
    frames = patch(col, name + " | frame", border, rings, loop=True, solid=1.1, bevel=0.34)
    # Radial quad rows, closing on a small flat hub inside the dark recess.
    vs = [p for k in (1.0, 0.86, 0.72, 0.56, 0.40, 0.28, 0.15) for p in row(k, 3.8)]
    n = len(contour)
    faces = [
        (k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i)
        for k in range(6)
        for i in range(n)
    ]
    vs.append(fn(*c, 3.8))
    faces.extend((6 * n + i, 6 * n + (i + 1) % n, 7 * n) for i in range(n))
    normal = V(fn(*c, 5)) - V(fn(*c, 0))
    mesh(col, name + " | recess", inset, vs, faces, guide=normal)
    return frames


yellow = material("PCCB | Racing Yellow", "ffbc02", 0.19, 0.25, 0.85)
shell = pivot("Body | sprung assembly", BODY, (0, 0, 0))
shell.parent = root
controls = {
    "speed_kmh": (0.0, 0.0, 330.0, "Vehicle speed in km/h"),
    "performance": (0.0, 0.0, 1.0, "Sport Plus demand, zero to one"),
    "brake_g": (0.0, 0.0, 1.4, "Positive deceleration in g"),
    "cooling": (0.0, 0.0, 1.0, "Minimum requested cooling, zero to one"),
    "wing_pose": (-1, -1, 3, "-1 Auto, 0 Stowed, 1 Speed, 2 Performance, 3 Air brake"),
    "vent_override": (-1.0, -1.0, 1.0, "Negative for auto or set 0 closed to 1 open"),
}


def drive(ob, path, idx, expr, names):
    d = ob.driver_add(path, idx).driver
    d.type = "SCRIPTED"
    for alias, key in names.items():
        var = d.variables.new()
        var.name = alias
        var.type = "SINGLE_PROP"
        var.targets[0].id = root
        var.targets[0].data_path = '["' + key + '"]'
    d.expression = expr


def install_controls():
    for key, (v, lo, hi, desc) in controls.items():
        root[key] = v
        root.id_properties_ui(key).update(min=lo, max=hi, default=v, description=desc)
    for s, label in [(-1, "L"), (1, "R")]:
        for k in range(3):
            # Rearward-tilting flaps rotate about their own inclined opening.
            p = pivot(f"Cooling.{label}.{k}", AERO, shutter_center(s, k))
            p.parent = shell
            p["aero_id"] = k + (0 if s < 0 else 3)
            p.rotation_mode = "AXIS_ANGLE"
            p.rotation_axis_angle = (0, 0.53 * s, 0.848, 0)
            drive(
                p,
                "rotation_axis_angle",
                0,
                "-1.38*(o if o>=0 else max(c,min(1,max(0,(70-v)/20,(v-150)/20))))",
                dict(c="cooling", v="speed_kmh", o="vent_override"),
            )
            shutters[s, k] = p
    # The native rig is a pose preview. The game also filters actuator speeds.
    command = "(p if p>=0 else (3 if b>.78 and v>90 else 2 if m>.5 and v>45 else 1 if v>=90 else 0))"
    args = dict(p="wing_pose", v="speed_kmh", m="performance", b="brake_g")
    rise = "min(1," + command + ")*.061+max(0," + command + "-1)*.021"
    drive(wing, "location", 2, ".956+" + rise, args)
    drive(wing, "location", 0, "1.989+.013*" + command, args)
    drive(wing, "rotation_euler", 1, "-0.055*" + command + "*(0.6 if v>260 and p<0 and b<.78 else 1)", args)
    drive(legs, "scale", 2, "1+(" + rise + ")/.073", args)
    drive(legs, "location", 0, "1.989+.0065*" + command, args)
    drive(lip, "location", 2, "-.014*min(2," + command + ")", args)


shutters = {}
wing = pivot("PAA | rear wing", AERO, (1989, 0, 956))
legs = pivot("PAA | telescoping supports", AERO, (1989, 0, 883))
lip = pivot("PAA | extendible front lip", AERO, (0, 0, 0))
for p, i in [(wing, 6), (legs, 7), (lip, 8)]:
    p.parent = shell
    p["aero_id"] = i


def shutter_center(s, k):
    return V((N + 144, s * 603, 280 + 51 * k))


# The inner cabin, haunches and both bumper ends are built on a common
# longitudinal datum. The roof line continues into the engine cover.
F0, COWL, HAUNCH, R0 = -1804.0, -638.0, 1560.0, 1993.0
ARCH = (378.0, 396.0)
HUB = (351.0, 370.0)
ENDS = 835.0


def shoulder(x):
    return hermite(
        x,
        [
            (F0, 634),
            (-1580, 759),
            (-1225, 835),
            (-929, 847),
            (COWL, 851),
            (-109, 860),
            (438, 872),
            (862, 907),
            (1210, 918),
            (HAUNCH, 899),
            (1770, 866),
            (R0, 786),
        ],
    )


def half(x):
    return hermite(
        x,
        [
            (F0, ENDS),
            (-1590, 895),
            (-1195, 920),
            (-777, 881),
            (-355, 865),
            (54, 864),
            (482, 894),
            (865, 935),
            (1100, 950),
            (1380, 950),
            (1599, 936),
            (1810, 900),
            (R0, ENDS),
        ],
    )


def tuck(z):
    return 50 * smooth((422 - z) / 244) + 12 * smooth((z - 552) / 227)


def side_y(x, z):
    v = (shoulder(x) - z) / (shoulder(x) - 161)
    transition = smooth((x - F0) / 194) * smooth((R0 - x) / 233)
    door = gauss(x, -111, 796)
    return (
        half(x)
        - tuck(z) * (1 - transition)
        - transition
        * (
            39 * exp(-max(v, 0) * 12)
            + 38 * smooth((v - 0.44) / 0.625)
            + door * (28 * gauss(v, 0.638, 0.216) + 14 * gauss(v, 0.911, 0.101) + 4.1 * gauss(v, 0.173, 0.03))
            + 19 * gauss(x, 713, 193) * gauss(v, 0.38, 0.213)
        )
    )


def sill(x):
    return 165 + 16 * smooth((-1417 - x) / 387) + 67 * smooth((x - 1540) / 453)


def bottom(x):
    for a, r, h in zip(AXLE, ARCH, HUB):
        d = abs(x - a) - r
        if d <= 0:
            return h + sqrt(max(0, r * r - (x - a) ** 2))
        if d < 13:
            return mix(h, sill(x), d / 13)
    return sill(x)


def side(s, x, t):
    # The door front rounds into the A-post, its rear arcs in front of the scoop.
    u = x + (
        72 * gauss(x, -671, 217) * smooth((t - 0.49) / 0.51)
        + (283 * smooth(t**0.57) - 40 * smooth((t - 0.78) / 0.22))
        * gauss(x, 302, 355)
        * smooth((816 - x) / 212)
    )
    z = mix(bottom(x), shoulder(u), t)
    return V((u, s * side_y(u, z), z))


def stations(a, b):
    xs = set(sample(max(14, int((b - a) / (42 if LIGHT else 24))), lambda t: mix(a, b, t)))
    for axle, r in zip(AXLE, ARCH):
        if a < axle < b:
            xs = {x for x in xs if abs(x - axle) > r + 20}
            xs.update(sample(res(88), lambda t: axle - r * cos(pi * t)))
            xs.update(axle + s * (r + e) for s in [-1, 1] for e in [3, 7, 13])
    return sorted(xs)


def face(front, y, z, d=0.0):
    q = abs(y) / ENDS
    k = 0.43 * q * q + 0.57 * q**5
    if front:
        dx = hermite(z, [(181, 41), (232, 26), (329, 10), (425, 0), (522, 12), (634, 33)])
        x = mix(N + 37 + dx, F0, k) - d
    else:
        dx = hermite(z, [(220, 56), (327, 21), (401, 10), (537, 1), (669, 2), (766, 31), (844, 62)])
        x = mix(T + (-19 - dx), R0, k) + d
    return V((x, y - math.copysign(tuck(z) * q**3, y), z))


def face_top(front, q):
    return mix(512 if front else 836, shoulder(F0 if front else R0), abs(q) ** 2.1)


def rimpoint(x, s):
    z = shoulder(x)
    return V((x, s * side_y(x, z), z))


def panel_point(s, x, z, d=0):
    return V((x, s * (side_y(x, z) + d), z))


def belt(x):
    return shoulder(x) + 19


def waist(x):
    return 0.864 * side_y(x, shoulder(x))


def top(x):
    return hermite(
        x,
        [
            (COWL, 876),
            (-469, 984),
            (-232, 1138),
            (7, 1265),
            (190, 1303),
            (374, 1298),
            (662, 1250),
            (974, 1171),
            (1260, 1084),
            (HAUNCH, 997),
        ],
    )


def edge(x):
    rise = smooth((x - COWL) / 815)
    return V(
        (
            x,
            waist(x) - 155 * rise - 31 * smooth((x - 621) / 774),
            max(belt(x) + 5, top(x) - mix(1, 56, rise) + 27 * smooth((x - 1030) / 530)),
        )
    )


def crown(q, x):
    # Front glass is raked and swept, rear glass curves around the C pillars.
    tip = edge(x)
    dx = -167 * (1 - smooth((x - COWL) / 860)) + 68 * smooth((x - 365) / 800)
    return V((x + dx * (1 - q * q), q * tip.y, mix(top(x), tip.z, abs(q) ** 2.51)))


def pane(s, x, v):
    a = V((x, waist(x), belt(x))).lerp(edge(x), v)
    return V((a.x, s * (a.y + 17 * sin(pi * v) * smooth((x - COWL) / 494)), a.z))


def rail(s, x, t):
    a = pane(s, x, 0).lerp(rimpoint(x, s), t)
    return a + V((0, 0, 12 * sin(pi * t)))


def hood(q, t):
    u = abs(q)
    a = face(True, q * ENDS, face_top(True, u))
    b = crown(q / 0.864, COWL) if u <= 0.864 else rail(1 if q >= 0 else -1, COWL, (u - 0.864) / 0.136)
    x = mix(a.x, b.x, t)
    k = mix(F0, COWL, t)
    y = q * rimpoint(k, 1).y + (a.y - q * rimpoint(F0, 1).y) * (1 - smooth(t / 0.25))
    y += (b.y - q * rimpoint(COWL, 1).y) * smooth((t - 0.72) / 0.28)
    # Depressed central luggage lid and two distinct, forward-reaching wings.
    center = 512 + 366 * (1 - (1 - t) ** 1.44)
    z = mix(center, shoulder(k), u**2.1)
    z += (
        (83 * gauss(u, 0.791, 0.176) - 22 * gauss(u, 0.48, 0.163))
        * smooth((1 - u) / 0.185)
        * sin(pi * t) ** 0.91
    )
    z += (b.z - mix(878, shoulder(COWL), u**2.1)) * smooth((t - 0.72) / 0.28)
    return V((x, y, z))


def rear(q, t):
    u = abs(q)
    s = 1 if q >= 0 else -1
    if u <= 0.637:
        a = crown(q / 0.637, HAUNCH)
    elif u < 0.85:
        a = pane(s, HAUNCH, 1 - (u - 0.637) / 0.213)
    else:
        a = rail(s, HAUNCH, (u - 0.85) / 0.15)
    b = face(False, q * ENDS, face_top(False, q))
    k = mix(HAUNCH, R0, t)
    y = mix(a.y, b.y, t) + q**5 * (rimpoint(k, 1).y - mix(rimpoint(HAUNCH, 1).y, rimpoint(R0, 1).y, t))
    z = mix(a.z, b.z, t) + u**5 * (shoulder(k) - mix(shoulder(HAUNCH), shoulder(R0), t))
    return V((mix(a.x, b.x, t), y, z + sin(pi * t) * (9 - 14 * gauss(u, 0.49, 0.2))))


def bodywork():
    block(BODY, "Undertray | static datum", carbon, (25, 0, CLEARANCE + 14), (3380, 1118, 28), 10)
    block(BODY, "Rear subframe and floor", seal, (180, 0, 214), (3490, 1134, 104), 21)

    def seam(t):
        return 0.447 + 0.214 * t - 0.023 * sin(pi * t)

    surface(
        BODY,
        "Front luggage lid",
        paint,
        res(66),
        res(54),
        lambda u, v: hood((2 * u - 1) * (seam(v) - 0.0023), v),
        guide=(0, 0, 1),
        sub=1,
        bevel=1,
        solid=3.5,
    )
    for front in (True, False):

        def bumper(u, v):
            q = 2 * u - 1
            return face(front, q * ENDS, mix(sill(F0 if front else R0), face_top(front, q), v))

        tag = "Front" if front else "Rear"
        surface(
            AERO,
            tag + " bumper",
            paint,
            res(156),
            res(32),
            bumper,
            guide=(-1 if front else 1, 0, 0),
            solid=3.8,
            bevel=1.14,
            sub=1,
        )
        surface(
            AERO,
            tag + " lower return",
            carbon,
            res(88),
            6,
            lambda u, v: bumper(u, 0).lerp(V((-1650 if front else 1835, (u * 2 - 1) * 712, 155)), v),
            guide=(0, 0, -1),
            solid=3.4,
            bevel=0.91,
        )
        sweep(BODY, tag + " perimeter joint", seal, sample(110, lambda u: bumper(u, 1)), 2.1)
    sweep(BODY, "Frunk cowl return", seal, sample(89, lambda u: hood(2 * u - 1, 1)), 2.0)
    surface(
        BODY,
        "Rear engine deck",
        paint,
        res(128),
        res(34),
        lambda u, v: rear(u * 2 - 1, v),
        guide=(0, 0, 1),
        solid=3.2,
        sub=1,
        bevel=1,
    )
    for s, label in [(-1, "L"), (1, "R")]:
        surface(
            BODY,
            "Front wing crown." + label,
            paint,
            res(46),
            res(54),
            lambda u, v: hood(s * mix(seam(v) + 0.0023, 1, u), v),
            guide=(0, 0, 1),
            solid=3.4,
            sub=1,
            bevel=1,
        )
        sweep(
            BODY,
            "Front wing seam." + label,
            seal,
            sample(67, lambda t: hood(s * seam(t), t) - V((0, 0, 1.4))),
            2.54,
        )
        for i, (a, b, name) in enumerate(
            [(F0, -677, "Fender"), (-677, 302, "Door"), (302, R0, "Wide rear quarter")]
        ):
            xs = stations(a + (1.9 if i else 0), b - (1.9 if i < 2 else 0))
            vs = sample(res(40), lambda t: t)
            patch(
                BODY,
                name + "." + label,
                paint,
                [[side(s, x, v) for x in xs] for v in vs],
                guide=(0, s, 0),
                solid=3.3,
                bevel=1,
                sub=1,
            )
            if i:
                sweep(
                    BODY,
                    name + " | shutline." + label,
                    seal,
                    sample(62, lambda v: side(s, a, v) - V((0, 1.45 * s, 0))),
                    2.58,
                )
        surface(
            BODY,
            "Shoulder rail." + label,
            paint,
            res(88),
            12,
            lambda u, v: rail(s, mix(COWL, HAUNCH, u), v),
            solid=3,
            guide=(0, s, 1),
            bevel=1,
            sub=1,
        )
        for x in (-605, 545):
            sweep(BODY, "Door upper joint." + label, seal, sample(18, lambda v: rail(s, x, v)), 2.07)
        for j in (0, 1):
            wheel_tub(j, s, label)
        pt = lambda x, z, d: panel_point(s, x, z, d)
        surround(
            AERO,
            "Turbo intake." + label,
            paint,
            shadow,
            [(724, 779), (926, 796), (879, 726), (735, 554), (614, 497), (645, 615)],
            pt,
            11,
            4,
            0.277,
        )
        sweep(
            AERO,
            "Intake leading blade." + label,
            piano,
            sample(31, lambda t: pt(652 + 94 * t, 552 + 201 * t, 11)),
            6.2,
        )
        sweep(
            AERO,
            "Intake throat." + label,
            smoke,
            sample(24, lambda t: pt(707 + 133 * t, 599 + 157 * t, 6)),
            3.7,
        )
        surround(
            BODY,
            "Flush handle." + label,
            paint,
            piano,
            [(265, 673), (467, 697), (441, 637), (314, 632), (235, 649)],
            pt,
            7,
            2,
            0.254,
        )
        oval(BODY, "Handle blade." + label, paint, pt(351, 671, 7), (108, 9, 14))
        surround(
            LAMP,
            "Repeater." + label,
            smoke,
            enamel,
            [(-1780, 573), (-1564, 579), (-1598, 553), (-1810, 545)],
            pt,
            4,
            2,
            0.1,
        )
        sweep(
            BODY,
            "Rocker shutline." + label,
            seal,
            sample(38, lambda u: pt(-675 + 986 * u, 242 + 19 * u * u, 2)),
            2.3,
        )
        sections = []
        for u in sample(39, lambda t: t):
            x = mix(-831, 812, u)
            f = 36 * smooth((u - 0.5) * 2)
            sections.append(
                [
                    (x, s * (y + f), z)
                    for y, z in [
                        (747, 183),
                        (806, 229),
                        (845, 222),
                        (872, 187),
                        (861, 163),
                        (806, 157),
                        (744, 166),
                    ]
                ]
            )
        patch(AERO, "Side skirt." + label, paint, sections, loop=True, caps=True, bevel=2.5, sub=1)
        sweep(
            AERO,
            "Sill lip." + label,
            piano,
            sample(42, lambda u: (mix(-829, 806, u), s * (852 + 36 * smooth(2 * u - 1)), 162)),
            6.0,
        )
        mirror(s, label)
    sweep(
        BODY,
        "Fuel flap",
        seal,
        [panel_point(1, -910 + 71 * cos(tau * i / 60), 697 + 67 * sin(tau * i / 60), 0.8) for i in range(60)],
        1.64,
        repeat=True,
    )


def mirror(s, label):
    oval(BODY, "Mirror | foot." + label, seal, (-408, s * 763, 875), (94, 54, 28))
    sweep(
        BODY,
        "Mirror | stalk." + label,
        piano,
        [(-398, s * 754, 872), (-335, s * 829, 904), (-322, s * 885, 929)],
        19,
        n=12,
    )
    oval(BODY, "Mirror | underside." + label, piano, (-314, s * 898, 935), (94, 106, 44), 32, 12)
    oval(BODY, "Mirror | shell." + label, paint, (-324, s * 901, 964), (91, 111, 61), 40, 16)
    oval(BODY, "Mirror | surround." + label, seal, (-265, s * 904, 951), (47, 101, 58))
    oval(GLASS, "Mirror | glass." + label, alloy, (-231, s * 905, 951), (15, 91, 49), 32, 14)


def wheel_tub(j, s, label):
    a, r, h = AXLE[j], ARCH[j], HUB[j]
    name = ("Front" if j == 0 else "Rear") + "." + label
    surface(
        BODY,
        "Splash shield." + name,
        shadow,
        res(48),
        9,
        lambda u, v: (a - (r + 14) * cos(pi * u), s * 587, mix(144, h + 6 + (r + 14) * sin(pi * u), v)),
        guide=(0, s, 0),
        solid=6,
    )

    def arch(t, k):
        x = a - (r + k) * cos(pi * t)
        z = h + (r + k) * sin(pi * t)
        return V((x, s * min(950.0, side_y(x, z) + 4.8 * sin(pi * k / 25)), z))

    surface(
        BODY,
        "Rolled wheel arch." + name,
        paint,
        res(80),
        6,
        lambda t, v: arch(t, v * 25),
        solid=3.4,
        bevel=1,
        guide=(0, s, 0),
    )
    surface(
        BODY,
        "Wheel tub." + name,
        seal,
        res(80),
        6,
        lambda t, v: arch(t, 0).lerp(V((a - (r + 8) * cos(pi * t), s * 581, h + (r + 8) * sin(pi * t))), v),
        guide=(0, 0, -1),
        solid=4,
    )
    for f in (-1, 1):
        surface(
            BODY,
            "Liner skirt." + name,
            seal,
            6,
            6,
            lambda u, v: (a + f * (r + 14 - 11 * u), s * mix(582, 899, u), mix(153, h + 2, v)),
            guide=(-f, 0, 0),
            solid=5,
        )


def crest(col, name, c, u, v, w, r, **kw):
    """Small enamel shield, local tangent frame, separate enamel inlays."""

    def pos(a, b, d):
        return V(c) + u * (a * r) + v * (b * r) + w * d

    path = [(-0.82, 1), (0.82, 1), (0.73, -0.16), (0.44, -0.72), (0, -1), (-0.44, -0.72), (-0.73, -0.16)]
    rows = [[pos(*q, z) for q in corners(path, 0.14, 2)] for z in (-0.6, 0.8)]
    patch(col, name, gold, rows, loop=True, caps=True, bevel=0.28, **kw)
    for i in range(3):
        a = 0.52 - i * 0.38
        b = 0.63 - i * 0.079
        sweep(
            col,
            name + " | enamel",
            piano if i != 1 else red,
            [pos(-b, a, 1), pos(b, a, 1)],
            r * 0.079,
            n=6,
            **kw,
        )
    sweep(col, name + " | centre", gold, [pos(0, 0.57, 1.43), pos(0, -0.51, 1.43)], r * 0.17, **kw)


def greenhouse():
    def roof_start(q):
        return 15 + 24 * abs(q) ** 2

    def roof_end(q):
        return 591 + 164 * q * q

    def glass_end(q):
        return 1468 - 63 * q * q

    surface(
        GLASS,
        "Windscreen | laminated",
        glass,
        res(84),
        res(38),
        lambda u, v: crown(u * 2 - 1, mix(COWL, roof_start(u * 2 - 1), v)),
        guide=(-1, 0, 1),
        solid=5.3,
        sub=1,
        bevel=1.1,
    )
    surface(
        BODY,
        "Double-curved roof",
        paint,
        res(80),
        res(43),
        lambda u, v: crown(u * 2 - 1, mix(roof_start(u * 2 - 1), roof_end(u * 2 - 1), v)),
        guide=(0, 0, 1),
        solid=4.4,
        sub=1,
        bevel=1.3,
    )

    def back(q, t):
        x = mix(roof_end(q), glass_end(q), t)
        return crown(q * mix(1, 0.842, t), x)

    surface(
        GLASS,
        "Rear windscreen",
        backglass,
        res(74),
        res(43),
        lambda u, v: back(2 * u - 1, v),
        guide=(1, 0, 1),
        solid=4.4,
        sub=1,
        bevel=1,
    )
    surface(
        BODY,
        "Rear screen apron",
        paint,
        res(72),
        res(16),
        lambda u, v: crown((2 * u - 1) * 0.842, mix(glass_end(2 * u - 1), HAUNCH, v)),
        guide=(0, 0, 1),
        solid=4.4,
        sub=1,
        bevel=1.2,
    )
    for i in (0, 1):
        sweep(
            GLASS,
            "Screen frit",
            seal,
            sample(82, lambda t: crown(t * 2 - 1, COWL if not i else roof_start(t * 2 - 1))),
            8,
        )
        sweep(GLASS, "Rear screen frit", piano, sample(84, lambda t: back(2 * t - 1, i)), 6.2)
    for s, label in [(-1, "L"), (1, "R")]:
        # C pillar returns follow the actual side edge of the rear glass.
        surface(
            BODY,
            "Roof buttress." + label,
            paint,
            res(47),
            12,
            lambda u, v: crown(
                s * mix(1 - 0.1579 * (0.022 + 0.978 * u), 1, v), mix(roof_end(1), glass_end(1), u)
            ),
            guide=(0, s, 1),
            solid=4.0,
            sub=1,
            bevel=0.9,
        )
        surface(
            BODY,
            "Pillar foot." + label,
            paint,
            res(19),
            9,
            lambda u, v: crown(s * mix(0.842, 1, v), mix(glass_end(1), HAUNCH, u)),
            guide=(0, s, 1),
            solid=3.8,
            bevel=1,
        )
        sweep(GLASS, "Quarter surround." + label, piano, sample(54, lambda t: back(s, t)), 6)

        def sidewin(t, v, k):
            bounds = (COWL, 439 + 91 * v, 477 + 91 * v, 1028 + 142 * sin(v * pi * 0.84) - 276 * v**2, HAUNCH)
            x = mix(bounds[k], bounds[k + 1], t)
            return pane(s, x, v)

        for i, (name, m) in enumerate(
            [
                ("Lowerable door window", glass),
                ("B-pillar", piano),
                ("Rear quarter window", backglass),
                ("Rear pillar", paint),
            ]
        ):
            surface(
                BODY if i == 3 else GLASS,
                name + "." + label,
                m,
                res([58, 8, 38, 30][i]),
                res(31),
                lambda u, v: sidewin(u, v, i),
                guide=(0, s, 0),
                solid=4.4,
                sub=1,
                bevel=1.0,
            )
        sweep(
            GLASS,
            "Glass lower reveal." + label,
            piano,
            sample(67, lambda t: pane(s, mix(COWL, 1028, t), 0)),
            9.7,
        )
        sweep(GLASS, "Rear window edge." + label, piano, sample(43, lambda t: sidewin(1, t, 2)), 10.0)
        sweep(GLASS, "Glass header." + label, piano, sample(69, lambda u: pane(s, mix(COWL, 820, u), 1)), 15)
        sweep(
            BODY,
            "A-pillar arc." + label,
            paint,
            sample(64, lambda u: crown(s, mix(COWL, 745, u)) + V((0, 3 * s, 11))),
            21.0,
            n=14,
        )
        sweep(
            GLASS,
            "Side window bead." + label,
            smoke,
            sample(62, lambda u: pane(s, mix(COWL, 809, u), 1) + V((0, s * 11, -13))),
            4.2,
        )
        sweep(
            GLASS,
            "Wiper blade." + label,
            piano,
            sample(40, lambda t: crown(s * (0.925 - 0.794 * t), COWL + 47 + 23 * t) + V((-4, 0, 9))),
            5,
        )
        sweep(
            GLASS,
            "Wiper stay." + label,
            smoke,
            [
                crown(0.881 * s, COWL),
                crown(0.82 * s, COWL + 30) + V((-4, 0, 10)),
                crown(s * 0.512, COWL + 57) + V((-6, 0, 13)),
            ],
            4.4,
        )


def headlight(s, label):
    # Nested ovals are projected directly onto the rising front fender.
    def lens_point(u, v, d):
        return hood(s * (0.756 + 0.147 * v + 0.031 * u), 0.239 + 0.157 * u - 0.045 * v) + V(
            (-0.57 * d, s * 0.09 * d, d)
        )

    def pod(name, m, profile, **kw):
        n = res(88)
        patch(
            LAMP,
            name + "." + label,
            m,
            [[lens_point(r * cos(tau * i / n), r * sin(tau * i / n), z) for i in range(n)] for r, z in profile],
            loop=True,
            guide=(-1, 0, 1),
            **kw,
        )

    pod("Lamp seal", seal, [(1, -2), (1, 4), (0.975, 7), (0.932, 7), (0.926, 1)], solid=1)
    pod("Lamp rim", smoke, [(0.967, 3), (0.965, 9), (0.932, 12), (0.918, 6)], solid=1)
    pod("Matrix black bezel", piano, [(0.925, 5), (0.879, 4), (0.693, 3), (0.415, 2), (0.026, 2)], solid=1.5)
    c = lens_point(0, 0, 16)
    axis = V((-0.565, 0.156 * s, 0.797)).normalized()
    turn(
        LAMP,
        "Matrix reflector." + label,
        alloy,
        c,
        axis,
        [(-12, 53), (-3, 62), (8, 61), (11, 56), (10, 49), (-6, 42)],
        res(60),
    )
    disc(LAMP, "Matrix barrel." + label, smoke, c + axis * 2, axis, 48, 13, res(50))
    turn(
        LAMP,
        "Central projector." + label,
        display,
        c,
        axis,
        [(5, 39), (12, 38), (20, 29), (25, 14), (26, 1)],
        res(50),
        capped=True,
    )
    for a in (-1, 1):
        for b in (-1, 1):

            def diode(t):
                return lens_point(0.41 * a, 0.446 * b + 0.267 * (t - 0.5), 17)

            sweep(LAMP, "Segment socket." + label, piano, sample(12, diode), 12.2)
            sweep(
                LAMP,
                f"PDLS four-point | {a} {b}." + label,
                white,
                sample(12, lambda t: diode(t) + axis * 12),
                9.4,
                n=10,
            )
            disc(LAMP, "Matrix cell." + label, alloy, lens_point(0.66 * a, 0.23 * b, 14), axis, 9, 7, 14)
    pod(
        "Optical cover",
        lens,
        [
            (0.949, 9),
            (0.928, 15),
            (0.871, 25),
            (0.751, 35),
            (0.616, 41),
            (0.435, 48),
            (0.19, 51),
            (0.03, 52),
            (0.002, 52),
        ],
        solid=2.1,
        sub=1,
    )


def rear_wing():
    def profile(t, v):
        q = 2 * t - 1
        h = 956 - 12 * q * q + 24 * v * v - 9 * v
        return V((1989 + 256 * (v - 0.5) - 73 * q * q, q * (709 + 30 * sin(pi * v)), h))

    surface(
        AERO,
        "Wing | composite main plane",
        paint,
        res(88),
        res(16),
        profile,
        guide=(0, 0, 1),
        solid=29,
        bevel=4.5,
        sub=1,
        parent=wing,
        role="wing",
    )
    surface(
        AERO,
        "Wing | dark underside",
        carbon,
        res(60),
        7,
        lambda t, v: profile(t, v) - V((0, 0, 27)),
        guide=(0, 0, -1),
        solid=5,
        bevel=2,
        parent=wing,
        role="wing",
    )
    sweep(
        AERO,
        "Wing | trailing edge",
        smoke,
        sample(78, lambda t: profile(t, 1) - V((0, 0, 16))),
        5.7,
        parent=wing,
        role="wing",
    )
    sweep(
        LAMP,
        "Wing brake lamp",
        tail,
        sample(46, lambda t: profile(0.265 + 0.47 * t, 1) + V((4, 0, -13))),
        4.5,
        parent=wing,
        role="wing",
    )
    for s, label in [(-1, "L"), (1, "R")]:
        block(AERO, "Wing pedestal." + label, piano, (1956, s * 424, 876), (162, 86, 77), 19)
        block(
            AERO,
            "Wing actuator." + label,
            smoke,
            (1974, s * 424, 913),
            (97, 45, 71),
            13,
            parent=legs,
            role="leg",
        )
        block(
            AERO, "Wing shoe." + label, carbon, (1977, s * 424, 928), (152, 72, 26), 8, parent=wing, role="wing"
        )

    # Rear engine intake, longitudinal fins and the two centre vanes.
    def cover(u, v):
        return rear((u * 2 - 1) * mix(0.529, 0.657, v), 0.011 + 0.453 * v) + V((0, 0, 4))

    surface(AERO, "Engine cooling well", piano, res(56), res(18), cover, guide=(0, 0, 1), solid=4, bevel=1)
    for i in range(-11, 12):
        u = 0.5 + i / 23
        sweep(
            AERO,
            "Engine cover vane",
            smoke if i else alloy,
            sample(25, lambda t: cover(u, t) + V((0, 0, 5))),
            5.7,
        )
    for j in (-1, 1):
        sweep(
            LAMP,
            "Centre blade." + str(j),
            ruby,
            sample(31, lambda t: cover(0.5 + 0.013 * j, t) + V((0, 0, 6))),
            4.0,
        )
        sweep(BODY, "Deck lid gap." + str(j), seal, sample(38, lambda t: rear(j * 0.695, t)), 2.0)
    sweep(BODY, "Wing aperture", piano, sample(61, lambda t: rear((t * 2 - 1) * 0.76, 0.65)), 5.0)


def fascia():
    def nose(y, z, d=0.0):
        return face(True, y, z, d)

    surround(
        AERO,
        "Centre radiator",
        smoke,
        shadow,
        [(-353, 390), (354, 391), (329, 212), (-328, 212)],
        nose,
        13,
        4,
        0.124,
    )
    for i in range(5):
        sweep(
            AERO, "Centre grille rib", seal, sample(34, lambda t: nose(mix(-289, 289, t), 237 + 30 * i, 8)), 4
        )
    for j in range(-7, 8):
        sweep(AERO, "Radiator screen", piano, sample(10, lambda t: nose(j * 39, 235 + 132 * t, 6)), 2.7)
    disc(AERO, "Range sensor", smoke, nose(0, 294, 15), (-1, 0, 0), 46, 17, 40, bevel=4)
    disc(AERO, "Range lens", piano, nose(0, 294, 25), (-1, 0, 0), 40, 5, 40, bevel=2)

    # An independently moving lip below the two side intakes.
    def spoiler(u, v):
        q = 2 * u - 1
        return nose(q * 804, 195 + 9 * q * q, 12 + 50 * v * (1 - 0.45 * q * q)) - V((0, 0, v * 8))

    surface(
        AERO,
        "PAA | front skirt",
        carbon,
        res(102),
        6,
        spoiler,
        solid=18,
        bevel=3,
        guide=(0, 0, 1),
        parent=lip,
        role="lip",
    )
    sweep(AERO, "Front lip bead", piano, sample(108, lambda t: spoiler(t, 1)), 7, parent=lip, role="lip")
    for s, label in [(-1, "L"), (1, "R")]:
        headlight(s, label)

        def point(y, z, d):
            return nose(s * y, z, d)

        surround(
            AERO,
            "Turbo radiator mouth." + label,
            piano,
            shadow,
            [(359, 452), (701, 483), (800, 459), (825, 223), (442, 213), (395, 239)],
            point,
            17,
            5,
            0.196,
        )
        for k in range(3):
            hinge = shutters[s, k]
            axis = Vector((0.53 * s, 0.848, 0)).normalized()
            rot = Matrix.Rotation(-math.atan(0.625 * s), 3, "Z")
            block(
                AERO,
                "PAA shutter." + label + str(k),
                smoke,
                shutter_center(s, k),
                (11, 331, 48),
                4.3,
                rotation=rot,
                parent=hinge,
                role="shutter",
            )
            sweep(
                AERO,
                "Blade bright edge." + label + str(k),
                piano,
                [shutter_center(s, k) + axis * d + V((-5, 0, 21)) for d in (-164, 164)],
                3.5,
                parent=hinge,
                role="shutter",
            )
        for i, z in enumerate((421, 452)):
            sweep(
                LAMP,
                "Apron strip housing." + label + str(i),
                smoke,
                sample(36, lambda t: point(439 + 307 * t, z + 6 * t, 21)),
                11.0,
            )
            sweep(
                LAMP,
                "Horizontal DRL." + label + str(i),
                white if i else enamel,
                sample(37, lambda t: point(444 + 293 * t, z + 5 * t, 30)),
                5.7,
                signal=0 if i else s,
            )
        sweep(
            BODY,
            "Apron wing joint." + label,
            seal,
            sample(39, lambda t: panel_point(s, mix(F0, -1574, t), 565 + 10 * t)),
            2.0,
        )
    crest(
        BODY,
        "Bonnet crest",
        hood(0, 0.093) + V((-1, 0, 4)),
        V((0, 1, 0)),
        V((0.93, 0, 0.36)),
        V((-0.36, 0, 0.93)),
        31,
    )


def lettering():
    # Separate raised characters keep the full-width lamp surround legible.
    font = {
        "P": [(0, 0), (0, 1), (1, 1), (1, 0.51), (0, 0.51)],
        "O": [(0, 0), (0, 1), (1, 1), (1, 0), (0, 0)],
        "R": [(0, 0), (0, 1), (1, 1), (1, 0.53), (0, 0.53), (0.49, 0.53), (1, 0)],
        "S": [(1, 1), (0, 1), (0, 0.52), (1, 0.52), (1, 0), (0, 0)],
        "C": [(1, 1), (0, 1), (0, 0), (1, 0)],
        "H": [(0, 1), (0, 0), (0, 0.52), (1, 0.52), (1, 1), (1, 0)],
        "E": [(1, 1), (0, 1), (0, 0.5), (0.85, 0.5), (0, 0.5), (0, 0), (1, 0)],
    }
    for i, ch in enumerate("PORSCHE"):
        path = font[ch]

        def glyph(a, b):
            return face(False, (i - 3) * 83 + (a - 0.5) * 47, 698 + b * 19, 15)

        if ch in "HE":
            for a, b in zip(path, path[1:]):
                if (ch == "H" and a == (0, 0)) or (ch == "E" and a == (0.85, 0.5)):
                    continue
                sweep(BODY, "Script " + ch, alloy, [glyph(*a), glyph(*b)], 2.9, n=6)
        else:
            sweep(BODY, "Script " + ch, alloy, [glyph(*p) for p in path], 2.9, n=6)
    word = [
        [(0.42, 1), (0.06, 0), (0.53, 0.07)],
        [(0.02, 0.59), (0.68, 0.59)],
        [(0.83, 0.51), (0.66, 0.05), (0.9, 0.03), (1.25, 0.46), (1.13, 0.03), (1.38, 0.09)],
        [(1.51, 0.02), (1.77, 0.5), (1.69, 0.26), (2.1, 0.56)],
        [(2.49, 1), (2.1, 0.09), (2.29, 0), (2.62, 0.1), (2.68, 0.45), (2.48, 0.52), (2.22, 0.34)],
        [(2.78, 0.14), (3, 0.46), (3.31, 0.49), (3.34, 0.22), (3.16, 0.02), (2.9, 0.01), (2.78, 0.14)],
        [
            (4.86, 0.88),
            (4.45, 1),
            (3.98, 0.79),
            (4.05, 0.58),
            (4.64, 0.32),
            (4.46, 0.07),
            (4.1, 0),
            (3.8, 0.12),
        ],
    ]
    for i, path in enumerate(word):
        sweep(
            BODY,
            "turbo S | " + str(i),
            piano,
            [face(False, (a - 2.41) * 53, 613 + b * 40, 5) for a, b in path],
            4.1,
        )


def outlets(s, label):
    # Elliptical black sport exhaust with polished return, dark cavity and
    # recessed inner tube. Use the local bumper tangent for the outlet plane.
    def ovalring(a, b, d):
        return [
            face(False, s * (613 + a * cos(t)), 331 + b * sin(t), d)
            for t in [tau * i / res(80) for i in range(res(80))]
        ]

    patch(
        AERO,
        "Sports exhaust | oval." + label,
        piano,
        [
            ovalring(a, b, d)
            for a, b, d in [
                (123, 57, 6),
                (126, 59, 37),
                (125, 58, 52),
                (122, 56, 59),
                (108, 47, 59),
                (106, 44, 53),
                (106, 44, 17),
            ]
        ],
        loop=True,
        periodic=True,
        bevel=0.8,
    )
    patch(
        AERO, "Oval lip." + label, smoke, [ovalring(122, 55, 59), ovalring(118, 53, 61)], loop=True, solid=2.8
    )
    patch(
        AERO,
        "Outlet cavity." + label,
        shadow,
        [ovalring(111, 46, 46), ovalring(106, 42, 18)],
        loop=True,
        caps=True,
    )


def tail_panel():
    pt = lambda y, z, d: face(False, y, z, d)
    surface(
        LAMP,
        "Continuous tail panel",
        piano,
        res(158),
        9,
        lambda u, v: pt(1644 * u - 822, 692 + v * 83 + 3 * cos(tau * u), 6),
        guide=(1, 0, 0),
        solid=6,
        sub=1,
    )
    sweep(
        LAMP,
        "Rear light pipe | outer",
        ruby,
        sample(151, lambda t: pt(1636 * t - 818, 751 + 9 * (2 * t - 1) ** 2, 11)),
        14.0,
    )
    sweep(
        LAMP,
        "Full-width LED | core",
        tail,
        sample(148, lambda t: pt(1634 * t - 817, 751 + 9 * (2 * t - 1) ** 2, 24)),
        6.4,
        n=10,
    )
    lettering()
    surround(
        AERO,
        "Rear diffuser",
        carbon,
        shadow,
        [(-798, 229), (-763, 370), (-555, 417), (550, 417), (768, 377), (791, 228), (411, 207), (-456, 207)],
        pt,
        12,
        6,
        0.13,
    )
    for y in (-390, -202, 202, 390):
        surface(
            AERO,
            "Underbody vane",
            carbon,
            9,
            3,
            lambda u, v: pt(y, 205 + 160 * v, mix(-211, 11, u)),
            guide=(0, 1, 0),
            solid=12,
            bevel=2.7,
        )
    for s, label in [(-1, "L"), (1, "R")]:
        sidept = lambda y, z, d: pt(s * y, z, d)
        surround(
            LAMP,
            "Tail lens." + label,
            ruby,
            ruby,
            [(412, 735), (824, 763), (833, 706), (786, 676), (552, 679), (489, 695)],
            sidept,
            8,
            2,
            0.235,
        )
        sweep(
            LAMP,
            "Stop element." + label,
            tail,
            sample(41, lambda t: sidept(522 + t * 279, 699 + 28 * t * t, 17)),
            5.3,
        )
        sweep(
            LAMP,
            "Direction indicator." + label,
            smoke,
            sample(32, lambda t: sidept(536 + t * 247, 687 + 18 * t * t, 14)),
            4.3,
            signal=s,
        )
        surround(
            AERO,
            "Rear arch extractor." + label,
            piano,
            shadow,
            [(577, 530), (809, 532), (834, 396), (601, 398)],
            sidept,
            9,
            3,
            0.136,
        )
        sweep(
            LAMP,
            "Rear reflector." + label,
            ruby,
            sample(34, lambda t: sidept(594 + 202 * t, 503 + 7 * t, 14)),
            9.0,
        )
        outlets(s, label)


def lamps_and_aprons():
    rear_wing()
    fascia()
    tail_panel()
    for front in (True, False):
        plate(front)


def plate(front):
    label = "Front" if front else "Rear"
    sign = -1 if front else 1

    def pos(y, z, d):
        return (N + 18.2 - d if front else T - 18.2 + d, y, (426 if front else 500) + z)

    # Curved bumper to flat number plate plinth.
    block(AERO, label + " | plate plinth", paint, pos(0, 0, -34), (63, 507, 107), 8)
    block(AERO, label + " plate frame", piano, pos(0, 0, 0), (18, 522, 116), 7)
    block(AERO, label + " registration plate", enamel, pos(0, 0, 9), (3, 508, 100), 1.2)
    block(AERO, label + " blue band", blue, pos(-sign * 230, 0, 11), (2, 46, 96), 0.9)
    glyphs = {
        "S": [
            (0.4, 0.85),
            (0.19, 1),
            (-0.22, 1),
            (-0.42, 0.73),
            (-0.42, 0.29),
            (-0.23, 0.06),
            (0.28, -0.05),
            (0.42, -0.29),
            (0.42, -0.7),
            (0.23, -1),
            (-0.21, -1),
            (-0.41, -0.84),
        ],
        "G": [
            (0.4, 0.77),
            (0.22, 1),
            (-0.19, 1),
            (-0.42, 0.69),
            (-0.42, -0.72),
            (-0.2, -1),
            (0.21, -1),
            (0.41, -0.76),
            (0.41, -0.02),
            (0.06, -0.02),
        ],
        "O": [
            (0.42, 0),
            (0.42, 0.69),
            (0.21, 1),
            (-0.21, 1),
            (-0.42, 0.68),
            (-0.42, -0.71),
            (-0.21, -1),
            (0.2, -1),
            (0.42, -0.71),
            (0.42, 0),
        ],
        "1": [(-0.31, 0.63), (0.08, 1), (0.08, -1)],
        "3": [
            (-0.37, 0.83),
            (-0.16, 1),
            (0.19, 1),
            (0.41, 0.76),
            (0.41, 0.3),
            (-0.03, 0.02),
            (0.41, -0.26),
            (0.41, -0.76),
            (0.19, -1),
            (-0.2, -1),
            (-0.4, -0.82),
        ],
        "2": [
            (-0.4, 0.7),
            (-0.21, 1),
            (0.22, 1),
            (0.42, 0.76),
            (0.42, 0.42),
            (-0.42, -0.78),
            (-0.42, -1),
            (0.42, -1),
        ],
    }
    for i, (ch, y) in enumerate(zip("SGO1321", [-168, -78, -26, 33, 88, 143, 198])):
        stroke = glyphs[ch][:-1] if ch == "O" else glyphs[ch]
        sweep(
            AERO,
            label + " plate | " + str(i),
            shadow,
            [pos(sign * (y + a * 40), b * 33, 13) for a, b in stroke],
            5.2,
            n=8,
            repeat=ch == "O",
        )
    for z in (-17, 18):
        disc(AERO, label + " seal", smoke, pos(-sign * 126, z, 11), (sign, 0, 0), 11, 2, 18)


def instrument(name, y, z, r):
    c = V((-397, y, z))
    axis = V((1, 0, 0))
    turn(
        CAB,
        name + " | bezel",
        alloy,
        c,
        axis,
        [(-44, r), (-7, r), (0, r - 2), (0, r - 5), (-4, r - 7), (-33, r - 6)],
        res(64),
    )
    disc(CAB, name + " | face", enamel if r > 70 else seal, c - axis * 9, axis, r - 5, 6, res(56))
    tick = piano if r > 70 else enamel
    # A single dial mesh holds the long and short engraved graduations.
    rows = []
    faces = []
    for i in range(41):
        a = -2.22 + i * 0.111
        b = len(rows)
        for d in (r - (19 if i % 5 == 0 else 13), r - 8):
            for q in (-1, 1):
                rows.append(c + V((-4, d * sin(a) + q * cos(a), d * cos(a) - q * sin(a))))
        faces.append((b, b + 1, b + 3, b + 2))
    mesh(CAB, name + " | scale", tick, rows, faces, guide=axis, solid=0.44)
    sweep(CAB, name + " | pointer", red, [c + V((-2, 7, 4)), c + V((-2, -0.73 * r, -0.42 * r))], 2.22)
    disc(CAB, name + " | pin", smoke, c, axis, 7, 7, 20, bevel=0.8)
    block(CAB, name + " | LCD", display, c + V((-3, 0, -0.485 * r)), (3, 0.65 * r, 0.21 * r), 1.2)


def steering():
    c = V((-198, -355, 876))
    u = V((0, 1, 0))
    v = V((-0.288, 0, 1)).normalized()
    axis = u.cross(v)

    def P(a, b, d=0):
        return c + a * u + b * v + d * axis

    def spoke(a, r, h=0):
        return P(r * sin(a), r * cos(a), h)

    turn(
        CAB,
        "Leather wheel | 360 mm",
        leather,
        c,
        axis,
        [(18 * sin(i * pi / 8), 161 + 19 * cos(i * pi / 8)) for i in range(16)],
        res(96),
        role="steering",
    )
    sweep(
        CAB,
        "Rim inseam",
        thread,
        [spoke(i * tau / 88, 148, 12) for i in range(88)],
        1.48,
        repeat=True,
        role="steering",
    )
    disc(CAB, "Column", seal, P(0, 0, -111), axis, 51, 205, 32, bevel=7)
    for a in (-1.44, 1.44, pi):

        def arm(r, w, z):
            return [spoke(a + q * w / r, r, h + z) for q, h in [(-1, -11), (-1, 6), (1, 6), (1, -11)]]

        patch(
            CAB,
            "Wheel spoke",
            smoke,
            [arm(46, 34, 7), arm(98, 26, 3), arm(158, 16, -5)],
            loop=True,
            caps=True,
            bevel=4,
            role="steering",
        )
        if a != pi:
            sweep(
                CAB,
                "Thumb rocker",
                alloy,
                [spoke(a + 0.142, 113, 14), spoke(a - 0.139, 113, 14)],
                7,
                role="steering",
            )
            sweep(CAB, "Column stalk", piano, [P(0, 0, -89), spoke(a, 208, -69)], 9)
    turn(
        CAB,
        "Airbag",
        leather,
        c,
        axis,
        [(-26, 61), (-2, 78), (24, 76), (34, 70), (40, 55), (42, 22)],
        res(60),
        capped=True,
        role="steering",
    )
    crest(CAB, "Wheel shield", P(0, 0, 43), u, v, axis, 21, role="steering")

    for sign in (-1, 1):
        sweep(
            CAB,
            "Shift paddle",
            smoke,
            [P(64 * sign, -60, -42), P(99 * sign, -37, -44), P(103 * sign, 38, -42), P(85 * sign, 86, -35)],
            15,
            role="steering",
        )
        for i in range(3):
            disc(CAB, "Wheel key", seal, P(92 * sign, 4 + i * 11, 15), axis, 4.6, 5, 16, role="steering")
    pos = P(85, -78, 8)
    sweep(CAB, "Mode mount", smoke, [P(62, -26, -8), pos], 14, role="steering")
    disc(CAB, "Drive mode ring", alloy, pos, axis, 27, 26, 32, bevel=2, role="steering")
    disc(CAB, "Sport Response", piano, pos + axis * 12, axis, 21, 11, 32, bevel=2, role="steering")
    sweep(
        CAB, "Mode marker", enamel, [pos + axis * 18 + v * 13, pos + axis * 18 + v * 21], 1.7, role="steering"
    )


def seats(s, label):
    y = 355 * s
    oval(CAB, "Adaptive Sport Plus cushion." + label, hide, (196, y, 369), (288, 246, 99), res(48), res(20))
    profile = [
        (339, 382, 164, 48),
        (362, 388, 212, 55),
        (440, 404, 237, 70),
        (547, 420, 222, 71),
        (698, 451, 208, 67),
        (801, 468, 217, 73),
        (859, 478, 233, 70),
        (918, 490, 191, 73),
        (954, 497, 143, 72),
        (988, 506, 128, 75),
        (1091, 520, 126, 84),
        (1149, 520, 110, 70),
        (1160, 520, 61, 38),
    ]

    def section(row, t):
        z, x, w, d = row
        return V((x - d * cos(t) - 0.104 * w * sin(t) ** 2, y + w * sin(t), z))

    n = res(44)
    patch(
        CAB,
        "Adaptive backrest." + label,
        hide,
        [[section(r, i * tau / n) for i in range(n)] for r in profile],
        loop=True,
        caps=True,
        sub=2,
    )
    for k in (-1, 1):

        def bolster(row, t):
            z, x, w, d = row
            r = gauss(z, 640, 241)
            return V((x - d * 0.65 - (21 + 69 * r) * cos(t), y + k * (w * 0.808 + (17 + 36 * r) * sin(t)), z))

        patch(
            CAB,
            "Support bolster." + label,
            hide,
            [[bolster(r, i * tau / n) for i in range(n)] for r in profile[2:9]],
            loop=True,
            caps=True,
            sub=2,
        )
        oval(CAB, "Thigh bolster." + label, hide, (184, y + 184 * k, 418), (247, 55, 78), res(36), res(18))
        sweep(CAB, "Backrest welt." + label, thread, [bolster(r, -0.25) for r in profile[2:9]], 1.52)
        sweep(CAB, "Headrest welt." + label, leather, [section(r, k * 0.841) for r in profile[8:]], 2.26)
    for r in profile[3:8]:
        sweep(CAB, "Pleated centre." + label, leather, sample(24, lambda t: section(r, t * 1.25 - 0.625)), 2.2)
    oval(CAB, "Rear bucket." + label, hide, (837, y, 354), (204, 186, 72), res(32), res(16))
    block(
        CAB,
        "Folding backrest." + label,
        hide,
        (1043, y, 623),
        (127, 331, 507),
        49,
        Matrix.Rotation(0.16, 3, "Y"),
    )
    oval(CAB, "Rear restraint." + label, leather, (1084, y, 871), (86, 153, 63))
    sweep(
        CAB,
        "Rear belt." + label,
        seal,
        [(1052, y + 143 * s, 872), (954, y - 119 * s, 496), (920, y - 123 * s, 421)],
        15,
    )


def cabin():
    block(CAB, "Carpet", leather, (227, 0, 253), (1850, 1295, 70), 25)
    block(CAB, "Rear bulkhead", leather, (1151, 0, 560), (117, 1260, 595), 33)
    block(CAB, "Parcel shelf", leather, (1291, 0, 883), (374, 1150, 112), 44)
    profile = [
        (-727, 454),
        (-775, 542),
        (-758, 797),
        (-658, 842),
        (-543, 852),
        (-453, 841),
        (-434, 828),
        (-430, 758),
        (-466, 681),
        (-458, 563),
        (-514, 480),
    ]
    rows = []
    for t in sample(res(48), lambda t: 2 * t - 1):
        rows.append([(x - 23 * t * t + 11 * cos(t * pi), 710 * t, z - 13 * t * t) for x, z in profile])
    patch(CAB, "992 | Dashboard top pad", leather, rows, loop=True, caps=True, sub=2)
    sweep(
        CAB,
        "Hand stitched top",
        thread,
        sample(58, lambda t: (-504 - 38 * (2 * t - 1) ** 2, 1370 * t - 685, 850 - 14 * (2 * t - 1) ** 2)),
        2,
    )
    oval(CAB, "Instrument hood", leather, (-541, -355, 846), (126, 298, 121), res(54), res(32))
    block(CAB, "Swept black instrument strip", piano, (-438, -5, 813), (57, 1274, 123), 23)
    for side in [-1, 1]:
        instrument("Speed" if side < 0 else "Gear", -355 + side * 130, 875, 52)
        instrument("Boost" if side < 0 else "Fuel", -355 + side * 230, 866, 45)
    instrument("Tachometer", -355, 885, 76)
    block(CAB, "PCM glass", piano, (-390, 77, 798), (39, 282, 132), 13)
    block(CAB, "10.9 inch touchscreen", display, (-369, 77, 798), (5, 253, 111), 2)
    for i in range(5):
        block(CAB, "Toggle switch", alloy, (-387, 12 + 33 * i, 713), (42, 26, 11), 3)
    for y in [-66, 220]:
        disc(CAB, "PCM rotary dial", smoke, (-380, y, 714), (1, 0, 0), 14, 44, 28, bevel=1.6)
    sweep(
        CAB,
        "Dashboard blade",
        alloy,
        [(-412, -662, 689), (-400, -359, 693), (-390, 11, 697), (-398, 332, 693), (-431, 661, 688)],
        5,
    )
    for y in [-617, -91, 91, 617]:
        x = -392 - 37 * (y / 617) ** 2
        z = 646 + 104 * (y / 617) ** 2
        block(CAB, "Air outlet", shadow, (x, y, z), (46, 149, 64), 14)
        for j in [-1, 0, 1]:
            block(CAB, "Vent vane", smoke, (x + 21, y, z + 14 * j), (17, 134, 6), 2)
        block(CAB, "Vent thumb tab", alloy, (x + 29, y, z), (9, 35, 8), 3)
    oval(CAB, "Sport Chrono pod", leather, (-488, 0, 872), (86, 72, 62))
    instrument("Sport Chrono", 0, 888, 39)
    for s, label in [(-1, "L"), (1, "R")]:
        seats(s, label)

        def door(t, v):
            x = mix(-636, 1086, t)
            return (x, s * (waist(x) - 22 - 14 * sin(3 * pi * v)), mix(270, belt(x) - 5, v))

        surface(
            CAB,
            "Door card." + label,
            leather,
            res(42),
            res(22),
            door,
            guide=(0, -s, 0),
            solid=28,
            bevel=4,
            sub=1,
        )
        oval(CAB, "Armrest." + label, hide, (29, s * 646, 578), (363, 68, 57), res(40), res(18))
        sweep(
            CAB,
            "Door pull." + label,
            alloy,
            [(-245, s * 629, 709), (-138, s * 593, 637), (-98, s * 592, 602), (85, s * 607, 586)],
            14,
        )
        sweep(
            CAB,
            "Inlay." + label,
            smoke,
            [(-391, s * 661, 794), (-125, s * 635, 776), (119, s * 640, 774), (355, s * 671, 780)],
            11,
        )
        disc(CAB, "Speaker." + label, seal, (-383, s * 659, 474), (0, s, 0), 94, 28, res(48), bevel=6)
        for radius in (52, 65, 80):
            turn(
                CAB,
                "Speaker ring." + label,
                smoke,
                (-383, s * 640, 474),
                (0, s, 0),
                [(0, radius), (1, radius + 1), (4, radius + 1), (3, radius)],
                res(48),
            )
    block(CAB, "Centre tunnel", leather, (59, 0, 411), (1061, 211, 260), 41)
    block(CAB, "Console lid", hide, (359, 0, 552), (339, 200, 82), 31)
    block(CAB, "PDK panel", piano, (-122, 0, 530), (436, 192, 51), 20)
    for s in (-1, 1):
        sweep(
            CAB,
            "Console blade",
            alloy,
            [(-386, s * 114, 603), (-260, s * 102, 558), (-113, s * 100, 552), (118, s * 91, 549)],
            7,
        )
        for j in range(6):
            block(CAB, "Console key", smoke, (-273 + 35 * j, s * 61, 557), (27, 28, 8), 2.5)
    block(CAB, "Selector recess", seal, (-116, 0, 558), (135, 52, 14), 6)
    block(CAB, "PDK selector", alloy, (-116, 0, 585), (24, 38, 68), 9, Matrix.Rotation(-0.22, 3, "Y"))
    block(CAB, "Shaver grip", leather, (-121, 0, 612), (57, 47, 24), 11)
    turn(
        CAB,
        "Cup holder",
        alloy,
        (111, 0, 540),
        (0, 0, 1),
        [(-11, 44), (11, 44), (12, 41), (10, 39), (-11, 39)],
        res(48),
    )
    disc(CAB, "Cup insert", seal, (111, 0, 545), (0, 0, 1), 38, 4)
    steering()


def drilled_disc(parent, tag, center, s, front):
    """Periodic radial cells with through-bores and a quad bridge down each hole."""
    outer = 210.0 if front else 195.0
    inner = outer - 82
    count = 14 if LIGHT else 26
    lanes = 2 if LIGHT else 4
    thick = 40 if front else 32
    faces, vs = [], []
    cache = {}

    def vertex(p):
        key = tuple(round(x, 5) for x in p)
        if key not in cache:
            cache[key] = len(vs)
            vs.append(p)
        return cache[key]

    def pt(a, r, z):
        return center + V((r * sin(a), s * z, r * cos(a)))

    for i in range(count):
        for j in range(lanes):
            phase = 0.265

            def polar(u, v):
                return tau * (i + u + phase * (j + v)) / count, mix(inner, outer, (j + v) / lanes)

            mid, r = polar(0.5, 0.5)
            grid = [(0, 0), (0.5, 0), (1, 0), (1, 0.5), (1, 1), (0.5, 1), (0, 1), (0, 0.5)]
            outside = []
            holes = []
            for h in [0, -thick]:
                a = [vertex(pt(*polar(u, v), h)) for u, v in grid]
                b = [
                    vertex(
                        pt(
                            mid + cos(tau * k / 8 - 3 * pi / 4) * 3.1 / r,
                            r + sin(tau * k / 8 - 3 * pi / 4) * 3.1,
                            h,
                        )
                    )
                    for k in range(8)
                ]
                outside.append(a)
                holes.append(b)
                for k in range(8):
                    faces.append((a[k - 1], a[k], b[k], b[k - 1]))
            for k in range(8):
                p = (k + 1) % 8
                faces.append((holes[0][k], holes[0][p], holes[1][p], holes[1][k]))
                if (j == 0 and k in (0, 1)) or (j == lanes - 1 and k in (4, 5)):
                    faces.append((outside[0][k], outside[0][p], outside[1][p], outside[1][k]))
    return mesh(
        WH,
        "PCCB | drilled ceramic." + tag,
        steel,
        vs,
        faces,
        closed=True,
        bevel=0 if LIGHT else 0.42,
        parent=parent,
    )


def wheel(j, s):
    front = j == 0
    tag = ("F" if front else "R") + ("L" if s < 0 else "R")
    W = RIM_WIDTH[j] / 2
    B, R = TYRE[j] / 2, RAD[j]
    axle = V((AXLE[j], s * TRACK[j] / 2, R))
    side = V((0, s, 0))
    parent = pivot("Wheel." + tag, WH, axle)
    parent.parent = root
    parent["axle_id"] = j
    parent["lateral"] = s
    parent["tyre_radius_m"] = R * 0.001
    parent["rim_bead_diameter_mm"] = RIM[j]
    parent["section_mm"] = TYRE[j]
    parent["bead_width_mm"] = 2 * W
    reso = 72 if LIGHT else 160
    profile = [
        (-W, RIM[j] / 2),
        (-W - 2, R - 77),
        (-B + 2, R - 65),
        (-B, R - 51),
        (-B + 2, R - 35),
        (-B + 8, R - 13),
        (-B + 16, R - 5),
        (-B + 29, R - 1),
    ]
    bands = []
    for pos in [-0.61 * B, -0.19 * B, 0.19 * B, 0.61 * B]:
        a = len(profile)
        profile.extend(
            [
                (pos - 6.1, R),
                (pos - 4.4, R - 1),
                (pos - 3.5, R - 7.4),
                (pos + 3.5, R - 7.4),
                (pos + 4.4, R - 1),
                (pos + 6.1, R),
            ]
        )
        bands.extend([a + 1, a + 2, a + 3])
    profile.extend([(-x, r) for x, r in reversed(profile[:8])])
    turn(
        WH,
        "Tyre | " + str(TYRE[j]) + ("/35 ZR20." if front else "/30 ZR21.") + tag,
        [rubber, tread],
        axle,
        side,
        profile,
        reso,
        parent=parent,
        bands=[int(i in bands) for i in range(len(profile))],
    )
    for h, rad in [(B - 1, R - 58), (B, R - 51), (B - 2, R - 36)]:
        turn(
            WH,
            "Sidewall moulding." + tag,
            rubber,
            axle,
            side,
            [(h - 3, rad - 2), (h, rad - 1), (h + 0.8, rad), (h, rad + 1), (h - 3, rad + 2)],
            reso,
            parent=parent,
        )
    if not LIGHT:
        # Zigzag lateral sipes along each outer shoulder.
        vs = []
        fs = []
        for q in (-1, 1):
            for i in range(84):
                a = i * tau / 84
                b = len(vs)
                for u in range(6):
                    t = u / 5
                    for o in [-1, 1]:
                        angle = a + q * 0.038 * t + o * 0.003
                        radius = R - 0.026 - 3.6 * t**6
                        vs.append(
                            axle
                            + V(
                                (sin(angle) * radius, q * (0.68 * B + t * (0.32 * B - 18)), cos(angle) * radius)
                            )
                        )
                    if u:
                        fs.append((b + 2 * u - 2, b + 2 * u - 1, b + 2 * u + 1, b + 2 * u)[::q])
        mesh(WH, "Shoulder sipes." + tag, tread, vs, fs, parent=parent, solid=0.03)
    # Profile relative to the staggered bead seat, Flange to barrel.
    ring = [
        (h, RIM[j] / 2 + dr)
        for h, dr in [
            (-W - 6, 11),
            (-W, 11),
            (-W, 0),
            (W, 0),
            (W + 4, 11),
            (W + 8, 10),
            (W + 9, 5),
            (W + 8, -2),
            (W + 1, -6),
            (W - 7, -9),
            (-W, -11),
            (-W - 6, -7),
        ]
    ]
    turn(
        WH,
        "Forged | machined bead and barrel." + tag,
        [rim, alloy],
        axle,
        side,
        ring,
        reso,
        parent=parent,
        bands=[0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0],
        bevel=1.0,
    )

    def rpoint(r, t, h):
        return axle + V((sin(t) * r, s * h, cos(t) * r))

    bead = RIM[j] / 2
    # Turbo S Exclusive Design: five matched, machined twin arms. The
    # sculpted pockets taper into a single central locking collar.
    for i in range(5):
        theta = tau * i / 5
        for k in (-1, 1):
            rows = []
            stations = [
                (42, 10, 14, -22),
                (56, 15, 16, -20),
                (75, 21, 14, -15),
                (95, 24, 12, -8),
                (134, 28, 11, -1),
                (179, 32, 11, 6),
                (bead - 35, 35, 13, 8),
                (bead - 16, 39, 14, 7),
                (bead - 5, 42, 16, 5),
                (bead, 43, 16, 4),
            ]
            for radius, spacing, w, h in stations:
                rows.append(
                    [
                        rpoint(radius, theta + (k * spacing + u * w) / radius, W + h + z)
                        for u, z in [
                            (-1, -26),
                            (-1, -4),
                            (-0.94, -0.4),
                            (-0.68, 0),
                            (-0.52, -2),
                            (0.52, -2),
                            (0.68, 0),
                            (0.94, -0.4),
                            (1, -4),
                            (1, -26),
                        ]
                    ]
                )
            ob = patch(
                WH,
                f"Exclusive Design | spoke {i + 1} rail {k:+d}." + tag,
                [rim, alloy],
                rows,
                loop=True,
                caps=True,
                bevel=0.9,
                sub=1,
                parent=parent,
            )
            for p in range(len(rows) - 1):
                for b in (1, 2, 3, 5, 6, 7):
                    ob.data.polygons[10 * p + b].material_index = 1
        sweep(
            WH,
            "Spoke bridge." + tag,
            alloy,
            [rpoint(70, theta + q, W - 18) for q in (-0.26, 0, 0.26)],
            3.1,
            parent=parent,
        )
    disc(WH, "Hub bell." + tag, rim, axle + side * (W - 38), side, 65, 38, res(56), parent=parent, bevel=4)
    turn(
        WH,
        "Center lock | flange." + tag,
        piano,
        axle,
        side,
        [(W - 24, 52), (W - 14, 51), (W - 9, 46), (W - 9, 39), (W - 17, 38)],
        res(60),
        parent=parent,
        bevel=1,
    )
    # Scalloped central lock nut with no five bolt pattern.
    rows = []
    for h, r in [(-15, 44), (-12, 46), (-1, 46), (2, 43)]:
        rows.append([rpoint(r - (i % 2) * 3, i * tau / 32, W + h) for i in range(32)])
    patch(WH, "Center lock | splined nut." + tag, smoke, rows, loop=True, caps=True, parent=parent, bevel=0.64)
    disc(
        WH,
        "Center lock | black cap." + tag,
        piano,
        axle + side * (W + 2),
        side,
        33,
        5,
        res(44),
        parent=parent,
        bevel=1,
    )
    crest(WH, "Crest." + tag, axle + side * (W + 5), V((s, 0, 0)), V((0, 0, 1)), side, 19, parent=parent)
    disc(WH, "Valve." + tag, seal, rpoint(bead - 14, 0.526, W + 3), side, 4.6, 15, 10, parent=parent)
    rotor = axle + side * (W - 82)
    drilled_disc(parent, tag, rotor, s, front)
    disc(
        WH,
        "PCCB | rotor hat." + tag,
        smoke,
        rotor,
        side,
        133 if front else 119,
        28,
        res(72),
        parent=parent,
        bevel=3,
    )
    if not LIGHT:
        for i in range(14):
            disc(
                WH,
                "PCCB | rotor pin." + tag,
                alloy,
                rpoint(118 if front else 104, tau * i / 14, W - 68),
                side,
                4.6,
                6,
                12,
                parent=parent,
            )
    f = 1 if front else -1
    r = 175 if front else 164
    for face_sign in (-1, 1):

        def pad(t, u, v):
            return rotor + V((f * (r + u) * cos(t), s * (face_sign * 43 + v - 16), (r + u) * sin(t)))

        shape = [(-34, -13), (-31, -18), (36, -18), (43, -9), (43, 10), (35, 18), (-34, 18)]
        rows = [
            [pad((2 * a - 1) * (0.684 if front else 0.516), u, v) for u, v in shape]
            for a in sample(20, lambda t: t)
        ]
        patch(
            WH,
            "PCCB | monobloc." + tag,
            yellow,
            rows,
            loop=True,
            caps=True,
            bevel=3.2,
            parent=parent,
            role="caliper",
        )
        for m in (-2, -1, 0, 1, 2) if front else (-1, 1):
            disc(
                WH,
                "PCCB | piston housing." + tag,
                yellow,
                pad(0.235 * m, -14, face_sign * 15),
                side,
                19 if front else 27,
                12,
                24,
                bevel=2,
                parent=parent,
                role="caliper",
            )
    for m in (-1, 1):
        block(
            WH,
            "PCCB bridge." + tag,
            yellow,
            rotor + V((f * (r + 43), -s * 16, 46 * m)),
            (26, 103, 56),
            9,
            parent=parent,
            role="caliper",
        )
        block(
            WH,
            "Pad spring." + tag,
            alloy,
            rotor + V((f * r, s * 47, 24 * m)),
            (61, 4, 4),
            1,
            parent=parent,
            role="caliper",
        )
    return parent


def inspect(wheels):
    """Check the delivered surface, not just its control cage or nominal dimensions."""
    C.view_layer.update()
    deps = C.evaluated_depsgraph_get()
    bounds = {}

    def include(label, lo, hi):
        a, b = bounds.setdefault(label, ([float("inf")] * 3, [float("-inf")] * 3))
        for i in range(3):
            a[i] = min(a[i], lo[i])
            b[i] = max(b[i], hi[i])

    evaluated_faces = 0
    counts = {"quads": 0, "triangles": 0, "ngons": 0, "vertices": 0, "parts": len(objects)}
    for o in objects:
        counts["vertices"] += len(o.data.vertices)
        for f in o.data.polygons:
            counts[{3: "triangles", 4: "quads"}.get(len(f.vertices), "ngons")] += 1
        obj = o.evaluated_get(deps)
        p = obj.to_mesh()
        evaluated_faces += len(p.polygons)
        v = [(obj.matrix_world @ a.co) * 1000 for a in p.vertices]
        if not v or not all(math.isfinite(k) for a in v for k in a):
            raise RuntimeError("Invalid evaluated geometry in " + o.name)
        lo = [min(a) for a in zip(*v)]
        hi = [max(a) for a in zip(*v)]
        obj.to_mesh_clear()
        include("assembly", lo, hi)
        if o.parent == shell:
            include("sprung", lo, hi)
        if o.parent == shell and "mirror" not in o.name.lower():
            include("body", lo, hi)
        if o.name.startswith("Tyre |"):
            key = "Wheel." + "FR"[o.parent["axle_id"]] + ("L" if o.parent["lateral"] < 0 else "R")
            include(key, lo, hi)

    def extent(label, i):
        a, b = bounds[label]
        return b[i] - a[i]

    def center(label, i):
        a, b = bounds[label]
        return (b[i] + a[i]) / 2

    measured = {
        "length": extent("assembly", 0),
        "width": extent("body", 1),
        "width_with_mirrors": extent("assembly", 1),
        "height": extent("assembly", 2),
        "clearance": bounds["sprung"][0][2],
        "wheelbase": center("Wheel.RL", 0) - center("Wheel.FL", 0),
    }
    expected = {
        "length": LENGTH,
        "width": WIDTH,
        "width_with_mirrors": 2024,
        "height": HEIGHT,
        "clearance": CLEARANCE,
        "wheelbase": WB,
    }
    for j, tag in enumerate("FR"):
        key = "Wheel." + tag
        measured[tag + "_track"] = center(key + "R", 1) - center(key + "L", 1)
        expected[tag + "_track"] = TRACK[j]
        for i in ("L", "R"):
            for label, col, val in [("diameter", 2, 2 * RAD[j]), ("section", 1, TYRE[j])]:
                entry = tag + i + "_" + label
                measured[entry] = extent(key + i, col)
                expected[entry] = round(val, 3)
    counts["quad_percent"] = round(
        100 * counts["quads"] / (counts["triangles"] + counts["quads"] + counts["ngons"]), 3
    )
    report = {
        "model": root.name,
        "variant": "game" if LIGHT else "full",
        "reference": "CarExpert 2024 dimensions, Porsche 992.1 Turbo S technical description via Stuttcars",
        "source_cage": counts,
        "evaluated_faces": evaluated_faces,
        "mesh_objects_per_collection": {g.name: sum(o.type == "MESH" for o in g.objects) for g in groups},
        "nominal_mm": expected,
        "evaluated_mm": {k: round(v, 3) for k, v in measured.items()},
        "limits": "Reconstructed contours, overhang split and actuator travel. Skin width excludes tyre bulge. Tyres use nominal uncompressed diameters.",
    }
    report["paint"] = paint.name
    BASE.with_suffix(".json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report), flush=True)
    if counts["ngons"] or counts["quad_percent"] < 85:
        raise RuntimeError("Topology gate failed")
    errors = {
        k: round(measured[k] - target, 3) for k, target in expected.items() if abs(measured[k] - target) > 0.6
    }
    if any(abs(bounds["Wheel." + wheel_id][0][2]) > 0.1 for wheel_id in ("FL", "FR", "RL", "RR")):
        raise RuntimeError("Tyres must touch Z=0")
    if errors:
        raise RuntimeError("Dimensions outside 0.6 mm tolerance: " + str(errors))
    if len(wheels) != 4 or any(not g.objects for g in groups):
        raise RuntimeError("Incomplete assemblies")


def run():
    install_controls()
    bodywork()
    greenhouse()
    lamps_and_aprons()
    cabin()
    wheels = [wheel(j, s) for s in [-1, 1] for j in [0, 1]]
    inspect(wheels)
    for o in scene.objects:
        o.select_set(True)
    C.view_layer.objects.active = root
    if OPT.save_blend:
        D.libraries.write(str(BASE.with_suffix(".blend")), {scene}, fake_user=True, compress=True)
    result = bpy.ops.export_scene.gltf(
        filepath=str(BASE.with_suffix(".glb")),
        export_format="GLB",
        use_selection=True,
        use_active_scene=True,
        export_yup=True,
        export_apply=True,
        export_extras=True,
        export_materials="EXPORT",
        export_normals=True,
        export_animations=False,
    )
    if "FINISHED" not in result:
        raise RuntimeError("glTF export did not finish.")
    result = bpy.ops.export_scene.fbx(
        filepath=str(BASE.with_suffix(".fbx")),
        use_selection=True,
        object_types={"MESH", "EMPTY"},
        use_mesh_modifiers=True,
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_UNITS",
        axis_forward="-Z",
        axis_up="Y",
        mesh_smooth_type="FACE",
        use_custom_props=True,
        bake_anim=False,
    )
    if "FINISHED" not in result:
        raise RuntimeError("FBX export did not finish.")
    print("Exported", BASE, flush=True)


if __name__ == "__main__":
    run()
