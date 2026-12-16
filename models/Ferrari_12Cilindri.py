"""Alpine Drive | 2025 Ferrari 12Cilindri coupé (F167), Blender 4.3.

Run from the output directory:
blender -b --factory-startup --python-exit-code 1 --python Ferrari_12Cilindri.py
Optional after -- : --out DIR --save-blend --game --paint white
The default writes Ferrari-12Cilindri-2025.glb, .fbx and .json in the cwd.
The native scene includes the driver rig. Exports use the static, unladen pose.
Use a fresh file for canonical collection names. Other scenes are preserved.

Units: input in mm, scene in m. +X aft, +Y right, +Z up, origin between
axles on the ground. Measurements: Ferrari 12Cilindri, Technical specifications
and Aerodynamics, https://www.ferrari.com/en-EN/auto/ferrari-12cilindri
Width excluding mirrors: https://www.automobiledimension.com/model/ferrari/12cilindri
Overhang split, floor height, surface sections and suspension response are
artist estimates. This visual reconstruction is unsuitable for part fitment.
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
    ap.add_argument("--paint", choices=("red", "white"), default="red")
    ap.add_argument("--game", action="store_true", help="Use the lower tessellation for Alpine Drive")
    return ap.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])


OPT = options()
LIGHT = OPT.game
BASE = OPT.out.resolve() / "Ferrari-12Cilindri-2025"
BASE.parent.mkdir(parents=True, exist_ok=True)
WB, LENGTH, WIDTH, HEIGHT, CLEARANCE = 2700, 4733, 1980, 1292, 110
OVERHANG = (1030, 1003)
TRACK = (1686, 1645)
TYRE = (275, 315)
RIM = 21 * 25.4
RIM_WIDTH = (10 * 25.4, 11.5 * 25.4)
RAD = tuple(RIM / 2 + w * 0.35 for w in TYRE)
AXLE = (-WB / 2, WB / 2)
N, T = AXLE[0] - OVERHANG[0], AXLE[1] + OVERHANG[1]
assert T - N == LENGTH
SCALE = 0.001
V = Vector
D = bpy.data
C = bpy.context
if C.mode != "OBJECT":
    raise RuntimeError("Return to Object Mode before building the 12Cilindri.")
scene = D.scenes.new("12Cilindri | F167")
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


root = pivot("Ferrari 12Cilindri | 2025 | Controls", BODY, (0, 0, 0))
root["wheelbase_mm"] = WB
root["source"] = "Ferrari · 12Cilindri · Technical specifications"
root["variant"] = "Coupé · 21-inch forged · adaptive dampers · active flaps"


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


paint = material("12Cilindri | Rosso corsa metallic", "ad0a1b", 0.534, 0.195, 1)
if OPT.paint == "white":
    paint = material("12Cilindri | Bianco Artico", "dadddf", 0.315, 0.208, 1)
piano = material("12Cilindri | piano black", "0d0e13", 0.29, 0.176, 0.85)
shadow = material("Intake shadow", "08090d", 0.02, 0.56)
seal = material("EPDM joint", "101317", 0.03, 0.63)
alloy = material("Brushed aluminium", "c0c6ce", 0.89, 0.26, 0.22)
smoke = material("Smoked chrome", "424955", 0.83, 0.24, 0.45)
carbon = material("Carbon twill", "20232b", 0.43, 0.34, 0.75)
glass = material("12Cilindri | smoked glass", "637583", 0.05, 0.048, 0.6, transparent=0.79)
backglass = material("Delta | smoked glass", "3a4651", 0.09, 0.052, 0.55, transparent=0.64)
lens = material("Polycarbonate optics", "cadbee", 0.04, 0.061, 0.7, transparent=0.91)
ruby = material("Ruby outer lens", "790312", 0.24, 0.165, 0.85)
tail = material("12Cilindri | red rear blades", "ff1023", 0.08, 0.19, 0.2, 2.05)
white = material("Matrix beam DRL", "e1f5ff", 0.02, 0.16, 0.5, 3.9)
gold = material("Giallo Modena", "ffc000", 0.19, 0.24, 0.38)
red = material("Monobloc red", "d51022", 0.26, 0.292, 0.7)
blue = material("Euro blue", "0966c3", 0.22, 0.25, 0.55)
enamel = material("Porcelain", "f4f6fa", 0.13, 0.235, 0.53)
rubber = material("Tire rubber", "17191c", 0, 0.71)
tread = material("Tyre channels", "090b0d", 0, 0.91)
rim = material("Forged anthracite", "292d34", 0.8, 0.204, 0.36)
steel = material("Carbon ceramic ring", "797c81", 0.84, 0.442)
leather = material("Anthracite grain", "191b24", 0.02, 0.57)
hide = material("Blu Sterling leather", "29354a", 0.02, 0.55)
thread = material("Contrast seam", "bc3036", 0.03, 0.48)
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
    ob.parent = parent if parent else sprung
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


# A neutral parent for every panel that travels with the chassis.
sprung = pivot("Sprung chassis", BODY, (0, 0, 0))
sprung.parent = root
controls = {
    "mode": (0, 0, 2, "0 Comfort, 1 Sport, 2 Sport Plus"),
    "speed_kmh": (0.0, 0.0, 350.0, "Speed in km/h"),
    "long_g": (0.0, -1.4, 1.2, "Negative under braking"),
    "lateral_g": (0.0, -1.35, 1.35, "Signed cornering load"),
    "flap_override": (-1.0, -1.0, 1.0, "Negative is automatic, 0 flush, 1 raised"),
}
for code in ("FL", "FR", "RL", "RR"):
    controls["road_" + code] = (0.0, -24.0, 24.0, "Contact height change in mm")


def drive(ob, path, idx, expression, names):
    """Simple Blender drivers survive reopening with Python auto-run disabled."""
    d = ob.driver_add(path, idx).driver
    d.type = "SCRIPTED"
    for alias, key in names.items():
        var = d.variables.new()
        var.name = alias
        var.type = "SINGLE_PROP"
        var.targets[0].id = root
        var.targets[0].data_path = '["' + key + '"]'
    d.expression = expression


inputs = dict(m="mode", a="long_g", g="lateral_g", fl="road_FL", fr="road_FR", rl="road_RL", rr="road_RR")
# Kinematic preview at a specified load. The game integrates the damped
# equations in time. Body displacement and angles here are in m and rad.
bob = "((fl+fr+rl+rr)*0.00025)"
pitch = "((0.018*a+(fl+fr-rl-rr)*0.00011)*(1-0.20*m))"
roll = "((-0.026*g+(fr+rr-fl-rl)*0.00019)*(1-0.20*m))"


def install_controls():
    for key, (v, lo, hi, desc) in controls.items():
        root[key] = v
        root.id_properties_ui(key).update(min=lo, max=hi, default=v, description=desc)
    for path, axis, expr in [("location", 2, bob), ("rotation_euler", 1, pitch), ("rotation_euler", 0, roll)]:
        drive(sprung, path, axis, expr, inputs)


def active_hinge(s, label):
    axis = pivot("High downforce flap." + label, AERO, (1820, 637 * s, 997))
    axis.parent = sprung
    # The operating speed interval is published. Gain, onset and angle are
    # visual approximations. A manual override allows the pose to be inspected.
    drive(
        axis,
        "rotation_euler",
        1,
        "-0.20944*(o if o>=0 else (min(1,max(0,(-a-0.20)*1.75,(abs(g)-0.30)*1.70)) if 60<v<300 else 0))",
        dict(o="flap_override", a="long_g", g="lateral_g", v="speed_kmh"),
    )
    axis["part"] = "aero_hinge"
    return axis


def suspension(j, s, axle, hub, tag):
    """Separate unsprung wheel, lower sleeve, telescoping rod and helical spring."""
    drive(hub, "location", 2, f"{RAD[j] * SCALE:.7f}+b*.001", {"b": "road_" + tag})
    if LIGHT:
        return
    x, y, z = AXLE[j], s * 510, 300.0
    at = V((x, y, z))
    up = V((0, 0, 1))
    stroke = 362.0

    def fixed(name, mat, d, r, h, parent):
        return disc(
            WH, name + "." + tag, mat, at + up * d, up, r, h, 40, bevel=1.8, parent=parent, role="suspension"
        )

    fixed("Controlled damper | sleeve", smoke, 79, 26, 175, hub)
    fixed("Lower perch", alloy, 7, 63, 11, hub)
    fixed("Top mount", rubber, stroke + 13, 64, 34, sprung)
    fixed("Upper perch", alloy, stroke, 61, 10, sprung)
    fixed("Damper shaft", alloy, stroke - 132, 13, 260, sprung)
    fixed("Bump stop", rubber, stroke - 30, 25, 46, sprung)
    block(WH, "Damper valve." + tag, piano, (x + 26, y, 420), (37, 35, 59), 5, parent=hub, role="suspension")
    for d in (-1, 1):
        sweep(
            WH,
            "Control link." + tag,
            alloy,
            [(x + 187 * d, s * 379, 305), (x + 114 * d, s * 515, 287), (x, s * 706, 284)],
            14,
            parent=hub,
            role="suspension",
        )
    # The spring origin is at the lower perch so only the upper end moves.
    coil = sweep(
        WH,
        "Adaptive spring." + tag,
        red,
        sample(182, lambda t: at + V((48 * cos(13 * pi * t), 48 * sin(13 * pi * t), stroke * t))),
        7.0,
        n=10,
        parent=hub,
        role="suspension",
    )
    bottom = at * SCALE - hub.location
    coil.data.transform(Matrix.Translation(coil.location - bottom))
    coil.location = bottom
    drive(
        coil,
        "scale",
        2,
        f"1+({bob}-({x * 0.001})*{pitch}+({y * 0.001})*{roll}-b*.001)/.362",
        dict(inputs, b="road_" + tag),
    )


# The long clamshell, cabin and fastback share one shoulder boundary.
F0, COWL, HAUNCH, R0 = -2015.0, -505.0, 1430.0, 2033.0
ARCH = (397.0, 411.0)
HUB = (371.0, 387.0)
ENDS = 893.0


def shoulder(x):
    return hermite(
        x,
        [
            (F0, 645),
            (-1720, 780),
            (-1378, 848),
            (-1010, 874),
            (COWL, 876),
            (103, 904),
            (644, 931),
            (963, 959),
            (HAUNCH, 965),
            (1765, 935),
            (R0, 850),
        ],
    )


def half(x):
    return hermite(
        x,
        [
            (F0, ENDS),
            (-1755, 952),
            (-1330, 985),
            (-906, 960),
            (-431, 937),
            (345, 935),
            (986, 978),
            (1340, 990.0),
            (1580, 987),
            (1840, 961),
            (R0, ENDS),
        ],
    )


def tuck(z):
    return 54 * smooth((439 - z) / 286) + 11 * smooth((z - 579) / 265)


def side_y(x, z):
    v = (shoulder(x) - z) / (shoulder(x) - 150)
    transition = smooth((x - F0) / 204) * smooth((R0 - x) / 217)
    crease = gauss(x, -52, 838)
    return (
        half(x)
        - tuck(z) * (1 - transition)
        - transition
        * (
            36 * exp(-max(v, 0) * 13)
            + 33 * smooth((v - 0.42) / 0.64)
            + crease * (52 * gauss(v, 0.63, 0.279) + 23 * gauss(v, 0.926, 0.114) + 9 * gauss(v, 0.254, 0.04))
        )
    )


def sill(x):
    return 158 + 6 * smooth((F0 + 310 - x) / 310) + 97 * smooth((x - 1660) / 373)


def bottom(x):
    for a, r, h in zip(AXLE, ARCH, HUB):
        d = abs(x - a) - r
        if d <= 0:
            return h + sqrt(max(0, r * r - (x - a) ** 2))
        if d < 14:
            return mix(h, sill(x), d / 14)
    return sill(x)


def side(s, x, t):
    dx = (-65 * gauss(x, -381, 254) + 228 * gauss(x, 662, 241)) * smooth((875 - x) / 100)
    u = x + dx * smooth((t - 0.07) / 0.90)
    z = mix(bottom(x), shoulder(u), t)
    return V((u, s * side_y(u, z), z))


def stations(a, b):
    xs = set(sample(max(12, int((b - a) / (41 if LIGHT else 24))), lambda t: mix(a, b, t)))
    for axle, r in zip(AXLE, ARCH):
        if a < axle < b:
            xs = {x for x in xs if abs(x - axle) > r + 20}
            xs.update(sample(res(86), lambda t: axle - r * cos(pi * t)))
            xs.update(axle + s * (r + e) for s in [-1, 1] for e in [3, 7, 14])
    return sorted(xs)


def face(front, y, z, d=0.0):
    q = abs(y) / ENDS
    k = 0.42 * q * q + 0.58 * q**5
    if front:
        dx = hermite(z, [(164, 35), (218, 43), (383, 15), (472, 0), (519, 2), (644, 45)])
        x = mix(N + 34 + dx, F0, k) - d
    else:
        dx = hermite(z, [(244, 80), (368, 44), (433, 15), (566, 9), (674, 8), (750, 0), (852, 23)])
        x = mix(T - 34 - dx, R0, k) + d
    return V((x, y - math.copysign(tuck(z) * q**3, y), z))


def face_top(front, q):
    return mix(589 if front else 907, shoulder(F0 if front else R0), abs(q) ** 2.3)


def rimpoint(x, s):
    z = shoulder(x)
    return V((x, s * side_y(x, z), z))


# The body surface is parameterised so the glass, seals, vents, and louvres
# can be projected directly onto their parent panels without booleans.
def waist(x):
    return 0.821 * side_y(x, shoulder(x))


def belt(x):
    return shoulder(x) + 24.0


def upper_z(x):
    return hermite(
        x,
        [
            (COWL, 902),
            (-377, 963),
            (-49, 1144),
            (201, 1257),
            (449, 1292),
            (641, 1284),
            (921, 1258),
            (1180, 1217),
            (HAUNCH, 1162),
        ],
    )


def pane_edge(x):
    lift = smooth((x - COWL) / 796)
    return V((x, waist(x) - 157 * lift + 44 * smooth((x - 1060) / 370), upper_z(x) - mix(2, 47, lift)))


def roof(q, x):
    e = pane_edge(x)
    u = abs(q)
    return V((x - 176 * (1 - u * u) * (1 - smooth((x - COWL) / 874)), q * e.y, mix(upper_z(x), e.z, u**2.8)))


def window(s, x, v):
    base = V((x, waist(x), belt(x)))
    top = pane_edge(x)
    # Keep the side glazing finite at the front corner.
    top.z = max(top.z, base.z + 5)
    p = base.lerp(top, v)
    p.y = s * (p.y + 14 * sin(pi * v) * smooth((x - COWL) / 707))
    return p


def ledge(s, x, u):
    a = window(s, x, 0)
    p = a.lerp(rimpoint(x, 1), u)
    return V((x, s * p.y, p.z + 9 * sin(pi * u)))


def hood(q, t):
    u = abs(q)
    start = face(True, q * ENDS, face_top(True, u))
    if u <= 0.821:
        end = roof(q / 0.821, COWL)
    else:
        end = ledge(1 if q > 0 else -1, COWL, (u - 0.821) / 0.179)
    x = mix(start.x, end.x, t)
    station = mix(F0, COWL, t)
    w = side_y(station, shoulder(station))
    y = q * w + (start.y - q * rimpoint(F0, 1).y) * (1 - smooth(t / 0.27))
    y += (end.y - q * rimpoint(COWL, 1).y) * smooth((t - 0.78) / 0.22)
    # S-shaped transverse crown, valley inboard of each wheel, centre power bulge.
    base = hermite(x, [(N, 582), (-2163, 654), (-1738, 751), (-1312, 810), (-964, 850), (-650, 902)])
    z = mix(base, shoulder(station), u * u)
    z += (
        (67 * gauss(u, 0.787, 0.186) - 15 * gauss(u, 0.458, 0.132))
        * smooth((1 - u) / 0.19)
        * sin(pi * t) ** 0.76
    )
    z += 28 * gauss(u, 0, 0.37) * sin(pi * t)
    z += (start.z - mix(hermite(start.x, [(N, 582), (-2163, 654), (-1738, 751)]), shoulder(F0), u * u)) * (
        1 - smooth(t / 0.28)
    )
    z = mix(z, end.z + shoulder(station) - shoulder(COWL), smooth((t - 0.80) / 0.2))
    if t == 0:
        return start
    return V((x, y, z))


def haunch(s, u):
    # Cross-section of the rearward end of the cabin.
    if u < 0.692:
        return roof(s * u / 0.692, HAUNCH)
    if u < 0.86:
        return window(s, HAUNCH, 1 - (u - 0.692) / 0.168)
    return ledge(s, HAUNCH, (u - 0.86) / 0.14)


def rear(q, t):
    u = abs(q)
    a = haunch(1 if q >= 0 else -1, u)
    b = face(False, q * ENDS, face_top(False, u))
    x = mix(HAUNCH, b.x, t)
    k = mix(HAUNCH, R0, t)
    y = mix(a.y, b.y, t) + q**5 * (side_y(k, shoulder(k)) - mix(rimpoint(HAUNCH, 1).y, rimpoint(R0, 1).y, t))
    z = mix(a.z, b.z, t) + u**8 * (shoulder(k) - mix(shoulder(HAUNCH), shoulder(R0), t))
    z += (13 - 19 * gauss(u, 0.51, 0.22)) * sin(pi * t)
    return V((x, y, z))


def bodywork():
    block(BODY, "Flat floor | reference clearance", carbon, (51, 0, CLEARANCE + 13), (3516, 1188, 26), 8)
    block(BODY, "Tub and front cradle", seal, (43, 0, 198), (3900, 1132, 130), 24)
    surface(
        BODY,
        "Clamshell | bonnet and front crowns",
        paint,
        res(132),
        res(68),
        lambda u, v: hood(2 * u - 1, v),
        guide=(0, 0, 1),
        solid=3.1,
        bevel=1.15,
        sub=1,
    )
    for end in [0, 1]:
        sweep(BODY, "Bonnet | cross joint " + str(end), seal, sample(108, lambda u: hood(u * 2 - 1, end)), 2.1)
    for front in (True, False):
        tag = "Front" if front else "Rear"

        def bumper(u, v):
            q = 2 * u - 1
            z = mix(sill(F0 if front else R0), face_top(front, q), v)
            return face(front, ENDS * q, z)

        surface(
            AERO,
            tag + " bumper skin",
            paint,
            res(144),
            res(36),
            bumper,
            guide=(-1 if front else 1, 0, 0),
            solid=3.8,
            bevel=1.14,
            sub=1,
        )
        surface(
            AERO,
            tag + " closing tray",
            carbon,
            res(88),
            6,
            lambda u, v: bumper(u, 0).lerp(V((mix(-1800, 1800, not front), 1530 * u - 765, 140)), v),
            guide=(0, 0, -1),
            solid=3.4,
            bevel=0.91,
        )
    for s, label in [(-1, "L"), (1, "R")]:
        for i, (a, b, name) in enumerate(
            [(F0, -383, "Clamshell | wing"), (-383, 662, "Door"), (662, R0, "Rear quarter")]
        ):
            xs = stations(a + (2 if i else 0), b - (2 if i < 2 else 0))
            vs = sample(res(44), lambda t: t)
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
                    sample(64, lambda v: side(s, a, v) - V((0, 1.45 * s, 0))),
                    2.6,
                )
        for j in range(2):
            wheel_tub(j, s, label)
        for d, x0, x1 in [("nose", F0, -1711), ("wing", -989, -440)]:
            sweep(
                BODY,
                "Clamshell | lower " + d + "." + label,
                seal,
                sample(
                    52,
                    lambda t: panel_point(
                        s, mix(x0, x1, t), mix(547, 626, t) if d == "nose" else mix(642, 685, t)
                    ),
                ),
                2.4,
            )
        for x in (-448, 890):
            sweep(BODY, "Door shoulder gap." + label, seal, sample(17, lambda t: ledge(s, x, t)), 1.97)
        surface(
            BODY,
            "Upper shoulder." + label,
            paint,
            res(83),
            12,
            lambda u, v: ledge(s, mix(COWL, HAUNCH, u), v),
            solid=3,
            guide=(0, 0, 1),
            bevel=1,
            sub=1,
        )
        pt = lambda x, z, d: panel_point(s, x, z, d)
        surround(
            AERO,
            "Front arch evacuation." + label,
            piano,
            shadow,
            [(-957, 668), (-716, 667), (-580, 620), (-879, 585), (-924, 586)],
            pt,
            6,
            2,
            0.13,
        )
        sweep(
            AERO, "Wing blade." + label, alloy, sample(28, lambda t: pt(-948 + 337 * t, 610 + 19 * t, 11)), 5.6
        )
        # Strong black rising sill intersecting the back of the door.
        profile = [(763, 170), (827, 207), (917, 242), (946, 166), (929, 137), (828, 132)]
        rows = []
        for t in sample(res(57), lambda t: t):
            rise = smooth((t - 0.74) / 0.26)
            rows.append(
                [
                    (mix(-930, 917, t), s * (y + 25 * rise), z + (410 if i == 2 else 42) * rise**1.85)
                    for i, (y, z) in enumerate(profile)
                ]
            )
        patch(AERO, "Rising side skirt." + label, carbon, rows, loop=True, caps=True, bevel=2.6, sub=1)
        sweep(
            AERO,
            "Sill edge." + label,
            piano,
            sample(
                45,
                lambda t: (
                    mix(-933, 918, t),
                    s * (943 + 24 * smooth((t - 0.74) / 0.26)),
                    159 + 46 * smooth((t - 0.74) / 0.26),
                ),
            ),
            5.0,
        )
        surround(
            BODY,
            "Flush door handle." + label,
            paint,
            smoke,
            [(528, 705), (666, 709), (639, 684), (524, 679)],
            pt,
            4,
            2,
            0.21,
        )
        wing_badge(s, label)
        mirror(s, label)
    sweep(
        BODY,
        "Fuel flap",
        seal,
        [panel_point(-1, 1615 + 74 * cos(i * tau / 64), 804 + 59 * sin(i * tau / 64), 1) for i in range(64)],
        1.8,
        repeat=True,
    )


def panel_point(s, x, z, d=0.0):
    return V((x, s * (side_y(x, z) + d), z))


def mirror(s, label):
    oval(BODY, "Mirror | pedestal." + label, seal, (-136, s * 809, 914), (112, 63, 32))
    sweep(
        BODY,
        "Mirror | stalk." + label,
        piano,
        [(-154, s * 796, 919), (-107, s * 867, 942), (-78, s * 947, 962)],
        19,
        n=12,
    )
    oval(BODY, "Mirror | lower trim." + label, piano, (-71, s * 973, 974), (92, 113, 45), 32, 12)
    oval(BODY, "Mirror | painted cap." + label, paint, (-84, s * 974, 1002), (93, 114, 53), 40, 16)
    oval(BODY, "Mirror | glass surround." + label, seal, (-13, s * 973, 991), (44, 107, 49))
    oval(GLASS, "Mirror | asphere." + label, alloy, (13, s * 975, 991), (18, 97, 42), 32, 14)
    sweep(
        LAMP,
        "Mirror | indicator." + label,
        enamel,
        sample(32, lambda t: (-161 + 79 * t * t, s * (941 + 139 * t), 982 - 9 * t)),
        3,
        signal=s,
    )


def wheel_tub(j, s, label):
    a, r, h = AXLE[j], ARCH[j], HUB[j]
    name = ("Front" if j == 0 else "Rear") + "." + label
    surface(
        BODY,
        "Splash shield." + name,
        shadow,
        res(48),
        9,
        lambda u, v: (a - (r + 14) * cos(pi * u), s * 587, mix(137, h + 6 + (r + 14) * sin(pi * u), v)),
        guide=(0, s, 0),
        solid=6,
    )

    def arch(t, k):
        x = a - (r + k) * cos(pi * t)
        z = h + (r + k) * sin(pi * t)
        return V((x, s * min(990.0, side_y(x, z) + 5.5 * sin(pi * k / 25)), z))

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
            lambda u, v: (a + f * (r + 14 - 11 * u), s * mix(582, 924, u), mix(155, h + 2, v)),
            guide=(-f, 0, 0),
            solid=5,
        )


def cavallino(col, name, point, r, mat, **kw):
    """Small relief built from independent strokes in the local panel frame."""

    def line(path, w):
        sweep(col, name, mat, [point(r * u, r * v) for u, v in path], r * w, n=8, **kw)

    line([(0, -0.36), (-0.34, 0.22), (-0.25, 0.64), (-0.47, 0.81), (-0.76, 0.59)], 0.159)
    line([(-0.37, 0.67), (-0.49, 1)], 0.067)
    line([(-0.32, 0.55), (-0.05, 0.67), (0.14, 0.46), (-0.09, 0.35)], 0.081)
    line([(-0.25, 0.06), (-0.69, 0.12), (-0.64, -0.22)], 0.077)
    line([(-0.21, 0.04), (-0.6, -0.26), (-0.78, -0.31)], 0.075)
    line([(0.06, -0.31), (-0.26, -0.68), (-0.07, -0.97)], 0.103)
    line([(0.09, -0.27), (0.24, -0.63), (0.62, -0.82)], 0.094)
    line([(0, -0.19), (0.41, -0.11), (0.62, 0.36), (0.8, 0.33), (0.77, 0.1)], 0.087)


def wing_badge(s, label):
    pt = lambda x, z, d: panel_point(s, x, z, d)
    surround(
        BODY,
        "Scuderia shield." + label,
        smoke,
        gold,
        [(-686, 807), (-635, 824), (-585, 803), (-593, 746), (-634, 702), (-677, 749)],
        pt,
        5,
        1,
        0.2,
    )
    cavallino(BODY, "Wing relief." + label, lambda y, z: pt(-636 + s * y, 764 + z, 8), 31, piano)
    green = tricolore
    for i, m in enumerate((green, enamel, red)):
        sweep(
            BODY,
            "Tricolore." + label,
            m,
            [pt(-635 + s * (-32 + 22 * i), 797, 8), pt(-635 + s * (-10 + 22 * i), 797, 8)],
            2.8,
        )


tricolore = material("Verde band", "06885b", 0.13, 0.29)


def greenhouse():
    # Front screen and black roof. The roof's trailing boundary is swept
    # forwards at the centre, producing the paired chevrons in plan.
    def end(q):
        return 622 + 556 * smooth((abs(q) - 0.31) / 0.69)

    def start(q):
        return 228 + 38 * abs(q) ** 2

    surface(
        GLASS,
        "Swept windshield",
        glass,
        res(84),
        res(36),
        lambda u, v: roof(2 * u - 1, mix(COWL, start(2 * u - 1), v)),
        guide=(-1, 0, 1),
        solid=5.2,
        bevel=1.25,
        sub=1,
    )
    sweep(GLASS, "Scuttle seal", seal, sample(89, lambda u: roof(2 * u - 1, COWL)), 11)
    sweep(GLASS, "Upper screen frit", piano, sample(88, lambda u: roof(2 * u - 1, start(2 * u - 1))), 8)
    surface(
        GLASS,
        "Panoramic crown",
        backglass,
        res(84),
        res(34),
        lambda u, v: roof(2 * u - 1, mix(start(2 * u - 1), end(2 * u - 1), v)),
        guide=(0, 0, 1),
        solid=5,
        bevel=1.33,
        sub=1,
    )

    # A common function splits the metal bridge from the delta backlight.
    def delta(q):
        return 952 + 514 * smooth(abs(q) ** 1.57)

    surface(
        BODY,
        "Sculpted roof bridge",
        paint,
        res(98),
        res(43),
        lambda u, v: roof(2 * u - 1, mix(end(2 * u - 1), HAUNCH, v)),
        guide=(0, 0, 1),
        solid=4.1,
        bevel=1.31,
        sub=1,
    )

    def wind(u, v):
        q = 2 * u - 1
        return roof(0.84 * q, mix(delta(q * 0.84), HAUNCH, v)) + V((0, 0, 5))

    surface(
        GLASS,
        "Delta wing | backlight",
        backglass,
        res(80),
        res(29),
        wind,
        guide=(1, 0, 1),
        solid=4.6,
        sub=1,
        bevel=1.4,
    )
    sweep(GLASS, "Delta wing | upper lip", piano, sample(79, lambda t: wind(t, 0)), 6.0)
    sweep(BODY, "Roof bridge seal", seal, sample(98, lambda u: roof(2 * u - 1, end(2 * u - 1))), 2.6)
    for s, label in [(-1, "L"), (1, "R")]:

        def panel(u, v, which):
            cols = (COWL, 834 + 42 * v, 866 + 42 * v, 897 + 328 * v, HAUNCH)
            return window(s, mix(cols[which], cols[which + 1], u), v)

        for i, (title, m) in enumerate(
            [("Door glass", glass), ("Divider", piano), ("Quarterlight", backglass), ("Flying C post", paint)]
        ):
            surface(
                BODY if i == 3 else GLASS,
                title + "." + label,
                m,
                res([56, 8, 18, 33][i]),
                res(21),
                lambda u, v: panel(u, v, i),
                guide=(0, s, 0),
                solid=4.5,
                bevel=0.97,
                sub=1,
            )
        sweep(
            GLASS,
            "Side glass | lower channel." + label,
            piano,
            sample(51, lambda t: window(s, mix(COWL, 897, t), 0)),
            8.5,
        )
        sweep(GLASS, "Quarterlight frame." + label, piano, sample(29, lambda t: panel(1, t, 2)), 9)
        sweep(GLASS, "A pillar." + label, piano, sample(54, lambda t: window(s, mix(COWL, 288, t), 1)), 22.0)
        sweep(GLASS, "Roof rail." + label, piano, sample(51, lambda t: window(s, mix(275, 1225, t), 1)), 11.0)
        sweep(GLASS, "Backlight side." + label, piano, sample(26, lambda t: wind((s + 1) / 2, t)), 4.8)
        sweep(
            GLASS,
            "Wiper blade." + label,
            piano,
            sample(42, lambda t: roof(s * (0.93 - 0.863 * t), COWL + 53 + 28 * t) + V((-3, 0, 8))),
            5.6,
        )
        sweep(
            GLASS,
            "Wiper arm." + label,
            smoke,
            [
                roof(s * 0.91, COWL),
                roof(s * 0.78, COWL + 32) + V((-3, 0, 12)),
                roof(s * 0.44, COWL + 68) + V((-3, 0, 14)),
            ],
            4.7,
        )
    # Lower backlight / contrasting apron. Hidden beds remain under the
    # deployable panels so there is a carbon surface under both open flaps.
    surface(
        BODY,
        "Rear deck | support",
        paint,
        res(132),
        res(43),
        lambda u, v: rear(2 * u - 1, v),
        guide=(0, 0, 1),
        solid=4.4,
        bevel=1.07,
        sub=1,
    )

    def glass_tail(q, t):
        return rear(q * mix(0.58128, 0.551, t), t) + V((0, 0, 5.2))

    surface(
        GLASS,
        "Delta wing | lower glass",
        backglass,
        res(78),
        res(33),
        lambda u, v: glass_tail(u * 2 - 1, v),
        solid=4.2,
        sub=1,
        bevel=1,
        guide=(1, 0, 1),
    )
    sweep(BODY, "Decklid trailing seal", seal, sample(89, lambda t: rear(t * 2 - 1, 1)), 2.6)
    for s, label in [(-1, "L"), (1, "R")]:
        parent = active_hinge(s, label)

        def flap(u, v):
            q = mix(0.563, 0.996, u)
            f = (1820 - HAUNCH) / (rear(s * q, 1).x - HAUNCH)
            return rear(s * q, mix(f, 0.997, v)) + V((0, 0, 10 + 7 * v))

        surface(
            AERO,
            "Active panel." + label,
            piano,
            res(46),
            res(22),
            flap,
            guide=(0, 0, 1),
            solid=8,
            bevel=1.45,
            sub=1,
            parent=parent,
            role="flap",
        )
        surface(
            AERO,
            "Recess | rear aero." + label,
            carbon,
            res(46),
            res(22),
            lambda u, v: flap(u, v) - V((0, 0, 8 + 7 * v)),
            guide=(0, 0, 1),
            solid=2,
        )
        sweep(
            AERO,
            "Flap edge." + label,
            smoke,
            sample(44, lambda t: flap(t, 0.996)),
            4.7,
            parent=parent,
            role="flap",
        )
        surface(
            AERO,
            "Flap saddle." + label,
            piano,
            res(34),
            res(12),
            lambda u, v: (
                rear(
                    s * mix(0.572 + 0.004 * u, 0.563 + 0.433 * u, v),
                    mix(0.021, (1820 - HAUNCH) / (rear(s * (0.563 + 0.433 * u), 1).x - HAUNCH), v),
                )
                + V((0, 0, 4.0))
            ),
            guide=(0, 0, 1),
            solid=3,
        )
        sweep(AERO, "Wing joint." + label, seal, sample(30, lambda t: flap(t, 0)), 3.1)
        sweep(BODY, "Rear glass seal." + label, seal, sample(43, lambda t: glass_tail(s, t)), 3.3)
        for q in (0.635, 0.87):
            x, y, z = flap((q - 0.563) / 0.433, 0)
            disc(AERO, "Flap spindle." + label, smoke, (x, y, z - 3), (0, 1, 0), 7.0, 47.0, 20)
    sweep(AERO, "Black tail edge", piano, sample(67, lambda t: glass_tail(2 * t - 1, 1) + V((3, 0, 2))), 8)
    sweep(
        LAMP,
        "Centre brake strip",
        tail,
        sample(39, lambda t: glass_tail(0.73 * t - 0.365, 1) + V((10, 0, 1))),
        4.0,
    )


def front_details():
    # The centre panel is the same wrap-around blade as the corner DRLs.
    def blade_top(y):
        return face_top(True, y / ENDS)

    def blade_low(y):
        return 465 + 78 * (abs(y) / ENDS) ** 2

    def blade(y, t, d=0):
        return face(True, y, mix(blade_low(y), blade_top(y), t), d)

    surface(
        AERO,
        "Daytona | continuous nose blade",
        piano,
        res(158),
        res(13),
        lambda u, v: blade(1772 * u - 886, v, 5),
        guide=(-1, 0, 0),
        bevel=1.3,
        solid=5.5,
        sub=1,
    )
    sweep(AERO, "Nose blade | lower reveal", smoke, sample(136, lambda t: blade(1772 * t - 886, 0, 6)), 3.3)
    block(BODY, "Bonnet badge | frame", alloy, (N + 37, 0, 532), (19, 44, 67), 4)
    block(BODY, "Bonnet badge | enamel", gold, (N + 26, 0, 532), (6, 38, 60), 2)
    cavallino(BODY, "Bonnet relief", lambda y, z: (N + 21, -y, 533 + z), 20, piano)
    surround(
        AERO,
        "Lower mouth",
        carbon,
        shadow,
        [(-855, 203), (-762, 393), (-658, 424), (658, 424), (762, 393), (855, 203), (549, 173), (-549, 173)],
        lambda y, z, d: face(True, y, z, d),
        24,
        7,
        0.148,
    )
    for z in (233, 271, 307, 345, 380):
        sweep(
            AERO, "Radiator grille rail", piano, sample(79, lambda u: face(True, mix(-698, 698, u), z, 10)), 4.5
        )
    for i in range(-15, 16):
        y = i * 43
        sweep(AERO, "Radiator louvre", seal, sample(10, lambda u: face(True, y, 224 + 164 * u, 9)), 2.8)

    # The foremost point on the car belongs to the horizontal lip, not a badge.
    def splitter(u, v):
        q = 2 * u - 1
        p = face(True, q * 871, 174 + 11 * q * q, 0)
        return p.lerp(V((p.x - 71.15 + 40 * q * q, 844 * q, 159 + 16 * q * q)), v)

    surface(AERO, "Front splitter | shelf", carbon, res(108), 6, splitter, guide=(0, 0, 1), solid=13, bevel=2.2)
    for s, label in [(-1, "L"), (1, "R")]:

        def p(y, z, d=0):
            return face(True, s * y, z, d)

        # Blade lamps. The polycarbonate cover and projector array remain
        # separate from the lower signature and amber turn signal channel.
        lamp = [
            (390, blade_low(390) + 18),
            (545, blade_top(545) - 11),
            (831, blade_top(831) - 11),
            (880, blade_low(880) + 22),
            (672, blade_low(672) + 9),
            (417, blade_low(417) + 7),
        ]
        surround(
            LAMP, "Matrix housing." + label, smoke, piano, lamp, lambda y, z, d: p(y, z, d + 6), 6, 2, 0.132
        )
        for i in range(7):
            y = 553 + 35 * i
            c = blade(s * y, 0.588, 18)
            axis = V((-1, s * (0.44 + 0.1 * i), 0.088)).normalized()
            turn(
                LAMP,
                "Matrix reflector." + label,
                alloy,
                c,
                axis,
                [(-7, 13), (3, 14), (5, 12), (2, 9), (-6, 7)],
                res(24),
            )
            disc(LAMP, "Projector." + label, display, c + axis * 2, axis, 10, 8, 16, bevel=1.5)
            disc(LAMP, "Projector | iris." + label, enamel, c + axis * 7, axis, 4.6, 2, 12)
        surface(
            LAMP,
            "Light cover." + label,
            lens,
            res(44),
            8,
            lambda u, v: blade(
                s * mix(479, 850, u), mix(0.18, 0.68 + 0.18 * sin(pi * u), v), 27 + 2 * sin(pi * v)
            ),
            guide=(-1, s, 0),
            solid=1.8,
            sub=1,
        )
        sweep(
            LAMP,
            "Running blade." + label,
            white,
            sample(61, lambda t: blade(s * mix(396, 883, t), 0.075, 19)),
            6.2,
            n=10,
        )
        sweep(
            LAMP,
            "Direction indicator." + label,
            smoke,
            sample(40, lambda t: blade(s * mix(590, 881, t), 0.181, 21)),
            4.5,
            signal=s,
        )
        sweep(
            LAMP,
            "DRL side return." + label,
            enamel,
            sample(27, lambda t: panel_point(s, mix(F0, -1786, t), 546 + 35 * t, 4)),
            3.6,
        )

        # The twin hood outlets sit in the low points between the front wings.
        def vent(u, v):
            w = mix(0.35, 0.509, u) + 0.049 * v
            return hood(s * w, 0.36 + 0.24 * u + 0.18 * v) + V((0, 0, 4))

        surface(
            AERO,
            "Bonnet outlet." + label,
            piano,
            res(25),
            12,
            lambda u, v: vent(u, v * (0.94 - 0.83 * u)),
            guide=(0, 0, 1),
            solid=3.7,
            sub=1,
            bevel=0.92,
        )
        sweep(AERO, "Bonnet vent lip." + label, paint, sample(32, lambda u: vent(u, 0.94 - 0.83 * u)), 4.3)
        sweep(
            AERO,
            "Bonnet vent spine." + label,
            seal,
            sample(31, lambda t: hood(s * (0.35 - 0.056 * t), 0.36 + 0.31 * t) + V((0, 0, 3))),
            4.1,
        )
        surround(
            AERO,
            "Brake intake." + label,
            carbon,
            shadow,
            [(417, 206), (397, 377), (516, 414), (728, 385), (805, 213), (639, 197)],
            lambda y, z, d: p(y, z, d + 15),
            15,
            4,
            0.138,
        )
        sweep(
            AERO,
            "Air curtain | bright edge." + label,
            paint,
            sample(42, lambda u: p(mix(442, 783, u), 215 - 6 * sin(pi * u), 39)),
            6.2,
        )
        for y in (365, 443):
            sweep(AERO, "Front flow fence." + label, carbon, sample(18, lambda t: p(y, 211 + t * 158, 32)), 11)


def exhaust(s, label):
    # Dual rectangular tips per bank, radiused lips with a carbon throat.
    for j, y0 in enumerate([586, 733]):
        x = face(False, y0, 309, 49).x
        tangent = (face(False, y0 + 1, 309).x - face(False, y0 - 1, 309).x) * 0.5
        pts = corners([(-67, -40), (55, -40), (71, 39), (-51, 39)], 0.27, 5)

        def ring(k, d):
            return [V((x + d + (ny * k) * tangent, s * (y0 + ny * k), 309 + nz * k)) for ny, nz in pts]

        patch(
            AERO,
            "Quad finisher." + label + str(j),
            alloy,
            [ring(1, -105), ring(1, 4), ring(0.98, 11), ring(0.88, 11), ring(0.81, 6), ring(0.8, -101)],
            loop=True,
            periodic=True,
            bevel=0.88,
        )
        patch(
            AERO,
            "Exhaust | cavity." + label + str(j),
            shadow,
            [ring(0.84, -121), ring(0.834, 1)],
            loop=True,
            caps=True,
        )
        for h in (-12, 13):
            sweep(
                AERO,
                "Outlet split." + label,
                smoke,
                [(x + 5 + ny * tangent, s * (y0 + ny), 309 + h) for ny in (-45, 43)],
                2.6,
            )


def rear_details():
    def p(y, z, d=0):
        return face(False, y, z, d)

    def strip(y, t, d):
        return p(y, 777 + 12 * (y / 890) ** 2 + 60 * t, d)

    surface(
        AERO,
        "Tail | upper black panel",
        piano,
        res(138),
        res(13),
        lambda u, v: p(1778 * u - 889, mix(789, face_top(False, (1778 * u - 889) / ENDS), v), 9),
        guide=(1, 0, 0),
        solid=6,
        sub=1,
        bevel=1.22,
    )
    sweep(AERO, "Tail | full-width relief", piano, sample(113, lambda u: strip(1760 * u - 880, 0.53, 15)), 14.0)
    sweep(LAMP, "Rear running line", ruby, sample(125, lambda t: strip(1750 * t - 875, 0.51, 28)), 4.3)
    cavallino(BODY, "Prancing relief", lambda y, z: p(y, 696 + z, 9), 42, alloy)
    for s, label in [(-1, "L"), (1, "R")]:

        def pt(y, z, d=0.0):
            return p(y * s, z, d)

        surround(
            LAMP,
            "Rear blade." + label,
            piano,
            ruby,
            [(386, 823), (792, 843), (880, 833), (878, 788), (571, 754), (419, 768)],
            lambda y, z, d: pt(y, z, d + 13),
            8,
            4,
            0.172,
        )
        for i, (y1, y2) in enumerate([(412, 596), (607, 878)]):
            sweep(
                LAMP,
                "Twin red element." + label + str(i),
                tail,
                sample(26, lambda t: strip(s * mix(y1, y2, t), 0.51, 34 if i else 32)),
                7.0,
                n=10,
            )
        sweep(
            LAMP,
            "Tail indicator." + label,
            smoke,
            sample(26, lambda t: pt(597 + 240 * t, 783 + 14 * t, 31)),
            4.5,
            signal=s,
        )
        sweep(BODY, "Boot gap." + label, seal, sample(53, lambda t: pt(426 + 57 * t, 439 + 336 * t, 1)), 2.1)
        surround(
            AERO,
            "Rear bumper pod." + label,
            carbon,
            piano,
            [(429, 239), (452, 425), (591, 525), (821, 523), (875, 467), (845, 257), (775, 224)],
            pt,
            24,
            11,
            0.224,
        )
        sweep(
            LAMP,
            "Corner reflector." + label,
            ruby,
            sample(36, lambda t: pt(557 + 223 * t, 456 + 21 * t, 27)),
            6.5,
        )
        exhaust(s, label)
    surround(
        AERO,
        "Centre diffuser",
        carbon,
        shadow,
        [(-511, 279), (-467, 424), (467, 424), (511, 279), (345, 260), (-345, 260)],
        p,
        28,
        4,
        0.15,
    )
    for y in (-417, -201, 0, 201, 417):
        surface(
            AERO,
            "Rear diffuser | vane",
            carbon,
            12,
            4,
            lambda u, v: p(y, 211 + 159 * v, mix(-151, 20, u)),
            guide=(0, 1, 0),
            solid=12,
            bevel=2,
        )
    # Upper lip of the tail is the rear longitudinal datum.
    surface(
        AERO,
        "Gurney | trailing lip",
        piano,
        res(76),
        6,
        lambda u, v: p(1010 * u - 505, 781, 7).lerp(
            V((T - 3.8 - 57 * (2 * u - 1) ** 2, 1010 * u - 505, 802)), v
        ),
        guide=(0, 0, 1),
        solid=7,
        bevel=1,
    )
    block(AERO, "Plate recess", paint, (T - 66, 0, 552), (92, 583, 182), 23)
    block(AERO, "Presentation plate", piano, (T - 19, 0, 554), (8, 493, 108), 3)
    fonts = {
        "1": [(0, 0.68), (0.54, 1), (0.54, 0)],
        "2": [(0, 0.74), (0.18, 1), (0.78, 1), (1, 0.79), (1, 0.6), (0, 0), (1, 0)],
        "C": [(1, 0.83), (0.82, 1), (0.2, 1), (0, 0.78), (0, 0.18), (0.17, 0), (0.84, 0), (1, 0.18)],
        "I": [(0.46, 0), (0.46, 1)],
        "L": [(0, 1), (0, 0), (1, 0)],
        "N": [(0, 0), (0, 1), (1, 0), (1, 1)],
        "D": [(0, 0), (0, 1), (0.71, 1), (1, 0.72), (1, 0.24), (0.71, 0), (0, 0)],
        "R": [(0, 0), (0, 1), (0.79, 1), (1, 0.79), (0.78, 0.48), (0, 0.48), (0.32, 0.48), (1, 0)],
    }
    for i, ch in enumerate("12CILINDRI"):
        path = fonts[ch]
        sweep(
            AERO,
            "Lettering " + str(i),
            alloy,
            [(T - 12, 42 * (i - 4.5) + 29 * (u - 0.5) + 8 * v, 527 + v * 54) for u, v in path],
            3.25,
            n=6,
        )


def lamps_and_aprons():
    front_details()
    rear_details()


def sports_seat(s, label):
    # Loft an integrated head restraint and shell from transverse sections.
    y = 363 * s
    levels = [
        (298, 567, 185, 59),
        (351, 566, 209, 65),
        (452, 575, 214, 66),
        (566, 595, 207, 58),
        (724, 641, 199, 59),
        (808, 662, 229, 58),
        (868, 677, 235, 62),
        (922, 690, 202, 67),
        (968, 706, 134, 63),
        (1064, 718, 124, 61),
        (1101, 723, 114, 55),
        (1121, 730, 78, 41),
        (1126, 733, 45, 28),
    ]

    def ring(row, a):
        z, x, w, d = row
        return V((x - d * cos(a) - 0.107 * w * sin(a) ** 2, y + w * sin(a), z))

    n = res(40)
    patch(
        CAB,
        "GT seat shell." + label,
        [hide, carbon],
        [[ring(r, i * tau / n) for i in range(n)] for r in levels],
        loop=True,
        caps=True,
        sub=2,
        bands=[0] * len(levels),
    )
    oval(CAB, "Thigh pad." + label, hide, (348, y, 344), (282, 218, 78), res(52), res(22))
    for f in (-1, 1):

        def rib(r, a):
            z, x, w, d = r
            u = gauss(z, 662, 278)
            return V((x - 0.69 * d - (16 + 64 * u) * cos(a), y + f * (w * 0.815 + (16 + 36 * u) * sin(a)), z))

        patch(
            CAB,
            "Seat bolster." + label,
            leather,
            [[rib(r, tau * i / n) for i in range(n)] for r in levels[1:9]],
            loop=True,
            caps=True,
            sub=2,
        )
        sweep(CAB, "Bolster piping." + label, thread, [rib(r, 0.19) for r in levels[1:9]], 2)
        oval(
            CAB, "Seat cushion wing." + label, leather, (342, y + f * 174, 392), (233, 53, 77), res(32), res(16)
        )
        sweep(CAB, "Headrest welt." + label, thread, [ring(r, f * 0.98) for r in levels[7:]], 2)
    for row in levels[3:7]:
        sweep(CAB, "Backrest seam." + label, leather, sample(21, lambda t: ring(row, 1.38 * (t - 0.5))), 2)
    cavallino(CAB, "Seat embroidery." + label, lambda u, v: (651, y + s * u, 1033 + v), 39, thread)
    sweep(CAB, "Belts." + label, seal, [(474, s * 618, 372), (639, s * 639, 782), (793, s * 606, 1036)], 16)
    block(CAB, "Belt receptacle." + label, leather, (464, s * 142, 405), (49, 47, 125), 14)
    block(CAB, "Red release." + label, red, (462, s * 142, 469), (37, 33, 11), 3)
    # Carbon shell backing on the aft half only.
    patch(
        CAB,
        "Seat back." + label,
        carbon,
        [sample(16, lambda t: ring(row, pi + (t - 0.5) * 2.8) + V((5, 0, 0))) for row in levels[1:9]],
        guide=(1, 0, 0),
        sub=1,
        solid=3.4,
    )


def steering():
    # A shallow flat bottom, two thumb grips and a local inclined rotation axis.
    c = V((62, -366, 883))
    u = V((0, 1, 0))
    v = V((-0.31, 0, 1)).normalized()
    axis = u.cross(v)

    def P(y, z, d=0):
        return c + u * y + v * z + axis * d

    def bar(a):
        z = 166 * cos(a)
        return P(167 * sin(a), max(z, -148.0))

    seg = res(112)
    sweep(
        CAB,
        "Flat-bottom steering rim",
        leather,
        [bar(tau * i / seg) for i in range(seg)],
        17.8,
        n=res(16),
        repeat=True,
        role="steering",
    )
    sweep(
        CAB,
        "Shift LED carrier",
        carbon,
        sample(30, lambda t: bar(0.84 * (t - 0.5)) + axis * 13),
        9.0,
        role="steering",
    )
    for i in range(11):
        disc(
            CAB,
            "Shift LED " + str(i),
            ruby if i < 8 else enamel,
            bar(0.062 * (i - 5)) + axis * 22,
            axis,
            3.8,
            3,
            12,
            role="steering",
        )
    for k in (-1, 1):
        sweep(
            CAB, "Thumb rest", leather, [P(k * 151, 62), P(k * 155, 34, 4), P(k * 166, 4)], 21, role="steering"
        )
        sweep(
            CAB,
            "Shift paddle",
            alloy,
            [P(k * 110, -61, -64), P(k * 132, 11, -63), P(k * 109, 95, -70), P(k * 87, 112, -72)],
            13,
        )
        for j in range(2):
            disc(
                CAB,
                "Haptic pad",
                piano,
                P(k * (89 + 34 * j), 10, 18),
                axis,
                16.0,
                8,
                24,
                bevel=2.1,
                role="steering",
            )
            disc(CAB, "Key graphic", alloy, P(k * (89 + 34 * j), 10, 22), axis, 5.0, 1.5, 16, role="steering")
        sweep(
            CAB,
            "Lower spoke",
            alloy,
            [P(14 * k, -144), P(11 * k, -109, 6), P(25 * k, -67, 14)],
            11,
            role="steering",
        )
    for k in (-1, 1):
        rows = []
        for y, h, w in [(49, 33, 21), (74, 31, 18), (113, 25, 12), (145, 22, 9), (163, 22, 6)]:
            rows.append([P(y * k, z, d + w - 12) for z, d in [(-h, -17), (-h, 7), (h, 7), (h, -17)]])
        patch(CAB, "Multifunction spoke", carbon, rows, loop=True, caps=True, bevel=5.0, role="steering")
    disc(CAB, "Column", leather, P(0, 0, -133), axis, 48, 233, 36, bevel=7)
    turn(
        CAB,
        "Horn pad",
        leather,
        c,
        axis,
        [(-35, 53), (-24, 72), (16, 77), (28, 70), (36, 54), (37, 22)],
        res(64),
        capped=True,
        role="steering",
    )
    disc(CAB, "Manettino", alloy, P(88, -35, 16), axis, 22, 15, 32, role="steering", bevel=2.2)
    sweep(CAB, "Manettino switch", red, [P(87, -35, 27), P(111, -46, 29)], 9.0, role="steering")
    disc(CAB, "Start switch", red, P(-86, -36, 18), axis, 17, 13, 24, role="steering", bevel=2)
    disc(CAB, "Medallion", gold, P(0, 0, 38), axis, 31, 6, 48, role="steering", bevel=1.3)
    cavallino(CAB, "Steering | emblem", lambda a, b: P(a, b, 43), 23, piano, role="steering")


def cabin():
    block(CAB, "Cabin floor", leather, (302, 0, 218), (1810, 1544, 63), 22)
    block(CAB, "Parcel shelf", leather, (1223, 0, 878), (678, 1427, 87), 37)
    block(CAB, "Seat bulkhead", leather, (971, 0, 570), (158, 1456, 647), 57)
    # Dual-cockpit design. Each arch overhangs its own instrument display.
    for s, label in [(-1, "L"), (1, "R")]:
        sports_seat(s, label)

        def dashrow(t):
            a = sin(pi * t)
            y = s * 753 * t
            profile = [
                (-596, 530),
                (-645, 741),
                (-520, 844),
                (-331, 866),
                (-222, 856),
                (-193, 821),
                (-220, 746),
                (-277, 638),
                (-356, 520),
            ]
            return [
                (x + 74 * a, y, z + (108 if s < 0 else 48) * a * a * smooth((z - 690) / 142))
                for x, z in profile
            ]

        patch(
            CAB,
            "Instrument arch." + label,
            hide,
            [dashrow(i / 32) for i in range(33)],
            loop=True,
            caps=True,
            sub=2,
        )
        sweep(CAB, "Fascia seam." + label, thread, sample(49, lambda t: dashrow(t)[4]), 2.1)
        w, h = (416, 152) if s < 0 else (350, 90)
        block(CAB, "Digital bezel." + label, piano, (-140, s * 363, 811), (67, w + 21, h + 18), 19)
        block(
            CAB,
            "Driver cluster" if s < 0 else "Passenger display",
            display,
            (-104, s * 363, 811),
            (11, w, h),
            4,
        )
        for k in range(7):
            block(
                CAB,
                "Telemetry bar." + label,
                red if k > 4 else enamel,
                (-96, s * 363 - 99 + 33 * k, 817),
                (3, 26, 5 + k * 4),
                1.0,
            )
        for y in [145 * s, 653 * s]:
            oval(CAB, "Vent bezel." + label, alloy, (-132, y, 801), (44, 69, 42))
            oval(CAB, "Vent pocket." + label, piano, (-115, y, 800), (39, 63, 39))
            for z in [-15, 0, 15]:
                block(CAB, "Vent slat." + label, smoke, (-78, y, 800 + z), (8, 109, 5), 1.4)

        def card(u, v):
            x = mix(-493, 914, u)
            return (x, s * (waist(x) - 29 * sin(v * pi) ** 2), mix(225, belt(x) - 4, v))

        surface(
            CAB, "Door card." + label, hide, res(50), res(22), card, guide=(0, -s, 0), solid=33, bevel=4, sub=1
        )
        sweep(CAB, "Door cap." + label, leather, sample(54, lambda u: card(u, 1)), 13)
        sweep(CAB, "Door stitch." + label, thread, sample(34, lambda u: card(u, 0.90)), 2.2)
        oval(CAB, "Armrest." + label, leather, (226, s * 691, 536), (323, 79, 54))
        sweep(
            CAB,
            "Door release." + label,
            alloy,
            [(3, s * 701, 735), (92, s * 654, 612), (208, s * 647, 559)],
            18,
            n=12,
        )
        disc(CAB, "Speaker." + label, smoke, (-143, s * 687, 478), (0, s, 0), 104, 35, res(48), bevel=6)
    # Tachometer, PCM and tunnel are physical parts, all text-free.
    for i in range(31):
        angle = mix(-2.45, 2.35, i / 30)
        sweep(
            CAB,
            "Tach index",
            red if i > 25 else enamel,
            [(-95, -366 + r * sin(angle), 817 + r * cos(angle)) for r in (55, 63)],
            1.7,
            n=5,
        )
    sweep(CAB, "Needle", red, [(-92, -366, 817), (-92, -411, 793)], 2.2)
    block(
        CAB, "Centre touch surround", piano, (-90, 0, 637), (76, 357, 192), 27, Matrix.Rotation(-0.21, 3, "Y")
    )
    block(
        CAB, "Central touch display", display, (-52, 0, 644), (12, 329, 165), 4, Matrix.Rotation(-0.21, 3, "Y")
    )
    for i in range(5):
        disc(CAB, "Touch dial", smoke, (-43, 61 * i - 122, 645), (1, 0, -0.21), 22, 4, 20, bevel=1.1)
    block(CAB, "Centre tunnel", leather, (397, 0, 392), (1033, 226, 218), 58)
    block(CAB, "Console bridge", carbon, (258, 0, 505), (561, 203, 73), 23)
    block(CAB, "Gated switch panel", alloy, (225, 0, 548), (203, 153, 23), 11)
    for i in (-1, 0, 1):
        block(CAB, "Gate slot", piano, (225, 44 * i, 561), (132, 20, 6), 2)
        sweep(CAB, "Gear toggle", alloy, [(225, 44 * i, 558), (210, 44 * i, 590), (203, 44 * i, 593)], 10)
    block(CAB, "Armrest lid", hide, (661, 0, 520), (321, 211, 88), 39)
    block(CAB, "Interior mirror", piano, (72, 0, 1117), (43, 231, 64), 19)
    oval(GLASS, "Interior mirror glass", alloy, (89, 0, 1117), (8, 103, 27))
    sweep(CAB, "Mirror bracket", seal, [(25, 0, 1184), (64, 0, 1121)], 15)
    steering()


def drilled_disc(parent, tag, center, s, front):
    """Periodic radial cells with through-bores and a quad bridge down each hole."""
    outer = 199.0 if front else 180.0
    inner = 111.5 if front else 116.5
    count = 14 if LIGHT else 26
    lanes = 2 if LIGHT else 4
    thick = 38 if front else 32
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
                            mid + cos(tau * k / 8 - 3 * pi / 4) * 3.3 / r,
                            r + sin(tau * k / 8 - 3 * pi / 4) * 3.3,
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
        "CCM | cross-drilled annulus." + tag,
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
    parent["rim_bead_diameter_mm"] = RIM
    parent["section_mm"] = TYRE[j]
    parent["bead_width_mm"] = 2 * W
    suspension(j, s, axle, parent, tag)
    reso = 72 if LIGHT else 160
    profile = [
        (-W, RIM / 2),
        (-W - 5, 284),
        (-B + 3, 302),
        (-B, 317),
        (-B + 2, 334),
        (-B + 8, R - 13),
        (-B + 16, R - 5),
        (-B + 29, R - 1),
    ]
    bands = []
    for pos in [-85, -28, 28, 85]:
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
        "Tyre | " + str(TYRE[j]) + "/35 ZR21." + tag,
        [rubber, tread],
        axle,
        side,
        profile,
        reso,
        parent=parent,
        bands=[int(i in bands) for i in range(len(profile))],
    )
    for h, rad in [(B - 1, 305), (B, 317), (B - 2, 333)]:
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
                            axle + V((sin(angle) * radius, q * (94 + t * (B - 112)), cos(angle) * radius))
                        )
                    if u:
                        fs.append((b + 2 * u - 2, b + 2 * u - 1, b + 2 * u + 1, b + 2 * u)[::q])
        mesh(WH, "Shoulder sipes." + tag, tread, vs, fs, parent=parent, solid=0.03)
    # Profile relative to the 21-inch bead seat, Flange to barrel.
    ring = [
        (h, RIM / 2 + dr)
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

    # Five pairs of forged spokes. The diamond-cut leading edge and inset
    # second arm meet a swept return at the lip of each aerodynamic pocket.
    for i in range(5):
        angle = tau * i / 5 + 0.11
        for k in (-1, 1):
            rows = []
            stations = [
                (46, 0, 14, -19),
                (57, 0.012, 17, -17),
                (76, 0.061, 15, -11),
                (103, 0.10, 13, -4),
                (147, 0.13, 12, 4),
                (192, 0.17, 14, 8),
                (231, 0.211, 21, 8),
                (252, 0.249, 26, 5),
                (263, 0.26, 29, 1),
                (268, 0.26, 29, 0),
            ]
            for r, d, w, h in stations:
                center = angle + k * d + 0.09 * s * (r - 46) / 222
                if k == 1:
                    w *= 0.69
                rows.append(
                    [
                        rpoint(r, center + v * w / r, W + h + z)
                        for v, z in [
                            (-1, -25),
                            (-1, -6),
                            (-0.83, -1),
                            (-0.53, 0),
                            (0.7, 0),
                            (0.93, -2),
                            (1, -6),
                            (1, -24),
                        ]
                    ]
                )
            spoke = patch(
                WH,
                f"Forged pair {i + 1} | rail {k:+d}." + tag,
                [rim, alloy],
                rows,
                loop=True,
                caps=True,
                bevel=0.76,
                sub=1,
                parent=parent,
            )
            for u in range(len(rows) - 1):
                for a in (2, 3, 4) if k < 0 else (2, 3):
                    spoke.data.polygons[8 * u + a].material_index = 1
        a = angle + pi / 5
        disc(
            WH, "Lug pocket." + tag, piano, rpoint(57, a, W - 18), side, 13.6, 9, 20, bevel=1.45, parent=parent
        )
        disc(
            WH,
            "Titanium fastener." + tag,
            alloy,
            rpoint(57, a, W - 13),
            side,
            9,
            9,
            6,
            bevel=0.92,
            parent=parent,
        )
    disc(WH, "Hub carrier." + tag, rim, axle + side * (W - 41), side, 73, 42, 52, parent=parent, bevel=6)
    disc(WH, "Enamel rim." + tag, piano, axle + side * (W - 18), side, 38, 8, 48, parent=parent, bevel=2)
    disc(WH, "Yellow centre cap." + tag, gold, axle + side * (W - 13), side, 33, 6, 48, parent=parent, bevel=2)
    cavallino(
        WH, "Centre cap relief." + tag, lambda u, v: axle + V((s * u, s * (W - 8), v)), 22, piano, parent=parent
    )
    disc(WH, "Valve." + tag, seal, rpoint(254, 0.74, W + 2), side, 4.2, 16, 12, parent=parent)
    rotor = axle + side * (W - 82)
    drilled_disc(parent, tag, rotor, s, front)
    disc(
        WH,
        "CCM | centre bell." + tag,
        smoke,
        rotor,
        side,
        117 if front else 121,
        27,
        res(70),
        parent=parent,
        bevel=2.5,
    )
    if not LIGHT:
        for i in range(14):
            disc(
                WH, "Bobbin." + tag, alloy, rpoint(102, tau * i / 14, W - 68), side, 4.75, 7, 10, parent=parent
            )
    sign = 1 if front else -1
    c = rotor + V((sign * (174 if front else 161), -s * 15, 0))
    for f in (-1, 1):
        block(
            WH,
            "CCM caliper | cheek." + tag,
            gold,
            c + side * (f * 40),
            (79, 38, 201 if front else 175),
            17,
            parent=parent,
            role="caliper",
        )
        for n in (-1, 0, 1) if front else (-0.71, 0.71):
            disc(
                WH,
                "Caliper | piston housing." + tag,
                gold,
                c + V((-sign * (12 + 10 * n * n), s * f * 54, n * 57)),
                side,
                26,
                14,
                24,
                bevel=3,
                parent=parent,
                role="caliper",
            )
    block(
        WH,
        "Caliper | bridge." + tag,
        gold,
        c + V((sign * 39, 0, 0)),
        (28, 98, 160),
        12,
        parent=parent,
        role="caliper",
    )
    for d in (-1, 1):
        block(
            WH,
            "Pad pin." + tag,
            alloy,
            c + V((0, s * 60, 28 * d)),
            (65, 6, 3),
            1.2,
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
        if o.parent == sprung:
            include("sprung", lo, hi)
        if "mirror" not in o.name.lower() and "repeater" not in o.name.lower():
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
        "width_with_mirrors": 2176,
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
        "reference": "Ferrari 12Cilindri specifications and Automobile Dimension body width",
        "source_cage": counts,
        "evaluated_faces": evaluated_faces,
        "mesh_objects_per_collection": {g.name: sum(o.type == "MESH" for o in g.objects) for g in groups},
        "nominal_mm": expected,
        "evaluated_mm": {k: round(v, 3) for k, v in measured.items()},
        "limits": "Reconstructed contours, overhang split, clearance, damping and flap angles. Tyres use nominal uncompressed diameters.",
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
