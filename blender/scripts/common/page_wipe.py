"""Page-sheet helpers shared by the book rigs (scene 4) and the book portal (common/book_portal.py).

History: this module used to hold the B "page wipe" hand-off (4 → 5, 2026-11-28), in which one glowing paper page
covered the lens on the cut. The user replaced it on 2026-11-30 with the book portal ("the screen must never turn flat
white") — see common/book_portal.py and docs/storyboard.md → Transitions → B. Only the sheet geometry remains here.

Page convention (scene 4's book pages): the sheet mesh lies in its local XZ plane (x = 0 … width from the hinge,
z = height) with local +Y as its front; a SIMPLE_DEFORM BEND about local Z curls x toward +Y, the angle spread over the
full width.
"""

from __future__ import annotations

import bmesh

NX, NZ = 24, 3  # default sheet subdivisions (width, height)


def page_sheet_bm(width: float, height: float, nx: int = NX, nz: int = NZ, uv: bool = True) -> bmesh.types.BMesh:
    """Flat sheet in local XZ (x 0 … width, z −h/2 … h/2), front = +Y, with UV (u along width, v along height)."""
    bm = bmesh.new()
    rows = [[bm.verts.new((width * i / nx, 0.0, height * (j / nz - 0.5))) for j in range(nz + 1)] for i in range(nx + 1)]
    uvl = bm.loops.layers.uv.new("UVMap") if uv else None
    for i in range(nx):
        for j in range(nz):
            f = bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]))
            f.normal_update()
            if f.normal.y < 0:
                f.normal_flip()
            if uvl is not None:
                for loop in f.loops:
                    co = loop.vert.co
                    loop[uvl].uv = (co.x / width, co.z / height + 0.5)
    return bm


def add_bend(ob, name: str = "bend"):
    m = ob.modifiers.new(name, "SIMPLE_DEFORM")
    m.deform_method = "BEND"
    m.deform_axis = "Z"
    m.angle = 0.0
    return m
