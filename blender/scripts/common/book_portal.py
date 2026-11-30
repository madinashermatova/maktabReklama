"""B — Book portal hand-off (4 → 5), shared by scene 4 (EXIT) and scene 5 (ENTRY). docs/storyboard.md → Transitions → B.

User decision 2026-11-30, replaces the page wipe (the screen must never turn flat white):
  1. end of scene 4: the hero book stays open in front of the lens and keeps riffling fast;
  2. warm golden light bursts out from between its pages (volumetric rays, glowing particles, pages lit from inside);
  3. the camera pushes into the glowing book and passes through its page;
  4. portal transit (≈ 0.5 s): a short tunnel of swirling golden light with page fragments and sparks streaming past
     the lens (geometry motion blur on the fragments, streaks in the tunnel texture) — always textured gold, never a
     flat white frame; highlights held by AgX + the shared exposure;
  5. scene 5: the tunnel dissolves from its far end toward the lens, the camera emerges into the empty grey Russian
     classroom and the portal glow fades.

Everything that is visible on both sides of the cut lives here and is a pure function of r = frame − CUT, so both files
render the transit identically whatever their rooms look like:
  * the tunnel   — an open cylinder parented to the film camera (radius R, length L along the view), emission-only
                   shader in object space (swirl + streaks + flow driven by a keyed time value), alpha band [0, far(r)];
  * fragments    — torn page scraps (emission paper) streaming from the far end past the lens on a swirl;
  * sparks       — tiny emissive beads, faster, on the same swirl;
  * look         — both files: AgX with LOOK, view exposure EXPOSURE, DOF off on the transit frames, glare threshold
                   ≥ GLARE_MIN_THRESHOLD, motion-blur shutter 0.5.
The burst itself (page glow, lights inside the book, local haze, burst sparks) belongs to the hero book and is built
in scene 4 from the curves below (glow(r), push(r)).

Timing (r = f − CUT; CUT = scene 5's first frame = 900):
  GLOW0  −28 (872)  the hero's pages start to glow            BURST −20 (880)  the light bursts (rays, sparks)
  PUSH0  −16 (884)  the camera pushes into the book           RIFFLE_LAST −15  last hero page flip starts
  CROSS   −5 (895)  the lens passes through the glowing page  (transit 895 → OPEN1, ≈ 0.5 s)
  OPEN0    5 (905)  the tunnel dissolves from the far end     OPEN1 15 (915) the room is fully revealed
  GLOW_GONE 18 (918) the last glow / fragments are gone
"""

from __future__ import annotations

import math
import random

import bmesh
import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

CUT_DEFAULT = 900

GLOW0, BURST, PUSH0, RIFFLE_LAST, CROSS = -28, -20, -16, -15, -5
OPEN0, OPEN1, GLOW_GONE = 5, 15, 18
TUNNEL_SHOW = CROSS - 3  # tunnel built up behind the book (hidden by it) from here

LOOK = "AgX - Medium High Contrast"  # view look of BOTH files (a look cannot be keyed)
EXPOSURE = -0.55  # view exposure of BOTH files (constant)
GLARE_MIN_THRESHOLD = 3.2  # both files: compositor glare threshold ≥ this
SHUTTER = 0.5  # motion-blur shutter on the transit frames in both files

R, L = 0.12, 4.0  # tunnel radius and length (m, camera space); walls fill the frame from ≈ 0.2 m on
TUNNEL_EMIT = 1.45  # emission strength of the tunnel (textured gold under AgX at EXPOSURE, no clipping)
FRAG_EMIT = 1.05
SPARK_EMIT = 6.0
N_FRAG, N_SPARK = 34, 110
SEED = 900

GOLD_RAMP = (  # tunnel colour ramp: deep amber lanes → gold → pale gold crests
    (0.00, (0.10, 0.028, 0.003)),
    (0.30, (0.48, 0.15, 0.018)),
    (0.55, (0.95, 0.42, 0.06)),
    (0.78, (1.00, 0.62, 0.18)),
    (1.00, (1.00, 0.80, 0.45)),
)


# --------------------------------------------------------------------------- curves (pure functions of r)


def _ss(t):
    t = 0.0 if t < 0 else 1.0 if t > 1 else t
    return t * t * (3 - 2 * t)


def glow(r: float) -> float:
    """0 → 1: the light inside the hero book (0.35 at the burst, 1 at the crossing)."""
    return 0.35 * _ss((r - GLOW0) / (BURST - GLOW0)) + 0.65 * _ss((r - BURST) / (CROSS - BURST)) ** 1.4


def push(r: float) -> float:
    """0 → 1 between PUSH0 and CROSS: ease-in (starts at rest, reaches the page at full speed)."""
    u = (r - PUSH0) / (CROSS - PUSH0)
    u = 0.0 if u < 0 else 1.0 if u > 1 else u
    return u * u


def far_edge(r: float) -> float:
    """Far end of the visible tunnel band (m). L while closed; in scene 5 it rushes toward the lens."""
    if r < OPEN0:
        return L + 0.5
    u = min(1.0, (r - OPEN0) / (OPEN1 - OPEN0))
    return (L + 0.5) * (1 - u) ** 1.6  # the hole reaches the frame corners at u ≈ 0.85


def veil(r: float) -> float:
    """The last of the portal glow at the lens (scene 5): full while the tunnel opens, fading out by GLOW_GONE."""
    if r < OPEN0:
        return 0.0
    return 1.0 - _ss((r - (OPEN1 - 4)) / (GLOW_GONE - (OPEN1 - 4)))


def tunnel_visible(r: float) -> bool:
    return TUNNEL_SHOW <= r <= OPEN1


def tunnel_emit(r: float) -> float:
    k = _ss((r - TUNNEL_SHOW) / 3)
    return TUNNEL_EMIT * (0.75 + 0.25 * k) * (1 - 0.35 * _ss((r - OPEN0) / (OPEN1 - OPEN0)))


# --------------------------------------------------------------------------- helpers


def _fcurve(idb, path, index):
    import _common as C

    return next(fc for fc in C.fcurves_of(idb) if fc.data_path == path and fc.array_index == max(index, 0))


def bake(idb, path, frames, values, index=-1, interp="LINEAR"):
    """One key per frame (fast path, same as the scene scripts' fc_bake)."""
    idb.keyframe_insert(data_path=path, index=index, frame=frames[0])
    fc = _fcurve(idb, path, index)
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


def bake_visible(ob, frames, vis):
    bake(ob, "hide_render", frames, [0 if v else 1 for v in vis], interp="CONSTANT")
    bake(ob, "hide_viewport", frames, [0 if v else 1 for v in vis], interp="CONSTANT")


def bake_local(ob, frames, mats):
    ob.rotation_mode = "QUATERNION"
    prev = None
    locs, quats, scales = [], [], []
    for m in mats:
        loc, q, s = m.decompose()
        if prev is not None and prev.dot(q) < 0:
            q.negate()
        prev = q
        locs.append(loc)
        quats.append(q)
        scales.append(s)
    for i in range(3):
        bake(ob, "location", frames, [p[i] for p in locs], index=i)
        bake(ob, "scale", frames, [s[i] for s in scales], index=i)
    for i in range(4):
        bake(ob, "rotation_quaternion", frames, [q[i] for q in quats], index=i)


def _no_light_influence(ob):
    """Portal geometry is a lens effect: it must not cast shadows on, light or reflect in either room."""
    ob.visible_shadow = False
    for attr in ("visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"):
        if hasattr(ob, attr):
            setattr(ob, attr, False)


def _blend_mode(m):
    for prop, val in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND")):
        try:
            setattr(m, prop, val)
        except (AttributeError, TypeError):
            pass
    m.use_backface_culling = False


class _NB:
    def __init__(self, nt):
        self.nt, self.N, self.L = nt, nt.nodes, nt.links

    def m(self, op, a, b=None, c=None, clamp=False):
        n = self.N.new("ShaderNodeMath")
        n.operation = op
        n.use_clamp = clamp
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                self.L.new(v, n.inputs[i])
        return n.outputs[0]

    def value(self, name, v=0.0):
        n = self.N.new("ShaderNodeValue")
        n.name = n.label = name
        n.outputs[0].default_value = v
        return n.outputs[0]


# --------------------------------------------------------------------------- materials


def tunnel_material(name="PORTAL_tunnel"):
    """Emission-only swirl in the tunnel's object space (x right, y up, −z = depth along the view).
    Keyed values: portal_t (= r), portal_far (far edge of the visible band, m), portal_emit (strength)."""
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    b = _NB(nt)
    tc = b.N.new("ShaderNodeTexCoord")
    sep = b.N.new("ShaderNodeSeparateXYZ")
    b.L.new(tc.outputs["Object"], sep.inputs[0])
    t = b.value("portal_t")
    far = b.value("portal_far", L + 0.5)
    emit = b.value("portal_emit", TUNNEL_EMIT)
    d = b.m("MULTIPLY", sep.outputs["Z"], -1.0)  # depth along the view
    ang = b.m("ARCTAN2", sep.outputs["Y"], sep.outputs["X"])
    # swirl: the pattern twists with depth and spins with time; it flows toward the lens
    a_big = b.m("ADD", b.m("ADD", ang, b.m("MULTIPLY", d, 1.9)), b.m("MULTIPLY", t, 0.22))
    a_fine = b.m("ADD", b.m("ADD", ang, b.m("MULTIPLY", d, 2.6)), b.m("MULTIPLY", t, 0.31))
    flow = b.m("ADD", b.m("MULTIPLY", d, 0.55), b.m("MULTIPLY", t, 0.42))

    def ring_noise(a, ka, kv, scale, detail, w_off):
        cx = b.m("MULTIPLY", b.m("COSINE", a), ka)
        cy = b.m("MULTIPLY", b.m("SINE", a), ka)
        cv = b.m("MULTIPLY", flow, kv)
        comb = b.N.new("ShaderNodeCombineXYZ")
        b.L.new(cx, comb.inputs[0])
        b.L.new(cy, comb.inputs[1])
        b.L.new(cv, comb.inputs[2])
        nz = b.N.new("ShaderNodeTexNoise")
        nz.noise_dimensions = "4D"
        nz.inputs["Scale"].default_value = scale
        nz.inputs["Detail"].default_value = detail
        nz.inputs["Roughness"].default_value = 0.55
        nz.inputs["W"].default_value = w_off
        b.L.new(comb.outputs[0], nz.inputs["Vector"])
        return nz.outputs["Fac"]

    big = ring_noise(a_big, 1.0, 1.0, 1.6, 3.0, 0.0)  # broad swirling arms
    streak = ring_noise(a_fine, 4.0, 0.35, 1.8, 5.0, 7.3)  # fine streaks stretched along the view (speed blur)
    v = b.m("ADD", b.m("MULTIPLY", big, 0.62), b.m("MULTIPLY", streak, 0.58))
    v = b.m("MULTIPLY_ADD", v, 1.65, -0.42)  # contrast: dark amber lanes between the gold arms
    ramp = b.N.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = GOLD_RAMP[0][0], (*GOLD_RAMP[0][1], 1)
    els[1].position, els[1].color = GOLD_RAMP[-1][0], (*GOLD_RAMP[-1][1], 1)
    for pos, col in GOLD_RAMP[1:-1]:
        e = els.new(pos)
        e.color = (*col, 1)
    b.L.new(v, ramp.inputs["Fac"])
    # brighter toward the far end (the light at the end of the tunnel), dimmer right at the lens
    depth_k = b.m("ADD", 0.55, b.m("MULTIPLY", b.m("MINIMUM", b.m("DIVIDE", d, L), 1.0, clamp=True), 0.75))
    # visible band [0, far] with a noisy, glowing dissolve edge (scene 5)
    jit = ring_noise(a_big, 2.0, 2.2, 2.4, 2.0, 3.1)
    soft = b.m("ADD", b.m("MULTIPLY", far, 0.22), 0.015)
    edge_d = b.m("ADD", far, b.m("MULTIPLY", b.m("SUBTRACT", jit, 0.5), soft))
    inside = b.m("DIVIDE", b.m("SUBTRACT", edge_d, d), soft)
    alpha = b.m("MINIMUM", b.m("MAXIMUM", inside, 0.0), 1.0, clamp=True)
    rim = b.m("MULTIPLY", b.m("SUBTRACT", 1.0, alpha), alpha)  # 0 … 0.25 on the dissolve edge
    rim_k = b.m("ADD", 1.0, b.m("MULTIPLY", rim, 3.2))
    strength = b.m("MULTIPLY", b.m("MULTIPLY", emit, depth_k), rim_k)
    em = b.N.new("ShaderNodeEmission")
    b.L.new(ramp.outputs["Color"], em.inputs["Color"])
    b.L.new(strength, em.inputs["Strength"])
    tr = b.N.new("ShaderNodeBsdfTransparent")
    mix = b.N.new("ShaderNodeMixShader")
    b.L.new(alpha, mix.inputs["Fac"])
    b.L.new(tr.outputs[0], mix.inputs[1])
    b.L.new(em.outputs[0], mix.inputs[2])
    out = b.N.new("ShaderNodeOutputMaterial")
    b.L.new(mix.outputs[0], out.inputs["Surface"])
    _blend_mode(m)
    return m


def fragment_material(name="PORTAL_fragment"):
    """Torn page scrap lit gold from the tunnel: emission-only warm paper with fibres and a few faint print dashes."""
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    b = _NB(nt)
    tc = b.N.new("ShaderNodeTexCoord")
    mp = b.N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (60.0, 14.0, 1.0)
    b.L.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = b.N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    nz.inputs["Detail"].default_value = 5.0
    b.L.new(mp.outputs[0], nz.inputs["Vector"])
    wave = b.N.new("ShaderNodeTexWave")  # faint print lines (unreadable)
    wave.wave_type = "BANDS"
    wave.bands_direction = "Y"
    wave.inputs["Scale"].default_value = 55.0
    b.L.new(tc.outputs["Object"], wave.inputs["Vector"])
    lines = b.m("MULTIPLY", b.m("GREATER_THAN", wave.outputs["Fac"], 0.82), 0.25)
    k = b.m("SUBTRACT", b.m("MULTIPLY_ADD", nz.outputs["Fac"], 0.25, 0.88), lines)
    comb = b.N.new("ShaderNodeCombineColor")
    b.L.new(b.m("MULTIPLY", k, 1.0), comb.inputs[0])
    b.L.new(b.m("MULTIPLY", k, 0.74), comb.inputs[1])
    b.L.new(b.m("MULTIPLY", k, 0.42), comb.inputs[2])
    em = b.N.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = FRAG_EMIT
    b.L.new(comb.outputs[0], em.inputs["Color"])
    out = b.N.new("ShaderNodeOutputMaterial")
    b.L.new(em.outputs[0], out.inputs["Surface"])
    m.use_backface_culling = False
    return m


def veil_material(name="PORTAL_veil"):
    """Soft gold glow right at the lens: alpha rises from the centre to the frame edges; keyed portal_veil (0 … 1)."""
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    b = _NB(nt)
    tc = b.N.new("ShaderNodeTexCoord")
    sep = b.N.new("ShaderNodeSeparateXYZ")
    b.L.new(tc.outputs["Object"], sep.inputs[0])
    rr = b.m("SQRT", b.m("ADD", b.m("MULTIPLY", sep.outputs["X"], sep.outputs["X"]),
                         b.m("MULTIPLY", b.m("MULTIPLY", sep.outputs["Y"], sep.outputs["Y"]), 3.2)))
    k = b.value("portal_veil")
    radial = b.m("MINIMUM", b.m("DIVIDE", rr, 0.016), 1.0, clamp=True)  # 0 centre … 1 frame edge (disc at 3 cm)
    alpha = b.m("MULTIPLY", k, b.m("ADD", 0.12, b.m("MULTIPLY", b.m("POWER", radial, 1.8), 0.62)))
    em = b.N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.58, 0.16, 1)
    em.inputs["Strength"].default_value = 1.2
    tr = b.N.new("ShaderNodeBsdfTransparent")
    mix = b.N.new("ShaderNodeMixShader")
    b.L.new(alpha, mix.inputs["Fac"])
    b.L.new(tr.outputs[0], mix.inputs[1])
    b.L.new(em.outputs[0], mix.inputs[2])
    out = b.N.new("ShaderNodeOutputMaterial")
    b.L.new(mix.outputs[0], out.inputs["Surface"])
    _blend_mode(m)
    return m


def spark_material(name="PORTAL_spark"):
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.58, 0.18, 1.0)
    em.inputs["Strength"].default_value = SPARK_EMIT
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m


# --------------------------------------------------------------------------- geometry


def tunnel_mesh(name="PORTAL_tunnel"):
    """Tube along −Z (z = +0.02 … −L), normals facing the axis, rings denser near the lens; the last 12 % closes
    smoothly to a point on the axis (the bright core at the end of the tunnel, no flat cap)."""
    bm = bmesh.new()
    seg = 72
    zs = [0.02] + [-(L * (i / 52) ** 1.8) for i in range(1, 53)]

    def radius(z):
        u = (-z - 0.88 * L) / (0.12 * L)
        return R if u <= 0 else R * math.cos(0.5 * math.pi * min(1.0, u)) + 1e-4

    rings = [[bm.verts.new((radius(z) * math.cos(2 * math.pi * k / seg), radius(z) * math.sin(2 * math.pi * k / seg), z))
              for k in range(seg)] for z in zs]
    for a, c in zip(rings, rings[1:]):
        for k in range(seg):
            bm.faces.new((a[k], a[(k + 1) % seg], c[(k + 1) % seg], c[k]))
    tip = bm.verts.new((0.0, 0.0, -L - 0.02))
    for k in range(seg):
        bm.faces.new((rings[-1][k], rings[-1][(k + 1) % seg], tip))
    bm.normal_update()
    for f in bm.faces:  # face the axis / the lens
        cen = f.calc_center_median()
        inward = Vector((-cen.x, -cen.y, 0.3 * R))
        if f.normal.dot(inward) < 0:
            f.normal_flip()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def scrap_mesh(name, rng):
    """Torn page scrap: an irregular 6–8-gon, 1.6–4.2 cm, in local XY (front = +Z)."""
    bm = bmesh.new()
    n = rng.randint(6, 8)
    w = rng.uniform(0.016, 0.042)
    h = w * rng.uniform(0.6, 1.25)
    vs = []
    for i in range(n):
        a = 2 * math.pi * (i + rng.uniform(-0.25, 0.25)) / n
        rr = rng.uniform(0.75, 1.0)
        vs.append(bm.verts.new((0.5 * w * rr * math.cos(a), 0.5 * h * rr * math.sin(a), 0.0)))
    bm.faces.new(vs)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def spark_mesh(name="PORTAL_spark"):
    me = bpy.data.meshes.get(name)
    if me is not None:
        return me
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


# --------------------------------------------------------------------------- streams (deterministic; identical in both files)


def _streams():
    """Fragments and sparks: (kind, index, spawn r, start depth, speed m/frame, radius, angle0, swirl rad/frame, size)."""
    rng = random.Random(SEED)
    items = []
    for i in range(N_FRAG):
        items.append(dict(kind="frag", i=i, ts=rng.uniform(CROSS - 16, OPEN0 + 1), d0=rng.uniform(L * 0.7, L * 0.95),
                          v=rng.uniform(0.22, 0.42), rho=rng.uniform(0.028, 0.095), a0=rng.uniform(0, 2 * math.pi),
                          w=rng.uniform(0.10, 0.18), tumble=rng.uniform(0.2, 0.45), ph=rng.uniform(0, 6.3)))
    for i in range(N_SPARK):
        items.append(dict(kind="spark", i=i, ts=rng.uniform(CROSS - 14, OPEN0 + 2), d0=rng.uniform(L * 0.5, L * 0.98),
                          v=rng.uniform(0.32, 0.62), rho=rng.uniform(0.02, 0.105), a0=rng.uniform(0, 2 * math.pi),
                          w=rng.uniform(0.12, 0.22), size=rng.uniform(0.0014, 0.0032), ph=rng.uniform(0, 6.3)))
    return items


def stream_pose(it, r):
    """Camera-space matrix (local −Z = view) of a stream item at relative frame r, and whether it is visible."""
    age = r - it["ts"]
    d = it["d0"] - it["v"] * age
    a = it["a0"] + it["w"] * age
    p = Vector((it["rho"] * math.cos(a), it["rho"] * math.sin(a), -d))
    vis = (age >= 0 and d > -0.12 and r >= CROSS - 1 and r <= GLOW_GONE
           and not (r >= OPEN0 and d > far_edge(r)))  # never in the open room beyond the dissolving tunnel
    grow = _ss(age / 3)
    if it["kind"] == "spark":
        s = it["size"] * grow
        return Matrix.LocRotScale(p, Quaternion(), Vector((s, s, s * 3.5))), vis  # stretched along the flow
    q = (Euler((0.0, 0.0, a + math.pi / 2)).to_quaternion()
         @ Quaternion((1, 0, 0), 1.2 + it["tumble"] * age + 0.4 * math.sin(it["ph"] + 0.3 * age))
         @ Quaternion((0, 1, 0), 0.5 * math.sin(it["ph"] + it["tumble"] * age)))
    return Matrix.LocRotScale(p, q, Vector((grow, grow, grow))), vis


# --------------------------------------------------------------------------- build + key


def build(cam, coll, frames, cut: int = CUT_DEFAULT, name: str = "PORTAL"):
    """Tunnel + fragments + sparks, parented to the film camera and keyed over `frames` (absolute)."""
    frames = list(frames)
    rs = [f - cut for f in frames]
    root = bpy.data.objects.new(f"{name}_root", None)
    root.parent = cam
    coll.objects.link(root)

    tun = bpy.data.objects.new(f"{name}_tunnel", tunnel_mesh(f"{name}_tunnel"))
    tun.data.materials.append(tunnel_material())
    tun.parent = root
    _no_light_influence(tun)
    coll.objects.link(tun)
    nt = tun.data.materials[0].node_tree
    for node_name, fn in (("portal_t", lambda r: float(r)), ("portal_far", far_edge), ("portal_emit", tunnel_emit)):
        bake(nt, f'nodes["{node_name}"].outputs[0].default_value', frames, [fn(r) for r in rs])
    bake_visible(tun, frames, [tunnel_visible(r) for r in rs])

    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=48, radius=0.03)
    vme = bpy.data.meshes.new(f"{name}_veil")
    bm.to_mesh(vme)
    bm.free()
    vl = bpy.data.objects.new(f"{name}_veil", vme)
    vl.data.materials.append(veil_material())
    vl.parent = root
    vl.location = (0.0, 0.0, -0.03)
    _no_light_influence(vl)
    coll.objects.link(vl)
    bake(vl.data.materials[0].node_tree, 'nodes["portal_veil"].outputs[0].default_value', frames, [veil(r) for r in rs])
    bake_visible(vl, frames, [OPEN0 <= r <= GLOW_GONE for r in rs])

    rng = random.Random(SEED + 1)
    objs = []
    for it in _streams():
        if it["kind"] == "frag":
            ob = bpy.data.objects.new(f"{name}_frag{it['i']:02d}", scrap_mesh(f"{name}_frag{it['i']:02d}", rng))
            ob.data.materials.append(fragment_material())
        else:
            ob = bpy.data.objects.new(f"{name}_spark{it['i']:03d}", spark_mesh())
            ob.data.materials.append(spark_material())
        ob.parent = root
        _no_light_influence(ob)
        coll.objects.link(ob)
        poses = [stream_pose(it, r) for r in rs]
        if not any(v for _, v in poses):
            bpy.data.objects.remove(ob)
            continue
        bake_local(ob, frames, [m for m, _ in poses])
        bake_visible(ob, frames, [v for _, v in poses])
        objs.append(ob)
    return dict(root=root, tunnel=tun, veil=vl, streams=objs)


def key_look(scene, cam, frames, cut: int = CUT_DEFAULT):
    """Both files: AgX LOOK + EXPOSURE (checked), DOF off from the crossing to the start of the dissolve, shutter."""
    vs = scene.view_settings
    if vs.view_transform != "AgX" or vs.look != LOOK or abs(vs.exposure - EXPOSURE) > 1e-6:
        raise ValueError(f"book_portal: view must be AgX / {LOOK!r} / exposure {EXPOSURE} (is {vs.view_transform!r} / "
                         f"{vs.look!r} / {vs.exposure})")
    if scene.animation_data and scene.animation_data.action:
        import _common as C

        if any(fc.data_path.endswith("exposure") for fc in C.fcurves_of(scene)):
            raise ValueError("book_portal: the view exposure must not be animated (it must match across the cut)")
    dof = cam.data.dof
    was = dof.use_dof
    frames = list(frames)
    bake(cam.data, "dof.use_dof", frames, [0 if CROSS <= f - cut < OPEN0 else int(was) for f in frames], interp="CONSTANT")


def transit_frames(cut: int = CUT_DEFAULT):
    return range(cut + CROSS, cut + OPEN1 + 1)
