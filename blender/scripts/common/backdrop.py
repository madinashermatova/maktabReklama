"""Classroom window backdrop: the opposite school wing in the style of the real left building (cream/beige render with a
soft tone variation, three storeys, brown roof edge, white window frames with transoms) + branching trees with leaves,
a lawn and paving — seen out of focus through the classroom windows.

Geometry and materials are an exact copy of scene 4's approved backdrop (scene_04_english.py → "exterior: cream school
building + trees", 2026-11-28), parameterised by the window wall so another classroom can face it: a point at distance d
outside the window wall is at x = wall_x + out_sign · d. Scene 4 keeps its own inline copy (its frames are approved and
are not rebuilt from this module); scene 5 uses this module (user, 2026-11-30: "reuse the improved scene 4 backdrop").

    backdrop.build(coll, wall_x=9.0, out_sign=+1, prefix="S05", principled=..., new_obj=..., box=..., NB=...)
"""

from __future__ import annotations

import random

import bmesh


def build(coll, wall_x, out_sign, prefix, principled, new_obj, box, NB, hex_rgba, KB):
    def X(d):
        return wall_x + out_sign * d

    def xr(d0, d1):
        a, b = X(d0), X(d1)
        return (a, b) if a <= b else (b, a)

    ext_m = KB.exterior_materials()
    m_cream = principled(f"{prefix}_ext_cream_render", hex_rgba("#E0D3B6"), rough=0.88)
    cb = NB(m_cream.node_tree)
    cp = next(n for n in m_cream.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    ctc = cb.N.new("ShaderNodeTexCoord")
    cnz = cb.N.new("ShaderNodeTexNoise")
    cnz.inputs["Scale"].default_value = 0.4
    cb.link(ctc.outputs["Object"], cnz.inputs["Vector"])
    cb.link(cb.mix(cb.m("MULTIPLY", cnz.outputs["Fac"], 0.6), hex_rgba("#E0D3B6"), hex_rgba("#CDBE9E")), cp.inputs["Base Color"])
    m_roof = principled(f"{prefix}_ext_roof_brown", hex_rgba("#6A4631"), rough=0.5, metallic=0.2)
    m_wframe = principled(f"{prefix}_ext_window_white", hex_rgba("#ECEBE6"), rough=0.5)
    m_wglass = principled(f"{prefix}_ext_window_glass", hex_rgba("#3E4C57"), rough=0.08, metallic=0.4)
    m_ground = principled(f"{prefix}_ext_paving", hex_rgba("#B8B0A2"), rough=0.85)
    m_lawn = principled(f"{prefix}_ext_lawn", hex_rgba("#5E7F3A"), rough=0.95)
    F = 26.0  # facade distance from the window wall (scene 4: EXT_X = −26)
    eave = 10.4
    bm = bmesh.new()
    box(bm, *xr(0.3, 140), -60, 90, -0.32, -0.30)
    new_obj("ext_paving", bm, [m_ground], coll=coll)
    bm = bmesh.new()
    box(bm, *xr(6.5, 20), -30, 40, -0.30, -0.28)
    new_obj("ext_lawn", bm, [m_lawn], coll=coll)
    bm = bmesh.new()
    box(bm, *xr(F, F + 14), -25, 55, -0.3, eave)
    new_obj("ext_cream_building", bm, [m_cream], coll=coll, bevel=0.01)
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in ((X(F - 0.45), -25.45, eave - 0.05), (X(F - 0.45), 55.45, eave - 0.05),
                                    (X(F + 7.0), 55.45, eave + 1.1), (X(F + 7.0), -25.45, eave + 1.1))]
    bm.faces.new(vs)
    rf = new_obj("ext_roof", bm, [m_roof], coll=coll)
    rf.modifiers.new("Thick", "SOLIDIFY").thickness = 0.1
    bm = bmesh.new()
    box(bm, *xr(F - 0.5, F + 0.05), -25.45, 55.45, eave - 0.3, eave)  # brown roof edge (fascia)
    new_obj("ext_roof_fascia", bm, [m_roof], coll=coll, bevel=0.005)
    bm_f, bm_g = bmesh.new(), bmesh.new()
    for fl in range(3):
        z0 = 0.9 + fl * 3.15
        y = -23.0
        while y < 53:
            box(bm_f, *xr(F - 0.06, F + 0.02), y - 0.06, y + 1.26, z0 - 0.06, z0 + 1.56)
            box(bm_f, *xr(F - 0.12, F + 0.02), y - 0.1, y + 1.3, z0 - 0.1, z0 - 0.04)
            box(bm_g, *xr(F - 0.07, F - 0.06), y + 0.07, y + 1.13, z0 + 0.07, z0 + 1.43)
            box(bm_f, *xr(F - 0.085, F - 0.07), y + 0.58, y + 0.62, z0 + 0.07, z0 + 1.43)
            box(bm_f, *xr(F - 0.085, F - 0.07), y + 0.07, y + 1.13, z0 + 1.0, z0 + 1.04)
            y += 2.6
    new_obj("ext_window_frames", bm_f, [m_wframe], coll=coll)
    new_obj("ext_window_glass", bm_g, [m_wglass], coll=coll)
    bark = principled(f"{prefix}_ext_bark", hex_rgba("#4A3B30"), rough=0.85)
    leaf = ext_m["leaf_card"]
    for i, (d, ty, th) in enumerate(((9.5, 16.5, 8.8), (13.0, 23.0, 9.6), (8.0, 28.5, 8.2), (15.5, 12.5, 9.0),
                                     (11.0, -5.0, 9.2), (17.0, 31.0, 10.0))):
        KB.make_branching_tree(f"ext_tree_{i}", (X(d), ty, -0.3), coll, bark, leaf, random.Random(40 + i), height=th,
                               depth=5, leaf_size=0.16, leaves_per_twig=110, trunk_r=0.18)
