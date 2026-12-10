"""Scene 7 — "IT & Programming Room" (film frames 1350–1604, 8.5 s) → blender/scenes/s07_it.blend

    tools/py.sh tools/s07_textures.py            # first: board sequence + static textures
    "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --python blender/scripts/scene_07_it.py

User brief 2026-12-09 (decisions the same day: no caption; text only on the smart board, the "</>" sign and the two
posters; the board code names the school as ZIYO YOG’DUSI with U+2019; the entry starts from the scene-6 darkness;
the wall dive ends forward-AND-DOWN in a navy streak frame; one deterministic decaying jolt on the relay clunk).

Beats (local frame → film frame):
  0–18    (1350–1368) ENTRY X: out of the scene-6 vortex darkness an iris opens on the DARK room (silhouettes, blind
          slits of daylight; rack LEDs + "</>" sign at ~15 %). The camera drifts forward ~3 % for the whole scene.
  18–60   (1368–1410) faulty LED driver: the ceiling tiles flicker in seeded bursts (≤ 45 % of the final level,
          ≤ 3 bright pulses / s, no full-frame flash); one downlight sparks at 1392 and drops a few sparks.
  60      (1410) relay CLUNK → engine-like power-up: tiles light front → back, second-order response (≈ 110 %
          overshoot, settles), warm-gold; LED strips + sign ramp up, rack LEDs start blinking; one decaying jolt.
  72–102  (1422–1452) the 13 monitors boot one by one (navy → boot glow → code-editor UI), cyan light pools,
          keyboard backlights wake.
  96–162  (1446–1512) the smart board wakes (gold edge), the code is typed character by character, the output
          panel slides up (image sequence from tools/s07_textures.py on the board's emission).
  162–210 (1512–1560) the code melts like butter (in the board sequence); drips that leave the lower edge continue as
          3D drops (blender/cache/s07/board/drops.json), fall under gravity and form a glowing puddle with ripples.
  210–228 (1560–1578) the camera yaws left 38° toward the rack and the "</>" sign, translating (parallax).
  228–255 (1578–1604) exponential dive INTO the left wall (forward and down), RGB split at peak speed, through into a
          navy #0B1F4B frame with horizontal light streaks; 1601–1604 are the clean hand-off frames for scene 8.
"""

from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402
import build_kit as K  # noqa: E402
import kit_plants as KP  # noqa: E402

SCENE_ID = "s07_it"
SD = C.get_scene_def(SCENE_ID)
F0, F1 = SD["from"], SD["end"]  # 1350, 1604
assert (F0, F1) == (1350, 1604), (F0, F1)
FRAMES = list(range(F0, F1 + 1))
KIT = C.KIT_DIR / "school_kit.blend"
TEX = C.ASSETS_DIR / "textures" / "s07"
BOARD_SEQ = C.BLENDER_DIR / "cache" / "s07" / "board"
FONT_SIGN = C.ASSETS_DIR / "fonts" / "jetbrainsmono" / "JetBrainsMonoNL-Bold.ttf"  # SIL OFL 1.1 (glyph check: status.md)
EVENTS_JSON = C.RENDERS_DIR / "_s07" / "events.json"
G = 9.81 / 900.0  # m / frame²
rnd = random.Random(707)
EVENTS: list[dict] = []

TYPING = json.loads((BOARD_SEQ / "typing.json").read_text(encoding="utf-8"))
DROPS = json.loads((BOARD_SEQ / "drops.json").read_text(encoding="utf-8"))["drops"]

# --------------------------------------------------------------------------- beats (film frames)
L = lambda k: F0 + k  # noqa: E731  local → film
IRIS1 = L(18)
FLICK0, CLUNK = L(18), L(60)  # 1368, 1410
SPARK = 1392
BOOT0, BOOT1 = L(72), L(102)
WAKE = TYPING["wake"]  # 1446
MELT0, MELT1 = TYPING["melt"]
TURN0, TURN1 = L(210), L(228)  # 1560, 1578
DIVE1 = F1
HANDOFF0 = F1 - 3  # 1601–1604 clean navy streak frames

# --------------------------------------------------------------------------- room (x 0…9: left wall = rack/sign, right = windows; y 0…9: board at y = 9)
RW, RD, RH = 9.0, 9.0, 3.2
NAVY, CYAN, GOLD = "#0B1F4B", "#7DD3FC", "#FFC93C"
BOARD_W, BOARD_H = 3.1, 3.1 * 9 / 16
BOARD_CX, BOARD_Z0 = 4.5, 1.0
BOARD_Y = RD - 0.04 - 0.07  # glass surface: wall face 9.0, acoustic panels 0.04, board body 0.07

C.reset_scene()
sc = C.setup_scene(SCENE_ID, samples=64)
sc.render.filepath = str(C.RENDERS_DIR / SCENE_ID / "####")
ee = sc.eevee
for prop, val in (("volumetric_start", 0.1), ("volumetric_end", 14.0), ("volumetric_tile_size", "8"),
                  ("volumetric_samples", 32), ("volumetric_shadow_samples", 8), ("shadow_pool_size", "1024"), ("use_volumetric_shadows", True),
                  ("volumetric_light_clamp", 0.0), ("fast_gi_distance", 2.0)):
    try:
        setattr(ee, prop, val)
    except (AttributeError, TypeError):
        pass

PIECES = ["wall_segment", "wall_window", "door_frame", "ceiling_panel", "skirting", "corner_post"]
with bpy.data.libraries.load(str(KIT), link=False) as (src, dst):
    dst.collections = [f"PIECE_{p}" for p in PIECES]
kit_root = bpy.data.collections.new("KIT_pieces")
sc.collection.children.link(kit_root)
for p in PIECES:
    kit_root.children.link(bpy.data.collections[f"PIECE_{p}"])
bpy.context.view_layer.layer_collection.children["KIT_pieces"].exclude = True


def coll(name):
    c = bpy.data.collections.new(name)
    sc.collection.children.link(c)
    return c


ROOM, FURN, LIGHTS, FX, CAMC = (coll(n) for n in ("ROOM", "FURNITURE", "LIGHTS", "FX", "CAMERA"))


def inst(piece, loc, rot_z=0.0, c=ROOM):
    ob = bpy.data.objects.new(f"{piece}.inst", None)
    ob.instance_type = "COLLECTION"
    ob.instance_collection = bpy.data.collections[f"PIECE_{piece}"]
    ob.location = loc
    ob.rotation_euler = (0, 0, math.radians(rot_z))
    c.objects.link(ob)
    return ob


# Shared shell (design language A): kit walls, window frames, door, skirting, corner posts, ceiling system.
WINDOW_INST = []
for y in (0, 3, 6):  # right wall: windows (interior faces −X)
    WINDOW_INST.append(inst("wall_window", (RW, y + 3, 0), -90))
    inst("skirting", (RW, y + 3, 0), -90)
for y in (0, 3, 6):  # left wall (interior faces +X): the rack, the sign, the shelf — the camera dives into it
    inst("wall_segment", (0, y, 0), 90)
    inst("skirting", (0, y, 0), 90)
for x in (0, 3, 6):
    inst("wall_segment", (x, RD, 0), 0)  # front (board wall)
for x, piece in ((0, "wall_segment"), (3, "wall_segment"), (6, "door_frame")):  # back, door at the back right
    inst(piece, (x + 3, 0, 0), 180)
    if piece == "wall_segment":
        inst("skirting", (x + 3, 0, 0), 180)
for cx, cy in ((-0.2, RD), (-0.2, -0.2), (RW, -0.2), (RW, RD)):
    inst("corner_post", (cx, cy, 0))

# Room palette (docs/design-language.md → Room atmospheres, IT room): deep navy paint, graphite, glossy dark.
wall_paint = bpy.data.materials["KIT_wall_paint"]
wb = next(n for n in wall_paint.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
wb.inputs["Base Color"].default_value = C.hex_rgba("#1B2A52")
wb.inputs["Roughness"].default_value = 0.62
for ob in bpy.data.collections["PIECE_wall_window"].objects:  # glass must not block the sun (beams through the blinds)
    if ob.name.startswith("window_glass"):
        ob.visible_shadow = False


# --------------------------------------------------------------------------- helpers


class NB:
    def __init__(self, nt):
        self.nt, self.N, self.L = nt, nt.nodes, nt.links

    def _in(self, node, i, v):
        if v is None:
            return
        if isinstance(v, (int, float, tuple)):
            node.inputs[i].default_value = v
        else:
            self.L.new(v, node.inputs[i])

    def m(self, op, a, b=None, clamp=False):
        n = self.N.new("ShaderNodeMath")
        n.operation = op
        n.use_clamp = clamp
        self._in(n, 0, a)
        self._in(n, 1, b)
        return n.outputs[0]

    def sep(self, vec):
        n = self.N.new("ShaderNodeSeparateXYZ")
        self.L.new(vec, n.inputs[0])
        return n.outputs

    def comb(self, x, y, z):
        n = self.N.new("ShaderNodeCombineXYZ")
        for i, val in enumerate((x, y, z)):
            self._in(n, i, val)
        return n.outputs[0]

    def mix(self, fac, a, b, blend="MIX"):
        n = self.N.new("ShaderNodeMix")
        n.data_type = "RGBA"
        n.blend_type = blend
        for sock, val in (("Factor", fac), ("A", a), ("B", b)):
            if isinstance(val, (int, float, tuple)):
                n.inputs[sock].default_value = val
            else:
                self.L.new(val, n.inputs[sock])
        return n.outputs["Result"]

    def noise(self, vec, scale, detail=4.0, rough=0.5, out="Fac"):
        n = self.N.new("ShaderNodeTexNoise")
        if vec is not None:
            self.L.new(vec, n.inputs["Vector"])
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        return n.outputs[out]

    def ss(self, a, b, x):
        n = self.N.new("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP"
        n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = a, b
        self._in(n, 0, x)
        return n.outputs["Result"]

    def attr(self, name):
        n = self.N.new("ShaderNodeAttribute")
        n.attribute_type, n.attribute_name = "OBJECT", name
        return n.outputs["Fac"]


def fc_bake(idb, path, frames, values, index=-1, interp="LINEAR"):
    """One key per frame written straight into the F-curve (deterministic, fast)."""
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
    kp.foreach_set("interpolation", [{"CONSTANT": 0, "LINEAR": 1}[interp]] * len(frames))
    fc.update()
    return fc


def bake_prop(ob, name, values, frames=FRAMES):
    ob[name] = float(values[0])
    return fc_bake(ob, f'["{name}"]', frames, values)


def bake_input(nt, node, input_name, values, frames=FRAMES):
    idx = next(i for i, sk in enumerate(node.inputs) if sk.name == input_name)
    return fc_bake(nt, f'nodes["{node.name}"].inputs[{idx}].default_value', frames, values)


def bake_matrix(ob, frames, mats):
    ob.rotation_mode = "QUATERNION"
    quats, prev = [], None
    for m in mats:
        q = m.to_quaternion()
        if prev is not None and prev.dot(q) < 0:
            q.negate()
        quats.append(q)
        prev = q
    for i in range(3):
        fc_bake(ob, "location", frames, [m.to_translation()[i] for m in mats], index=i)
    for i in range(4):
        fc_bake(ob, "rotation_quaternion", frames, [q[i] for q in quats], index=i)
    for i in range(3):
        fc_bake(ob, "scale", frames, [m.to_scale()[i] for m in mats], index=i)


def bake_visibility(ob, visible):
    fc_bake(ob, "hide_render", FRAMES, [0 if v else 1 for v in visible], interp="CONSTANT")
    fc_bake(ob, "hide_viewport", FRAMES, [0 if v else 1 for v in visible], interp="CONSTANT")


ss = C.smoothstep


def clamp01(t):
    return 0.0 if t < 0 else 1.0 if t > 1 else t


def hexc(h):
    return C.hex_rgba(h)


def pbsdf(name, color, rough=0.5, metal=0.0, **kw):
    m, nt, b = K.new_material(name)
    b.inputs["Base Color"].default_value = hexc(color) if isinstance(color, str) else color
    K.bsdf_set(b, rough=rough, metal=metal, **kw)
    return m


def emit_mat(name, color, strength=1.0, attr=None, attr_gain=1.0):
    """Emission (optionally × an object property `attr` × gain), with a glossy coat over it."""
    m, nt, b = K.new_material(name)
    nb = NB(nt)
    col = hexc(color) if isinstance(color, str) else color
    b.inputs["Base Color"].default_value = (0.01, 0.01, 0.012, 1)
    K.bsdf_set(b, rough=0.25)
    b.inputs["Emission Color"].default_value = col
    if attr:
        nt.links.new(nb.m("MULTIPLY", nb.attr(attr), strength * attr_gain), b.inputs["Emission Strength"])
    else:
        b.inputs["Emission Strength"].default_value = strength
    return m


def mesh_obj(name, bm, mats, c=FURN, smooth=False, bevel=0.0):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    c.objects.link(ob)
    if bevel:
        md = ob.modifiers.new("bevel", "BEVEL")
        md.width, md.segments, md.limit_method = bevel, 2, "ANGLE"
        try:
            md.harden_normals = True
        except AttributeError:
            pass
    return ob


def box(bm, x0, x1, y0, y1, z0, z1, mi=0):
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r["verts"]:
        v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0), (z0 + z1) / 2 + v.co.z * (z1 - z0)))
    for f in {f for v in r["verts"] for f in v.link_faces}:
        f.material_index = mi
    return r


def cyl(bm, r, z0, z1, c=(0, 0), seg=24, mi=0, axis="Z"):
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=z1 - z0)
    rot = {"Z": Matrix.Identity(3), "X": Matrix.Rotation(math.pi / 2, 3, "Y"), "Y": Matrix.Rotation(-math.pi / 2, 3, "X")}[axis]
    for v in res["verts"]:
        v.co = rot @ (v.co + Vector((0, 0, (z0 + z1) / 2)))
        v.co += Vector((c[0], c[1], 0)) if axis == "Z" else Vector((0, c[0], c[1])) if axis == "X" else Vector((c[0], 0, c[1]))
    for f in {f for v in res["verts"] for f in v.link_faces}:
        f.material_index = mi
    return res


def img(path, colorspace="sRGB"):
    im = bpy.data.images.load(str(path), check_existing=True)
    im.colorspace_settings.name = colorspace
    return im


def tex_mat(name, path, rough=0.4, emit=0.0, alpha=False):
    m, nt, b = K.new_material(name)
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = img(path)
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    if alpha:
        nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    if emit:
        nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit
    K.bsdf_set(b, rough=rough)
    return m, nt, b, t


def uv_plane(name, w, h, mat, c=FURN):
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    vs = [bm.verts.new(v) for v in ((-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2))]
    f = bm.faces.new(vs)
    for lp, (u, v) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        lp[uv].uv = (u, v)
    return mesh_obj(name, bm, [mat], c)


# --------------------------------------------------------------------------- materials
M_floor = None
m, nt, b = K.new_material("S07_vinyl")  # dark polished vinyl tiles: soft reflections (the puddle glows in them)
nb = NB(nt)
tc = nt.nodes.new("ShaderNodeTexCoord")
br = nt.nodes.new("ShaderNodeTexBrick")
nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
br.inputs["Scale"].default_value = 1.0
br.inputs["Mortar Size"].default_value = 0.0025
br.inputs["Brick Width"].default_value = 1.2
br.inputs["Row Height"].default_value = 0.6
br.offset = 0.5
br.inputs["Color1"].default_value = hexc("#161C2B")
br.inputs["Color2"].default_value = hexc("#1A2132")
br.inputs["Mortar"].default_value = hexc("#0C0F18")
grain = nb.noise(tc.outputs["Object"], 18.0, 6.0, 0.6)
nt.links.new(nb.mix(0.12, br.outputs["Color"], grain, "OVERLAY"), b.inputs["Base Color"])
nt.links.new(nb.m("ADD", 0.12, nb.m("MULTIPLY", nb.noise(tc.outputs["Object"], 3.0, 3.0, 0.5), 0.12)), b.inputs["Roughness"])
K.bsdf_set(b, coat=0.35, coat_rough=0.08)
M_floor = m

M_acoustic = pbsdf("S07_acoustic_navy", NAVY, rough=0.92, sheen=0.3)
M_oak = pbsdf("S07_oak_light", "#C9A77C", rough=0.42, coat=0.2)
M_white = pbsdf("S07_white_desk", "#EEEDE8", rough=0.35)
M_metal_w = pbsdf("S07_powder_white", "#E2E3E4", rough=0.4, metal=0.3)
M_graphite = pbsdf("S07_graphite", "#2A2D33", rough=0.35, metal=0.4)
M_black = pbsdf("S07_black_plastic", "#0F1013", rough=0.3)
M_mesh = pbsdf("S07_chair_mesh", "#121317", rough=0.7, sheen=0.6)
M_alu = pbsdf("S07_aluminium", "#B9BCC2", rough=0.28, metal=1.0)
M_pad = pbsdf("S07_mouse_pad", "#1B1E26", rough=0.8)
M_glass_dark = pbsdf("S07_glass_tint", "#10141C", rough=0.03, transmission=0.85, ior=1.5)

# --------------------------------------------------------------------------- floor
bm = bmesh.new()
box(bm, 0, RW, 0, RD, -0.02, 0.0)
FLOOR = mesh_obj("floor_vinyl", bm, [M_floor], ROOM)

# --------------------------------------------------------------------------- ceiling: kit ceiling system, per-tile fixtures (individually driven)
cp_src = bpy.data.objects["ceiling_panel"]
cf_src = bpy.data.objects["ceiling_fixtures"]
dl_srcs = sorted([o for o in bpy.data.collections["PIECE_ceiling_panel"].objects if o.type == "LIGHT" and o.data.type == "SPOT"],
                 key=lambda o: o.name)
led_src = next(o for o in bpy.data.collections["PIECE_ceiling_panel"].objects if o.type == "LIGHT" and o.data.type == "AREA")
WARM = tuple(0.88 * a + 0.12 * b for a, b in zip(C.kelvin_rgba(3300)[:3], hexc(GOLD)[:3])) + (1.0,)
TILES = []
for ix in range(3):
    for iy in range(3):
        org = Vector((ix * 3.0, iy * 3.0, RH))
        panel = bpy.data.objects.new(f"ceiling_{ix}{iy}", cp_src.data)
        panel.location = org
        ROOM.objects.link(panel)
        fx = bpy.data.objects.new(f"ceiling_fixtures_{ix}{iy}", cf_src.data)
        fx.location = org
        ROOM.objects.link(fx)
        fx["lvl"] = 0.0
        for slot in fx.material_slots:
            slot.link = "OBJECT"
        mats = []
        for i, mm in enumerate(cf_src.data.materials):
            if mm.name.startswith("KIT_downlight_emit") or mm.name.startswith("KIT_ledstrip_emit"):
                nm = mm.copy()
                nm.name = f"S07_{mm.name}_{ix}{iy}"
                em = next(n for n in nm.node_tree.nodes if n.type == "EMISSION")
                em.inputs["Color"].default_value = WARM
                em.inputs["Strength"].default_value = 0.0
                fx.material_slots[i].material = nm
                mats.append((nm, em))
            else:
                fx.material_slots[i].material = mm
        spots = []
        for k, s in enumerate(dl_srcs):
            ld = s.data.copy()
            ld.name = f"S07_downlight_{ix}{iy}_{k}"
            ld.color = WARM[:3]
            ld.use_temperature = False
            ld.energy = 0.0
            ld.use_shadow = k in (0, 3)  # two of four per tile cast shadows (EEVEE shadow pool)
            lo = bpy.data.objects.new(ld.name, ld)
            lo.matrix_world = Matrix.Translation(org) @ s.matrix_world
            LIGHTS.objects.link(lo)
            spots.append(lo)
        TILES.append(dict(ix=ix, iy=iy, fx=fx, mats=mats, spots=spots, org=org))


def response(t, zeta=0.6, tp=6.0):
    """Second-order step response (smooth exponential rise, ≈ 9.5 % overshoot at t = tp frames, settles)."""
    if t <= 0:
        return 0.0
    wd = math.pi / tp
    wn = wd / math.sqrt(1 - zeta * zeta)
    return 1 - math.exp(-zeta * wn * t) * (math.cos(wd * t) + zeta / math.sqrt(1 - zeta * zeta) * math.sin(wd * t))


# Flicker (faulty LED driver): seeded bursts, tile power ≤ 0.65 (rendered frame brightness ≤ 45 % of the lit level, measured); 4 bursts in 1.4 s (< 3 / s).
BURSTS = [1372, 1381, SPARK, 1402]
fr = random.Random(7071)
FLICK = {}
for t_ in TILES:
    vals = {}
    lag = fr.randint(0, 1)
    for b0 in BURSTS:
        if True:  # every tile joins every burst (each with its own lag, amplitude and stutter pattern)
            amp = fr.uniform(0.5, 0.65)
            pattern = [1.0, 0.55, 0.45, 0.25, 0.1] if fr.random() < 0.5 else [0.9, 0.75, 0.4, 0.3, 0.1]  # one pulse per burst, uneven decay (photosensitivity: < 3 bright pulses / s)
            for k, p in enumerate(pattern):
                f = b0 + lag + k
                vals[f] = max(vals.get(f, 0), amp * p)
    for f in range(FLICK0, CLUNK):  # buzzing low glow between bursts
        if fr.random() < 0.18:
            vals[f] = max(vals.get(f, 0), fr.uniform(0.02, 0.07))
    FLICK[(t_["ix"], t_["iy"])] = vals
WAVE_DELAY = {2: 1, 1: 4, 0: 7}  # front row of tiles first (iy = 2 is next to the board), then toward the back


def tile_level(t_, f):
    if f < FLICK0:
        return 0.0
    if f < CLUNK:
        return FLICK[(t_["ix"], t_["iy"])].get(f, 0.0)
    return response(f - CLUNK - WAVE_DELAY[t_["iy"]] - 0.3 * t_["ix"])


SPOT_W, SLOT_EMIT, SPOT_EMIT = 46.0, 9.0, 16.0
for t_ in TILES:
    lv = [tile_level(t_, f) for f in FRAMES]
    lag = [tile_level(t_, f - 1) for f in FRAMES]  # downlights lag one frame behind the slot (driver hiccup)
    for nm, em in t_["mats"]:
        is_slot = "ledstrip" in nm.name
        bake_input(nm.node_tree, em, "Strength", [(SLOT_EMIT if is_slot else SPOT_EMIT) * v for v in (lv if is_slot else lag)])
    for s in t_["spots"]:
        fc_bake(s.data, "energy", FRAMES, [SPOT_W * v for v in lag])
    if (t_["ix"], t_["iy"]) == (1, 1):
        pass
    t_["levels"] = lv
EVENTS += [dict(frame=b0, kind="flicker_burst_buzz") for b0 in BURSTS if b0 != SPARK]
EVENTS += [dict(frame=SPARK, kind="spark_tzz"), dict(frame=CLUNK, kind="relay_clunk"),
           dict(frame=CLUNK + 1, kind="power_spool_up", until=CLUNK + 18), dict(frame=CLUNK + 18, kind="electrical_hum", until=TURN0)]

# Long linear pendant over the aisle (warm), part of the power-up wave.
bm = bmesh.new()
box(bm, 4.22, 4.38, 2.0, 7.6, 2.86, 2.92, 0)
box(bm, 4.24, 4.36, 2.02, 7.58, 2.855, 2.861, 1)
for y in (2.4, 7.2):
    cyl(bm, 0.003, 2.92, RH, c=(4.3, y), seg=6, mi=0)
M_lin_emit = emit_mat("S07_linear_emit", WARM, 8.0, attr="lvl")
LINEAR = mesh_obj("linear_pendant", bm, [M_graphite, M_lin_emit])
MID = next(t_ for t_ in TILES if (t_["ix"], t_["iy"]) == (1, 1))  # the pendant shares the faulty driver of the middle tile
lin_lvl = [response(f - CLUNK - 3) if f >= CLUNK else tile_level(MID, f) for f in FRAMES]
bake_prop(LINEAR, "lvl", lin_lvl)
ld = bpy.data.lights.new("linear_pendant_light", "AREA")
ld.shape, ld.size, ld.size_y = "RECTANGLE", 0.1, 5.5
ld.color = WARM[:3]
lo = bpy.data.objects.new("linear_pendant_light", ld)
lo.location = (4.3, 4.8, 2.84)
LIGHTS.objects.link(lo)
fc_bake(ld, "energy", FRAMES, [140.0 * v for v in lin_lvl])

# Cable tray along the ceiling by the left wall (wire basket).
bm = bmesh.new()
for x in (0.35, 0.65):
    box(bm, x - 0.006, x + 0.006, 0.0, RD, 2.86, 2.96)
for y in [0.15 + 0.25 * k for k in range(36)]:
    box(bm, 0.35, 0.65, y - 0.004, y + 0.004, 2.86, 2.868)
for y in (1.0, 4.0, 7.0):
    cyl(bm, 0.005, 2.96, RH, c=(0.5, y), seg=6)
mesh_obj("cable_tray", bm, [M_alu])
bm = bmesh.new()
for k, (x, z, col) in enumerate(((0.42, 2.895, 0), (0.47, 2.89, 1), (0.53, 2.897, 0), (0.58, 2.893, 2))):
    cyl(bm, 0.009, 0.0, RD, c=(x, z), seg=8, mi=col, axis="Y")
mesh_obj("tray_cables", bm, [pbsdf("S07_cable_grey", "#3A3F48", 0.5), pbsdf("S07_cable_blue", "#2E5BA8", 0.5),
                             pbsdf("S07_cable_yellow", "#C9A23A", 0.5)])

# --------------------------------------------------------------------------- front wall: acoustic panels, smart board, LED strips
bm = bmesh.new()
for i in range(15):
    for j in range(5):
        x0, z0 = 0.02 + i * 0.6, 0.12 + j * 0.62
        if z0 + 0.6 > RH:
            continue
        box(bm, x0 + 0.008, x0 + 0.592, RD - 0.04, RD, z0, z0 + 0.6)
mesh_obj("acoustic_panels", bm, [M_acoustic], ROOM, bevel=0.006)

# Smart board: thin bezel, glass, image-sequence emission (tools/s07_textures.py).
bx0, bx1 = BOARD_CX - BOARD_W / 2, BOARD_CX + BOARD_W / 2
bz1 = BOARD_Z0 + BOARD_H
bm = bmesh.new()
box(bm, bx0 - 0.035, bx1 + 0.035, BOARD_Y, RD - 0.04, BOARD_Z0 - 0.035, bz1 + 0.035, 0)
box(bm, bx0 - 0.006, bx1 + 0.006, BOARD_Y - 0.002, BOARD_Y + 0.004, BOARD_Z0 - 0.006, bz1 + 0.006, 1)  # inner gold edge
M_bezel_edge = emit_mat("S07_board_edge", GOLD, 6.0, attr="wake")
BEZEL = mesh_obj("board_bezel", bm, [M_black, M_bezel_edge])
wake_vals = [0.0 if f < WAKE else 1.4 * math.exp(-(f - WAKE) / 5.0) * (1 - math.exp(-(f - WAKE + 0.5) / 1.2)) + 0.25 * ss((f - WAKE) / 8)
             for f in FRAMES]
bake_prop(BEZEL, "wake", wake_vals)

first_png = BOARD_SEQ / f"{TYPING['first']:04d}.png"
board_img = bpy.data.images.load(str(first_png), check_existing=True)
board_img.source = "SEQUENCE"
board_img.colorspace_settings.name = "sRGB"
m, nt, b = K.new_material("S07_board_screen")
nb = NB(nt)
t = nt.nodes.new("ShaderNodeTexImage")
t.image = board_img
iu = t.image_user
iu.frame_duration = TYPING["last"] - TYPING["first"] + 1
iu.frame_start = TYPING["first"]
iu.frame_offset = TYPING["first"] - 1
iu.use_auto_refresh = True
iu.use_cyclic = False
b.inputs["Base Color"].default_value = (0.004, 0.005, 0.008, 1)
K.bsdf_set(b, rough=0.45, coat=0.0)  # anti-glare board glass
premul = nb.mix(t.outputs["Alpha"], (0, 0, 0, 1), t.outputs["Color"])
nt.links.new(premul, b.inputs["Emission Color"])
nt.links.new(nb.m("MULTIPLY", nb.attr("on"), 2.6), b.inputs["Emission Strength"])
BOARD = uv_plane("board_screen", BOARD_W, BOARD_H, m)
BOARD.location = (BOARD_CX, BOARD_Y - 0.003, BOARD_Z0 + BOARD_H / 2)
bake_prop(BOARD, "on", [clamp01((f - TYPING["first"] + 1) / 3.0) for f in FRAMES])  # the sequence exists from its first frame
bl = bpy.data.lights.new("board_glow", "AREA")  # the board lights the front of the room a little
bl.shape, bl.size, bl.size_y = "RECTANGLE", BOARD_W, BOARD_H
bl.color = (0.45, 0.6, 1.0)
blo = bpy.data.objects.new("board_glow", bl)
blo.location = (BOARD_CX, BOARD_Y - 0.05, BOARD_Z0 + BOARD_H / 2)
blo.rotation_euler = (math.radians(-90), 0, 0)
LIGHTS.objects.link(blo)
fc_bake(bl, "energy", FRAMES, [60.0 * clamp01((f - WAKE) / 6.0) * (1 - 0.5 * clamp01((f - MELT0) / 48)) for f in FRAMES])
EVENTS += [dict(frame=WAKE, kind="board_wake")]
for k in TYPING["keys"]:
    EVENTS.append(dict(frame=int(math.floor(k["frame"])), kind="key_enter_thock" if k["char"] == "\n" else "key_click",
                       char=k["char"]))
EVENTS += [dict(frame=TYPING["output"][1], kind="output_success_ting"), dict(frame=MELT0, kind="melt_stretch", until=MELT1)]

M_led_strip = emit_mat("S07_led_strip", CYAN, 14.0, attr="lvl")
for x in (bx0 - 0.32, bx1 + 0.32):
    bm = bmesh.new()
    box(bm, x - 0.016, x + 0.016, RD - 0.07, RD - 0.04, 0.85, 2.95, 0)
    box(bm, x - 0.011, x + 0.011, RD - 0.072, RD - 0.068, 0.86, 2.94, 1)
    so = mesh_obj(f"led_strip_{x:.1f}", bm, [M_alu, M_led_strip], ROOM)
    bake_prop(so, "lvl", [0.15 if f < CLUNK else 0.15 + 0.85 * ss((f - CLUNK - 2) / 12) for f in FRAMES])
    sl = bpy.data.lights.new(f"led_strip_light_{x:.1f}", "AREA")
    sl.shape, sl.size, sl.size_y = "RECTANGLE", 0.03, 2.0
    sl.color = hexc(CYAN)[:3]
    slo = bpy.data.objects.new(sl.name, sl)
    slo.location = (x, RD - 0.09, 1.9)
    slo.rotation_euler = (math.radians(-90), 0, 0)
    LIGHTS.objects.link(slo)
    fc_bake(sl, "energy", FRAMES, [18.0 * (0.15 if f < CLUNK else 0.15 + 0.85 * ss((f - CLUNK - 2) / 12)) for f in FRAMES])

# Posters (front wall right of the board — the right wall is windows and never in shot) and the wall clock.
for k, (fn, x) in enumerate((("poster_python.png", 7.15), ("poster_web_ai.png", 8.15))):
    pm, *_ = tex_mat(f"S07_poster_{k}", TEX / fn, rough=0.5)
    po = uv_plane(f"poster_{k}", 0.6, 0.9, pm, ROOM)
    po.location = (x, RD - 0.062, 1.75)
    bm = bmesh.new()  # thin graphite frame
    for (a0, a1, c0, c1) in ((-0.32, 0.32, 0.45, 0.47), (-0.32, 0.32, -0.47, -0.45), (-0.32, -0.3, -0.47, 0.47), (0.3, 0.32, -0.47, 0.47)):
        box(bm, x + a0, x + a1, RD - 0.07, RD - 0.04, 1.75 + c0, 1.75 + c1)
    mesh_obj(f"poster_frame_{k}", bm, [M_graphite], ROOM)
bm = bmesh.new()  # clock: no numerals, tick marks only; built facing −Y (into the room)
cyl(bm, 0.18, -0.03, 0.0, seg=48, mi=0, axis="Y")
cyl(bm, 0.165, -0.034, -0.03, seg=48, mi=1, axis="Y")
for k in range(12):
    a = k * math.pi / 6
    ln = 0.035 if k % 3 == 0 else 0.018
    r0 = 0.15 - ln
    cx, cz = math.sin(a), math.cos(a)
    rr = box(bm, -0.004, 0.004, -0.037, -0.034, r0, 0.15, 2)
    for v in rr["verts"]:
        v.co = Matrix.Rotation(a, 3, "Y") @ v.co
CLOCK = mesh_obj("wall_clock", bm, [M_graphite, pbsdf("S07_clock_face", "#E9E7E1", 0.5), M_black])
CLOCK.location = (1.45, RD - 0.04, 2.3)
for k, (ln, w, rate) in enumerate(((0.09, 0.008, 1.0 / (12 * 3600 * 30)), (0.13, 0.006, 1.0 / (3600 * 30)), (0.14, 0.002, 1.0 / (60 * 30)))):
    bm = bmesh.new()
    box(bm, -w, w, -0.003, 0.0, -0.02, ln)
    hand = mesh_obj(f"clock_hand_{k}", bm, [pbsdf("S07_gold_hand", GOLD, 0.3, 0.8) if k == 2 else M_black])
    hand.parent = CLOCK
    hand.location = (0, -0.038 - 0.004 * k, 0)
    base = (13 * 3600 + 25 * 60 + 12) * 30  # early afternoon (13:25), deterministic
    if k == 2:  # the second hand ticks once a second (seen from −Y, +angle about +Y turns clockwise)
        vals = [2 * math.pi * (((base + (f - F0)) // 30) % 60) / 60 for f in FRAMES]
    else:
        vals = [2 * math.pi * ((base + (f - F0)) * rate % 1.0) for f in FRAMES]
    fc_bake(hand, "rotation_euler", FRAMES, vals, index=1, interp="CONSTANT" if k == 2 else "LINEAR")

# --------------------------------------------------------------------------- right wall: blinds (thin slits of light), daylight
win_glass_src = bpy.data.objects["window_glass"]
gb = [Vector(c) for c in win_glass_src.bound_box]
gx0, gx1 = min(v.x for v in gb), max(v.x for v in gb)
gz0, gz1 = min(v.z for v in gb), max(v.z for v in gb)
M_slat = pbsdf("S07_blind_slat", "#D9DCE0", rough=0.45, metal=0.2)
for wi in WINDOW_INST:
    bm = bmesh.new()
    n = int((gz1 - gz0) / 0.045)
    for k in range(n):
        z = gz0 + 0.03 + k * 0.045
        r = bmesh.ops.create_cube(bm, size=1.0)
        S = Matrix.Diagonal((gx1 - gx0 - 0.04, 0.05, 0.0025, 1))
        R = Matrix.Rotation(math.radians(32), 4, "X")  # half-open: thin slits of sun
        bmesh.ops.transform(bm, matrix=Matrix.Translation(((gx0 + gx1) / 2, -0.13, z)) @ R @ S, verts=r["verts"])
    for x in (gx0 + 0.25, (gx0 + gx1) / 2, gx1 - 0.25):  # ladder cords
        box(bm, x - 0.002, x + 0.002, -0.16, -0.1, gz0, gz1)
    box(bm, gx0, gx1, -0.17, -0.09, gz1 - 0.02, gz1 + 0.05)  # head rail
    bo = mesh_obj("blinds", bm, [M_slat], ROOM)
    bo.matrix_world = wi.matrix_world
sky_m = emit_mat("S07_window_daylight", "#DCE6F2", 3.0)
sky = uv_plane("window_daylight", 12, 4, sky_m, ROOM)
sky.location, sky.rotation_euler = (RW + 1.2, RD / 2, 1.8), (0, 0, math.radians(90))
sky.visible_shadow = False
sun = bpy.data.lights.new("sun_afternoon", "SUN")
sun.energy, sun.angle = 6.0, math.radians(1.2)
sun.color = C.kelvin_rgba(5200)[:3]
suno = bpy.data.objects.new("sun_afternoon", sun)
LIGHTS.objects.link(suno)
C.set_sun_direction(suno, 24.0, -28.0)  # early afternoon, low through the right-hand windows → diagonal shafts

# Room air: thin haze for the shafts (volumetric), plus a dim navy world.
bm = bmesh.new()
box(bm, 0.02, RW - 0.25, 0.02, RD - 0.05, 0.01, RH - 0.02)
haze_m = bpy.data.materials.new("S07_haze")
haze_m.use_nodes = True
hn = haze_m.node_tree
hn.nodes.clear()
pv = hn.nodes.new("ShaderNodeVolumePrincipled")
pv.inputs["Density"].default_value = 0.011
pv.inputs["Anisotropy"].default_value = 0.55
pv.inputs["Color"].default_value = (0.92, 0.93, 0.96, 1)
hn.links.new(pv.outputs[0], hn.nodes.new("ShaderNodeOutputMaterial").inputs["Volume"])
haze = mesh_obj("room_haze", bm, [haze_m], FX)
haze.visible_shadow = False
world = bpy.data.worlds.new("W_s07_navy")
world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = hexc("#0B1F4B")
bg.inputs["Strength"].default_value = 0.04
sc.world = world

# --------------------------------------------------------------------------- desks, monitors, keyboards, chairs (3 rows × 2 double desks = 12 workstations)
ROWS_Y = (3.5, 5.0, 6.5)
DESK_X = (2.3, 6.3)
DESK_W, DESK_D, DESK_H = 1.4, 0.7, 0.75


def desk_mesh():
    bm = bmesh.new()
    box(bm, -DESK_W / 2, DESK_W / 2, -DESK_D / 2, DESK_D / 2, DESK_H - 0.028, DESK_H, 0)  # light-oak top
    box(bm, -DESK_W / 2, DESK_W / 2, -DESK_D / 2 - 0.002, -DESK_D / 2 + 0.002, DESK_H - 0.03, DESK_H, 1)  # white edge band
    for sx in (-1, 1):  # white powder-coated sled frame
        x = sx * (DESK_W / 2 - 0.05)
        box(bm, x - 0.02, x + 0.02, -DESK_D / 2 + 0.04, DESK_D / 2 - 0.04, DESK_H - 0.06, DESK_H - 0.028, 2)
        for y in (-DESK_D / 2 + 0.06, DESK_D / 2 - 0.06):
            box(bm, x - 0.02, x + 0.02, y - 0.02, y + 0.02, 0.0, DESK_H - 0.06, 2)
        box(bm, x - 0.02, x + 0.02, -DESK_D / 2 + 0.04, DESK_D / 2 - 0.04, 0.0, 0.02, 2)
    box(bm, -DESK_W / 2 + 0.08, DESK_W / 2 - 0.08, DESK_D / 2 - 0.05, DESK_D / 2 - 0.03, 0.3, DESK_H - 0.06, 1)  # modesty panel
    box(bm, -DESK_W / 2 + 0.12, DESK_W / 2 - 0.12, DESK_D / 2 - 0.2, DESK_D / 2 - 0.06, DESK_H - 0.16, DESK_H - 0.155, 3)  # cable tray
    for k in range(3):  # cable bundle in the tray + spine down to the floor box
        cyl(bm, 0.007, -DESK_W / 2 + 0.15, DESK_W / 2 - 0.15, c=(DESK_D / 2 - 0.13 + 0.015 * k, DESK_H - 0.145), seg=8, mi=4, axis="X")
    box(bm, 0.25, 0.29, DESK_D / 2 - 0.12, DESK_D / 2 - 0.08, 0.02, DESK_H - 0.16, 4)
    box(bm, 0.18, 0.36, DESK_D / 2 - 0.2, DESK_D / 2 - 0.02, 0.0, 0.03, 3)
    me = bpy.data.meshes.new("desk_double")
    bm.to_mesh(me)
    bm.free()
    for mm in (M_oak, M_white, M_metal_w, M_alu, M_black):
        me.materials.append(mm)
    return me


def chair_mesh():
    bm = bmesh.new()
    for k in range(5):  # 5-star base with casters
        a = k * 2 * math.pi / 5
        d = Vector((math.cos(a), math.sin(a), 0))
        p = d * 0.3
        rr = box(bm, -0.02, 0.02, 0, 0.3, 0.06, 0.09)
        for v in rr["verts"]:
            v.co = Matrix.Rotation(a - math.pi / 2, 3, "Z") @ v.co
        cyl(bm, 0.025, 0.0, 0.05, c=(p.x, p.y), seg=10, mi=0)
    cyl(bm, 0.025, 0.08, 0.42, seg=16, mi=2)
    box(bm, -0.24, 0.24, -0.23, 0.23, 0.42, 0.48, 1)  # seat (mesh)
    box(bm, -0.22, 0.22, -0.27, -0.24, 0.55, 1.02, 1)  # mesh back
    box(bm, -0.235, -0.215, -0.28, -0.23, 0.48, 1.04, 0)  # back frame
    box(bm, 0.215, 0.235, -0.28, -0.23, 0.48, 1.04, 0)
    box(bm, -0.235, 0.235, -0.28, -0.23, 1.02, 1.05, 0)
    for sx in (-1, 1):  # armrests
        box(bm, sx * 0.25 - 0.02, sx * 0.25 + 0.02, -0.05, 0.03, 0.48, 0.66, 0)
        box(bm, sx * 0.25 - 0.035, sx * 0.25 + 0.035, -0.16, 0.12, 0.66, 0.685, 0)
    me = bpy.data.meshes.new("chair_mesh")
    bm.to_mesh(me)
    bm.free()
    for mm in (M_black, M_mesh, M_alu):
        me.materials.append(mm)
    return me


SCREEN_MATS = []
for v_ in range(4):
    m, nt, b = K.new_material(f"S07_monitor_screen_{v_}")
    nb = NB(nt)
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = img(TEX / f"monitor_ui_{v_}.png")
    b.inputs["Base Color"].default_value = (0.003, 0.003, 0.005, 1)
    K.bsdf_set(b, rough=0.08, coat=0.5, coat_rough=0.03)
    boot_col = nb.mix(nb.attr("glow"), nb.mix(nb.attr("ui"), hexc("#0B1F4B"), t.outputs["Color"]), (0.55, 0.78, 1.0, 1.0))
    nt.links.new(boot_col, b.inputs["Emission Color"])
    nt.links.new(nb.m("MULTIPLY", nb.m("ADD", nb.attr("pw"), nb.m("MULTIPLY", nb.attr("glow"), 1.5)), 3.2), b.inputs["Emission Strength"])
    SCREEN_MATS.append(m)
M_kb_light = emit_mat("S07_kb_backlight", CYAN, 3.0, attr="kb")


def monitor_meshes():
    out = []
    for v_ in range(4):
        bm = bmesh.new()
        box(bm, -0.09, 0.09, -0.08, 0.06, 0.0, 0.012, 0)  # foot
        box(bm, -0.02, 0.02, 0.02, 0.045, 0.0, 0.25, 0)  # neck
        box(bm, -0.3, 0.3, -0.012, 0.012, 0.11, 0.46, 0)  # slim body
        box(bm, -0.292, 0.292, -0.0135, -0.012, 0.118, 0.452, 1)  # screen face (toward −Y)
        uvl = bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            if f.material_index == 1:
                for lp in f.loops:
                    lp[uvl].uv = ((lp.vert.co.x + 0.292) / 0.584, (lp.vert.co.z - 0.118) / 0.334)
        me = bpy.data.meshes.new(f"monitor_{v_}")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(M_black)
        me.materials.append(SCREEN_MATS[v_])
        out.append(me)
    return out


def keyboard_mesh():
    bm = bmesh.new()
    box(bm, -0.215, 0.215, -0.065, 0.065, 0.0, 0.012, 0)
    box(bm, -0.212, 0.212, -0.062, 0.062, 0.003, 0.0045, 2)  # backlight glow between the keys
    for r in range(5):
        x = -0.2
        while x < 0.19:
            w = 0.017 if not (r == 4 and abs(x + 0.06) < 0.02) else 0.12
            box(bm, x, min(0.2, x + w), -0.055 + r * 0.023, -0.055 + r * 0.023 + 0.018, 0.012, 0.018, 1)
            x += w + 0.0025
    bm.normal_update()
    me = bpy.data.meshes.new("keyboard")
    bm.to_mesh(me)
    bm.free()
    for mm in (M_alu, pbsdf("S07_keycaps", "#1A1C21", 0.45), M_kb_light):
        me.materials.append(mm)
    return me


def mouse_mesh():
    bm = bmesh.new()
    box(bm, -0.13, 0.13, -0.11, 0.11, 0.0, 0.003, 1)  # pad
    r = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=1.0)
    for v in r["verts"]:
        v.co = Vector((v.co.x * 0.032, v.co.y * 0.055, max(0.0, v.co.z) * 0.019 + 0.003))
    for f in {f for v in r["verts"] for f in v.link_faces}:
        f.material_index = 0
    me = bpy.data.meshes.new("mouse_pad")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(M_black)
    me.materials.append(M_pad)
    for p in me.polygons:
        p.use_smooth = True
    return me


me_desk, me_chair, me_mons, me_kb, me_mouse = desk_mesh(), chair_mesh(), monitor_meshes(), keyboard_mesh(), mouse_mesh()
WORKSTATIONS = []
for ri, y in enumerate(ROWS_Y):
    for dx in DESK_X:
        d = bpy.data.objects.new(f"desk_{ri}_{dx:.0f}", me_desk)
        d.location = (dx, y, 0)
        FURN.objects.link(d)
        for side in (-1, 1):
            sx = dx + side * DESK_W / 4
            WORKSTATIONS.append(dict(x=sx, y=y, row=ri))
# the teacher's desk (front right, beside the board; faces the class)
td = bpy.data.objects.new("teacher_desk", me_desk)
td.location, td.rotation_euler = (7.65, 7.85, 0), (0, 0, math.pi)
FURN.objects.link(td)
WORKSTATIONS.append(dict(x=7.65, y=7.85, row=3, teacher=True))

# Boot order: nearest row first (row 0 = back), left → right, ~2.5 frames apart (13 screens in 1422–1452).
order = sorted(range(len(WORKSTATIONS)), key=lambda i: (WORKSTATIONS[i]["row"], WORKSTATIONS[i]["x"]))
for n_, i in enumerate(order):
    WORKSTATIONS[i]["boot"] = BOOT0 + round(n_ * (BOOT1 - BOOT0 - 4) / (len(order) - 1))
SCREEN_LIGHT_W = 6.0
for i, ws in enumerate(WORKSTATIONS):
    teacher = ws.get("teacher", False)
    yaw = math.pi if teacher else 0.0
    sgn = -1 if teacher else 1  # +1: the student faces +Y (toward the board)
    mon = bpy.data.objects.new(f"monitor_{i:02d}", me_mons[i % 4])
    mon.location = (ws["x"], ws["y"] + sgn * 0.17, DESK_H)
    mon.rotation_euler = (0, 0, yaw)
    FURN.objects.link(mon)
    kb = bpy.data.objects.new(f"keyboard_{i:02d}", me_kb)
    kb.location = (ws["x"] - 0.04 * sgn, ws["y"] - sgn * 0.12, DESK_H)
    kb.rotation_euler = (0, 0, yaw)
    FURN.objects.link(kb)
    ms = bpy.data.objects.new(f"mouse_{i:02d}", me_mouse)
    ms.location = (ws["x"] + 0.27 * sgn, ws["y"] - sgn * 0.1, DESK_H)
    ms.rotation_euler = (0, 0, yaw + rnd.uniform(-0.15, 0.15))
    FURN.objects.link(ms)
    ch = bpy.data.objects.new(f"chair_{i:02d}", me_chair)
    ch.location = (ws["x"] + rnd.uniform(-0.05, 0.05), ws["y"] - sgn * rnd.uniform(0.58, 0.68), 0)
    ch.rotation_euler = (0, 0, yaw + rnd.uniform(-0.18, 0.18))
    FURN.objects.link(ch)
    b0 = ws["boot"]
    pw = [0.0 if f < b0 else 0.08 if f < b0 + 3 else 0.08 + 0.92 * ss((f - b0 - 3) / 4) for f in FRAMES]
    glow = [0.0 if f < b0 + 1 else math.exp(-((f - b0 - 2.5) / 1.6) ** 2) for f in FRAMES]
    ui = [ss((f - b0 - 3) / 4) for f in FRAMES]
    for nm_, vals in (("pw", pw), ("glow", glow), ("ui", ui)):
        bake_prop(mon, nm_, vals)
    bake_prop(kb, "kb", [ss((f - b0 - 1) / 5) for f in FRAMES])
    sl = bpy.data.lights.new(f"screen_light_{i:02d}", "AREA")  # cyan light pool on the desk
    sl.shape, sl.size, sl.size_y = "RECTANGLE", 0.55, 0.32
    sl.color = (0.5, 0.78, 1.0)
    slo = bpy.data.objects.new(sl.name, sl)
    slo.matrix_world = mon.matrix_world @ Matrix.Translation((0, -0.03, 0.285)) @ Matrix.Rotation(math.radians(-70), 4, "X")
    LIGHTS.objects.link(slo)
    sl.use_shadow = False
    fc_bake(sl, "energy", FRAMES, [SCREEN_LIGHT_W * (p + 1.5 * g) for p, g in zip(pw, glow)])
    EVENTS.append(dict(frame=b0, kind="monitor_blip", monitor=i, pitch_step=order.index(i)))

# --------------------------------------------------------------------------- left wall: rack, "</>" sign, shelf (placed from the dive path below)
# The camera path decides where it meets the wall; everything on the left wall is placed relative to that point.

# --------------------------------------------------------------------------- the camera
CAM_Z0, LENS = 1.9, 35.0
P0 = Vector((6.4, 1.9, CAM_Z0))
BOARD_C = Vector((BOARD_CX, BOARD_Y, BOARD_Z0 + BOARD_H / 2))
YAW0 = math.degrees(math.atan2(P0.x - BOARD_C.x, BOARD_C.y - P0.y))  # + = left of +Y
PITCH0 = -3.0
YAW_TURN = 38.0
PITCH_DIVE = -5.0  # forward AND down into the wall


def dir_yp(yaw_deg, pitch_deg):
    y, p = math.radians(yaw_deg), math.radians(pitch_deg)
    return Vector((-math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p)))


DRIFT = 0.03 * (BOARD_C - P0).length  # ~3 % forward dolly


def yaw_at(f):
    return YAW0 + YAW_TURN * C.ease_in_out_cubic((f - TURN0) / (TURN1 - TURN0))


def pitch_at(f):
    return PITCH0 + (PITCH_DIVE - PITCH0) * ss((f - TURN1 + 6) / 18)


def pos_pre_dive(f):
    u = clamp01((f - F0) / (TURN1 - F0))
    p = P0 + dir_yp(YAW0, 0) * DRIFT * (u * 0.85 + 0.15 * ss(u))
    tt = C.ease_in_out_sine((f - TURN0) / (TURN1 - TURN0))  # parallax: slide left + a little forward while turning
    return p + Vector((-0.45, 0.25, -0.05)) * tt


P_T1 = pos_pre_dive(TURN1)
D_T1 = dir_yp(yaw_at(TURN1 + 18), PITCH_DIVE)
WALL_X = 0.0
dist_wall = (P_T1.x - WALL_X - 0.02) / -D_T1.x
HIT = P_T1 + D_T1 * dist_wall
CONTACT = F1 - 6  # 1598: the lens reaches the wall surface
KDIVE = 4.0


def dive_s(f):
    """Exponential ease-in: 0 at TURN1, reaches the wall at CONTACT, keeps accelerating through."""
    t = (f - TURN1) / (CONTACT - TURN1)
    if t <= 0:
        return 0.0
    return dist_wall * (math.exp(KDIVE * t) - 1) / (math.exp(KDIVE) - 1)


def cam_pos(f):
    if f <= TURN1:
        return pos_pre_dive(f)
    # direction eases from the turn heading to the final dive heading over the first frames
    return P_T1 + D_T1 * dive_s(f)


def cam_dir(f):
    return dir_yp(yaw_at(f), pitch_at(f))


def shake(f):
    """One deterministic jolt on the relay clunk: a few pixels, decaying (not random camera shake)."""
    t = f - CLUNK
    if t < 0 or t > 14:
        return 0.0, 0.0
    a = 0.16 * math.exp(-t / 3.5)
    return a * math.sin(t * 2.3), 0.6 * a * math.sin(t * 3.1 + 0.8)


assert 5.6 < HIT.y < 7.8 and 1.0 < HIT.z < 1.8, f"dive meets the wall at {HIT}"
rig, cam, focus = C.make_camera_rig("RIG", lens=LENS, location=P0, fstop=4.0)
C.set_lens(cam, LENS)
cam.data.clip_start = 0.005
for o in (rig, focus, cam):
    for c_ in o.users_collection:
        c_.objects.unlink(o)
    CAMC.objects.link(o)
mats = []
for f in FRAMES:
    d = cam_dir(f)
    q = d.to_track_quat("-Z", "Y")
    sy, sp = shake(f)
    R = q.to_matrix().to_4x4() @ Matrix.Rotation(math.radians(sp), 4, "X") @ Matrix.Rotation(math.radians(sy), 4, "Y")
    mats.append(Matrix.Translation(cam_pos(f)) @ R)
bake_matrix(rig, FRAMES, mats)
for i in range(3):
    fc_bake(focus, "location", FRAMES, [(cam_pos(f) + cam_dir(f) * (7.0 if f < TURN0 else max(0.3, (HIT - cam_pos(f)).length)))[i]
                                        for f in FRAMES], index=i)
cam.data.dof.aperture_fstop = 5.6
EVENTS += [dict(frame=TURN0, kind="whip_pan_whoosh", until=TURN1), dict(frame=TURN1, kind="dive_rising_whoosh", until=F1),
           dict(frame=CONTACT, kind="wall_penetration_thump"), dict(frame=HANDOFF0, kind="handoff_navy_streak", until=F1)]

# --------------------------------------------------------------------------- left wall content (relative to the dive's wall point)
SIGN_Y, SIGN_Z = HIT.y - 0.25, HIT.z + 0.42
fnt = bpy.data.fonts.load(str(FONT_SIGN))
cu = bpy.data.curves.new("sign_code", "FONT")
cu.body = "</>"
cu.font = fnt
cu.size = 0.42
cu.align_x, cu.align_y = "CENTER", "CENTER"
cu.extrude = 0.012
cu.bevel_depth = 0.006
cu.bevel_resolution = 3
M_neon = emit_mat("S07_neon_cyan", CYAN, 18.0, attr="lvl")
SIGN = bpy.data.objects.new("sign_code", cu)
SIGN.data.materials.append(M_neon)
SIGN.location = (0.06, SIGN_Y, SIGN_Z)
SIGN.rotation_euler = (math.radians(90), 0, math.radians(90))  # text faces +X (into the room), reads left → right
FURN.objects.link(SIGN)
sign_lvl = [0.15 if f < CLUNK + 2 else 0.15 + 0.85 * response(f - CLUNK - 2, zeta=0.7, tp=7) for f in FRAMES]
bake_prop(SIGN, "lvl", sign_lvl)
bm = bmesh.new()  # dark backplate with stand-offs
box(bm, 0.0, 0.025, SIGN_Y - 0.62, SIGN_Y + 0.62, SIGN_Z - 0.3, SIGN_Z + 0.3)
mesh_obj("sign_backplate", bm, [M_graphite], FURN, bevel=0.004)
sgl = bpy.data.lights.new("sign_glow", "AREA")
sgl.shape, sgl.size, sgl.size_y = "RECTANGLE", 1.0, 0.4
sgl.color = hexc(CYAN)[:3]
sglo = bpy.data.objects.new("sign_glow", sgl)
sglo.location, sglo.rotation_euler = (0.12, SIGN_Y, SIGN_Z), (0, math.radians(-90), 0)
LIGHTS.objects.link(sglo)
fc_bake(sgl, "energy", FRAMES, [25.0 * v for v in sign_lvl])

# Server / network rack with a glass front (left of the sign as seen from the room).
RY0, RY1 = SIGN_Y - 1.75, SIGN_Y - 1.05
bm = bmesh.new()
box(bm, 0.0, 0.62, RY0, RY1, 0.0, 2.0, 0)
for k in range(9):  # 1U/2U units with ports
    z = 0.25 + k * 0.17
    box(bm, 0.5, 0.58, RY0 + 0.05, RY1 - 0.05, z, z + 0.14, 1)
    for j in range(16):
        y = RY0 + 0.1 + j * 0.028
        box(bm, 0.575, 0.582, y, y + 0.016, z + 0.04, z + 0.06, 0)
RACK = mesh_obj("server_rack", bm, [M_black, M_graphite], FURN, bevel=0.004)
bm = bmesh.new()
box(bm, 0.635, 0.645, RY0 + 0.02, RY1 - 0.02, 0.05, 1.95)
mesh_obj("rack_glass_door", bm, [M_glass_dark], FURN)
bm = bmesh.new()  # status LEDs: per-face seed, blinking by hash of the frame (deterministic)
seed_l = bm.faces.layers.float.new("seed")
lr = random.Random(71)
for k in range(9):
    z = 0.25 + k * 0.17
    for j in range(22):
        y = RY0 + 0.09 + j * 0.022
        zz = z + 0.1 + (0.02 if j % 2 else 0.0)
        r = box(bm, 0.582, 0.586, y, y + 0.006, zz, zz + 0.006)
        s = lr.random()
        for f_ in {f for v in r["verts"] for f in v.link_faces}:
            f_[seed_l] = s
me_led = bpy.data.meshes.new("rack_leds")
bm.to_mesh(me_led)
bm.free()
m, nt, b = K.new_material("S07_rack_led")
nb = NB(nt)
at = nt.nodes.new("ShaderNodeAttribute")
at.attribute_type, at.attribute_name = "GEOMETRY", "seed"
tt = nb.attr("t")
rate = nb.m("ADD", 2.0, nb.m("MULTIPLY", at.outputs["Fac"], 9.0))
tick = nb.m("FLOOR", nb.m("DIVIDE", tt, rate))
h = nb.m("FRACT", nb.m("MULTIPLY", nb.m("SINE", nb.m("ADD", nb.m("MULTIPLY", at.outputs["Fac"], 91.7), nb.m("MULTIPLY", tick, 12.9898))), 43758.5))
blink = nb.m("GREATER_THAN", h, 0.35)
live = nb.attr("live")
lvl = nb.m("ADD", nb.m("MULTIPLY", nb.m("SUBTRACT", 1.0, live), 0.15), nb.m("MULTIPLY", live, blink))
# colour: mostly cyan; a few tiny green/amber/red LEDs (allowed only here, rack status lights)
col = nb.mix(nb.ss(0.9, 0.91, at.outputs["Fac"]), nb.mix(nb.ss(0.8, 0.81, at.outputs["Fac"]), hexc(CYAN), (0.2, 1.0, 0.35, 1)), (1.0, 0.2, 0.15, 1))
b.inputs["Base Color"].default_value = (0.02, 0.02, 0.02, 1)
nt.links.new(col, b.inputs["Emission Color"])
nt.links.new(nb.m("MULTIPLY", lvl, 30.0), b.inputs["Emission Strength"])
me_led.materials.append(m)
LEDS = bpy.data.objects.new("rack_leds", me_led)
FURN.objects.link(LEDS)
bake_prop(LEDS, "t", [float(f) for f in FRAMES])
bake_prop(LEDS, "live", [0.0 if f < CLUNK + 4 else 1.0 for f in FRAMES])

# Shelf with a small robotics kit, a 3D printer and a VR headset (right of the sign, as seen from the room).
SY0, SY1 = SIGN_Y + 0.75, min(RD - 0.35, SIGN_Y + 2.0)
bm = bmesh.new()
box(bm, 0.0, 0.32, SY0, SY1, 1.18, 1.21, 0)
for y in (SY0 + 0.1, SY1 - 0.1):
    box(bm, 0.0, 0.25, y - 0.01, y + 0.01, 1.08, 1.18, 1)
box(bm, 0.0, 0.42, SY0, SY1, 0.0, 0.78, 0)  # low cabinet below
box(bm, 0.0, 0.43, SY0 + 0.01, SY1 - 0.01, 0.78, 0.8, 0)
mesh_obj("shelf_cabinet", bm, [M_white, M_graphite], FURN, bevel=0.004)
yc = SY0 + 0.25
bm = bmesh.new()  # robot kit: chassis, 4 wheels, sensor head, a cyan LED eye bar
box(bm, 0.08, 0.24, yc - 0.1, yc + 0.1, 1.24, 1.30, 0)
for sx in (0.08, 0.24):
    for sy in (yc - 0.08, yc + 0.08):
        cyl(bm, 0.03, sx - 0.012 if sx < 0.1 else sx, sx if sx < 0.1 else sx + 0.012, c=(sy, 1.24), seg=16, mi=1, axis="X")
box(bm, 0.13, 0.19, yc - 0.035, yc + 0.035, 1.30, 1.35, 0)
box(bm, 0.19, 0.192, yc - 0.03, yc + 0.03, 1.32, 1.335, 2)
mesh_obj("robot_kit", bm, [pbsdf("S07_robot_white", "#E8EAEE", 0.35), M_black, M_neon], FURN, bevel=0.003)
yp = yc + 0.5
bm = bmesh.new()  # 3D printer: frame, bed, gantry, nozzle, a small print
for (x, y) in ((0.04, yp - 0.2), (0.3, yp - 0.2), (0.04, yp + 0.2), (0.3, yp + 0.2)):
    box(bm, x - 0.01, x + 0.01, y - 0.01, y + 0.01, 1.21, 1.62)
box(bm, 0.03, 0.31, yp - 0.21, yp + 0.21, 1.61, 1.63)
box(bm, 0.05, 0.29, yp - 0.17, yp + 0.17, 1.30, 1.31, 1)
box(bm, 0.05, 0.29, yp - 0.005, yp + 0.005, 1.48, 1.5)
box(bm, 0.15, 0.19, yp - 0.03, yp + 0.03, 1.44, 1.5, 2)
cyl(bm, 0.035, 1.31, 1.36, c=(0.17, yp), seg=16, mi=3)
mesh_obj("printer_3d", bm, [M_graphite, M_black, M_alu, pbsdf("S07_pla_gold", GOLD, 0.4)], FURN, bevel=0.002)
yv = SY1 - 0.25
bm = bmesh.new()  # VR headset (unbranded): visor + strap
r = bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=1.0)
for v in r["verts"]:
    v.co = Vector((0.16 + v.co.x * 0.05, yv + v.co.y * 0.1, 1.27 + v.co.z * 0.055))
res = bmesh.ops.create_circle(bm, segments=32, radius=0.09)
tor = bmesh.ops.extrude_edge_only(bm, edges=[e for e in bm.edges if all(v in res["verts"] for v in e.verts)])
for v in res["verts"]:
    v.co = Vector((0.08 + v.co.x * 0.9, yv + v.co.y * 1.05, 1.26))
for v in [e for e in tor["geom"] if isinstance(e, bmesh.types.BMVert)]:
    v.co = Vector((v.co.x, v.co.y, 1.29))
for f in bm.faces:
    f.material_index = 0 if f.calc_center_median().x > 0.105 else 1
mesh_obj("vr_headset", bm, [pbsdf("S07_vr_white", "#F0F0F2", 0.3), M_black], FURN, smooth=True)

# Corner plant (front right) — kit palm, real geometry.
pm_ = KP.palm_materials()
bm = bmesh.new()
cyl(bm, 0.24, 0.0, 0.52, c=(8.45, 8.45), seg=32)
mesh_obj("plant_pot", bm, [pbsdf("S07_pot_graphite", "#2B2E34", 0.55)], FURN, bevel=0.01)
KP.potted_palm("plant", (8.45, 8.45, 0.49), FURN, pm_, random.Random(17), height=1.5, spread=0.85, soil_radius=0.22)

# Warm rim light (gold) from the front left, after power-up.
rl = bpy.data.lights.new("rim_gold", "AREA")
rl.shape, rl.size, rl.size_y = "RECTANGLE", 2.0, 0.4
rl.color = hexc(GOLD)[:3]
rlo = bpy.data.objects.new("rim_gold", rl)
rlo.location = (1.2, 8.4, 2.9)
C.look_at(rlo, (5.0, 2.5, 0.8))
LIGHTS.objects.link(rlo)
fc_bake(rl, "energy", FRAMES, [12.0 * (response(f - CLUNK - 4) if f >= CLUNK else 0.0) for f in FRAMES])

# --------------------------------------------------------------------------- spark (1392): flash + a few falling sparks
SPARK_P = TILES[[(t_["ix"], t_["iy"]) for t_ in TILES].index((1, 2))]["org"] + Vector((0.75, 2.25, -0.02))
spl = bpy.data.lights.new("spark_flash", "POINT")
spl.color, spl.shadow_soft_size = (1.0, 0.75, 0.45), 0.02
splo = bpy.data.objects.new("spark_flash", spl)
splo.location = SPARK_P + Vector((0, 0, -0.03))
LIGHTS.objects.link(splo)
fc_bake(spl, "energy", FRAMES, [60.0 * math.exp(-max(0, f - SPARK) / 1.2) if f >= SPARK else 0.0 for f in FRAMES])
M_spark = emit_mat("S07_spark", (1.0, 0.62, 0.25, 1), 60.0, attr="heat")
sr = random.Random(1392)
for k in range(9):
    bm = bmesh.new()
    rr = bmesh.ops.create_uvsphere(bm, u_segments=6, v_segments=4, radius=1.0)
    for v in rr["verts"]:
        v.co = Vector((v.co.x * 0.003, v.co.y * 0.003, v.co.z * 0.012))
    sp_ob = mesh_obj(f"spark_{k}", bm, [M_spark], FX)
    sp_ob.visible_shadow = False
    v0 = Vector((sr.uniform(-1, 1), sr.uniform(-1, 1), sr.uniform(-0.2, 0.6))).normalized() * sr.uniform(0.02, 0.05)
    t0 = SPARK + sr.randint(0, 2)
    life = sr.uniform(9, 16)
    mats, heat = [], []
    for f in FRAMES:
        t = max(0.0, f - t0)
        p = SPARK_P + v0 * t + Vector((0, 0, -0.5 * G * t * t))
        vel = v0 + Vector((0, 0, -G * t))
        q = vel.normalized().to_track_quat("Z", "Y") if vel.length > 1e-6 else Matrix.Identity(3).to_quaternion()
        mats.append(Matrix.Translation(p) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((1, 1, 1 + 25 * vel.length, 1)))
        heat.append(0.0 if f < t0 or t > life else (1 - t / life) ** 1.5)
    bake_matrix(sp_ob, FRAMES, mats)
    bake_prop(sp_ob, "heat", heat)

# --------------------------------------------------------------------------- melt: 3D drops off the lower edge, puddle, ripples
M_drop = {}


def drop_material(rgb):
    key = tuple(round(c, 1) for c in rgb)
    if key not in M_drop:
        lin = tuple(C.srgb_to_linear(c) for c in rgb) + (1.0,)
        m, nt, b = K.new_material(f"S07_liquid_{len(M_drop)}")
        b.inputs["Base Color"].default_value = lin
        K.bsdf_set(b, rough=0.05, coat=1.0, coat_rough=0.02)
        b.inputs["Emission Color"].default_value = lin
        b.inputs["Emission Strength"].default_value = 4.0
        M_drop[key] = m
    return M_drop[key]


DROP_Y = BOARD_Y - 0.02
PUDDLE_C = Vector((BOARD_CX, RD - 0.55, 0.002))
impacts = []
for k, d in enumerate(DROPS):
    x = bx0 + d["u"] * BOARD_W
    z0 = BOARD_Z0
    t_exit = d["frame"]
    vy = -0.006 - 0.004 * (k % 3)  # drifts a little off the wall while falling
    t_hit = t_exit + math.sqrt(2 * (z0 - 0.01) / G)
    land = Vector((x, DROP_Y + vy * (t_hit - t_exit), 0.0))
    impacts.append((t_hit, land, d["rgb"]))
    bm = bmesh.new()
    rr = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=1.0)
    for v in rr["verts"]:  # teardrop: pointed on top
        zt = v.co.z
        v.co = Vector((v.co.x * (1 - 0.45 * max(0, zt)), v.co.y * (1 - 0.45 * max(0, zt)), zt * (1.0 + 0.6 * max(0, zt)))) * 0.018
    dob = mesh_obj(f"code_drop_{k:02d}", bm, [drop_material(d["rgb"])], FX, smooth=True)
    mats, vis = [], []
    for f in FRAMES:
        t = f - t_exit
        if t < 0:
            mats.append(Matrix.Translation((x, DROP_Y, z0)))
            vis.append(False)
            continue
        z = max(0.0, z0 - 0.5 * G * t * t)
        vz = G * t
        stretch = 1.0 + min(1.6, vz * 18)
        squash = 1 / math.sqrt(stretch)
        mats.append(Matrix.Translation((x, DROP_Y + vy * min(t, t_hit - t_exit), z + 0.018 * stretch)) @ Matrix.Diagonal((squash, squash, stretch, 1)))
        vis.append(f < t_hit)
    bake_matrix(dob, FRAMES, mats)
    bake_visibility(dob, vis)
    EVENTS.append(dict(frame=int(round(t_hit)), kind="drop_plip", pitch=round(0.8 + 0.4 * ((k * 37) % 11) / 10, 2)))

# Puddle where the drops land: grows (ease-out) from the first impact, glows, reflects on the vinyl.
xs = [p.x for _, p, _ in impacts] or [BOARD_CX]
PUDDLE_C = Vector(((min(xs) + max(xs)) / 2, (sum(p.y for _, p, _ in impacts) / max(1, len(impacts))) - 0.3, 0.003))
p_w = max(1.0, (max(xs) - min(xs)) + 0.6)
pm, nt, b, t = tex_mat("S07_puddle", TEX / "puddle.png", rough=0.04, emit=3.0, alpha=True)
K.bsdf_set(b, coat=1.0, coat_rough=0.01)
pm.surface_render_method = "BLENDED"
PUD = uv_plane("code_puddle", 1.0, 1.0, pm, FX)
PUD.rotation_euler = (math.radians(-90), 0, 0)
PUD.visible_shadow = False
t_first = min((ti for ti, _, _ in impacts), default=MELT0 + 20)
scale = [0.0 if f < t_first else C.ease_out_cubic((f - t_first) / (MELT1 + 12 - t_first)) for f in FRAMES]
bake_matrix(PUD, FRAMES, [Matrix.Translation(PUDDLE_C) @ Matrix.Rotation(math.radians(-90), 4, "X") @
                          Matrix.Diagonal((max(1e-3, p_w * s), 1, max(1e-3, 0.95 * s), 1)) for s in scale])
pl = bpy.data.lights.new("puddle_glow", "AREA")
pl.shape, pl.size, pl.size_y = "ELLIPSE", p_w, 0.8
pl.color = (0.55, 0.7, 1.0)
plo = bpy.data.objects.new("puddle_glow", pl)
plo.location = PUDDLE_C + Vector((0, 0, 0.05))
plo.rotation_euler = (math.pi, 0, 0)
LIGHTS.objects.link(plo)
pl.use_shadow = False
fc_bake(pl, "energy", FRAMES, [30.0 * s for s in scale])
EVENTS.append(dict(frame=int(round(t_first)), kind="puddle_splash"))
M_ripple = emit_mat("S07_ripple", CYAN, 2.2, attr="fade")
for k, (ti, p, rgb) in enumerate(impacts):
    bm = bmesh.new()
    res = bmesh.ops.create_circle(bm, segments=48, radius=1.0)
    ex = bmesh.ops.extrude_edge_only(bm, edges=bm.edges[:])
    for v in [g for g in ex["geom"] if isinstance(g, bmesh.types.BMVert)]:
        v.co *= 0.965
    rp = mesh_obj(f"ripple_{k:02d}", bm, [M_ripple], FX)
    rp.visible_shadow = False
    mats, fade = [], []
    for f in FRAMES:
        t = f - ti
        r_ = 0.01 + 0.03 * max(0, t) ** 0.7
        mats.append(Matrix.Translation((p.x, p.y, 0.006)) @ Matrix.Diagonal((r_, r_, 1, 1)))
        fade.append(0.0 if t < 0 else math.exp(-t / 4.5))
    bake_matrix(rp, FRAMES, mats)
    bake_prop(rp, "fade", fade)

# --------------------------------------------------------------------------- dust motes (deterministic slow drift, lit by the shafts)
M_dust = emit_mat("S07_dust_mat", "#FFF1DC", 0.15)
for k in range(2):
    bm = bmesh.new()
    dr = random.Random(900 + k)
    for _ in range(420):
        c0 = Vector((dr.uniform(0.5, 8.5), dr.uniform(1.0, 8.8), dr.uniform(0.3, 2.9)))
        s = dr.uniform(0.0012, 0.0024)
        rr = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=s)
        for v in rr["verts"]:
            v.co += c0
    dob = mesh_obj(f"dust_{k}", bm, [M_dust], FX)
    dob.visible_shadow = False
    vel = Vector(((0.0009, -0.0006, 0.0004), (-0.0007, 0.0005, -0.0003))[k])
    bake_matrix(dob, FRAMES, [Matrix.Translation(vel * (f - F0)) @ Matrix.Rotation(0.0004 * (f - F0) * (1 if k else -1), 4, "Z")
                              for f in FRAMES])

# --------------------------------------------------------------------------- camera-space veils: iris entry, vignette, navy streak exit
def veil_plane(name, mat, dist):
    w = 2 * dist * (18.0 / LENS) * 1.15
    h = w * 9 / 16 * 1.15
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    vs = [bm.verts.new(v) for v in ((-w / 2, -h / 2, -dist), (w / 2, -h / 2, -dist), (w / 2, h / 2, -dist), (-w / 2, h / 2, -dist))]
    f = bm.faces.new(vs)
    for lp, (u, v) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        lp[uvl].uv = (u, v)
    ob = mesh_obj(name, bm, [mat], CAMC)
    ob.parent = cam
    ob.visible_shadow = False
    for attr_ in ("visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"):
        if hasattr(ob, attr_):
            setattr(ob, attr_, False)
    return ob


def veil_material(name, kind):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    nb = NB(nt)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    uvs = nb.sep(tc.outputs["UV"])
    ux = nb.m("MULTIPLY", nb.m("SUBTRACT", uvs[0], 0.5), 1.78)
    uy = nb.m("SUBTRACT", uvs[1], 0.5)
    r = nb.m("SQRT", nb.m("ADD", nb.m("MULTIPLY", ux, ux), nb.m("MULTIPLY", uy, uy)))
    if kind == "iris":
        # scene-6 darkness (≤ 3/255, faint deep-blue drift) → an iris opens; a gentle vignette stays all scene
        iris = nb.attr("iris")
        drift = nb.noise(nb.comb(ux, uy, nb.attr("drift")), 2.5, 3.0, 0.6)
        dark = nb.mix(nb.ss(0.45, 0.8, drift), (0.0, 0.0, 0.0, 1), (0.0012, 0.0022, 0.009, 1))
        edge = nb.m("MULTIPLY", iris, 1.25)
        a_iris = nb.ss(-0.12, 0.0, nb.m("SUBTRACT", r, edge))
        vign = nb.m("MULTIPLY", nb.ss(0.45, 1.05, r), 0.3)
        alpha = nb.m("MAXIMUM", a_iris, vign)
        em = nt.nodes.new("ShaderNodeEmission")
        col = nb.mix(nb.m("SUBTRACT", 1.0, a_iris), dark, (0, 0, 0, 1))
        nb.L.new(col, em.inputs["Color"])
        em.inputs["Strength"].default_value = 1.0
    else:
        # navy #0B1F4B with horizontal light streaks moving past (the hand-off frame for scene 8)
        nv = nb.attr("nv")
        st = nb.attr("st")
        vec = nb.comb(nb.m("ADD", nb.m("MULTIPLY", ux, 0.08), st), nb.m("MULTIPLY", uy, 14.0), 0.0)
        streak = nb.ss(0.62, 0.82, nb.noise(vec, 3.0, 2.0, 0.4))
        streak2 = nb.ss(0.7, 0.9, nb.noise(nb.comb(nb.m("ADD", nb.m("MULTIPLY", ux, 0.05), nb.m("MULTIPLY", st, 1.6)), nb.m("MULTIPLY", uy, 40.0), 3.0), 3.0, 1.0, 0.3))
        navy = hexc(NAVY)
        c1 = nb.mix(nb.m("MULTIPLY", streak, 0.75), navy, (0.55, 0.82, 1.0, 1))
        c2 = nb.mix(nb.m("MULTIPLY", streak2, 0.55), c1, (1.0, 0.85, 0.45, 1))
        vig = nb.m("SUBTRACT", 1.0, nb.m("MULTIPLY", nb.ss(0.5, 1.1, r), 0.35))
        em = nt.nodes.new("ShaderNodeEmission")
        nb.L.new(nb.mix(vig, (0, 0, 0, 1), c2), em.inputs["Color"])
        em.inputs["Strength"].default_value = 1.0
        alpha = nv
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nb.L.new(alpha, mx.inputs["Fac"])
    nb.L.new(tr.outputs[0], mx.inputs[1])
    nb.L.new(em.outputs[0], mx.inputs[2])
    nb.L.new(mx.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
    m.surface_render_method = "BLENDED"
    return m


IRIS = veil_plane("veil_iris_vignette", veil_material("S07_veil_iris", "iris"), 0.02)
bake_prop(IRIS, "iris", [C.ease_in_out_cubic((f - F0 - 1) / (IRIS1 - F0 - 1)) * 1.0 + (0.6 if f >= IRIS1 else 0.0) * ss((f - IRIS1) / 4) for f in FRAMES])
bake_prop(IRIS, "drift", [0.02 * (f - F0) for f in FRAMES])
STREAK = veil_plane("veil_navy_streaks", veil_material("S07_veil_streaks", "streak"), 0.012)
bake_prop(STREAK, "nv", [ss((f - (CONTACT - 2)) / 3.0) for f in FRAMES])
st_vals, acc = [], 0.0
for f in FRAMES:
    acc += 0.06 + 0.5 * ss((f - CONTACT + 2) / 4)
    st_vals.append(acc)
bake_prop(STREAK, "st", st_vals)
assert all(v >= 0.999 for f, v in zip(FRAMES, [ss((f - (CONTACT - 2)) / 3.0) for f in FRAMES]) if f >= HANDOFF0)

# --------------------------------------------------------------------------- render: motion blur, compositor (bloom, RGB split)
sc.camera = cam
sc.render.use_motion_blur = True
for prop, val in (("motion_blur_steps", 1), ("motion_blur_position", "CENTER")):
    try:
        setattr(sc.eevee if hasattr(sc.eevee, prop) else sc.render, prop, val)
    except (AttributeError, TypeError):
        pass
shutter = [0.5 if f < TURN1 else 0.5 + 0.7 * ss((f - TURN1) / (CONTACT - TURN1)) for f in FRAMES]
fc_bake(sc, "render.motion_blur_shutter", FRAMES, shutter)
for cand in ("AgX - Medium High Contrast", "Medium High Contrast"):
    try:
        sc.view_settings.look = cand
        break
    except TypeError:
        pass
sc.view_settings.exposure = 0.0
ngc = bpy.data.node_groups.new("S07_COMPOSITE", "CompositorNodeTree")
ngc.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
rl_ = ngc.nodes.new("CompositorNodeRLayers")
gl_ = ngc.nodes.new("CompositorNodeGlare")
for t_ in ("Bloom", "Fog Glow"):
    try:
        gl_.inputs["Type"].default_value = t_
        break
    except (TypeError, KeyError):
        try:
            gl_.glare_type = t_.upper().replace(" ", "_")
            break
        except (TypeError, AttributeError):
            pass
for k_, v_ in (("Threshold", 1.0), ("Strength", 0.3), ("Size", 0.55), ("Saturation", 1.0)):
    if k_ in gl_.inputs:
        gl_.inputs[k_].default_value = v_
ld_ = ngc.nodes.new("CompositorNodeLensdist")
gout = ngc.nodes.new("NodeGroupOutput")
ngc.links.new(rl_.outputs["Image"], gl_.inputs["Image"])
ngc.links.new(gl_.outputs[0], ld_.inputs[0])
ngc.links.new(ld_.outputs[0], gout.inputs[0])
disp_in = next((s for s in ld_.inputs if s.name.lower().startswith("dispersion")), None)
disp_vals = [0.0 if f < TURN1 + 10 else 0.05 * math.sin(math.pi * clamp01((f - TURN1 - 10) / (CONTACT + 1 - TURN1 - 10))) ** 2 for f in FRAMES]
if disp_in is not None:
    bake_input(ngc, ld_, disp_in.name, disp_vals)
sc.compositing_node_group = ngc
sc.render.use_compositing = True

# --------------------------------------------------------------------------- checks + events + save
for f in FRAMES:  # camera never inside furniture before it enters the wall
    p = cam_pos(f)
    if f < CONTACT:
        assert p.x > 0.05 and 0.3 < p.y < RD - 0.3 and 0.9 < p.z < RH - 0.2, f"camera out of the room at {f}: {p}"
        for ws in WORKSTATIONS:
            if abs(p.x - ws["x"]) < 0.45 and abs(p.y - ws["y"]) < 0.5:
                assert p.z > 1.3, f"camera too close to the workstation at {f}"
for b0 in BURSTS:  # photosensitivity: tile power ≤ 65 %; the RENDERED frame brightness is checked ≤ 45 % of the lit level (status.md)
    assert max(max(t_["levels"][FRAMES.index(f)] for f in range(b0, b0 + 8)) for t_ in TILES) <= 0.65

EVENTS += [dict(frame=F0, kind="portal_whoosh_tail_room_tone", until=IRIS1)]
EVENTS.sort(key=lambda e: (e["frame"], e["kind"]))
EVENTS_JSON.parent.mkdir(parents=True, exist_ok=True)
EVENTS_JSON.write_text(json.dumps(dict(
    scene=SCENE_ID, frames=[F0, F1], clunk=CLUNK, spark=SPARK, bursts=BURSTS, boot=[BOOT0, BOOT1], wake=WAKE,
    typing=TYPING["type"], output=TYPING["output"], melt=[MELT0, MELT1], turn=[TURN0, TURN1], contact=CONTACT,
    handoff=[HANDOFF0, F1], wall_hit=[round(v, 3) for v in HIT], drops=len(DROPS), events=EVENTS), ensure_ascii=False, indent=1),
    encoding="utf-8")
print("S07", "yaw0", round(YAW0, 1), "hit", [round(v, 2) for v in HIT], "drops", len(DROPS), "first impact", round(t_first, 1),
      "events", len(EVENTS))
exit_anchor = bpy.data.objects.new("EXIT_ANCHOR_N", None)  # pose at the last frame (inside the navy streak frame)
exit_anchor.matrix_world = Matrix.Translation(cam_pos(F1)) @ cam_dir(F1).to_track_quat("-Z", "Y").to_matrix().to_4x4()
CAMC.objects.link(exit_anchor)
sc.frame_set(F0)
print("saved", C.save_scene(SCENE_ID))
