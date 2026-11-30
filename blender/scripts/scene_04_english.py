"""Scene 4 — "English class" (film frames 660–899, 8 s) → blender/scenes/s04_english.blend

    "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --python blender/scripts/scene_04_english.py [-- --fast]

A warm, sunny English classroom (docs/design-language.md → scene 4): whiteboard with "Welcome to English class!" and
a word list (the only text, CLAUDE.md exception 2026-11-28), alphabet cards, flag bunting, framed pictures of iconic
places, world map, globe, a red apple, a colourful bookcase. Books lie on the desks; a breeze through a window makes
the curtains billow and the pages riffle; then the books lift off one by one and spiral toward the camera; a hero
book stops in front of the lens, pages riffling; golden light bursts out of it and the camera enters it — the book
portal (B, common/book_portal.py, user decision 2026-11-30) hands over to scene 5.
--fast skips the probe bake.

Beats (absolute frames = .blend frames):
  660–666  ENTRY C: the lens-pass darkness, camera 35 mm, forward-and-down 0.01 m/frame (C.key_handoff)
  660–677  the darkness opens like a soft iris onto the room
  BEAT 1   660–744  calm, sunny room; only a slow camera glide; the board is readable
  BEAT 2   745–779  a window swings open, sheer curtains billow, dust swirls in the sunbeams, the desk books riffle
  BEAT 3   780–899  the books lift off one by one, open and riffling, and spiral toward the camera in a building
                    vortex; the hero book stops in front of the lens (macro, shallow DOF), pages riffling fast;
                    872–894 BOOK PORTAL: the pages glow from inside (872), the light bursts out (880: volumetric
                    rays, sparks), the camera pushes into the book (884) and passes through its page (895);
                    895–899 the golden portal tunnel; EXIT B — the tunnel continues in scene 5
Every book is real rigged geometry: hinged covers with page blocks, a Geometry-Nodes spine that follows both covers,
page sheets that flip on the spine axis with a Simple Deform bend (recycled invisibly at the stacks).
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
from common import page_wipe as PW  # noqa: E402  (page sheet helpers)

SCENE_ID = "s04_english"
SD = C.get_scene_def(SCENE_ID)
F0, F1 = SD["from"], SD["end"]  # 660, 899
FAST = "--fast" in sys.argv
KIT = C.KIT_DIR / "school_kit.blend"
TEX = C.ASSETS_DIR / "textures"
S04_TEX = TEX / "s04"  # tools/s04_textures.py (flags, posters, page atlas — no text)
MAP_TEX = TEX / "world_map_eq.png"  # tools/world_map.py (no text)
FONT_HAND = C.ASSETS_DIR / "fonts" / "caveat" / "Caveat-Bold.ttf"  # SIL OFL: static wght-700 instance of Caveat-wght.ttf (fontTools instancer)
FONT_PRINT = C.ASSETS_DIR / "fonts" / "Montserrat-Bold.ttf"  # SIL OFL
EVENTS_JSON = C.RENDERS_DIR / "_s04" / "events.json"
FRAMES = list(range(F0, F1 + 1))

RW, RD, RH = 9.0, 9.0, 3.2  # room: x 0…9 (windows at x = 0), y 0…9 (front wall + whiteboard at y = 9)

# beats
IRIS_END = 677
BEAT2 = 745  # the window swings open
BEAT3 = 780  # the first book lifts off
EXIT_START = F1 - 6  # 893: the B hand-off camera window (C.key_handoff, hold 6)
CUT = F1 + 1  # 900: scene 5's first frame; book-portal times are relative to it (BP)

# --------------------------------------------------------------------------- whiteboard text (CLAUDE.md exception)
BOARD_TITLE = "Welcome to English class!"
BOARD_WORDS = [("Hello", "Salom"), ("Book", "Kitob"), ("Friend", "Do\u2019st"), ("School", "Maktab")]
DASH = "\u2014"
ALPHABET = [chr(65 + i) + chr(97 + i) for i in range(26)]  # Aa … Zz
assert "".join(ALPHABET) == "AaBbCcDdEeFfGgHhIiJjKkLlMmNnOoPpQqRrSsTtUuVvWwXxYyZz"
assert BOARD_WORDS[2][1] == "Do’st" and "\u0027" not in "".join(w for p in BOARD_WORDS for w in p)

# --------------------------------------------------------------------------- scene + kit
C.reset_scene()
sc = C.setup_scene(SCENE_ID, samples=64)
sc.render.filepath = str(C.RENDERS_DIR / SCENE_ID / "####")

PIECES = ["wall_segment", "wall_window", "door_frame", "floor_area", "ceiling_panel", "skirting", "corner_post",
          "desk_double", "chair"]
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
books_coll = bpy.data.collections.new("BOOKS")
sc.collection.children.link(books_coll)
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


def realize_piece(piece, loc, rot_z, prefix):
    """Real (non-instanced) copies of a kit piece's objects, so one window can get an opening casement."""
    M_inst = Matrix.Translation(loc) @ Matrix.Rotation(math.radians(rot_z), 4, "Z")
    out = {}
    for ob in bpy.data.collections[f"PIECE_{piece}"].all_objects:
        cp = ob.copy()
        cp.name = f"{prefix}_{ob.name}"
        cp.parent = None
        cp.matrix_world = M_inst @ ob.matrix_world
        room.objects.link(cp)
        out[ob.name.split(".")[0]] = cp
    return out


# Kit wall: runs +X from its origin, interior face = local −Y side (see build_kit.py).
WIN3 = None
for y in (0, 3, 6):  # left: three windows, interior faces +X
    if y == 6:
        WIN3 = realize_piece("wall_window", Vector((0, y, 0)), 90, "WIN3")
    else:
        inst("wall_window", (0, y, 0), 90)
    inst("skirting", (0, y, 0), 90)
for y, piece in ((0, "wall_segment"), (3, "wall_segment"), (6, "door_frame")):  # right, interior faces −X
    inst(piece, (RW, y + 3, 0), -90)
    if piece == "wall_segment":
        inst("skirting", (RW, y + 3, 0), -90)
for x in (0, 3, 6):
    inst("wall_segment", (x, RD, 0), 0)  # front (whiteboard), interior faces −Y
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
            if isinstance(v, (int, float)):
                n.inputs[sock].default_value = v
            elif isinstance(v, tuple):
                n.inputs[sock].default_value = v
            else:
                self.L.new(v, n.inputs[sock])
        return n.outputs["Result"]

    def link(self, a, b):
        self.L.new(a, b)


# --------------------------------------------------------------------------- lighting: warm sunny morning, held highlights
C.apply_lighting_preset("day_interior")
SUN = next(o for o in bpy.data.collections["LIGHT_day_interior"].objects if o.type == "LIGHT" and o.data.type == "SUN")
SUN.data.energy = 24.0  # strong low sun; the view exposure (−0.75) keeps the highlights
SUN.data.temperature = 4700  # warm morning sun
SUN.data.angle = math.radians(1.2)
SUN.data.volume_factor = 1.0
C.set_sun_direction(SUN, 31.0, 168.0)  # low morning sun through the windows (from −X, slightly +Y)
bpy.context.view_layer.update()
SUN_DIR = (SUN.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()  # direction the sunlight travels
for n_ in sc.world.node_tree.nodes:
    if n_.type == "BACKGROUND" and n_.inputs["Color"].is_linked is False:
        n_.inputs["Strength"].default_value *= 0.5
for key, watts, emit, kelvin in (("downlight", 1.9, 4.0, 4300), ("ledstrip", 2.4, 3.0, 4300)):
    light = bpy.data.lights[f"KIT_{key}"]
    light.energy = watts
    light.temperature = kelvin
    light.volume_factor = 0.0
    em = next(n for n in bpy.data.materials[f"KIT_{key}_emit"].node_tree.nodes if n.type == "EMISSION")
    em.inputs["Color"].default_value = C.kelvin_rgba(kelvin)
    em.inputs["Strength"].default_value = emit
for ob in bpy.data.collections["LIGHT_day_interior"].all_objects:
    if ob.type == "LIGHT" and ob is not SUN:
        ob.data.energy *= 0.6
        ob.data.volume_factor = 0.0
for k_, yc in enumerate((1.5, 4.5, 7.5)):  # soft sky light through each window: airy fill, backlights the paper
    wl = bpy.data.lights.new(f"S04_window_sky_{k_}", "AREA")
    wl.shape, wl.size, wl.size_y = "RECTANGLE", 2.3, 1.9
    wl.energy, wl.use_temperature, wl.temperature = 130.0, True, 6800
    wl.shadow_maximum_resolution = 0.05
    wl.volume_factor = 0.0
    wo = bpy.data.objects.new(f"S04_window_sky_{k_}", wl)
    wo.location = (0.16, yc, 1.9)
    wo.rotation_euler = (0.0, math.radians(-90), 0.0)  # emits along its −Z → +X, into the room
    room.objects.link(wo)
EXPOSURE = BP.EXPOSURE
sc.view_settings.exposure = EXPOSURE
sc.view_settings.look = BP.LOOK  # AgX – Medium High Contrast (both B files, book_portal.py)

# volumetric light shafts (god rays): a thin room-sized haze, lit mostly by the sun
ee = sc.eevee
for prop, val in (("volumetric_tile_size", "4"), ("volumetric_samples", 96), ("volumetric_start", 0.05),
                  ("volumetric_end", 16.0), ("use_volumetric_shadows", True), ("volumetric_shadow_samples", 24),
                  ("volumetric_light_clamp", 0.0), ("volumetric_sample_distribution", 0.85)):
    try:
        setattr(ee, prop, val)
    except (AttributeError, TypeError):
        pass
haze_m = bpy.data.materials.new("S04_air_haze")
haze_m.node_tree.nodes.clear()
_hb = NB(haze_m.node_tree)
_geo = _hb.N.new("ShaderNodeNewGeometry")
_hs = _hb.N.new("ShaderNodeSeparateXYZ")
_hb.link(_geo.outputs["Position"], _hs.inputs[0])
_t = _hb.m("DIVIDE", _hs.outputs["X"], SUN_DIR.x)  # trace back along the sunlight to the window plane x = 0
_qy = _hb.m("SUBTRACT", _hs.outputs["Y"], _hb.m("MULTIPLY", _t, SUN_DIR.y))
_qz = _hb.m("SUBTRACT", _hs.outputs["Z"], _hb.m("MULTIPLY", _t, SUN_DIR.z))


def _soft_in(b, v, lo, hi, soft):
    """1 inside [lo, hi], soft ramps of width `soft` outside."""
    a1 = b.m("DIVIDE", b.m("SUBTRACT", v, lo - soft), soft)
    a2 = b.m("DIVIDE", b.m("SUBTRACT", hi + soft, v), soft)
    return b.m("MULTIPLY", b.m("MINIMUM", a1, 1.0, clamp=True), b.m("MINIMUM", a2, 1.0, clamp=True), clamp=True)


_fy = _hb.m("SUBTRACT", _qy, _hb.m("MULTIPLY", _hb.m("FLOOR", _hb.m("DIVIDE", _qy, 3.0)), 3.0))  # position within a 3 m module
_beam = _hb.m("MULTIPLY", _hb.m("MULTIPLY", _soft_in(_hb, _fy, 0.36, 2.64, 0.05), _soft_in(_hb, _qz, 0.96, 2.84, 0.05)),
              _soft_in(_hb, _qy, 0.3, 8.7, 0.05))
_hn = _hb.N.new("ShaderNodeTexNoise")  # drifting dust density
_hn.noise_dimensions = "4D"
_hn.inputs["Scale"].default_value = 1.3
_hn.inputs["Detail"].default_value = 3.0
_hb.link(_geo.outputs["Position"], _hn.inputs["Vector"])
_hn.name = "haze_noise"
_near_win = _hb.m("MINIMUM", _hb.m("DIVIDE", _hb.m("SUBTRACT", _hs.outputs["X"], 0.25), 1.4), 1.0, clamp=True)  # thin out the glow at the glass
_dens = _hb.m("ADD", 0.0006, _hb.m("MULTIPLY", _hb.m("MULTIPLY", _beam, _hb.m("ADD", 0.25, _hb.m("MULTIPLY", _near_win, 0.75))),
              _hb.m("MULTIPLY", 0.075, _hb.m("ADD", 0.15, _hb.m("MULTIPLY", _hn.outputs["Fac"], 1.2)))))
_pv = _hb.N.new("ShaderNodeVolumePrincipled")
_pv.inputs["Color"].default_value = (1.0, 0.96, 0.9, 1)
_pv.inputs["Anisotropy"].default_value = 0.5
_hb.link(_dens, _pv.inputs["Density"])
_vo = _hb.N.new("ShaderNodeOutputMaterial")
_hb.link(_pv.outputs[0], _vo.inputs["Volume"])
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1.0)
haze_me = bpy.data.meshes.new("S04_air_haze")
bm.to_mesh(haze_me)
bm.free()
haze_me.materials.append(haze_m)
haze = bpy.data.objects.new("S04_air_haze", haze_me)
haze.location = (RW / 2, RD / 2, RH / 2)
haze.scale = (RW - 0.02, RD - 0.02, RH - 0.02)
haze.visible_shadow = False
room.objects.link(haze)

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


M_oak = bpy.data.materials["KIT_wood_light"]
M_graphite = bpy.data.materials["KIT_frame_metal"]
M_teal = principled("S04_teal_paint", C.hex_rgba("#2F6E73"), rough=0.78)
M_teal_satin = principled("S04_teal_satin", C.hex_rgba("#2F6E73"), rough=0.42, Coat_Weight=0.2)
M_board = principled("S04_whiteboard", C.hex_rgba("#F2F3F1"), rough=0.16, Coat_Weight=0.5, Coat_Roughness=0.08)
M_alu = principled("S04_aluminium", C.hex_rgba("#C4C7CA"), metallic=1.0, rough=0.3)
M_brass = principled("S04_brass", C.hex_rgba("#B8924A"), metallic=1.0, rough=0.28)
M_dark = principled("S04_black_plastic", C.hex_rgba("#1A1B1D"), rough=0.4)
M_ink_blue = principled("S04_marker_blue", C.hex_rgba("#0E2160"), rough=0.32)  # dark blue
M_ink_black = principled("S04_marker_black", C.hex_rgba("#111316"), rough=0.32)
M_ink_red = principled("S04_marker_red", C.hex_rgba("#6E0D14"), rough=0.32)  # dark red
M_card = principled("S04_card_paper", C.hex_rgba("#F7F3EA"), rough=0.7)
M_string = principled("S04_bunting_string", C.hex_rgba("#E9E3D6"), rough=0.8)


def image_material(name, path, rough=0.6, double=True, interp="Linear"):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Roughness"].default_value = rough
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = img(path)
    t.interpolation = interp
    nt.links.new(t.outputs["Color"], p.inputs["Base Color"])
    m.use_backface_culling = not double
    return m


def map_material():
    m = image_material("S04_world_map", MAP_TEX, rough=0.55)
    nt = m.node_tree
    tex = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
    uvn = nt.nodes.new("ShaderNodeUVMap")
    mp = nt.nodes.new("ShaderNodeMapping")  # crop the poles: latitude −58° … 84°
    mp.inputs["Location"].default_value = (0.0, 32 / 180, 0.0)
    mp.inputs["Scale"].default_value = (1.0, 142 / 180, 1.0)
    nt.links.new(uvn.outputs[0], mp.inputs["Vector"])
    nt.links.new(mp.outputs[0], tex.inputs["Vector"])
    return m


def globe_material():
    """Equirectangular map from object coordinates (lon = atan2(y, x), lat = asin(z / r))."""
    m = bpy.data.materials.new("S04_globe")
    nt = m.node_tree
    b = NB(nt)
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Roughness"].default_value = 0.25
    p.inputs["Coat Weight"].default_value = 0.4
    tc = b.N.new("ShaderNodeTexCoord")
    sep = b.N.new("ShaderNodeSeparateXYZ")
    b.link(tc.outputs["Object"], sep.inputs[0])
    lon = b.m("ADD", b.m("DIVIDE", b.m("ARCTAN2", sep.outputs["Y"], sep.outputs["X"]), 2 * math.pi), 0.5)
    rr = b.N.new("ShaderNodeVectorMath")
    rr.operation = "LENGTH"
    b.link(tc.outputs["Object"], rr.inputs[0])
    lat = b.m("ADD", b.m("DIVIDE", b.m("ARCSINE", b.m("DIVIDE", sep.outputs["Z"], rr.outputs["Value"])), math.pi), 0.5)
    cv = b.N.new("ShaderNodeCombineXYZ")
    b.link(lon, cv.inputs[0])
    b.link(lat, cv.inputs[1])
    tex = b.N.new("ShaderNodeTexImage")
    tex.image = img(MAP_TEX)
    b.link(cv.outputs[0], tex.inputs["Vector"])
    b.link(tex.outputs["Color"], p.inputs["Base Color"])
    return m


ATLAS = img(S04_TEX / "page_atlas.png")  # 4 × 2 printed-page layouts


def atlas_color(b, u, v, seed_offset=0.0):
    """Colour of a printed page from the atlas: cell chosen per object (Object Info → Random)."""
    oi = b.N.new("ShaderNodeObjectInfo")
    cell = b.m("FLOOR", b.m("MULTIPLY", b.m("FRACT", b.m("ADD", oi.outputs["Random"], seed_offset)), 7.999))
    cx = b.m("SUBTRACT", cell, b.m("MULTIPLY", b.m("FLOOR", b.m("DIVIDE", cell, 4.0)), 4.0))
    cy = b.m("FLOOR", b.m("DIVIDE", cell, 4.0))
    au = b.m("DIVIDE", b.m("ADD", cx, b.m("MINIMUM", b.m("MAXIMUM", u, 0.0), 0.999)), 4.0)
    av = b.m("DIVIDE", b.m("ADD", b.m("SUBTRACT", 1.0, cy), b.m("MINIMUM", b.m("MAXIMUM", v, 0.0), 0.999)), 2.0)
    cv = b.N.new("ShaderNodeCombineXYZ")
    b.link(au, cv.inputs[0])
    b.link(b.m("SUBTRACT", av, 0.5), cv.inputs[1])
    t = b.N.new("ShaderNodeTexImage")
    t.image = ATLAS
    t.interpolation = "Cubic"
    b.link(cv.outputs[0], t.inputs["Vector"])
    return t.outputs["Color"]


def paper_material(name="S04_paper"):
    """Thin printed page: atlas print (unreadable dash text, pictures, maps), off-white; diffuse + translucency so it
    glows when backlit."""
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    b = NB(nt)
    uvn = b.N.new("ShaderNodeUVMap")
    sep = b.N.new("ShaderNodeSeparateXYZ")
    b.link(uvn.outputs[0], sep.inputs[0])
    col = atlas_color(b, sep.outputs["X"], sep.outputs["Y"])
    dif = b.N.new("ShaderNodeBsdfDiffuse")
    dif.inputs["Roughness"].default_value = 0.6
    b.link(col, dif.inputs["Color"])
    tr = b.N.new("ShaderNodeBsdfTranslucent")
    b.link(b.mix(0.55, col, (0.98, 0.93, 0.82, 1)), tr.inputs["Color"])  # print shows through softly
    ms = b.N.new("ShaderNodeMixShader")
    ms.inputs["Fac"].default_value = 0.42
    b.link(dif.outputs[0], ms.inputs[1])
    b.link(tr.outputs[0], ms.inputs[2])
    out = b.N.new("ShaderNodeOutputMaterial")
    b.link(ms.outputs[0], out.inputs["Surface"])
    m.use_backface_culling = False
    return m


M_paper = paper_material()


def block_material(name="S04_page_block"):
    """Page block: printed top page (atlas), fine page-edge stripes on the sides (many thin separate pages)."""
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    b = NB(nt)
    tc = b.N.new("ShaderNodeTexCoord")
    sepn = b.N.new("ShaderNodeSeparateXYZ")
    b.link(tc.outputs["Normal"], sepn.inputs[0])
    top = b.m("GREATER_THAN", sepn.outputs["Z"], 0.7)
    wave = b.N.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 420.0
    wave.inputs["Distortion"].default_value = 1.5
    wave.inputs["Detail"].default_value = 2.0
    b.link(tc.outputs["Object"], wave.inputs["Vector"])
    edge = b.mix(wave.outputs["Fac"], (0.80, 0.76, 0.68, 1), (0.93, 0.9, 0.83, 1))
    uvn = b.N.new("ShaderNodeUVMap")
    sep = b.N.new("ShaderNodeSeparateXYZ")
    b.link(uvn.outputs[0], sep.inputs[0])
    printed = atlas_color(b, sep.outputs["X"], sep.outputs["Y"], seed_offset=0.37)
    col = b.mix(top, edge, printed)
    dif = b.N.new("ShaderNodeBsdfDiffuse")
    b.link(col, dif.inputs["Color"])
    tr = b.N.new("ShaderNodeBsdfTranslucent")
    b.link(col, tr.inputs["Color"])
    ms = b.N.new("ShaderNodeMixShader")
    ms.inputs["Fac"].default_value = 0.12
    b.link(dif.outputs[0], ms.inputs[1])
    b.link(tr.outputs[0], ms.inputs[2])
    out = b.N.new("ShaderNodeOutputMaterial")
    b.link(ms.outputs[0], out.inputs["Surface"])
    return m


M_block = block_material()
GOLD = C.hex_rgba("#C9A043")


def frame_line(b, u, v, inset_u=0.09, inset_v=0.06, width=0.0065, double=False):
    """Rectangular tooled frame on a 0…1 cover UV (u = 0 at the spine): 1 on the line, 0 elsewhere."""
    hu, cu = (1 - inset_u - 0.05) / 2, (inset_u + 1 - 0.05) / 2
    hv = 0.5 - inset_v
    d = b.m("MAXIMUM", b.m("SUBTRACT", b.m("ABSOLUTE", b.m("SUBTRACT", u, cu)), hu),
            b.m("SUBTRACT", b.m("ABSOLUTE", b.m("SUBTRACT", v, 0.5)), hv))
    line = b.m("SUBTRACT", 1.0, b.m("DIVIDE", b.m("ABSOLUTE", d), width), clamp=True)
    if double:
        d2 = b.m("ADD", d, 0.022)
        l2 = b.m("SUBTRACT", 1.0, b.m("DIVIDE", b.m("ABSOLUTE", d2), width * 0.7), clamp=True)
        line = b.m("MAXIMUM", line, l2)
    return line


def cover_material(name, hex_color, leather=False, gold=False, double=False):
    """Hardcover board: book cloth (woven) or leather (grain), a debossed tooled frame (gold-filled on some)."""
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    b = NB(nt)
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    base = C.hex_rgba(hex_color)
    uvn = b.N.new("ShaderNodeUVMap")
    sep = b.N.new("ShaderNodeSeparateXYZ")
    b.link(uvn.outputs[0], sep.inputs[0])
    line = frame_line(b, sep.outputs["X"], sep.outputs["Y"], double=double)
    tc = b.N.new("ShaderNodeTexCoord")
    nz = b.N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 420.0 if leather else 1100.0
    nz.inputs["Detail"].default_value = 6.0 if leather else 2.0
    b.link(tc.outputs["Object"], nz.inputs["Vector"])
    blot = b.N.new("ShaderNodeTexNoise")  # soft tonal wear
    blot.inputs["Scale"].default_value = 18.0
    b.link(tc.outputs["Object"], blot.inputs["Vector"])
    shade = b.mix(b.m("MULTIPLY", blot.outputs["Fac"], 0.5), base, tuple(c * 0.78 for c in base[:3]) + (1,))
    col = b.mix(line, shade, GOLD) if gold else shade
    b.link(col, p.inputs["Base Color"])
    if gold:
        b.link(line, p.inputs["Metallic"])
        b.link(b.m("SUBTRACT", 0.62 if not leather else 0.45, b.m("MULTIPLY", line, 0.32)), p.inputs["Roughness"])
    else:
        p.inputs["Roughness"].default_value = 0.45 if leather else 0.66
    if leather:
        p.inputs["Coat Weight"].default_value = 0.18
        p.inputs["Coat Roughness"].default_value = 0.35
    else:
        p.inputs["Sheen Weight"].default_value = 0.35
        p.inputs["Sheen Roughness"].default_value = 0.4
    bg = b.N.new("ShaderNodeBump")  # grain / weave
    bg.inputs["Strength"].default_value = 0.22 if leather else 0.12
    bg.inputs["Distance"].default_value = 0.0004
    b.link(nz.outputs["Fac"], bg.inputs["Height"])
    bl = b.N.new("ShaderNodeBump")  # debossed frame
    bl.invert = True
    bl.inputs["Strength"].default_value = 0.7
    bl.inputs["Distance"].default_value = 0.0008
    b.link(line, bl.inputs["Height"])
    b.link(bg.outputs["Normal"], bl.inputs["Normal"])
    b.link(bl.outputs["Normal"], p.inputs["Normal"])
    return m


# (hex, leather, gold, double) — navy, burgundy, forest green, mustard + a few deep classics
COVERS = {
    "navy": ("#1C2B4F", False, True, False), "burgundy": ("#6B1C2A", True, True, True),
    "forest": ("#1F4A33", False, False, True), "mustard": ("#C38E2A", False, False, False),
    "oxblood": ("#4E1616", True, False, True), "navy_lea": ("#22305A", True, True, False),
    "green_lea": ("#2A5238", True, True, False), "ochre": ("#B07A24", True, False, False),
    "teal": ("#2F6E73", False, True, False), "brick": ("#8A3B24", False, False, True),
    "slate": ("#3B4756", False, False, False), "plum": ("#4D2A47", False, True, False),
}
M_cover = {k: cover_material(f"S04_cover_{k}", *v) for k, v in COVERS.items()}

# bright classroom books for the shelves (spines only)
SHELF_COLORS = ["#2F6E73", "#1F3A5F", "#8C2F39", "#D9A23B", "#2E5E3A", "#E07A5F", "#4A6FA5", "#E8DCC4",
                "#B5562E", "#6E4A8E", "#5FA8C7", "#F2C14E", "#7C8A3A", "#E39B32", "#3E7C8C", "#C0392B"]
M_shelfbook = {h: principled(f"S04_shelfbook_{h[1:]}", C.hex_rgba(h), rough=0.6, Sheen_Weight=0.25) for h in SHELF_COLORS}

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
    """Axis-aligned box; uv=(W, H) writes a 0…1 UV (u = |x| / W, v = y / H + 0.5)."""
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r["verts"]:
        v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0), (z0 + z1) / 2 + v.co.z * (z1 - z0)))
    faces = {f for v in r["verts"] for f in v.link_faces}
    for f in faces:
        f.material_index = mat
    if uv is not None:
        uvl = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
        for f in faces:
            for loop in f.loops:
                co = loop.vert.co
                loop[uvl].uv = (abs(co.x) / uv[0], co.y / uv[1] + 0.5)
    return bm


def quad_uv(bm, corners, mat=0):
    """One quad with UV (0,0) (1,0) (1,1) (0,1) in the given corner order."""
    vs = [bm.verts.new(c) for c in corners]
    f = bm.faces.new(vs)
    f.material_index = mat
    uvl = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    for loop, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uvl].uv = uv
    return f


def cyl(bm, r, z0, z1, c=(0, 0), seg=32, mat=0, r2=None):
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=z1 - z0)
    for v in res["verts"]:
        v.co += Vector((c[0], c[1], (z0 + z1) / 2))
    for f in {f for v in res["verts"] for f in v.link_faces}:
        f.material_index = mat
    return bm


OBSTACLES = []  # (name, (x0, x1, y0, y1, z0, z1)) for the flight clearance checks


def obstacle(name, x0, x1, y0, y1, z0, z1):
    OBSTACLES.append((name, (x0, x1, y0, y1, z0, z1)))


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


def ss(t):
    return C.smoothstep(t)


def ssr(t):
    return C.smootherstep(t)


def clamp01(t):
    return 0.0 if t < 0 else 1.0 if t > 1 else t


# --------------------------------------------------------------------------- wind (beats 2–3)


def wind(f):
    """0 in beat 1; a breeze through the opened window (beat 2), building into the vortex (beat 3)."""
    return 0.3 * ss((f - BEAT2 - 3) / 22) + 0.7 * ss((f - BEAT3 + 4) / 76)


# --------------------------------------------------------------------------- front wall: teal panel, whiteboard + text, alphabet
bm = bmesh.new()
box(bm, 2.25, 6.75, RD - 0.014, RD, 0.08, 2.40)
new_obj("teal_feature_panel", bm, [M_teal], bevel=0.003)
BX0, BX1, BZ0, BZ1 = 2.7, 6.3, 0.95, 2.15
BOARD_Y = RD - 0.036  # board face
bm = bmesh.new()
box(bm, BX0, BX1, BOARD_Y, RD - 0.014, BZ0, BZ1)
new_obj("whiteboard", bm, [M_board])
bm = bmesh.new()
for (x0, x1, z0, z1) in ((BX0 - 0.02, BX1 + 0.02, BZ1, BZ1 + 0.025), (BX0 - 0.02, BX1 + 0.02, BZ0 - 0.025, BZ0),
                         (BX0 - 0.02, BX0 + 0.005, BZ0, BZ1), (BX1 - 0.005, BX1 + 0.02, BZ0, BZ1)):
    box(bm, x0, x1, RD - 0.045, RD - 0.014, z0, z1)
box(bm, 3.1, 5.9, RD - 0.10, RD - 0.014, 0.895, 0.925)  # marker tray
box(bm, 3.1, 5.9, RD - 0.10, RD - 0.09, 0.925, 0.94)
new_obj("whiteboard_frame", bm, [M_alu], bevel=0.002)
bm = bmesh.new()
for i, (x, mat) in enumerate(((3.5, 0), (3.62, 1), (3.74, 2))):  # three unbranded markers in the tray (blue, black, red)
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.009, radius2=0.009, depth=0.13)
    for v in res["verts"]:
        v.co = Matrix.Rotation(math.radians(90), 3, "Y") @ v.co + Vector((x, RD - 0.055, 0.935))
    for f in {f for v in res["verts"] for f in v.link_faces}:
        f.material_index = mat
new_obj("markers", bm, [M_ink_blue, M_dark, M_ink_red], smooth=True)
bm = bmesh.new()
for (x, z, mat) in ((2.86, 2.02, 0), (6.14, 2.02, 1), (6.14, 1.08, 0)):  # round board magnets
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.016, radius2=0.016, depth=0.01)
    for v in res["verts"]:
        v.co = Matrix.Rotation(math.radians(90), 3, "X") @ v.co + Vector((x, RD - 0.041, z))
    for f in {f for v in res["verts"] for f in v.link_faces}:
        f.material_index = mat
new_obj("magnets", bm, [M_teal_satin, principled("S04_magnet_amber", C.hex_rgba("#E3A33B"), rough=0.35)], smooth=True)

FONT_H = bpy.data.fonts.load(str(FONT_HAND), check_existing=True)
FONT_P = bpy.data.fonts.load(str(FONT_PRINT), check_existing=True)


def text_obj(name, body, font, size, loc, mats, align="LEFT", char_mat=None, y_face=None, rot_z=0.0):
    """Flat text on a wall facing −Y (readable from the room). char_mat(i, ch) → material index per character."""
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.font = font
    cu.size = size
    cu.align_x = align
    cu.fill_mode = "BOTH"
    cu.resolution_u = 6
    for m in mats:
        cu.materials.append(m)
    if char_mat is not None:
        for i, ch in enumerate(body):
            cu.body_format[i].material_index = char_mat(i, ch)
    ob = bpy.data.objects.new(name, cu)
    ob.location = loc
    ob.rotation_euler = (math.radians(90), 0, rot_z)
    room.objects.link(ob)
    return ob


INK_Y = BOARD_Y - 0.0006
TEXT_OBJS = []
TEXT_OBJS.append(text_obj("board_title", BOARD_TITLE, FONT_H, 0.285, (4.5, INK_Y, 1.875), [M_ink_blue], align="CENTER"))
bm = bmesh.new()  # a hand-drawn underline under the title (slightly wavy marker stroke)
pts = [Vector((3.05 + 2.9 * t, INK_Y, 1.825 + 0.007 * math.sin(t * 7.0) - 0.01 * t)) for t in [i / 40 for i in range(41)]]
for a, b_ in zip(pts[:-1], pts[1:]):
    quad_uv(bm, [a + Vector((0, 0, -0.0065)), b_ + Vector((0, 0, -0.0065)), b_ + Vector((0, 0, 0.0065)), a + Vector((0, 0, 0.0065))])
for f in bm.faces:
    f.normal_update()
    if f.normal.y > 0:
        f.normal_flip()
new_obj("board_title_underline", bm, [M_ink_blue])
for k, (en, uz) in enumerate(BOARD_WORDS):
    line = f"{en} {DASH} {uz}"
    split = len(en) + 3  # "Hello — " in black, "Salom" in red
    TEXT_OBJS.append(text_obj(f"board_word_{k}", line, FONT_H, 0.205, (3.0, INK_Y, 1.585 - k * 0.182), [M_ink_black, M_ink_red],
                              char_mat=lambda i, ch, s=split: 0 if i < s else 1))
# alphabet cards above the board (26 cards across the teal panel)
CARD_W, CARD_H, CARD_GAP = 0.292, 0.30, 0.027  # 26 cards across the whole front wall (x 0.40 … 8.70)
CARD_Z0 = 2.47
CARD_COLS = [C.hex_rgba(h) for h in ("#123F44", "#7A1F12", "#6B4708", "#0F2246", "#1C4A28", "#5A1220")]
M_card_ink = [principled(f"S04_card_ink_{i}", c, rough=0.5) for i, c in enumerate(CARD_COLS)]
bm = bmesh.new()
x = 0.40
CARD_X = []
for i in range(26):
    box(bm, x, x + CARD_W, RD - 0.018, RD - 0.014, CARD_Z0, CARD_Z0 + CARD_H, mat=0)
    box(bm, x, x + CARD_W, RD - 0.0185, RD - 0.0179, CARD_Z0 + CARD_H - 0.03, CARD_Z0 + CARD_H, mat=1 + i % len(CARD_COLS))
    CARD_X.append(x + CARD_W / 2)
    x += CARD_W + CARD_GAP
new_obj("alphabet_cards", bm, [M_card] + M_card_ink)
for i, (cx, pair) in enumerate(zip(CARD_X, ALPHABET)):
    TEXT_OBJS.append(text_obj(f"alphabet_{pair}", pair, FONT_P, 0.175, (cx, RD - 0.0192, CARD_Z0 + 0.06), [M_card_ink[i % len(CARD_COLS)]],
                              align="CENTER"))

# world map (no text) in an oak frame, teal cabinet below
MAP_X0, MAP_X1, MAP_Z0, MAP_Z1 = 7.02, 8.68, 1.10, 1.75
bm = bmesh.new()
f = quad_uv(bm, [(MAP_X0, RD - 0.022, MAP_Z0), (MAP_X1, RD - 0.022, MAP_Z0), (MAP_X1, RD - 0.022, MAP_Z1), (MAP_X0, RD - 0.022, MAP_Z1)])
f.normal_update()
if f.normal.y > 0:
    f.normal_flip()
new_obj("world_map", bm, [map_material()])
bm = bmesh.new()
for (x0, x1, z0, z1) in ((MAP_X0 - 0.03, MAP_X1 + 0.03, MAP_Z1, MAP_Z1 + 0.03), (MAP_X0 - 0.03, MAP_X1 + 0.03, MAP_Z0 - 0.03, MAP_Z0),
                         (MAP_X0 - 0.03, MAP_X0, MAP_Z0, MAP_Z1), (MAP_X1, MAP_X1 + 0.03, MAP_Z0, MAP_Z1)):
    box(bm, x0, x1, RD - 0.03, RD - 0.004, z0, z1)
new_obj("world_map_frame", bm, [M_oak], bevel=0.003)

# --------------------------------------------------------------------------- shelves (no text on any spine)
rnd = random.Random(404)


def standing_books(name, x0, x1, y_back, y_dir, z, hmax, spine_axis="X", fill=0.86):
    """A row of standing books (unbranded, colourful spines). spine_axis = the row direction."""
    bm = bmesh.new()
    mats = [M_shelfbook[h] for h in SHELF_COLORS]
    t = x0 + 0.01
    while t < x1 - 0.03:
        th = rnd.uniform(0.016, 0.042)
        if t + th > x1 - 0.01:
            break
        hgt = rnd.uniform(0.62, 0.95) * hmax
        dep = rnd.uniform(0.14, 0.21)
        if rnd.random() < 1 - fill:
            t += rnd.uniform(0.05, 0.12)
            continue
        ya, yb = sorted((y_back, y_back + y_dir * dep))
        mi = rnd.randrange(len(mats))
        if spine_axis == "X":
            box(bm, t, t + th, ya, yb, z, z + hgt, mat=mi)
        else:
            box(bm, ya, yb, t, t + th, z, z + hgt, mat=mi)
        t += th + rnd.uniform(0.0, 0.004)
    return new_obj(name, bm, mats, bevel=0.0025)


BC_X0, BC_X1, BC_D, BC_H = 0.35, 2.15, 0.34, 2.12
bm = bmesh.new()
for x0, x1 in ((BC_X0, BC_X0 + 0.022), (BC_X1 - 0.022, BC_X1), ((BC_X0 + BC_X1) / 2 - 0.011, (BC_X0 + BC_X1) / 2 + 0.011)):
    box(bm, x0, x1, RD - BC_D, RD - 0.012, 0.0, BC_H)
SHELF_Z = (0.06, 0.46, 0.86, 1.26, 1.66)
for z in SHELF_Z + (BC_H - 0.024,):
    box(bm, BC_X0, BC_X1, RD - BC_D, RD - 0.012, z, z + 0.024)
new_obj("bookcase", bm, [M_oak], bevel=0.003)
bm = bmesh.new()
box(bm, BC_X0 + 0.02, BC_X1 - 0.02, RD - 0.03, RD - 0.012, 0.06, BC_H - 0.024)
new_obj("bookcase_back", bm, [M_teal], bevel=0)
for i, z in enumerate(SHELF_Z):
    half = (BC_X0 + BC_X1) / 2
    standing_books(f"bookcase_row{i}a", BC_X0 + 0.022, half - 0.011, RD - 0.035, -1, z + 0.024, 0.34)
    standing_books(f"bookcase_row{i}b", half + 0.011, BC_X1 - 0.022, RD - 0.035, -1, z + 0.024, 0.34)
obstacle("bookcase", BC_X0, BC_X1, RD - BC_D, RD, 0.0, BC_H)

WS_D, WS_H, WS_Y0, WS_Y1 = 0.36, 0.78, 0.30, 8.70  # low open shelf under the windows
bm = bmesh.new()
box(bm, 0.0, WS_D, WS_Y0, WS_Y1, WS_H - 0.03, WS_H)
box(bm, 0.0, WS_D, WS_Y0, WS_Y1, 0.0, 0.07)
box(bm, 0.0, WS_D, WS_Y0, WS_Y1, 0.38, 0.405)
n_cub = 12
for k in range(n_cub + 1):
    y = WS_Y0 + (WS_Y1 - WS_Y0) * k / n_cub
    box(bm, 0.0, WS_D, y - 0.011, y + 0.011, 0.07, WS_H - 0.03)
new_obj("window_shelf", bm, [M_oak], bevel=0.003)
for k in range(n_cub):
    ya = WS_Y0 + (WS_Y1 - WS_Y0) * k / n_cub + 0.011
    yb = WS_Y0 + (WS_Y1 - WS_Y0) * (k + 1) / n_cub - 0.011
    for z, hm in ((0.07, 0.30), (0.405, 0.33)):
        if rnd.random() < 0.85:
            standing_books(f"winshelf_{k}_{z}", ya, yb, 0.03, +1, z, hm, spine_axis="Y", fill=0.78)
obstacle("window_shelf", 0.0, WS_D, WS_Y0, WS_Y1, 0.0, WS_H)

CB_X0, CB_X1, CB_D, CB_H = 6.95, 8.65, 0.42, 0.85  # low cabinet under the map
bm = bmesh.new()
box(bm, CB_X0, CB_X1, RD - CB_D, RD - 0.01, 0.06, CB_H - 0.025)
new_obj("cabinet_body", bm, [M_teal_satin], bevel=0.004)
bm = bmesh.new()
box(bm, CB_X0 - 0.01, CB_X1 + 0.01, RD - CB_D - 0.01, RD - 0.005, CB_H - 0.025, CB_H)
new_obj("cabinet_top", bm, [M_oak], bevel=0.003)
bm = bmesh.new()
for k in range(3):
    xm = CB_X0 + (CB_X1 - CB_X0) * (k + 0.5) / 3
    box(bm, xm - 0.06, xm + 0.06, RD - CB_D - 0.03, RD - CB_D - 0.012, CB_H - 0.12, CB_H - 0.105)
    box(bm, xm - 0.002, xm + 0.002, RD - CB_D - 0.004, RD - CB_D, 0.08, CB_H - 0.04)
new_obj("cabinet_pulls", bm, [M_graphite], bevel=0.002)
obstacle("cabinet", CB_X0 - 0.01, CB_X1 + 0.01, RD - CB_D - 0.03, RD, 0.0, CB_H)
bm = bmesh.new()  # a few books lying on the cabinet
zz = CB_H
for (w, d, t, mi) in ((0.26, 0.19, 0.03, 3), (0.24, 0.17, 0.026, 9), (0.21, 0.15, 0.022, 5)):
    box(bm, 8.25 - w / 2, 8.25 + w / 2, RD - 0.24 - d / 2, RD - 0.24 + d / 2, zz, zz + t, mat=mi)
    zz += t
new_obj("cabinet_book_stack", bm, [M_shelfbook[h] for h in SHELF_COLORS], bevel=0.0025)

# --------------------------------------------------------------------------- teacher's desk: globe, book stack, red apple
TD_C, TD_W, TD_D, TD_H = Vector((4.5, 7.75, 0.0)), 1.6, 0.75, 0.76
bm = bmesh.new()
box(bm, TD_C.x - TD_W / 2, TD_C.x + TD_W / 2, TD_C.y - TD_D / 2, TD_C.y + TD_D / 2, TD_H - 0.03, TD_H)
new_obj("teacher_desk_top", bm, [M_oak], bevel=0.004)
bm = bmesh.new()
for sx in (-1, 1):
    for sy in (-1, 1):
        box(bm, TD_C.x + sx * (TD_W / 2 - 0.06) - 0.02, TD_C.x + sx * (TD_W / 2 - 0.06) + 0.02,
            TD_C.y + sy * (TD_D / 2 - 0.06) - 0.02, TD_C.y + sy * (TD_D / 2 - 0.06) + 0.02, 0.0, TD_H - 0.03)
new_obj("teacher_desk_legs", bm, [M_graphite], bevel=0.006)
bm = bmesh.new()
box(bm, TD_C.x - TD_W / 2 + 0.04, TD_C.x + TD_W / 2 - 0.04, TD_C.y - TD_D / 2 + 0.03, TD_C.y - TD_D / 2 + 0.05, 0.22, TD_H - 0.03)
new_obj("teacher_desk_panel", bm, [M_teal_satin], bevel=0.003)
obstacle("teacher_desk", TD_C.x - TD_W / 2, TD_C.x + TD_W / 2, TD_C.y - TD_D / 2, TD_C.y + TD_D / 2, 0.0, TD_H)
GLOBE_C = Vector((5.12, 7.9, TD_H))
bm = bmesh.new()
cyl(bm, 0.075, 0.0, 0.016, seg=40)
cyl(bm, 0.012, 0.016, 0.07, seg=16)
new_obj("globe_base", bm, [M_brass], smooth=True, bevel=0.002).location = GLOBE_C
globe_axis = bpy.data.objects.new("globe_axis", None)
globe_axis.location = GLOBE_C + Vector((0, 0, 0.23))
globe_axis.rotation_euler = (math.radians(23.4), 0.0, math.radians(-30))
room.objects.link(globe_axis)
bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=0.15)
gl = new_obj("globe", bm, [globe_material()], parent=globe_axis, smooth=True)
gl.rotation_euler = (0, 0, math.radians(40))
bm = bmesh.new()
bmesh.ops.create_circle(bm, segments=48, radius=0.163)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x < -0.001], context="VERTS")
for v in bm.verts:
    v.co = Vector((v.co.x, 0.0, v.co.y))
ob_ring = new_obj("globe_meridian", bm, [M_brass], parent=globe_axis)
ob_ring.modifiers.new("skin", "SKIN")
for v in ob_ring.data.skin_vertices[0].data:
    v.radius = (0.006, 0.006)
ob_ring.modifiers.new("sub", "SUBSURF").levels = 1
for poly in ob_ring.data.polygons:
    poly.use_smooth = True
obstacle("globe", GLOBE_C.x - 0.17, GLOBE_C.x + 0.17, GLOBE_C.y - 0.17, GLOBE_C.y + 0.17, TD_H, TD_H + 0.42)
bm = bmesh.new()
zz = TD_H
for (w, d, t, mi) in ((0.24, 0.17, 0.032, 2), (0.22, 0.16, 0.028, 0), (0.2, 0.15, 0.024, 3)):
    box(bm, 3.98 - w / 2, 3.98 + w / 2, 7.95 - d / 2, 7.95 + d / 2, zz, zz + t, mat=mi)
    zz += t
new_obj("desk_book_stack", bm, [M_cover[k] for k in ("navy", "burgundy", "forest", "mustard")], bevel=0.0025)
obstacle("book_stack", 3.85, 4.11, 7.86, 8.04, TD_H, zz)


def apple(loc):
    """A red apple: lobed sphere with dimples at stem and calyx, short stem, one leaf."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=0.041)
    for v in bm.verts:
        x, y, z = v.co
        rho = math.hypot(x, y)
        a = math.atan2(y, x)
        s = 1.0 + 0.025 * math.cos(5 * a) * max(0.0, -z / 0.041)  # five lobes toward the calyx
        x, y = x * s, y * s
        z *= 0.9
        z -= 0.011 * math.exp(-(rho / 0.013) ** 2) * (1 if z > 0 else -1)  # dimples
        z += 0.004 * (rho / 0.041) ** 2
        v.co = Vector((x * (1.02 - 0.08 * max(0.0, -z) / 0.04), y * (1.02 - 0.08 * max(0.0, -z) / 0.04), z))
    zmin = min(v.co.z for v in bm.verts)
    for v in bm.verts:
        v.co.z -= zmin
    m = bpy.data.materials.new("S04_apple")
    nt = m.node_tree
    b = NB(nt)
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc = b.N.new("ShaderNodeTexCoord")
    mp = b.N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (60.0, 60.0, 6.0)
    b.link(tc.outputs["Object"], mp.inputs["Vector"])
    nz = b.N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.0
    nz.inputs["Detail"].default_value = 4.0
    b.link(mp.outputs[0], nz.inputs["Vector"])
    sep = b.N.new("ShaderNodeSeparateXYZ")
    b.link(tc.outputs["Object"], sep.inputs[0])
    streak = b.mix(nz.outputs["Fac"], C.hex_rgba("#8E0F17"), C.hex_rgba("#C4302A"))
    top = b.m("SUBTRACT", b.m("DIVIDE", sep.outputs["Z"], 0.075), 0.62, clamp=True)
    col = b.mix(b.m("MULTIPLY", top, 1.6), streak, C.hex_rgba("#C9A23A"))
    b.link(col, p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.32
    p.inputs["Coat Weight"].default_value = 0.35
    p.inputs["Coat Roughness"].default_value = 0.2
    ob = new_obj("apple", bm, [m], smooth=True)
    ob.location = loc
    ztop = max(v.co.z for v in ob.data.vertices)
    bm = bmesh.new()
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.0028, radius2=0.0018, depth=0.024)
    for v in res["verts"]:
        v.co = Matrix.Rotation(math.radians(12), 3, "X") @ (v.co + Vector((0, 0, 0.012))) + Vector((0, 0, ztop - 0.012))
    new_obj("apple_stem", bm, [principled("S04_apple_stem", C.hex_rgba("#4A3420"), rough=0.7)], parent=ob, smooth=True)
    bm = bmesh.new()
    vs = []
    for i in range(13):
        t = i / 12
        w = 0.011 * math.sin(math.pi * t)
        vs.append((t * 0.04, w))
    top_l = [bm.verts.new((x_, w_, 0.006 * x_ / 0.04)) for x_, w_ in vs]
    bot_l = [bm.verts.new((x_, -w_, 0.006 * x_ / 0.04)) for x_, w_ in vs]
    for i in range(12):
        quad = [top_l[i], top_l[i + 1], bot_l[i + 1], bot_l[i]]
        if len({v.index for v in quad}) == 4 and (quad[0] is not quad[3]):
            try:
                bm.faces.new(quad)
            except ValueError:
                pass
    lf = new_obj("apple_leaf", bm, [principled("S04_apple_leaf", C.hex_rgba("#4C7A2C"), rough=0.5)], parent=ob, smooth=True)
    lf.location = (0.002, 0.0, ztop + 0.006)
    lf.rotation_euler = (math.radians(-15), math.radians(-20), math.radians(35))
    return ob, ztop


APPLE_C = Vector((4.82, 7.56, TD_H))
_apple, _ah = apple(APPLE_C)
obstacle("apple", APPLE_C.x - 0.06, APPLE_C.x + 0.06, APPLE_C.y - 0.06, APPLE_C.y + 0.06, TD_H, TD_H + 0.12)

# --------------------------------------------------------------------------- framed pictures above the map (no text)
M_frame_black = principled("S04_frame_black", C.hex_rgba("#22201E"), rough=0.45)
for k, (name, cx) in enumerate((("bigben", 7.29), ("bus", 7.85), ("liberty", 8.41))):
    w, h = 0.36, 0.5
    z0 = 1.86
    bm = bmesh.new()
    f = quad_uv(bm, [(cx - w / 2 + 0.03, RD - 0.021, z0 + 0.03), (cx + w / 2 - 0.03, RD - 0.021, z0 + 0.03),
                     (cx + w / 2 - 0.03, RD - 0.021, z0 + h - 0.03), (cx - w / 2 + 0.03, RD - 0.021, z0 + h - 0.03)])
    f.normal_update()
    if f.normal.y > 0:
        f.normal_flip()
    new_obj(f"poster_{name}", bm, [image_material(f"S04_poster_{name}", S04_TEX / f"poster_{name}.png", rough=0.4)])
    bm = bmesh.new()
    for (x0, x1, za, zb) in ((cx - w / 2, cx + w / 2, z0 + h - 0.03, z0 + h), (cx - w / 2, cx + w / 2, z0, z0 + 0.03),
                             (cx - w / 2, cx - w / 2 + 0.03, z0 + 0.03, z0 + h - 0.03), (cx + w / 2 - 0.03, cx + w / 2, z0 + 0.03, z0 + h - 0.03)):
        box(bm, x0, x1, RD - 0.03, RD - 0.004, za, zb)
    new_obj(f"poster_frame_{name}", bm, [M_frame_black], bevel=0.002)

# --------------------------------------------------------------------------- flag bunting (UK, USA, Canada, Australia)
M_flags = [image_material(f"S04_flag_{n}", S04_TEX / f"flag_{n}.png", rough=0.75) for n in ("uk", "us", "ca", "au")]
FLAGS = []  # (hinge empty, phase, segment weight)


def bunting(name, a: Vector, b_: Vector, sag, spacing=0.235, pw=0.17, ph=0.22, k0=0):
    """A string hung between a and b with a natural (parabolic) sag; triangular fabric pennants hang from it, each
    following the string's slope; they sway and flutter in the wind (keyed later)."""
    def at(t):
        return a.lerp(b_, t) - Vector((0, 0, sag * 4 * t * (1 - t)))

    pts = [at(i / 48) for i in range(49)]
    cu = bpy.data.curves.new(f"{name}_string", "CURVE")
    cu.dimensions = "3D"
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for pt, p in zip(sp.points, pts):
        pt.co = (p.x, p.y, p.z, 1)
    cu.bevel_depth = 0.0016
    cu.materials.append(M_string)
    room.objects.link(bpy.data.objects.new(f"{name}_string", cu))
    n = int((b_ - a).length / spacing)
    up = Vector((0, 0, 1))
    for i in range(n):
        t = (i + 0.5) / n
        p = at(t)
        d = (at(t + 0.01) - at(t - 0.01)).normalized()  # string tangent (with its slope)
        z = (up - d * up.dot(d)).normalized()
        y = z.cross(d)
        base_q = Matrix((d, y, z)).transposed().to_quaternion()
        hg = bpy.data.objects.new(f"{name}_pennant{i:02d}_hinge", None)
        hg.empty_display_size = 0.02
        hg.location = p
        hg.rotation_mode = "QUATERNION"
        hg.rotation_quaternion = base_q
        room.objects.link(hg)
        bm = bmesh.new()
        uvl = bm.loops.layers.uv.new("UVMap")
        rows, cols = 7, 6
        grid = []
        for j in range(rows + 1):
            zz = -ph * j / rows
            half = pw / 2 * (1 - j / rows)
            grid.append([bm.verts.new((-half + 2 * half * c / cols, 0.0, zz)) for c in range(cols + 1)] if j < rows
                        else [bm.verts.new((0.0, 0.0, -ph))])
        for j in range(rows):
            for c in range(cols):
                if j + 1 < rows:
                    vs = [grid[j][c], grid[j][c + 1], grid[j + 1][c + 1], grid[j + 1][c]]
                else:
                    vs = [grid[j][c], grid[j][c + 1], grid[j + 1][0]]
                f = bm.faces.new(vs)
                for loop in f.loops:
                    co = loop.vert.co
                    loop[uvl].uv = (0.5 + co.x / pw, 1.0 + co.z / ph)
        for v in bm.verts:  # soft fabric wave
            v.co.y += 0.007 * math.sin(v.co.x / pw * 2 * math.pi + i) * (-v.co.z / ph) + 0.004 * (-v.co.z / ph) ** 2
        new_obj(f"{name}_pennant{i:02d}", bm, [M_flags[(k0 + i) % 4]], parent=hg, smooth=True)
        FLAGS.append((hg, base_q, random.Random(i * 7 + k0).uniform(0, 2 * math.pi)))


# three swags across the room in front of the board wall, from ceiling hooks (y 8.15, just under the ceiling)
BUNT_Y, BUNT_Z = 8.15, 3.15
for k_, (x0_, x1_) in enumerate(((0.15, 3.05), (3.05, 5.95), (5.95, 8.85))):
    bunting(f"bunting_{k_}", Vector((x0_, BUNT_Y, BUNT_Z)), Vector((x1_, BUNT_Y, BUNT_Z)), 0.2, k0=k_ * 3)
obstacle("bunting", 0.0, RW, BUNT_Y - 0.12, BUNT_Y + 0.12, BUNT_Z - 0.2 - 0.26, RH)

# --------------------------------------------------------------------------- student desks + chairs (kit)
DESK_X, DESK_Y = (2.4, 4.5, 6.6), (3.3, 4.8, 6.3)
DESK_TOP = 0.76
for x in DESK_X:
    for y in DESK_Y:
        inst("desk_double", (x, y, 0))
        for dx in (-0.33, 0.33):
            inst("chair", (x + dx, y - 0.45, 0), 180)
        obstacle(f"desk_{x}_{y}", x - 0.66, x + 0.66, y - 0.28, y + 0.28, 0.0, DESK_TOP)
        obstacle(f"chairs_{x}_{y}", x - 0.6, x + 0.6, y - 0.68, y - 0.22, 0.0, 0.86)
obstacle("curtains_casement", 0.0, 0.9, 0.0, RD, 0.8, RH)
obstacle("cards_wall", 0.0, RW, RD - 0.12, RD, 2.15, RH)
obstacle("pictures_map", 6.9, 8.8, RD - 0.08, RD, 1.0, 2.45)

# --------------------------------------------------------------------------- window 3: opening casement
# the real window's glass is split: the far pane (world y 7.525 … 8.64, beside the bookcase) becomes an inward-opening
# sash hinged on the corner side
WIN_Y0, WIN_MID, WIN_Y1 = 6.36, 7.5, 8.64
WIN_Z0, WIN_Z1 = 0.96, 2.84
glass_ob = WIN3["window_glass"]
gme = glass_ob.data.copy()
glass_ob.data = gme
bm = bmesh.new()
bm.from_mesh(gme)
mw = glass_ob.matrix_world
bmesh.ops.delete(bm, geom=[v for v in bm.verts if (mw @ v.co).y > WIN_MID], context="VERTS")
bm.to_mesh(gme)
bm.free()
M_glass = bpy.data.materials.new("S04_sash_glass")  # thin clear pane: transparent + a fresnel reflection
_gn = M_glass.node_tree
_gn.nodes.clear()
_gb = NB(_gn)
_lw = _gb.N.new("ShaderNodeLayerWeight")
_lw.inputs["Blend"].default_value = 0.12
_gt = _gb.N.new("ShaderNodeBsdfTransparent")
_gt.inputs["Color"].default_value = (0.92, 0.95, 0.94, 1)
_gg = _gb.N.new("ShaderNodeBsdfGlossy")
_gg.inputs["Roughness"].default_value = 0.03
_gm = _gb.N.new("ShaderNodeMixShader")
_gb.link(_lw.outputs["Fresnel"], _gm.inputs["Fac"])
_gb.link(_gt.outputs[0], _gm.inputs[1])
_gb.link(_gg.outputs[0], _gm.inputs[2])
_go2 = _gb.N.new("ShaderNodeOutputMaterial")
_gb.link(_gm.outputs[0], _go2.inputs["Surface"])
for prop, val in (("surface_render_method", "DITHERED"), ("use_backface_culling", False)):
    try:
        setattr(M_glass, prop, val)
    except (AttributeError, TypeError):
        pass
SASH_X = -0.075  # hinge line: just inside the frame depth
sash = bpy.data.objects.new("WIN3_sash_hinge", None)
sash.location = (SASH_X, WIN_Y1 - 0.004, (WIN_Z0 + WIN_Z1) / 2)
room.objects.link(sash)
SW, SH, SF = WIN_Y1 - WIN_MID - 0.033, WIN_Z1 - WIN_Z0 - 0.01, 0.048  # sash extends along −Y from the hinge
bm = bmesh.new()
for (y0, y1, z0, z1) in ((-SW, 0, SH / 2 - SF, SH / 2), (-SW, 0, -SH / 2, -SH / 2 + SF), (-SF, 0, -SH / 2, SH / 2), (-SW, -SW + SF, -SH / 2, SH / 2)):
    box(bm, -0.045, 0.0, y0, y1, z0, z1)
bm2 = bmesh.new()
box(bm2, -0.026, -0.02, -SW + SF - 0.004, -SF + 0.004, -SH / 2 + SF - 0.004, SH / 2 - SF + 0.004)
new_obj("WIN3_sash_frame", bm, [M_graphite], parent=sash, bevel=0.003)
sg = new_obj("WIN3_sash_glass", bm2, [M_glass], parent=sash)
sg.visible_shadow = False
bm = bmesh.new()  # handle on the free edge
box(bm, 0.0, 0.03, -SW + 0.02, -SW + 0.035, -0.01, 0.01)
box(bm, 0.02, 0.03, -SW + 0.02, -SW + 0.035, -0.11, 0.01)
new_obj("WIN3_sash_handle", bm, [M_alu], parent=sash, bevel=0.002)


def sash_angle(f):
    """Closed in beat 1; swings in to ~21° (eased, a small settle), then nudged by gusts."""
    u = (f - BEAT2) / 16
    a = math.radians(25) * C.ease_out_back(clamp01(u), 0.6) if u > 0 else 0.0
    a += math.radians(2.2) * wind(f) * math.sin(0.21 * f) * ss((f - BEAT2 - 16) / 10)
    return a


fc_bake(sash, "rotation_euler", FRAMES, [sash_angle(f) for f in FRAMES], index=2)  # +: free edge swings into the room

# --------------------------------------------------------------------------- sheer curtains (billow in the breeze)
M_voile = bpy.data.materials.new("S04_voile")
_nt = M_voile.node_tree
_nt.nodes.clear()
_b = NB(_nt)
_dif = _b.N.new("ShaderNodeBsdfDiffuse")
_dif.inputs["Color"].default_value = (0.93, 0.91, 0.87, 1)
_tr = _b.N.new("ShaderNodeBsdfTranslucent")
_tr.inputs["Color"].default_value = (0.97, 0.94, 0.88, 1)
_mx1 = _b.N.new("ShaderNodeMixShader")
_mx1.inputs["Fac"].default_value = 0.55
_b.link(_dif.outputs[0], _mx1.inputs[1])
_b.link(_tr.outputs[0], _mx1.inputs[2])
_trn = _b.N.new("ShaderNodeBsdfTransparent")
_mx2 = _b.N.new("ShaderNodeMixShader")
_mx2.inputs["Fac"].default_value = 0.42  # sheer: ~42 % opaque
_b.link(_trn.outputs[0], _mx2.inputs[1])
_b.link(_mx1.outputs[0], _mx2.inputs[2])
_out = _b.N.new("ShaderNodeOutputMaterial")
_b.link(_mx2.outputs[0], _out.inputs["Surface"])
for prop, val in (("surface_render_method", "DITHERED"), ("use_backface_culling", False), ("use_transparent_shadow", True)):
    try:
        setattr(M_voile, prop, val)
    except (AttributeError, TypeError):
        pass
wind_tex_driver = bpy.data.objects.new("S04_wind_flow", None)  # moves the curtain noise downstream
room.objects.link(wind_tex_driver)
_flow = [0.0]
for f in FRAMES[1:]:
    _flow.append(_flow[-1] + 0.004 + 0.05 * wind(f))
for i, val in enumerate((0, 1, 2)):
    pass
fc_bake(wind_tex_driver, "location", FRAMES, [0.6 * v for v in _flow], index=0)
fc_bake(wind_tex_driver, "location", FRAMES, [-0.3 * v for v in _flow], index=1)
fc_bake(wind_tex_driver, "location", FRAMES, [0.9 * v for v in _flow], index=2)
cl_tex = bpy.data.textures.new("S04_curtain_gust", "CLOUDS")
cl_tex.noise_scale = 0.55
cl_tex.noise_depth = 2
ROD_Z, ROD_X = 3.0, 0.11


def curtain_wind(f):
    """The curtains react at once when the window opens (beat 2), then follow the building wind."""
    return max(ss((f - BEAT2 - 1) / 9), wind(f))


CURTAINS = [(0.33, 0.58, 0.45), (3.0, 0.92, 0.75), (6.0, 0.92, 1.0), (8.7, 0.5, 1.0)]  # (centre y, width, gust share)
CURTAIN_OBS = []
for k, (cy, cw, share) in enumerate(CURTAINS):
    nx, nz = 36, 24
    Hc = ROD_Z - 0.02 - 0.86
    bm = bmesh.new()
    grid = [[bm.verts.new((ROD_X + 0.028 * math.sin(2 * math.pi * (i / nx) * cw / 0.11), cy - cw / 2 + cw * i / nx, ROD_Z - 0.02 - Hc * j / nz))
             for j in range(nz + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(nz):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    ob = new_obj(f"curtain_{k}", bm, [M_voile], smooth=True)
    vg = ob.vertex_groups.new(name="billow")
    for v in ob.data.vertices:
        w = max(0.0, (ROD_Z - 0.02 - v.co.z) / Hc) ** 1.35
        vg.add([v.index], w, "REPLACE")
    d1 = ob.modifiers.new("broad", "DISPLACE")
    d1.direction, d1.mid_level, d1.vertex_group = "X", 0.0, "billow"
    d2 = ob.modifiers.new("gust", "DISPLACE")
    d2.texture, d2.texture_coords, d2.texture_coords_object = cl_tex, "OBJECT", wind_tex_driver
    d2.direction, d2.mid_level, d2.vertex_group = "X", 0.45, "billow"
    d3 = ob.modifiers.new("sway", "DISPLACE")
    d3.texture, d3.texture_coords, d3.texture_coords_object = cl_tex, "OBJECT", wind_tex_driver
    d3.direction, d3.mid_level, d3.vertex_group = "Y", 0.5, "billow"
    ph = 0.7 * k
    fc_bake(ob, 'modifiers["broad"].strength', FRAMES,
            [share * curtain_wind(f) * (0.62 + 0.16 * math.sin(0.23 * f + ph)) for f in FRAMES])
    fc_bake(ob, 'modifiers["gust"].strength', FRAMES, [0.004 + share * 0.42 * curtain_wind(f) for f in FRAMES])
    fc_bake(ob, 'modifiers["sway"].strength', FRAMES, [0.002 + share * 0.2 * curtain_wind(f) for f in FRAMES])
bm = bmesh.new()
res = bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.011, radius2=0.011, depth=RD - 0.1)
for v in res["verts"]:
    v.co = Matrix.Rotation(math.radians(90), 3, "X") @ v.co + Vector((ROD_X, RD / 2, ROD_Z + 0.012))
new_obj("curtain_rod", bm, [M_graphite], smooth=True)

# --------------------------------------------------------------------------- exterior: cream school building + trees
import kit_building as KB  # noqa: E402

EXT_M = KB.exterior_materials()
M_cream = principled("S04_ext_cream_render", C.hex_rgba("#E0D3B6"), rough=0.88)
_cb = NB(M_cream.node_tree)
_cp = next(n for n in M_cream.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
_ctc = _cb.N.new("ShaderNodeTexCoord")
_cnz = _cb.N.new("ShaderNodeTexNoise")
_cnz.inputs["Scale"].default_value = 0.4
_cb.link(_ctc.outputs["Object"], _cnz.inputs["Vector"])
_cb.link(_cb.mix(_cb.m("MULTIPLY", _cnz.outputs["Fac"], 0.6), C.hex_rgba("#E0D3B6"), C.hex_rgba("#CDBE9E")), _cp.inputs["Base Color"])
M_roof = principled("S04_ext_roof_brown", C.hex_rgba("#6A4631"), rough=0.5, metallic=0.2)
M_wframe = principled("S04_ext_window_white", C.hex_rgba("#ECEBE6"), rough=0.5)
M_wglass = principled("S04_ext_window_glass", C.hex_rgba("#3E4C57"), rough=0.08, metallic=0.4)
M_ground = principled("S04_ext_paving", C.hex_rgba("#B8B0A2"), rough=0.85)
M_lawn = principled("S04_ext_lawn", C.hex_rgba("#5E7F3A"), rough=0.95)
EXT_X = -26.0  # facade plane of the opposite wing (faces +X, toward the classroom), same style as the real left building
bm = bmesh.new()
box(bm, -140, -0.3, -60, 90, -0.32, -0.30)
new_obj("ext_paving", bm, [M_ground], coll=ext_coll)
bm = bmesh.new()
box(bm, -20, -6.5, -30, 40, -0.30, -0.28)
new_obj("ext_lawn", bm, [M_lawn], coll=ext_coll)
EAVE = 10.4
bm = bmesh.new()
box(bm, EXT_X - 14, EXT_X, -25, 55, -0.3, EAVE)
new_obj("ext_cream_building", bm, [M_cream], coll=ext_coll, bevel=0.01)
bm = bmesh.new()
vs = [bm.verts.new(v) for v in ((EXT_X + 0.45, -25.45, EAVE - 0.05), (EXT_X + 0.45, 55.45, EAVE - 0.05),
                                (EXT_X - 7.0, 55.45, EAVE + 1.1), (EXT_X - 7.0, -25.45, EAVE + 1.1))]
bm.faces.new(vs)
rf = new_obj("ext_roof", bm, [M_roof], coll=ext_coll)
rf.modifiers.new("Thick", "SOLIDIFY").thickness = 0.1
bm = bmesh.new()
box(bm, EXT_X - 0.05, EXT_X + 0.5, -25.45, 55.45, EAVE - 0.3, EAVE)  # brown roof edge (fascia)
new_obj("ext_roof_fascia", bm, [M_roof], coll=ext_coll, bevel=0.005)
bm_f, bm_g = bmesh.new(), bmesh.new()
for fl in range(3):
    z0 = 0.9 + fl * 3.15
    y = -23.0
    while y < 53:
        box(bm_f, EXT_X - 0.02, EXT_X + 0.06, y - 0.06, y + 1.26, z0 - 0.06, z0 + 1.56)
        box(bm_f, EXT_X - 0.02, EXT_X + 0.12, y - 0.1, y + 1.3, z0 - 0.1, z0 - 0.04)
        box(bm_g, EXT_X + 0.06, EXT_X + 0.07, y + 0.07, y + 1.13, z0 + 0.07, z0 + 1.43)
        box(bm_f, EXT_X + 0.07, EXT_X + 0.085, y + 0.58, y + 0.62, z0 + 0.07, z0 + 1.43)
        box(bm_f, EXT_X + 0.07, EXT_X + 0.085, y + 0.07, y + 1.13, z0 + 1.0, z0 + 1.04)
        y += 2.6
new_obj("ext_window_frames", bm_f, [M_wframe], coll=ext_coll)
new_obj("ext_window_glass", bm_g, [M_wglass], coll=ext_coll)
bark = principled("S04_ext_bark", C.hex_rgba("#4A3B30"), rough=0.85)
leaf = EXT_M["leaf_card"]
for i, (tx, ty, th) in enumerate(((-9.5, 16.5, 8.8), (-13.0, 23.0, 9.6), (-8.0, 28.5, 8.2), (-15.5, 12.5, 9.0),
                                  (-11.0, -5.0, 9.2), (-17.0, 31.0, 10.0))):
    KB.make_branching_tree(f"ext_tree_{i}", (tx, ty, -0.3), ext_coll, bark, leaf, random.Random(40 + i), height=th,
                           depth=5, leaf_size=0.16, leaves_per_twig=110, trunk_r=0.18)
for ob in ext_coll.all_objects:  # the exterior must not shade the room's sunbeams oddly: trees still cast (dappled) light
    pass

# --------------------------------------------------------------------------- the camera
rig, cam, focus = C.make_camera_rig("RIG_S04", lens=35.0, location=(7.4, 0.75, 2.78), rotation=(math.radians(88), 0, 0), fstop=2.8)
cam.data.clip_start = 0.005
cam.data.dof.aperture_blades = 7
C_SPEED = C.HANDOFF_TYPES["C"]["speed"]
B_SPEED = C.HANDOFF_TYPES["B"]["speed"]
HOLD = 6


def dir_from(yaw_to: Vector, pitch_deg: float) -> Vector:
    h = Vector((yaw_to.x, yaw_to.y, 0)).normalized()
    p = math.radians(pitch_deg)
    return Vector((h.x * math.cos(p), h.y * math.cos(p), math.sin(p))).normalized()


P_E = Vector((7.35, 0.8, 2.72))  # ENTRY anchor (C): high back-right corner
D_E = dir_from(Vector((-0.40, 0.92)), -2.3)  # the C exit direction (2.3° down)
P_G = Vector((6.78, 1.7, 2.02))  # end of the beat-1 glide (760)
T_G = Vector((4.05, RD, 1.42))  # whiteboard centre-ish: the board fills ~half the frame, readable
D_G = (T_G - P_G).normalized()
T_H = Vector((3.3, 6.7, 1.2))  # beats 2–3: the window side, the desks and the vortex
D_H = (T_H - P_G).normalized()
GLIDE_END = 760
ENTRY_END = F0 + HOLD  # 666
P_ENTRY_END = P_E + D_E * (C_SPEED * (ENTRY_END - F0 + 1))


def hermite(p0, m0, p1, m1, t):
    h00, h10 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t
    h01, h11 = -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
    return p0 * h00 + m0 * h10 + p1 * h01 + m1 * h11


def cam_dir(f):
    if f <= ENTRY_END:
        return D_E.copy()
    d = D_E.lerp(D_G, ssr((f - ENTRY_END) / (750 - ENTRY_END)))
    d = d.lerp(D_H, ssr((f - BEAT2 + 2) / 62))
    return d.normalized()


def creep_speed(f):
    """After the glide: 0.0025 m/frame, rising smoothly to the B speed (0.01 m/frame) at EXIT_START."""
    return 0.0025 + (B_SPEED - 0.0025) * ssr((f - 852) / (EXIT_START - 852))


_cp = {}
for f in FRAMES:
    if f <= ENTRY_END:
        _cp[f] = P_E + D_E * (C_SPEED * (f - F0 + 1))
    elif f <= GLIDE_END:
        n = GLIDE_END - ENTRY_END
        _cp[f] = hermite(P_ENTRY_END, D_E * (C_SPEED * n), P_G, cam_dir(GLIDE_END) * (creep_speed(GLIDE_END) * n), (f - ENTRY_END) / n)
    else:
        _cp[f] = _cp[f - 1] + cam_dir(f) * (creep_speed(f) if f <= EXIT_START else B_SPEED)


def rig_euler(d: Vector):
    """Rig rotation: pitch about X (0 = straight down, 90° = horizontal), yaw about Z (0 = +Y)."""
    return (math.atan2(math.hypot(d.x, d.y), -d.z), 0.0, math.atan2(-d.x, d.y))


CAM_P = dict(_cp)
CAM_M = {f: Matrix.Translation(CAM_P[f]) @ Euler(rig_euler(cam_dir(f))).to_matrix().to_4x4() for f in FRAMES}
D_EXIT = cam_dir(F1)
assert (cam_dir(EXIT_START) - D_EXIT).length < 1e-6, "camera direction must be constant through the B exit"

body = [f for f in FRAMES if ENTRY_END < f < EXIT_START]
for i in range(3):
    fc_bake(rig, "location", body, [CAM_P[f][i] for f in body], index=i)
    fc_bake(rig, "rotation_euler", body, [rig_euler(cam_dir(f))[i] for f in body], index=i)


def anchor(name, pos, d):
    a = bpy.data.objects.new(name, None)
    a.location = pos
    a.rotation_euler = rig_euler(d)
    room.objects.link(a)
    return a


entry_anchor = anchor("ENTRY_ANCHOR_C", P_E, D_E)
exit_anchor = anchor("EXIT_ANCHOR_B", CAM_P[F1], D_EXIT)
bpy.context.view_layer.update()
C.key_handoff(rig, cam, SCENE_ID, "ENTRY", entry_anchor)
C.key_handoff(rig, cam, SCENE_ID, "EXIT", exit_anchor)
for f in FRAMES:
    if f <= ENTRY_END or f >= EXIT_START:
        sc.frame_set(f)
        assert (rig.matrix_world.translation - CAM_P[f]).length < 1e-4, f"hand-off pose mismatch at {f}"


def cam_space_to_world(f, p):
    """Camera space (x right, y up, z forward distance) → world, at frame f."""
    return CAM_M[f] @ Vector((p.x, p.y, -p.z))


def to_cam_space(f, w):
    v = CAM_M[f].inverted() @ w
    return Vector((v.x, v.y, -v.z))


# bounce fill: sunlight reflected off the sunlit floor behind the camera — a soft warm source just behind and above
# the lens, so the books flying at the camera (backlit by the windows) and the hero book keep readable pages
bl = bpy.data.lights.new("S04_bounce_fill", "AREA")
bl.shape, bl.size, bl.size_y = "RECTANGLE", 1.2, 0.8
bl.use_temperature, bl.temperature = True, 4300
bl.volume_factor = 0.0
bl.shadow_maximum_resolution = 0.05
bounce = bpy.data.objects.new("S04_bounce_fill", bl)
bounce.parent = cam
bounce.location = (0.25, 0.35, 0.55)  # camera space: right, above, behind
bounce.rotation_euler = (math.radians(-12), math.radians(8), 0.0)  # faces along the view (−Z), tilted slightly down
room.objects.link(bounce)
# book portal: the white bounce fill gives way to the gold light from the book (876–890)
fc_bake(bl, "energy", FRAMES, [(6.0 + 34.0 * ss((f - BEAT2) / 60)) * (1 - 0.85 * ss((f - (F1 + 1) + 24) / 14)) for f in FRAMES])

# --------------------------------------------------------------------------- iris: the lens darkness opens
iris = bpy.data.objects.new("IRIS", bpy.data.meshes.new("IRIS"))
bm = bmesh.new()
bmesh.ops.create_circle(bm, cap_ends=True, segments=48, radius=0.05)
bm.to_mesh(iris.data)
bm.free()
iris.parent = cam
iris.location = (0, 0, -0.02)
iris.visible_shadow = False
room.objects.link(iris)
M_iris = bpy.data.materials.new("S04_iris")
nt = M_iris.node_tree
nt.nodes.clear()
tc = nt.nodes.new("ShaderNodeTexCoord")
ln = nt.nodes.new("ShaderNodeVectorMath")
ln.operation = "LENGTH"
nt.links.new(tc.outputs["Object"], ln.inputs[0])
rr = nt.nodes.new("ShaderNodeMath")
rr.operation = "DIVIDE"
rr.inputs[1].default_value = 0.02 * math.hypot(18 / 35, 18 / 35 * 9 / 16)
nt.links.new(ln.outputs["Value"], rr.inputs[0])
openv = nt.nodes.new("ShaderNodeValue")
openv.name = openv.label = "iris_open"
mr = nt.nodes.new("ShaderNodeMapRange")
mr.inputs["To Min"].default_value = 0.0
mr.inputs["To Max"].default_value = 1.0
nt.links.new(rr.outputs[0], mr.inputs["Value"])
nt.links.new(openv.outputs[0], mr.inputs["From Min"])
add = nt.nodes.new("ShaderNodeMath")
add.operation = "ADD"
add.inputs[1].default_value = 0.42
nt.links.new(openv.outputs[0], add.inputs[0])
nt.links.new(add.outputs[0], mr.inputs["From Max"])
mr.interpolation_type = "SMOOTHSTEP"
em = nt.nodes.new("ShaderNodeEmission")
em.inputs["Color"].default_value = (0, 0, 0, 1)
trn = nt.nodes.new("ShaderNodeBsdfTransparent")
mx = nt.nodes.new("ShaderNodeMixShader")
nt.links.new(mr.outputs[0], mx.inputs["Fac"])
nt.links.new(trn.outputs[0], mx.inputs[1])
nt.links.new(em.outputs[0], mx.inputs[2])
out = nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(mx.outputs[0], out.inputs["Surface"])
iris.data.materials.append(M_iris)
fc_bake(M_iris.node_tree, 'nodes["iris_open"].outputs[0].default_value', FRAMES,
        [-0.45 + 1.55 * C.ease_in_out_sine((f - F0) / (IRIS_END - F0)) for f in FRAMES])
bake_visibility(iris, FRAMES, [f <= IRIS_END for f in FRAMES])

# --------------------------------------------------------------------------- dust motes in the sunbeams (Geometry Nodes)
rd = random.Random(12)
mote_pts = []
for (y0, y1) in ((0.36, 2.64), (3.36, 5.64), (6.36, 8.64)):
    for _ in range(900):
        w = Vector((0.0, rd.uniform(y0, y1), rd.uniform(0.96, 2.84)))
        p = w + SUN_DIR * rd.uniform(0.25, 6.5) + Vector((rd.gauss(0, 0.05), rd.gauss(0, 0.05), rd.gauss(0, 0.05)))
        if 0.3 < p.x < RW - 0.3 and 0.2 < p.y < RD - 0.2 and 0.15 < p.z < RH - 0.15:
            mote_pts.append(p)
mote_me = bpy.data.meshes.new("S04_dust_points")
mote_me.from_pydata([tuple(p) for p in mote_pts], [], [])
motes = bpy.data.objects.new("S04_dust_motes", mote_me)
room.objects.link(motes)
M_mote = principled("S04_dust_mote", (0.95, 0.92, 0.85), rough=0.6, Emission_Color=(1.0, 0.93, 0.8, 1), Emission_Strength=0.6)
gn = bpy.data.node_groups.new("S04_dust", "GeometryNodeTree")
for nm in ("phase", "amp", "swirl"):
    gn.interface.new_socket(nm, in_out="INPUT", socket_type="NodeSocketFloat")
gn.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
gn.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
G, GL = gn.nodes, gn.links
gi, go = G.new("NodeGroupInput"), G.new("NodeGroupOutput")
pos = G.new("GeometryNodeInputPosition")
noise = G.new("ShaderNodeTexNoise")
noise.noise_dimensions = "4D"
noise.inputs["Scale"].default_value = 0.9
GL.new(pos.outputs[0], noise.inputs["Vector"])
GL.new(gi.outputs["phase"], noise.inputs["W"])
sub = G.new("ShaderNodeVectorMath")
sub.operation = "SUBTRACT"
sub.inputs[1].default_value = (0.5, 0.5, 0.5)
GL.new(noise.outputs["Color"], sub.inputs[0])
scl = G.new("ShaderNodeVectorMath")
scl.operation = "SCALE"
GL.new(sub.outputs[0], scl.inputs[0])
GL.new(gi.outputs["amp"], scl.inputs["Scale"])
addp = G.new("ShaderNodeVectorMath")
addp.operation = "ADD"
GL.new(pos.outputs[0], addp.inputs[0])
GL.new(scl.outputs[0], addp.inputs[1])
rot = G.new("ShaderNodeVectorRotate")
rot.rotation_type = "Z_AXIS"
VORTEX_C = Vector((4.6, 4.4, 1.5))
rot.inputs["Center"].default_value = VORTEX_C
GL.new(addp.outputs[0], rot.inputs["Vector"])
GL.new(gi.outputs["swirl"], rot.inputs["Angle"])
setp = G.new("GeometryNodeSetPosition")
GL.new(gi.outputs["Geometry"], setp.inputs["Geometry"])
GL.new(rot.outputs[0], setp.inputs["Position"])
ico = G.new("GeometryNodeMeshIcoSphere")
ico.inputs["Radius"].default_value = 0.0024
ico.inputs["Subdivisions"].default_value = 1
iop = G.new("GeometryNodeInstanceOnPoints")
GL.new(setp.outputs[0], iop.inputs["Points"])
GL.new(ico.outputs["Mesh"], iop.inputs["Instance"])
rv = G.new("FunctionNodeRandomValue")
rv.data_type = "FLOAT"
next(i for i in rv.inputs if i.name == "Min" and i.type == "VALUE").default_value = 0.5
next(i for i in rv.inputs if i.name == "Max" and i.type == "VALUE").default_value = 1.6
GL.new(next(o for o in rv.outputs if o.type == "VALUE"), iop.inputs["Scale"])
smat = G.new("GeometryNodeSetMaterial")
smat.inputs["Material"].default_value = M_mote
GL.new(iop.outputs[0], smat.inputs["Geometry"])
GL.new(smat.outputs[0], go.inputs["Geometry"])
DUST_IDS = {it.name: it.identifier for it in gn.interface.items_tree if it.item_type == "SOCKET" and it.in_out == "INPUT"}
dmod = motes.modifiers.new("dust", "NODES")
dmod.node_group = gn
_ph, _sw = [0.0], [0.0]
for f in FRAMES[1:]:
    _ph.append(_ph[-1] + 0.0025 + 0.03 * wind(f))
    _sw.append(_sw[-1] + 0.012 * ss((f - BEAT2 - 4) / 30) + 0.02 * ss((f - BEAT3) / 60))
d_ins = dmod.properties.inputs
fc_bake(haze_m.node_tree, 'nodes["haze_noise"].inputs[1].default_value', FRAMES, [0.6 * v for v in _ph])
for nm, vals in (("phase", _ph), ("amp", [0.06 + 0.5 * wind(f) for f in FRAMES]), ("swirl", _sw)):
    fc_bake(motes, getattr(d_ins, DUST_IDS[nm]).path_from_id("value"), FRAMES, vals)

# --------------------------------------------------------------------------- book rig
TC, OVH, DELTA = 0.0028, 0.003, 0.0015  # cover board thickness, overhang, page lift above the block top
PAGE_SLOTS = 7

spine_ng = bpy.data.node_groups.new("S04_book_spine", "GeometryNodeTree")
for nm in ("start", "sweep", "radius", "thick", "height"):
    spine_ng.interface.new_socket(nm, in_out="INPUT", socket_type="NodeSocketFloat")
spine_ng.interface.new_socket("material", in_out="INPUT", socket_type="NodeSocketMaterial")
spine_ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
_gi = spine_ng.nodes.new("NodeGroupInput")
_go = spine_ng.nodes.new("NodeGroupOutput")
_arc = spine_ng.nodes.new("GeometryNodeCurveArc")
_arc.mode = "RADIUS"
_arc.inputs["Resolution"].default_value = 20
_quad = spine_ng.nodes.new("GeometryNodeCurvePrimitiveQuadrilateral")
_c2m = spine_ng.nodes.new("GeometryNodeCurveToMesh")
_c2m.inputs["Fill Caps"].default_value = True
_sm = spine_ng.nodes.new("GeometryNodeSetShadeSmooth")
_L = spine_ng.links
_L.new(_gi.outputs["start"], _arc.inputs["Start Angle"])
_L.new(_gi.outputs["sweep"], _arc.inputs["Sweep Angle"])
_L.new(_gi.outputs["radius"], _arc.inputs["Radius"])
_L.new(_gi.outputs["thick"], _quad.inputs["Width"])
_L.new(_gi.outputs["height"], _quad.inputs["Height"])
_L.new(_arc.outputs["Curve"], _c2m.inputs["Curve"])
_L.new(_quad.outputs["Curve"], _c2m.inputs["Profile Curve"])
_L.new(_c2m.outputs["Mesh"], _sm.inputs["Geometry"])
_setm = spine_ng.nodes.new("GeometryNodeSetMaterial")
_L.new(_sm.outputs["Geometry"], _setm.inputs["Geometry"])
_L.new(_gi.outputs["material"], _setm.inputs["Material"])
_L.new(_setm.outputs["Geometry"], _go.inputs["Geometry"])
SPINE_IDS = {it.name: it.identifier for it in spine_ng.interface.items_tree if it.item_type == "SOCKET" and it.in_out == "INPUT"}


def spine_material(name, cover_key, r_paper, H):
    """Spine: page edges inside the block radius; cloth/leather outside with raised bands (embossed) and, on
    gold-tooled books, fine gold fillets beside each band. No lettering."""
    hexc, leather, gold, _ = COVERS[cover_key]
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    b = NB(nt)
    tcn = b.N.new("ShaderNodeTexCoord")
    sep = b.N.new("ShaderNodeSeparateXYZ")
    b.link(tcn.outputs["Object"], sep.inputs[0])
    cmb = b.N.new("ShaderNodeCombineXYZ")
    b.link(sep.outputs["X"], cmb.inputs[0])
    b.link(sep.outputs["Y"], cmb.inputs[1])
    lnn = b.N.new("ShaderNodeVectorMath")
    lnn.operation = "LENGTH"
    b.link(cmb.outputs[0], lnn.inputs[0])
    gt = b.m("GREATER_THAN", lnn.outputs["Value"], r_paper)
    z = sep.outputs["Z"]
    bands = None
    fillets = None
    for zc in (-0.33, -0.12, 0.12, 0.33):
        dz = b.m("DIVIDE", b.m("SUBTRACT", z, zc * H), 0.0035)
        bump = b.m("EXPONENT", b.m("MULTIPLY", b.m("MULTIPLY", dz, dz), -1.0))
        bands = bump if bands is None else b.m("ADD", bands, bump)
        for off in (-0.012, 0.012):
            df = b.m("ABSOLUTE", b.m("SUBTRACT", z, zc * H + off))
            fl = b.m("SUBTRACT", 1.0, b.m("DIVIDE", df, 0.0012), clamp=True)
            fillets = fl if fillets is None else b.m("MAXIMUM", fillets, fl)
    cl = b.N.new("ShaderNodeBsdfPrincipled")
    base = C.hex_rgba(hexc)
    col = b.mix(fillets, base, GOLD) if gold else base
    if isinstance(col, tuple):
        cl.inputs["Base Color"].default_value = col
    else:
        b.link(col, cl.inputs["Base Color"])
    if gold:
        b.link(fillets, cl.inputs["Metallic"])
    cl.inputs["Roughness"].default_value = 0.45 if leather else 0.62
    bp_ = b.N.new("ShaderNodeBump")
    bp_.inputs["Strength"].default_value = 0.8
    bp_.inputs["Distance"].default_value = 0.0012
    b.link(bands, bp_.inputs["Height"])
    b.link(bp_.outputs["Normal"], cl.inputs["Normal"])
    pp = b.N.new("ShaderNodeBsdfDiffuse")
    pp.inputs["Color"].default_value = (0.84, 0.80, 0.72, 1)
    ms = b.N.new("ShaderNodeMixShader")
    b.link(gt, ms.inputs["Fac"])
    b.link(pp.outputs[0], ms.inputs[1])
    b.link(cl.outputs[0], ms.inputs[2])
    o = b.N.new("ShaderNodeOutputMaterial")
    b.link(ms.outputs[0], o.inputs["Surface"])
    return m


class Book:
    def __init__(self, key, W, H, tb, cover, slots=PAGE_SLOTS):
        self.key, self.W, self.H, self.tb, self.cover = key, W, H, tb, cover
        self.h = tb + TC
        self.r = math.hypot(W + OVH, H / 2 + OVH)
        self.root = bpy.data.objects.new(f"BOOK_{key}", None)
        self.root.empty_display_size = 0.1
        books_coll.objects.link(self.root)
        cl = M_cover[cover]
        self.hinge = {}
        for side, sgn in (("R", 1), ("L", -1)):
            hg = bpy.data.objects.new(f"BOOK_{key}_hinge{side}", None)
            hg.empty_display_size = 0.03
            hg.parent = self.root
            books_coll.objects.link(hg)
            self.hinge[side] = hg
            bm = bmesh.new()
            xa, xb = sorted((sgn * 0.0015, sgn * W))
            box(bm, xa, xb, -H / 2, H / 2, -tb, -0.0004, uv=(W, H))
            new_obj(f"BOOK_{key}_block{side}", bm, [M_block], parent=hg, coll=books_coll, bevel=0.0006)
            bm = bmesh.new()
            xa, xb = sorted((0.0, sgn * (W + OVH)))
            box(bm, xa, xb, -H / 2 - OVH, H / 2 + OVH, -tb - TC, -tb, uv=(W + OVH, H + 2 * OVH))
            new_obj(f"BOOK_{key}_cover{side}", bm, [cl], parent=hg, coll=books_coll, bevel=0.0009)
        sp = bpy.data.objects.new(f"BOOK_{key}_spine", bpy.data.meshes.new(f"BOOK_{key}_spine"))
        sp.parent = self.root
        sp.rotation_euler = (math.radians(90), 0, 0)
        books_coll.objects.link(sp)
        sp_mat = spine_material(f"S04_spine_{key}", cover, tb, H + 2 * OVH)
        sp.data.materials.append(sp_mat)
        mod = sp.modifiers.new("spine", "NODES")
        mod.node_group = spine_ng
        ins = mod.properties.inputs
        getattr(ins, SPINE_IDS["radius"]).value = (tb + TC) / 2
        getattr(ins, SPINE_IDS["thick"]).value = tb + TC
        getattr(ins, SPINE_IDS["height"]).value = H + 2 * OVH
        getattr(ins, SPINE_IDS["material"]).value = sp_mat
        self.spine, self.spine_mod = sp, mod
        self.pages = []
        for s in range(slots):
            ph = bpy.data.objects.new(f"BOOK_{key}_pagehinge{s}", None)
            ph.empty_display_size = 0.02
            ph.parent = self.root
            ph.location = (0, 0, DELTA)
            books_coll.objects.link(ph)
            me = bpy.data.meshes.new(f"BOOK_{key}_page{s}")
            PW.page_sheet_bm(W - 0.004, H - 0.006, nx=20, nz=2).to_mesh(me)
            me.materials.append(M_paper)
            pg = bpy.data.objects.new(f"BOOK_{key}_page{s}", me)
            pg.parent = ph
            pg.rotation_euler = (math.radians(90), 0, 0)
            books_coll.objects.link(pg)
            self.pages.append((ph, pg, PW.add_bend(pg)))

    def set_static(self, tr, tl):
        self.hinge["R"].rotation_euler = (0, -tr, 0)
        self.hinge["L"].rotation_euler = (0, tl, 0)
        ins = self.spine_mod.properties.inputs
        getattr(ins, SPINE_IDS["start"]).value = -math.pi / 2 - tl
        getattr(ins, SPINE_IDS["sweep"]).value = max(math.radians(2), tr + tl)

    def half_points(self, side, theta):
        sgn = 1 if side == "R" else -1
        pts = []
        for x in (0.0, sgn * (self.W + OVH)):
            for y in (-self.H / 2 - OVH, self.H / 2 + OVH):
                for z in (0.0, -self.h):
                    phi = -theta if side == "R" else theta
                    pts.append(Vector((x * math.cos(phi) + z * math.sin(phi), y, -x * math.sin(phi) + z * math.cos(phi))))
        return pts


def flat_quat(yaw_deg):
    return Euler((0, 0, math.radians(yaw_deg))).to_quaternion()


def basis_quat(normal: Vector, spine: Vector):
    """Quaternion whose local +Z = normal and local +Y ≈ spine (orthogonalised)."""
    z = normal.normalized()
    y = (spine - z * spine.dot(z))
    if y.length < 1e-4:
        y = Vector((0, 0, 1)) - z * z.z
    y.normalize()
    x = y.cross(z)
    return Matrix((x, y, z)).transposed().to_quaternion()


class Path:
    """Time-stamped points → C1 cubic Hermite with non-uniform Catmull-Rom tangents; optional fixed end tangents."""

    def __init__(self, pts, v0=None, v1=None):
        self.t = [p[0] for p in pts]
        self.p = [p[1] for p in pts]
        n = len(pts)
        self.m = []
        for i in range(n):
            if i == 0:
                self.m.append(v0 if v0 is not None else (self.p[1] - self.p[0]) / (self.t[1] - self.t[0]))
            elif i == n - 1:
                self.m.append(v1 if v1 is not None else (self.p[-1] - self.p[-2]) / (self.t[-1] - self.t[-2]))
            else:
                self.m.append((self.p[i + 1] - self.p[i - 1]) / (self.t[i + 1] - self.t[i - 1]))

    def __call__(self, f):
        if f <= self.t[0]:
            return self.p[0].copy()
        if f >= self.t[-1]:
            return self.p[-1] + self.m[-1] * (f - self.t[-1])
        i = max(k for k in range(len(self.t) - 1) if self.t[k] <= f)
        dt = self.t[i + 1] - self.t[i]
        return hermite(self.p[i], self.m[i] * dt, self.p[i + 1], self.m[i + 1] * dt, (f - self.t[i]) / dt)

    def vel(self, f):
        return self(f + 0.5) - self(f - 0.5)


def ry(phi):
    return Matrix.Rotation(phi, 4, "Y")


# --------------------------------------------------------------------------- books on the desks
UP = Vector((0, 0, 1))
REST_TH = math.radians(1.2)  # an open book lying flat: covers just off the desk
YC, ELL = 0.22, 0.45  # vortex axis height in camera space (above centre: the low side stays clear of the desks); flattening
Z_END = -0.7  # spiral books pass beside the camera and leave behind it
HERO_HOVER = Vector((0.06, -0.005, 0.5))  # camera space: the hero book stops 0.5 m in front of the lens (macro)
HERO_ARRIVE = 869

# (key, desk (x, y), seat dx, yaw, size (W, H, tb), cover, role, t_lift or None, extra)
#   role "fly": open on the desk, lifts at t_lift and spirals past the camera — extra = (turns, R_end, duration)
#   role "fly_closed": closed on the desk, springs open at extra[3], then as "fly"
#   role "hero": open, lifts at t_lift, spirals in and stops in front of the lens
#   role "static": closed, stays (front cover lifts and flaps in the wind)
DESK_BOOKS = [
    ("D01", (4.5, 4.8), -0.33, 8.0, (0.17, 0.24, 0.016), "navy", "fly_closed", 780, (0.62, 1.00, 50, 760)),
    ("D02", (6.6, 4.8), 0.30, -12.0, (0.18, 0.25, 0.018), "mustard", "fly", 785, (0.55, 0.95, 48)),
    ("D03", (2.4, 4.8), -0.30, 15.0, (0.16, 0.23, 0.014), "burgundy", "fly", 790, (0.44, 1.05, 47)),
    ("D04", (4.5, 3.3), 0.32, -6.0, (0.19, 0.26, 0.019), "forest", "fly", 792, (0.40, 1.15, 46)),
    ("D05", (6.6, 3.3), 0.30, 10.0, (0.15, 0.21, 0.012), "teal", "fly", 798, (0.45, 1.15, 40)),
    ("D06", (2.4, 3.3), -0.32, -9.0, (0.17, 0.24, 0.015), "oxblood", "fly", 802, (0.40, 1.00, 44)),
    ("D07", (6.6, 6.3), -0.33, 6.0, (0.18, 0.26, 0.017), "navy_lea", "fly", 806, (0.60, 0.95, 46)),
    ("D08", (2.4, 6.3), 0.33, -14.0, (0.17, 0.25, 0.016), "green_lea", "fly", 810, (0.72, 1.05, 44)),
    ("D09", (4.5, 3.3), -0.32, 12.0, (0.16, 0.22, 0.013), "ochre", "fly_closed", 814, (0.48, 1.15, 40, 790)),
    ("D10", (6.6, 4.8), -0.32, 18.0, (0.17, 0.24, 0.015), "brick", "fly", 818, (0.58, 1.00, 42)),
    ("D11", (2.4, 4.8), 0.30, -7.0, (0.19, 0.27, 0.018), "plum", "fly", 822, (0.64, 1.05, 42)),
    ("D12", (4.5, 6.3), 0.33, -10.0, (0.18, 0.25, 0.016), "slate", "fly", 828, (0.55, 0.95, 40)),
    ("HERO", (4.5, 6.3), -0.33, 9.0, (0.16, 0.23, 0.017), "burgundy", "hero", 826, None),
    ("S01", (2.4, 3.3), 0.31, 4.0, (0.16, 0.23, 0.02), "mustard", "static", None, None),
    ("S02", (6.6, 3.3), -0.32, -8.0, (0.17, 0.24, 0.022), "forest", "static", None, None),
    ("S03", (4.5, 4.8), 0.32, 14.0, (0.18, 0.25, 0.024), "navy", "static", None, None),
    ("S04", (2.4, 6.3), -0.32, -5.0, (0.15, 0.21, 0.018), "ochre", "static", None, None),
    ("S05", (6.6, 6.3), 0.32, 11.0, (0.17, 0.23, 0.02), "burgundy", "static", None, None),
]

EVENTS = []
BOOKS = []
STATIC = []
rb = random.Random(4)
for (key, (dx_, dy_), seat, yaw, (W, H, tb), cover, role, t_lift, extra) in DESK_BOOKS:
    rest_p = Vector((dx_ + seat, dy_ + rb.uniform(-0.03, 0.03), DESK_TOP))
    if role == "static":
        bk = Book(key, W, H, tb, cover, slots=0)
        bk.rest = rest_p + Vector((0, 0, bk.h))
        bk.q_rest = flat_quat(yaw)
        bk.root.location = bk.rest
        bk.root.rotation_mode = "QUATERNION"
        bk.root.rotation_quaternion = bk.q_rest
        bk.set_static(math.pi, 0.0)
        bk.phase = rb.uniform(0, 2 * math.pi)
        bk.mode = "static"
        STATIC.append(bk)
        continue
    bk = Book(key, W, H, tb, cover)
    bk.mode = role
    bk.t_lift = t_lift
    bk.phase = rb.uniform(0, 2 * math.pi)
    bk.rest = rest_p + Vector((0, 0, bk.h))
    bk.q_rest = flat_quat(yaw)
    bk.t_open = extra[3] if role == "fly_closed" else None
    bk.extra = extra
    BOOKS.append(bk)

for bk in STATIC + BOOKS:  # resting footprint (AABB, generous) — obstacles for the others until they leave
    rad = (bk.W + OVH) + 0.01
    bk.rest_box = (bk.rest.x - rad, bk.rest.x + rad, bk.rest.y - rad, bk.rest.y + rad, DESK_TOP, DESK_TOP + 2 * bk.h + 0.01)
    if bk.mode == "static":
        obstacle(f"static_{bk.key}", *bk.rest_box[:5], DESK_TOP + 2 * bk.h + 0.06)  # incl. the flapping cover


def spiral_path(t_s, S_world, turns, r_end, dur, hero=False, open_near=True):
    """Vortex samples (camera space at each frame → world): radius, angle and depth eased toward the lens."""
    S = to_cam_space(t_s, S_world)
    ex, ey = S.x, (S.y - YC) / ELL
    r0, a0 = math.hypot(ex, ey), math.atan2(ey, ex)
    pts = []
    t_end = t_s + dur
    for k in range(0, dur + 1, 3):
        t = t_s + k
        u = k / dur
        if hero:
            e = ssr(u)
            z = S.z + (HERO_HOVER.z - S.z) * e
            r = r0 * (1 - e)
            a = a0 + turns * 2 * math.pi * ss(u)
            c = Vector((r * math.cos(a), YC + ELL * r * math.sin(a), z))
            c = c.lerp(HERO_HOVER, ss((u - 0.55) / 0.45))
        else:
            z = S.z + (Z_END - S.z) * u ** 1.65
            r = r0 + ((max(r_end, 1.05) if open_near else r_end) - r0) * ss(u)
            a = a0 + turns * 2 * math.pi * u ** 1.25
            near = ss((1.8 - z) / 1.5) if open_near else 0.0  # close to the lens the spiral opens up (rounder, centred): books leave at the frame edges
            ell = ELL + (0.74 - ELL) * near
            c = Vector((r * math.cos(a), YC * (1 - near) + ell * r * math.sin(a), z))
        pts.append((t, cam_space_to_world(min(F1, t), c)))
    return pts, t_end


HERO_LENS = Vector((-0.085, 0.0))  # camera-space spine x/y at the crossing: the lens enters the middle of the right page
HERO_HIDE = CUT + BP.CROSS  # 895: the lens has passed through the glowing page


def hero_hover(f):
    """Camera-space hover after the arrival (gentle bob), then the book portal push-in: the book comes to the lens
    (ease-in, BP.push) and the lens passes through the middle of its right-hand page at HERO_HIDE."""
    k = ss((f - HERO_ARRIVE) / 6)
    p = HERO_HOVER + Vector((0.004 * math.sin(0.21 * f), 0.003 * math.cos(0.17 * f), 0.0)) * k
    u = BP.push(f - CUT)
    a = ss((f - (CUT + BP.PUSH0)) / (BP.CROSS - BP.PUSH0))
    return Vector((p.x + (HERO_LENS.x - p.x) * a, p.y + (HERO_LENS.y - p.y) * a, p.z * (1 - u)))


class HeroPath:
    """The hero's flight path up to the arrival, then held in camera space in front of the lens."""

    def __init__(self, path):
        self.path = path

    def __call__(self, f):
        if f <= HERO_ARRIVE:
            return self.path(f)
        return cam_space_to_world(min(F1, int(f)), hero_hover(f)) if float(f).is_integer() else             cam_space_to_world(min(F1, int(f)), hero_hover(f)).lerp(cam_space_to_world(min(F1, int(f) + 1), hero_hover(f)), f - int(f))

    def vel(self, f):
        return self(f + 0.5) - self(f - 0.5)


for bk in BOOKS:
    lift_dir = Vector((CAM_P[bk.t_lift].x - bk.rest.x, CAM_P[bk.t_lift].y - bk.rest.y, 0)).normalized()
    p_up = bk.rest + UP * 0.42 + lift_dir * 0.05  # rise straight up off the desk …
    t_s = bk.t_lift + 20
    S_world = bk.rest + UP * 1.05 + lift_dir * 0.22  # … to about eye level, then join the vortex
    if bk.mode == "hero":
        dur = HERO_ARRIVE - t_s
        sp_pts, t_end = spiral_path(t_s, S_world, 0.62, 0.0, dur, hero=True)
        sp_pts[-1] = (HERO_ARRIVE, cam_space_to_world(HERO_ARRIVE, HERO_HOVER))
        v_cam = CAM_P[HERO_ARRIVE + 1] - CAM_P[HERO_ARRIVE]
        bk.path = HeroPath(Path([(bk.t_lift, bk.rest), (bk.t_lift + 10, p_up)] + sp_pts, v0=Vector((0, 0, 0)), v1=v_cam))
        bk.t_end = F1
        EVENTS.append(dict(frame=HERO_ARRIVE, kind="hero_arrives_at_lens", book=bk.key))
    else:
        turns, r_end, dur = bk.extra[:3]
        sp_pts, t_end = spiral_path(t_s, S_world, turns, r_end, dur)
        bk.path = Path([(bk.t_lift, bk.rest), (bk.t_lift + 10, p_up)] + sp_pts, v0=Vector((0, 0, 0)))
        # visible until it is behind the camera (camera-space depth < −0.25)
        bk.t_end = next((f for f in range(t_s, min(F1, t_end) + 1) if to_cam_space(f, bk.path(f)).z < -0.25), min(F1, t_end))
        tp = min(range(t_s, bk.t_end + 1), key=lambda f: (bk.path(f) - CAM_P[f]).length)
        cs = to_cam_space(tp, bk.path(tp))
        bk.t_pass = tp
        EVENTS.append(dict(frame=tp, kind="pass_camera", book=bk.key,
                           side="left" if cs.x < -0.15 else "right" if cs.x > 0.15 else ("over" if cs.y > 0 else "under")))
    EVENTS.append(dict(frame=bk.t_lift, kind="lift_off", book=bk.key))
    if bk.t_open:
        EVENTS.append(dict(frame=bk.t_open, kind="cover_open", book=bk.key))


def cover_angles(bk, f):
    """(θ_R, θ_L): resting open (or closed, then springing open), the flying V with wind flex after lift-off."""
    flex = math.radians(4.5) * (0.35 + wind(f))
    th_fly = math.radians(13.0 if bk.mode != "hero" else 9.0)
    tr_f = th_fly + flex * math.sin(0.41 * f + bk.phase)
    tl_f = th_fly + flex * math.sin(0.37 * f + bk.phase + 1.9)
    if bk.mode == "hero" and f > HERO_ARRIVE - 10:
        k = ss((f - HERO_ARRIVE + 10) / 14)
        tr_f = tr_f * (1 - k) + (math.radians(7) + math.radians(2.5) * math.sin(0.5 * f)) * k
        tl_f = tl_f * (1 - k) + (math.radians(7) + math.radians(2.5) * math.sin(0.45 * f + 1)) * k
    tr_r = tl_r = REST_TH
    if bk.t_open:
        u = (f - bk.t_open) / 11
        if u < 0:
            tr_r = math.pi
        else:
            e = ssr(min(1.0, u))
            bounce = math.radians(5) * math.exp(-max(0.0, f - bk.t_open - 11) / 4) * abs(math.sin(0.8 * max(0.0, f - bk.t_open - 11)))
            tr_r = math.pi + (REST_TH - math.pi) * e + (bounce if u >= 1 else 0)
    k = ss((f - bk.t_lift) / 12)
    return tr_r * (1 - k) + tr_f * k, tl_r * (1 - k) + tl_f * k


def book_quat(bk, f):
    p = bk.path(f)
    v = bk.path.vel(f)
    to_cam = (CAM_P[f] - p).normalized()
    t_rel = f - bk.t_lift
    normal = (to_cam + UP * 0.45).normalized()
    wob = 0.18 * (0.3 + wind(f))
    normal = (normal + Vector((math.sin(0.23 * f + bk.phase), math.cos(0.19 * f + bk.phase * 1.3), 0)) * wob).normalized()
    spine = v.normalized() if v.length > 1e-4 else Vector((0, 1, 0))
    spin = math.radians(55) * math.sin(0.035 * t_rel + bk.phase)
    q = basis_quat(normal, spine) @ Quaternion((0, 0, 1), spin)
    q = q @ Quaternion((0, 1, 0), math.radians(9) * math.sin(0.31 * f + bk.phase))  # wing rock about the spine
    if bk.mode == "hero":  # face the lens, upright (spine = camera up), gentle rock
        cm = CAM_M[min(F1, f)].to_3x3()
        q_h = basis_quat(cm @ Vector((0, 0, 1)), cm @ Vector((0, 1, 0)))
        q_h = q_h @ Quaternion((0, 1, 0), math.radians(2.0) * math.sin(0.17 * f)) @ Quaternion((1, 0, 0), math.radians(2.5) * math.sin(0.13 * f + 1))
        if q.dot(q_h) < 0:
            q_h.negate()
        q = q.slerp(q_h, ssr((f - (HERO_ARRIVE - 26)) / 22))
    w_l = ssr((f - bk.t_lift - 3) / 20)
    return bk.q_rest.slerp(q, w_l)


for bk in BOOKS:
    bk.M = {f: Matrix.Translation(bk.path(f)) @ book_quat(bk, f).to_matrix().to_4x4() for f in FRAMES}
    bk.TH = {f: cover_angles(bk, f) for f in FRAMES}

# --------------------------------------------------------------------------- page flips (riffle)


def flip_schedule(bk, k_index):
    """Accumulate flips at a wind-driven rate; each flip = (start, duration). Desk books start riffling in beat 2."""
    flips, acc = [], 0.0
    t_first = BEAT2 + 6 + k_index // 2
    if bk.t_open:
        t_first = max(t_first, bk.t_open + 12)
    for f in FRAMES:
        if f < t_first:
            continue
        rate = 0.1 + 0.3 * wind(f) + 0.2 * ss((f - BEAT2 - 6) / 8)  # clearly visible riffle from beat 2
        if bk.mode == "hero" and f > HERO_ARRIVE - 12:
            rate = 0.42  # fast riffle at the lens
        if bk.mode == "hero" and f > CUT + BP.RIFFLE_LAST:
            rate = 0.0  # book portal: the last flip lands before the push-in brings the book to the lens
        if bk.mode != "hero" and f > bk.t_end:
            rate = 0.0
        acc += rate
        if acc >= 1.0:
            acc -= 1.0
            flips.append((f, max(5, round(11 - 5 * wind(f))) if not (bk.mode == "hero" and f > HERO_ARRIVE - 12) else 8))
    return flips


for ki, bk in enumerate(BOOKS):
    flips = flip_schedule(bk, ki)
    slot_free = [F0] * PAGE_SLOTS
    alpha = [[None] * len(FRAMES) for _ in range(PAGE_SLOTS)]
    bend = [[0.0] * len(FRAMES) for _ in range(PAGE_SLOTS)]
    vis = [[False] * len(FRAMES) for _ in range(PAGE_SLOTS)]
    n_done = 0
    for (s0, dur) in flips:
        k = min(range(PAGE_SLOTS), key=lambda i: slot_free[i])
        if slot_free[k] > s0:
            continue
        slot_free[k] = s0 + dur + 1
        n_done += 1
        ph = rb.uniform(0, 2 * math.pi)
        B = math.radians(rb.uniform(60, 95))
        for f in range(s0, min(F1, s0 + dur) + 1):
            i = f - F0
            u = (f - s0) / dur
            tr, tl = bk.TH[f]
            e = C.ease_in_out_sine(u)
            alpha[k][i] = tr + ((math.pi - tl) - tr) * e
            fl = math.radians(22) * wind(f) * math.sin(2 * math.pi * f / 5.3 + ph)
            bend[k][i] = (-B * (0.6 + 0.4 * wind(f)) + fl) * math.sin(math.pi * u)
            vis[k][i] = f < HERO_HIDE or bk.mode != "hero"
    bk.n_flips = n_done
    bk.first_flip = flips[0][0] if flips else None
    for k, (ph_ob, pg, bmod) in enumerate(bk.pages):
        rot = [-(a if a is not None else bk.TH[f][0]) for f, a in zip(FRAMES, alpha[k])]
        fc_bake(ph_ob, "rotation_euler", FRAMES, rot, index=1)
        fc_bake(pg, f'modifiers["{bmod.name}"].angle', FRAMES, bend[k])
        bake_visibility(pg, FRAMES, vis[k])
    if bk.first_flip:
        EVENTS.append(dict(frame=bk.first_flip, kind="riffle_start", book=bk.key))
    fc_bake(bk.hinge["R"], "rotation_euler", FRAMES, [-bk.TH[f][0] for f in FRAMES], index=1)
    fc_bake(bk.hinge["L"], "rotation_euler", FRAMES, [bk.TH[f][1] for f in FRAMES], index=1)
    sp_ins = bk.spine_mod.properties.inputs
    fc_bake(bk.spine, getattr(sp_ins, SPINE_IDS["start"]).path_from_id("value"), FRAMES, [-math.pi / 2 - bk.TH[f][1] for f in FRAMES])
    fc_bake(bk.spine, getattr(sp_ins, SPINE_IDS["sweep"]).path_from_id("value"), FRAMES,
            [max(math.radians(2), bk.TH[f][0] + bk.TH[f][1]) for f in FRAMES])
    bake_matrix(bk.root, FRAMES, [bk.M[f] for f in FRAMES])
    if bk.mode != "hero":
        for ob in [bk.root] + list(bk.root.children_recursive):
            if ob.type == "MESH":
                bake_visibility(ob, FRAMES, [f <= bk.t_end for f in FRAMES])
    else:  # book portal: hidden once the lens has passed through its page (the page sheets are keyed above)
        for ob in [bk.root] + list(bk.root.children_recursive):
            if ob.type == "MESH" and "_page" not in ob.name.replace("_pageblock", ""):
                bake_visibility(ob, FRAMES, [f < HERO_HIDE for f in FRAMES])

# static closed books: the front cover lifts and flaps in the wind (never below closed)
for bk in STATIC:
    t0 = BEAT2 + 8 + rb.randint(0, 10)

    def flap(f, bk=bk, t0=t0):
        g = ss((f - t0) / 14)
        return g * (math.radians(6) + math.radians(16) * wind(f)) * (0.55 + 0.45 * math.sin(0.43 * f + bk.phase))

    fc_bake(bk.hinge["R"], "rotation_euler", FRAMES, [-(math.pi - flap(f)) for f in FRAMES], index=1)
    sp_ins = bk.spine_mod.properties.inputs
    fc_bake(bk.spine, getattr(sp_ins, SPINE_IDS["sweep"]).path_from_id("value"), FRAMES, [math.pi - flap(f) for f in FRAMES])
    EVENTS.append(dict(frame=t0, kind="cover_flap_start", book=bk.key))

# --------------------------------------------------------------------------- loose pages (peel off and join the vortex)
LOOSE = []
rl = random.Random(77)


def book_flying(bk, f):
    return bk.mode != "hero" and bk.t_lift + 18 <= f < bk.t_end - 14


def spawn_matrix(bk, f):
    tr, _ = bk.TH[f]
    return bk.M[f] @ Matrix.Translation((0, 0, DELTA + 0.0012)) @ ry(-tr) @ Matrix.Rotation(math.radians(90), 4, "X")


def tumble_quat(normal, f, ph, spin_rate):
    q = basis_quat(normal, Vector((math.sin(ph), math.cos(ph), 0.4)))
    return q @ Quaternion((0, 0, 1), spin_rate * f + ph)


def make_loose(idx, bk, ts, path_fn, t_end, W, H):
    me = bpy.data.meshes.new(f"LOOSE_{idx:02d}")
    PW.page_sheet_bm(W, H, nx=20, nz=2).to_mesh(me)
    me.materials.append(M_paper)
    ob = bpy.data.objects.new(f"LOOSE_{idx:02d}", me)
    books_coll.objects.link(ob)
    bmod = PW.add_bend(ob)
    M0 = spawn_matrix(bk, ts)
    c_local = Vector((W / 2, 0, 0))
    q0 = M0.to_quaternion()
    ph = rl.uniform(0, 2 * math.pi)
    spin_rate = rl.uniform(-0.09, 0.09)
    fq, famp = rl.uniform(1 / 9, 1 / 5.5), math.radians(rl.uniform(45, 95))
    mats, bends, vis = [], [], []
    for f in FRAMES:
        ff = max(f, ts)
        c = path_fn(ff)
        to_cam = (CAM_P[f] - c).normalized()
        jit = Vector((math.sin(0.17 * ff + ph), math.cos(0.13 * ff + 2 * ph), 0.5 * math.sin(0.11 * ff))) * 0.6
        q_t = tumble_quat((to_cam + jit).normalized(), ff, ph, spin_rate) @ Quaternion((1, 0, 0), math.pi / 2)
        w = ssr((ff - ts) / 14)
        if q0.dot(q_t) < 0:
            q_t.negate()
        q = q0.slerp(q_t, w)
        mats.append(Matrix.Translation(c) @ q.to_matrix().to_4x4() @ Matrix.Translation(-c_local))
        bends.append((famp * math.sin(2 * math.pi * fq * ff + ph) - math.radians(35)) * ss((ff - ts) / 6))
        vis.append(ts <= f <= t_end)
    bake_matrix(ob, FRAMES, mats)
    fc_bake(ob, f'modifiers["{bmod.name}"].angle', FRAMES, bends)
    bake_visibility(ob, FRAMES, vis)
    LOOSE.append(dict(ob=ob, mats=mats, bends=bends, vis=vis, W=W, H=H, ts=ts, t_end=t_end, book=bk.key))


stream_times = []
t = 806.0
while t < 852:
    stream_times.append(int(t))
    t += 3.4 - 1.6 * wind(int(t))
idx = 0
for ts in stream_times:
    cands = [bk for bk in BOOKS if book_flying(bk, ts)]
    if not cands:
        continue
    bk = rl.choice(cands)
    W, H = bk.W - 0.004, bk.H - 0.006
    p0 = spawn_matrix(bk, ts) @ Vector((W / 2, 0, 0))
    dur = rl.randint(24, 32)
    pts, t_end = spiral_path(ts + 4, p0 + bk.path.vel(ts) * 4, rl.uniform(0.35, 0.7), rl.uniform(0.85, 1.35), dur, open_near=False)
    pth = Path([(ts, p0)] + pts, v0=bk.path.vel(ts))
    t_hide = next((f for f in range(ts + 4, min(F1, t_end) + 1) if to_cam_space(f, pth(f)).z < -0.15), min(F1, t_end))
    make_loose(idx, bk, ts, pth, min(t_hide, 880), W, H)
    idx += 1
N_STREAM = idx
if LOOSE:
    EVENTS.append(dict(frame=min(L["ts"] for L in LOOSE), kind="loose_pages_start"))

# loose sheets on the teacher's desk: the breeze lifts them one after another (beat 2), they flutter up and join the vortex
PAPERS = []
rp = random.Random(31)
PW_A4, PH_A4 = 0.21, 0.297
M_sheet = paper_material("S04_worksheet")
for k in range(5):
    c0 = Vector((4.13 + 0.025 * k + rp.uniform(-0.01, 0.01), 7.52 + rp.uniform(-0.02, 0.02), TD_H + 0.0007 * (k + 1)))
    yaw = math.radians(rp.uniform(-14, 14))
    t0 = BEAT2 + 6 + 5 * (4 - k)  # the top sheet goes first
    up1 = c0 + Vector((0.03, -0.03, 0.16))
    up2 = c0 + Vector((0.18 + 0.06 * k, -0.32 - 0.05 * k, 0.62 + 0.07 * k))
    sp_pts, t_end = spiral_path(t0 + 30, up2 + Vector((0.08, -0.1, 0.12)), rp.uniform(0.35, 0.6), rp.uniform(0.9, 1.2), 44, open_near=False)
    pth = Path([(t0, c0), (t0 + 9, up1), (t0 + 24, up2)] + sp_pts, v0=Vector((0, 0, 0)))
    t_hide = next((f for f in range(t0 + 30, min(F1, t_end) + 1) if to_cam_space(f, pth(f)).z < -0.15), min(F1, t_end))
    me = bpy.data.meshes.new(f"DESK_SHEET_{k}")
    PW.page_sheet_bm(PW_A4, PH_A4, nx=20, nz=4).to_mesh(me)
    me.materials.append(M_sheet)
    ob = bpy.data.objects.new(f"DESK_SHEET_{k}", me)
    books_coll.objects.link(ob)
    bmod = PW.add_bend(ob)
    q_flat = (Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X")).to_quaternion()
    c_local = Vector((PW_A4 / 2, 0, 0))
    ph = rp.uniform(0, 2 * math.pi)
    spin = rp.uniform(-0.08, 0.08)
    mats, bends, vis = [], [], []
    for f in FRAMES:
        ff = max(f, t0)
        c = pth(ff)
        to_cam = (CAM_P[f] - c).normalized()
        jit = Vector((math.sin(0.17 * ff + ph), math.cos(0.13 * ff + 2 * ph), 0.5 * math.sin(0.11 * ff))) * 0.7
        q_t = tumble_quat((to_cam + jit).normalized(), ff, ph, spin) @ Quaternion((1, 0, 0), math.pi / 2)
        if q_flat.dot(q_t) < 0:
            q_t.negate()
        q = q_flat.slerp(q_t, ssr((ff - t0 - 2) / 16))
        mats.append(Matrix.Translation(c) @ q.to_matrix().to_4x4() @ Matrix.Translation(-c_local))
        lift = ss((ff - t0 + 3) / 5)  # the free edge curls up first, then the sheet flutters
        bends.append(-math.radians(30) * lift + math.radians(55) * math.sin(0.55 * ff + ph) * ss((ff - t0 - 4) / 8))
        vis.append(f <= t_hide)
    bake_matrix(ob, FRAMES, mats)
    fc_bake(ob, f'modifiers["{bmod.name}"].angle', FRAMES, bends)
    bake_visibility(ob, FRAMES, vis)
    LOOSE.append(dict(ob=ob, mats=mats, bends=bends, vis=vis, W=PW_A4, H=PH_A4, ts=t0 + 4, t_end=t_hide, book="desk"))
    PAPERS.append(ob)
    EVENTS.append(dict(frame=t0, kind="desk_sheet_lifts", book=f"sheet{k}"))
obstacle("desk_sheets_rest", 4.0, 4.4, 7.32, 7.72, TD_H, TD_H + 0.01)

# --------------------------------------------------------------------------- the book portal (B, user decision 2026-11-30)
HERO = next(bk for bk in BOOKS if bk.mode == "hero")
P_FRAMES = list(range(CUT + BP.GLOW0, F1 + 1))  # 872–899: everything below is hidden / zero before
PORTAL_GOLD = (1.0, 0.50, 0.14, 1.0)
PAGE_EMIT = 1.7  # page glow at glow = 1 (gold, print still visible under AgX at EXPOSURE)


def glow_copy(src, name, k_print):
    """Copy of a paper material + emission (print colour × gold × keyed strength): the pages lit from inside."""
    m = src.copy()
    m.name = name
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    surf = out.inputs["Surface"].links[0].from_socket
    dif = next(n for n in nt.nodes if n.type == "BSDF_DIFFUSE")
    col_src = dif.inputs["Color"].links[0].from_socket
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs["Factor"].default_value = k_print
    mul.inputs["A"].default_value = PORTAL_GOLD
    nt.links.new(col_src, mul.inputs["B"])
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mul.outputs["Result"], em.inputs["Color"])
    gv = nt.nodes.new("ShaderNodeValue")
    gv.name = gv.label = "portal_glow"
    nt.links.new(gv.outputs[0], em.inputs["Strength"])
    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(surf, add.inputs[0])
    nt.links.new(em.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs["Surface"])
    fc_bake(nt, 'nodes["portal_glow"].outputs[0].default_value', P_FRAMES, [PAGE_EMIT * BP.glow(f - CUT) for f in P_FRAMES])
    return m


M_paper_glow = glow_copy(M_paper, "S04_paper_portal", 0.85)
M_block_glow = glow_copy(M_block, "S04_page_block_portal", 0.7)
for ob in HERO.root.children_recursive:
    if ob.type == "MESH" and ob.data.materials:
        if ob.data.materials[0] == M_paper:
            ob.data.materials[0] = M_paper_glow
        elif ob.data.materials[0] == M_block:
            ob.data.materials[0] = M_block_glow
P_VIS = [CUT + BP.GLOW0 <= f < HERO_HIDE for f in P_FRAMES]


def portal_light(name, kind, loc, rot, energy, **kw):
    ld = bpy.data.lights.new(name, kind)
    ld.color = PORTAL_GOLD[:3]
    ld.volume_factor = 1.0
    for k_, v_ in kw.items():
        setattr(ld, k_, v_)
    lo = bpy.data.objects.new(name, ld)
    lo.parent = HERO.root
    lo.location = loc
    lo.rotation_euler = rot
    books_coll.objects.link(lo)
    fc_bake(ld, "energy", P_FRAMES, [energy * BP.glow(f - CUT) for f in P_FRAMES])
    bake_visibility(lo, P_FRAMES, P_VIS)
    return lo


# the light inside the book: at the gutter, just above the pages (lights them, shines out toward the lens; the flipping
# pages cut it into shafts) + behind the book toward the lens (backlights the thin pages, rays around the edges)
portal_light("S04_portal_gutter", "POINT", (0.0, 0.0, 0.045), (0, 0, 0), 2.2, shadow_soft_size=0.012)
portal_light("S04_portal_back", "SPOT", (0.0, 0.0, -0.16), (math.pi, 0, 0), 45.0, shadow_soft_size=0.03,
             spot_size=math.radians(150), spot_blend=0.7)

# local haze in front of the lens: makes the rays visible (camera space, 0.04 … 1.3 m), only while the light bursts
ph_m = bpy.data.materials.new("S04_portal_haze")
ph_m.node_tree.nodes.clear()
_pvh = ph_m.node_tree.nodes.new("ShaderNodeVolumePrincipled")
_pvh.inputs["Color"].default_value = (1.0, 0.93, 0.82, 1)
_pvh.inputs["Anisotropy"].default_value = 0.55
_pvo = ph_m.node_tree.nodes.new("ShaderNodeOutputMaterial")
ph_m.node_tree.links.new(_pvh.outputs[0], _pvo.inputs["Volume"])
fc_bake(ph_m.node_tree, f'nodes["{_pvh.name}"].inputs[2].default_value', P_FRAMES,
        [0.22 * ss((f - CUT - BP.GLOW0) / 10) * (1 - ss((f - CUT - BP.CROSS + 5) / 5)) for f in P_FRAMES])
assert _pvh.inputs[2].name == "Density", _pvh.inputs[2].name
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1.0)
phz = new_obj("S04_portal_haze", bm, [ph_m], parent=cam, coll=books_coll)
phz.location = (0.0, 0.0, -0.67)
phz.scale = (1.1, 0.7, 1.26)
phz.visible_shadow = False
bake_visibility(phz, P_FRAMES, P_VIS)

# volumetric light shafts bursting out from between the pages: thin emissive volume wedges fanning out of the gutter
# toward the lens (real 3D volumes in book space; strength keyed per shaft, so they flicker as the pages riffle)
SHAFT_L = 0.62
sh_m = bpy.data.materials.new("S04_portal_shaft")
sh_m.node_tree.nodes.clear()
_sb = NB(sh_m.node_tree)
_stc = _sb.N.new("ShaderNodeTexCoord")
_ssep = _sb.N.new("ShaderNodeSeparateXYZ")
_sb.link(_stc.outputs["Object"], _ssep.inputs[0])
_sz = _sb.m("DIVIDE", _ssep.outputs["Z"], SHAFT_L)  # 0 at the gutter … 1 at the end
_sfall = _sb.m("POWER", _sb.m("SUBTRACT", 1.0, _sz, clamp=True), 1.6)
_snz = _sb.N.new("ShaderNodeTexNoise")
_snz.inputs["Scale"].default_value = 9.0
_snz.inputs["Detail"].default_value = 2.0
_sb.link(_stc.outputs["Object"], _snz.inputs["Vector"])
_sstr = _sb.N.new("ShaderNodeAttribute")  # per-object keyed strength (custom property "shaft")
_sstr.attribute_type = "OBJECT"
_sstr.attribute_name = "shaft"
_semit = _sb.m("MULTIPLY", _sb.m("MULTIPLY", _sfall, _sb.m("ADD", 0.55, _snz.outputs["Fac"])), _sstr.outputs["Fac"])
_svol = _sb.N.new("ShaderNodeVolumePrincipled")
_svol.inputs["Density"].default_value = 0.0
_svol.inputs["Emission Color"].default_value = (1.0, 0.46, 0.10, 1)
_sb.link(_semit, _svol.inputs["Emission Strength"])
_sout = _sb.N.new("ShaderNodeOutputMaterial")
_sb.link(_svol.outputs[0], _sout.inputs["Volume"])
rsh = random.Random(881)
SHAFTS = []
for i in range(22):
    # a sunburst seen from the side: rays radiate from the gutter across the pages and past the book's edges,
    # rising a little toward the lens (book space: x across the pages, y along the spine, z toward the lens)
    th = 2 * math.pi * (i + rsh.uniform(-0.35, 0.35)) / 22
    y0 = rsh.uniform(-0.06, 0.06)
    ray_dir = Vector((math.cos(th), 0.85 * math.sin(th), rsh.uniform(0.5, 0.95))).normalized()
    w0, w1 = rsh.uniform(0.002, 0.004), rsh.uniform(0.014, 0.03)
    bm = bmesh.new()
    base = [bm.verts.new((sx * w0, sy * w0 * 0.6, 0.0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    top = [bm.verts.new((sx * w1, sy * w1 * 0.5, SHAFT_L)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    bm.faces.new(list(reversed(base)))
    bm.faces.new(top)
    for k in range(4):
        bm.faces.new((base[k], base[(k + 1) % 4], top[(k + 1) % 4], top[k]))
    bm.normal_update()
    sh = new_obj(f"S04_portal_shaft{i:02d}", bm, [sh_m], parent=HERO.root, coll=books_coll)
    sh.location = (0.0, y0, 0.006)
    sh.rotation_mode = "QUATERNION"
    sh.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(ray_dir)
    sh.visible_shadow = False
    ph_s, rate_s, amp = rsh.uniform(0, 6.3), rsh.uniform(0.35, 0.8), rsh.uniform(450.0, 1000.0)
    sh["shaft"] = 0.0
    fc_bake(sh, '["shaft"]', P_FRAMES, [amp * BP.glow(f - CUT) * ss((f - CUT - BP.BURST + 3) / 6)
                                       * (0.55 + 0.45 * math.sin(rate_s * f + ph_s)) * (1 - ss((f - HERO_HIDE + 6) / 5))
                                       for f in P_FRAMES])
    bake_visibility(sh, P_FRAMES, [CUT + BP.BURST - 3 <= f < HERO_HIDE for f in P_FRAMES])
    SHAFTS.append(sh)

# burst sparks: glowing beads shed from the pages toward the lens (book space → world), 880–892
rs_ = random.Random(880)
BURST_SPARKS = []
for i in range(110):
    ts = rs_.uniform(CUT + BP.BURST - 4, CUT + BP.CROSS - 3)
    p0 = Vector((rs_.uniform(-0.13, 0.13), rs_.uniform(-0.095, 0.095), 0.006))
    vel = Vector((p0.x * rs_.uniform(0.05, 0.12), p0.y * rs_.uniform(0.05, 0.12), rs_.uniform(0.010, 0.026)))
    life = rs_.uniform(9, 15)
    size = rs_.uniform(0.0016, 0.0034)
    ph_ = rs_.uniform(0, 6.3)
    ob = bpy.data.objects.new(f"S04_portal_burst{i:02d}", BP.spark_mesh())
    ob.data.materials.append(BP.spark_material())
    ob.visible_shadow = False
    books_coll.objects.link(ob)
    mats_, vis_ = [], []
    for f in P_FRAMES:
        age = max(0.0, f - ts)
        drag = (1 - math.exp(-age / 7)) * 7  # slows down a little as it leaves the page
        wob = Vector((0.004 * math.sin(0.5 * age + ph_), 0.004 * math.cos(0.45 * age + ph_), 0.0)) * min(1.0, age / 4)
        w = HERO.M[f] @ (p0 + vel * drag + wob)
        s_ = max(1e-5, size * ss(age / 2) * (1 - ss((age - life + 4) / 4)))
        mats_.append(Matrix.LocRotScale(w, Quaternion(), Vector((s_, s_, s_))))
        vis_.append(ts <= f <= ts + life and f < HERO_HIDE and to_cam_space(f, w).z > 0.04)
    bake_matrix(ob, P_FRAMES, mats_)
    for j in range(3):
        fc_bake(ob, "scale", P_FRAMES, [m.to_scale()[j] for m in mats_], index=j)
    bake_visibility(ob, P_FRAMES, vis_)
    BURST_SPARKS.append(ob)

PORTAL = BP.build(cam, books_coll, P_FRAMES + [F1 + 1, F1 + 2, F1 + 3], cut=CUT)  # keyed past the cut: full motion blur on 899
BP.key_look(sc, cam, P_FRAMES, cut=CUT)
EVENTS += [dict(frame=CUT + BP.GLOW0, kind="portal_pages_glow"), dict(frame=CUT + BP.BURST, kind="portal_light_burst"),
           dict(frame=CUT + BP.PUSH0, kind="portal_push_in"), dict(frame=HERO_HIDE, kind="portal_enter_book"),
           dict(frame=HERO_HIDE, kind="portal_tunnel_start", until=CUT + BP.OPEN1)]


def focus_dist(f):
    d = 7.6  # beat 1: the board
    d += (4.4 - 7.6) * ssr((f - 742) / 30)  # beat 2: window, desks
    d += (2.6 - 4.4) * ssr((f - 800) / 34)  # beat 3: the vortex
    hero = next(bk for bk in BOOKS if bk.mode == "hero")
    dh = max(0.03, to_cam_space(f, hero.path(f)).z - 0.01)
    return d + (dh - d) * ssr((f - 846) / 18)  # rack to the hero book (macro)


fpos = [CAM_P[f] + cam_dir(f) * focus_dist(f) for f in FRAMES]
for i in range(3):
    fc_bake(focus, "location", FRAMES, [p[i] for p in fpos], index=i)

# bunting sway (still in beat 1)
for hg, q0, ph in FLAGS:
    vals = []
    for f in FRAMES:
        cw = curtain_wind(f)
        a = (math.radians(4) + math.radians(20) * cw) * math.sin(0.37 * f + ph) * ss((f - BEAT2 - 2) / 10)
        vals.append(q0 @ Quaternion((1, 0, 0), a + math.radians(14) * cw))  # blown away from the window side
    for i in range(4):
        fc_bake(hg, "rotation_quaternion", FRAMES, [q[i] for q in vals], index=i)

EVENTS += [dict(frame=BEAT2, kind="window_swings_open"), dict(frame=BEAT2 + 4, kind="curtains_billow_start"),
           dict(frame=BEAT2 + 4, kind="dust_swirl_start")]

# --------------------------------------------------------------------------- clearance checks


def aabb_dist(p, b):
    x0, x1, y0, y1, z0, z1 = b
    dx = max(x0 - p.x, 0, p.x - x1)
    dy = max(y0 - p.y, 0, p.y - y1)
    dz = max(z0 - p.z, 0, p.z - z1)
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def book_points(bk, f):
    tr, tl = bk.TH[f]
    return [bk.M[f] @ p for p in bk.half_points("R", tr) + bk.half_points("L", tl)]


def inside_book(bk, f, p, margin=0.004):
    """Is world point p inside the open book's volume (the V between the covers, incl. boards)?"""
    q = bk.M[f].inverted() @ p
    if abs(q.y) > bk.H / 2 + OVH + margin:
        return False
    r = math.hypot(q.x, q.z)
    if r > bk.W + OVH + margin:
        return False
    tr, tl = bk.TH[f]
    a = math.atan2(q.z, q.x)
    lo = tr - math.atan2(bk.h + margin, max(r, 1e-3))
    hi = math.pi - tl + math.atan2(bk.h + margin, max(r, 1e-3))
    if a < -math.pi / 2:
        a += 2 * math.pi
    return lo <= a <= hi


report = dict(book_book=[], book_room=[], book_resting=[], book_camera=[], page_camera=[], page_room=[],
              hero_flip_camera=[], hero_crossing=[], portal_occluders=[])
for bk in BOOKS:
    for f in FRAMES:
        if f > bk.t_end or f < bk.t_lift:
            continue
        airborne = f >= bk.t_lift + 8
        pts = book_points(bk, f)
        for p in pts:
            if not (0.02 < p.x < RW - 0.02 and 0.02 < p.y < RD - 0.02 and 0.0 <= p.z < RH - 0.02):
                report["book_room"].append((bk.key, f, "walls/floor/ceiling", tuple(round(c, 2) for c in p)))
                break
        if airborne:
            for name, b in OBSTACLES:
                if name.startswith("static_") or True:
                    d = min(aabb_dist(p, b) for p in pts)
                    if d < 0.01:
                        report["book_room"].append((bk.key, f, name, round(d, 3)))
            for other in BOOKS:
                if other is not bk and f < other.t_lift and min(aabb_dist(p, other.rest_box) for p in pts) < 0.01:
                    report["book_resting"].append((bk.key, other.key, f))
        dcam = min((p - CAM_P[f]).length for p in pts)
        if bk.mode == "hero" and f >= CUT + BP.PUSH0:
            continue  # the deliberate push into the book (checked below: hero_flip_camera, hero_crossing)
        if dcam < 0.12:
            report["book_camera"].append((bk.key, f, round(dcam, 3)))
for i, a in enumerate(BOOKS):
    for b in BOOKS[i + 1:]:
        for f in FRAMES:
            if f < max(a.t_lift, b.t_lift) or f > min(a.t_end, b.t_end):
                continue
            d = (a.M[f].translation - b.M[f].translation).length
            if d < a.r + b.r:
                pa, pb = book_points(a, f), book_points(b, f)
                ax = (b.M[f].translation - a.M[f].translation).normalized()
                if max(p.dot(ax) for p in pa) > min(p.dot(ax) for p in pb):
                    report["book_book"].append((a.key, b.key, f, round(d, 3)))
for L in LOOSE:
    W, H = L["W"], L["H"]
    corners = [Vector((x, 0, z)) for x in (0, W / 2, W) for z in (-H / 2, 0, H / 2)]
    for f, m, v in zip(FRAMES, L["mats"], L["vis"]):
        if not v:
            continue
        pts = [m @ c for c in corners]
        dc = min((p - CAM_P[f]).length for p in pts)
        if dc < 0.05:
            report["page_camera"].append((L["ob"].name, f, round(dc, 3)))
        for p in pts:
            if not (0.01 < p.x < RW - 0.01 and 0.01 < p.y < RD - 0.01 and 0.01 < p.z < RH - 0.01):
                report["page_room"].append((L["ob"].name, f, "room", tuple(round(c, 2) for c in p)))
                break
        if f > L["ts"] + 6:
            for name, b in OBSTACLES:
                if min(aabb_dist(p, b) for p in pts) < 0.005:
                    report["page_room"].append((L["ob"].name, f, name))
                    break
# book portal: (1) no flipping hero page comes near the lens; (2) the lens enters through the middle of the right page;
# (3) nothing of the room is in front of the tunnel walls on the tunnel frames (they must render like scene 5's)
for f in range(HERO_ARRIVE, HERO_HIDE):
    sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    for ph_ob, pg, bmod in HERO.pages:
        if pg.hide_render:
            continue
        pe = pg.evaluated_get(dg)
        me_e = pe.to_mesh()
        dmin = min((pe.matrix_world @ v.co - CAM_P[f]).length for v in me_e.vertices)
        pe.to_mesh_clear()
        if dmin < 0.05:
            report["hero_flip_camera"].append((f, pg.name, round(dmin, 3)))
lens_before = HERO.M[HERO_HIDE - 1].inverted() @ CAM_P[HERO_HIDE - 1]  # right page spans x 0 … W in book space
if not (0.02 < lens_before.x < HERO.W - 0.02 and abs(lens_before.y) < HERO.H / 2 - 0.02 and lens_before.z > 0):
    report["hero_crossing"].append(("before", tuple(round(c, 3) for c in lens_before)))
lens_after = HERO.M[HERO_HIDE].inverted() @ CAM_P[HERO_HIDE]
if not (0.02 < lens_after.x < HERO.W - 0.02 and abs(lens_after.y) < HERO.H / 2 - 0.02 and lens_after.z < 0.004):
    report["hero_crossing"].append(("after", tuple(round(c, 3) for c in lens_after)))
print("HERO_CROSSING lens in book space at", HERO_HIDE - 1, tuple(round(c, 3) for c in lens_before), "and", HERO_HIDE,
      tuple(round(c, 3) for c in lens_after))
for f in range(HERO_HIDE, F1 + 1):
    sc.frame_set(f)
    for bk in BOOKS:
        if bk.mode == "hero" or f > bk.t_end:
            continue
        c = to_cam_space(f, bk.M[f].translation)
        if -0.3 < c.z < 4.5:
            report["portal_occluders"].append((f, bk.key, round(c.z, 3)))
    for L_ in LOOSE:
        if L_["vis"][f - F0]:
            c = to_cam_space(f, L_["mats"][f - F0].translation)
            if -0.3 < c.z < 4.5:
                report["portal_occluders"].append((f, L_["ob"].name, round(c.z, 3)))

print("CLEARANCE_REPORT")
for k, v in report.items():
    print(f"  {k}: {len(v)} issue(s)", v[:12])

# --------------------------------------------------------------------------- render look: motion blur, glare, probes
sc.render.use_motion_blur = True
sc.render.motion_blur_shutter = 0.5
for prop, val in (("motion_blur_steps", 1), ("motion_blur_position", "CENTER")):
    try:
        setattr(sc.eevee if hasattr(sc.eevee, prop) else sc.render, prop, val)
    except (AttributeError, TypeError):
        pass

ng = bpy.data.node_groups.new("S04_COMPOSITE", "CompositorNodeTree")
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
go_ = ng.nodes.new("NodeGroupOutput")
ng.links.new(rl_.outputs["Image"], gl_.inputs["Image"])
ng.links.new(gl_.outputs[0], go_.inputs[0])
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
if not FAST:
    sc.frame_set(700)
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
EVENTS_JSON.write_text(json.dumps(dict(scene=SCENE_ID, beats=dict(beat1=F0, beat2=BEAT2, beat3=BEAT3, portal_glow=CUT + BP.GLOW0, portal_burst=CUT + BP.BURST,
                                                 portal_push=CUT + BP.PUSH0, portal_enter=HERO_HIDE),
                                       events=EVENTS, books={bk.key: dict(
    mode=bk.mode, t_lift=bk.t_lift, t_end=bk.t_end, t_pass=getattr(bk, "t_pass", None), flips=bk.n_flips,
    first_flip=bk.first_flip, size=[bk.W, bk.H, bk.tb], cover=bk.cover) for bk in BOOKS},
    static_books=[bk.key for bk in STATIC], loose_pages=len(LOOSE),
    clearance={k: len(v) for k, v in report.items()}), indent=1), encoding="utf-8")
print("EVENTS", EVENTS_JSON, len(EVENTS))
sc.camera = cam
sc.frame_set(F0)
sc["s04_notes"] = ("ENTRY C 660–666 (iris 660–677); beats 660/745/780; EXIT B book portal: glow 872, burst 880, push 884, "
                   "enter 895, tunnel 895–899 (common/book_portal.py). Events: renders/_s04/events.json")
print("saved", C.save_scene(SCENE_ID))
