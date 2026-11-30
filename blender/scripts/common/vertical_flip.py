"""V — Vertical flip hand-off (5 → 6), shared by scene 5 (EXIT) and scene 6 (ENTRY). docs/storyboard.md → Transitions → V.

User brief 2026-11-30: after the Russian classroom has filled, the camera stays exactly where it is (no rise, no move toward
the ceiling). It tilts up slightly once (toward the ceiling), then turns in place through ONE very fast full vertical
rotation NOSE-DOWN (user, 2026-11-30: "the camera must turn DOWNWARD") — pitch about its own horizontal (local X) axis, so
the view sweeps down past the floor, under, behind, over and back to the front — with strong motion blur and a speed ramp. The cut sits at the fastest (blurriest) instant of the turn; when the rotation
stops, the camera is level in the stadium (scene 6 ENTRY).

Everything both files need lives here:
  * timing   — the turn takes FLIP_FRAMES frames (0.57 s) and is centred on the cut: flip_start(cut) … flip_start + FLIP_FRAMES,
               where `cut` is the first frame of scene 6; the midpoint (peak speed) falls between cut − 1 and cut;
  * angle    — pitch_offset(f, cut): degrees added to the camera's level pitch (positive = up). Scene 5: 0 → +TILT_DEG
               (the slight tilt-up, TILT_FRAMES, ends TILT_GAP frames before the turn), then nose-down +TILT_DEG → −360°
               (a 367° downward turn, smootherstep speed ramp). Scene 6 uses the same function for f ≥ cut and ends exactly
               level (offset −360° ≡ 0) at flip_end(cut);
  * look     — key_blur(): motion-blur shutter BLUR_SHUTTER on the turn frames (BASE_SHUTTER elsewhere); render the turn
               frames with motion_blur_steps ≥ BLUR_STEPS (render-time setting, see docs/storyboard.md);
  * position — fixed on every turn frame in both files (the rig only rotates).

Scene 5 (exit):  rig keyed with pitch = level_pitch + pitch_offset(f, cut) for f ≤ cut − 1
Scene 6 (entry): rig keyed with pitch = level_pitch + pitch_offset(f, cut) for cut ≤ f ≤ flip_end(cut), camera level at the end
"""

from __future__ import annotations

import math

FLIP_FRAMES = 17  # full 360° turn: 17 frames ≈ 0.57 s (brief: 0.5–0.6 s)
TILT_DEG = 7.0  # the slight tilt-up before the turn
TILT_FRAMES = 12
TILT_GAP = 2  # frames of stillness between the tilt and the turn
LENS = 35.0  # both sides of the cut
BASE_SHUTTER = 0.5
BLUR_SHUTTER = 1.0  # strong blur on the turn frames (≈ 40°/frame at the cut)
BLUR_STEPS = 6  # render the turn frames with at least this many EEVEE motion-blur steps


def flip_start(cut: int) -> float:
    """First frame of the turn (the midpoint is cut − 0.5, between the last scene-5 frame and the first scene-6 frame)."""
    return cut - 0.5 - FLIP_FRAMES / 2


def flip_end(cut: int) -> float:
    return flip_start(cut) + FLIP_FRAMES


def tilt_start(cut: int) -> float:
    return flip_start(cut) - TILT_GAP - TILT_FRAMES


def _smootherstep(t: float) -> float:
    t = 0.0 if t < 0 else 1.0 if t > 1 else t
    return t * t * t * (t * (6 * t - 15) + 10)


def _smoothstep(t: float) -> float:
    t = 0.0 if t < 0 else 1.0 if t > 1 else t
    return t * t * (3 - 2 * t)


def pitch_offset(f: float, cut: int) -> float:
    """Degrees of pitch (positive = up) added to the level camera at frame f (continuous across the cut): the slight
    tilt-up, then one full turn NOSE-DOWN (user, 2026-11-30), ending level at −360°."""
    tilt = TILT_DEG * _smoothstep((f - tilt_start(cut)) / TILT_FRAMES)
    turn = -(360.0 + TILT_DEG) * _smootherstep((f - flip_start(cut)) / FLIP_FRAMES)
    return tilt + turn


def angular_speed(f: float, cut: int) -> float:
    """Degrees per frame (central difference) — for the docs / sound cue peak."""
    return pitch_offset(f + 0.5, cut) - pitch_offset(f - 0.5, cut)


def is_turn_frame(f: int, cut: int) -> bool:
    return flip_start(cut) - 1 <= f <= flip_end(cut) + 1


def key_blur(scene, frames, cut: int) -> None:
    """Shutter BLUR_SHUTTER on the turn frames, BASE_SHUTTER elsewhere (constant keys)."""
    r = scene.render
    for f in frames:
        r.motion_blur_shutter = BLUR_SHUTTER if is_turn_frame(f, cut) else BASE_SHUTTER
        scene.keyframe_insert("render.motion_blur_shutter", frame=f)
    r.motion_blur_shutter = BASE_SHUTTER
    ad = scene.animation_data
    if ad is not None and ad.action is not None:
        import _common as C

        for fc in C.fcurves_of(scene):
            if fc.data_path.endswith("motion_blur_shutter"):
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"


if __name__ == "__main__":
    cut = 1110
    print("turn", flip_start(cut), "→", flip_end(cut), "tilt from", tilt_start(cut))
    for f in range(int(tilt_start(cut)) - 1, int(flip_end(cut)) + 2):
        print(f, round(pitch_offset(f, cut), 2), round(angular_speed(f, cut), 2))
