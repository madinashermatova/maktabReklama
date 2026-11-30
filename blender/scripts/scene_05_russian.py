"""Scene 5 — "Russian class" (film frames 900–1109, 7 s) → blender/scenes/s05_russian.blend

    "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --python blender/scripts/scene_05_russian.py [-- --fast]

User brief 2026-11-30. The camera emerges from scene 4's book portal (B, common/book_portal.py: the golden tunnel
dissolves from its far end toward the lens, the portal glow fades out by 918) into a
completely EMPTY Russian classroom — bare walls and floor, desaturated, cool and dim, a few dust motes; empty and waiting,
never ruined. A bright warm light beam sweeps across the room from the right-hand (window) wall to the left and colour flows
in behind it (a world-space colour/saturation mask driven by the sweep — not a global fade): burgundy wainscot and feature
panel, warm cream walls, dark walnut floor. Then, following the light from right to left, everything falls into place
with weight: walnut desks and chairs (heavy thuds, small vibration, settle; rows perfectly aligned), the teacher's desk,
the chalkboard slides down onto the wall and locks; the greeting and word list are written on it letter by letter in
chalk; Cyrillic alphabet cards drop onto their string and swing; a green-shaded desk lamp lands and switches on;
decorations: a bookcase of classic leather volumes (no titles), matryoshka dolls that bounce lightly (floral fronts, no
painted faces — CLAUDE.md), a birch-forest painting that swings once on its nail, pendant lights that drop on their
cords and sway. EXIT: V — the camera stays where it is, tilts up slightly, then makes one very fast 360° pitch turn
(common/vertical_flip.py); the cut to scene 6 is at the fastest, blurriest instant.

Falling motion is a physically based keyed simulation (not the Bullet solver, so the rows land perfectly aligned and
nothing can clip): ballistic fall under g from above the frame, restitution per mass class (lighter = bouncier), a small
pre-tilt that becomes a damped rocking on contact about the bottom-centre pivot (lifted so no corner ever goes below the
floor), a short contact vibration. Clearance is checked every frame in the build.

On-screen text (CLAUDE.md exception, user 2026-11-30 — board and alphabet cards only): asserted below.
--fast skips the probe bake.
"""

from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402
from common import book_portal as BP  # noqa: E402
from common import vertical_flip as VF  # noqa: E402

SCENE_ID = "s05_russian"
SD = C.get_scene_def(SCENE_ID)
F0, F1 = SD["from"], SD["end"]  # 900, 1109
CUT = F1 + 1  # first frame of scene 6
FAST = "--fast" in sys.argv
KIT = C.KIT_DIR / "school_kit.blend"
S05_TEX = C.ASSETS_DIR / "textures" / "s05"  # tools/s05_textures.py (no text, no faces)
FONT_HAND = C.ASSETS_DIR / "fonts" / "caveat" / "Caveat-Bold.ttf"  # SIL OFL, Cyrillic native (glyph check in docs/status.md)
FONT_PRINT = C.ASSETS_DIR / "fonts" / "Montserrat-Bold.ttf"  # SIL OFL, Cyrillic native
EVENTS_JSON = C.RENDERS_DIR / "_s05" / "events.json"
FRAMES = list(range(F0, F1 + 1))
G = 9.81 / 900.0  # gravity in m / frame²

RW, RD, RH = 9.0, 9.0, 3.2  # room: x 0…9 (windows at x = 9, camera right), y 0…9 (front wall + board at y = 9)

# beats
FADE_END = F0 + BP.GLOW_GONE  # 918: the portal glow has faded (tunnel open 905–913)
SWEEP0, SWEEP1 = 945, 990  # beat 2: the light sweep
TRACK_END = 1084
TILT0 = VF.tilt_start(CUT)  # 1087

# --------------------------------------------------------------------------- board text (CLAUDE.md exception, 2026-11-30)
DASH = "\u2014"
TITLE = "Добро пожаловать на урок русского языка!"
TITLE_LINES = ["Добро пожаловать", "на урок русского языка!"]
WORDS = [("Привет", "Salom"), ("Книга", "Kitob"), ("Друг", "Do\u2019st"), ("Школа", "Maktab")]
ALPHABET = ["Аа", "Бб", "Вв", "Гг", "Дд", "Ее", "Ёё", "Жж", "Зз", "Ии", "Йй", "Кк", "Лл", "Мм", "Нн", "Оо", "Пп",
            "Рр", "Сс", "Тт", "Уу", "Фф", "Хх", "Цц", "Чч", "Шш", "Щщ", "Ъъ", "Ыы", "Ьь", "Ээ", "Юю", "Яя"]
assert " ".join(TITLE_LINES) == TITLE == "Добро пожаловать на урок русского языка!"
assert [w for w, _ in WORDS] == ["Привет", "Книга", "Друг", "Школа"] and [u for _, u in WORDS] == ["Salom", "Kitob", "Do’st", "Maktab"]
assert all("\u0400" <= ch <= "\u04FF" for w, _ in WORDS for ch in w), "Russian words must be Cyrillic only"
assert all(ord(ch) < 128 or ch == "\u2019" for _, u in WORDS for ch in u), "Uzbek words: Latin + U+2019 only"
assert "".join(ALPHABET) == "".join(chr(c) + chr(c + 32) if c != 0x401 else "Ёё" for c in
                                    [0x410, 0x411, 0x412, 0x413, 0x414, 0x415, 0x401] + list(range(0x416, 0x430)))
assert len(ALPHABET) == 33

# --------------------------------------------------------------------------- scene + kit
C.reset_scene()
sc = C.setup_scene(SCENE_ID, samples=64)
sc.render.filepath = str(C.RENDERS_DIR / SCENE_ID / "####")

PIECES = ["wall_segment", "wall_window", "door_frame", "floor_area", "ceiling_panel", "skirting", "corner_post"]
with bpy.data.libraries.load(str(KIT), link=False) as (src, dst):
    dst.collections = [f"PIECE_{p}" for p in PIECES] + [f"LIGHT_{p}" for p in C.LIGHTING_PRESETS]
    dst.worlds = [w for w in src.worlds]
kit_root = bpy.data.collections.new("KIT_pieces")
sc.collection.children.link(kit_root)
for p in PIECES:
    kit_root.children.link(bpy.data.collections[f"PIECE_{p}"])
for p in C.LIGHTING_PRESETS:
    sc.collection.children.link(bpy.data.collections[f"LIGHT_{p}"])
bpy.context.view_layer.layer_collection.children["KIT_pieces"].exclude = True

room = bpy.data.collections.new("ROOM")
sc.collection.children.link(room)
fill_coll = bpy.data.collections.new("FILL")  # everything that falls into place
sc.collection.children.link(fill_coll)
ext_coll = bpy.data.collections.new("EXTERIOR")
sc.collection.children.link(ext_coll)


def inst(piece, loc, rot_z=0.0, name=None, coll=room):
    ob = bpy.data.objects.new(name or f"{piece}.inst", None)
    ob.instance_type = "COLLECTION"
    ob.instance_collection = bpy.data.collections[f"PIECE_{piece}"]
    ob.location = loc
    ob.rotation_euler = (0, 0, math.radians(rot_z))
    coll.objects.link(ob)
    return ob


# Kit wall: runs +X from its origin, interior face = local −Y side (build_kit.py).
for y in (0, 3, 6):  # right: three windows, interior faces −X (the light comes from here)
    inst("wall_window", (RW, y + 3, 0), -90)
    inst("skirting", (RW, y + 3, 0), -90)
for y, piece in ((0, "door_frame"), (3, "wall_segment"), (6, "wall_segment")):  # left, interior faces +X; door at the back
    inst(piece, (0, y, 0), 90)
    if piece == "wall_segment":
        inst("skirting", (0, y, 0), 90)
for x in (0, 3, 6):
    inst("wall_segment", (x, RD, 0), 0)  # front (board), interior faces −Y
    inst("skirting", (x, RD, 0), 0)
    inst("wall_segment", (x + 3, 0, 0), 180)  # back
    inst("skirting", (x + 3, 0, 0), 180)
for cx, cy in ((-0.2, RD), (-0.2, -0.2), (RW, -0.2), (RW, RD)):
    inst("corner_post", (cx, cy, 0))
for x in (0, 3, 6):
    for y in (0, 3, 6):
        inst("floor_area", (x, y, 0))
        inst("ceiling_panel", (x, y, RH))


class NB:
    """Tiny node-building helper for one node tree."""

    def __init__(self, nt):
        self.nt, self.N, self.L = nt, nt.nodes, nt.links

    def m(self, op, a, b=None, clamp=False):
        n = self.N.new("ShaderNodeMath")
        n.operation = op
        n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                self.L.new(v, n.inputs[i])
        return n.outputs[0]

    def mix(self, fac, a, b, blend="MIX"):
        n = self.N.new("ShaderNodeMix")
        n.data_type = "RGBA"
        n.blend_type = blend
        for sock, v in (("Factor", fac), ("A", a), ("B", b)):
            if isinstance(v, (int, float, tuple)):
                n.inputs[sock].default_value = v
            else:
                self.L.new(v, n.inputs[sock])
        return n.outputs["Result"]

    def link(self, a, b):
        self.L.new(a, b)


def ss(t):
    return C.smoothstep(t)


def ssr(t):
    return C.smootherstep(t)


def clamp01(t):
    return 0.0 if t < 0 else 1.0 if t > 1 else t


def fc_bake(idb, path, frames, values, index=-1, interp="LINEAR"):
    """Write one key per frame straight into the F-curve (much faster than keyframe_insert in a loop)."""
    idb.keyframe_insert(data_path=path, index=index, frame=frames[0])
    want = max(index, 0)
    fc = next(fc for fc in C.fcurves_of(idb) if fc.data_path == path and fc.array_index == want)
    kp = fc.keyframe_points
    while len(kp) > 1:
        kp.remove(kp[-1])
    kp.add(len(frames) - 1)
    co = []
    for f, v in zip(frames, values):
        co += [float(f), float(v)]
    kp.foreach_set("co", co)
    kp.foreach_set("handle_left", co)
    kp.foreach_set("handle_right", co)
    code = {"CONSTANT": 0, "LINEAR": 1}[interp]
    kp.foreach_set("interpolation", [code] * len(frames))
    fc.update()
    return fc


def bake_input(nt, node, input_name, values, frames=None):
    """Key one node input per frame (the F-curve lives on the node tree ID)."""
    idx = next(i for i, sk in enumerate(node.inputs) if sk.name == input_name)
    return fc_bake(nt, f'nodes["{node.name}"].inputs[{idx}].default_value', frames or FRAMES, values)


def bake_matrix(ob, frames, mats):
    """Location + quaternion per frame (quaternion kept continuous)."""
    ob.rotation_mode = "QUATERNION"
    locs = [m.to_translation() for m in mats]
    quats, prev = [], None
    for m in mats:
        q = m.to_quaternion()
        if prev is not None and prev.dot(q) < 0:
            q.negate()
        quats.append(q)
        prev = q
    for i in range(3):
        fc_bake(ob, "location", frames, [p[i] for p in locs], index=i)
    for i in range(4):
        fc_bake(ob, "rotation_quaternion", frames, [q[i] for q in quats], index=i)


def bake_visibility(ob, frames, visible):
    fc_bake(ob, "hide_render", frames, [0 if v else 1 for v in visible], interp="CONSTANT")
    fc_bake(ob, "hide_viewport", frames, [0 if v else 1 for v in visible], interp="CONSTANT")


# --------------------------------------------------------------------------- the colour sweep (beat 2)
# sweep_x(f): world-space x of the colour front. Everything right of it (x > sweep_x) has its own colour; everything left
# of it is still the desaturated, cool "waiting" version. One shared node group, keyed once → every material follows it.
SW_START, SW_END = RW + 0.9, -0.9


def sweep_x(f):
    return SW_START + (SW_END - SW_START) * ssr((f - SWEEP0) / (SWEEP1 - SWEEP0))


def sweep_pass_frame(x):
    """First frame at which the colour front has passed x (the light has reached it)."""
    for f in range(SWEEP0 - 1, SWEEP1 + 2):
        if sweep_x(f) < x:
            return f
    return SWEEP1


reveal = bpy.data.node_groups.new("S05_reveal", "ShaderNodeTree")
reveal.interface.new_socket("Color", in_out="INPUT", socket_type="NodeSocketColor")
reveal.interface.new_socket("Color", in_out="OUTPUT", socket_type="NodeSocketColor")
_rb = NB(reveal)
_gi, _go = _rb.N.new("NodeGroupInput"), _rb.N.new("NodeGroupOutput")
_geo = _rb.N.new("ShaderNodeNewGeometry")
_sep = _rb.N.new("ShaderNodeSeparateXYZ")
_rb.link(_geo.outputs["Position"], _sep.inputs[0])
_val = _rb.N.new("ShaderNodeValue")
_val.name = "sweep"
_val.outputs[0].default_value = SW_START
_nz = _rb.N.new("ShaderNodeTexNoise")  # organic, flowing front (not a ruler line)
_nz.inputs["Scale"].default_value = 0.9
_nz.inputs["Detail"].default_value = 3.0
_rb.link(_geo.outputs["Position"], _nz.inputs["Vector"])
_front = _rb.m("ADD", _sep.outputs["X"], _rb.m("MULTIPLY", _rb.m("SUBTRACT", _nz.outputs["Fac"], 0.5), 1.1))
_mask_lin = _rb.m("ADD", _rb.m("DIVIDE", _rb.m("SUBTRACT", _front, _val.outputs[0]), 0.9), 0.5, clamp=True)
_mask = _rb.m("MULTIPLY", _rb.m("MULTIPLY", _mask_lin, _mask_lin), _rb.m("SUBTRACT", 3.0, _rb.m("MULTIPLY", _mask_lin, 2.0)))
_bw = _rb.N.new("ShaderNodeRGBToBW")
_rb.link(_gi.outputs[0], _bw.inputs[0])
_cool = _rb.N.new("ShaderNodeCombineColor")
_flat = _rb.m("ADD", 0.16, _rb.m("MULTIPLY", _bw.outputs[0], 0.62))  # flattened grey: bare surfaces, no black slabs
for i, k in enumerate((0.84, 0.89, 0.98)):  # desaturated, slightly cool: "empty and waiting"
    _rb.link(_rb.m("MULTIPLY", _flat, k), _cool.inputs[i])
_rb.link(_rb.mix(_mask, _cool.outputs[0], _gi.outputs[0]), _go.inputs[0])
fc_bake(reveal, 'nodes["sweep"].outputs[0].default_value', FRAMES, [sweep_x(f) for f in FRAMES])

# --------------------------------------------------------------------------- materials


def principled(name, color, metallic=0.0, rough=0.5, **extra):
    m = bpy.data.materials.new(name)
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = color if len(color) == 4 else tuple(color) + (1.0,)
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Roughness"].default_value = rough
    for k, v in extra.items():
        key = k.replace("_", " ")
        if key in p.inputs:
            p.inputs[key].default_value = v
    return m


def img(path):
    return bpy.data.images.load(str(path), check_existing=True)


WALNUT = C.hex_rgba("#4A3022")
BURGUNDY = C.hex_rgba("#5E1A26")
CREAM = C.hex_rgba("#E3D5BE")


def walnut_material(name="S05_walnut", base="#4A3022", rough=0.42, coat=0.25):
    """Dark walnut with a fine stretched grain (object space, along local X)."""
    m = principled(name, C.hex_rgba(base), rough=rough, Coat_Weight=coat, Coat_Roughness=0.25)
    b = NB(m.node_tree)
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    tc = b.N.new("ShaderNodeTexCoord")
    mp = b.N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (2.0, 40.0, 40.0)
    b.link(tc.outputs["Object"], mp.inputs["Vector"])
    nz = b.N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 4.0
    nz.inputs["Detail"].default_value = 8.0
    nz.inputs["Distortion"].default_value = 0.6
    b.link(mp.outputs[0], nz.inputs["Vector"])
    c_dark = tuple(v * 0.62 for v in C.hex_rgba(base)[:3]) + (1.0,)
    c_light = tuple(min(1.0, v * 1.35) for v in C.hex_rgba(base)[:3]) + (1.0,)
    b.link(b.mix(nz.outputs["Fac"], c_dark, c_light), p.inputs["Base Color"])
    return m


M_walnut = walnut_material()
M_walnut_dark = walnut_material("S05_walnut_dark", "#3A2419")
M_graphite = principled("S05_graphite_steel", C.hex_rgba("#2E3135"), metallic=0.6, rough=0.45)
M_brass = principled("S05_brass", C.hex_rgba("#B8924A"), metallic=1.0, rough=0.28)
M_black = principled("S05_black_cord", C.hex_rgba("#16171A"), rough=0.6)
M_card = principled("S05_card_paper", C.hex_rgba("#F4EEDF"), rough=0.75)
M_burgundy_satin = principled("S05_burgundy_satin", BURGUNDY, rough=0.45, Coat_Weight=0.2)
M_slate = None  # chalkboard (built below)

# walls: warm cream above a burgundy wainscot (world z < 0.80) + a burgundy feature panel behind the board
M_wall = bpy.data.materials.new("S05_wall")
_wb = NB(M_wall.node_tree)
_wp = next(n for n in M_wall.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
_wp.inputs["Roughness"].default_value = 0.82
_wg = _wb.N.new("ShaderNodeNewGeometry")
_ws = _wb.N.new("ShaderNodeSeparateXYZ")
_wb.link(_wg.outputs["Position"], _ws.inputs[0])
_low = _wb.m("LESS_THAN", _ws.outputs["Z"], 0.80)
_front = _wb.m("GREATER_THAN", _ws.outputs["Y"], RD - 0.25)
_panel_x = _wb.m("MULTIPLY", _wb.m("GREATER_THAN", _ws.outputs["X"], 2.05), _wb.m("LESS_THAN", _ws.outputs["X"], 6.95))
_panel = _wb.m("MULTIPLY", _wb.m("MULTIPLY", _front, _panel_x), _wb.m("LESS_THAN", _ws.outputs["Z"], 2.38))
_panel_on = _wb.N.new("ShaderNodeValue")  # keyed below: 0 while the room is empty (user fix 2026-11-30)
_panel_on.name = _panel_on.label = "panel_on"
_is_burg = _wb.m("MAXIMUM", _low, _wb.m("MULTIPLY", _panel, _panel_on.outputs[0]))
_wn = _wb.N.new("ShaderNodeTexNoise")  # very soft paint variation
_wn.inputs["Scale"].default_value = 1.5
_wb.link(_wg.outputs["Position"], _wn.inputs["Vector"])
_cream = _wb.mix(_wb.m("MULTIPLY", _wn.outputs["Fac"], 0.25), CREAM, C.hex_rgba("#D9C8AC"))
_burg = _wb.mix(_wb.m("MULTIPLY", _wn.outputs["Fac"], 0.3), BURGUNDY, C.hex_rgba("#4E1520"))
_wb.link(_wb.mix(_is_burg, _cream, _burg), _wp.inputs["Base Color"])

# floor: warm dark walnut planks 1.2 × 0.15 m, satin lacquer (soft window reflections, never a mirror)
M_floor = bpy.data.materials.new("S05_floor_walnut")
_fb = NB(M_floor.node_tree)
_fp = next(n for n in M_floor.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
_fp.inputs["Roughness"].default_value = 0.34
_fp.inputs["Coat Weight"].default_value = 0.35
_fp.inputs["Coat Roughness"].default_value = 0.18
_fg = _fb.N.new("ShaderNodeNewGeometry")
_fm = _fb.N.new("ShaderNodeMapping")
_fm.inputs["Scale"].default_value = (0.5 / 1.2, 0.25 / 0.15, 1.0)
_fb.link(_fg.outputs["Position"], _fm.inputs["Vector"])
_brick = _fb.N.new("ShaderNodeTexBrick")
_brick.inputs["Scale"].default_value = 1.0
_brick.inputs["Mortar Size"].default_value = 0.0018
_brick.inputs["Color1"].default_value = C.hex_rgba("#563726")
_brick.inputs["Color2"].default_value = C.hex_rgba("#6A4630")
_brick.inputs["Mortar"].default_value = C.hex_rgba("#3A2518")
_brick.inputs["Bias"].default_value = 0.0
_brick.offset = 0.37
_fb.link(_fm.outputs[0], _brick.inputs["Vector"])
_fgm = _fb.N.new("ShaderNodeMapping")
_fgm.inputs["Scale"].default_value = (1.5, 30.0, 1.0)
_fb.link(_fg.outputs["Position"], _fgm.inputs["Vector"])
_fgn = _fb.N.new("ShaderNodeTexNoise")
_fgn.inputs["Scale"].default_value = 3.0
_fgn.inputs["Detail"].default_value = 8.0
_fb.link(_fgm.outputs[0], _fgn.inputs["Vector"])
_fb.link(_fb.mix(_fb.m("MULTIPLY", _fgn.outputs["Fac"], 0.55), _brick.outputs["Color"], C.hex_rgba("#2E1C12"), blend="MULTIPLY"),
         _fp.inputs["Base Color"])

for me_name, mat in (("floor_area", M_floor), ("skirting", M_walnut), ("door_skirting", M_walnut)):
    me = next((o.data for o in bpy.data.objects if o.type == "MESH" and o.name.split(".")[0] == me_name), None)
    if me is not None:
        for i in range(len(me.materials)):
            me.materials[i] = mat
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.split(".")[0] in ("wall_window", "wall_segment", "door_wall", "corner_post"):
        for i, m in enumerate(o.data.materials):
            if m is not None and m.name.startswith("KIT_wall_paint"):
                o.data.materials[i] = M_wall

# --------------------------------------------------------------------------- geometry helpers


def new_obj(name, bm, mats, parent=None, coll=room, smooth=False, bevel=0.0, seg=2):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    if smooth:
        for poly in me.polygons:
            poly.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    if bevel:
        bv = ob.modifiers.new("bevel", "BEVEL")
        bv.width, bv.segments, bv.limit_method = bevel, seg, "ANGLE"
        ob.modifiers.new("wn", "WEIGHTED_NORMAL")
    return ob


def box(bm, x0, x1, y0, y1, z0, z1, mat=0, uv=None):
    """Axis-aligned box; uv="spine" writes v = 0 … 1 bottom → top (u along x) for the book bands."""
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r["verts"]:
        v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0), (z0 + z1) / 2 + v.co.z * (z1 - z0)))
    faces = {f for v in r["verts"] for f in v.link_faces}
    for f in faces:
        f.material_index = mat
    if uv == "spine":
        uvl = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
        for f in faces:
            for loop in f.loops:
                co = loop.vert.co
                loop[uvl].uv = ((co.y - y0) / max(1e-6, y1 - y0), (co.z - z0) / max(1e-6, z1 - z0))
    return bm


def cyl(bm, r, z0, z1, c=(0, 0), seg=32, mat=0, r2=None, axis="Z"):
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=z1 - z0)
    for v in res["verts"]:
        v.co.z += (z0 + z1) / 2
        if axis == "X":
            v.co = Vector((v.co.z, v.co.y, -v.co.x))
        elif axis == "Y":
            v.co = Vector((v.co.x, v.co.z, -v.co.y))
        v.co += Vector((c[0], c[1], 0)) if axis == "Z" else Vector((0, 0, 0))
    for f in {f for v in res["verts"] for f in v.link_faces}:
        f.material_index = mat
    return res["verts"]


def lathe(bm, profile, seg=48, mat=0, uv=True):
    """Revolve [(r, z), …] (bottom → top) about Z. UV: u around (front −Y at u = 0.5), v = z / zmax."""
    zmax = max(z for _, z in profile)
    rings = []
    for (r, z) in profile:
        ring = []
        for k in range(seg + 1):
            a = 2 * math.pi * k / seg - math.pi / 2 - math.pi  # k = seg/2 → angle −π/2 → faces −Y
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)
    uvl = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    for j in range(len(rings) - 1):
        for k in range(seg):
            f = bm.faces.new((rings[j][k], rings[j][k + 1], rings[j + 1][k + 1], rings[j + 1][k]))
            f.material_index = mat
            for loop, (kk, jj) in zip(f.loops, ((k, j), (k + 1, j), (k + 1, j + 1), (k, j + 1))):
                loop[uvl].uv = (kk / seg, profile[jj][1] / zmax)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)


# --------------------------------------------------------------------------- dado rail (part of the walls)
bm = bmesh.new()
box(bm, 0.0, RW, RD - 0.022, RD, 0.775, 0.835)  # front
box(bm, 0.0, RW, 0.0, 0.022, 0.775, 0.835)  # back
box(bm, RW - 0.022, RW, 0.0, RD, 0.775, 0.835)  # right (under the sills at 0.90)
box(bm, 0.0, 0.022, 3.0, RD, 0.775, 0.835)  # left (the door module at the back has none)
new_obj("dado_rail", bm, [M_walnut], bevel=0.004)

# --------------------------------------------------------------------------- lighting: cool, dim and empty → warm late morning
C.apply_lighting_preset("day_interior")
SUN = next(o for o in bpy.data.collections["LIGHT_day_interior"].objects if o.type == "LIGHT" and o.data.type == "SUN")
SUN.data.temperature = 5000
SUN.data.angle = math.radians(1.5)
SUN.data.volume_factor = 1.0
C.set_sun_direction(SUN, 36.0, -18.0)  # late-morning sun through the right-hand windows, slightly from behind
bpy.context.view_layer.update()
SUN_DIR = (SUN.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
WORLD_BG = [n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND"]
WORLD_BG0 = [n.inputs["Strength"].default_value for n in WORLD_BG]
for key in ("downlight", "ledstrip"):  # the ceiling lights stay off: daylight + lamps only
    bpy.data.lights[f"KIT_{key}"].energy = 0.0
    em = next(n for n in bpy.data.materials[f"KIT_{key}_emit"].node_tree.nodes if n.type == "EMISSION")
    em.inputs["Strength"].default_value = 0.0
for ob in bpy.data.collections["LIGHT_day_interior"].all_objects:
    if ob.type == "LIGHT" and ob is not SUN:
        ob.data.energy *= 0.5
        ob.data.volume_factor = 0.0


def light_obj(name, kind, loc, rot=(0, 0, 0), coll=room, **props):
    ld = bpy.data.lights.new(name, kind)
    for k, v in props.items():
        setattr(ld, k, v)
    ld.volume_factor = props.get("volume_factor", 0.0)
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    ob.rotation_euler = rot
    coll.objects.link(ob)
    return ob


WIN_SKY = []
for k_, yc in enumerate((1.5, 4.5, 7.5)):  # soft sky light through each window (cool and dim while the room waits)
    wo = light_obj(f"S05_window_sky_{k_}", "AREA", (RW - 0.16, yc, 1.9), (0.0, math.radians(90), 0.0),
                   shape="RECTANGLE", size=2.3, size_y=1.9, use_temperature=True, shadow_maximum_resolution=0.05)
    WIN_SKY.append(wo)
cool_fill = light_obj("S05_cool_fill", "AREA", (4.5, 3.0, RH - 0.05), (0, 0, 0), shape="RECTANGLE", size=7.0, size_y=5.0,
                      use_temperature=True, temperature=9000, shadow_maximum_resolution=0.1)

# the light beam: a bright warm spot from the top of the right-hand wall, sweeping across the room to the left wall
beam_target = bpy.data.objects.new("S05_beam_target", None)
room.objects.link(beam_target)
beam = light_obj("S05_beam", "SPOT", (RW - 0.35, 4.3, 2.85), use_temperature=True, temperature=3900,
                 spot_size=math.radians(62), spot_blend=0.75, shadow_soft_size=0.25, volume_factor=1.0)
beam.data.volume_factor = 1.0
tc_ = beam.constraints.new("TRACK_TO")
tc_.target = beam_target
tc_.track_axis = "TRACK_NEGATIVE_Z"
tc_.up_axis = "UP_Y"


def beam_aim(f):
    """Beam target: the floor at the right-hand wall → across the floor → up the left wall (just ahead of the front)."""
    x = sweep_x(f) - 0.4
    z = 0.0 if x > 1.2 else (1.2 - x) * 1.1
    return Vector((max(-0.2, x), 4.9, min(2.2, z)))


for i in range(3):
    fc_bake(beam_target, "location", FRAMES, [beam_aim(f)[i] for f in FRAMES], index=i)


def env(f):
    """0 = empty, cool and dim; 1 = warm late morning (follows the sweep, a little behind its centre)."""
    return ssr((f - SWEEP0 - 6) / (SWEEP1 - SWEEP0 + 4))


fc_bake(beam.data, "energy", FRAMES, [9000.0 * ss((f - SWEEP0 + 4) / 8) * (1 - ss((f - SWEEP1 + 2) / 16)) for f in FRAMES])
fc_bake(SUN.data, "energy", FRAMES, [0.25 + 7.5 * env(f) for f in FRAMES])
fc_bake(cool_fill.data, "energy", FRAMES, [430.0 * (1 - env(f)) + 10.0 for f in FRAMES])  # beat 1: readable cool grey (user fix)
for wo in WIN_SKY:
    fc_bake(wo.data, "energy", FRAMES, [130.0 * (1 - env(f)) + 130.0 * env(f) for f in FRAMES])
    fc_bake(wo.data, "temperature", FRAMES, [8800 - 2600 * env(f) for f in FRAMES])
for n, s0 in zip(WORLD_BG, WORLD_BG0):
    bake_input(sc.world.node_tree, n, "Strength", [s0 * (0.25 + 0.45 * env(f)) for f in FRAMES])

EXPOSURE = BP.EXPOSURE
sc.view_settings.exposure = EXPOSURE
sc.view_settings.look = BP.LOOK  # AgX – Medium High Contrast (same as scene 4; B hand-off)

# thin room haze: makes the beam and the sun shafts visible (only the beam and the sun light it)
ee = sc.eevee
for prop, val in (("volumetric_tile_size", "4"), ("volumetric_samples", 64), ("volumetric_start", 0.05),
                  ("volumetric_end", 14.0), ("use_volumetric_shadows", True), ("volumetric_shadow_samples", 16),
                  ("volumetric_light_clamp", 0.0)):
    try:
        setattr(ee, prop, val)
    except (AttributeError, TypeError):
        pass
haze_m = bpy.data.materials.new("S05_air_haze")
haze_m.node_tree.nodes.clear()
_hb = NB(haze_m.node_tree)
_pv = _hb.N.new("ShaderNodeVolumePrincipled")
_pv.inputs["Color"].default_value = (1.0, 0.97, 0.92, 1)
_pv.inputs["Anisotropy"].default_value = 0.45
_pv.inputs["Density"].default_value = 0.012
_pv.name = "haze"
_vo = _hb.N.new("ShaderNodeOutputMaterial")
_hb.link(_pv.outputs[0], _vo.inputs["Volume"])
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1.0)
haze = new_obj("S05_air_haze", bm, [haze_m])
haze.location = (RW / 2, RD / 2, RH / 2)
haze.scale = (RW - 0.04, RD - 0.04, RH - 0.02)
haze.visible_shadow = False
bake_input(haze_m.node_tree, _pv, "Density",
        [0.004 + 0.010 * ss((f - SWEEP0 + 2) / 10) * (1 - 0.6 * ss((f - SWEEP1) / 30)) for f in FRAMES])

# --------------------------------------------------------------------------- the camera
rig, cam, focus = C.make_camera_rig("RIG_S05", lens=35.0, location=(6.3, 0.6, 1.4), rotation=(math.radians(85), 0, 0), fstop=2.8)
cam.data.clip_start = 0.005
cam.data.dof.aperture_blades = 7
B_SPEED = C.HANDOFF_TYPES["B"]["speed"]
HOLD = 6


def dir_yp(yaw_deg, pitch_deg):
    """View direction: yaw positive = to the right (+X), pitch positive = up."""
    y, p = math.radians(yaw_deg), math.radians(pitch_deg)
    return Vector((math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p)))


def rig_euler(d: Vector):
    """Rig rotation: pitch about X (0 = straight down, 90° = horizontal), yaw about Z (0 = +Y)."""
    return (math.atan2(math.hypot(d.x, d.y), -d.z), 0.0, math.atan2(-d.x, d.y))


def hermite(p0, m0, p1, m1, t):
    h00, h10 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t
    h01, h11 = -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
    return p0 * h00 + m0 * h10 + p1 * h01 + m1 * h11


YAW_E, PITCH_E = 14.0, -5.0  # ENTRY: emerging from the page, a little high, looking slightly right and down
YAW_L, PITCH_L = 11.0, -2.5  # landed: low, level-ish, the right-hand windows in frame (where the light comes from)
YAW_T = 6.3  # end of the track (left aisle): the board and the card row centred
P_E = Vector((5.90, 0.58, 1.44))
D_E = dir_yp(YAW_E, PITCH_E)
ENTRY_END = F0 + HOLD  # 906
P_ENTRY_END = P_E + D_E * (B_SPEED * (ENTRY_END - F0 + 1))
LAND = 950
P_L = Vector((5.62, 0.80, 1.27))  # right aisle (between the desk columns at x 4.5 and 6.75)
V_L = Vector((-0.009, 0.0, 0.0))  # metres per frame: the lateral track to the left has begun
P_T = Vector((3.38, 0.80, 1.28))  # left aisle (between the columns at x 2.25 and 4.5); raised + back (user fix 2026-11-30)


def cam_pos(f):
    if f <= ENTRY_END:
        return P_E + D_E * (B_SPEED * (f - F0 + 1))
    if f <= LAND:
        n = LAND - ENTRY_END
        return hermite(P_ENTRY_END, D_E * (B_SPEED * n), P_L, V_L * n, (f - ENTRY_END) / n)
    if f <= TRACK_END:
        n = TRACK_END - LAND
        return hermite(P_L, V_L * n, P_T, Vector((0, 0, 0)), (f - LAND) / n)
    return P_T.copy()


def cam_yaw_pitch(f):
    if f <= ENTRY_END:
        return YAW_E, PITCH_E
    u = ssr((f - ENTRY_END) / (LAND + 6 - ENTRY_END))
    yaw = YAW_E + (YAW_L - YAW_E) * u
    pitch = PITCH_E + (PITCH_L - PITCH_E) * u
    yaw += (YAW_T - YAW_L) * ssr((f - LAND) / (TRACK_END - LAND))
    return yaw, pitch


def cam_dir(f):
    return dir_yp(*cam_yaw_pitch(f))


def cam_euler(f):
    """Level view + the V hand-off pitch (tilt-up, then the 360° turn about the camera's own horizontal axis)."""
    e = rig_euler(cam_dir(f))
    return (e[0] + math.radians(VF.pitch_offset(f, CUT)), e[1], e[2])


CAM_P = {f: cam_pos(f) for f in FRAMES}
CAM_E = {f: cam_euler(f) for f in FRAMES}
CAM_M = {f: Matrix.Translation(CAM_P[f]) @ Euler(CAM_E[f]).to_matrix().to_4x4() for f in FRAMES}
for f in FRAMES:
    if f >= TILT0 - 1:
        assert (CAM_P[f] - P_T).length < 1e-9, "V exit: the camera position is fixed (no rise, no move)"

body = [f for f in FRAMES if f > ENTRY_END]
for i in range(3):
    fc_bake(rig, "location", body, [CAM_P[f][i] for f in body], index=i)
    fc_bake(rig, "rotation_euler", body, [CAM_E[f][i] for f in body], index=i)


def anchor(name, pos, d):
    a = bpy.data.objects.new(name, None)
    a.location = pos
    a.rotation_euler = rig_euler(d)
    room.objects.link(a)
    return a


entry_anchor = anchor("ENTRY_ANCHOR_B", P_E, D_E)
exit_anchor = anchor("EXIT_ANCHOR_V", P_T, dir_yp(YAW_T, PITCH_L))  # level pose at the exit position (scene 6 ends level)
bpy.context.view_layer.update()
C.key_handoff(rig, cam, SCENE_ID, "ENTRY", entry_anchor)
C.set_lens(cam, VF.LENS, frame=F1)  # 35 mm throughout (B entry lens = V lens)
for f in range(F0, ENTRY_END + 1):
    sc.frame_set(f)
    assert (rig.matrix_world.translation - CAM_P[f]).length < 1e-4, f"B entry pose mismatch at {f}"


def to_cam_space(f, w):
    v = CAM_M[f].inverted() @ w
    return Vector((v.x, v.y, -v.z))  # x right, y up, z forward distance


TAN_H = 18.0 / 35.0  # half sensor width / lens
TAN_V = TAN_H * 9 / 16


def in_view(f, w, margin=0.0):
    p = to_cam_space(f, w)
    if p.z <= 0.01:
        return False
    return abs(p.x / p.z) < TAN_H + margin and abs(p.y / p.z) < TAN_V + margin


# --------------------------------------------------------------------------- book portal exit (B entry, user 2026-11-30)
# Keyed from scene 4's crossing frame (895) so frame 899 of this file can be test-rendered against scene 4's 899.
P_FRAMES = list(range(F0 + BP.CROSS, FADE_END + 3))
PORTAL = BP.build(cam, room, P_FRAMES, cut=F0)
BP.key_look(sc, cam, P_FRAMES, cut=F0)
# the last of the portal glow on the room as the tunnel opens: a warm light at the lens, fading out by FADE_END
pg_l = bpy.data.lights.new("S05_portal_glow", "POINT")
pg_l.color = (1.0, 0.66, 0.30)
pg_l.shadow_soft_size = 0.3
pg_l.volume_factor = 0.0
pg_o = bpy.data.objects.new("S05_portal_glow", pg_l)
pg_o.parent = cam
pg_o.location = (0.0, 0.05, 0.1)
room.objects.link(pg_o)
fc_bake(pg_l, "energy", P_FRAMES, [60.0 * (1 - ss((f - F0 - BP.OPEN0) / (BP.GLOW_GONE - BP.OPEN0))) for f in P_FRAMES])

EVENTS = [dict(frame=F0, kind="portal_tunnel", since=F0 + BP.CROSS), dict(frame=F0 + BP.OPEN0, kind="portal_opens"),
          dict(frame=F0 + BP.OPEN1, kind="portal_open"), dict(frame=FADE_END, kind="portal_glow_gone")]

# --------------------------------------------------------------------------- falling: physically based keyed simulation
FILL = []  # dict(ob, kind, land, …) — for the clearance checks and events


def bounce_profile(h, e, t_land):
    """Vertical offset above the rest height for f ≥ t_land: decreasing parabolic hops (restitution e)."""
    hops = []
    v = e * math.sqrt(2 * G * h)
    t = float(t_land)
    while v > 0.0035:  # hops below ~0.6 mm are not rendered
        dur = 2 * v / G
        hops.append((t, v, dur))
        t += dur
        v *= e
    return hops, t


def drop_motion(f, t_land, h, e, rock0, rock_hz, rock_tau, vib=0.0):
    """→ (dz, tilt) for frame f. dz: height above rest; tilt: rocking angle (rad) about the object's rock axis."""
    t_fall = math.sqrt(2 * h / G)
    t0 = t_land - t_fall
    if f < t0:
        return None
    if f <= t_land:
        dt = f - t0
        return h - 0.5 * G * dt * dt, rock0
    hops, t_rest = bounce_profile(h, e, t_land)
    dz = 0.0
    for (ts, v, dur) in hops:
        if ts <= f < ts + dur:
            dt = f - ts
            dz = v * dt - 0.5 * G * dt * dt
    dt = (f - t_land) / 30.0
    tilt = rock0 * math.exp(-dt / rock_tau) * math.cos(2 * math.pi * rock_hz * dt)
    if vib:
        dz += vib * math.exp(-dt / 0.06) * abs(math.sin(2 * math.pi * 22 * dt))
    return dz, tilt


def drop_track(ob, final: Matrix, t_land, h, e, rock0, rock_axis: Vector, half_extent, rock_hz=4.0, rock_tau=0.10,
               vib=0.0, kind="drop", heavy=False, frames=FRAMES):
    """Bake a fall onto rest pose `final` (object origin = bottom centre). The rocking is about a horizontal axis through
    the bottom centre; the object is lifted by half_extent·sin|tilt| so its lowest edge never goes below the rest plane."""
    mats, vis = [], []
    axis = rock_axis.normalized()
    for f in frames:
        r = drop_motion(f, t_land, h, e, rock0, rock_hz, rock_tau, vib)
        if r is None:
            mats.append(final.copy())
            vis.append(False)
            continue
        dz, tilt = r
        lift = half_extent * math.sin(abs(tilt))
        M = Matrix.Translation(final.to_translation() + Vector((0, 0, dz + lift))) @ Matrix.Rotation(tilt, 4, axis) @ \
            final.to_3x3().to_4x4()
        mats.append(M)
        vis.append(True)
    bake_matrix(ob, frames, mats)
    for o in [ob] + list(ob.children_recursive):
        bake_visibility(o, frames, vis)
    info = dict(ob=ob, kind=kind, land=t_land, h=h, t0=t_land - math.sqrt(2 * h / G), heavy=heavy, mats=dict(zip(frames, mats)),
                vis=dict(zip(frames, vis)))
    FILL.append(info)
    EVENTS.append(dict(frame=int(round(t_land)), kind=f"land_{kind}", object=ob.name, heavy=heavy, height=round(h, 2)))
    return info


def _rel_matrix(root, o):
    """Transform of descendant o in root's space (parenting in this file never uses a parent inverse)."""
    M = Matrix.Identity(4)
    while o is not root:
        M = o.matrix_basis @ M
        o = o.parent
    return M


_VCACHE = {}


def local_points(ob):
    """All mesh vertices of ob and its mesh descendants, in ob's local space (numpy N×4, cached)."""
    import numpy as np

    if ob.name not in _VCACHE:
        parts = []
        for o in [ob] + list(ob.children_recursive):
            if o.type != "MESH" or len(o.data.vertices) == 0:
                continue
            a = np.empty(len(o.data.vertices) * 3)
            o.data.vertices.foreach_get("co", a)
            a = np.c_[a.reshape(-1, 3), np.ones(len(o.data.vertices))]
            R_ = np.array(_rel_matrix(ob, o))
            parts.append(a @ R_.T)
        _VCACHE[ob.name] = np.vstack(parts)
    return _VCACHE[ob.name]


def world_bbox(ob, M=None):
    """World AABB of ob's real vertices (incl. mesh descendants) under its matrix M (default: current)."""
    import numpy as np

    M = M if M is not None else ob.matrix_world
    w = local_points(ob) @ np.array(M).T
    mn, mx = w[:, :3].min(axis=0), w[:, :3].max(axis=0)
    return (mn[0], mx[0], mn[1], mx[1], mn[2], mx[2])


def drop_height_for(ob_bbox_rest, t_land_guess, min_h=0.6, e_frames=24):
    """Smallest drop height that starts the object fully above the frame (never pops into view)."""
    x0, x1, y0, y1, z0, z1 = ob_bbox_rest
    h = min_h
    while h < 6.0:
        t0 = int(math.floor(t_land_guess - math.sqrt(2 * h / G)))
        f = max(F0, t0)
        ok = True
        for x in (x0, x1):
            for y in (y0, y1):
                for z in (z0, z1):
                    if in_view(f, Vector((x, y, z + h)), margin=0.02):
                        ok = False
        if ok:
            return h + 0.05
        h += 0.05
    return h


def place(ob, loc, yaw_deg=0.0):
    return Matrix.Translation(loc) @ Matrix.Rotation(math.radians(yaw_deg), 4, "Z")


# --------------------------------------------------------------------------- furniture meshes (shared by the copies)
DESK_W, DESK_D, DESK_H = 1.30, 0.50, 0.76
CHAIR_W, CHAIR_D = 0.42, 0.42


def desk_mesh():
    bm = bmesh.new()
    box(bm, -DESK_W / 2, DESK_W / 2, -DESK_D / 2, DESK_D / 2, DESK_H - 0.032, DESK_H, mat=0)  # walnut top
    box(bm, -DESK_W / 2 + 0.03, DESK_W / 2 - 0.03, DESK_D / 2 - 0.035, DESK_D / 2 - 0.017, 0.34, DESK_H - 0.032, mat=0)  # front panel
    for sx in (-1, 1):  # side frames: graphite square tube, two legs + top rail + foot rail each side
        x = sx * (DESK_W / 2 - 0.045)
        for sy in (-1, 1):
            box(bm, x - 0.0175, x + 0.0175, sy * (DESK_D / 2 - 0.04) - 0.0175, sy * (DESK_D / 2 - 0.04) + 0.0175, 0.0, DESK_H - 0.032, mat=1)
        box(bm, x - 0.0175, x + 0.0175, -DESK_D / 2 + 0.04, DESK_D / 2 - 0.04, DESK_H - 0.07, DESK_H - 0.035, mat=1)
        box(bm, x - 0.0175, x + 0.0175, -DESK_D / 2 + 0.04, DESK_D / 2 - 0.04, 0.05, 0.085, mat=1)
    box(bm, -DESK_W / 2 + 0.07, DESK_W / 2 - 0.07, -DESK_D / 2 + 0.06, DESK_D / 2 - 0.04, DESK_H - 0.19, DESK_H - 0.18, mat=1)  # book shelf
    for sx in (-1, 1):  # rubber glides
        for sy in (-1, 1):
            box(bm, sx * (DESK_W / 2 - 0.045) - 0.02, sx * (DESK_W / 2 - 0.045) + 0.02, sy * (DESK_D / 2 - 0.04) - 0.02,
                sy * (DESK_D / 2 - 0.04) + 0.02, 0.0, 0.008, mat=2)
    me = bpy.data.meshes.new("S05_desk")
    bm.to_mesh(me)
    bm.free()
    for m in (M_walnut, M_graphite, M_black):
        me.materials.append(m)
    return me


def chair_mesh():
    bm = bmesh.new()
    box(bm, -CHAIR_W / 2, CHAIR_W / 2, -CHAIR_D / 2, CHAIR_D / 2, 0.435, 0.455, mat=0)  # seat
    box(bm, -CHAIR_W / 2 + 0.01, CHAIR_W / 2 - 0.01, -CHAIR_D / 2 + 0.005, -CHAIR_D / 2 + 0.025, 0.62, 0.84, mat=0)  # back (−Y)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (CHAIR_W / 2 - 0.03), sy * (CHAIR_D / 2 - 0.03)
            box(bm, x - 0.011, x + 0.011, y - 0.011, y + 0.011, 0.0, 0.435, mat=1)
        x = sx * (CHAIR_W / 2 - 0.03)
        box(bm, x - 0.011, x + 0.011, -CHAIR_D / 2 + 0.008, -CHAIR_D / 2 + 0.03, 0.435, 0.80, mat=1)  # back posts
        box(bm, x - 0.011, x + 0.011, -CHAIR_D / 2 + 0.03, CHAIR_D / 2 - 0.03, 0.12, 0.14, mat=1)
    me = bpy.data.meshes.new("S05_chair")
    bm.to_mesh(me)
    bm.free()
    for m in (M_walnut, M_graphite):
        me.materials.append(m)
    return me


ME_DESK, ME_CHAIR = desk_mesh(), chair_mesh()


def mesh_obj(name, me, coll=fill_coll, bevel=0.003):
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    if bevel:
        bv = ob.modifiers.new("bevel", "BEVEL")
        bv.width, bv.segments, bv.limit_method = bevel, 2, "ANGLE"
    return ob


# --------------------------------------------------------------------------- the schedule (right → left, after the light)
DESK_X = (6.75, 4.5, 2.25)  # columns right → left
DESK_Y = (6.8, 5.5, 4.2, 2.9)  # rows front → back
CHAIR_DY = -0.50  # chair front edge 4 cm behind the desk
LAND_DESK = {6.75: (976, 979, 982, 985), 4.5: (989, 992, 995, 998), 2.25: (1001, 1004, 1007, 1010)}
CHAIR_LAG = 5

rnd = random.Random(505)


def check_after_light(x, t_land, what):
    fp = sweep_pass_frame(x)
    assert t_land >= fp + 4, f"{what} lands at {t_land} before the light passed x={x:.2f} ({fp})"


for cx in DESK_X:
    for k, cy in enumerate(DESK_Y):
        tl = LAND_DESK[cx][k]
        check_after_light(cx, tl, "desk")
        d = mesh_obj(f"desk_{cx}_{cy}", ME_DESK)
        rest = place(d, Vector((cx, cy, 0.0)))
        d.matrix_world = rest
        h = drop_height_for(world_bbox(d, rest), tl)
        ax = Vector((1, 0, 0)) if rnd.random() < 0.5 else Vector((0, 1, 0))
        drop_track(d, rest, tl, h, e=0.08, rock0=math.radians(rnd.uniform(1.0, 1.8)) * rnd.choice((-1, 1)), rock_axis=ax,
                   half_extent=DESK_D / 2 if ax.x else DESK_W / 2, rock_hz=6.0, rock_tau=0.07, vib=0.0025, kind="desk", heavy=True)
        for j, dx in enumerate((-0.33, 0.33)):
            tc = tl + CHAIR_LAG + j * 1.5 + rnd.uniform(-0.4, 0.4)
            ch = mesh_obj(f"chair_{cx}_{cy}_{j}", ME_CHAIR)
            rest_c = place(ch, Vector((cx + dx, cy + CHAIR_DY, 0.0)))
            ch.matrix_world = rest_c
            hc = drop_height_for(world_bbox(ch, rest_c), tc)
            drop_track(ch, rest_c, tc, hc, e=0.16, rock0=math.radians(rnd.uniform(2.0, 3.2)) * rnd.choice((-1, 1)),
                       rock_axis=Vector((0, 1, 0)), half_extent=CHAIR_W / 2, rock_hz=5.0, rock_tau=0.09, vib=0.002, kind="chair")

# teacher's desk (walnut pedestal desk) + chair, right of the board centre
TD_C, TD_W, TD_D, TD_H = Vector((6.15, 8.02, 0.0)), 1.50, 0.62, 0.76
bm = bmesh.new()
box(bm, -TD_W / 2, TD_W / 2, -TD_D / 2, TD_D / 2, TD_H - 0.04, TD_H, mat=0)
for sx in (-1, 1):  # two drawer pedestals
    box(bm, sx * TD_W / 2 - (0.42 if sx > 0 else 0) + (0 if sx > 0 else 0), sx * TD_W / 2 + (0 if sx > 0 else 0.42), -TD_D / 2 + 0.02,
        TD_D / 2 - 0.02, 0.04, TD_H - 0.04, mat=0)
box(bm, -TD_W / 2 + 0.42, TD_W / 2 - 0.42, -TD_D / 2 + 0.02, -TD_D / 2 + 0.04, 0.30, TD_H - 0.04, mat=0)  # modesty panel (students' side, −Y)
box(bm, -TD_W / 2 + 0.01, -TD_W / 2 + 0.41, -TD_D / 2 + 0.03, TD_D / 2 - 0.03, 0.0, 0.04, mat=1)  # pedestal plinths
box(bm, TD_W / 2 - 0.41, TD_W / 2 - 0.01, -TD_D / 2 + 0.03, TD_D / 2 - 0.03, 0.0, 0.04, mat=1)
for sx in (-1, 1):
    xc = sx * (TD_W / 2 - 0.21)
    for z in (0.18, 0.40, 0.60):
        box(bm, xc - 0.035, xc + 0.035, TD_D / 2 - 0.02, TD_D / 2 + 0.012, z - 0.008, z + 0.008, mat=2)  # brass pulls (teacher's side, +Y)
me = bpy.data.meshes.new("S05_teacher_desk")
bm.to_mesh(me)
bm.free()
for m in (M_walnut, M_walnut_dark, M_brass):
    me.materials.append(m)
tdesk = mesh_obj("teacher_desk", me)
rest = place(tdesk, TD_C)
tdesk.matrix_world = rest
check_after_light(TD_C.x, 972, "teacher desk")
drop_track(tdesk, rest, 972, drop_height_for(world_bbox(tdesk, rest), 972), e=0.06, rock0=math.radians(1.0), rock_axis=Vector((1, 0, 0)),
           half_extent=TD_D / 2, rock_hz=6.5, rock_tau=0.06, vib=0.003, kind="teacher_desk", heavy=True)
tchair = mesh_obj("teacher_chair", ME_CHAIR)
rest = place(tchair, Vector((6.0, 8.56, 0.0)), 180)  # faces the class (back toward the board)
tchair.matrix_world = rest
drop_track(tchair, rest, 984, drop_height_for(world_bbox(tchair, rest), 984), e=0.16, rock0=math.radians(-2.5),
           rock_axis=Vector((0, 1, 0)), half_extent=CHAIR_W / 2, rock_hz=5.0, rock_tau=0.09, vib=0.002, kind="chair")

# sideboard (right of the board): walnut, two doors, brass knobs — the matryoshka dolls stand on it
SB_X0, SB_X1, SB_D, SB_H = 7.15, 8.65, 0.42, 0.85
bm = bmesh.new()
w = SB_X1 - SB_X0
box(bm, -w / 2, w / 2, -SB_D / 2, SB_D / 2, 0.06, SB_H - 0.03, mat=0)
box(bm, -w / 2 - 0.012, w / 2 + 0.012, -SB_D / 2 - 0.012, SB_D / 2, SB_H - 0.03, SB_H, mat=1)
box(bm, -w / 2 + 0.02, w / 2 - 0.02, -SB_D / 2 + 0.02, SB_D / 2 - 0.02, 0.0, 0.06, mat=1)
for k in range(3):
    xa = -w / 2 + 0.03 + k * (w - 0.06) / 3
    box(bm, xa + 0.01, xa + (w - 0.06) / 3 - 0.01, -SB_D / 2 - 0.008, -SB_D / 2, 0.1, SB_H - 0.08, mat=1)  # door panels
    box(bm, xa + (w - 0.06) / 6 - 0.012, xa + (w - 0.06) / 6 + 0.012, -SB_D / 2 - 0.03, -SB_D / 2 - 0.008, SB_H - 0.2, SB_H - 0.176, mat=2)
me = bpy.data.meshes.new("S05_sideboard")
bm.to_mesh(me)
bm.free()
for m in (M_walnut, M_walnut_dark, M_brass):
    me.materials.append(m)
sideboard = mesh_obj("sideboard", me)
SB_C = Vector(((SB_X0 + SB_X1) / 2, RD - 0.025 - SB_D / 2 - 0.012, 0.0))
rest = place(sideboard, SB_C)
sideboard.matrix_world = rest
drop_track(sideboard, rest, 966, drop_height_for(world_bbox(sideboard, rest), 966), e=0.05, rock0=math.radians(0.9),
           rock_axis=Vector((0, 1, 0)), half_extent=w / 2, rock_hz=6.5, rock_tau=0.06, vib=0.003, kind="sideboard", heavy=True)

# bookcase (left of the board) with classic leather volumes — gold bands, dark title panels, no titles
SPINE_COLS = ["#5E1A26", "#1F3A2E", "#3A2419", "#1F2A44", "#6B4A1E", "#4A1420", "#2C3B2A", "#5A3A28", "#20242E", "#7A2E1E"]


def spine_material(name, hexc):
    m = principled(name, C.hex_rgba(hexc), rough=0.5, Coat_Weight=0.15)
    b = NB(m.node_tree)
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    uvn = b.N.new("ShaderNodeUVMap")
    sep = b.N.new("ShaderNodeSeparateXYZ")
    b.link(uvn.outputs[0], sep.inputs[0])
    v = sep.outputs["Y"]

    def band(lo, hi):
        return b.m("MULTIPLY", b.m("GREATER_THAN", v, lo), b.m("LESS_THAN", v, hi))

    gold = b.m("MAXIMUM", b.m("MAXIMUM", band(0.06, 0.085), band(0.105, 0.115)), b.m("MAXIMUM", band(0.885, 0.91), band(0.86, 0.868)))
    gold = b.m("MAXIMUM", gold, b.m("MAXIMUM", band(0.60, 0.607), band(0.763, 0.77)))
    panel = band(0.607, 0.763)  # a dark leather title panel — empty (no titles)
    col = b.mix(b.m("MULTIPLY", panel, 0.75), C.hex_rgba(hexc), (0.04, 0.03, 0.025, 1))
    col = b.mix(gold, col, C.hex_rgba("#C9A043"))
    b.link(col, p.inputs["Base Color"])
    b.link(b.m("ADD", 0.0, gold), p.inputs["Metallic"])
    b.link(b.m("SUBTRACT", 0.5, b.m("MULTIPLY", gold, 0.25)), p.inputs["Roughness"])
    return m


M_spines = [spine_material(f"S05_spine_{i}", h) for i, h in enumerate(SPINE_COLS)]
BC_X0, BC_X1, BC_D, BC_H = 0.35, 2.15, 0.36, 2.10
SHELF_Z = (0.08, 0.48, 0.88, 1.28, 1.68)
bcw = BC_X1 - BC_X0
bm = bmesh.new()
for x0, x1 in ((-bcw / 2, -bcw / 2 + 0.024), (bcw / 2 - 0.024, bcw / 2), (-0.012, 0.012)):
    box(bm, x0, x1, -BC_D / 2, BC_D / 2, 0.0, BC_H)
for z in SHELF_Z + (BC_H - 0.03,):
    box(bm, -bcw / 2, bcw / 2, -BC_D / 2, BC_D / 2, z - 0.026, z)
box(bm, -bcw / 2 - 0.015, bcw / 2 + 0.015, -BC_D / 2 - 0.015, BC_D / 2, BC_H - 0.03, BC_H + 0.03)  # cornice
box(bm, -bcw / 2 + 0.02, bcw / 2 - 0.02, BC_D / 2 - 0.012, BC_D / 2, 0.0, BC_H - 0.03)
me = bpy.data.meshes.new("S05_bookcase")
bm.to_mesh(me)
bm.free()
me.materials.append(M_walnut_dark)
bookcase = mesh_obj("bookcase", me)
BC_C = Vector(((BC_X0 + BC_X1) / 2, RD - 0.025 - BC_D / 2, 0.0))
rest = place(bookcase, BC_C)
bookcase.matrix_world = rest
book_rows = []
for i, z in enumerate(SHELF_Z):
    for half in (0, 1):
        bm = bmesh.new()
        xa = -bcw / 2 + 0.024 if half == 0 else 0.012
        xb = -0.012 if half == 0 else bcw / 2 - 0.024
        t = xa + 0.004
        while t < xb - 0.02:
            th = rnd.uniform(0.022, 0.05)
            if t + th > xb - 0.003:
                break
            hgt = rnd.uniform(0.25, 0.34)
            dep = rnd.uniform(0.17, 0.24)
            if rnd.random() < 0.07:
                t += rnd.uniform(0.03, 0.07)
                continue
            box(bm, t, t + th, -BC_D / 2 + 0.004, -BC_D / 2 + 0.004 + dep, 0.0, hgt, mat=rnd.randrange(len(M_spines)), uv="spine")
            t += th + rnd.uniform(0.0, 0.003)
        row = new_obj(f"bookcase_books_{i}{'ab'[half]}", bm, M_spines, coll=fill_coll, bevel=0.002)
        row.parent = bookcase
        row.location = (0, 0, z)
        book_rows.append(row)
# the spines face the room: the bookcase's −Y side
drop_track(bookcase, rest, 1016, drop_height_for(world_bbox(bookcase, rest), 1016), e=0.04, rock0=math.radians(0.8),
           rock_axis=Vector((0, 1, 0)), half_extent=bcw / 2, rock_hz=5.5, rock_tau=0.07, vib=0.004, kind="bookcase", heavy=True)
for k, row in enumerate(book_rows):  # the volumes jump on their shelves at the impact and settle
    vals = []
    for f in FRAMES:
        dt = (f - 1016 - 0.4 * (k % 3)) / 30.0
        vals.append(SHELF_Z[k // 2] + (0.006 * math.exp(-dt / 0.05) * abs(math.sin(2 * math.pi * 9 * dt)) if dt > 0 else 0.0))
    fc_bake(row, "location", FRAMES, vals, index=2)

# --------------------------------------------------------------------------- the chalkboard: slides down onto the wall and locks
BX0, BX1, BZ0, BZ1 = 2.5, 6.5, 0.92, 2.08
BOARD_Y = RD - 0.04  # slate face
M_slate = bpy.data.materials.new("S05_chalkboard")
_sb = NB(M_slate.node_tree)
_sp = next(n for n in M_slate.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
_sp.inputs["Roughness"].default_value = 0.78
_stc = _sb.N.new("ShaderNodeTexCoord")
_sn = _sb.N.new("ShaderNodeTexNoise")
_sn.inputs["Scale"].default_value = 2.2
_sn.inputs["Detail"].default_value = 4.0
_sb.link(_stc.outputs["Object"], _sn.inputs["Vector"])
_sn2 = _sb.N.new("ShaderNodeTexNoise")  # faint chalk dust wiped across
_sn2.inputs["Scale"].default_value = 9.0
_sb.link(_stc.outputs["Object"], _sn2.inputs["Vector"])
_dust = _sb.m("MULTIPLY", _sb.m("MAXIMUM", _sb.m("SUBTRACT", _sn2.outputs["Fac"], 0.55), 0.0), 0.35)
_sb.link(_sb.mix(_dust, _sb.mix(_sb.m("MULTIPLY", _sn.outputs["Fac"], 0.5), C.hex_rgba("#2A4234"), C.hex_rgba("#22382C")),
                 (0.55, 0.6, 0.56, 1)), _sp.inputs["Base Color"])
board = bpy.data.objects.new("chalkboard", None)  # empty at the board's bottom centre on the wall; children = parts
fill_coll.objects.link(board)
bm = bmesh.new()
bw_, bh_ = BX1 - BX0, BZ1 - BZ0
box(bm, -bw_ / 2, bw_ / 2, 0.0, 0.025, 0.0, bh_)
slate = new_obj("chalkboard_slate", bm, [M_slate], parent=board, coll=fill_coll)
bm = bmesh.new()
for (x0, x1, z0, z1) in ((-bw_ / 2 - 0.05, bw_ / 2 + 0.05, bh_, bh_ + 0.05), (-bw_ / 2 - 0.05, bw_ / 2 + 0.05, -0.05, 0.0),
                         (-bw_ / 2 - 0.05, -bw_ / 2, 0.0, bh_), (bw_ / 2, bw_ / 2 + 0.05, 0.0, bh_)):
    box(bm, x0, x1, -0.012, 0.03, z0, z1)
box(bm, -bw_ / 2 + 0.2, bw_ / 2 - 0.2, -0.09, 0.03, -0.075, -0.05)  # chalk tray
box(bm, -bw_ / 2 + 0.2, bw_ / 2 - 0.2, -0.09, -0.078, -0.05, -0.035)
frame = new_obj("chalkboard_frame", bm, [M_walnut], parent=board, coll=fill_coll, bevel=0.004)
bm = bmesh.new()  # two sticks of chalk and a felt eraser in the tray
M_chalk_stick = principled("S05_chalk_stick", (0.92, 0.92, 0.88, 1), rough=0.95)
for x, L in ((-0.9, 0.08), (-0.75, 0.06)):
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.0055, radius2=0.0055, depth=L)
    for v in res["verts"]:
        v.co = Matrix.Rotation(math.radians(90), 3, "Y") @ v.co + Vector((x, -0.05, -0.044))
box(bm, 0.8, 0.95, -0.075, -0.025, -0.05, -0.02, mat=1)
new_obj("chalk_and_eraser", bm, [M_chalk_stick, M_burgundy_satin], parent=board, coll=fill_coll, smooth=False)
BOARD_REST = Vector(((BX0 + BX1) / 2, BOARD_Y, BZ0))
BOARD_SLIDE0, BOARD_LOCK = 979, 993
check_after_light(BX1, BOARD_SLIDE0, "board")
SLIDE_H = 2.35  # starts above the frame top at the wall (≈ 3.15 m)


def board_dz(f):
    if f < BOARD_SLIDE0:
        return SLIDE_H
    if f < BOARD_LOCK:
        u = (f - BOARD_SLIDE0) / (BOARD_LOCK - BOARD_SLIDE0)
        return SLIDE_H * (1 - u) ** 2.4  # decelerating slide down its rails (enters the frame already slowing)
    dt = f - BOARD_LOCK  # lock: dips 7 mm onto the cleats, clicks back up into place
    return -0.007 * math.exp(-dt / 2.0) * math.sin(dt * 0.8) if dt < 14 else 0.0


fc_bake(board, "location", FRAMES, [BOARD_REST.x] * len(FRAMES), index=0)
fc_bake(board, "location", FRAMES, [BOARD_REST.y] * len(FRAMES), index=1)
fc_bake(board, "location", FRAMES, [BOARD_REST.z + board_dz(f) for f in FRAMES], index=2)
for o in [board] + list(board.children):
    bake_visibility(o, FRAMES, [f >= BOARD_SLIDE0 - 1 for f in FRAMES])
EVENTS += [dict(frame=BOARD_SLIDE0, kind="board_slide_start"), dict(frame=BOARD_LOCK, kind="board_lock")]
# the burgundy feature panel behind the board appears only as the board slides down over it (beat 1 stays truly empty)
fc_bake(M_wall.node_tree, 'nodes["panel_on"].outputs[0].default_value', FRAMES,
        [ss((f - BOARD_SLIDE0) / (BOARD_LOCK - BOARD_SLIDE0)) for f in FRAMES])

# --------------------------------------------------------------------------- chalk writing (letter by letter)
FONT_H = bpy.data.fonts.load(str(FONT_HAND), check_existing=True)
FONT_P = bpy.data.fonts.load(str(FONT_PRINT), check_existing=True)
CHALK_Y = -0.0012  # in front of the slate (board local: slate face at y = 0)


def chalk_material(name, color):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    b = NB(nt)
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = color
    p.inputs["Roughness"].default_value = 0.95
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    tc = b.N.new("ShaderNodeTexCoord")
    sep = b.N.new("ShaderNodeSeparateXYZ")
    b.link(tc.outputs["Object"], sep.inputs[0])
    rv = b.N.new("ShaderNodeValue")
    rv.name = "reveal"
    rv.outputs[0].default_value = -1.0
    shown = b.m("DIVIDE", b.m("SUBTRACT", rv.outputs[0], sep.outputs["X"]), 0.012)
    shown = b.m("MINIMUM", b.m("MAXIMUM", shown, 0.0), 1.0)
    grain = b.N.new("ShaderNodeTexNoise")  # chalk: dry, slightly broken strokes
    grain.inputs["Scale"].default_value = 260.0
    grain.inputs["Detail"].default_value = 2.0
    b.link(tc.outputs["Object"], grain.inputs["Vector"])
    gk = b.m("ADD", b.m("MULTIPLY", b.m("SUBTRACT", grain.outputs["Fac"], 0.32), 3.2), 0.0, clamp=True)
    alpha = b.m("MULTIPLY", shown, b.m("ADD", 0.25, b.m("MULTIPLY", gk, 0.75)))
    tr = b.N.new("ShaderNodeBsdfTransparent")
    mx = b.N.new("ShaderNodeMixShader")
    b.link(alpha, mx.inputs[0])
    b.link(tr.outputs[0], mx.inputs[1])
    b.link(p.outputs[0], mx.inputs[2])
    b.link(mx.outputs[0], out.inputs["Surface"])
    for prop, val in (("surface_render_method", "DITHERED"), ("blend_method", "HASHED")):
        try:
            setattr(m, prop, val)
        except (AttributeError, TypeError):
            pass
    return m


def prefix_right_edges(body, font, size):
    """Right edge (local x) of body[:i+1] for every i — the writing front moves through these."""
    cu = bpy.data.curves.new("_measure", "FONT")
    cu.font, cu.size = font, size
    ob = bpy.data.objects.new("_measure", cu)
    sc.collection.objects.link(ob)
    edges, last = [], 0.0
    for i in range(len(body)):
        cu.body = body[: i + 1]
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        ev = ob.evaluated_get(dg)
        xs = [v[0] for v in ev.bound_box]
        right = max(xs) if body[i] != " " else last + size * 0.22
        last = max(last, right)
        edges.append(last)
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    return edges


WRITE = []  # (line object, material, start frame, frames per letter, edges)


def chalk_line(name, body, size, x_left, z_base, t_start, rate, mats, char_mat=None):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.font = FONT_H
    cu.size = size
    cu.align_x = "LEFT"
    cu.resolution_u = 6
    for m in mats:
        cu.materials.append(m)
    if char_mat is not None:
        for i, ch in enumerate(body):
            cu.body_format[i].material_index = char_mat(i, ch)
    ob = bpy.data.objects.new(name, cu)
    ob.parent = board
    ob.location = (x_left, CHALK_Y, z_base)
    ob.rotation_euler = (math.radians(90), 0, 0)
    fill_coll.objects.link(ob)
    edges = prefix_right_edges(body, FONT_H, size)
    WRITE.append((ob, mats, t_start, rate, edges, body))
    return ob, edges


M_chalk_w = chalk_material("S05_chalk_white", (0.90, 0.91, 0.87, 1))
M_chalk_y = chalk_material("S05_chalk_yellow", (0.93, 0.84, 0.50, 1))
TITLE_SIZE, WORD_SIZE = 0.235, 0.185
_w_t = [prefix_right_edges(t, FONT_H, TITLE_SIZE)[-1] for t in TITLE_LINES]
assert max(_w_t) < bw_ - 0.3, f"title too wide for the board: {_w_t}"
line_mats = {}
T_TITLE = (996, 1012)
RATE_T = 0.95
for k, (txt, zb, t0) in enumerate(zip(TITLE_LINES, (bh_ - 0.30, bh_ - 0.565), T_TITLE)):
    m_w = M_chalk_w.copy()
    m_w.name = f"S05_chalk_title_{k}"
    chalk_line(f"board_title_{k}", txt, TITLE_SIZE, -_w_t[k] / 2, zb, t0, RATE_T, [m_w])
# a chalk underline under the title (drawn after the second line)
WORD_COLS = (-bw_ / 2 + 0.28, 0.22)
T_WORDS = (1033, 1047, 1040, 1054)  # Привет, Книга, Друг, Школа (left column, then right; overlapping pairs)
RATE_W = 0.9
for k, ((ru, uz), t0) in enumerate(zip(WORDS, T_WORDS)):
    col, row = (0, k) if k < 2 else (1, k - 2)
    col = 0 if k in (0, 1) else 1
    row = k % 2
    line = f"{ru} {DASH} {uz}"
    split = len(ru) + 3
    m_w, m_y = M_chalk_w.copy(), M_chalk_y.copy()
    m_w.name, m_y.name = f"S05_chalk_word_{k}_ru", f"S05_chalk_word_{k}_uz"
    chalk_line(f"board_word_{k}", line, WORD_SIZE, WORD_COLS[col], 0.355 - row * 0.215, t0, RATE_W, [m_w, m_y],
               char_mat=lambda i, ch, s=split: 0 if i < s else 1)
for ob, mats, t0, rate, edges, body in WRITE:
    word_right = max(e for e in edges)
    assert ob.location.x + word_right < bw_ / 2 - 0.08, f"{ob.name} runs off the board"


def reveal_x(f, t0, rate, edges):
    """Writing front: letter i is drawn from edges[i-1] to edges[i] during [t0 + i·rate, t0 + (i+1)·rate]."""
    if f < t0:
        return -1.0
    i = int((f - t0) // rate)
    if i >= len(edges):
        return edges[-1] + 0.05
    u = ((f - t0) - i * rate) / rate
    a = edges[i - 1] if i > 0 else 0.0
    return a + (edges[i] - a) * u


for ob, mats, t0, rate, edges, body in WRITE:
    for m in mats:
        fc_bake(m.node_tree, 'nodes["reveal"].outputs[0].default_value', FRAMES, [reveal_x(f, t0, rate, edges) for f in FRAMES])
    t_end = t0 + rate * len(edges)
    EVENTS.append(dict(frame=t0, kind="chalk_writing", line=ob.name, text=body, until=int(math.ceil(t_end))))
LAST_WRITE = max(t0 + rate * len(edges) for _, _, t0, rate, edges, _ in WRITE)
assert LAST_WRITE <= 1072, f"writing must be finished well before the exit tilt ({LAST_WRITE})"

# chalk underline: a slightly wavy stroke under the title, drawn quickly after the second line
ul_t0 = T_TITLE[1] + RATE_T * len(TITLE_LINES[1]) + 1
bm = bmesh.new()
ul_w = _w_t[1] * 0.86
pts = [Vector((-ul_w / 2 + ul_w * t, CHALK_Y, bh_ - 0.625 + 0.006 * math.sin(t * 8.0) - 0.008 * t)) for t in [i / 48 for i in range(49)]]
uvl = bm.loops.layers.uv.new("UVMap")
for a, b_ in zip(pts[:-1], pts[1:]):
    vs = [bm.verts.new(p) for p in (a + Vector((0, 0, -0.006)), b_ + Vector((0, 0, -0.006)), b_ + Vector((0, 0, 0.006)), a + Vector((0, 0, 0.006)))]
    fq = bm.faces.new(vs)
    fq.normal_update()
    if fq.normal.y > 0:
        fq.normal_flip()
m_ul = M_chalk_w.copy()
m_ul.name = "S05_chalk_underline"
ul = new_obj("board_title_underline", bm, [m_ul], parent=board, coll=fill_coll)
ul_edges = [(-ul_w / 2) + ul_w * (i + 1) / 8 for i in range(8)]
# the underline's object space x runs from −ul_w/2: shift the reveal by that
fc_bake(m_ul.node_tree, 'nodes["reveal"].outputs[0].default_value', FRAMES,
        [-ul_w / 2 + (reveal_x(f, ul_t0, 0.5, [ul_w * (i + 1) / 8 for i in range(8)]) if f >= ul_t0 else -0.01) for f in FRAMES])
EVENTS.append(dict(frame=int(ul_t0), kind="chalk_underline"))

# --------------------------------------------------------------------------- alphabet cards: string, then cards drop and swing
CARD_W, CARD_H, CARD_PITCH = 0.20, 0.25, 0.225
STRING_Z, STRING_Y = 2.44, RD - 0.075  # 7.5 cm in front of the wall: the cards can swing without touching it
CARD_X = [RW / 2 + (i - 16) * CARD_PITCH for i in range(33)]
CARD_INKS = [C.hex_rgba(h) for h in ("#5E1A26", "#1F3A2E", "#1F2A44", "#6B4A1E")]
M_card_ink = [principled(f"S05_card_ink_{i}", c, rough=0.5) for i, c in enumerate(CARD_INKS)]
M_string = principled("S05_card_string", C.hex_rgba("#D8CDB6"), rough=0.85)
STRING_LAND = 1012
string = bpy.data.objects.new("alphabet_string", None)
fill_coll.objects.link(string)
bm = bmesh.new()
x_a, x_b = CARD_X[0] - 0.25, CARD_X[-1] + 0.25
cyl(bm, 0.0022, x_a, x_b, seg=8, axis="X")
new_obj("alphabet_string_cord", bm, [M_string], parent=string, coll=fill_coll)
bm = bmesh.new()
for x in (x_a, x_b):  # two brass hooks at the ends
    box(bm, x - 0.012, x + 0.012, 0.0, 0.075, -0.012, 0.012)
new_obj("alphabet_string_hooks", bm, [M_brass], parent=string, coll=fill_coll, bevel=0.003)
STR_H = 0.55  # drops in from above the frame top and catches on its hooks
str_z = []
for f in FRAMES:
    r = drop_motion(f, STRING_LAND, STR_H, 0.12, 0.0, 1.0, 1.0)
    str_z.append(STRING_Z + (r[0] if r else STR_H))
fc_bake(string, "location", FRAMES, [0.0] * len(FRAMES), index=0)
fc_bake(string, "location", FRAMES, [STRING_Y] * len(FRAMES), index=1)
fc_bake(string, "location", FRAMES, str_z, index=2)
for o in [string] + list(string.children):
    bake_visibility(o, FRAMES, [drop_motion(f, STRING_LAND, STR_H, 0.12, 0, 1, 1) is not None for f in FRAMES])
EVENTS.append(dict(frame=STRING_LAND, kind="alphabet_string_catch"))

_widest = max(prefix_right_edges(p_, FONT_P, 0.1)[-1] for p_ in ALPHABET)
CARD_LETTER = min(0.115, 0.1 * 0.165 / _widest)  # widest pair (Жж / Шш / Щщ / Юю) ≤ 16.5 cm on the 20 cm card
print("CARD_LETTER", round(CARD_LETTER, 4), "widest@0.1", round(_widest, 4))
CARDS = []
for i, (cx, pair) in enumerate(zip(CARD_X, ALPHABET)):
    piv = bpy.data.objects.new(f"card_{i:02d}_{pair}", None)  # pivot = where the card's eyelet sits on the string
    fill_coll.objects.link(piv)
    bm = bmesh.new()
    box(bm, -CARD_W / 2, CARD_W / 2, -0.0015, 0.0015, -CARD_H - 0.012, -0.012, mat=0)
    box(bm, -CARD_W / 2, CARD_W / 2, -0.002, -0.0015, -0.042, -0.012, mat=1 + i % len(M_card_ink))  # coloured top band
    new_obj(f"card_{i:02d}_body", bm, [M_card] + M_card_ink, parent=piv, coll=fill_coll)
    bm = bmesh.new()
    cyl(bm, 0.0065, -0.004, 0.004, seg=12, axis="Y")
    new_obj(f"card_{i:02d}_eyelet", bm, [M_brass], parent=piv, coll=fill_coll)
    cu = bpy.data.curves.new(f"card_{i:02d}_letter", "FONT")
    cu.body = pair
    cu.font = FONT_P
    cu.size = CARD_LETTER
    cu.align_x = "CENTER"
    cu.materials.append(M_card_ink[i % len(M_card_ink)])
    lt = bpy.data.objects.new(f"card_{i:02d}_letter", cu)
    lt.parent = piv
    lt.location = (0.0, -0.0022, -CARD_H + 0.07)
    lt.rotation_euler = (math.radians(90), 0, 0)
    fill_coll.objects.link(lt)
    t_land = 1015 + (32 - i) * 0.75  # right → left, after the string
    h = 0.85
    amp = math.radians(rnd.uniform(9.0, 13.0))
    ph = rnd.uniform(-0.3, 0.3)
    roll_amp = math.radians(rnd.uniform(1.5, 3.0))
    L_eff = 0.17  # physical pendulum (card + eyelet): ≈ 1.2 Hz
    om = math.sqrt(9.81 / L_eff)
    mats, vis = [], []
    for f in FRAMES:
        r = drop_motion(f, t_land, h, 0.10, 0.0, 1.0, 1.0)
        if r is None:
            mats.append(Matrix.Translation((cx, STRING_Y, STRING_Z)))
            vis.append(False)
            continue
        dz = r[0]
        dt = max(0.0, (f - t_land) / 30.0)
        sag = -0.012 * math.exp(-dt / 0.12) * math.sin(min(math.pi, dt * 40)) if f >= t_land else 0.0  # string gives a little
        swing = -amp * math.exp(-dt / 0.55) * math.sin(om * dt + ph * min(1.0, dt * 6)) if f >= t_land else 0.0  # toward the room first
        roll = roll_amp * math.exp(-dt / 0.5) * math.sin(om * 1.07 * dt + 1.3) if f >= t_land else 0.0
        z = STRING_Z + dz + sag + (str_z[FRAMES.index(f)] - STRING_Z)
        M = Matrix.Translation((cx, STRING_Y, z)) @ Matrix.Rotation(swing, 4, "X") @ Matrix.Rotation(roll, 4, "Y")
        mats.append(M)
        vis.append(True)
    bake_matrix(piv, FRAMES, mats)
    for o in [piv] + list(piv.children):
        bake_visibility(o, FRAMES, vis)
    CARDS.append(dict(ob=piv, land=t_land, amp=amp))
    # wall clearance: bottom edge displacement toward the wall < 7.5 cm − card thickness
    assert (CARD_H + 0.012) * math.sin(amp) < 0.070, "card would touch the wall"
EVENTS.append(dict(frame=int(CARDS[-1]["land"]), kind="alphabet_cards_drop", until=int(CARDS[0]["land"])))

# --------------------------------------------------------------------------- birch-forest painting: falls onto its nail, swings once
P_W, P_H = 1.24, 0.84
P_CX, P_NAIL_Z = (SB_X0 + SB_X1) / 2, 2.10
painting = bpy.data.objects.new("painting_birch", None)  # pivot at the nail
fill_coll.objects.link(painting)
M_canvas = bpy.data.materials.new("S05_birch_canvas")
_cn = M_canvas.node_tree
_cp = next(n for n in _cn.nodes if n.type == "BSDF_PRINCIPLED")
_cp.inputs["Roughness"].default_value = 0.55
_ci = _cn.nodes.new("ShaderNodeTexImage")
_ci.image = img(S05_TEX / "birch_painting.png")
_cn.links.new(_ci.outputs["Color"], _cp.inputs["Base Color"])
M_gilt = principled("S05_gilt_frame", C.hex_rgba("#A8823E"), metallic=0.9, rough=0.35)
bm = bmesh.new()
z_top = -0.10  # canvas top 10 cm under the nail (wire)
uvl = bm.loops.layers.uv.new("UVMap")
vs = [bm.verts.new(p) for p in ((-P_W / 2, -0.03, z_top - P_H), (P_W / 2, -0.03, z_top - P_H), (P_W / 2, -0.03, z_top), (-P_W / 2, -0.03, z_top))]
fq = bm.faces.new(vs)
for loop, uv in zip(fq.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
    loop[uvl].uv = uv
fq.normal_update()
if fq.normal.y > 0:
    fq.normal_flip()
new_obj("painting_canvas", bm, [M_canvas], parent=painting, coll=fill_coll)
bm = bmesh.new()
fw = 0.075
for (x0, x1, z0, z1) in ((-P_W / 2 - fw, P_W / 2 + fw, z_top, z_top + fw), (-P_W / 2 - fw, P_W / 2 + fw, z_top - P_H - fw, z_top - P_H),
                         (-P_W / 2 - fw, -P_W / 2, z_top - P_H, z_top), (P_W / 2, P_W / 2 + fw, z_top - P_H, z_top)):
    box(bm, x0, x1, -0.055, 0.0, z0, z1, mat=0)
for (x0, x1, z0, z1) in ((-P_W / 2 - 0.012, P_W / 2 + 0.012, z_top, z_top + 0.012), (-P_W / 2 - 0.012, P_W / 2 + 0.012, z_top - P_H - 0.012, z_top - P_H),
                         (-P_W / 2 - 0.012, -P_W / 2, z_top - P_H, z_top), (P_W / 2, P_W / 2 + 0.012, z_top - P_H, z_top)):
    box(bm, x0, x1, -0.04, -0.028, z0, z1, mat=1)  # gilt inner lip
new_obj("painting_frame", bm, [M_walnut_dark, M_gilt], parent=painting, coll=fill_coll, bevel=0.006)
bm = bmesh.new()  # picture wire (two thin strands to the nail)
for sx in (-1, 1):
    a, b_ = Vector((0, -0.01, 0)), Vector((sx * P_W * 0.35, -0.01, z_top + 0.03))
    d_ = (b_ - a)
    n_ = 10
    for j in range(n_):
        p0, p1 = a + d_ * (j / n_), a + d_ * ((j + 1) / n_)
        vs = [bm.verts.new(p0 + Vector((0, 0, -0.0012))), bm.verts.new(p1 + Vector((0, 0, -0.0012))),
              bm.verts.new(p1 + Vector((0, 0, 0.0012))), bm.verts.new(p0 + Vector((0, 0, 0.0012)))]
        bm.faces.new(vs)
new_obj("painting_wire", bm, [M_brass], parent=painting, coll=fill_coll)
nail = bpy.data.objects.new("painting_nail", bpy.data.meshes.new("painting_nail"))
bm = bmesh.new()
cyl(bm, 0.004, 0.0, 0.03, seg=10, axis="Y")
bm.to_mesh(nail.data)
bm.free()
nail.data.materials.append(M_brass)
nail.location = (P_CX, RD - 0.03, P_NAIL_Z)
fill_coll.objects.link(nail)
PAINT_CATCH = 1021
P_DROP = 1.05
P_AMP, P_HZ, P_TAU = math.radians(5.5), 0.9, 0.45
mats, vis = [], []
for f in FRAMES:
    r = drop_motion(f, PAINT_CATCH, P_DROP, 0.0, 0.0, 1.0, 1.0)
    if r is None:
        mats.append(Matrix.Translation((P_CX, RD - 0.005, P_NAIL_Z)))
        vis.append(False)
        continue
    dt = max(0.0, (f - PAINT_CATCH) / 30.0)
    jolt = -0.01 * math.exp(-dt / 0.05) * math.sin(min(math.pi, dt * 60)) if f >= PAINT_CATCH else 0.0  # the wire stretches
    swing = P_AMP * math.exp(-dt / P_TAU) * math.sin(2 * math.pi * P_HZ * dt) if f >= PAINT_CATCH else 0.0  # ONE swing, wall friction
    M = Matrix.Translation((P_CX, RD - 0.005, P_NAIL_Z + r[0] + jolt)) @ Matrix.Rotation(swing, 4, "Y")
    mats.append(M)
    vis.append(True)
bake_matrix(painting, FRAMES, mats)
for o in [painting] + list(painting.children) + [nail]:
    bake_visibility(o, FRAMES, vis)
EVENTS += [dict(frame=PAINT_CATCH, kind="painting_catch_on_nail"), dict(frame=PAINT_CATCH + 2, kind="painting_swing", until=PAINT_CATCH + 40)]

# --------------------------------------------------------------------------- matryoshka dolls (floral fronts, no faces): bounce lightly
M_matr = bpy.data.materials.new("S05_matryoshka")
_mn = M_matr.node_tree
_mp = next(n for n in _mn.nodes if n.type == "BSDF_PRINCIPLED")
_mp.inputs["Roughness"].default_value = 0.22
_mp.inputs["Coat Weight"].default_value = 0.6
_mp.inputs["Coat Roughness"].default_value = 0.08
_mi = _mn.nodes.new("ShaderNodeTexImage")
_mi.image = img(S05_TEX / "matryoshka.png")
_mn.links.new(_mi.outputs["Color"], _mp.inputs["Base Color"])


def matryoshka_profile(H):
    """(r, z) bottom → top, scaled to height H: flat base, wide body, waist, round head."""
    pts = [(0.0, 0.0), (0.30, 0.0), (0.36, 0.03), (0.42, 0.12), (0.45, 0.26), (0.43, 0.40), (0.37, 0.50), (0.31, 0.56),
           (0.30, 0.60), (0.32, 0.66), (0.33, 0.74), (0.30, 0.84), (0.22, 0.93), (0.12, 0.985), (0.0, 1.0)]
    return [(r * H, z * H) for r, z in pts]


MATR = []
for k, (Hm, x) in enumerate(((0.24, 7.58), (0.195, 7.85), (0.155, 8.07), (0.122, 8.25), (0.094, 8.39))):
    bm = bmesh.new()
    lathe(bm, matryoshka_profile(Hm), seg=40)
    me = bpy.data.meshes.new(f"S05_matryoshka_{k}")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(M_matr)
    for poly in me.polygons:
        poly.use_smooth = True
    doll = bpy.data.objects.new(f"matryoshka_{k}", me)
    fill_coll.objects.link(doll)
    rest = Matrix.Translation((x, SB_C.y - 0.04, SB_H)) @ Matrix.Rotation(math.radians(rnd.uniform(-12, 12)), 4, "Z")
    doll.matrix_world = rest
    tl = 1025 + k * 2.3
    hh = drop_height_for(world_bbox(doll, rest), tl, min_h=0.3)
    e = 0.24 + 0.03 * k  # lighter = bouncier
    axis = Vector((math.cos(k * 1.3), math.sin(k * 1.3), 0))
    drop_track(doll, rest, tl, hh, e=e, rock0=math.radians(5 + 1.5 * k) * (-1) ** k, rock_axis=axis, half_extent=0.45 * Hm,
               rock_hz=3.2 + 0.4 * k, rock_tau=0.22, kind="matryoshka")
    MATR.append(doll)

# --------------------------------------------------------------------------- green-shaded desk lamp: lands, then switches on
lamp = bpy.data.objects.new("desk_lamp", None)
fill_coll.objects.link(lamp)
M_green_glass = principled("S05_lamp_green_glass", C.hex_rgba("#1E5A3A"), rough=0.12, Coat_Weight=0.8,
                           Emission_Color=C.hex_rgba("#3E9A5A"), Emission_Strength=0.0)
M_lamp_inner = principled("S05_lamp_inner", (0.95, 0.92, 0.85, 1), rough=0.4, Emission_Color=C.kelvin_rgba(2900), Emission_Strength=0.0)
bm = bmesh.new()
box(bm, -0.12, 0.12, -0.075, 0.075, 0.0, 0.028)  # base
cyl(bm, 0.009, 0.028, 0.33, c=(0.0, 0.03))  # stem
box(bm, -0.04, 0.04, 0.02, 0.04, 0.31, 0.34)  # yoke
cyl(bm, 0.004, 0.06, 0.12, c=(0.08, 0.0))  # pull chain stand-in
new_obj("desk_lamp_brass", bm, [M_brass], parent=lamp, coll=fill_coll, bevel=0.003)
bm = bmesh.new()  # half-cylinder shade along X, opening downward, tilted a little toward the front
seg = 18
L_ = 0.27
outer, inner = [], []
for side in (0, 1):
    for j in range(seg + 1):
        a = math.pi * j / seg
        r = 0.068 if side == 0 else 0.064
        (outer if side == 0 else inner).append([(-L_ / 2, r * math.cos(a), 0.30 + r * math.sin(a) * 0.85),
                                                (L_ / 2, r * math.cos(a), 0.30 + r * math.sin(a) * 0.85)])
for ring, mat in ((outer, 0), (inner, 1)):
    for j in range(seg):
        vs = [bm.verts.new(ring[j][0]), bm.verts.new(ring[j][1]), bm.verts.new(ring[j + 1][1]), bm.verts.new(ring[j + 1][0])]
        f_ = bm.faces.new(vs if mat == 0 else vs[::-1])
        f_.material_index = mat
shade = new_obj("desk_lamp_shade", bm, [M_green_glass, M_lamp_inner], parent=lamp, coll=fill_coll, smooth=True)
shade.modifiers.new("thick", "SOLIDIFY").thickness = 0.003
lamp_light = light_obj("desk_lamp_light", "AREA", (0, 0, 0.27), (0, 0, 0), coll=fill_coll, shape="RECTANGLE", size=0.22,
                       size_y=0.06, use_temperature=True, temperature=2900, shadow_maximum_resolution=0.02)
lamp_light.parent = lamp
LAMP_REST = Matrix.Translation((TD_C.x + 0.48, TD_C.y + 0.08, TD_H)) @ Matrix.Rotation(math.radians(-14), 4, "Z")
LAMP_LAND, LAMP_ON = 1034, 1046
lamp.matrix_world = LAMP_REST
drop_track(lamp, LAMP_REST, LAMP_LAND, drop_height_for(world_bbox(lamp, LAMP_REST), LAMP_LAND, min_h=0.8), e=0.13, rock0=math.radians(3.0),
           rock_axis=Vector((1, 0, 0)), half_extent=0.075, rock_hz=5.0, rock_tau=0.10, vib=0.0015, kind="desk_lamp")
on = [0.0 if f < LAMP_ON else min(1.0, (f - LAMP_ON + 1) / 3.0) for f in FRAMES]  # filament warm-up over ~3 frames
fc_bake(lamp_light.data, "energy", FRAMES, [34.0 * v for v in on])
_gem = next(n for n in M_green_glass.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
_iem = next(n for n in M_lamp_inner.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
bake_input(M_green_glass.node_tree, _gem, "Emission Strength", [0.7 * v for v in on])
bake_input(M_lamp_inner.node_tree, _iem, "Emission Strength", [9.0 * v for v in on])
EVENTS.append(dict(frame=LAMP_ON, kind="lamp_click_on"))

# a small stack of classic volumes on the teacher's desk
bm = bmesh.new()
zz = 0.0
for (wb, db, tb, mi) in ((0.25, 0.18, 0.04, 0), (0.23, 0.165, 0.034, 3), (0.20, 0.15, 0.03, 1)):
    box(bm, -wb / 2, wb / 2, -db / 2, db / 2, zz, zz + tb, mat=mi, uv="spine")
    zz += tb
stack = new_obj("teacher_desk_books", bm, M_spines, coll=fill_coll, bevel=0.003)
STACK_REST = Matrix.Translation((TD_C.x - 0.38, TD_C.y + 0.02, TD_H)) @ Matrix.Rotation(math.radians(8), 4, "Z")
stack.matrix_world = STACK_REST
drop_track(stack, STACK_REST, 1040, drop_height_for(world_bbox(stack, STACK_REST), 1040, min_h=0.6), e=0.18,
           rock0=math.radians(2.5), rock_axis=Vector((0, 1, 0)), half_extent=0.12, rock_hz=6, rock_tau=0.08, kind="book_stack")

# --------------------------------------------------------------------------- pendant lights: drop on their cords and sway
M_opal = principled("S05_opal_glass", (0.96, 0.95, 0.92, 1), rough=0.3, Emission_Color=C.kelvin_rgba(2900), Emission_Strength=0.0,
                    Transmission_Weight=0.2)
PENDANTS = []
for k, (px, catch) in enumerate(((6.75, 1000), (4.5, 1008), (2.25, 1016))):
    py = 6.05
    canopy_z = RH - 0.005
    # globe centre on the mid-slope between the top of the card row and the top of the frame, seen from the final
    # camera (P_T, PITCH_L): the globes never cover a card (user fix 2026-11-30; checked below: pendant_card)
    _dist = (py - P_T.y) / math.cos(math.radians(YAW_T))
    _s_card = (STRING_Z - P_T.z) / ((RD - P_T.y) / math.cos(math.radians(YAW_T)))
    _s_top = math.tan(math.atan(TAN_V) + math.radians(PITCH_L))
    cord_len = canopy_z - (P_T.z + _dist * 0.5 * (_s_card + _s_top) + 0.13)
    shade_ob = bpy.data.objects.new(f"pendant_{k}", None)  # origin = cord attachment at the top of the shade
    fill_coll.objects.link(shade_ob)
    bm = bmesh.new()
    lathe(bm, [(0.0, -0.225), (0.06, -0.221), (0.096, -0.196), (0.112, -0.15), (0.108, -0.10), (0.088, -0.06), (0.055, -0.04),
               (0.04, -0.036)], seg=36, uv=False)
    globe = new_obj(f"pendant_{k}_globe", bm, [M_opal], parent=shade_ob, coll=fill_coll, smooth=True)
    bm = bmesh.new()
    cyl(bm, 0.048, -0.045, -0.0, seg=24)
    cyl(bm, 0.012, -0.0, 0.03, seg=12)
    new_obj(f"pendant_{k}_cap", bm, [M_brass], parent=shade_ob, coll=fill_coll, smooth=True)
    pl = light_obj(f"pendant_{k}_light", "POINT", (0, 0, -0.13), coll=fill_coll, use_temperature=True, temperature=2900,
                   shadow_soft_size=0.1)
    pl.parent = shade_ob
    bm = bmesh.new()
    cyl(bm, 0.05, -0.02, 0.0, seg=24)
    canopy = new_obj(f"pendant_{k}_canopy", bm, [M_brass], coll=fill_coll, smooth=True)
    canopy.location = (px, py, canopy_z)
    bm = bmesh.new()
    cyl(bm, 0.0035, -1.0, 0.0, seg=8)  # unit-length cord, scaled per frame (canopy → shade)
    cord = new_obj(f"pendant_{k}_cord", bm, [M_black], coll=fill_coll)
    drop = 0.62
    rest_top = Vector((px, py, canopy_z - cord_len))
    amp_x, amp_y = math.radians(rnd.uniform(4.5, 6.0)), math.radians(rnd.uniform(2.0, 3.5))
    om = math.sqrt(9.81 / (cord_len + 0.15))
    mats, cord_m, vis = [], [], []
    for f in FRAMES:
        r = drop_motion(f, catch, drop, 0.0, 0.0, 1.0, 1.0)
        if r is None:
            mats.append(Matrix.Translation(rest_top + Vector((0, 0, drop))))
            cord_m.append(Matrix.Translation((px, py, canopy_z)))
            vis.append(False)
            continue
        dt = max(0.0, (f - catch) / 30.0)
        spring = 0.035 * math.exp(-dt / 0.18) * math.sin(dt * 2 * math.pi * 3.2) if f >= catch else 0.0  # cord catches, springs
        ax_ = amp_x * math.exp(-dt / 2.2) * math.sin(om * dt) if f >= catch else 0.0
        ay_ = amp_y * math.exp(-dt / 2.2) * math.sin(om * dt * 0.97 + 0.8) if f >= catch else 0.0
        top_hang = Vector((px, py, canopy_z)) + (Matrix.Rotation(ax_, 3, "X") @ Matrix.Rotation(ay_, 3, "Y") @
                                                   Vector((0, 0, -(cord_len + spring) if f >= catch else -(cord_len - r[0]))))
        R = Matrix.Rotation(ax_, 4, "X") @ Matrix.Rotation(ay_, 4, "Y")
        mats.append(Matrix.Translation(top_hang) @ R)
        L = (Vector((px, py, canopy_z)) - top_hang).length
        cord_m.append(Matrix.Translation((px, py, canopy_z)) @ R @ Matrix.Diagonal((1, 1, max(0.001, L), 1)))
        vis.append(True)
    bake_matrix(shade_ob, FRAMES, mats)
    cord.rotation_mode = "QUATERNION"
    locs = [m.to_translation() for m in cord_m]
    for i in range(3):
        fc_bake(cord, "location", FRAMES, [p[i] for p in locs], index=i)
        fc_bake(cord, "scale", FRAMES, [m.to_scale()[i] for m in cord_m], index=i)
    qs = [m.to_quaternion() for m in cord_m]
    for i in range(4):
        fc_bake(cord, "rotation_quaternion", FRAMES, [q[i] for q in qs], index=i)
    for o in [shade_ob, cord, canopy] + list(shade_ob.children):
        bake_visibility(o, FRAMES, vis)
    lit = [0.0 if f < catch + 3 else min(1.0, (f - catch - 2) / 4.0) for f in FRAMES]
    fc_bake(pl.data, "energy", FRAMES, [9.0 * v for v in lit])
    PENDANTS.append(dict(ob=shade_ob, catch=catch, lit=lit))
    EVENTS.append(dict(frame=catch, kind="pendant_catch_sway", object=shade_ob.name))
_oem = next(n for n in M_opal.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
bake_input(M_opal.node_tree, _oem, "Emission Strength",
        [0.9 * max(p["lit"][i] for p in PENDANTS) for i in range(len(FRAMES))])  # shared material: on with the first

# --------------------------------------------------------------------------- dust motes (beat 1: a few, drifting; the beam lights them)
rd = random.Random(55)
mote_pts = [Vector((rd.uniform(0.4, RW - 0.4), rd.uniform(1.4, RD - 0.6), rd.uniform(0.3, RH - 0.25))) for _ in range(1400)]
mote_me = bpy.data.meshes.new("S05_dust_points")
mote_me.from_pydata([tuple(p) for p in mote_pts], [], [])
motes = bpy.data.objects.new("S05_dust_motes", mote_me)
room.objects.link(motes)
M_mote = principled("S05_dust_mote", (0.95, 0.93, 0.88), rough=0.6, Emission_Color=(0.9, 0.93, 1.0, 1), Emission_Strength=0.35)
gn = bpy.data.node_groups.new("S05_dust", "GeometryNodeTree")
gn.interface.new_socket("phase", in_out="INPUT", socket_type="NodeSocketFloat")
gn.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
gn.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
GN, GL = gn.nodes, gn.links
gi_, go_ = GN.new("NodeGroupInput"), GN.new("NodeGroupOutput")
pos = GN.new("GeometryNodeInputPosition")
noise = GN.new("ShaderNodeTexNoise")
noise.noise_dimensions = "4D"
noise.inputs["Scale"].default_value = 0.8
GL.new(pos.outputs[0], noise.inputs["Vector"])
GL.new(gi_.outputs["phase"], noise.inputs["W"])
sub = GN.new("ShaderNodeVectorMath")
sub.operation = "SUBTRACT"
sub.inputs[1].default_value = (0.5, 0.5, 0.5)
GL.new(noise.outputs["Color"], sub.inputs[0])
scl = GN.new("ShaderNodeVectorMath")
scl.operation = "SCALE"
scl.inputs["Scale"].default_value = 0.35
GL.new(sub.outputs[0], scl.inputs[0])
addp = GN.new("ShaderNodeVectorMath")
addp.operation = "ADD"
GL.new(pos.outputs[0], addp.inputs[0])
GL.new(scl.outputs[0], addp.inputs[1])
setp = GN.new("GeometryNodeSetPosition")
GL.new(gi_.outputs["Geometry"], setp.inputs["Geometry"])
GL.new(addp.outputs[0], setp.inputs["Position"])
ico = GN.new("GeometryNodeMeshIcoSphere")
ico.inputs["Radius"].default_value = 0.0022
ico.inputs["Subdivisions"].default_value = 1
iop = GN.new("GeometryNodeInstanceOnPoints")
GL.new(setp.outputs[0], iop.inputs["Points"])
GL.new(ico.outputs["Mesh"], iop.inputs["Instance"])
rv = GN.new("FunctionNodeRandomValue")
rv.data_type = "FLOAT"
next(i for i in rv.inputs if i.name == "Min" and i.type == "VALUE").default_value = 0.5
next(i for i in rv.inputs if i.name == "Max" and i.type == "VALUE").default_value = 1.5
GL.new(next(o for o in rv.outputs if o.type == "VALUE"), iop.inputs["Scale"])
smat = GN.new("GeometryNodeSetMaterial")
smat.inputs["Material"].default_value = M_mote
GL.new(iop.outputs[0], smat.inputs["Geometry"])
GL.new(smat.outputs[0], go_.inputs["Geometry"])
dmod = motes.modifiers.new("dust", "NODES")
dmod.node_group = gn
_pid = next(it.identifier for it in gn.interface.items_tree if it.item_type == "SOCKET" and it.in_out == "INPUT" and it.name == "phase")
_ph = [0.0]
for f in FRAMES[1:]:
    _ph.append(_ph[-1] + 0.004 + 0.006 * ss((f - SWEEP0) / 20) * (1 - ss((f - SWEEP1) / 30)))  # the beam stirs them a little
fc_bake(motes, getattr(dmod.properties.inputs, _pid).path_from_id("value"), FRAMES, _ph)
_dem = next(n for n in M_mote.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
bake_input(M_mote.node_tree, _dem, "Emission Strength", [0.35 * (1 - 0.8 * env(f)) for f in FRAMES])

# --------------------------------------------------------------------------- exterior (through the right-hand windows)
# user fix 2026-11-30: the same backdrop as scene 4 (real left building style, real trees, out of focus) — common/backdrop.py
import kit_building as KB  # noqa: E402
from common import backdrop as BD  # noqa: E402

BD.build(ext_coll, wall_x=RW, out_sign=+1, prefix="S05", principled=principled, new_obj=new_obj, box=box, NB=NB,
         hex_rgba=C.hex_rgba, KB=KB)

# --------------------------------------------------------------------------- the colour mask on every surface material
SKIP = {"S05_air_haze", "S05_dust_mote", BP.tunnel_material().name, BP.fragment_material().name, BP.spark_material().name,
        BP.veil_material().name}
n_masked = 0
for m in list(bpy.data.materials):
    if m.name in SKIP or m.node_tree is None:
        continue
    for p in [n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"]:
        inp = p.inputs["Base Color"]
        g = m.node_tree.nodes.new("ShaderNodeGroup")
        g.node_tree = reveal
        if inp.is_linked:
            src_sock = inp.links[0].from_socket
            m.node_tree.links.remove(inp.links[0])
            m.node_tree.links.new(src_sock, g.inputs[0])
        else:
            g.inputs[0].default_value = inp.default_value
        m.node_tree.links.new(g.outputs[0], inp)
        n_masked += 1
print("REVEAL_MASKED", n_masked)

# --------------------------------------------------------------------------- bookcase fill (user fix 2026-11-30)
shelf_fill = light_obj("S05_shelf_fill", "AREA", ((BC_X0 + BC_X1) / 2 + 0.2, RD - 1.9, 2.75), (math.radians(55), 0, math.radians(-8)),
                       shape="RECTANGLE", size=1.8, size_y=1.1, use_temperature=True, temperature=3700,
                       shadow_maximum_resolution=0.05)
fc_bake(shelf_fill.data, "energy", FRAMES, [70.0 * ss((f - 1018) / 22) for f in FRAMES])

# --------------------------------------------------------------------------- focus
def focus_dist(f):
    d = 7.4  # beat 1: the empty front wall
    d += (5.2 - 7.4) * ssr((f - 955) / 24)  # the desks landing
    d += (7.95 - 5.2) * ssr((f - 990) / 22)  # the board (writing) — sharp from ~1010 to the exit
    return d


fpos = [CAM_P[f] + cam_dir(f) * focus_dist(f) for f in FRAMES]
for i in range(3):
    fc_bake(focus, "location", FRAMES, [p[i] for p in fpos], index=i)

# --------------------------------------------------------------------------- V exit: blur on the turn
sc.render.use_motion_blur = True
for prop, val in (("motion_blur_steps", 1), ("motion_blur_position", "CENTER")):
    try:
        setattr(sc.eevee if hasattr(sc.eevee, prop) else sc.render, prop, val)
    except (AttributeError, TypeError):
        pass
VF.key_blur(sc, FRAMES, CUT)
EVENTS += [dict(frame=int(TILT0), kind="exit_tilt_up", until=int(VF.flip_start(CUT))),
           dict(frame=int(VF.flip_start(CUT)), kind="vertical_flip_whoosh", peak=F1, cut=CUT, until=int(VF.flip_end(CUT)))]

# --------------------------------------------------------------------------- clearance checks (every frame)
report = {"overlap": [], "below_floor": [], "pop_in_view": [], "wall": []}
WALL_BOXES = [(-0.3, 0.0, -0.3, RD + 0.3, 0, RH), (RW, RW + 0.3, -0.3, RD + 0.3, 0, RH), (-0.3, RW + 0.3, RD, RD + 0.3, 0, RH)]


def overlap(a, b, tol=0.003):
    return all(min(a[2 * i + 1], b[2 * i + 1]) - max(a[2 * i], b[2 * i]) > tol for i in range(3))


rest_bb = {}
for it in FILL:
    rest_bb[it["ob"].name] = world_bbox(it["ob"], it["mats"][F1])
for f in FRAMES:
    boxes = []
    for it in FILL:
        if not it["vis"][f]:
            continue
        M = it["mats"][f]
        bb = world_bbox(it["ob"], M)
        boxes.append((it, bb))
        if bb[4] < -0.0015:
            report["below_floor"].append((f, it["ob"].name, round(bb[4], 4)))
        for wb in WALL_BOXES:
            if overlap(bb, wb, tol=0.001):
                report["wall"].append((f, it["ob"].name))
        if f >= it["t0"] and f < it["t0"] + 1.0:  # first visible frame: must not pop in inside the frame
            ob = it["ob"]
            x0, x1, y0, y1, z0, z1 = bb
            corners = [Vector((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
            if any(in_view(f, c) for c in corners) and bb[5] < RH:
                report["pop_in_view"].append((f, ob.name))
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            (ia, a), (ib, b) = boxes[i], boxes[j]
            if ia["ob"] in ib["ob"].children_recursive:
                continue
            # objects that rest ON another (lamp/books on the teacher desk, dolls on the sideboard) touch at the contact plane
            if overlap(a, b):
                report["overlap"].append((f, ia["ob"].name, ib["ob"].name))
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402

report["pendant_card"], report["card_out_of_frame"] = [], []
sc.camera = cam


def screen_box(ob):
    pts = [world_to_camera_view(sc, cam, ob.matrix_world @ Vector(c)) for c in ob.bound_box]
    return min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts), max(p.y for p in pts)


cards_ = [o for o in bpy.data.objects if o.name.startswith("card_") and o.name.endswith("_body")]
globes_ = [o for o in bpy.data.objects if o.name.startswith("pendant_") and o.name.endswith("_globe")]
for f in range(1060, int(TILT0)):
    sc.frame_set(f)
    cb_ = [screen_box(o) for o in cards_]
    for g in globes_:
        gx0, gx1, gy0, gy1 = screen_box(g)
        for o, (x0, x1, y0, y1) in zip(cards_, cb_):
            if gx0 < x1 and x0 < gx1 and gy0 < y1 + 0.01 and y0 < gy1:
                report["pendant_card"].append((f, g.name, o.name))
                break
    for o, (x0, x1, y0, y1) in zip(cards_, cb_):
        if x0 < 0.004 or x1 > 0.996 or y1 > 0.996:
            report["card_out_of_frame"].append((f, o.name, round(x0, 3), round(x1, 3)))
sc.frame_set(1080)
print("FINAL_SCREEN cards x", round(min(screen_box(o)[0] for o in cards_), 3), "…", round(max(screen_box(o)[1] for o in cards_), 3),
      "card top", round(max(screen_box(o)[3] for o in cards_), 3), "globes y",
      [tuple(round(v, 3) for v in screen_box(g)[2:]) for g in globes_])
print("CLEARANCE", {k: len(v) for k, v in report.items()})
for k, v in report.items():
    for row in v[:12]:
        print("  ", k, row)

# --------------------------------------------------------------------------- render look: glare, probes
ng = bpy.data.node_groups.new("S05_COMPOSITE", "CompositorNodeTree")
ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
rl_ = ng.nodes.new("CompositorNodeRLayers")
gl_ = ng.nodes.new("CompositorNodeGlare")
for t_ in ("Bloom", "Fog Glow"):
    try:
        gl_.inputs["Type"].default_value = t_
        break
    except TypeError:
        pass
for k, v in (("Threshold", BP.GLARE_MIN_THRESHOLD), ("Strength", 0.4), ("Size", 0.55), ("Saturation", 1.0)):
    if k in gl_.inputs:
        gl_.inputs[k].default_value = v
gout = ng.nodes.new("NodeGroupOutput")
ng.links.new(rl_.outputs["Image"], gl_.inputs["Image"])
ng.links.new(gl_.outputs[0], gout.inputs[0])
sc.compositing_node_group = ng
sc.render.use_compositing = True

pd = bpy.data.lightprobes.new("ROOM_irradiance", "VOLUME")
probe = bpy.data.objects.new("ROOM_irradiance", pd)
probe.location = (RW / 2, RD / 2, RH / 2)
probe.scale = (RW / 2 - 0.05, RD / 2 - 0.05, RH / 2 - 0.02)
for prop, val in (("resolution_x", 12), ("resolution_y", 12), ("resolution_z", 5), ("capture_world", True),
                  ("dilation_radius", 2.0), ("surface_bias", 0.1), ("escape_bias", 0.2)):
    if hasattr(pd, prop):
        setattr(pd, prop, val)
room.objects.link(probe)
PROBE_FRAME = 930  # bake in the empty, cool room: no warm baked bounce in beat 1 (the warm look is direct light + fast GI)
if not FAST:
    sc.frame_set(PROBE_FRAME)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = probe
    probe.select_set(True)
    try:
        bpy.ops.object.lightprobe_cache_bake(subset="ALL")
        print("PROBES_BAKED")
    except RuntimeError as e:
        print(f"PROBE_BAKE_FAILED {e}")

# --------------------------------------------------------------------------- events + save
EVENTS.sort(key=lambda e: e["frame"])
EVENTS_JSON.parent.mkdir(parents=True, exist_ok=True)
EVENTS_JSON.write_text(json.dumps(dict(
    scene=SCENE_ID, beats=dict(beat1=F0, glow_gone=FADE_END, beat2_sweep=[SWEEP0, SWEEP1], track_end=TRACK_END,
                               tilt=TILT0, flip=[VF.flip_start(CUT), VF.flip_end(CUT)], cut=CUT, last_write=LAST_WRITE),
    events=EVENTS, clearance={k: len(v) for k, v in report.items()},
    fill=[dict(name=it["ob"].name, kind=it["kind"], land=round(it["land"], 2), h=round(it["h"], 2)) for it in FILL]),
    indent=1, ensure_ascii=False), encoding="utf-8")
print("EVENTS", EVENTS_JSON, len(EVENTS))
sc.camera = cam
sc.frame_set(F0)
sc["s05_notes"] = (f"ENTRY B book portal (tunnel to {F0 + BP.OPEN0}, opens to {F0 + BP.OPEN1}, glow gone {FADE_END}); sweep {SWEEP0}–{SWEEP1}; fill to {LAST_WRITE:.0f}; "
                   f"EXIT V: tilt {TILT0:.0f}, turn {VF.flip_start(CUT):.0f}–{VF.flip_end(CUT):.0f} (cut {CUT}). "
                   "Events: renders/_s05/events.json")
print("saved", C.save_scene(SCENE_ID))
