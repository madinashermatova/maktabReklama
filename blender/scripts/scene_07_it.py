"""Scene 7 — "IT & Programming Room" (film frames 1350–1604, 8.5 s) → blender/scenes/s07_it.blend

    tools/py.sh tools/s07_textures.py            # first: board sequence + static textures
    "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --python blender/scripts/scene_07_it.py

User brief 2026-12-09 (decisions the same day: no caption; text only on the smart board, the "</>" sign and the two
posters; the board code names the school as ZIYO YOG’DUSI with U+2019; the entry starts from the scene-6 darkness;
the wall dive ends forward-AND-DOWN in a navy streak frame; one deterministic decaying jolt on the relay clunk).

Beats (local frame → film frame):
  0–18    (1350–1368) ENTRY X: out of the scene-6 vortex darkness an iris opens on the DARK room — dim but legible
          (revision 2026-12-10): cool navy fill, a cool daylight wash through the blinds (slatted light on the floor
          and desks), monitors in standby (dim glow + power LED), LED strips + "</>" sign low, a cool rim on the desk
          edges and chair backs. The camera drifts forward ~3 % for the whole scene.
  18–60   (1368–1410) faulty LED driver: the ceiling tiles flicker in seeded bursts (≤ 45 % of the final level,
          ≤ 3 bright pulses / s, no full-frame flash); one downlight sparks at 1392 and drops a few sparks.
  60      (1410) relay CLUNK → engine-like power-up: tiles light front → back, second-order response (≈ 110 %
          overshoot, settles), warm-gold; LED strips + sign ramp up, rack LEDs start blinking; one decaying jolt.
  72–102  (1422–1452) the 13 monitors boot one by one (navy → boot glow → code-editor UI), cyan light pools,
          keyboard backlights wake.
  96–160  (1446–1510) the smart board wakes as a glowing AI screen (gold edge; glass gradient, grid, shimmer, orb,
          neural-network graph, waveform, chips), the code is typed into a frosted panel, the output panel slides up
          (image sequence from tools/s07_textures.py on the board's emission, 1448–1604).
  160–210 (1510–1560) the code melts as a thick heavy liquid (revision 2026-12-10): sag 1510–1522, flow 1522–1546
          (rivulets with bulbous fronts, merging), drip 1546–1560 (board empty). In 3D (metaballs, blender/cache/s07/
          board/streams.json): the liquid bulges over the board's lower lip, heavy drops stretch, neck and detach,
          fall, land with a soft splash and build a thick glossy puddle that keeps spreading; three rivulets run down
          the wall below the board (image sequence on a wall overlay).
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
EXPOSURE = 0.35  # v3: darker, contrasty (screens are the key); camera-space veils are compensated (hand-off frames unchanged)
VEIL_GAIN = 2.0 ** -EXPOSURE

# --------------------------------------------------------------------------- beats (film frames)
L = lambda k: F0 + k  # noqa: E731  local → film
IRIS1 = L(12)  # revision 2026-12-10: the iris opens faster (the room reads sooner)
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
wb.inputs["Base Color"].default_value = C.hex_rgba("#0E1530")  # v3: deep navy-charcoal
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


def seq_image(path):
    """Image sequence by path; the file need not exist yet (the generator may still be writing the frames)."""
    im = bpy.data.images.new(Path(path).name, 8, 8)
    im.source = "SEQUENCE"
    im.filepath = str(path)
    im.colorspace_settings.name = "sRGB"
    return im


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
br.inputs["Color1"].default_value = hexc("#11151F")  # v3: dark, slightly reflective (mirrors the board, monitors, LEDs)
br.inputs["Color2"].default_value = hexc("#141A27")
br.inputs["Mortar"].default_value = hexc("#07090D")
grain = nb.noise(tc.outputs["Object"], 18.0, 6.0, 0.6)
nt.links.new(nb.mix(0.12, br.outputs["Color"], grain, "OVERLAY"), b.inputs["Base Color"])
nt.links.new(nb.m("ADD", 0.07, nb.m("MULTIPLY", nb.noise(tc.outputs["Object"], 3.0, 3.0, 0.5), 0.1)), b.inputs["Roughness"])
K.bsdf_set(b, coat=0.6, coat_rough=0.05)
M_floor = m

M_acoustic, nt, b = K.new_material("S07_acoustic_navy")  # v3: deep navy-charcoal + faint cyan circuit traces (PCB lines)
b.inputs["Base Color"].default_value = hexc("#0F1C3E")
K.bsdf_set(b, rough=0.9)
nb = NB(nt)
tc = nt.nodes.new("ShaderNodeTexCoord")
pw_ = nb.sep(tc.outputs["Object"])  # the panels object sits at the origin: object = world coordinates
tr_t = nt.nodes.new("ShaderNodeTexImage")
tr_t.image = img(TEX / "circuit_traces.png", "Non-Color")
nt.links.new(nb.comb(nb.m("DIVIDE", pw_[0], RW), nb.m("DIVIDE", pw_[2], RH), 0.0), tr_t.inputs["Vector"])
b.inputs["Emission Color"].default_value = hexc(CYAN)
nt.links.new(nb.m("MULTIPLY", nb.m("MULTIPLY", tr_t.outputs["Color"], nb.attr("circ")), 0.22), b.inputs["Emission Strength"])  # ≈ 10–15 % of the LED strips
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
WARM = C.kelvin_rgba(5600)  # v3 (user 2026-12-10): dimmed, cooler white ceiling light (≈ 5600 K); the screens are the key
TILES = []
for ix in range(3):
    for iy in range(3):
        org = Vector((ix * 3.0, iy * 3.0, RH))
        panel = bpy.data.objects.new(f"ceiling_{ix}{iy}", cp_src.data)
        panel.location = org
        ROOM.objects.link(panel)
        for slot in panel.material_slots:  # v3 fix (scene 7 only): a darker local copy of the kit ceiling material
            slot.link = "OBJECT"
        for i, mm in enumerate(cp_src.data.materials):
            nm_ = bpy.data.materials.get("S07_ceiling_dim_" + mm.name) or mm.copy()
            nm_.name = "S07_ceiling_dim_" + mm.name
            for n_ in list(nm_.node_tree.nodes):
                if n_.type == "BSDF_PRINCIPLED" and not nm_.get("dimmed"):
                    nm_["dimmed"] = 1
                    bc = n_.inputs["Base Color"]
                    if bc.is_linked:  # textured tile: multiply the texture (×0.45, slightly cool)
                        src_ = bc.links[0].from_socket
                        mx_ = nm_.node_tree.nodes.new("ShaderNodeMix")
                        mx_.data_type, mx_.blend_type = "RGBA", "MULTIPLY"
                        mx_.inputs["Factor"].default_value = 1.0
                        nm_.node_tree.links.new(src_, mx_.inputs["A"])
                        mx_.inputs["B"].default_value = (0.43, 0.45, 0.5, 1)
                        nm_.node_tree.links.new(mx_.outputs["Result"], bc)
                    else:
                        c_ = bc.default_value
                        bc.default_value = (c_[0] * 0.43, c_[1] * 0.45, c_[2] * 0.5, 1)
            panel.material_slots[i].material = nm_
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
            ld.shadow_soft_size = 0.025  # crisper shadows (revision 2026-12-10)
            ld.volume_factor = 1.0  # v3: thin, local beams under the downlights (narrow cones in a very thin haze)
            ld.spot_size, ld.spot_blend = math.radians(48), 0.35
            ld.specular_factor = 0.4
            lo = bpy.data.objects.new(ld.name, ld)
            lo.matrix_world = Matrix.Translation(org) @ s.matrix_basis  # matrix_basis: the kit's matrix_world is stale (not evaluated)
            LIGHTS.objects.link(lo)
            spots.append(lo)
        sd = led_src.data.copy()  # the LED slot's own broad light: the warm-white key of the lit room (revision 2026-12-10)
        sd.name = f"S07_slot_{ix}{iy}"
        sd.color = WARM[:3]
        sd.energy = 0.0
        sd.use_shadow = True
        sd.volume_factor = 0.0
        sd.specular_factor = 0.35  # little mirror image of the ceiling in the board glass
        so_ = bpy.data.objects.new(sd.name, sd)
        so_.matrix_world = Matrix.Translation(org) @ led_src.matrix_basis
        LIGHTS.objects.link(so_)
        TILES.append(dict(ix=ix, iy=iy, fx=fx, mats=mats, spots=spots, org=org, slot=sd))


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


SPOT_W, SLOT_EMIT, SPOT_EMIT = 26.0, 2.0, 6.0  # v3: dim cool ceiling, real darkness in the corners
SLOT_W = 38.0  # per tile LED-slot area light
for t_ in TILES:
    near = {0: 0.35, 1: 0.7, 2: 1.0}[t_["iy"]]  # v3 fix (scene 7 only): dim the tiles above / near the camera
    lv = [near * tile_level(t_, f) for f in FRAMES]
    lag = [near * tile_level(t_, f - 1) for f in FRAMES]  # downlights lag one frame behind the slot (driver hiccup)
    for nm, em in t_["mats"]:
        is_slot = "ledstrip" in nm.name
        bake_input(nm.node_tree, em, "Strength", [(SLOT_EMIT if is_slot else SPOT_EMIT) * v for v in (lv if is_slot else lag)])
    for s in t_["spots"]:
        fc_bake(s.data, "energy", FRAMES, [SPOT_W * v for v in lag])
    fc_bake(t_["slot"], "energy", FRAMES, [SLOT_W * v for v in lv])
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
M_lin_emit = emit_mat("S07_linear_emit", WARM, 2.5, attr="lvl")
LINEAR = mesh_obj("linear_pendant", bm, [M_graphite, M_lin_emit])
MID = next(t_ for t_ in TILES if (t_["ix"], t_["iy"]) == (1, 1))  # the pendant shares the faulty driver of the middle tile
lin_lvl = [response(f - CLUNK - 3) if f >= CLUNK else tile_level(MID, f) for f in FRAMES]
bake_prop(LINEAR, "lvl", lin_lvl)
ld = bpy.data.lights.new("linear_pendant_light", "AREA")
ld.shape, ld.size, ld.size_y = "RECTANGLE", 0.1, 5.5
ld.color = WARM[:3]
ld.volume_factor = 0.0
ld.specular_factor = 0.1  # no diagonal streak of the pendant across the board glass
lo = bpy.data.objects.new("linear_pendant_light", ld)
lo.location = (4.3, 4.8, 2.84)
LIGHTS.objects.link(lo)
fc_bake(ld, "energy", FRAMES, [55.0 * v for v in lin_lvl])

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
PANELS = mesh_obj("acoustic_panels", bm, [M_acoustic], ROOM, bevel=0.006)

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
board_img = seq_image(first_png)
m, nt, b = K.new_material("S07_board_screen")
nb = NB(nt)
t = nt.nodes.new("ShaderNodeTexImage")
t.image = board_img
iu = t.image_user
iu.frame_duration = TYPING["last"] - TYPING["first"] + 1  # the AI screen lives to the end of the scene (1604)
iu.frame_start = TYPING["first"]
iu.frame_offset = TYPING["first"] - 1
iu.use_auto_refresh = True
iu.use_cyclic = False
b.inputs["Base Color"].default_value = (0.012, 0.022, 0.05, 1)  # v3: switched-off glass reads dark navy, not a black hole
K.bsdf_set(b, rough=0.3, coat=0.0)  # v3: satin glass: only soft reflections, no specular streak across the screen
nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
BOARD_EMIT = 1.55  # the brightest object in the room once it wakes, still saturated (revision 2026-12-10)
nt.links.new(nb.m("MULTIPLY", nb.attr("on"), BOARD_EMIT), b.inputs["Emission Strength"])
BOARD = uv_plane("board_screen", BOARD_W, BOARD_H, m)
BOARD.location = (BOARD_CX, BOARD_Y - 0.003, BOARD_Z0 + BOARD_H / 2)
bake_prop(BOARD, "on", [1.0 if f >= TYPING["first"] else 0.0 for f in FRAMES])  # the sequence boots from black itself
board_on = [clamp01((f - TYPING["first"]) / 8.0) for f in FRAMES]
bl = bpy.data.lights.new("board_glow", "AREA")  # the board lights the front of the room
bl.shape, bl.size, bl.size_y = "RECTANGLE", BOARD_W, BOARD_H
bl.color = (0.42, 0.66, 1.0)
bl.volume_factor = 0.0
blo = bpy.data.objects.new("board_glow", bl)
blo.location = (BOARD_CX, BOARD_Y - 0.05, BOARD_Z0 + BOARD_H / 2)
blo.rotation_euler = (math.radians(-90 + 24), 0, 0)  # v3: tilted down, onto the desks, floor and chairs (not the ceiling)
LIGHTS.objects.link(blo)
bl.spread = math.radians(62)  # directional: lights the room, not the ceiling
fc_bake(bl, "energy", FRAMES, [170.0 * v for v in board_on])  # v3: the screens are the key light
# glow halo: a soft spill of the screen's light on the acoustic panels around the board
hm, hnt, hb, ht = tex_mat("S07_board_halo", TEX / "board_halo.png", rough=1.0)
hnt.nodes.remove(hb)
hout = next(n for n in hnt.nodes if n.type == "OUTPUT_MATERIAL")
hnb = NB(hnt)
hem = hnt.nodes.new("ShaderNodeEmission")
hnt.links.new(ht.outputs["Color"], hem.inputs["Color"])
hnt.links.new(hnb.m("MULTIPLY", hnb.attr("on"), 0.45), hem.inputs["Strength"])  # a slight spill, not a wash
htr = hnt.nodes.new("ShaderNodeBsdfTransparent")
hmx = hnt.nodes.new("ShaderNodeMixShader")
hnt.links.new(ht.outputs["Alpha"], hmx.inputs["Fac"])
hnt.links.new(htr.outputs[0], hmx.inputs[1])
hnt.links.new(hem.outputs[0], hmx.inputs[2])
hnt.links.new(hmx.outputs[0], hout.inputs["Surface"])
hm.surface_render_method = "BLENDED"
HALO = uv_plane("board_halo", BOARD_W * 1.9, BOARD_H * 1.9, hm, ROOM)
HALO.location = (BOARD_CX, RD - 0.04 - 0.002, BOARD_Z0 + BOARD_H / 2)
HALO.visible_shadow = False
bake_prop(HALO, "on", board_on)
EVENTS += [dict(frame=WAKE, kind="board_wake")]
for k in TYPING["keys"]:
    EVENTS.append(dict(frame=int(math.floor(k["frame"])), kind="key_enter_thock" if k["char"] == "\n" else "key_click",
                       char=k["char"]))
EVENTS += [dict(frame=TYPING["output"][1], kind="output_success_ting"), dict(frame=MELT0, kind="melt_stretch", until=MELT1)]

M_led_strip = emit_mat("S07_led_strip", CYAN, 8.0, attr="lvl")
LOW = 0.25  # LED strips + signs + under-desk strips in the dark state
for x in (bx0 - 0.32, bx1 + 0.32):
    bm = bmesh.new()
    box(bm, x - 0.016, x + 0.016, RD - 0.07, RD - 0.04, 0.85, 2.95, 0)
    box(bm, x - 0.011, x + 0.011, RD - 0.072, RD - 0.068, 0.86, 2.94, 1)
    so = mesh_obj(f"led_strip_{x:.1f}", bm, [M_alu, M_led_strip], ROOM)
    bake_prop(so, "lvl", [LOW if f < CLUNK else LOW + (1 - LOW) * ss((f - CLUNK - 2) / 12) for f in FRAMES])
    sl = bpy.data.lights.new(f"led_strip_light_{x:.1f}", "AREA")
    sl.shape, sl.size, sl.size_y = "RECTANGLE", 0.03, 2.0
    sl.color = hexc(CYAN)[:3]
    sl.volume_factor = 0.0
    slo = bpy.data.objects.new(sl.name, sl)
    slo.location = (x, RD - 0.09, 1.9)
    slo.rotation_euler = (math.radians(-90), 0, 0)
    LIGHTS.objects.link(slo)
    fc_bake(sl, "energy", FRAMES, [18.0 * (LOW if f < CLUNK else LOW + (1 - LOW) * ss((f - CLUNK - 2) / 12)) for f in FRAMES])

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
    base = (15 * 3600 + 40 * 60 + 12) * 30  # late afternoon (15:40; v3: low sun, blinds almost closed), deterministic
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
        R = Matrix.Rotation(math.radians(58), 4, "X")  # v3: almost closed: very thin slits of low sun
        bmesh.ops.transform(bm, matrix=Matrix.Translation(((gx0 + gx1) / 2, -0.13, z)) @ R @ S, verts=r["verts"])
    for x in (gx0 + 0.25, (gx0 + gx1) / 2, gx1 - 0.25):  # ladder cords
        box(bm, x - 0.002, x + 0.002, -0.16, -0.1, gz0, gz1)
    box(bm, gx0, gx1, -0.17, -0.09, gz1 - 0.02, gz1 + 0.05)  # head rail
    bo = mesh_obj("blinds", bm, [M_slat], ROOM)
    bo.matrix_world = wi.matrix_world
sky_m = emit_mat("S07_window_daylight", "#F3D9AE", 1.5)
sky = uv_plane("window_daylight", 12, 4, sky_m, ROOM)
sky.location, sky.rotation_euler = (RW + 1.2, RD / 2, 1.8), (0, 0, math.radians(90))
sky.visible_shadow = False
sun = bpy.data.lights.new("sun_low_gold", "SUN")  # v3: low late-afternoon sun (≈ 3400 K + gold): the warm 10 %
sun.energy, sun.angle = 4.0, math.radians(1.0)
sun.color = tuple(0.8 * a + 0.2 * b for a, b in zip(C.kelvin_rgba(3400)[:3], hexc(GOLD)[:3]))
suno = bpy.data.objects.new("sun_low_gold", sun)
LIGHTS.objects.link(suno)
C.set_sun_direction(suno, 24.0, -12.0)  # low, through the right-hand blinds: thin warm slat lines on the floor and desks

# Room air: thin haze for the shafts (volumetric), plus a dim navy world.
bm = bmesh.new()
box(bm, 0.02, RW - 0.25, 0.02, RD - 0.05, 0.01, RH - 0.02)
haze_m = bpy.data.materials.new("S07_haze")
haze_m.use_nodes = True
hn = haze_m.node_tree
hn.nodes.clear()
pv = hn.nodes.new("ShaderNodeVolumePrincipled")
pv.inputs["Density"].default_value = 0.0035  # v3: no grey fog, only thin local beams
pv.inputs["Anisotropy"].default_value = 0.7
pv.inputs["Color"].default_value = (0.92, 0.93, 0.96, 1)
hn.links.new(pv.outputs[0], hn.nodes.new("ShaderNodeOutputMaterial").inputs["Volume"])
haze = mesh_obj("room_haze", bm, [haze_m], FX)
haze.visible_shadow = False
world = bpy.data.worlds.new("W_s07_navy")
world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = hexc("#0B1F4B")
bg.inputs["Strength"].default_value = 0.14  # v3: no flat overall fill
sc.world = world
fc_bake(world.node_tree, f'nodes["{bg.name}"].inputs[1].default_value', FRAMES, [0.34 if f < CLUNK else 0.34 - 0.2 * ss((f - CLUNK) / 14) for f in FRAMES])  # dark state: legible navy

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
M_kb_light = emit_mat("S07_kb_backlight", CYAN, 7.0, attr="kb")
M_power_led = emit_mat("S07_power_led", "#BFE8FF", 45.0)
STANDBY = 0.16  # monitors in standby before they boot: a dim navy glow (revision 2026-12-10)


def monitor_meshes():
    out = []
    for v_ in range(4):
        bm = bmesh.new()
        box(bm, -0.09, 0.09, -0.08, 0.06, 0.0, 0.012, 0)  # foot
        box(bm, -0.02, 0.02, 0.02, 0.045, 0.0, 0.25, 0)  # neck
        box(bm, -0.3, 0.3, -0.012, 0.012, 0.11, 0.46, 0)  # slim body
        box(bm, -0.292, 0.292, -0.0135, -0.012, 0.118, 0.452, 1)  # screen face (toward −Y)
        box(bm, 0.226, 0.252, -0.0145, -0.0118, 0.111, 0.117, 2)  # power LED on the lower bezel (standby glow)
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
        me.materials.append(M_power_led)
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
SCREEN_LIGHT_W = 15.0  # v3: visible cyan pools on the desks and the chairs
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
    pw = [STANDBY if f < b0 else max(STANDBY, 0.08) if f < b0 + 3 else 0.08 + 0.92 * ss((f - b0 - 3) / 4) for f in FRAMES]
    glow = [0.0 if f < b0 + 1 else math.exp(-((f - b0 - 2.5) / 1.6) ** 2) for f in FRAMES]
    ui = [ss((f - b0 - 3) / 4) for f in FRAMES]
    for nm_, vals in (("pw", pw), ("glow", glow), ("ui", ui)):
        bake_prop(mon, nm_, vals)
    bake_prop(kb, "kb", [ss((f - b0 - 1) / 5) for f in FRAMES])
    sl = bpy.data.lights.new(f"screen_light_{i:02d}", "AREA")  # cyan light pool on the desk
    sl.shape, sl.size, sl.size_y = "RECTANGLE", 0.6, 0.35
    sl.color = (0.5, 0.78, 1.0)
    slo = bpy.data.objects.new(sl.name, sl)
    slo.matrix_world = mon.matrix_world @ Matrix.Translation((0, -0.03, 0.285)) @ Matrix.Rotation(math.radians(-62), 4, "X")
    LIGHTS.objects.link(slo)
    sl.use_shadow = False
    sl.volume_factor = 0.0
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
M_neon = emit_mat("S07_neon_cyan", CYAN, 12.0, attr="lvl")
SIGN = bpy.data.objects.new("sign_code", cu)
SIGN.data.materials.append(M_neon)
SIGN.location = (0.06, SIGN_Y, SIGN_Z)
SIGN.rotation_euler = (math.radians(90), 0, math.radians(90))  # text faces +X (into the room), reads left → right
FURN.objects.link(SIGN)
sign_lvl = [LOW if f < CLUNK + 2 else LOW + (1 - LOW) * response(f - CLUNK - 2, zeta=0.7, tp=7) for f in FRAMES]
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
for (x0_, x1_, y0_, y1_, z0_, z1_) in ((0.0, 0.03, RY0, RY1, 0.0, 2.0), (0.0, 0.62, RY0, RY0 + 0.03, 0.0, 2.0),
                                      (0.0, 0.62, RY1 - 0.03, RY1, 0.0, 2.0), (0.0, 0.62, RY0, RY1, 1.96, 2.0), (0.0, 0.62, RY0, RY1, 0.0, 0.08)):
    box(bm, x0_, x1_, y0_, y1_, z0_, z1_, 0)  # open cabinet (back, sides, top, plinth): the units, LEDs and cables show through the glass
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
        r = box(bm, 0.582, 0.587, y, y + 0.009, zz, zz + 0.009)  # v3: larger, readable LED rows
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
nt.links.new(nb.m("MULTIPLY", lvl, 60.0), b.inputs["Emission Strength"])
me_led.materials.append(m)
LEDS = bpy.data.objects.new("rack_leds", me_led)
FURN.objects.link(LEDS)
bake_prop(LEDS, "t", [float(f) for f in FRAMES])
bake_prop(LEDS, "live", [0.0 if f < CLUNK + 4 else 1.0 for f in FRAMES])

# v3 (user 2026-12-10): coloured patch cables behind the glass, so the rack reads as a server rack
CABLE_COLS = ["#7DD3FC", "#FFC93C", "#D8DEE8", "#2F6BFF", "#3CCB7F"]
M_cables = [pbsdf(f"S07_patch_{i}", c_, 0.45) for i, c_ in enumerate(CABLE_COLS)]
bm = bmesh.new()
cr = random.Random(919)
for k in range(9):
    z = 0.25 + k * 0.17
    for j in range(0, 16, 1):
        if cr.random() < 0.3:
            continue
        y = RY0 + 0.1 + j * 0.028
        mi = cr.randrange(len(CABLE_COLS))
        drop = cr.uniform(0.03, 0.09)
        box(bm, 0.584, 0.592, y + 0.003, y + 0.012, z + 0.04 - drop, z + 0.06, mi)  # plug + cable dropping into a loop
        box(bm, 0.592, 0.6, y + 0.003, RY1 - 0.06 if j > 7 else RY0 + 0.06, z + 0.04 - drop, z + 0.048 - drop, mi)  # run to the cable manager
for y in (RY0 + 0.03, RY1 - 0.07):  # vertical cable managers with bundled cables
    for i in range(5):
        box(bm, 0.586 + i * 0.006, 0.591 + i * 0.006, y, y + 0.04, 0.2, 1.75, i)
mesh_obj("rack_cables", bm, M_cables, FURN, bevel=0.001)
M_rack_glass = pbsdf("S07_rack_glass", "#1A2C48", rough=0.04)
M_rack_glass.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.16 if "Principled BSDF" in M_rack_glass.node_tree.nodes else 1.0
for n_ in M_rack_glass.node_tree.nodes:
    if n_.type == "BSDF_PRINCIPLED":
        n_.inputs["Alpha"].default_value = 0.16
        n_.inputs["Coat Weight"].default_value = 1.0
        n_.inputs["Coat Roughness"].default_value = 0.03
M_rack_glass.surface_render_method = "DITHERED"  # BLENDED fringes every silhouette with motion blur
bpy.data.objects["rack_glass_door"].data.materials[0] = M_rack_glass
bm = bmesh.new()  # faint cyan edge light around the glass door
ex0, ex1 = 0.646, 0.652
box(bm, ex0, ex1, RY0 + 0.01, RY0 + 0.018, 0.05, 1.95)
box(bm, ex0, ex1, RY1 - 0.018, RY1 - 0.01, 0.05, 1.95)
box(bm, ex0, ex1, RY0 + 0.01, RY1 - 0.01, 1.942, 1.95)
RACK_EDGE = mesh_obj("rack_edge_light", bm, [emit_mat("S07_rack_edge", CYAN, 5.0, attr="lvl")], FURN)
bake_prop(RACK_EDGE, "lvl", [0.25 if f < CLUNK + 4 else 1.0 for f in FRAMES])
rcl = bpy.data.lights.new("rack_inner_light", "AREA")  # inside the rack: lights the patch cables behind the glass
rcl.shape, rcl.size, rcl.size_y = "RECTANGLE", 0.08, 1.6
rcl.color = (0.75, 0.9, 1.0)
rcl.volume_factor = 0.0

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

# --------------------------------------------------------------------------- v3 (user 2026-12-10): more IT inside the camera view
# A second glass-door rack at the left edge of the frame (front-left corner), a wall shelf with a robot kit and a 3D
# printer, a "</>" neon sign above the Python poster, a cable tray along the top of the front wall, cyan under-desk
# LED strips. Rack, robot and printer reuse the left-wall meshes (rotated onto the front wall).
ROT_FW = Matrix.Rotation(-math.pi / 2, 4, "Z")  # left-wall frame (x = depth into the room, y = along) → front wall (−y = into the room)


def onto_front_wall(ob, x_along_from, x_to, name):
    o2 = ob.copy()
    o2.name = name
    o2.matrix_world = Matrix.Translation((x_to - x_along_from, RD - 0.04, 0.0)) @ ROT_FW
    FURN.objects.link(o2)
    return o2


RACK_X0 = 0.5  # v3 fix: further into the frame, so its glass front, LEDs and cables read
onto_front_wall(RACK, RY0, RACK_X0, "server_rack_front")
onto_front_wall(bpy.data.objects["rack_glass_door"], RY0, RACK_X0, "rack_glass_door_front")
onto_front_wall(LEDS, RY0, RACK_X0, "rack_leds_front")  # shares the blinking action ("t", "live")
onto_front_wall(bpy.data.objects["rack_cables"], RY0, RACK_X0, "rack_cables_front")
onto_front_wall(RACK_EDGE, RY0, RACK_X0, "rack_edge_light_front")
for nm_, loc_ in (("rack_inner_light", (0.62, (RY0 + RY1) / 2, 1.0)), ("rack_inner_light_front", (RACK_X0 + (RY1 - RY0) / 2, RD - 0.04 - 0.62, 1.0))):
    ro_ = bpy.data.objects.new(nm_, rcl)
    ro_.location = loc_
    ro_.rotation_euler = (0, math.radians(90), 0) if nm_ == "rack_inner_light" else (math.radians(90), 0, 0)  # faces the cables
    LIGHTS.objects.link(ro_)
fc_bake(rcl, "energy", FRAMES, [3.0 * (0.3 if f < CLUNK + 4 else 1.0) for f in FRAMES])
rkl = bpy.data.lights.new("rack_front_glow", "AREA")  # the rack's LEDs glow faintly through the glass door
rkl.shape, rkl.size, rkl.size_y = "RECTANGLE", 0.5, 1.6
rkl.color = hexc(CYAN)[:3]
rkl.volume_factor = 0.0
rko = bpy.data.objects.new("rack_front_glow", rkl)
rko.location = (RACK_X0 + 0.35, RD - 0.04 - 0.72, 1.05)
rko.rotation_euler = (math.radians(90), 0, 0)
LIGHTS.objects.link(rko)
fc_bake(rkl, "energy", FRAMES, [9.0 * (0.4 if f < CLUNK + 4 else 1.0) for f in FRAMES])

SHX0, SHX1 = 1.34, 2.45  # wall shelf left of the board (under the clock)
bm = bmesh.new()
box(bm, SHX0, SHX1, RD - 0.04 - 0.32, RD - 0.04, 1.18, 1.21, 0)
for x in (SHX0 + 0.1, SHX1 - 0.1):
    box(bm, x - 0.01, x + 0.01, RD - 0.04 - 0.25, RD - 0.04, 1.08, 1.18, 1)
mesh_obj("shelf_front", bm, [M_white, M_graphite], FURN, bevel=0.004)
onto_front_wall(bpy.data.objects["robot_kit"], yc, 1.3, "robot_kit_front")
onto_front_wall(bpy.data.objects["printer_3d"], yc, 1.3, "printer_3d_front")  # 0.5 m to the right of the robot

cu2 = cu.copy()
SIGN2 = bpy.data.objects.new("sign_code_front", cu2)
SIGN2.location = (7.15, RD - 0.04 - 0.035, 2.6)
SIGN2.rotation_euler = (math.radians(90), 0, 0)  # faces −Y (into the room)
SIGN2.scale = (0.72, 0.72, 0.72)
FURN.objects.link(SIGN2)
bake_prop(SIGN2, "lvl", sign_lvl)
bm = bmesh.new()
box(bm, 7.15 - 0.45, 7.15 + 0.45, RD - 0.04 - 0.025, RD - 0.04, 2.6 - 0.22, 2.6 + 0.22)
mesh_obj("sign_backplate_front", bm, [M_graphite], FURN, bevel=0.004)
sg2 = bpy.data.lights.new("sign_glow_front", "AREA")
sg2.shape, sg2.size, sg2.size_y = "RECTANGLE", 0.7, 0.3
sg2.color = hexc(CYAN)[:3]
sg2.volume_factor = 0.0
sg2o = bpy.data.objects.new("sign_glow_front", sg2)
sg2o.location, sg2o.rotation_euler = (7.15, RD - 0.04 - 0.12, 2.6), (math.radians(90), 0, 0)
LIGHTS.objects.link(sg2o)
fc_bake(sg2, "energy", FRAMES, [14.0 * v for v in sign_lvl])

bm = bmesh.new()  # cable tray (wire basket) along the top of the front wall, with a drop down to the rack
for yy in (RD - 0.04 - 0.3, RD - 0.04 - 0.02):
    box(bm, 0.3, 8.7, yy - 0.006, yy + 0.006, 2.86, 2.96)
for x in [0.35 + 0.25 * k for k in range(34)]:
    box(bm, x - 0.004, x + 0.004, RD - 0.04 - 0.3, RD - 0.04 - 0.02, 2.86, 2.868)
for x in (1.0, 4.5, 8.0):
    cyl(bm, 0.005, 2.96, RH, c=(x, RD - 0.2), seg=6)
mesh_obj("cable_tray_front", bm, [M_graphite])
bm = bmesh.new()
for k, (y, z, col) in enumerate(((RD - 0.27, 2.895, 0), (RD - 0.22, 2.89, 1), (RD - 0.16, 2.897, 0), (RD - 0.11, 2.893, 2))):
    cyl(bm, 0.009, 0.4, 8.6, c=(y, z), seg=8, mi=col, axis="X")
for k, x in enumerate((RACK_X0 + 0.3, RACK_X0 + 0.36, RACK_X0 + 0.42)):  # bundle down into the rack top
    cyl(bm, 0.008, 2.0, 2.89, c=(x, RD - 0.2), seg=8, mi=k % 3)
mesh_obj("tray_cables_front", bm, [bpy.data.materials["S07_cable_grey"], bpy.data.materials["S07_cable_blue"],
                                   bpy.data.materials["S07_cable_yellow"]])

M_ud = emit_mat("S07_underdesk_led", CYAN, 6.0, attr="lvl")  # cyan LED strips under the desk tops (camera side)
ud_lvl = [LOW + 0.1 if f < CLUNK else (LOW + 0.1) + (0.65 - LOW) * ss((f - CLUNK - 6) / 12) for f in FRAMES]
for dk, (dx_, dy_) in enumerate([(dx, y) for y in ROWS_Y for dx in DESK_X] + [(7.65, 7.85)]):
    yy = dy_ - DESK_D / 2 + 0.035
    bm = bmesh.new()
    box(bm, dx_ - 0.62, dx_ + 0.62, yy - 0.006, yy + 0.006, DESK_H - 0.04, DESK_H - 0.032)
    so = mesh_obj(f"underdesk_led_{dk}", bm, [M_ud], FURN)
    so.visible_shadow = False
    bake_prop(so, "lvl", ud_lvl)
    ul = bpy.data.lights.new(f"underdesk_light_{dk}", "AREA")
    ul.shape, ul.size, ul.size_y = "RECTANGLE", 1.24, 0.04
    ul.color = hexc(CYAN)[:3]
    ul.use_shadow = False
    ul.volume_factor = 0.0
    ulo = bpy.data.objects.new(ul.name, ul)
    ulo.location = (dx_, yy, DESK_H - 0.045)
    LIGHTS.objects.link(ulo)  # area lights point down (−Z) by default
    fc_bake(ul, "energy", FRAMES, [9.0 * v for v in ud_lvl])
bake_prop(PANELS, "circ", [0.3 if f < CLUNK else 0.3 + 0.7 * ss((f - CLUNK - 4) / 16) for f in FRAMES])  # faint traces, barely visible in the dark

# Warm rim light (gold) from the front left, after power-up.
rl = bpy.data.lights.new("rim_gold", "AREA")
rl.shape, rl.size, rl.size_y = "RECTANGLE", 2.0, 0.4
rl.color = hexc(GOLD)[:3]
rlo = bpy.data.objects.new("rim_gold", rl)
rlo.location = (0.9, 7.4, 2.45)  # v3: below the cable tray
C.look_at(rlo, (5.0, 2.5, 0.8))
LIGHTS.objects.link(rlo)
rl.volume_factor = 0.0
fc_bake(rl, "energy", FRAMES, [18.0 * (response(f - CLUNK - 4) if f >= CLUNK else 0.0) for f in FRAMES])

# Dark-state fill (revision 2026-12-10): the room stays legible before the power-up — no light source in shot, all
# soft and cool; after the power-up it drops to a fraction so the lit room keeps its contrast.
FILL_AFTER = 0.07  # v3: after the power-up the screens light the room; corners fall into real darkness


def fill_curve(base):
    return [base * (1.0 if f < CLUNK else 1.0 - (1.0 - FILL_AFTER) * ss((f - CLUNK) / 14)) for f in FRAMES]


def soft_area(name, loc, target, size, size_y, color, shadow=False):
    ld_ = bpy.data.lights.new(name, "AREA")
    ld_.shape, ld_.size, ld_.size_y = "RECTANGLE", size, size_y
    ld_.color = color
    ld_.use_shadow = shadow
    ld_.volume_factor = 0.0
    o_ = bpy.data.objects.new(name, ld_)
    o_.location = loc
    C.look_at(o_, target)
    LIGHTS.objects.link(o_)
    return ld_


NAVY_FILL = (0.42, 0.56, 1.0)
fl = soft_area("fill_navy_ambient", (4.6, 0.5, 1.7), (4.6, 9.0, 1.5), 7.5, 2.4, NAVY_FILL)  # from behind the camera, level: walls more than desk tops
fc_bake(fl, "energy", FRAMES, fill_curve(700.0))
fl.specular_factor = 0.0  # diffuse fill only: no mirrored light panel in the board glass
fu = soft_area("fill_ceiling_up", (4.5, 4.8, 1.25), (4.5, 4.8, 4.0), 8.0, 7.0, NAVY_FILL)  # lifts the ceiling out of black
fc_bake(fu, "energy", FRAMES, [24.0 * (1 - ss((f - CLUNK) / 14)) for f in FRAMES])  # v3: dark ceiling after the power-up
fu.specular_factor = 0.0
fr_ = soft_area("rim_cool_front", (4.5, 8.4, 1.9), (4.5, 2.0, 1.0), 7.5, 0.5, (0.55, 0.78, 1.0), shadow=True)  # grazing: desk edges, chair backs
fc_bake(fr_, "energy", FRAMES, fill_curve(120.0))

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

# --------------------------------------------------------------------------- the code skin and its melt (revision v3, user 2026-12-10)
# The code + output panels are a soft "skin" (6 mm) on its own dense mesh 1.5 mm in front of the glass, textured with
# the 4096 px skin sequence (tools/s07_textures.py). It melts like softened butter: (1) soften — sheen, swollen glyphs,
# the top lines start to sag; (2) slump and slide — the whole layer creeps down, the top faster, so it piles up in
# folds and rolls into a fat rounded bulge at the lower edge (the glyphs ride on the moving surface); (3) overflow —
# the bulge hangs over the edge, a few THICK ropes pour from it, neck and drop heavy blobs, some of the mass slides
# down the wall; the blobs flatten into a thick creamy puddle. Mesh deformation: numpy per frame → point cache (PC2)
# → Mesh Cache modifier (deterministic, baked). Ropes, blobs, wall slides, puddle: one metaball family.
import numpy as np  # noqa: E402

MELT = json.loads((BOARD_SEQ / "melt.json").read_text(encoding="utf-8"))
LAY = MELT["layout"]
assert abs(LAY["board_w_m"] - BOARD_W) < 1e-6 and abs(LAY["board_z0_m"] - BOARD_Z0) < 1e-6 and abs(LAY["lip_m"] - 0.035) < 1e-6, LAY
SOFT1 = MELT["phases"]["soften"][1]  # 1518
SLUMP1 = MELT["phases"]["slump"][1]  # 1545
cpm = LAY["code_panel_m"]  # (x0, top, x1, bottom) in metres from the board's top-left corner
SK_X0, SK_X1 = bx0 + cpm[0], bx0 + cpm[2]
SK_VT = BOARD_H - cpm[1]  # panel top, height above the board's lower edge
SK_VB = BOARD_H - LAY["out_panel_bottom_m"]
NX, NZ = 240, 320
SKIN_T = 0.008  # skin thickness (Solidify)
YG = BOARD_Y - 0.0045  # back face of the skin: 1.5 mm in front of the glass (board_screen at BOARD_Y − 0.003)
ROLL_B, ROLL_R0 = 0.011, 0.008  # rolled bulge: layer pitch (≥ thickness → solid look) and core radius
C_END, G_END = 1.35, 0.45  # slide and compression at the end of the slump (every column has passed the edge by SLUMP1)
MF = list(range(MELT0, F1 + 1))

XS = np.linspace(SK_X0, SK_X1, NX)
VS = np.linspace(SK_VB, SK_VT, NZ)
VV, XX = np.meshgrid(VS, XS, indexing="ij")  # (NZ, NX)


def colnoise(seed, scale_m):
    rng = np.random.default_rng(seed)
    n = NX + 120
    g = rng.standard_normal(n)
    sig = scale_m / ((SK_X1 - SK_X0) / (NX - 1))
    k = np.exp(-0.5 * (np.arange(-60, 61) / sig) ** 2)
    sm = np.convolve(g, k / k.sum(), mode="same")[60:60 + NX]
    return np.clip(sm / (np.abs(sm).max() + 1e-9), -1, 1)


N1, N2, N3, N4 = colnoise(11, 0.5), colnoise(12, 0.45), colnoise(13, 0.3), colnoise(14, 0.4)
UX = (XS - SK_X0) / (SK_X1 - SK_X0)
END_W = np.clip(np.minimum(XS - SK_X0, SK_X1 - XS) / 0.14, 0, 1)
END_W = END_W * END_W * (3 - 2 * END_W)  # the roll thins toward both ends (no visible spiral end caps)
ROPES = MELT["ropes"]
SLIDES = MELT["wall_slides"]


def spiral_theta(a):
    return (-ROLL_R0 + np.sqrt(ROLL_R0 ** 2 + ROLL_B * np.maximum(a, 0) / math.pi)) * 2 * math.pi / ROLL_B


def drain_at(f):
    """Arc length (m) the ropes and wall slides have drawn out of the roll, per column."""
    d = np.zeros(NX)
    for rp in ROPES + SLIDES:
        xw = bx0 + rp["x"]
        m = (0.4 if rp in ROPES else 0.3) * ss((f - rp["t0"]) / 26.0)
        d += m * np.exp(-0.5 * ((XS - xw) / 0.1) ** 2)
    return d


SKIN_STATE = {}  # f → (cy, cz, R) per column: where the rolled bulge is (ropes hang from it)
SKIN_Q = {}  # f → arc length already rolled up, per column


def skin_frame(f):
    s_soft = ss((f - MELT0) / (SOFT1 - MELT0))
    tau = clamp01((f - SOFT1) / (SLUMP1 - SOFT1))
    tau_x = max(0.0, (f - SOFT1) / (SLUMP1 - SOFT1))
    c = C_END * tau_x ** 2.0  # slow start, accelerating (keeps going after the slump: nothing left on the board)
    g = G_END * tau ** 1.5
    hv = (VV - SK_VB) / (SK_VT - SK_VB)
    d_soft = 0.035 * s_soft ** 2 * hv ** 3 * (1 + 0.3 * N3)[None, :]
    D = d_soft + c * (1 + 0.1 * N1)[None, :] + g * (VV - SK_VB) * (1 + 0.1 * N2)[None, :]
    hang = ss((f - (SLUMP1 - 4)) / 14.0)
    zc = BOARD_Z0 + 0.025 - hang * (0.05 + 0.02 * np.sin(math.pi * UX) + 0.012 * N4)  # heavy middle sags lower
    z_sheet = BOARD_Z0 + VV - D
    q = zc[None, :] - z_sheet
    # on the board: folds where the layer piles up (ridges fixed in the material), fading out into the bulge
    comp = g / G_END
    lam = 0.085
    ph = 2 * math.pi * (VV / lam + 0.35 * N4[None, :] + 0.25 * XX)
    near = 1 + 1.6 * np.exp(-np.maximum(z_sheet - zc[None, :], 0) / 0.15)
    fold = 0.0065 * comp * near * (0.5 + 0.5 * np.sin(ph)) ** 2 * np.clip((z_sheet - zc[None, :]) / 0.04, 0, 1)
    y_b = YG - fold - 0.0012 * s_soft * (0.5 + 0.5 * np.sin(ph * 2.3))
    # the rolled bulge: the innermost layer is the panel's lower edge (it arrived first)
    Q = np.maximum(q.max(0), 0.0)
    Dr = np.minimum(drain_at(f), 0.7 * Q)
    Qe = Q - Dr
    thE = spiral_theta(Qe)
    R = (ROLL_R0 + ROLL_B * thE / (2 * math.pi)) * (0.35 + 0.65 * END_W)
    a = Qe[None, :] - q - 0.0
    a_eff = Q[None, :] - q - Dr[None, :]
    th = spiral_theta(a_eff)
    psi = th - thE[None, :]
    r = (ROLL_R0 + ROLL_B * th / (2 * math.pi)) * (0.35 + 0.65 * END_W)[None, :]
    cy = YG - R - 0.001
    yr = cy[None, :] + r * np.cos(psi)
    zr = zc[None, :] + r * np.sin(psi)
    gone = a_eff < 0  # drawn out into the ropes: collapsed onto the core
    yr = np.where(gone, cy[None, :], yr)
    zr = np.where(gone, zc[None, :], zr)
    del a
    inroll = q > 0
    Y = np.where(inroll, yr, y_b)
    Z = np.where(inroll, zr, z_sheet)
    SKIN_STATE[f] = (cy.copy(), zc.copy(), R.copy())
    SKIN_Q[f] = Q.copy()
    return np.stack([XX, Y, Z], -1).reshape(-1, 3).astype(np.float32)


# mesh (rest = the panels on the glass); vertex order j * NX + i
rest = np.stack([XX, np.full_like(XX, YG), BOARD_Z0 + VV], -1).reshape(-1, 3)
faces = [(j * NX + i, j * NX + i + 1, (j + 1) * NX + i + 1, (j + 1) * NX + i) for j in range(NZ - 1) for i in range(NX - 1)]
me_skin = bpy.data.meshes.new("code_skin")
me_skin.from_pydata(rest.tolist(), [], faces)
uvl = me_skin.uv_layers.new(name="UVMap")
uv_v = np.stack([(XX - bx0) / BOARD_W, VV / BOARD_H], -1).reshape(-1, 2)
li = np.zeros(len(me_skin.loops), dtype=np.int32)
me_skin.loops.foreach_get("vertex_index", li)
uvl.data.foreach_set("uv", uv_v[li].reshape(-1).astype(np.float32))
me_skin.polygons.foreach_set("use_smooth", [True] * len(me_skin.polygons))
SKIN = bpy.data.objects.new("code_skin", me_skin)
FURN.objects.link(SKIN)

# bake the deformation → PC2 (header: signature, version, points, start frame, sample rate, samples)
PC2 = C.BLENDER_DIR / "cache" / "s07" / "code_skin.pc2"
frames_pos = [skin_frame(f) for f in MF]
with open(PC2, "wb") as fh:
    import struct
    fh.write(b"POINTCACHE2\0" + struct.pack("<iiffi", 1, NX * NZ, 0.0, 1.0, len(MF)))
    for arr in frames_pos:
        fh.write(arr.tobytes())
mc = SKIN.modifiers.new("melt_cache", "MESH_CACHE")
mc.cache_format = "PC2"
mc.filepath = str(PC2)
mc.frame_start = float(MELT0)
mc.time_mode = "FRAME"
mc.play_mode = "SCENE"
mc.deform_mode = "OVERWRITE"
sol = SKIN.modifiers.new("thickness", "SOLIDIFY")
sol.thickness, sol.offset = SKIN_T, 1.0
sol.use_even_offset = False  # even thickness explodes on the faces collapsed into the core

# material: crisp skin texture → softened copy; matte panel at rest, creamy gloss + clear coat + a little SSS as it melts
m, nt, b = K.new_material("S07_code_skin")
nb = NB(nt)
ts_ = nt.nodes.new("ShaderNodeTexImage")
ts_.image = seq_image(BOARD_SEQ / "skin" / f"{TYPING['first']:04d}.png")
iu = ts_.image_user
iu.frame_duration = TYPING["skin_last"] - TYPING["first"] + 1  # held on its last frame afterwards
iu.frame_start = TYPING["first"]
iu.frame_offset = TYPING["first"] - 1
iu.use_auto_refresh = True
iu.use_cyclic = False
ts_.interpolation = "Cubic"
tso = nt.nodes.new("ShaderNodeTexImage")
tso.image = img(BOARD_SEQ / "skin" / "skin_soft.png")
soft = nb.attr("soft")
gloss = nb.attr("gloss")
col_s = nb.mix(soft, ts_.outputs["Color"], tso.outputs["Color"])
alpha_s = nb.m("ADD", nb.m("MULTIPLY", ts_.outputs["Alpha"], nb.m("SUBTRACT", 1.0, soft)), nb.m("MULTIPLY", tso.outputs["Alpha"], soft))
nt.links.new(col_s, b.inputs["Base Color"])
nt.links.new(col_s, b.inputs["Emission Color"])
SKIN_EMIT = 1.1  # text stays below the glare threshold (1.2): crisp letters, no bloom
nt.links.new(nb.m("MULTIPLY", nb.attr("on"), SKIN_EMIT), b.inputs["Emission Strength"])
nt.links.new(nb.m("GREATER_THAN", alpha_s, 0.5), b.inputs["Alpha"])
nt.links.new(nb.m("SUBTRACT", 0.55, nb.m("MULTIPLY", gloss, 0.43)), b.inputs["Roughness"])
nt.links.new(nb.m("ADD", 0.2, nb.m("MULTIPLY", gloss, 0.4)), b.inputs["Specular IOR Level"])
nt.links.new(gloss, b.inputs["Coat Weight"])
b.inputs["Coat Roughness"].default_value = 0.05
nt.links.new(nb.m("MULTIPLY", gloss, 0.12), b.inputs["Subsurface Weight"])
b.inputs["Subsurface Radius"].default_value = (0.004, 0.003, 0.006)
m.surface_render_method = "DITHERED"
me_skin.materials.append(m)
bake_prop(SKIN, "on", [1.0 if f >= TYPING["first"] else 0.0 for f in FRAMES])
bake_visibility(SKIN, [f >= TYPING["first"] for f in FRAMES])
bake_prop(SKIN, "soft", [0.55 * ss((f - MELT0 - 2) / 10.0) + 0.45 * ss((f - SOFT1) / 12.0) for f in FRAMES])
bake_prop(SKIN, "gloss", [ss((f - MELT0) / 10.0) for f in FRAMES])
EVENTS += [dict(frame=SOFT1, kind="skin_slump_slide", until=SLUMP1), dict(frame=SOFT1 + 6, kind="bulge_roll_squelch", until=SLUMP1 + 4)]

# --------------------------------------------------------------------------- ropes, blobs, wall slides, puddle (metaballs, same creamy body)
VIS = 0.575  # visible radius / influence radius (threshold 0.6, stiffness 2; measured in Blender 5.3)
WALL_Y = RD - 0.04  # face of the acoustic panels
MB = bpy.data.metaballs.new("code_goo")
MB.threshold = 0.6
MB.resolution = 0.02
MB.render_resolution = 0.006
GOO = bpy.data.objects.new("code_goo", MB)
FX.objects.link(GOO)

M_goo, nt, b = K.new_material("S07_code_goo")
nb = NB(nt)
tc = nt.nodes.new("ShaderNodeTexCoord")
pos = nb.sep(tc.outputs["Object"])  # the metaball object sits at the origin: object = world coordinates
floor_m = nb.m("SUBTRACT", 1.0, nb.ss(0.06, 0.1, pos[2]))  # the pool top (≤ 6 cm) counts as floor
# colour smears drawn out along the flow: horizontal on the rolled bulge (the code lines wrapped up), vertical below it
sv_h = nb.comb(nb.m("MULTIPLY", pos[0], 1.2), nb.m("MULTIPLY", pos[1], 22.0), nb.m("MULTIPLY", pos[2], 22.0))
sv_v = nb.comb(nb.m("MULTIPLY", pos[0], 18.0), nb.m("MULTIPLY", pos[1], 18.0), nb.m("MULTIPLY", pos[2], 1.4))
vert = nb.ss(BOARD_Z0 - 0.06, BOARD_Z0 - 0.16, pos[2])
n_h = nb.noise(sv_h, 3.0, 2.0, 0.45)
n_v = nb.noise(sv_v, 3.0, 2.0, 0.45)
streak = nb.ss(0.6, 0.67, nb.m("ADD", nb.m("MULTIPLY", n_h, nb.m("SUBTRACT", 1.0, vert)), nb.m("MULTIPLY", n_v, vert)))
streak = nb.m("MULTIPLY", streak, nb.m("SUBTRACT", 1.0, nb.m("MULTIPLY", floor_m, 0.8)))  # calm pool top: the code fragments read
pick = nb.noise(nb.comb(nb.m("MULTIPLY", pos[0], 3.0), 0.0, nb.m("MULTIPLY", pos[2], 0.5)), 2.0, 1.0, 0.3)
glyph_c = nb.mix(nb.ss(0.58, 0.6, pick), nb.mix(nb.ss(0.42, 0.44, pick), hexc(GOLD), hexc(CYAN)), hexc("#EAF2FF"))
body = hexc("#20366A")
col_g = nb.mix(nb.m("MULTIPLY", streak, 0.8), body, glyph_c)
frag_t = nt.nodes.new("ShaderNodeTexImage")
frag_t.image = img(TEX / "puddle_fragments.png")
frag_t.extension = "CLIP"
nt.links.new(nb.comb(nb.m("DIVIDE", nb.m("SUBTRACT", pos[0], bx0 - 0.1), 3.3),
                     nb.m("DIVIDE", nb.m("SUBTRACT", pos[1], WALL_Y - 0.8), 0.8), 0.0), frag_t.inputs["Vector"])
geo = nt.nodes.new("ShaderNodeNewGeometry")
top = nb.ss(0.85, 0.97, nb.sep(geo.outputs["Normal"])[2])
fmask = nb.m("MULTIPLY", nb.m("MULTIPLY", frag_t.outputs["Alpha"], top), nb.m("MULTIPLY", floor_m, nb.attr("frag")))
col_f = nb.mix(fmask, col_g, frag_t.outputs["Color"])
nt.links.new(col_f, b.inputs["Base Color"])
nt.links.new(nb.mix(fmask, glyph_c, frag_t.outputs["Color"]), b.inputs["Emission Color"])
nt.links.new(nb.m("ADD", nb.m("MULTIPLY", streak, 0.8 * SKIN_EMIT), nb.m("MULTIPLY", fmask, SKIN_EMIT)), b.inputs["Emission Strength"])
K.bsdf_set(b, rough=0.45, coat=0.5, coat_rough=0.22)  # creamy satin, not wet glass
b.inputs["Specular IOR Level"].default_value = 0.35
b.inputs["Subsurface Weight"].default_value = 0.3
b.inputs["Sheen Weight"].default_value = 0.35  # soft velvety edge light: reads as cream
b.inputs["Sheen Tint"].default_value = (0.6, 0.75, 1.0, 1.0)
b.inputs["Sheen Roughness"].default_value = 0.4
b.inputs["Subsurface Radius"].default_value = (0.004, 0.003, 0.006)
MB.materials.append(M_goo)

EL_CH = []


def element(kind="BALL"):
    e_ = MB.elements.new(type=kind)
    e_.stiffness = 2.0
    rec = dict(co=[], r=[], sx=[], sy=[], sz=[])
    EL_CH.append((len(MB.elements) - 1, e_, rec))
    return rec


def put(rec, co, rv, size=(1.0, 1.0, 1.0)):
    """rv = VISIBLE radius (m) of a lone element."""
    rec["co"].append(tuple(co))
    rec["r"].append(max(1e-4, rv / VIS))
    for k_, v_ in zip(("sx", "sy", "sz"), size):
        rec[k_].append(v_)


OFF = (BOARD_CX, RD - 1.0, -2.0)  # parking spot for inactive elements (below the floor)


def roll_at(xw, f):
    """(y, z_bottom, R) of the rolled bulge at world x (from the baked skin state; hidden before the melt)."""
    if f not in SKIN_STATE:
        return None
    cy, zc, R = SKIN_STATE[f]
    i = int(np.clip(np.searchsorted(XS, xw), 0, NX - 1))
    return float(cy[i]), float(zc[i]), float(R[i])


# the fat rounded bulge: a tube of metaballs around the rolled skin (creamy, same body as the ropes, which merge into it)
TUBE_X = np.arange(SK_X0 + 0.05, SK_X1 - 0.04, 0.045)
for xt in TUBE_X:
    e_t = element()
    i_t = int(np.clip(np.searchsorted(XS, xt), 0, NX - 1))
    for f in FRAMES:
        if f not in SKIN_STATE:
            put(e_t, OFF, 0)
            continue
        cy, zc, R = SKIN_STATE[f]
        grow = ss((SKIN_Q[f][i_t] - 0.01) / 0.15)
        if grow <= 0:
            put(e_t, OFF, 0)
            continue
        put(e_t, (xt, cy[i_t] + 0.004, zc[i_t]), (0.82 * R[i_t] + 0.012) * grow)  # neighbours overlap → the tube is ≈ R thick

impacts, puddles = [], []
for k_r, rp in enumerate(ROPES):
    xw = bx0 + rp["x"]
    w = 1.5 * rp["w"]  # visible radius of the rope at the top (≈ 35–45 px wide at 1080p)
    t0 = rp["t0"]
    blobs = []
    ts = t0
    for bi in range(rp["blobs"]):
        T = 16.0 if bi == 0 else 13.0
        Lmax = 0.34 if bi == 0 else 0.28
        rb = max(0.07, 1.05 * w) * (1.0 if bi == 0 else 0.85)  # blob ≥ 30 px across at 1080p
        blobs.append(dict(ts=ts, T=T, Lmax=Lmax, rb=rb))
        ts = ts + T + 7
    chain = [element() for _ in range(9)]
    for bl in blobs:
        bl["head"], bl["tail"] = element("ELLIPSOID"), element()
        bl["sats"] = [element() for _ in range(2)]
    land_x = xw + random.Random(500 + k_r).uniform(-0.015, 0.015)
    for f in FRAMES:
        st = roll_at(xw, f)
        if st is None:
            for e_ in chain:
                put(e_, OFF, 0)
            for bl in blobs:
                for e_ in [bl["head"], bl["tail"]] + bl["sats"]:
                    put(e_, OFF, 0)
            continue
        ry, rz, R = st
        top_z = rz - 0.75 * R
        # which blob is forming now (rope body follows it); after its detach the rope retracts until the next one
        active, retract = None, 0.0
        for bl in blobs:
            if bl["ts"] <= f < bl["ts"] + bl["T"]:
                active = bl
            elif bl["ts"] + bl["T"] <= f < bl["ts"] + bl["T"] + 7:
                retract = max(retract, 1 - (f - bl["ts"] - bl["T"]) / 7.0)
        if active is not None:
            p = (f - active["ts"]) / active["T"]
            L = active["Lmax"] * p ** 2.2
            neck = ss((p - 0.45) / 0.55)
            hz = top_z - L
            for k, e_ in enumerate(chain):
                u = k / (len(chain) - 1)
                rr = w * (0.55 + 0.45 * ss(p * 3)) * (1 - 0.62 * neck * ss((u - 0.35) / 0.55))
                put(e_, (xw, ry, top_z - u * L * 0.92), rr)
        elif retract > 0:
            for k, e_ in enumerate(chain):
                u = k / (len(chain) - 1)
                put(e_, (xw, ry, top_z - u * 0.25 * retract * retract), w * 0.5 * retract)
        else:
            for e_ in chain:
                put(e_, OFF, 0)
        for bl in blobs:
            ts_b, T, Lmax, rb = bl["ts"], bl["T"], bl["Lmax"], bl["rb"]
            t_d = ts_b + T
            v0 = Lmax * 2.2 / T
            if f < ts_b:
                put(bl["head"], OFF, 0)
                put(bl["tail"], OFF, 0)
            elif f < t_d:  # swelling head at the end of the rope: slow, heavy, then faster
                p = (f - ts_b) / T
                L = Lmax * p ** 2.2
                put(bl["head"], (xw, ry, top_z - L - 0.2 * rb), rb * (0.45 + 0.55 * ss(p * 1.6)), (1.0, 1.0, 1.0 + 0.25 * p))
                put(bl["tail"], OFF, 0)
            else:
                z_d = top_z - Lmax - 0.2 * rb
                if "t_hit" not in bl:
                    a_, b_, c_ = 0.5 * G, v0, -(z_d - rb * 0.95)
                    bl["t_hit"] = t_d + (-b_ + math.sqrt(b_ * b_ - 4 * a_ * c_)) / (2 * a_)
                    bl["z_d"] = z_d
                t_hit = bl["t_hit"]
                if f < t_hit:  # free fall: a teardrop that rounds up
                    tau = f - t_d
                    zb = z_d - v0 * tau - 0.5 * G * tau * tau
                    el = 0.22 * math.exp(-tau / 2.5)
                    put(bl["head"], (xw, ry, zb), rb, (1.0 - 0.3 * el, 1.0 - 0.3 * el, 1.0 + el))
                    put(bl["tail"], (xw, ry, zb + rb * 1.1), rb * 0.45 * max(0.0, 1 - tau / 3.0))
                else:  # a heavy splat: it flattens (no water splash) and becomes part of the puddle
                    sg = f - t_hit
                    szq = max(0.28, 1 - 0.72 * ss(sg / 4.0))
                    spread = 1 + 0.8 * ss(sg / 4.0)
                    put(bl["head"], (land_x, ry, rb * szq * 0.6), rb * (1 - ss((sg - 4) / 10.0)), (spread, spread, szq))
                    put(bl["tail"], OFF, 0)
            # the splat: two short, fat lobes pushed out sideways that sink back (viscous, no droplets)
            for sat, ang in zip(bl["sats"], (2.7, 4.2)):
                sg = f - bl.get("t_hit", 1e9)
                if 0 <= sg <= 9:
                    pp = sg / 9.0
                    dist = 0.09 * math.sin(math.pi * min(1.0, pp * 1.2)) ** 0.7
                    put(sat, (land_x + math.cos(ang) * dist, ry + math.sin(ang) * dist * 0.6, 0.012), 0.03 * (1 - pp ** 2))
                else:
                    put(sat, OFF, 0)
    for bl in blobs:
        impacts.append(bl["t_hit"])
        EVENTS += [dict(frame=int(round(bl["ts"])), kind="rope_stretch_viscous", until=int(round(bl["ts"] + bl["T"]))),
                   dict(frame=int(round(bl["ts"] + bl["T"])), kind="blob_neck_snap"),
                   dict(frame=int(round(bl["t_hit"])), kind="blob_splat_heavy", pitch=round(0.8 + 0.25 * ((len(impacts) * 37) % 11) / 10, 2))]
    first_ = min(bl["t_hit"] for bl in blobs)
    rr_ = 0.30 + 0.06 * len(blobs) + 0.02 * random.Random(600 + k_r).random()  # v3 fix: bigger pools
    puddles.append(dict(x=land_x, y=roll_at(xw, SLUMP1)[0] - 0.02, t0=first_, rv=rr_, feeds=[bl["t_hit"] for bl in blobs], frag=True))

# wall slides: part of the bulge creeps back under the bezel onto the wall and slides down, leaving a glossy trail
for k_s, sl_ in enumerate(SLIDES):
    xw = bx0 + sl_["x"]
    w = sl_["w"]
    t0 = sl_["t0"]
    TS = 30.0
    z_top = BOARD_Z0 - 0.06
    bridge = element("ELLIPSOID")
    head = element("ELLIPSOID")
    trail = [element("ELLIPSOID") for _ in range(7)]
    t_floor = None
    for f in FRAMES:
        p = (f - t0) / TS
        if p <= 0:
            for e_ in [bridge, head] + trail:
                put(e_, OFF, 0)
            continue
        Ls = (z_top - 0.07) * min(1.0, p) ** 1.8
        hz = z_top - Ls
        if p >= 1.0 and t_floor is None:
            t_floor = f
        st = roll_at(xw, f)
        ry = st[0] if st else BOARD_Y
        put(bridge, (xw, (ry + WALL_Y) / 2, BOARD_Z0 - 0.045), w * 0.9 * ss(p * 4), (1.0, 1.6, 0.8))
        put(head, (xw, WALL_Y - 0.012, hz), w * ss(p * 3) * (1 - 0.35 * ss((p - 1) * 2)), (1.0, 0.32, 1.25))
        for k, e_ in enumerate(trail):
            u = (k + 1) / (len(trail) + 1)
            put(e_, (xw, WALL_Y - 0.01, z_top - u * Ls), w * (0.62 - 0.18 * u) * ss(p * 3) * (1 - 0.25 * ss((f - t0 - 20) / 30)),
                (1.0, 0.3, 1.5))
    EVENTS += [dict(frame=t0, kind="wall_slide_creep", until=int(t0 + TS))]
    if t_floor is not None:
        puddles.append(dict(x=xw, y=WALL_Y - 0.06, t0=t_floor, rv=0.22, feeds=[t_floor], frag=False))

# the puddle: flat ellipsoids that spread slowly (viscous, ease-out) and merge, each with a raised rounded rim
PUD_T = 0.028  # v3 fix: thick creamy pool
for pd_ in puddles:
    P = element("ELLIPSOID")
    rims = [element() for _ in range(24)]
    for f in FRAMES:
        grow = 0.0
        for k_, tf in enumerate(sorted(pd_["feeds"])):
            grow += (1.0 if k_ == 0 else 0.4) * (0.6 * ss((f - tf) / 3.0) + 0.4 * C.ease_out_cubic(clamp01((f - tf) / 22.0)))  # heavy splat spreads at once, then oozes
        rvis = pd_["rv"] * min(1.0, grow / (1.0 + 0.4 * (len(pd_["feeds"]) - 1))) ** 0.8
        if rvis < 0.01:
            put(P, OFF, 0)
            for e_ in rims:
                put(e_, OFF, 0)
            continue
        R_ = rvis / 0.535
        put(P, (pd_["x"], pd_["y"], 0.0), rvis, (1.0, 0.85, min(1.0, PUD_T / (VIS * R_))))
        for k, e_ in enumerate(rims):
            a_ = 2 * math.pi * k / len(rims) + 0.3
            put(e_, (pd_["x"] + 0.92 * rvis * math.cos(a_), pd_["y"] + 0.78 * rvis * math.sin(a_), 0.0), min(0.045, 0.17 * rvis))  # raised rounded rim

for i_, e_, rec in EL_CH:  # bake every element channel per frame
    for k_ in range(3):
        fc_bake(MB, f"elements[{i_}].co", FRAMES, [c[k_] for c in rec["co"]], index=k_)
    fc_bake(MB, f"elements[{i_}].radius", FRAMES, rec["r"])
    if e_.type == "ELLIPSOID":
        for k_, ch in zip(("size_x", "size_y", "size_z"), ("sx", "sy", "sz")):
            fc_bake(MB, f"elements[{i_}].{k_}", FRAMES, rec[ch])
t_first = min(impacts)
bake_prop(GOO, "frag", [ss((f - t_first) / 4.0) for f in FRAMES])  # code fragments surface as the puddle settles
EVENTS += [dict(frame=int(round(t_first)) + 1, kind="puddle_spread_ooze", until=F1)]
print("goo elements", len(MB.elements), "blobs", len(impacts), "puddles", len(puddles), "first impact", round(t_first, 1))

kl = bpy.data.lights.new("melt_kick", "SPOT")  # narrow soft key from the front-above: speculars and volume on the creamy mass
kl.spot_size, kl.spot_blend, kl.shadow_soft_size = math.radians(34), 0.6, 0.3
kl.color = (0.85, 0.92, 1.0)
kl.volume_factor = 0.0
klo = bpy.data.objects.new("melt_kick", kl)
klo.location = (4.0, 7.2, 2.7)
C.look_at(klo, (4.0, 8.85, 0.7))
LIGHTS.objects.link(klo)
fc_bake(kl, "energy", FRAMES, [140.0 * ss((f - MELT0) / 10.0) for f in FRAMES])

# puddle glow on the vinyl (soft, from the lit glyph colours)
xs_ = [p_["x"] for p_ in puddles]
pl = bpy.data.lights.new("puddle_glow", "AREA")
pl.shape, pl.size, pl.size_y = "ELLIPSE", max(1.0, max(xs_) - min(xs_) + 0.4), 0.6
pl.color = (0.55, 0.75, 1.0)
pl.use_shadow = False
pl.volume_factor = 0.0
plo = bpy.data.objects.new("puddle_glow", pl)
plo.location = ((min(xs_) + max(xs_)) / 2, WALL_Y - 0.25, 0.06)
plo.rotation_euler = (math.pi, 0, 0)
LIGHTS.objects.link(plo)
fc_bake(pl, "energy", FRAMES, [10.0 * ss((f - t_first) / 30.0) for f in FRAMES])

# --------------------------------------------------------------------------- dust motes (deterministic slow drift, lit by the shafts)
M_dust = emit_mat("S07_dust_mat", "#FFF1DC", 0.05)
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
        vign = nb.m("MULTIPLY", nb.ss(0.45, 1.05, r), 0.16)  # gentler vignette (dark state must stay legible)
        alpha = nb.m("MAXIMUM", a_iris, vign)
        em = nt.nodes.new("ShaderNodeEmission")
        col = nb.mix(nb.m("SUBTRACT", 1.0, a_iris), dark, (0, 0, 0, 1))
        nb.L.new(col, em.inputs["Color"])
        em.inputs["Strength"].default_value = VEIL_GAIN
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
        em.inputs["Strength"].default_value = VEIL_GAIN  # exactly cancels the +EXPOSURE: hand-off frame unchanged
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
shutter = [0.1 + 0.4 * ss((f - TURN0) / 6.0) if f < TURN1 else 0.5 + 0.7 * ss((f - TURN1) / (CONTACT - TURN1)) for f in FRAMES]  # short shutter before the whip pan: falling drops stay round
fc_bake(sc, "render.motion_blur_shutter", FRAMES, shutter)
for cand in ("AgX - Medium High Contrast", "Medium High Contrast"):
    try:
        sc.view_settings.look = cand
        break
    except TypeError:
        pass
sc.view_settings.exposure = EXPOSURE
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
for k_, v_ in (("Threshold", 1.2), ("Strength", 0.16), ("Size", 0.3), ("Saturation", 1.0)):  # v3: bloom only on small sources, tight; text stays below the threshold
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
    handoff=[HANDOFF0, F1], wall_hit=[round(v, 3) for v in HIT], blobs=len(impacts), melt_phases=TYPING.get("melt_phases"), events=EVENTS), ensure_ascii=False, indent=1),
    encoding="utf-8")
print("S07", "yaw0", round(YAW0, 1), "hit", [round(v, 2) for v in HIT], "blobs", len(impacts), "first impact", round(t_first, 1),
      "events", len(EVENTS))
exit_anchor = bpy.data.objects.new("EXIT_ANCHOR_N", None)  # pose at the last frame (inside the navy streak frame)
exit_anchor.matrix_world = Matrix.Translation(cam_pos(F1)) @ cam_dir(F1).to_track_quat("-Z", "Y").to_matrix().to_4x4()
CAMC.objects.link(exit_anchor)
sc.frame_set(F0)
print("saved", C.save_scene(SCENE_ID))
