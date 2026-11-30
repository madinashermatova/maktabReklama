"""Scene 6 — "Covered football pitch" (film frames 1110–1349, 8 s) → blender/scenes/s06_football.blend

    "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --python blender/scripts/scene_06_football.py [-- --fast]

User revision 2026-11-30 (replaces the first draft of the same day).
ENTRY (V, common/vertical_flip.py): the camera finishes the nose-down 360° turn and ends level, LOW (0.48 m) on the bare
ground in front of the near goal, looking slightly UP along the pitch (low-angle hero shot: the arched roof is in frame).
TURF: the artificial-turf roll lies at the opposite end and unrolls like a carpet TOWARD the camera — one 27.6k-vertex sheet
placed every frame on an area-conserving Archimedean spiral (PC2 point cache), roll radius 0.64 → 0.05 m; it grows in
perspective, passes right under the lens (the camera rises a little so the roll clears it), the blades fill the foreground;
smooth push, fast travel, gentle final flop with a small ripple. No dust anywhere.
ROOF: steel arched trusses on columns along both sides, translucent polycarbonate panels with opaque glazing bars and purlins
(transparent shadows → patterned light on the turf), a thin haze volume → soft sun shafts; LED floodlights on the trusses.
GOALS: heavy steel goals hang from lifting beams under the trusses and drop with gravity (fast acceleration), hard impact,
a hop and a rattle of the frame, the knotted net whips (cloth, baked here in the CLI), heavy settle. Where the feet land the
turf tears open: soil shows, torn flaps curl up, small soil clumps fly (real geometry).
BALL: drops from the roof the same way: heavy impact with a small tear/dent, smaller bounces, rolls to a stop.
EXIT (X, black-hole vortex): the goal mouth becomes a swirling dark vortex (blue edge glow, three layers, never a flat
square); the camera lifts off, rolls right → left around its forward axis and dives in; darkness fills the frame.
Environment: the school building modelled after the real left building (assets/reference/entrance_front.jpg), Samarkand
trees (plane tree / chinor, Lombardy poplar, mulberry) with leaf geometry, cloudy-sky HDRI (Poly Haven, CC0), neighbouring
low houses and rooftops, distant soft mountains (atmospheric perspective in the materials).
--fast skips the cloth bake.
"""

from __future__ import annotations

import json
import math
import random
import struct
import sys
import zlib
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402
import build_kit as K  # noqa: E402
from common import vertical_flip as VF  # noqa: E402

SCENE_ID = "s06_football"
SD = C.get_scene_def(SCENE_ID)
F0, F1 = SD["from"], SD["end"]  # 1110, 1349
CUT = F0
FAST = "--fast" in sys.argv
FRAMES = list(range(F0, F1 + 1))
CACHE_DIR = C.BLENDER_DIR / "cache" / "s06"
EVENTS_JSON = C.RENDERS_DIR / "_s06" / "events.json"
TEX = C.ASSETS_DIR / "textures" / "s06"
HDRI = C.ASSETS_DIR / "hdri" / "kloofendal_48d_partly_cloudy_puresky_4k.hdr"  # Poly Haven, CC0
G = 9.81 / 900.0  # m / frame²
rnd = random.Random(61)
EVENTS = []

# --------------------------------------------------------------------------- dimensions (pitch 40 × 20 m, futsal size)
TURF_W, TURF_L = 22.0, 42.0
Y_FAR = -TURF_L / 2  # the roll lies at the far end (y = −21) and travels +Y toward the camera
T_TURF = 0.03
R_CORE = 0.05
L_TAIL = 0.9
GOAL_Y = 19.96
TRACK_X, TRACK_Y = 12.8, 22.8  # rubber-crumb track edge around the turf
COL_X = 14.5  # roof columns
FENCE_X, FENCE_Y = 15.3, 27.0
TRUSS_YS = [-24.0 + 6.0 * k for k in range(9)]
H_COL, H_MID = 6.0, 9.0  # bottom chord: 6.0 m at the columns → 9.0 m at mid-span
XF = -22.0  # school facade plane (faces +X)

# --------------------------------------------------------------------------- beats
FLIP_END = int(VF.flip_end(CUT))  # 1118
PUSH0, ROLL0, DEC0, HINGE, SLAP = 1120, 1123, 1154, 1172, 1180
GOAL_B = dict(name="B", y=GOAL_Y, yaw=0.0, release=1152)
GOAL_A = dict(name="A", y=-GOAL_Y, yaw=180.0, release=1178)
BALL_RELEASE = 1222
VORTEX0, VORTEX1 = 1298, 1314
LIFT0, DIVE0 = 1300, 1318
ROLL_CAM0, ROLL_CAM1 = 1314, 1342
TUNNEL_ON = 1340

# --------------------------------------------------------------------------- scene
C.reset_scene()
sc = C.setup_scene(SCENE_ID, samples=64)
sc.render.filepath = str(C.RENDERS_DIR / SCENE_ID / "####")
for cand in ("AgX - Medium High Contrast", "Medium High Contrast"):
    try:
        sc.view_settings.look = cand
        break
    except TypeError:
        pass
ee = sc.eevee
for prop, val in (("volumetric_start", 0.2), ("volumetric_end", 70.0), ("volumetric_tile_size", "8"),
                  ("volumetric_samples", 64), ("volumetric_shadow_samples", 12), ("use_volumetric_shadows", True),
                  ("volumetric_light_clamp", 0.0), ("shadow_resolution_scale", 1.0), ("fast_gi_distance", 3.0)):
    try:
        setattr(ee, prop, val)
    except (AttributeError, TypeError):
        pass


def coll(name):
    c = bpy.data.collections.new(name)
    sc.collection.children.link(c)
    return c


ENV, PITCH, ROOF, GOALS, FX, BLD, BG = (coll(n) for n in ("ENVIRONMENT", "PITCH", "ROOF", "GOALS", "FX", "BUILDING", "BACKGROUND"))
HIDDEN = coll("_INSTANCE_SOURCES")
bpy.context.view_layer.layer_collection.children["_INSTANCE_SOURCES"].exclude = True


def fc_bake(idb, path, frames, values, index=-1, interp="LINEAR"):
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


def bake_matrix(ob, frames, mats):
    ob.rotation_mode = "QUATERNION"
    quats, prev = [], None
    for m in mats:
        q = m.to_3x3().normalized().to_quaternion()
        if prev is not None and prev.dot(q) < 0:
            q.negate()
        quats.append(q)
        prev = q
    for i in range(3):
        fc_bake(ob, "location", frames, [m.to_translation()[i] for m in mats], index=i)
    for i in range(4):
        fc_bake(ob, "rotation_quaternion", frames, [q[i] for q in quats], index=i)
    sc_ = [m.to_scale() for m in mats]
    if any(abs(s.x - 1) > 1e-4 or abs(s.y - 1) > 1e-4 or abs(s.z - 1) > 1e-4 for s in sc_):
        for i in range(3):
            fc_bake(ob, "scale", frames, [s[i] for s in sc_], index=i)


def key_visible_from(ob, f_on, f_off=None):
    vals = [0 if (f >= f_on and (f_off is None or f < f_off)) else 1 for f in FRAMES]
    for prop in ("hide_render", "hide_viewport"):
        fc_bake(ob, prop, FRAMES, vals, interp="CONSTANT")


def clamp01(t):
    return 0.0 if t < 0 else 1.0 if t > 1 else t


ss, ssr = C.smoothstep, C.smootherstep


def hexc(h):
    return C.hex_rgba(h)


# --------------------------------------------------------------------------- node helpers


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

    def mixf(self, fac, a, b):
        n = self.N.new("ShaderNodeMix")
        n.data_type = "FLOAT"
        for sock, val in (("Factor", fac), ("A", a), ("B", b)):
            if isinstance(val, (int, float)):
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

    def ramp(self, fac, stops):
        return K.ramp(self.nt, fac, stops)

    def ss(self, a, b, x):
        n = self.N.new("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP"
        n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = a, b
        self.L.new(x, n.inputs["Value"])
        return n.outputs["Result"]


def mat_new(name):
    m, nt, b = K.new_material(name)
    return m, NB(nt), b


def pbsdf(name, h, rough=0.5, metal=0.0, **kw):
    m, nb, b = mat_new(name)
    b.inputs["Base Color"].default_value = hexc(h) if isinstance(h, str) else h
    K.bsdf_set(b, rough=rough, metal=metal, **kw)
    return m


HAZE = (0.46, 0.58, 0.74, 1.0)  # linear horizon haze


def add_haze(mat, amount=0.85, dist=700.0):
    """Atmospheric perspective: blend the surface toward the hazy horizon colour with camera distance."""
    nt = mat.node_tree
    nb = NB(nt)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    if not out.inputs["Surface"].links:
        return
    src = out.inputs["Surface"].links[0].from_socket
    cd = nt.nodes.new("ShaderNodeCameraData")
    fac = nb.m("MULTIPLY", nb.m("SUBTRACT", 1.0, nb.m("EXPONENT", nb.m("DIVIDE", cd.outputs["View Distance"], -dist))), amount)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = HAZE
    em.inputs["Strength"].default_value = 1.0
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fac, mx.inputs["Fac"])
    nt.links.new(src, mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])


Mk = K.build_materials()

# --------------------------------------------------------------------------- turf materials (stripes, wear, lines)
TURF_DARK, TURF_LIGHT = (0.020, 0.112, 0.011, 1.0), (0.038, 0.172, 0.018, 1.0)
WORN = (0.11, 0.16, 0.045, 1.0)
LINE_IMG = bpy.data.images.load(str(TEX / "pitch_lines.png"), check_existing=True)
LINE_IMG.colorspace_settings.name = "Non-Color"  # a data mask


def wear_group():
    """UV (turf 0…1) → wear 0…1: goal mouths, the centre and the penalty marks, broken up by noise."""
    ng = bpy.data.node_groups.new("S06_turf_wear", "ShaderNodeTree")
    ng.interface.new_socket("UV", in_out="INPUT", socket_type="NodeSocketVector")
    ng.interface.new_socket("Wear", in_out="OUTPUT", socket_type="NodeSocketFloat")
    nb = NB(ng)
    gi = ng.nodes.new("NodeGroupInput")
    go = ng.nodes.new("NodeGroupOutput")
    s = nb.sep(gi.outputs[0])
    X = nb.m("MULTIPLY", nb.m("SUBTRACT", s[0], 0.5), TURF_W)
    Y = nb.m("MULTIPLY", nb.m("SUBTRACT", s[1], 0.5), TURF_L)

    def blob(cx, cy, rx, ry, r0, r1):
        dx = nb.m("DIVIDE", nb.m("SUBTRACT", X, cx), rx)
        dy = nb.m("DIVIDE", nb.m("SUBTRACT", Y, cy), ry)
        d = nb.m("SQRT", nb.m("ADD", nb.m("MULTIPLY", dx, dx), nb.m("MULTIPLY", dy, dy)))
        return nb.m("SUBTRACT", 1.0, nb.ss(r0, r1, d))

    w = nb.m("MAXIMUM", blob(0, -18.6, 1.7, 1.4, 0.4, 1.9), blob(0, 18.6, 1.7, 1.4, 0.4, 1.9))
    w = nb.m("MAXIMUM", w, nb.m("MULTIPLY", blob(0, 0, 1.4, 1.4, 0.3, 1.6), 0.8))
    w = nb.m("MAXIMUM", w, nb.m("MULTIPLY", blob(0, -14.0, 1.0, 1.0, 0.2, 1.0), 0.6))
    w = nb.m("MAXIMUM", w, nb.m("MULTIPLY", blob(0, 14.0, 1.0, 1.0, 0.2, 1.0), 0.6))
    brk = nb.ss(0.38, 0.62, nb.noise(nb.comb(X, Y, 0.0), 0.9, 5.0, 0.6))
    ng.links.new(nb.m("MULTIPLY", w, nb.m("ADD", 0.35, nb.m("MULTIPLY", brk, 0.85)), clamp=True), go.inputs[0])
    return ng


WEAR = wear_group()


def turf_colour(nb, uv, shade=1.0, rnd_fac=None):
    """Shared colour logic of the flat turf and the 3D blades (same stripes, wear, lines)."""
    s = nb.sep(uv)
    band = nb.m("GREATER_THAN", nb.m("FRACT", nb.m("DIVIDE", nb.m("MULTIPLY", s[1], TURF_L), 8.0)), 0.5)
    col = nb.mix(band, K.shade(TURF_DARK, shade), K.shade(TURF_LIGHT, shade))
    metres = nb.comb(nb.m("MULTIPLY", s[0], TURF_W), nb.m("MULTIPLY", s[1], TURF_L), 0.0)
    if rnd_fac is not None:
        col = nb.mix(0.35, col, nb.ramp(rnd_fac, [(0.0, K.shade(TURF_DARK, 0.8 * shade)), (1.0, K.shade(TURF_LIGHT, 1.15 * shade))]))
    col = nb.mix(0.22, col, nb.ramp(nb.noise(metres, 0.18, 3.0, 0.5), [(0.35, K.shade(TURF_DARK, 0.85 * shade)), (0.65, K.shade(TURF_LIGHT, 1.05 * shade))]))
    g = nb.N.new("ShaderNodeGroup")
    g.node_tree = WEAR
    nb.L.new(uv, g.inputs[0])
    wear = g.outputs[0]
    col = nb.mix(nb.m("MULTIPLY", wear, 0.75), col, K.shade(WORN, shade))
    tx = nb.N.new("ShaderNodeTexImage")
    tx.image = LINE_IMG
    tx.interpolation = "Cubic"
    nb.L.new(uv, tx.inputs["Vector"])
    line = tx.outputs["Color"]
    col = nb.mix(line, col, nb.mix(nb.m("MULTIPLY", wear, 0.6), (0.80, 0.82, 0.76, 1.0), (0.50, 0.53, 0.42, 1.0)))
    return col, line, wear, metres


def turf_top_material():
    m, nb, b = mat_new("S06_turf_top")
    tc = nb.N.new("ShaderNodeTexCoord")
    col, line, wear, metres = turf_colour(nb, tc.outputs["UV"], shade=0.68)
    nb.L.new(col, b.inputs["Base Color"])
    nb.L.new(nb.mixf(line, nb.mixf(wear, 0.74, 0.86), 0.82), b.inputs["Roughness"])
    K.bsdf_set(b, sheen=0.15, sheen_rough=0.4)
    b.inputs["Specular IOR Level"].default_value = 0.3
    K.bump(nb.nt, b, nb.noise(metres, 240.0, 2.0, 0.7), 0.5, 0.012)
    return m


TURF_TOP = turf_top_material()


def turf_back_material():
    m, nb, b = mat_new("S06_turf_backing")
    tc = nb.N.new("ShaderNodeTexCoord")
    s = nb.sep(tc.outputs["UV"])
    rows = nb.ss(0.82, 0.95, nb.m("SINE", nb.m("MULTIPLY", s[0], TURF_W / 0.019 * 6.283)))
    nb.L.new(nb.mix(rows, hexc("#1C1E1A"), hexc("#2A4423")), b.inputs["Base Color"])
    K.bsdf_set(b, rough=0.72)
    return m


TURF_BACK = turf_back_material()
TURF_RIM = pbsdf("S06_turf_rim", "#2C5E20", rough=0.8)


def soil_material():
    m, nb, b = mat_new("S06_soil")
    tc = nb.N.new("ShaderNodeTexCoord")
    p = tc.outputs["Object"]
    col = nb.ramp(nb.noise(p, 14.0, 6.0, 0.65), [(0.3, hexc("#3A2618")), (0.55, hexc("#5A3D27")), (0.75, hexc("#7A5A3C"))])
    nb.L.new(col, b.inputs["Base Color"])
    K.bsdf_set(b, rough=0.9)
    K.bump(nb.nt, b, nb.noise(p, 60.0, 8.0, 0.7), 0.7, 0.008)
    return m


SOIL = soil_material()


def granular(name, base_hex, dark_hex, scale=180.0, rough=0.88):
    m, nb, b = mat_new(name)
    tc = nb.N.new("ShaderNodeTexCoord")
    p = tc.outputs["Object"]
    vor = nb.N.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = scale
    nb.L.new(p, vor.inputs["Vector"])
    col = nb.mix(nb.ss(0.2, 0.9, vor.outputs["Distance"]), hexc(dark_hex), hexc(base_hex))
    col = nb.mix(0.3, col, nb.ramp(nb.noise(p, 0.6, 3.0, 0.5), [(0.3, K.shade(hexc(base_hex), 0.85)), (0.7, K.shade(hexc(base_hex), 1.08))]))
    nb.L.new(col, b.inputs["Base Color"])
    K.bsdf_set(b, rough=rough)
    K.bump(nb.nt, b, vor.outputs["Distance"], 0.5, 0.003)
    return m


EARTH = granular("S06_compacted_base", "#A49680", "#6E6252", scale=90.0, rough=0.93)
TRACK = granular("S06_rubber_crumb_track", "#9C4535", "#5E2A22", scale=260.0)  # EPDM rubber-crumb edge
PAVERS = Mk["paving"]


def meadow_material():
    m, nb, b = mat_new("S06_ground_grass")
    tc = nb.N.new("ShaderNodeTexCoord")
    p = tc.outputs["Object"]
    col = nb.ramp(nb.noise(p, 0.05, 4.0, 0.6), [(0.32, hexc("#4E6A2C")), (0.5, hexc("#6C8238")), (0.66, hexc("#8A8650")), (0.8, hexc("#7A6A4A"))])
    col = nb.mix(0.35, col, nb.ramp(nb.noise(p, 3.0, 4.0, 0.6), [(0.3, hexc("#405A24")), (0.7, hexc("#7C9045"))]))
    nb.L.new(col, b.inputs["Base Color"])
    K.bsdf_set(b, rough=0.95)
    K.bump(nb.nt, b, nb.noise(p, 40.0, 4.0, 0.6), 0.4, 0.02)
    return m


MEADOW = meadow_material()


def painted_steel(name, h, rough=0.32, wear=0.0):
    """Powder-coated / painted steel: slight orange-peel bump, edge wear toward bare steel (by noise)."""
    m, nb, b = mat_new(name)
    tc = nb.N.new("ShaderNodeTexCoord")
    p = tc.outputs["Object"]
    wmask = nb.m("MULTIPLY", nb.ss(0.62, 0.72, nb.noise(p, 9.0, 8.0, 0.7)), wear)
    nb.L.new(nb.mix(wmask, hexc(h), hexc("#7C8086")), b.inputs["Base Color"])
    nb.L.new(nb.mixf(wmask, rough, 0.35), b.inputs["Roughness"])
    nb.L.new(wmask, b.inputs["Metallic"])
    K.bsdf_set(b, coat=0.35, coat_rough=0.2)
    K.bump(nb.nt, b, nb.noise(p, 300.0, 2.0, 0.5), 0.08, 0.002)
    return m


GOAL_WHITE = painted_steel("S06_goal_white_steel", "#ECEDEA", rough=0.3, wear=0.35)
DARK_STEEL = pbsdf("S06_dark_steel", "#2B2D30", rough=0.38, metal=0.85)
NET_MAT = pbsdf("S06_net_nylon", "#EEEEE8", rough=0.65, sheen=0.5, sheen_rough=0.4)
TRUSS_STEEL = painted_steel("S06_truss_steel", "#B9BEC3", rough=0.4, wear=0.08)
FENCE_GREEN = pbsdf("S06_fence_green", "#2F6B3B", rough=0.45, coat=0.2)
FLOOD_HOUSING = pbsdf("S06_flood_housing", "#33363A", rough=0.42, metal=0.6)


def emit(name, rgb, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = rgb
    e.inputs["Strength"].default_value = strength
    nt.links.new(e.outputs[0], out.inputs["Surface"])
    return m


FLOOD_LED = emit("S06_flood_led", C.kelvin_rgba(5700), 6.0)


def mesh_fence_material():
    m, nb, b = mat_new("S06_fence_mesh_green")
    tc = nb.N.new("ShaderNodeTexCoord")
    s = nb.sep(tc.outputs["UV"])
    vx = nb.m("LESS_THAN", nb.m("FRACT", nb.m("DIVIDE", s[0], 0.05)), 0.10)
    hz = nb.m("LESS_THAN", nb.m("FRACT", nb.m("DIVIDE", s[1], 0.20)), 0.03)
    nb.L.new(nb.m("MAXIMUM", vx, hz), b.inputs["Alpha"])
    b.inputs["Base Color"].default_value = hexc("#2F6B3B")
    K.bsdf_set(b, rough=0.45)
    m.surface_render_method = "DITHERED"
    return m


FENCE_MESH = mesh_fence_material()


def polycarbonate_material(name, opacity):
    """Opal multiwall polycarbonate seen from below: fine ribs; partial opacity → transparent shadows let the sun
    through (patterned light + shafts in the haze)."""
    m, nb, b = mat_new(name)
    tc = nb.N.new("ShaderNodeTexCoord")
    s = nb.sep(tc.outputs["UV"])
    rib = nb.ss(0.7, 0.95, nb.m("SINE", nb.m("MULTIPLY", s[0], 6.283 / 0.025)))
    b.inputs["Base Color"].default_value = hexc("#EEF1F2")
    K.bsdf_set(b, rough=0.25)
    nb.L.new(nb.m("ADD", opacity, nb.m("MULTIPLY", rib, 0.08)), b.inputs["Alpha"])
    m.surface_render_method = "DITHERED"
    if hasattr(m, "use_transparent_shadow"):
        m.use_transparent_shadow = True
    return m


POLY_OPAL = polycarbonate_material("S06_polycarbonate_opal", 0.36)
POLY_CLEAR = polycarbonate_material("S06_polycarbonate_clear", 0.16)


def plaster(name, h, stain=0.12, dirt=0.18, rough=0.88):
    """Weathered cream render (recipe of the entrance replica's real left building): soft tonal blotches, vertical rain
    streaks, fine trowel bump, dirt toward the ground, patchy repairs."""
    m, nb, b = mat_new(name)
    geo = nb.N.new("ShaderNodeNewGeometry")
    pos = geo.outputs["Position"]
    base = hexc(h)
    col = nb.ramp(nb.noise(pos, 0.35, 4.0, 0.55), [(0.35, K.shade(base, 0.93)), (0.5, base), (0.68, K.shade(base, 1.03))])
    mp = nb.N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (3.0, 3.0, 0.22)
    nb.L.new(pos, mp.inputs["Vector"])
    streak = nb.m("MULTIPLY", nb.ss(0.5, 0.8, nb.noise(mp.outputs["Vector"], 2.5, 6.0, 0.6)), stain)
    col = nb.mix(streak, col, K.shade(base, 0.7))
    z = nb.sep(pos)[2]
    dirt_f = nb.m("MULTIPLY", nb.m("MULTIPLY", nb.m("SUBTRACT", 1.0, nb.ss(0.0, 0.7, z)), nb.noise(pos, 3.0, 5.0, 0.6)), dirt * 2)
    col = nb.mix(nb.m("MINIMUM", dirt_f, 1.0), col, hexc("#4A4238"))
    col = nb.mix(nb.m("MULTIPLY", nb.ss(0.55, 0.75, nb.noise(pos, 0.9, 3.0, 0.5)), 0.08), col, K.shade(base, 1.06))
    nb.L.new(col, b.inputs["Base Color"])
    K.bsdf_set(b, rough=rough)
    K.bump(nb.nt, b, nb.noise(pos, 140.0, 8.0, 0.7), 0.22, 0.003)
    return m


CREAM = plaster("S06_cream_render", "#E0D3B6")
PLINTH = granular("S06_plinth_grey_stone", "#8A8C8E", "#5E6062", scale=25.0, rough=0.75)
PVC = pbsdf("S06_pvc_white", "#ECECE8", rough=0.35)
SILL = pbsdf("S06_sill_concrete", "#D2CFC6", rough=0.7)
GRILLE = painted_steel("S06_grille_paint", "#2E3133", rough=0.45, wear=0.25)
INTERIOR = pbsdf("S06_room_interior", "#3B342C", rough=0.9)
ROOF_BROWN = painted_steel("S06_roof_brown_metal", "#6A4631", rough=0.45, wear=0.1)
AC_WHITE = pbsdf("S06_ac_unit", "#D9DBD6", rough=0.45)
PIPE_BROWN = pbsdf("S06_downpipe", "#5C4030", rough=0.5, metal=0.3)
DOOR_WOOD = Mk["wood_light"]


def window_glass():
    m, nb, b = mat_new("S06_window_glass")
    b.inputs["Base Color"].default_value = hexc("#1C2328")
    K.bsdf_set(b, rough=0.03, coat=1.0, coat_rough=0.02)
    b.inputs["Alpha"].default_value = 0.55
    m.surface_render_method = "DITHERED"
    return m


GLASS = window_glass()


def corrugate(mat, axis, period):
    nt = mat.node_tree
    nb = NB(nt)
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc = nb.N.new("ShaderNodeTexCoord")
    s = nb.sep(tc.outputs["Object"])
    K.bump(nt, b, nb.m("SINE", nb.m("MULTIPLY", s[axis], 6.283 / period)), 0.6, 0.02)


corrugate(ROOF_BROWN, 1, 0.076)

# --------------------------------------------------------------------------- geometry helpers


def mesh_obj(name, bm, mats, c, smooth=False, bevel=0.0, uv=True):
    if uv:
        K.box_uv(bm)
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
        bv = ob.modifiers.new("Bevel", "BEVEL")
        bv.width, bv.segments, bv.limit_method = bevel, 2, "ANGLE"
    return ob


def box(bm, x0, x1, y0, y1, z0, z1, mi=0):
    K.add_box(bm, min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1), mi)


def quad(bm, pts, mi=0, uvs=None, uvl=None):
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.material_index = mi
    if uvs and uvl is not None:
        for lp, uv in zip(f.loops, uvs):
            lp[uvl].uv = uv
    return f


def tube(name, polys, r, mat, c, fillet=0.0, res=3):
    t = K.tube(name, polys, r, mat, c, fillet=fillet)
    t.data.bevel_resolution = res
    return t


def plane_uv(name, x0, x1, y0, y1, z, mat, c, scale=1.0):
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.verify()
    quad(bm, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], 0,
         [(x0 * scale, y0 * scale), (x1 * scale, y0 * scale), (x1 * scale, y1 * scale), (x0 * scale, y1 * scale)], uvl)
    return mesh_obj(name, bm, [mat], c, uv=False)


# --------------------------------------------------------------------------- ground, track, paving, outside
plane_uv("ground_compacted_base", -11.2, 11.2, -21.2, 21.2, 0.0, EARTH, ENV)
bm = bmesh.new()
for x0, x1, y0, y1 in ((-TRACK_X, -11.0, -TRACK_Y, TRACK_Y), (11.0, TRACK_X, -TRACK_Y, TRACK_Y),
                       (-11.0, 11.0, -TRACK_Y, -21.0), (-11.0, 11.0, 21.0, TRACK_Y)):
    box(bm, x0, x1, y0, y1, -0.02, 0.012)
mesh_obj("track_rubber_crumb_edge", bm, [TRACK], ENV)
bm = bmesh.new()
for x0, x1, y0, y1 in ((-FENCE_X - 0.6, -TRACK_X, -FENCE_Y - 0.6, FENCE_Y + 0.6), (TRACK_X, FENCE_X + 0.6, -FENCE_Y - 0.6, FENCE_Y + 0.6),
                       (-TRACK_X, TRACK_X, -FENCE_Y - 0.6, -TRACK_Y), (-TRACK_X, TRACK_X, TRACK_Y, FENCE_Y + 0.6),
                       (XF, -FENCE_X - 0.6, -42.0, 28.0)):
    box(bm, x0, x1, y0, y1, -0.03, 0.008)
mesh_obj("paving_around", bm, [PAVERS], ENV)
bm = bmesh.new()
for x0, x1, y0, y1 in ((-TRACK_X - 0.1, -TRACK_X, -TRACK_Y - 0.1, TRACK_Y + 0.1), (TRACK_X, TRACK_X + 0.1, -TRACK_Y - 0.1, TRACK_Y + 0.1),
                       (-TRACK_X, TRACK_X, -TRACK_Y - 0.1, -TRACK_Y), (-TRACK_X, TRACK_X, TRACK_Y, TRACK_Y + 0.1)):
    box(bm, x0, x1, y0, y1, 0.0, 0.06)
mesh_obj("track_kerb", bm, [SILL], ENV, bevel=0.01)
plane_uv("ground_outside_grass", -400, 400, -400, 400, -0.03, MEADOW, BG)
add_haze(MEADOW)

# --------------------------------------------------------------------------- the turf carpet: rolling rig (PC2), toward the camera
DS = 0.035
NS = int(round(TURF_L / DS)) + 1
NX = 23
S_ROWS = np.linspace(0.0, TURF_L, NS)  # s = 0 at the far end (y = −21), increasing toward the camera
X_COLS = np.linspace(-TURF_W / 2, TURF_W / 2, NX)
S_H = TURF_L - L_TAIL


def roll_radius(U):
    return math.sqrt(max(TURF_L - U, 0.0) * T_TURF / math.pi + R_CORE ** 2)


def _vel_shape(f):
    up = ss((f - ROLL0) / 10.0)  # smooth push start
    down = 1.0 - ss((f - DEC0) / (HINGE - DEC0))
    return up * (0.12 + 0.88 * down) if f < HINGE else 0.0


_fs = np.arange(ROLL0, HINGE + 1e-9, 0.02)
_vs = np.array([_vel_shape(f) for f in _fs])
_cum = np.concatenate([[0.0], np.cumsum((_vs[1:] + _vs[:-1]) * 0.5 * 0.02)])
VMAX = S_H / _cum[-1]
_cum *= VMAX


def U_of(f):
    rock = -0.06 * math.sin(math.pi * clamp01((f - PUSH0) / (ROLL0 + 1 - PUSH0))) if PUSH0 <= f <= ROLL0 + 1 else 0.0
    if f <= ROLL0:
        return rock
    if f >= HINGE:
        return S_H
    return rock + float(np.interp(f, _fs, _cum))


R_H = roll_radius(S_H)
A_TAIL = S_ROWS[S_ROWS > S_H] - S_H
PHI_TAIL = 2 * math.pi * (R_H - np.sqrt(np.maximum(R_H ** 2 - A_TAIL * T_TURF / math.pi, R_CORE ** 2))) / T_TURF


def flop_g(f):
    return 1.0 - ss(clamp01((f - HINGE) / (SLAP - HINGE))) ** 1.5  # gentle: eases in and out


def ripple(s, f):
    if f <= SLAP:
        return np.zeros_like(s)
    tau = f - SLAP
    d = TURF_L - s
    front = 0.30 * tau
    w = np.sin(2 * math.pi * (front - d) / 1.4)
    return 0.03 * math.exp(-tau / 12.0) * np.maximum(w, 0.0) * (d < front) * np.exp(-d / 5.0)


def turf_rows(f):
    """(y, z) of the top surface of every row (s from the far end) at frame f; the roll travels +Y."""
    s = S_ROWS
    q = s.copy()
    z = np.full_like(s, T_TURF)
    if f < HINGE:
        U = U_of(f)
        R = roll_radius(U)
        on = s > U
        a = s[on] - U
        r = np.sqrt(np.maximum(R * R - a * T_TURF / math.pi, R_CORE ** 2))
        phi = 2 * math.pi * (R - r) / T_TURF
        q[on] = U + r * np.sin(phi)
        z[on] = T_TURF + R - r * np.cos(phi)
    else:
        g = flop_g(f)
        on = s > S_H
        th = g * PHI_TAIL
        q[on] = S_H + np.cumsum(np.cos(th) * DS)
        z[on] = T_TURF + np.cumsum(np.sin(th) * DS)
    return Y_FAR + q, z + ripple(s, f)


def roll_axis(f):
    U = U_of(min(f, HINGE))
    return Y_FAR + U, roll_radius(U)


bm = bmesh.new()
uvl = bm.loops.layers.uv.verify()
vgrid = [[bm.verts.new((x, Y_FAR + s, T_TURF)) for x in X_COLS] for s in S_ROWS]
for j in range(NS - 1):
    for i in range(NX - 1):
        f_ = bm.faces.new((vgrid[j][i], vgrid[j][i + 1], vgrid[j + 1][i + 1], vgrid[j + 1][i]))
        for lp in f_.loops:
            lp[uvl].uv = ((lp.vert.co.x + TURF_W / 2) / TURF_W, (lp.vert.co.y + TURF_L / 2) / TURF_L)
bm.normal_update()
turf = mesh_obj("TURF_carpet", bm, [TURF_TOP, TURF_BACK, TURF_RIM], PITCH, smooth=True, uv=False)
assert turf.data.polygons[0].normal.z > 0.99, "turf faces must point up (pile side)"
CACHE_DIR.mkdir(parents=True, exist_ok=True)


def write_pc2(path, frames_xyz):
    with open(path, "wb") as fh:
        fh.write(struct.pack("<12siiffi", b"POINTCACHE2\0", 1, frames_xyz[0].shape[0], 0.0, 1.0, len(frames_xyz)))
        for arr in frames_xyz:
            fh.write(np.ascontiguousarray(arr, dtype="<f4").tobytes())


def add_cache(ob, path):
    mc = ob.modifiers.new("PC2", "MESH_CACHE")
    mc.cache_format = "PC2"
    mc.filepath = str(path)
    mc.frame_start = float(F0)
    mc.frame_scale = 1.0
    for prop, val in (("forward_axis", "POS_Y"), ("up_axis", "POS_Z"), ("interpolation", "LINEAR"),
                      ("play_mode", "SCENE"), ("time_mode", "FRAME")):
        try:
            setattr(mc, prop, val)
        except (AttributeError, TypeError):
            pass
    return mc


XX = np.tile(X_COLS, NS)
TURF_FRAMES = []
for f in FRAMES:
    y, z = turf_rows(f)
    TURF_FRAMES.append(np.stack([XX, np.repeat(y, NX), np.repeat(z, NX)], axis=1))
    assert z.min() >= T_TURF - 1e-6, f"turf below its laid height at {f}"
write_pc2(CACHE_DIR / "turf.pc2", TURF_FRAMES)
add_cache(turf, CACHE_DIR / "turf.pc2")
sol = turf.modifiers.new("Thickness", "SOLIDIFY")
sol.thickness = T_TURF * 0.88
sol.offset = -1.0
sol.material_offset = 1
sol.material_offset_rim = 2
sol.use_even_offset = True
EVENTS += [dict(frame=PUSH0, kind="turf_roll_push", until=ROLL0), dict(frame=ROLL0, kind="turf_rolling_rumble", until=HINGE)]

# --------------------------------------------------------------------------- impact points (goal feet + ball)
CAM_Y0 = 15.0


def goal_land(g):
    return Matrix.Translation((0.0, g["y"], 0.0)) @ Matrix.Rotation(math.radians(g["yaw"]), 4, "Z")


FEET_LOCAL = [(-1.56, 0.0), (1.56, 0.0), (-1.56, 1.0), (1.56, 1.0)]
for g in (GOAL_A, GOAL_B):
    g["feet"] = [(goal_land(g) @ Vector((x, y, 0))).to_2d() for x, y in FEET_LOCAL]
BALL_X, BALL_Y = -0.45, -17.1

# --------------------------------------------------------------------------- 3D blades where the camera is close
bm = bmesh.new()
for k in range(5):  # one tuft: 5 flat monofilament blades, fanned, curved
    ang = k * math.pi / 5 + rnd.uniform(-0.3, 0.3)
    ca, sa = math.cos(ang), math.sin(ang)
    lean = rnd.uniform(0.12, 0.4)
    h = rnd.uniform(0.034, 0.046)
    w = 0.0042
    rows = []
    for t, wf in ((0.0, 1.0), (0.45, 0.85), (0.8, 0.5), (1.0, 0.0)):
        off = lean * h * t * t
        cx, cy = -sa * off, ca * off
        rows.append([(cx + ca * w * wf, cy + sa * w * wf, h * t), (cx - ca * w * wf, cy - sa * w * wf, h * t)])
    v = [[bm.verts.new(p) for p in row] for row in rows]
    for a_, b_ in zip(v[:-2], v[1:-1]):
        bm.faces.new((a_[0], a_[1], b_[1], b_[0]))
    bm.faces.new((v[-2][0], v[-2][1], v[-1][0]))
tuft_me = bpy.data.meshes.new("SRC_tuft")
bm.to_mesh(tuft_me)
bm.free()
for p in tuft_me.polygons:
    p.use_smooth = True


def blade_material():
    m, nb, b = mat_new("S06_turf_blades")
    at = nb.N.new("ShaderNodeAttribute")
    at.attribute_type = "INSTANCER"
    at.attribute_name = "root_uv"
    oi = nb.N.new("ShaderNodeObjectInfo")
    col, line, wear, metres = turf_colour(nb, at.outputs["Vector"], shade=1.0, rnd_fac=oi.outputs["Random"])
    gz = nb.sep(nb.N.new("ShaderNodeTexCoord").outputs["Object"])[2]
    col = nb.mix(nb.ss(0.0, 0.045, gz), K.shade(TURF_DARK, 0.55), col)  # roots darker (self-shadow), tips lit
    nb.L.new(col, b.inputs["Base Color"])
    K.bsdf_set(b, rough=0.55, sheen=0.12, sheen_rough=0.4)
    b.inputs["Specular IOR Level"].default_value = 0.4
    return m


tuft_me.materials.append(blade_material())
tuft_ob = bpy.data.objects.new("SRC_tuft", tuft_me)
HIDDEN.objects.link(tuft_ob)


def gn_socket(node, name, kind=None, out=False):
    for sk in (node.outputs if out else node.inputs):
        if sk.name == name and getattr(sk, "enabled", True) and not getattr(sk, "is_unavailable", False):
            if kind is None or sk.type == kind:
                return sk
    raise KeyError(f"{node.bl_idname}: socket {name} ({kind})")


def new_gn(name):
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    return ng, ng.nodes.new("NodeGroupInput"), ng.nodes.new("NodeGroupOutput")


def gn_random(ng, kind, lo, hi, seed):
    r = ng.nodes.new("FunctionNodeRandomValue")
    r.data_type = kind
    st = "VECTOR" if kind == "FLOAT_VECTOR" else "VALUE"
    gn_socket(r, "Min", st).default_value = lo
    gn_socket(r, "Max", st).default_value = hi
    gn_socket(r, "Seed").default_value = seed
    return gn_socket(r, "Value", st, out=True)


def gmath(ng, op, a, b=None):
    n = ng.nodes.new("ShaderNodeMath")
    n.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            ng.links.new(v, n.inputs[i])
    return n.outputs[0]


PATCH = (-4.5, 5.5, -21.0, 17.6)  # x0, x1, y0, y1
TEARS_IN_PATCH = [(p.x, p.y, 0.40) for p in GOAL_A["feet"]] + [(BALL_X, BALL_Y, 0.24)]
patch = plane_uv("TURF_blade_patch", PATCH[0], PATCH[1], PATCH[2], PATCH[3], T_TURF, TURF_TOP, PITCH)
ng, gi, go = new_gn("S06_blades")
L = ng.links
front_val = ng.nodes.new("ShaderNodeValue")
front_val.name = "Front"
subd = ng.nodes.new("GeometryNodeSubdivideMesh")
subd.inputs["Level"].default_value = 7
L.new(gi.outputs[0], subd.inputs["Mesh"])
dist = ng.nodes.new("GeometryNodeDistributePointsOnFaces")
gn_socket(dist, "Seed").default_value = 11
L.new(subd.outputs[0], dist.inputs["Mesh"])
pos = ng.nodes.new("GeometryNodeInputPosition")
sepn = ng.nodes.new("ShaderNodeSeparateXYZ")
L.new(pos.outputs[0], sepn.inputs[0])
X_, Y_ = sepn.outputs["X"], sepn.outputs["Y"]
edge = gmath(ng, "MINIMUM", gmath(ng, "MINIMUM", gmath(ng, "SUBTRACT", X_, PATCH[0]), gmath(ng, "SUBTRACT", PATCH[1], X_)),
             gmath(ng, "MINIMUM", gmath(ng, "SUBTRACT", Y_, PATCH[2]), gmath(ng, "SUBTRACT", PATCH[3], Y_)))
L.new(gmath(ng, "MULTIPLY", gmath(ng, "MINIMUM", gmath(ng, "MAXIMUM", gmath(ng, "DIVIDE", edge, 3.0), 0.0), 1.0), 1100.0), gn_socket(dist, "Density"))
cmp_ = ng.nodes.new("FunctionNodeCompare")
cmp_.data_type, cmp_.operation = "FLOAT", "GREATER_THAN"  # not laid yet: beyond the roll's back edge
L.new(Y_, cmp_.inputs[0])
L.new(front_val.outputs[0], cmp_.inputs[1])
sel = cmp_.outputs[0]
for tx_, ty_, tr_ in TEARS_IN_PATCH:  # no blades through the torn holes
    dx = gmath(ng, "SUBTRACT", X_, tx_)
    dy = gmath(ng, "SUBTRACT", Y_, ty_)
    inside = gmath(ng, "LESS_THAN", gmath(ng, "ADD", gmath(ng, "MULTIPLY", dx, dx), gmath(ng, "MULTIPLY", dy, dy)), tr_ * tr_)
    sel = gmath(ng, "MAXIMUM", sel, inside)
dele = ng.nodes.new("GeometryNodeDeleteGeometry")
dele.domain = "POINT"
L.new(gn_socket(dist, "Points", out=True), dele.inputs["Geometry"])
L.new(sel, dele.inputs["Selection"])
uvm = ng.nodes.new("ShaderNodeVectorMath")
uvm.operation = "MULTIPLY_ADD"
L.new(pos.outputs[0], uvm.inputs[0])
uvm.inputs[1].default_value = (1 / TURF_W, 1 / TURF_L, 0.0)
uvm.inputs[2].default_value = (0.5, 0.5, 0.0)
store = ng.nodes.new("GeometryNodeStoreNamedAttribute")
store.data_type, store.domain = "FLOAT_VECTOR", "POINT"
store.inputs["Name"].default_value = "root_uv"
L.new(dele.outputs[0], store.inputs["Geometry"])
L.new(uvm.outputs[0], gn_socket(store, "Value"))
oi = ng.nodes.new("GeometryNodeObjectInfo")
oi.inputs["Object"].default_value = tuft_ob
iop = ng.nodes.new("GeometryNodeInstanceOnPoints")
L.new(store.outputs[0], iop.inputs["Points"])
L.new(gn_socket(oi, "Geometry", out=True), iop.inputs["Instance"])
L.new(gn_random(ng, "FLOAT_VECTOR", (-0.14, -0.14, 0.0), (0.14, 0.14, 6.283), 3), iop.inputs["Rotation"])
L.new(gn_random(ng, "FLOAT_VECTOR", (0.8, 0.8, 0.75), (1.2, 1.2, 1.25), 4), iop.inputs["Scale"])
L.new(iop.outputs[0], go.inputs[0])
patch.modifiers.new("Blades", "NODES").node_group = ng
fronts = []
for f in FRAMES:
    cy, R = roll_axis(f)
    fronts.append(cy - R - 0.35 if f < HINGE else 100.0)
fc_bake(ng, 'nodes["Front"].outputs[0].default_value', FRAMES, fronts)

# --------------------------------------------------------------------------- torn turf (real geometry)


def make_tear(name, cx, cy, r, appear, n_flaps=3, n_clumps=6, sink=0.0):
    """Soil exposed through a jagged hole, a raised torn edge, torn turf flaps that peel up and curl outward, soil
    clumps thrown out — all appear at the impact frame."""
    seed = random.Random(zlib.crc32(name.encode()))
    parts = []
    bm = bmesh.new()  # soil with a small heap
    n = 18
    rads = [r * seed.uniform(0.72, 1.12) for _ in range(n)]
    c = bm.verts.new((0, 0, T_TURF + 0.012 - sink))
    ring = [bm.verts.new((rads[i] * math.cos(2 * math.pi * i / n), rads[i] * math.sin(2 * math.pi * i / n), T_TURF + 0.0025 + seed.uniform(0, 0.004)))
            for i in range(n)]
    mid = [bm.verts.new((0.55 * rads[i] * math.cos(2 * math.pi * (i + 0.5) / n), 0.55 * rads[i] * math.sin(2 * math.pi * (i + 0.5) / n),
                         T_TURF + seed.uniform(0.004, 0.014) - sink)) for i in range(n)]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((c, mid[i], mid[j]))
        bm.faces.new((mid[i], ring[i], ring[j]))
        bm.faces.new((mid[i], ring[j], mid[j]))
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    for v in bm.verts:
        if v.co.z > T_TURF + 0.003:
            v.co.z += seed.uniform(-0.002, 0.004)
    for v in bm.verts:
        v.co.x += cx
        v.co.y += cy
    parts.append(mesh_obj(f"tear_{name}_soil", bm, [SOIL], PITCH, smooth=True))
    bm = bmesh.new()  # raised torn edge: pile on top, dark backing on the inner face
    for i in range(n):
        j = (i + 1) % n
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * j / n
        p0 = Vector((cx + rads[i] * math.cos(a0), cy + rads[i] * math.sin(a0), 0))
        p1 = Vector((cx + rads[j] * math.cos(a1), cy + rads[j] * math.sin(a1), 0))
        o0 = Vector((cx, cy, 0)) + (p0 - Vector((cx, cy, 0))) * 1.14
        o1 = Vector((cx, cy, 0)) + (p1 - Vector((cx, cy, 0))) * 1.14
        h0, h1 = T_TURF + seed.uniform(0.006, 0.016), T_TURF + seed.uniform(0.006, 0.016)
        quad(bm, [(o0.x, o0.y, T_TURF + 0.001), (o1.x, o1.y, T_TURF + 0.001), (p1.x, p1.y, h1), (p0.x, p0.y, h0)], 0)
        quad(bm, [(p0.x, p0.y, h0), (p1.x, p1.y, h1), (p1.x, p1.y, T_TURF - 0.01), (p0.x, p0.y, T_TURF - 0.01)], 1)
    rim = mesh_obj(f"tear_{name}_rim", bm, [TURF_TOP, TURF_BACK], PITCH, smooth=True, uv=False)
    uvl_ = rim.data.uv_layers.new()
    for lp in rim.data.loops:
        co = rim.data.vertices[lp.vertex_index].co
        uvl_.data[lp.index].uv = ((co.x + TURF_W / 2) / TURF_W, (co.y + TURF_L / 2) / TURF_L)
    parts.append(rim)
    for k in range(n_flaps):  # flaps: lie inward over the hole at the tear instant, then peel up and curl outward
        ang = 2 * math.pi * (k + seed.uniform(-0.25, 0.25)) / n_flaps
        hinge = Vector((math.cos(ang), math.sin(ang), 0)) * r
        Lf, wf = r * seed.uniform(0.6, 0.85), r * seed.uniform(0.65, 0.9)
        bm = bmesh.new()
        pts = [(-wf / 2, 0, 0), (wf / 2, 0, 0), (wf * 0.32, -Lf * 0.9, 0), (wf * 0.05, -Lf * 1.08, 0), (-wf * 0.3, -Lf * 0.95, 0)]
        bm.faces.new([bm.verts.new(p) for p in reversed(pts)])  # normal +Z: pile up
        me = bpy.data.meshes.new(f"tear_{name}_flap{k}")
        bm.to_mesh(me)
        bm.free()
        for m_ in (TURF_TOP, TURF_BACK, TURF_RIM):
            me.materials.append(m_)
        flap = bpy.data.objects.new(f"tear_{name}_flap{k}", me)
        PITCH.objects.link(flap)
        sol_ = flap.modifiers.new("T", "SOLIDIFY")
        sol_.thickness, sol_.offset, sol_.material_offset, sol_.material_offset_rim = 0.018, -1.0, 1, 2
        yaw = math.atan2(hinge.y, hinge.x) - math.pi / 2  # local −Y → toward the hole centre
        base = Matrix.Translation((cx + hinge.x, cy + hinge.y, T_TURF + 0.002)) @ Matrix.Rotation(yaw, 4, "Z")
        uvl_ = me.uv_layers.new()
        for lp in me.loops:
            w_ = base @ me.vertices[lp.vertex_index].co
            uvl_.data[lp.index].uv = ((w_.x + TURF_W / 2) / TURF_W, (w_.y + TURF_L / 2) / TURF_L)
        final = math.radians(seed.uniform(100, 140))
        mats = []
        for f in FRAMES:
            t = f - appear
            if t < 0:
                a = 0.0
            else:
                a = final * (1 - (1 - min(t / 3.0, 1.0)) ** 2) + math.radians(6) * math.exp(-max(t - 3, 0) / 2.5) * math.sin(max(t - 3, 0) * 1.9)
            mats.append(base @ Matrix.Rotation(-a, 4, "X"))
        bake_matrix(flap, FRAMES, mats)
        parts.append(flap)
    for k in range(n_clumps):  # soil clumps: ballistic, tumbling, land on the turf
        bm = bmesh.new()
        rr = seed.uniform(0.010, 0.026)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rr)
        for v in bm.verts:
            v.co *= seed.uniform(0.75, 1.2)
            v.co.z *= 0.75
        cl = mesh_obj(f"tear_{name}_clump{k}", bm, [SOIL], PITCH, smooth=True)
        a = seed.uniform(0, 2 * math.pi)
        vr, vz = seed.uniform(0.008, 0.028), seed.uniform(0.02, 0.055)
        p = Vector((cx + math.cos(a) * r * 0.4, cy + math.sin(a) * r * 0.4, T_TURF + 0.01))
        vel = Vector((math.cos(a) * vr, math.sin(a) * vr, vz))
        spin = Vector((seed.uniform(-0.5, 0.5), seed.uniform(-0.5, 0.5), seed.uniform(-0.3, 0.3)))
        rot = Vector()
        mats, rest = [], False
        for f in FRAMES:
            if f > appear and not rest:
                vel.z -= G
                p = p + vel
                rot = rot + spin
                if p.z <= T_TURF + rr * 0.6:
                    p.z = T_TURF + rr * 0.6
                    if abs(vel.z) < 0.01:
                        rest = True
                    vel = Vector((vel.x * 0.3, vel.y * 0.3, -vel.z * 0.2))
                    spin = spin * 0.3
            mats.append(Matrix.Translation(p) @ Euler(rot).to_matrix().to_4x4())
        bake_matrix(cl, FRAMES, mats)
        parts.append(cl)
    for ob in parts:
        key_visible_from(ob, appear)
    return parts


# --------------------------------------------------------------------------- roof: arched steel trusses, polycarbonate, floodlights


def z_bot(x):
    return H_COL + (H_MID - H_COL) * (1 - (x / COL_X) ** 2)


def z_top(x):
    return z_bot(x) + 1.0 + 0.5 * (x / COL_X) ** 2


chords, webs = [], []
NSEG = 18
for ty in TRUSS_YS:
    xs_ = np.linspace(-COL_X, COL_X, NSEG * 4 + 1)
    chords.append([(x, ty, z_bot(x)) for x in xs_])
    chords.append([(x, ty, z_top(x)) for x in xs_])
    for i in range(NSEG):
        xa = -COL_X + 2 * COL_X * i / NSEG
        xb = -COL_X + 2 * COL_X * (i + 0.5) / NSEG
        xc = -COL_X + 2 * COL_X * (i + 1) / NSEG
        webs.append([(xa, ty, z_bot(xa)), (xb, ty, z_top(xb))])
        webs.append([(xb, ty, z_top(xb)), (xc, ty, z_bot(xc))])
    for sx in (-1, 1):  # knee braces column → bottom chord
        webs.append([(sx * COL_X, ty, H_COL - 1.6), (sx * (COL_X - 2.2), ty, z_bot(sx * (COL_X - 2.2)))])
tube("roof_truss_chords", chords, 0.085, TRUSS_STEEL, ROOF)
tube("roof_truss_webs", webs, 0.04, TRUSS_STEEL, ROOF)
bm = bmesh.new()
for ty in TRUSS_YS:
    for sx in (-1, 1):
        box(bm, sx * COL_X - 0.16, sx * COL_X + 0.16, ty - 0.16, ty + 0.16, 0.0, z_top(sx * COL_X) + 0.05)
        box(bm, sx * COL_X - 0.3, sx * COL_X + 0.3, ty - 0.3, ty + 0.3, 0.0, 0.03, 1)  # base plates
mesh_obj("roof_columns", bm, [TRUSS_STEEL, DARK_STEEL], ROOF, bevel=0.01)
PURLIN_X = np.linspace(-COL_X + 0.3, COL_X - 0.3, 15)
tube("roof_purlins", [[(x, TRUSS_YS[0] - 0.8, z_top(x) + 0.12), (x, TRUSS_YS[-1] + 0.8, z_top(x) + 0.12)] for x in PURLIN_X], 0.05, TRUSS_STEEL, ROOF)
tube("roof_eave_beams", [[(sx * COL_X, TRUSS_YS[0] - 0.8, H_COL + 0.4), (sx * COL_X, TRUSS_YS[-1] + 0.8, H_COL + 0.4)] for sx in (-1, 1)],
     0.11, TRUSS_STEEL, ROOF)
NARC = 80
xs_ = np.linspace(-COL_X - 0.4, COL_X + 0.4, NARC + 1)
arc_len = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(xs_), np.diff([z_top(x) for x in xs_])))])
Y0R, Y1R = TRUSS_YS[0] - 0.8, TRUSS_YS[-1] + 0.8
bm = bmesh.new()
uvl = bm.loops.layers.uv.verify()
for i in range(NARC):
    xa, xb = xs_[i], xs_[i + 1]
    za, zb = z_top(xa) + 0.2, z_top(xb) + 0.2
    strip = int(arc_len[i] // 2.1)
    quad(bm, [(xa, Y0R, za), (xb, Y0R, zb), (xb, Y1R, zb), (xa, Y1R, za)], 1 if strip % 4 == 1 else 0,
         [(arc_len[i], Y0R), (arc_len[i + 1], Y0R), (arc_len[i + 1], Y1R), (arc_len[i], Y1R)], uvl)
mesh_obj("roof_polycarbonate", bm, [POLY_OPAL, POLY_CLEAR], ROOF, uv=False)
bm = bmesh.new()
for k in range(int(arc_len[-1] // 1.05) + 1):  # glazing bars every 1.05 m (opaque → crisp stripes of shadow)
    i = int(np.clip(np.searchsorted(arc_len, k * 1.05), 1, NARC)) - 1
    x = xs_[i]
    z = z_top(x) + 0.17
    slope = math.atan2(z_top(xs_[i + 1]) - z_top(xs_[i]), xs_[i + 1] - xs_[i])
    dx, dz = math.cos(slope) * 0.03, math.sin(slope) * 0.03
    quad(bm, [(x - dx, Y0R, z - dz), (x + dx, Y0R, z + dz), (x + dx, Y1R, z + dz), (x - dx, Y1R, z - dz)], 0)
    quad(bm, [(x - dx, Y1R, z - dz - 0.05), (x + dx, Y1R, z + dz - 0.05), (x + dx, Y0R, z + dz - 0.05), (x - dx, Y0R, z - dz - 0.05)], 0)
for ty in TRUSS_YS:
    for i in range(NARC):
        xa, xb = xs_[i], xs_[i + 1]
        quad(bm, [(xa, ty - 0.04, z_top(xa) + 0.17), (xb, ty - 0.04, z_top(xb) + 0.17), (xb, ty + 0.04, z_top(xb) + 0.17), (xa, ty + 0.04, z_top(xa) + 0.17)], 0)
mesh_obj("roof_glazing_bars", bm, [Mk["frame"]], ROOF)
flood_h, flood_l = bpy.data.meshes.new("flood_housing"), bpy.data.meshes.new("flood_led")
bh = bmesh.new()
box(bh, -0.32, 0.32, -0.22, 0.22, -0.07, 0.07)
box(bh, -0.36, 0.36, -0.24, 0.24, 0.07, 0.09)
box(bh, -0.04, 0.04, -0.03, 0.03, 0.07, 0.28)
K.box_uv(bh)
bh.to_mesh(flood_h)
bh.free()
flood_h.materials.append(FLOOD_HOUSING)
bl = bmesh.new()
box(bl, -0.29, 0.29, -0.19, 0.19, -0.075, -0.07)
bl.to_mesh(flood_l)
bl.free()
flood_l.materials.append(FLOOD_LED)
for i, ty in enumerate(TRUSS_YS[1:-1]):
    for sx in (-1, 1):
        x = sx * 9.2
        for me in (flood_h, flood_l):
            ob = bpy.data.objects.new(f"flood_{i}_{sx}_{me.name}", me)
            ob.location = (x, ty, z_bot(x) - 0.3)
            ob.rotation_euler = (0, math.radians(sx * 40), 0)  # aimed at the pitch centre line
            ROOF.objects.link(ob)
bm = bmesh.new()  # lifting beams under the trusses: the goals hang here before they drop
for g in (GOAL_A, GOAL_B):
    y0, y1 = (18.0, 24.0) if g["y"] > 0 else (-24.0, -18.0)
    for sx in (-1, 1):
        x = sx * 1.56
        zb = z_bot(x) - 0.12
        box(bm, x - 0.07, x + 0.07, y0, y1, zb - 0.22, zb)
        box(bm, x - 0.05, x + 0.05, g["y"] - 0.05, g["y"] + 0.05, zb - 0.62, zb - 0.22)
G_HOOK_Z = z_bot(1.56) - 0.12 - 0.62
mesh_obj("goal_lifting_beams", bm, [DARK_STEEL], ROOF, bevel=0.005)
bpy.ops.mesh.primitive_cube_add(size=1.0)
haze = bpy.context.active_object
haze.name = "roof_haze_volume"
for c_ in haze.users_collection:
    c_.objects.unlink(haze)
FX.objects.link(haze)
haze.scale = (2 * FENCE_X + 6, 2 * FENCE_Y + 6, 11.0)
haze.location = (0, 0, 5.5)
hm = bpy.data.materials.new("S06_haze")
hm.use_nodes = True
hnt = hm.node_tree
hnt.nodes.clear()
pv = hnt.nodes.new("ShaderNodeVolumePrincipled")
pv.inputs["Density"].default_value = 0.0012
pv.inputs["Anisotropy"].default_value = 0.6
pv.inputs["Color"].default_value = (0.95, 0.96, 1.0, 1.0)
hnt.links.new(pv.outputs[0], hnt.nodes.new("ShaderNodeOutputMaterial").inputs["Volume"])
haze.data.materials.append(hm)

# --------------------------------------------------------------------------- fence, benches
bm_m = bmesh.new()
uvm_ = bm_m.loops.layers.uv.verify()
tube_polys = []


def fence(a, b, h):
    a, b = Vector(a), Vector(b)
    L_ = (b - a).length
    d = (b - a).normalized()
    n = max(1, int(round(L_ / 2.5)))
    for k in range(n + 1):
        p = a + d * (L_ * k / n)
        tube_polys.append([(p.x, p.y, 0.0), (p.x, p.y, h + 0.04)])
    for z0 in (h, 0.1):
        tube_polys.append([(a.x, a.y, z0), (b.x, b.y, z0)])
    quad(bm_m, [(a.x, a.y, 0.06), (b.x, b.y, 0.06), (b.x, b.y, h), (a.x, a.y, h)], 0, [(0, 0), (L_, 0), (L_, h - 0.06), (0, h - 0.06)], uvm_)


fence((-FENCE_X, -FENCE_Y, 0), (-FENCE_X, FENCE_Y, 0), 3.0)
fence((FENCE_X, -FENCE_Y, 0), (FENCE_X, FENCE_Y, 0), 3.0)
fence((-FENCE_X, -FENCE_Y, 0), (FENCE_X, -FENCE_Y, 0), 4.0)
fence((-FENCE_X, FENCE_Y, 0), (FENCE_X, FENCE_Y, 0), 4.0)
tube("fence_posts_rails", tube_polys, 0.03, FENCE_GREEN, ENV)
mesh_obj("fence_mesh_panels", bm_m, [FENCE_MESH], ENV, uv=False)
bm = bmesh.new()
for sx in (-1, 1):
    for yc in (-12.0, -3.0, 6.0, 14.0):
        x = sx * 13.55
        for k in range(3):
            box(bm, x - 0.22 + k * 0.15, x - 0.10 + k * 0.15, yc - 2.0, yc + 2.0, 0.43, 0.46, 1)
        box(bm, x + sx * 0.2, x + sx * 0.23, yc - 2.0, yc + 2.0, 0.55, 0.85, 1)
        for yy in (yc - 1.8, yc, yc + 1.8):
            box(bm, x - 0.2, x + 0.2, yy - 0.025, yy + 0.025, 0.0, 0.43, 0)
            box(bm, x + sx * 0.2, x + sx * 0.23, yy - 0.02, yy + 0.02, 0.43, 0.85, 0)
mesh_obj("benches_side", bm, [DARK_STEEL, DOOR_WOOD], ENV, bevel=0.004)

# --------------------------------------------------------------------------- the school building (after the real left building)
B_X0 = XF - 14.0
B_Y0, B_Y1 = -42.0, 26.0
FLOOR_H = 3.3
EAVE = 3 * FLOOR_H + 0.4
WIN_W, WIN_H = 1.32, 1.55
PITCH_W = 2.9
SKIN = 0.4
ROOM_D = 4.0
ENTRANCE_Y = (-7.7, -5.5)
DOOR_H = 2.5
brnd = random.Random(7)
bm_wall, bm_plinth, bm_frame, bm_glass, bm_int, bm_sill, bm_grille, bm_ac, bm_acd = (bmesh.new() for _ in range(9))
CURTAIN_COLS = ["#C9B79A", "#9FB4C6", "#D8CDBE", "#B98C7A", "#A7B79A", "#E4DED2", "#8E9AAE"]
curtain_mats = [pbsdf(f"S06_curtain_{i}", h_, rough=0.9, sheen=0.4) for i, h_ in enumerate(CURTAIN_COLS)]
bm_curts = [bmesh.new() for _ in CURTAIN_COLS]
grille_tubes = []
win_cols = [B_Y0 + 1.5 + PITCH_W * i for i in range(int((B_Y1 - B_Y0 - 2.5) / PITCH_W))]
xg = XF - 0.2  # glass plane, recessed 20 cm (window depth)
box(bm_wall, B_X0, XF - ROOM_D, B_Y0, B_Y1, 0.0, EAVE)  # main body behind the rooms
box(bm_int, XF - ROOM_D - 0.01, XF - ROOM_D + 0.01, B_Y0 + 0.2, B_Y1 - 0.2, 0.0, EAVE - 0.4)  # dim rooms behind the glass
for k in range(1, 4):
    box(bm_int, XF - ROOM_D, XF - SKIN + 0.02, B_Y0, B_Y1, k * FLOOR_H - 0.12, k * FLOOR_H + 0.1)
for yy in (B_Y0, B_Y1 - SKIN):
    box(bm_wall, XF - ROOM_D, XF, yy, yy + SKIN, 0.0, EAVE)
for fl in range(3):
    zf = fl * FLOOR_H
    z0 = zf + 0.95
    zf1 = (fl + 1) * FLOOR_H if fl < 2 else EAVE
    openings = [yi for yi in win_cols if not (fl == 0 and yi + WIN_W > ENTRANCE_Y[0] - 0.3 and yi < ENTRANCE_Y[1] + 0.3)]
    if fl == 0:  # under the sills, interrupted by the entrance
        box(bm_wall, XF - SKIN, XF, B_Y0 + SKIN, ENTRANCE_Y[0], zf, z0)
        box(bm_wall, XF - SKIN, XF, ENTRANCE_Y[1], B_Y1 - SKIN, zf, z0)
        box(bm_wall, XF - SKIN, XF, ENTRANCE_Y[0], ENTRANCE_Y[1], DOOR_H, z0 + WIN_H)
    else:
        box(bm_wall, XF - SKIN, XF, B_Y0 + SKIN, B_Y1 - SKIN, zf, z0)
    box(bm_wall, XF - SKIN, XF, B_Y0 + SKIN, B_Y1 - SKIN, z0 + WIN_H, zf1)
    edges_y = [B_Y0 + SKIN] + [v for yi in openings for v in (yi, yi + WIN_W)] + [B_Y1 - SKIN]
    if fl == 0:
        edges_y = sorted(edges_y + list(ENTRANCE_Y))
    for a_, b_ in zip(edges_y[0::2], edges_y[1::2]):
        if b_ - a_ > 1e-3:
            box(bm_wall, XF - SKIN, XF, a_, b_, z0, z0 + WIN_H)
    for yi in openings:
        kind = brnd.choice(("two", "three", "transom"))
        y0, y1, za, zb = yi, yi + WIN_W, z0, z0 + WIN_H
        t = 0.065
        for (a1, b1, c1, d1) in ((y0, y1, za, za + t), (y0, y1, zb - t, zb), (y0, y0 + t, za, zb), (y1 - t, y1, za, zb)):
            box(bm_frame, xg - 0.04, xg + 0.03, a1, b1, c1, d1)
        if kind in ("two", "three"):
            n_ = 2 if kind == "two" else 3
            for q in range(1, n_):
                yc = y0 + WIN_W * q / n_
                box(bm_frame, xg - 0.035, xg + 0.025, yc - 0.03, yc + 0.03, za, zb)
        if kind in ("three", "transom"):
            box(bm_frame, xg - 0.035, xg + 0.025, y0, y1, zb - 0.45, zb - 0.40)
        if brnd.random() < 0.12:  # one sash opened inward
            ang = math.radians(brnd.uniform(18, 35))
            hy, w_ = y0 + t, WIN_W / 2 - t
            quad(bm_glass, [(xg, hy, za + t), (xg - math.sin(ang) * w_, hy + math.cos(ang) * w_, za + t),
                            (xg - math.sin(ang) * w_, hy + math.cos(ang) * w_, zb - t), (xg, hy, zb - t)])
            quad(bm_glass, [(xg, y0 + WIN_W / 2, za + t), (xg, y1 - t, za + t), (xg, y1 - t, zb - t), (xg, y0 + WIN_W / 2, zb - t)])
        else:
            quad(bm_glass, [(xg, y0 + t, za + t), (xg, y1 - t, za + t), (xg, y1 - t, zb - t), (xg, y0 + t, zb - t)])
        r_ = brnd.random()  # behind the glass: curtains / a blind / nothing — no two windows alike
        cm = brnd.randrange(len(CURTAIN_COLS))
        xc = xg - 0.12
        if r_ < 0.45:
            cl_, cr_ = brnd.uniform(0.15, 0.5), brnd.uniform(0.1, 0.5)
            quad(bm_curts[cm], [(xc, y0 + 0.05, za + 0.05), (xc, y0 + 0.05 + WIN_W * cl_, za + 0.05), (xc, y0 + 0.05 + WIN_W * cl_, zb + 0.1), (xc, y0 + 0.05, zb + 0.1)])
            quad(bm_curts[cm], [(xc, y1 - 0.05 - WIN_W * cr_, za + 0.05), (xc, y1 - 0.05, za + 0.05), (xc, y1 - 0.05, zb + 0.1), (xc, y1 - 0.05 - WIN_W * cr_, zb + 0.1)])
        elif r_ < 0.75:
            drop = brnd.uniform(0.2, 0.95)
            quad(bm_curts[5 if cm % 2 else 2], [(xc, y0 + 0.05, zb - WIN_H * drop), (xc, y1 - 0.05, zb - WIN_H * drop), (xc, y1 - 0.05, zb), (xc, y0 + 0.05, zb)])
        box(bm_sill, XF - 0.02, XF + 0.08, y0 - 0.07, y1 + 0.07, za - 0.06, za - 0.01)
        if fl == 0:  # ground-floor grilles, three patterns
            gx0, gx1 = XF + 0.04, XF + 0.06
            gk = brnd.choice(("bars", "diamond", "arch"))
            for (a1, b1, c1, d1) in ((y0 - 0.04, y1 + 0.04, za - 0.03, za), (y0 - 0.04, y1 + 0.04, zb, zb + 0.03),
                                     (y0 - 0.04, y0 - 0.01, za - 0.03, zb + 0.03), (y1 + 0.01, y1 + 0.04, za - 0.03, zb + 0.03)):
                box(bm_grille, gx0, gx1, a1, b1, c1, d1)
            for q in range(1, 10):
                yc = y0 + WIN_W * q / 10
                box(bm_grille, gx0, gx1, yc - 0.008, yc + 0.008, za, zb)
            for zc in (za + WIN_H * 0.33, za + WIN_H * 0.66):
                box(bm_grille, gx0, gx1, y0, y1, zc - 0.008, zc + 0.008)
            cy_, cz_ = (y0 + y1) / 2, (za + zb) / 2
            if gk == "diamond":
                grille_tubes.append([(gx0 + 0.01, cy_ - 0.35, cz_), (gx0 + 0.01, cy_, cz_ + 0.45), (gx0 + 0.01, cy_ + 0.35, cz_),
                                     (gx0 + 0.01, cy_, cz_ - 0.45), (gx0 + 0.01, cy_ - 0.35, cz_)])
            elif gk == "arch":
                grille_tubes.append([(gx0 + 0.01, y0 + 0.02 + (WIN_W - 0.04) * (0.5 - 0.5 * math.cos(math.pi * q / 16)),
                                      zb - 0.35 + 0.3 * math.sin(math.pi * q / 16)) for q in range(17)])
        if fl >= 1 and brnd.random() < 0.14:  # AC units on some upper-floor piers
            ya = y1 + 0.25
            za_ = za + brnd.uniform(0.2, 0.9)
            box(bm_ac, XF, XF + 0.3, ya, ya + 0.82, za_, za_ + 0.56)
            box(bm_acd, XF + 0.3, XF + 0.305, ya + 0.08, ya + 0.56, za_ + 0.06, za_ + 0.5)
            box(bm_acd, XF, XF + 0.34, ya + 0.05, ya + 0.09, za_ - 0.06, za_)
            box(bm_acd, XF, XF + 0.34, ya + 0.73, ya + 0.77, za_ - 0.06, za_)
            grille_tubes.append([(XF + 0.15, ya + 0.75, za_), (XF + 0.15, ya + 0.75, za_ - 0.6)])  # condensate pipe
box(bm_plinth, XF, XF + 0.06, B_Y0, ENTRANCE_Y[0], 0.0, 0.75)
box(bm_plinth, XF, XF + 0.06, ENTRANCE_Y[1], B_Y1, 0.0, 0.75)
box(bm_wall, XF - 0.05, XF + 0.04, B_Y0, B_Y1, EAVE - 0.35, EAVE - 0.05)  # cornice band
mesh_obj("school_walls", bm_wall, [CREAM], BLD, bevel=0.008)
mesh_obj("school_plinth_grey", bm_plinth, [PLINTH], BLD, bevel=0.01)
mesh_obj("school_window_frames", bm_frame, [PVC], BLD, bevel=0.004)
mesh_obj("school_window_glass", bm_glass, [GLASS], BLD, uv=False)
mesh_obj("school_interiors", bm_int, [INTERIOR], BLD)
mesh_obj("school_sills", bm_sill, [SILL], BLD, bevel=0.006)
mesh_obj("school_ground_floor_grilles", bm_grille, [GRILLE], BLD)
tube("school_grille_ornaments_ac_pipes", grille_tubes, 0.008, GRILLE, BLD)
mesh_obj("school_ac_units", bm_ac, [AC_WHITE], BLD, bevel=0.015)
mesh_obj("school_ac_details", bm_acd, [DARK_STEEL], BLD)
for i, bmc in enumerate(bm_curts):
    mesh_obj(f"school_curtains_{i}", bmc, [curtain_mats[i]], BLD, uv=False)
bm = bmesh.new()  # entrance: double door, steps, small canopy
e0, e1 = ENTRANCE_Y
box(bm, XF - 0.22, XF - 0.16, e0, e1, 0.0, DOOR_H, 0)
for a1, b1 in ((e0 + 0.08, (e0 + e1) / 2 - 0.03), ((e0 + e1) / 2 + 0.03, e1 - 0.08)):
    box(bm, XF - 0.165, XF - 0.15, a1 + 0.12, b1 - 0.12, 1.0, 2.25, 1)
for s_ in range(3):
    box(bm, XF, XF + 1.3 - s_ * 0.35, e0 - 0.6, e1 + 0.6, 0.0, 0.16 * (s_ + 1), 2)
box(bm, XF, XF + 1.6, e0 - 0.8, e1 + 0.8, 2.95, 3.12, 2)
box(bm, XF + 1.55, XF + 1.62, e0 - 0.8, e1 + 0.8, 2.85, 3.18, 3)
mesh_obj("school_entrance", bm, [DOOR_WOOD, GLASS, SILL, ROOF_BROWN], BLD, bevel=0.006)
tube("school_canopy_ties", [[(XF, e0 - 0.6, 3.9), (XF + 1.5, e0 - 0.6, 3.12)], [(XF, e1 + 0.6, 3.9), (XF + 1.5, e1 + 0.6, 3.12)]], 0.015, DARK_STEEL, BLD)
OV = 0.5  # hip roof in brown profiled metal + brown fascia (the real building's brown roof edge)
rx0, rx1, ry0, ry1 = B_X0 - OV, XF + OV, B_Y0 - OV, B_Y1 + OV
half = (rx1 - rx0) / 2
rh = half * math.tan(math.radians(22))
xm = (rx0 + rx1) / 2
bm = bmesh.new()
A, B_, C_, D_ = (rx1, ry0, EAVE), (rx1, ry1, EAVE), (rx0, ry1, EAVE), (rx0, ry0, EAVE)
R0, R1 = (xm, ry0 + half, EAVE + rh), (xm, ry1 - half, EAVE + rh)
for poly in ((A, B_, R1, R0), (C_, D_, R0, R1), (B_, C_, R1), (D_, A, R0)):
    bm.faces.new([bm.verts.new(p) for p in poly])
rf = mesh_obj("school_roof", bm, [ROOF_BROWN], BLD)
rf.modifiers.new("Thick", "SOLIDIFY").thickness = 0.06
bm = bmesh.new()
box(bm, rx1 - 0.04, rx1 + 0.02, ry0, ry1, EAVE - 0.3, EAVE)
box(bm, rx0 - 0.02, rx1, ry0 - 0.02, ry0 + 0.04, EAVE - 0.3, EAVE)
box(bm, rx0 - 0.02, rx1, ry1 - 0.04, ry1 + 0.02, EAVE - 0.3, EAVE)
mesh_obj("school_roof_fascia_brown", bm, [ROOF_BROWN], BLD, bevel=0.004)
pipes = [[(rx1 - 0.1, ry0 + 0.2, EAVE - 0.15), (rx1 - 0.1, ry1 - 0.2, EAVE - 0.15)]]
for yi in win_cols[2::5]:
    yp = yi + WIN_W + (PITCH_W - WIN_W) / 2
    pipes.append([(rx1 - 0.1, yp, EAVE - 0.15), (XF + 0.12, yp, EAVE - 0.5), (XF + 0.12, yp, 0.35), (XF + 0.35, yp, 0.12)])
tube("school_gutter_downpipes", pipes, 0.05, PIPE_BROWN, BLD, fillet=0.15)
for o in BLD.objects:
    if o.type in ("MESH", "CURVE"):
        for m in o.data.materials:
            if m and not m.get("hazed"):
                add_haze(m, amount=0.85, dist=900.0)
                m["hazed"] = True

# --------------------------------------------------------------------------- Samarkand trees: plane tree (chinor), poplar, mulberry


def leaf_material(name, light_hex, dark_hex, lobed=False):
    m, nb, b = mat_new(name)
    tc = nb.N.new("ShaderNodeTexCoord")
    s = nb.sep(tc.outputs["UV"])
    u = nb.m("ABSOLUTE", nb.m("SUBTRACT", s[0], 0.5))
    width = nb.m("MULTIPLY", nb.m("POWER", nb.m("SINE", nb.m("MULTIPLY", s[1], math.pi)), 0.7), 0.48)
    if lobed:  # palmate plane-tree leaf: lobes along the outline
        width = nb.m("MULTIPLY", width, nb.m("ADD", 0.78, nb.m("MULTIPLY", nb.m("ABSOLUTE", nb.m("SINE", nb.m("MULTIPLY", s[1], 9.0))), 0.3)))
    alpha = nb.m("LESS_THAN", u, width)
    at = nb.N.new("ShaderNodeAttribute")
    at.attribute_type = "GEOMETRY"
    at.attribute_name = "lr"
    col = nb.ramp(at.outputs["Fac"], [(0.0, hexc(dark_hex)), (0.6, hexc(light_hex)), (1.0, K.shade(hexc(light_hex), 1.15))])
    col = nb.mix(nb.m("MULTIPLY", nb.m("LESS_THAN", u, 0.012), 0.25), col, K.shade(hexc(light_hex), 1.3))
    nb.L.new(col, b.inputs["Base Color"])
    K.bsdf_set(b, rough=0.45)
    b.inputs["Specular IOR Level"].default_value = 0.4
    out = next(n for n in nb.N if n.type == "OUTPUT_MATERIAL")
    tl = nb.N.new("ShaderNodeBsdfTranslucent")  # backlit leaves glow
    nb.L.new(col, tl.inputs["Color"])
    mx = nb.N.new("ShaderNodeMixShader")
    mx.inputs["Fac"].default_value = 0.3
    nb.L.new(b.outputs[0], mx.inputs[1])
    nb.L.new(tl.outputs[0], mx.inputs[2])
    tr = nb.N.new("ShaderNodeBsdfTransparent")
    mx2 = nb.N.new("ShaderNodeMixShader")
    nb.L.new(alpha, mx2.inputs["Fac"])
    nb.L.new(tr.outputs[0], mx2.inputs[1])
    nb.L.new(mx.outputs[0], mx2.inputs[2])
    nb.L.new(mx2.outputs[0], out.inputs["Surface"])
    m.surface_render_method = "DITHERED"
    return m


def bark_material(name, a_hex, b_hex, mottled=False):
    m, nb, b = mat_new(name)
    tc = nb.N.new("ShaderNodeTexCoord")
    p = tc.outputs["Object"]
    if mottled:  # plane-tree bark: grey-green, cream and olive flakes
        col = nb.ramp(nb.noise(p, 2.2, 3.0, 0.4), [(0.35, hexc(a_hex)), (0.5, hexc("#B9B08E")), (0.65, hexc(b_hex))])
    else:
        col = nb.ramp(nb.noise(p, 6.0, 6.0, 0.6), [(0.35, hexc(a_hex)), (0.7, hexc(b_hex))])
    nb.L.new(col, b.inputs["Base Color"])
    K.bsdf_set(b, rough=0.9)
    mp = nb.N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (8.0, 8.0, 1.2)
    nb.L.new(p, mp.inputs["Vector"])
    K.bump(nb.nt, b, nb.noise(mp.outputs["Vector"], 6.0, 8.0, 0.7), 0.6, 0.02)
    return m


SPECIES = {
    "plane": dict(leaf=leaf_material("S06_leaf_plane", "#6E9A3A", "#3F6A22", lobed=True), bark=bark_material("S06_bark_plane", "#8C8A74", "#6E7458", mottled=True),
                  trunk_frac=0.3, depth=6, children=(2, 3, 3), angle=(0.45, 0.85), decay=(0.64, 0.8), up=0.06, wig=0.16,
                  leaves=46, spread=0.5, size=0.17, trunk_r=0.034),
    "mulberry": dict(leaf=leaf_material("S06_leaf_mulberry", "#5E8E34", "#2F5A1C"), bark=bark_material("S06_bark_mulberry", "#4E3D2E", "#7A6650"),
                     trunk_frac=0.28, depth=6, children=(2, 3), angle=(0.55, 0.95), decay=(0.62, 0.78), up=0.02, wig=0.22,
                     leaves=30, spread=0.36, size=0.11, trunk_r=0.04),
    "poplar": dict(leaf=leaf_material("S06_leaf_poplar", "#5A8A30", "#2C5219"), bark=bark_material("S06_bark_poplar", "#8F918A", "#5F625C"),
                   size=0.075, trunk_r=0.016),
}
for sp in SPECIES.values():
    add_haze(sp["leaf"], 0.85, 900.0)
    add_haze(sp["bark"], 0.85, 900.0)


def leaves_mesh(name, clusters, sp, seed):
    """Leaf cards with a per-leaf random attribute ('lr' → colour variation)."""
    bm = bmesh.new()
    uvl_ = bm.loops.layers.uv.verify()
    lr = bm.faces.layers.float.new("lr")
    for (a, b, n, spread) in clusters:
        for _ in range(n):
            p = a.lerp(b, seed.random()) + Vector((seed.gauss(0, spread), seed.gauss(0, spread), seed.gauss(0, spread * 0.75)))
            nrm = Vector((seed.uniform(-1, 1), seed.uniform(-1, 1), seed.uniform(-0.2, 1))).normalized()
            side = nrm.cross(Vector((0, 0, 1)))
            side = side.normalized() if side.length > 1e-3 else Vector((1, 0, 0))
            up = side.cross(nrm).normalized()
            s_ = sp["size"] * seed.uniform(0.7, 1.3)
            q = [p - side * s_ * 0.5, p + side * s_ * 0.5, p + side * s_ * 0.5 + up * s_, p - side * s_ * 0.5 + up * s_]
            f = bm.faces.new([bm.verts.new(v) for v in q])
            for lp, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                lp[uvl_].uv = uv
            f[lr] = seed.random()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(sp["leaf"])
    ob = bpy.data.objects.new(name, me)
    BG.objects.link(ob)
    return ob


def branching_tree(name, base, kind, height, seed):
    sp = SPECIES[kind]
    levels, twigs = {}, []

    def grow(p, d, length, level):
        pts, cur, dv = [p], p.copy(), d.copy()
        for _ in range(4):
            dv = (dv + Vector((seed.gauss(0, sp["wig"]), seed.gauss(0, sp["wig"]), sp["up"]))).normalized()
            cur = cur + dv * (length / 4)
            pts.append(cur.copy())
        levels.setdefault(level, []).append([tuple(v) for v in pts])
        if level >= sp["depth"]:
            twigs.append((pts[-3], pts[-1]))
            return
        n = seed.choice(sp["children"])
        for k in range(n):
            ang = seed.uniform(*sp["angle"])
            az = k / n * 2 * math.pi + seed.uniform(-0.7, 0.7)
            side = dv.orthogonal().normalized()
            side.rotate(Matrix.Rotation(az, 3, dv))
            nd = (dv * math.cos(ang) + side * math.sin(ang)).normalized()
            start = pts[-1] if k == 0 else pts[seed.randint(2, 3)]
            grow(start, nd, length * seed.uniform(*sp["decay"]), level + 1)

    grow(Vector(base), Vector((seed.uniform(-0.05, 0.05), seed.uniform(-0.05, 0.05), 1)).normalized(), height * sp["trunk_frac"], 0)
    for lv, polys in levels.items():
        tube(f"{name}_branches_L{lv}", polys, max(height * sp["trunk_r"] * (0.6 ** lv), 0.008), sp["bark"], BG, res=3 if lv < 3 else 1)
    leaves_mesh(f"{name}_leaves", [(a, b, sp["leaves"], sp["spread"]) for a, b in twigs], sp, seed)


def poplar(name, base, height, seed):
    """Lombardy poplar (terak): straight trunk, many short up-swept branches forming a narrow column."""
    sp = SPECIES["poplar"]
    b0 = Vector(base)
    trunk = [tuple(b0 + Vector((seed.gauss(0, 0.03), seed.gauss(0, 0.03), height * t))) for t in np.linspace(0, 0.97, 8)]
    tube(f"{name}_trunk", [trunk], height * sp["trunk_r"], sp["bark"], BG, res=3)
    branches, clusters = [], []
    hz = height * 0.1
    while hz < height * 0.95:
        t = (hz - height * 0.1) / (height * 0.85)
        rad = 1.6 * (math.sin(math.pi * min(1.0, t * 1.1 + 0.05)) ** 0.7) * (height / 20.0) + 0.3
        ang = math.radians(seed.uniform(14, 26))
        az = seed.uniform(0, 2 * math.pi)
        d = Vector((math.cos(az) * math.sin(ang), math.sin(az) * math.sin(ang), math.cos(ang)))
        ln = rad / max(math.sin(ang), 0.2)
        a = b0 + Vector((0, 0, hz))
        b = a + d * ln
        branches.append([tuple(a), tuple(a.lerp(b, 0.5) + Vector((0, 0, 0.1))), tuple(b)])
        clusters.append((a.lerp(b, 0.35), b, int(60 + ln * 40), 0.28))
        hz += seed.uniform(0.25, 0.45)
    tube(f"{name}_branches", branches, 0.025, sp["bark"], BG, res=1)
    leaves_mesh(f"{name}_leaves", clusters, sp, seed)


trnd = random.Random(11)
TREES = [("mulberry", (x, y), trnd.uniform(6.5, 8.0)) for x, y in ((-18.7, -15.0), (-18.4, 0.5), (-18.9, 16.0))]
TREES += [("poplar", (19.6 + trnd.uniform(-0.3, 0.3), float(y)), trnd.uniform(18.0, 24.0)) for y in np.arange(-36.0, 31.0, 4.6)]
TREES += [("plane", (x, y), h) for x, y, h in ((-7.0, -33.5, 19.0), (6.5, -36.0, 21.0), (16.0, -31.0, 17.0), (-14.0, 33.0, 18.0), (9.0, 35.0, 20.0))]
TREES += [("mulberry", (x, y), trnd.uniform(6.5, 8.0)) for x, y in ((-1.0, -31.5), (24.0, -40.0))]
for i, (kind, (x, y), h) in enumerate(TREES):
    seed = random.Random(100 + i)
    if kind == "poplar":
        poplar(f"tree_{i:02d}_poplar", (x, y, 0.0), h, seed)
    else:
        branching_tree(f"tree_{i:02d}_{kind}", (x, y, 0.0), kind, h, seed)

# --------------------------------------------------------------------------- neighbouring low houses and rooftops, distant mountains
WALLS = [plaster(f"S06_house_wall_{i}", h_, stain=0.15, dirt=0.25) for i, h_ in enumerate(("#E6DDCB", "#D9C4A0", "#EFEBE2", "#C9B28C", "#A8705A"))]
ROOFS = [painted_steel(f"S06_house_roof_{i}", h_, rough=0.5, wear=0.15) for i, h_ in enumerate(("#4F6E57", "#4C6A86", "#8B8F92", "#7A4A36", "#9AA0A2"))]
for m in ROOFS:
    corrugate(m, 0, 0.08)
for m in WALLS + ROOFS:
    add_haze(m, 0.85, 700.0)
hrnd = random.Random(23)
bm_w = [bmesh.new() for _ in WALLS]
bm_r = [bmesh.new() for _ in ROOFS]
bm_win = bmesh.new()
houses = []
for k in range(70):
    if k < 26:
        x, y = hrnd.uniform(27, 110), hrnd.uniform(-90, 60)
    elif k < 52:
        x, y = hrnd.uniform(-80, 90), hrnd.uniform(-130, -45)
    else:
        x, y = hrnd.uniform(-60, 60), hrnd.uniform(36, 110)
    if any(abs(x - hx) < 13 and abs(y - hy) < 13 for hx, hy in houses):
        continue
    houses.append((x, y))
    w, d, h = hrnd.uniform(7, 14), hrnd.uniform(7, 12), hrnd.choice((3.2, 3.4, 3.6, 6.4, 6.8))
    wi = hrnd.randrange(len(WALLS))
    box(bm_w[wi], x - w / 2, x + w / 2, y - d / 2, y + d / 2, 0.0, h)
    for q in range(int(w // 3)):
        wx = x - w / 2 + 1.2 + q * 3.0
        for zz in ([1.0] if h < 5 else [1.0, 4.2]):
            box(bm_win, wx, wx + 1.2, y - d / 2 - 0.02, y + d / 2 + 0.02, zz, zz + 1.3)
    ri = hrnd.randrange(len(ROOFS))
    if hrnd.random() < 0.65:  # hipped profiled-metal roof
        rh_ = hrnd.uniform(1.2, 2.2)
        ov = 0.4
        a_, b_, c_, d_ = (x - w / 2 - ov, y - d / 2 - ov, h), (x + w / 2 + ov, y - d / 2 - ov, h), (x + w / 2 + ov, y + d / 2 + ov, h), (x - w / 2 - ov, y + d / 2 + ov, h)
        r0, r1 = (x - w / 4, y, h + rh_), (x + w / 4, y, h + rh_)
        for poly in ((a_, b_, r1, r0), (c_, d_, r0, r1), (b_, c_, r1), (d_, a_, r0)):
            bm_r[ri].faces.new([bm_r[ri].verts.new(p) for p in poly])
    else:  # flat roof with a parapet
        box(bm_w[wi], x - w / 2 - 0.05, x + w / 2 + 0.05, y - d / 2 - 0.05, y + d / 2 + 0.05, h, h + 0.5)
        box(bm_r[ri], x - w / 2 + 0.2, x + w / 2 - 0.2, y - d / 2 + 0.2, y + d / 2 - 0.2, h + 0.05, h + 0.12)
for i, b_ in enumerate(bm_w):
    mesh_obj(f"houses_walls_{i}", b_, [WALLS[i]], BG)
for i, b_ in enumerate(bm_r):
    mesh_obj(f"houses_roofs_{i}", b_, [ROOFS[i]], BG)
HWIN = pbsdf("S06_house_windows", "#20262B", rough=0.1, coat=0.8)
add_haze(HWIN, 0.85, 700.0)
mesh_obj("houses_windows", bm_win, [HWIN], BG)
mrnd = random.Random(5)  # distant soft mountains to the south (−Y)
bm = bmesh.new()
NM = 140
ridge = []
for i in range(NM + 1):
    az = math.radians(-170 + 160 * i / NM)
    h = 70 + 55 * math.sin(i * 0.11) + 40 * math.sin(i * 0.37 + 1.3) + 18 * math.sin(i * 1.3) + mrnd.uniform(-6, 6)
    ridge.append((az, max(25.0, h)))
RM = 2600.0
for i in range(NM):
    (a0, h0), (a1, h1) = ridge[i], ridge[i + 1]
    p0 = Vector((math.cos(a0) * RM, math.sin(a0) * RM, 0))
    p1 = Vector((math.cos(a1) * RM, math.sin(a1) * RM, 0))
    quad(bm, [(p0.x, p0.y, -30), (p1.x, p1.y, -30), (p1.x * 0.985, p1.y * 0.985, h1 * 2.2), (p0.x * 0.985, p0.y * 0.985, h0 * 2.2)])
MOUNT = pbsdf("S06_mountains", "#6F7F98", rough=0.9)
add_haze(MOUNT, 0.72, 2000.0)
mesh_obj("mountains_far", bm, [MOUNT], BG)

# --------------------------------------------------------------------------- goals: heavy steel, knotted nets (cloth)


def goal_geometry(g):
    name = g["name"]
    root = bpy.data.objects.new(f"GOAL_{name}", None)
    GOALS.objects.link(root)
    bm = bmesh.new()  # white painted steel, 12 cm square welded posts + crossbar
    for sx in (-1, 1):
        box(bm, sx * 1.56 - 0.06, sx * 1.56 + 0.06, -0.06, 0.06, 0.0, 2.12)
    box(bm, -1.62, 1.62, -0.06, 0.06, 2.0, 2.12)
    fr = mesh_obj(f"goal_{name}_posts", bm, [GOAL_WHITE], GOALS, bevel=0.012)
    fr.parent = root
    bm = bmesh.new()  # dark steel: base frame, top bars, welded gusset brackets, base plates, lifting eyes
    for sx in (-1, 1):
        x = sx * 1.56
        box(bm, x - 0.03, x + 0.03, 0.06, 1.04, 0.0, 0.06)
        box(bm, x - 0.03, x + 0.03, 0.06, 0.82, 2.03, 2.09)
        box(bm, x - 0.13, x + 0.13, -0.13, 0.13, -0.002, 0.012)
        box(bm, x - 0.012, x + 0.012, 0.06, 0.3, 1.76, 2.0)
        box(bm, x - 0.012, x + 0.012, 0.06, 0.3, 0.06, 0.3)
        box(bm, x - 0.045, x + 0.045, -0.03, 0.03, 2.12, 2.24)
    box(bm, -1.6, 1.6, 0.96, 1.04, 0.0, 0.07)
    box(bm, -1.6, 1.6, 0.79, 0.85, 2.03, 2.09)
    df = mesh_obj(f"goal_{name}_steel_frame", bm, [DARK_STEEL], GOALS, bevel=0.006)
    df.parent = root
    tb = tube(f"goal_{name}_struts", [[(sx * 1.56, 0.82, 2.06), (sx * 1.56, 1.0, 0.07)] for sx in (-1, 1)], 0.03, DARK_STEEL, GOALS)
    tb.parent = root
    bm = bmesh.new()  # net: four panels, boundary pinned to the frame, 12 cm cells, slack
    pin = []

    def panel(p00, p10, p11, p01, nu, nv, bulge):
        P = [Vector(p) for p in (p00, p10, p11, p01)]
        grid = []
        for j in range(nv + 1):
            row = []
            for i in range(nu + 1):
                u, v = i / nu, j / nv
                q = P[0] * (1 - u) * (1 - v) + P[1] * u * (1 - v) + P[2] * u * v + P[3] * (1 - u) * v
                q = q + Vector(bulge) * (math.sin(math.pi * u) * math.sin(math.pi * v))
                row.append(bm.verts.new(q))
                pin.append(1.0 if i in (0, nu) or j in (0, nv) else 0.0)
            grid.append(row)
        for j in range(nv):
            for i in range(nu):
                bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))

    panel((-1.5, 0.07, 2.02), (1.5, 0.07, 2.02), (1.5, 0.79, 2.02), (-1.5, 0.79, 2.02), 25, 6, (0, 0, -0.12))
    panel((-1.5, 0.82, 2.02), (1.5, 0.82, 2.02), (1.5, 0.97, 0.08), (-1.5, 0.97, 0.08), 25, 17, (0, 0.2, -0.05))
    for sx in (-1, 1):
        x = sx * 1.5
        panel((x, 0.07, 0.08), (x, 0.95, 0.08), (x, 0.8, 2.0), (x, 0.07, 2.0), 8, 16, (sx * 0.12, 0.02, -0.03))
    me = bpy.data.meshes.new(f"goal_{name}_net")
    bm.to_mesh(me)
    bm.free()
    net = bpy.data.objects.new(f"goal_{name}_net", me)
    GOALS.objects.link(net)
    net.parent = root
    vg = net.vertex_groups.new(name="pin")
    vg.add([i for i, w in enumerate(pin) if w > 0], 1.0, "REPLACE")
    cl = net.modifiers.new("Cloth", "CLOTH")
    s = cl.settings
    s.quality = 12
    s.mass = 0.07
    s.air_damping = 0.8
    s.tension_stiffness = s.compression_stiffness = 12.0
    s.shear_stiffness = 3.0
    s.bending_stiffness = 0.04
    s.vertex_group_mass = "pin"
    s.pin_stiffness = 1.0
    cl.collision_settings.use_collision = False
    cl.point_cache.frame_start = F0
    cl.point_cache.frame_end = F1
    ngn, gi_, go_ = new_gn(f"S06_net_knots_{name}")  # knotted cords: 3 mm cords, a 5.5 mm knot at every vertex
    m2c = ngn.nodes.new("GeometryNodeMeshToCurve")
    ngn.links.new(gi_.outputs[0], m2c.inputs["Mesh"])
    circ = ngn.nodes.new("GeometryNodeCurvePrimitiveCircle")
    circ.inputs["Resolution"].default_value = 4
    circ.inputs["Radius"].default_value = 0.003
    c2m = ngn.nodes.new("GeometryNodeCurveToMesh")
    ngn.links.new(m2c.outputs[0], c2m.inputs["Curve"])
    ngn.links.new(circ.outputs[0], c2m.inputs["Profile Curve"])
    m2p = ngn.nodes.new("GeometryNodeMeshToPoints")
    ngn.links.new(gi_.outputs[0], m2p.inputs["Mesh"])
    ico = ngn.nodes.new("GeometryNodeMeshIcoSphere")
    ico.inputs["Radius"].default_value = 0.0055
    ico.inputs["Subdivisions"].default_value = 1
    iop_ = ngn.nodes.new("GeometryNodeInstanceOnPoints")
    ngn.links.new(m2p.outputs[0], iop_.inputs["Points"])
    ngn.links.new(ico.outputs["Mesh"], iop_.inputs["Instance"])
    jn = ngn.nodes.new("GeometryNodeJoinGeometry")
    ngn.links.new(c2m.outputs[0], jn.inputs[0])
    ngn.links.new(iop_.outputs[0], jn.inputs[0])
    smat = ngn.nodes.new("GeometryNodeSetMaterial")
    smat.inputs["Material"].default_value = NET_MAT
    ngn.links.new(jn.outputs[0], smat.inputs["Geometry"])
    ngn.links.new(smat.outputs[0], go_.inputs[0])
    net.modifiers.new("Knots", "NODES").node_group = ngn
    return root, net


def goal_motion(g):
    """Hang under the lifting beam → free fall (g) → hard impact (feet sink into the torn turf) → hop + rattle → settle."""
    D = G_HOOK_Z - 2.24  # hook block bottom → lifting-eye top
    g["impact"] = g["release"] + math.sqrt(2 * D / G)
    g["impact_f"] = int(math.ceil(g["impact"]))
    land = goal_land(g)
    mats = []
    for f in FRAMES:
        if f <= g["release"]:
            m = Matrix.Translation((0, 0, D)) @ land
        elif f < g["impact"]:
            t = f - g["release"]
            m = Matrix.Translation((0, 0, D - 0.5 * G * t * t)) @ land
        else:
            tau = f - g["impact"]
            hop = 0.0
            for amp, t0, dur in ((0.035, 0.0, 5.0), (0.009, 5.0, 3.0)):
                if t0 <= tau <= t0 + dur:
                    hop = amp * 4 * ((tau - t0) / dur) * (1 - (tau - t0) / dur)
            sink = -0.024 * ss(tau / 9.0) - 0.012 * math.exp(-tau / 1.2)
            rx = math.radians(0.55) * math.exp(-tau / 5.0) * math.sin(2 * math.pi * tau / 2.2)
            rz = math.radians(0.35) * math.exp(-tau / 6.0) * math.sin(2 * math.pi * tau / 1.8 + 1.0)
            ry = math.radians(0.3) * math.exp(-tau / 5.0) * math.sin(2 * math.pi * tau / 2.6 + 0.5)
            m = Matrix.Translation((0, 0, hop + sink)) @ land @ Matrix.Translation((0, 0.5, 0)) @ Euler((rx, ry, rz)).to_matrix().to_4x4() @ Matrix.Translation((0, -0.5, 0))
        mats.append(m)
    return mats


GOAL_OBS = {}
for g in (GOAL_B, GOAL_A):
    root, net = goal_geometry(g)
    mats = goal_motion(g)
    bake_matrix(root, FRAMES, mats)
    GOAL_OBS[g["name"]] = (root, net, mats)
    probes = [Vector((sx * 1.62, y_, 0.0)) for sx in (-1, 1) for y_ in (-0.06, 0.06, 1.04)]
    for f, M in zip(FRAMES, mats):
        low = min((M @ p).z for p in probes)
        assert low >= -0.05, f"goal {g['name']} too deep at {f}: {low:.3f}"
    for k, p in enumerate(g["feet"]):
        make_tear(f"goal{g['name']}_{k}", p.x, p.y, 0.24 if k < 2 else 0.18, g["impact_f"], n_flaps=3, n_clumps=6, sink=0.004)
    EVENTS += [dict(frame=g["release"], kind=f"goal_{g['name']}_release", seen=g["name"] == "A"),
               dict(frame=g["impact_f"], kind=f"goal_{g['name']}_impact", exact=round(g["impact"], 2)),
               dict(frame=g["impact_f"], kind=f"goal_{g['name']}_turf_tear"),
               dict(frame=g["impact_f"] + 1, kind=f"goal_{g['name']}_frame_rattle", until=g["impact_f"] + 12),
               dict(frame=g["impact_f"] + 1, kind=f"goal_{g['name']}_net_whip", until=g["impact_f"] + 16)]
assert GOAL_B["impact"] > SLAP + 2 and GOAL_A["impact"] > SLAP, "goals land on laid turf"

# --------------------------------------------------------------------------- ball (unbranded, classic panels)
BALL_R = 0.11
bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
bmesh.ops.bevel(bm, geom=bm.verts[:], offset=100 / 3.0, offset_type="PERCENT", affect="VERTICES")
for f_ in bm.faces:
    f_.material_index = 1 if len(f_.verts) == 5 else 0
bmesh.ops.inset_individual(bm, faces=bm.faces[:], thickness=0.025, depth=-0.012)
me = bpy.data.meshes.new("ball")
bm.to_mesh(me)
bm.free()
me.materials.append(pbsdf("S06_ball_white", "#F1F1EC", rough=0.35, coat=0.5, coat_rough=0.15))
me.materials.append(pbsdf("S06_ball_dark", "#1C1E22", rough=0.35, coat=0.5, coat_rough=0.15))
for p in me.polygons:
    p.use_smooth = True
ball = bpy.data.objects.new("ball", me)
FX.objects.link(ball)
ss_ = ball.modifiers.new("Smooth", "SUBSURF")
ss_.levels = ss_.render_levels = 2
ball.modifiers.new("Round", "CAST").factor = 1.0
p = Vector((BALL_X, BALL_Y, G_HOOK_Z - 0.3))
v = Vector((0.0, 0.0, 0.0))
ang_ = Vector((0.0, 0.0, 0.0))
ball_mats, contacts, rolling, stopped = [], [], False, None
E = [0.34, 0.45, 0.4, 0.35]
SUB = 10
for f in FRAMES:
    if f > BALL_RELEASE and stopped is None:
        for k_ in range(SUB):
            dt = 1.0 / SUB
            if not rolling:
                v.z -= G * dt
            p += v * dt
            ground = T_TURF + BALL_R - (0.012 if not contacts else 0.0)  # the first hit presses into the dent
            if not rolling and p.z <= ground and v.z < 0:
                k = len(contacts)
                contacts.append(f - 1 + (k_ + 1) / SUB)
                p.z = ground
                if k == 0:
                    v = Vector((0.003, -0.022, -v.z * E[0]))
                else:
                    v = Vector((v.x * 0.9, v.y * 0.9, -v.z * E[min(k, len(E) - 1)]))
                if v.z < 0.012:
                    rolling = True
                    v.z = 0.0
                    p.z = T_TURF + BALL_R
            if rolling:
                v.x *= 0.87 ** dt
                v.y *= 0.87 ** dt
                if v.length < 0.002:
                    stopped = f
                    v = Vector()
            hv = Vector((v.x, v.y, 0.0))
            if hv.length:
                ang_ += Vector((-hv.y, hv.x, 0.0)) / BALL_R * dt
    ball_mats.append(Matrix.Translation(p) @ Euler((ang_.x, ang_.y, 0.0)).to_matrix().to_4x4() @ Matrix.Diagonal((BALL_R, BALL_R, BALL_R, 1.0)))
bake_matrix(ball, FRAMES, ball_mats)
key_visible_from(ball, BALL_RELEASE)
BALL_IMPACT = int(math.ceil(contacts[0]))
make_tear("ball", BALL_X, BALL_Y, 0.12, BALL_IMPACT, n_flaps=2, n_clumps=5, sink=0.006)
ball_rest = ball_mats[-1].to_translation()
assert -19.3 < ball_rest.y < BALL_Y + 0.1 and abs(ball_rest.x) < 2.0, f"ball rests at {ball_rest}"
assert stopped is not None and stopped < LIFT0 + 26, f"ball still rolling at {stopped}"
EVENTS.append(dict(frame=BALL_RELEASE, kind="ball_release"))
for k, c in enumerate(contacts):
    EVENTS.append(dict(frame=int(math.ceil(c)), kind="ball_impact_turf_tear" if k == 0 else "ball_bounce", exact=round(c, 2)))
EVENTS.append(dict(frame=int(math.ceil(contacts[-1])), kind="ball_roll", until=stopped))

# --------------------------------------------------------------------------- black-hole vortex in goal A's mouth


def vortex_material(name, glow=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    nb = NB(nt)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    s = nb.sep(tc.outputs["Object"])  # plane local: x ±1.5, y ±1.0
    at_t = nt.nodes.new("ShaderNodeAttribute")
    at_t.attribute_type, at_t.attribute_name = "OBJECT", "vt"
    at_a = nt.nodes.new("ShaderNodeAttribute")
    at_a.attribute_type, at_a.attribute_name = "OBJECT", "va"
    x, y = s[0], s[1]
    r = nb.m("SQRT", nb.m("ADD", nb.m("MULTIPLY", x, x), nb.m("MULTIPLY", y, y)))
    th = nb.m("ARCTAN2", y, x)
    ths = nb.m("ADD", nb.m("ADD", th, nb.m("DIVIDE", 2.4, nb.m("ADD", r, 0.22))), at_t.outputs["Fac"])
    rr = nb.m("POWER", r, 0.5)
    vec = nb.comb(nb.m("MULTIPLY", nb.m("COSINE", ths), rr), nb.m("MULTIPLY", nb.m("SINE", ths), rr),
                  nb.m("ADD", nb.m("MULTIPLY", at_t.outputs["Fac"], 0.08), nb.m("LOGARITHM", nb.m("ADD", r, 0.05), 2.718)))
    arms = nb.ss(0.48, 0.78, nb.noise(vec, 2.4, 6.0, 0.62))
    fine = nb.ss(0.5, 0.8, nb.noise(vec, 7.0, 4.0, 0.6))
    coremask = nb.ss(0.08, 0.95, r)
    col = nb.mix(nb.m("MULTIPLY", arms, coremask), (0.0004, 0.0005, 0.0012, 1.0), (0.004, 0.010, 0.035, 1.0))
    col = nb.mix(nb.m("MULTIPLY", nb.m("MULTIPLY", fine, coremask), 0.45), col, (0.012, 0.03, 0.10, 1.0))
    d_edge = nb.m("MINIMUM", nb.m("SUBTRACT", 1.5, nb.m("ABSOLUTE", x)), nb.m("SUBTRACT", 1.0, nb.m("ABSOLUTE", y)))
    rim = nb.m("MULTIPLY", nb.m("MULTIPLY", nb.m("EXPONENT", nb.m("DIVIDE", d_edge, -0.06)), glow), nb.m("ADD", 0.6, nb.m("MULTIPLY", arms, 0.8)))
    col = nb.mix(nb.m("MINIMUM", rim, 1.0), col, (0.18, 0.42, 1.0, 1.0))
    em = nt.nodes.new("ShaderNodeEmission")
    nb.L.new(col, em.inputs["Color"])
    nb.L.new(nb.m("ADD", 1.0, nb.m("MULTIPLY", rim, 3.0)), em.inputs["Strength"])
    alpha = nb.m("MULTIPLY", at_a.outputs["Fac"], nb.ss(0.0, 0.06, d_edge))
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nb.L.new(alpha, mx.inputs["Fac"])
    nb.L.new(tr.outputs[0], mx.inputs[1])
    nb.L.new(em.outputs[0], mx.inputs[2])
    nb.L.new(mx.outputs[0], out.inputs["Surface"])
    m.surface_render_method = "BLENDED"
    return m


def tunnel_material():
    m = bpy.data.materials.new("S06_vortex_tunnel")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    nb = NB(nt)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    at_t = nt.nodes.new("ShaderNodeAttribute")
    at_t.attribute_type, at_t.attribute_name = "OBJECT", "vt"
    vec = nb.comb(nb.sep(tc.outputs["Object"])[0], nb.m("ADD", nb.sep(tc.outputs["Object"])[1], at_t.outputs["Fac"]), nb.sep(tc.outputs["Object"])[2])
    col = nb.mix(nb.ss(0.55, 0.8, nb.noise(vec, 1.5, 4.0, 0.6)), (0.0, 0.0, 0.0, 1.0), (0.004, 0.008, 0.03, 1.0))
    em = nt.nodes.new("ShaderNodeEmission")
    nb.L.new(col, em.inputs["Color"])
    nb.L.new(em.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
    return m


VORTEX_LAYERS = []
gAm = GOAL_OBS["A"][2][-1]  # settled goal A
for k, (dy, speed, glow, scl) in enumerate(((0.10, 0.11, 1.0, 1.0), (0.32, 0.16, 0.6, 0.96), (0.6, 0.22, 0.35, 0.92))):
    bm = bmesh.new()
    vs = [bm.verts.new(v_) for v_ in ((-1.5, -1.0, 0), (1.5, -1.0, 0), (1.5, 1.0, 0), (-1.5, 1.0, 0))]
    bm.faces.new(vs)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=8, use_grid_fill=True)
    me = bpy.data.meshes.new(f"vortex_{k}")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(vortex_material(f"S06_vortex_{k}", glow))
    ob = bpy.data.objects.new(f"vortex_layer_{k}", me)
    FX.objects.link(ob)
    ob.matrix_world = gAm @ Matrix.Translation((0, 0.06 + dy, 1.0)) @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Diagonal((scl, scl, 1, 1))
    ob["vt"], ob["va"] = 0.0, 0.0
    vt = [0.0]
    for f in FRAMES[1:]:
        vt.append(vt[-1] + speed * (0.4 + 2.2 * ss((f - VORTEX0) / (F1 - VORTEX0))))
    fc_bake(ob, '["vt"]', FRAMES, vt)
    fc_bake(ob, '["va"]', FRAMES, [ss((f - VORTEX0 - 2 * k) / (VORTEX1 - VORTEX0)) for f in FRAMES])
    VORTEX_LAYERS.append(ob)
vl = bpy.data.lights.new("vortex_glow", "AREA")
vl.shape, vl.size, vl.size_y = "RECTANGLE", 3.0, 2.0
vl.color = (0.25, 0.48, 1.0)
vlo = bpy.data.objects.new("vortex_glow", vl)
vlo.matrix_world = gAm @ Matrix.Translation((0, 0.12, 1.0)) @ Matrix.Rotation(math.radians(-90), 4, "X")
FX.objects.link(vlo)
fc_bake(vl, "energy", FRAMES, [40.0 * ss((f - VORTEX0) / (VORTEX1 - VORTEX0)) for f in FRAMES])
bm = bmesh.new()  # the dark beyond: a tunnel box the camera enters
box(bm, -1.42, 1.42, 0.0, 3.6, 0.06, 1.96)
bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
tun = mesh_obj("vortex_tunnel", bm, [tunnel_material()], FX)
tun.matrix_world = gAm @ Matrix.Translation((0, 0.12, 0))
tun["vt"] = 0.0
fc_bake(tun, '["vt"]', FRAMES, [0.2 * (f - F0) for f in FRAMES])
key_visible_from(tun, TUNNEL_ON)
key_visible_from(GOAL_OBS["A"][1], F0, TUNNEL_ON)  # net out of the way once the camera is in the mouth
EVENTS += [dict(frame=VORTEX0, kind="vortex_forms", until=VORTEX1), dict(frame=LIFT0, kind="camera_lift_off"),
           dict(frame=ROLL_CAM0, kind="camera_roll_dive_whoosh", until=F1), dict(frame=1344, kind="into_darkness", until=F1)]

# --------------------------------------------------------------------------- light: midday sun + cloudy-sky HDRI
SUN_EL, SUN_AZ = 52.0, -60.0  # from +X / −Y, high: backlights the view along the pitch, lights the school facade
world = bpy.data.worlds.new("W_s06_noon_clouds")
world.use_nodes = True
nt = world.node_tree
nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputWorld")
tc = nt.nodes.new("ShaderNodeTexCoord")
mp = nt.nodes.new("ShaderNodeMapping")
envn = nt.nodes.new("ShaderNodeTexEnvironment")
envn.image = bpy.data.images.load(str(HDRI), check_existing=True)
nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
nt.links.new(mp.outputs["Vector"], envn.inputs["Vector"])
img = envn.image
W_, H_ = img.size
px = np.empty(W_ * H_ * 4, dtype=np.float32)
img.pixels.foreach_get(px)
lum = px.reshape(H_, W_, 4)[:, :, :3].sum(axis=2)
iy, ix = np.unravel_index(int(np.argmax(lum)), lum.shape)
hdr_az = math.degrees(math.pi - 2 * math.pi * ((ix + 0.5) / W_ - 0.5))
hdr_el = ((iy + 0.5) / H_ - 0.5) * 180.0
rot_z = math.radians(hdr_az - SUN_AZ)
mp.inputs["Rotation"].default_value = (0, 0, rot_z)
sky_med = float(np.median(lum[int(H_ * 0.55):, :])) / 3.0
del px, lum
print(f"HDRI sun az {hdr_az:.1f} el {hdr_el:.1f}; sky median {sky_med:.3f}; rotate {math.degrees(rot_z):.1f}")
K_SKY = 0.55 / max(sky_med, 1e-3)
cam_bg = nt.nodes.new("ShaderNodeBackground")
cam_bg.inputs["Strength"].default_value = K_SKY
nt.links.new(envn.outputs["Color"], cam_bg.inputs["Color"])
cap = nt.nodes.new("ShaderNodeVectorMath")
cap.operation = "MINIMUM"
cap.inputs[1].default_value = (sky_med * 4.0,) * 3
nt.links.new(envn.outputs["Color"], cap.inputs[0])
amb = nt.nodes.new("ShaderNodeBackground")
amb.inputs["Strength"].default_value = K_SKY * 0.9
nt.links.new(cap.outputs[0], amb.inputs["Color"])
lp = nt.nodes.new("ShaderNodeLightPath")
mx_ = nt.nodes.new("ShaderNodeMath")
mx_.operation = "MAXIMUM"
nt.links.new(lp.outputs["Is Camera Ray"], mx_.inputs[0])
nt.links.new(lp.outputs["Is Transmission Ray"], mx_.inputs[1])
mix = nt.nodes.new("ShaderNodeMixShader")
nt.links.new(mx_.outputs[0], mix.inputs["Fac"])
nt.links.new(amb.outputs[0], mix.inputs[1])
nt.links.new(cam_bg.outputs[0], mix.inputs[2])
nt.links.new(mix.outputs[0], out.inputs["Surface"])
if hasattr(world, "sun_threshold"):
    world.sun_threshold = 1.0e4
sc.world = world
sd = bpy.data.lights.new("SUN_s06", "SUN")
sd.energy, sd.use_temperature, sd.temperature, sd.angle = 5.2, True, 5600, math.radians(0.55)
if hasattr(sd, "use_shadow_jitter"):
    sd.use_shadow_jitter = True
sun = bpy.data.objects.new("SUN_s06", sd)
C.set_sun_direction(sun, SUN_EL, SUN_AZ)
ENV.objects.link(sun)

# --------------------------------------------------------------------------- camera: V entry (low hero) → roll passes under → glide → lift, roll, dive
rig, cam, focus = C.make_camera_rig("RIG_S06", lens=35.0, location=(0.9, CAM_Y0, 0.48), rotation=(math.radians(99), 0, math.pi), fstop=2.8)
cam.data.clip_start = 0.01
cam.data.clip_end = 6000.0
cam.data.dof.aperture_blades = 7


def dir_yp(yaw_deg, pitch_deg):
    """yaw 0 = −Y (along the pitch toward goal A), positive = to the right (−X); pitch positive = up."""
    yv, pv_ = math.radians(yaw_deg), math.radians(pitch_deg)
    return Vector((-math.sin(yv) * math.cos(pv_), -math.cos(yv) * math.cos(pv_), math.sin(pv_)))


def rig_euler(d: Vector):
    return Euler((math.atan2(math.hypot(d.x, d.y), -d.z), 0.0, math.atan2(-d.x, d.y)))


def hermite(p0, m0, p1, m1, t):
    h00, h10 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t
    h01, h11 = -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
    return p0 * h00 + m0 * h10 + p1 * h01 + m1 * h11


V_CENTER = gAm @ Vector((0, 0.16, 1.0))
P0 = Vector((0.9, CAM_Y0, 0.48))
PK = [  # (frame, position, velocity m/frame)
    (F0, P0, Vector()), (1126, P0, Vector()),
    (1150, Vector((0.9, CAM_Y0 + 0.05, 0.95)), Vector()),  # rises so the roll clears the lens
    (1160, Vector((0.9, CAM_Y0, 0.93)), Vector((0, -0.08, -0.01))),
    (1206, Vector((0.7, -13.6, 0.82)), Vector((0, -0.03, 0))),  # fast low glide toward goal A (6 m from it at impact)
    (LIFT0, Vector((0.6, -14.3, 0.8)), Vector((0, -0.01, 0))),
    (DIVE0, Vector((0.5, -15.3, 1.75)), Vector((0, -0.06, 0.0))),  # lift-off
    (F1, V_CENTER + Vector((0, -1.3, -0.06)), Vector((0, -0.32, -0.02))),  # into the dark beyond the vortex
]


def cam_pos(f):
    for (fa, pa, va), (fb, pb, vb) in zip(PK, PK[1:]):
        if fa <= f <= fb:
            n = fb - fa
            return hermite(pa, va * n, pb, vb * n, (f - fa) / n)
    return PK[-1][1].copy()


YK = [(F0, 0.0, 9.0), (1126, 0.0, 9.0), (1146, -2.0, -16.0), (1158, -2.0, -9.0), (1168, 0.0, 0.0), (1206, 0.0, -4.0), (LIFT0, 1.0, -3.0)]


def cam_dir(f):
    if f <= YK[-1][0]:
        for (fa, ya, pa), (fb, yb, pb) in zip(YK, YK[1:]):
            if fa <= f <= fb:
                u = ssr((f - fa) / (fb - fa))
                return dir_yp(ya + (yb - ya) * u, pa + (pb - pa) * u)
        return dir_yp(YK[0][1], YK[0][2])
    d_end = dir_yp(YK[-1][1], YK[-1][2])
    aim = (V_CENTER - cam_pos(f)).normalized()
    d = d_end.lerp(aim, ssr((f - LIFT0) / 14.0)).normalized()
    if f > F1 - 8:  # along the motion at the very end
        mv = (cam_pos(f + 0.5) - cam_pos(f - 0.5)).normalized()
        d = d.lerp(mv, ssr((f - (F1 - 8)) / 8)).normalized()
    return d


def cam_roll(f):
    return math.radians(360.0) * ssr((f - ROLL_CAM0) / (ROLL_CAM1 - ROLL_CAM0))  # right → left around the forward axis


CAM_P, CAM_E = {}, {}
prev = None
for f in FRAMES:
    e = rig_euler(cam_dir(f))
    e = Euler((e.x + math.radians(VF.pitch_offset(f, CUT) + 360.0), e.y, e.z))  # V: continuous with scene 5; level at 1118
    M = e.to_matrix() @ Matrix.Rotation(cam_roll(f), 3, "Z")
    e2 = M.to_euler("XYZ", prev) if prev is not None else M.to_euler("XYZ")
    CAM_P[f], CAM_E[f] = cam_pos(f), e2
    prev = e2
for f in range(F0, FLIP_END + 1):
    assert (CAM_P[f] - P0).length < 1e-5, "V entry: fixed position during the turn"  # mathutils is single precision
assert abs(VF.pitch_offset(FLIP_END, CUT) + 360.0) < 1e-6
for i in range(3):
    fc_bake(rig, "location", FRAMES, [CAM_P[f][i] for f in FRAMES], index=i)
    fc_bake(rig, "rotation_euler", FRAMES, [CAM_E[f][i] for f in FRAMES], index=i)


def lens_at(f):
    if f <= FLIP_END:
        return 35.0
    if f <= 1134:
        return 35.0 + (24.0 - 35.0) * ssr((f - FLIP_END) / (1134 - FLIP_END))
    if f <= 1188:
        return 24.0
    if f <= 1206:
        return 24.0 + 11.0 * ssr((f - 1188) / 18)
    if f <= LIFT0 + 4:
        return 35.0
    return 35.0 - 11.0 * ssr((f - LIFT0 - 4) / 18)


fc_bake(cam.data, "lens", FRAMES, [lens_at(f) for f in FRAMES])
assert lens_at(F0) == VF.LENS


def focus_dist(f):
    p = CAM_P[f]
    if f < 1166:
        cy, R = roll_axis(f)
        return max(1.0, abs(p.y - cy) * 0.97)
    if f < LIFT0:
        return max(2.0, (p - V_CENTER).length - 0.3)
    return max(0.4, (V_CENTER - p).length)


fd = [focus_dist(f) for f in FRAMES]
for i in range(3):
    fc_bake(focus, "location", FRAMES, [(CAM_P[f] + cam_dir(f) * d)[i] for f, d in zip(FRAMES, fd)], index=i)
exit_anchor = bpy.data.objects.new("EXIT_ANCHOR_X", None)
exit_anchor.location = CAM_P[F1]
exit_anchor.rotation_euler = CAM_E[F1]
FX.objects.link(exit_anchor)

for f in FRAMES:  # clearance: camera vs roll, ground, goal frames, ball
    p = CAM_P[f]
    assert p.z > 0.3, f"camera too low at {f}"
    if f < HINGE:
        cy, R = roll_axis(f)
        dd = math.hypot(p.y - cy, p.z - (T_TURF + R))
        assert dd > R + T_TURF + 0.25, f"roll too close to the lens at {f}: {dd:.2f}"
    for gname in ("A", "B"):
        q = GOAL_OBS[gname][2][f - F0].inverted() @ p
        inside_frame = -1.7 < q.x < 1.7 and -0.15 < q.y < 1.1 and -0.1 < q.z < 2.3
        in_mouth = abs(q.x) < 1.35 and 0.1 < q.z < 1.9
        assert not inside_frame or (gname == "A" and in_mouth and f >= 1336), f"camera hits goal {gname} at {f}: {q}"
    if f >= BALL_RELEASE:
        assert (ball_mats[f - F0].to_translation() - p).length > 0.6, f"ball too close to the lens at {f}"
PASS_F = next(f for f in FRAMES if f < HINGE and roll_axis(f)[0] >= CAM_Y0)
EVENTS += [dict(frame=F0, kind="vertical_flip_whoosh_tail", until=FLIP_END), dict(frame=F0, kind="covered_pitch_ambience", until=F1),
           dict(frame=PASS_F, kind="turf_roll_passes_under_lens"), dict(frame=SLAP, kind="turf_final_flop", hinge=HINGE)]

# --------------------------------------------------------------------------- render setup: motion blur (V turn), compositor glare
sc.render.use_motion_blur = True
for prop, val in (("motion_blur_steps", 1), ("motion_blur_position", "CENTER")):
    try:
        setattr(sc.eevee if hasattr(sc.eevee, prop) else sc.render, prop, val)
    except (AttributeError, TypeError):
        pass
VF.key_blur(sc, FRAMES, CUT)
sc.camera = cam
sc.view_settings.exposure = -0.2  # keep the bright sky through the roof from washing out (AgX, no clipping)
ngc = bpy.data.node_groups.new("S06_COMPOSITE", "CompositorNodeTree")
ngc.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
rl_ = ngc.nodes.new("CompositorNodeRLayers")
gl_ = ngc.nodes.new("CompositorNodeGlare")
for t_ in ("Bloom", "Fog Glow"):
    try:
        gl_.inputs["Type"].default_value = t_
        break
    except TypeError:
        pass
for k_, v_ in (("Threshold", 1.2), ("Strength", 0.25), ("Size", 0.5), ("Saturation", 1.0)):
    if k_ in gl_.inputs:
        gl_.inputs[k_].default_value = v_
gout = ngc.nodes.new("NodeGroupOutput")
ngc.links.new(rl_.outputs["Image"], gl_.inputs["Image"])
ngc.links.new(gl_.outputs[0], gout.inputs[0])
sc.compositing_node_group = ngc
sc.render.use_compositing = True
for im in bpy.data.images:  # colour pipeline: data maps Non-Color, colour images sRGB, HDRI linear
    print("IMAGE", im.name, im.colorspace_settings.name)

# --------------------------------------------------------------------------- cloth bake (nets) — CLI only
if not FAST:
    sc.frame_set(F0)
    with bpy.context.temp_override(scene=sc):
        bpy.ops.ptcache.bake_all(bake=True)
    print("CLOTH_BAKED")

EVENTS.sort(key=lambda e: e["frame"])
EVENTS_JSON.parent.mkdir(parents=True, exist_ok=True)
EVENTS_JSON.write_text(json.dumps(dict(
    scene=SCENE_ID, frames=[F0, F1], pitch=dict(field_m=[20, 40], turf_m=[TURF_W, TURF_L], goal_m=[3, 2]),
    roll=dict(push=PUSH0, start=ROLL0, decel=DEC0, hinge=HINGE, slap=SLAP, passes_lens=PASS_F, vmax_m_per_frame=round(VMAX, 3)),
    goals={g["name"]: dict(release=g["release"], impact=round(g["impact"], 2)) for g in (GOAL_A, GOAL_B)},
    ball=dict(release=BALL_RELEASE, contacts=[round(c, 2) for c in contacts], stopped=stopped, rest=[round(v_, 3) for v_ in ball_rest]),
    vortex=[VORTEX0, VORTEX1], camera=dict(flip_end=FLIP_END, lift=LIFT0, dive=DIVE0, roll=[ROLL_CAM0, ROLL_CAM1], tunnel=TUNNEL_ON),
    events=EVENTS), indent=1), encoding="utf-8")
print("EVENTS", len(EVENTS), "vmax", round(VMAX, 3), "pass", PASS_F, "goalA", round(GOAL_A["impact"], 1), "goalB", round(GOAL_B["impact"], 1),
      "ball", [round(c, 1) for c in contacts], "stop", stopped)
sc.frame_set(F0)
print("saved", C.save_scene(SCENE_ID))
