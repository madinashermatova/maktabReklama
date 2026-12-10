# Storyboard — ZIYO YOG’DUSI commercial

30 fps · frames are absolute film frames (0–2354 since 2026-12-09, scene 7 → 8.5 s; 0–2339 from 2026-11-30; `src/timeline.ts` is the only source of ranges). Timeline revised 2026-11-27: scene 2 → 8 s (270–509), scene 3 moved to 510–659 (not re-rendered: its `.blend` and frames keep their 450–599 numbering, `blendFrom` in `src/timeline.ts`; Blender frame = film frame − 60), scene 5 → 5 s, scene 6 → 7 s; total still 75 s. **Revised 2026-11-28 (user):** scene 4 → 8 s (660–899), the second taken from scene 10 (5 → 4 s, then 1950–2069); scenes 5–9 shift by +30 frames. **Revised 2026-11-30 (user brief, scene 5):** scene 5 → 7 s (900–1109); scenes 6–11 shift by +60 frames; total 77 s = 2310 frames. **Revised 2026-11-30 (user, scene 6 revision):** scene 6 → 8 s (1110–1349); scenes 7–11 shift by +30 frames; total 78 s = 2340 frames (0–2339). No people, no voice, no subtitles.
One school day, morning (scene 2) to evening (scene 9); every room has its own atmosphere and camera language (`docs/design-language.md` → Room atmospheres, binding). CCTV cameras only in scene 3 (exception: the real camera in the entrance photo / replica).
Lens values are full-frame equivalent (36 mm sensor). "KF" = key frame.
Sound cues listed here are copied into `docs/sound-cues.md` once frames are locked; all SFX are made with ElevenLabs `text_to_sound_effects` into `assets/audio/sfx/`. Music: your licensed instrumental track (`assets/audio/music/`), edited to hit the marked accents.

---

## Transitions

The floor-slab pass is the default; nine transition types are used in total (N added 2026-12-09). Every transition moves the camera downward (or forward-and-down) and has a matched EXIT/ENTRY definition. Camera paths on both sides of every cut come from one shared module (`blender/scripts/common/camera_handoff.py`).

| Cut | Frame (exit → entry) | Type | Motivation |
|---|---|---|---|
| 1 → 2 | 269 → 270 | **D — Photo-to-3D dissolve** (user decision 2026-11-26) | The camera pushes into the real entrance photo on the website; the photo dissolves into the 3D replica seen from the solved photo camera; the camera then moves toward the guard booth and the Face ID turnstile beside it |
| 2 → 3 | 509 → 510 | **S — Floor-slab pass** (default) | After the turnstile the camera glides into the courtyard toward the glass cafeteria, tilts down and sinks into the paving, on into the slab (matched to scene 3's existing ENTRY) |
| 3 → 4 | 659 → 660 | **C — Lens pass** (user decision 2026-11-26, replaces F) | The corridor dome camera turns to face us; the camera pushes forward-and-down into its coated lens; inside the lens the frame goes dark, and scene 4 opens from that darkness onto the English class from a high corner — no camera in the classroom, no CCTV look (rule: CCTV only in scene 3) |
| 4 → 5 | 899 → 900 | **B — Book portal** (user decision 2026-11-30; replaces the page wipe of 2026-11-28, which replaced S) | The breeze becomes a vortex of books; the hero book stops in front of the lens, riffling; golden light bursts out of it, the camera pushes into the book and through its page into a short golden portal tunnel; in scene 5 the tunnel dissolves and the camera emerges into the empty grey Russian classroom. Never a flat white frame |
| 5 → 6 | 1109 → 1110 | **V — Vertical flip** (user brief 2026-11-30; replaces W) | The filled classroom; the camera stays in place, tilts up slightly, then one very fast full pitch turn NOSE-DOWN (user, 2026-11-30); the cut sits at the fastest, blurriest instant; scene 6 ends the turn level in the stadium (`common/vertical_flip.py`) |
| 6 → 7 | 1349 → 1350 | **X — Black-hole vortex** (user revision 2026-11-30; replaces W) | The space inside goal A's mouth becomes a swirling dark vortex (blue edge glow, layered, never a flat black square); the camera lifts off, rolls right → left around its forward axis and dives in; darkness fills the frame and scene 7 opens from that darkness |
| 7 → 8 | 1604 → 1605 | **N — Wall dive into navy streaks** (user brief 2026-12-09; replaces S) | The camera yaws left toward the rack and the “</>” sign and dives forward-and-down into the left wall (exponential ease-in, motion blur, light RGB split); it passes through into a navy #0B1F4B frame with horizontal light streaks; scene 8 opens from that navy streak frame |
| 8 → 9 | 1844 → 1845 | **H — Haze match** | Camera descends into the plov steam; warm white haze fills the frame; it resolves into the glow of the dormitory's frosted ceiling lamp |
| 9 → 10 | 2054 → 2055 | **S → P — Slab, then film-strip pull-back** (Remotion) | The slab frame shrinks into one cell of the vertical film strip |
| 10 → 11 | 2174 → 2175 | **L — Point-of-light** | The last strip frame collapses to a point of light that blooms into the wordmark |

### S — Floor-slab pass (default)
Shared slab kit piece `PIECE_slab` in `blender/kit/school_kit.blend` (1.2 m thick: concrete decks, sealed cavity with ribs, cable trays, duct, warm LED strips). The cut sits at the slab midpoint.

| Property | EXIT (last frame of N) = ENTRY (first frame of N+1) |
|---|---|
| Position | empty `HANDOFF` at slab midpoint; X/Y = 0 in handoff space |
| Rotation | looking straight down (−Z), roll 0°, image "up" = scene +Y |
| Focal length | 24 mm, DOF off during the pass |
| Motion | descending 0.12 m/frame (3.6 m/s), constant ±6 frames around the cut; ENTRY = EXIT pose advanced one frame |
| Light | slab interior only: warm-white LED strips 4000 K. Both scene files call `C.key_slab_isolation(first, last)` for the frames the camera is inside the slab (world strength 0, exposure `SLAB_EXPOSURE`, switched while the camera is inside a solid deck) — verified identical cut frame under different presets (`kit_slab_test.py`) |
| Kit | `PIECE_slab` (`blender/scripts/kit_slab.py`); anchor = `C.slab_handoff_matrix(instance)`; probes = `C.add_slab_probe(instance)` |

### D — Photo-to-3D dissolve (1 → 2) — replaces the former G screen-glass pass (user decision 2026-11-26)
Reference: `assets/reference/entrance_front.jpg` (the real entrance). Hero image: `tools/hero_sky.py` (sky replaced only).

**Camera solve of the photo** (`blender/scripts/build_entrance.py`, values stored in `entrance.blend` → scene `photo_solve`):
| Quantity | Value | How |
|---|---|---|
| Orientation | level (verticals vertical), facade parallel to the image (yaw < 1°) | vertical edges; signboard top edge slope 0.005 |
| Principal point = street vanishing point | (681, 478) px of 1280 × 720 → lens shift x −0.032, y +0.092 | least-squares of left/right roof edges, right plinth, wall cable (spread ±10 px). 478 ≈ the centre of a 4:3 frame cropped to 16:9 |
| Focal length | f ≈ 545 px ±10 % → **15.3 mm** on a 36 mm sensor (an ultra-wide phone lens) | square checker paving: f = (y − y_h) · column period / row period |
| Camera height / distance | **1.40 m**, entrance facade at **8.48 m** — ASSUMED scale | booth door ≈ 2.2 m, paving tile ≈ 0.24 m; replace with one real measurement (gate height or pillar width) when available |

| Property | EXIT 269 (scene 1, Remotion/website) | ENTRY 270 (scene 2, Blender) |
|---|---|---|
| Frame content | the hero photo fills the frame, pushed in **1.174×** around its centre | the 3D replica from `CAM_S02_START` — same framing; the photo cross-dissolves to the render over 270–285 |
| Camera | (2D push-in) | position (0, 0, 1.40), looking +Y, level; **18 mm** = 15.33 mm × 1.174, shifts × 1.174 (lens rule: never wider than 18 mm in the film; the 15.3 mm `CAM_PHOTO_MATCH` is a measurement camera only) |
| Motion | push-in eases to a constant 1.0 %/frame scale rate ±6 frames | forward (+Y) 0.03 m/frame, matching the apparent push-in, then eases on toward the guard booth |
| Light | photo with the replaced morning sky | `W_entrance_morning` sky + sun 5400 K from the right (34°), same look as the hero sky |

### C — Lens pass (3 → 4) — replaces the former F feed match (user decision 2026-11-26)
| Property | EXIT 659 (scene 3; `.blend` frame 599) | ENTRY 660 (scene 4) |
|---|---|---|
| Frame content | inside the dome camera's lens: camera 12 mm behind the coated front element, looking down the barrel — near-black, faint green/purple coating ring | the same near-black frame (matched luminance, faint neutral glint); over 660–675 the darkness opens like an iris onto the sunlit English classroom from a high corner — a purely cinematic reveal: no camera object in the room, no CCTV look |
| Camera | 35 mm, looking along the lens axis (forward and 2.3° down), anchor `EXIT_ANCHOR_C` in `s03_cctv.blend` | 35 mm, high corner of the classroom, same forward-and-down direction |
| Motion | forward-and-down 0.01 m/frame, constant ±6 frames (`C.HANDOFF_TYPES["C"]`) | same, then a slow glide into the room |
| Light | none inside the lens (EEVEE: only reflections) | dark → English-class morning sun 4700 K |
| Note | CCTV cameras appear only in scene 3 (user, 2026-11-26) — scene 4 shows none | |

### B — Book portal (4 → 5) — user decision 2026-11-30, replaces the page wipe
The camera enters the hero book and travels through a short golden portal into scene 5. **The screen never turns flat white:** every frame is textured gold (print on the glowing pages, swirl and streaks in the tunnel), highlights held by AgX Medium High Contrast at exposure −0.55 (no pixel at 255 on all three channels in the test stills). Everything visible on both sides of the cut is one shared module, `blender/scripts/common/book_portal.py`, a pure function of r = frame − 900, so both files render the transit identically whatever their rooms look like. Times below: absolute film frames (r in brackets).

| Phase | Frames | What happens | How |
|---|---|---|---|
| Riffle | 869–885 | The hero book hovers 0.5 m in front of the lens, open, riffling fast (the last flip starts at 885 (r −15) and lands by 893, before the book comes close) | scene 4 book rig |
| Glow | 872 (−28) → | The pages begin to glow from inside: warm gold emission on the hero's pages and page blocks (print colour × gold, so the print stays visible); a warm light at the gutter and a spot behind the book light the thin pages through | `BP.glow(r)`: 0 → 0.35 at 880 → 1 at 895; materials `S04_paper_portal`, `S04_page_block_portal`; lights `S04_portal_gutter`, `S04_portal_back` |
| Burst | 880 (−20) → 894 | Light bursts out from between the pages: 22 volumetric light shafts radiate from the gutter across the pages and past the book's edges, flickering as the pages move; ≈ 110 glowing sparks shed from the pages drift toward the lens; a light local haze; the white bounce fill gives way to the gold light (876–890) | emission volumes `S04_portal_shaft*` (real 3D volumes in book space), `S04_portal_burst*`, `S04_portal_haze` |
| Push-in | 884 (−16) → 895 | The camera pushes into the glowing book: relative to the lens the book comes in with an ease-in (from rest to ≈ 0.09 m/frame) and slides so the lens meets the middle of the right-hand page; DOF follows it (rack to the page) | `BP.push(r)` on the hero's camera-space hover; the world camera path is unchanged (frames ≤ 871 identical to the approved draft) |
| Enter | 894 → 895 (−5) | The lens passes through the glowing page (book-space lens position 894: x 0.079, y −0.003 m — mid-page, 9 cm in front; 895: through it); the book is hidden from 895 | checked in the build (`hero_crossing`, `hero_flip_camera`: 0 issues) |
| Transit | 895 → 913 (−5 … 13) — ≈ 0.6 s, fully enclosed 895–905 | A tunnel of swirling golden light (radius 0.12 m, 4 m long, parented to the camera; twisted arms, fine streaks stretched along the view = speed blur, flowing toward the lens, a bright core at the far end); 34 torn page scraps and ≈ 110 sparks stream from the far end past the lens on the swirl (geometry motion blur, shutter 0.5) | `BP.build()`: `PORTAL_tunnel` (emission-only, keyed `portal_t`, `portal_far`, `portal_emit`), `PORTAL_frag*`, `PORTAL_spark*` — none of it lights, shadows or reflects in either room |
| **CUT** | **899 → 900** | Inside the tunnel. Scene 5 builds the same portal keyed from 895, so its frame 899 can be rendered and compared with scene 4's 899 | |
| Emerge | 905 (5) → 913 (13) | The tunnel dissolves from its far end toward the lens along a noisy, glowing edge: the empty grey Russian classroom appears in the centre and opens out to the frame edges | `far_edge(r)` (cubic) |
| Glow fades | 905 → 918 (18) | The last sparks and scraps fly past; a warm glow light at the lens fades to 0 by 918 | `S05_portal_glow` |
| Camera | 893–906 | 35 mm, forward 0.01 m/frame along the view (`C.HANDOFF_TYPES["B"]`); invisible inside the tunnel; DOF off 895–904 (`BP.key_look`) | |
| Look | both files | AgX, view look `BP.LOOK` = "AgX - Medium High Contrast" (a look cannot be keyed), view exposure `BP.EXPOSURE` = −0.55, constant (`key_look` refuses an animated exposure), glare threshold ≥ 3.2, motion-blur shutter 0.5 | |

### V — Vertical flip (5 → 6) — user brief 2026-11-30, replaces W
The camera stays exactly where it is (no rise, no move). It tilts up slightly once toward the ceiling (7°, 12 frames), holds 2 frames, then turns in place through ONE very fast full pitch turn **nose-down** about its own horizontal axis (user, 2026-11-30: the view rotates down past the floor and all the way around; +7° → −360°, i.e. 367° in 17 frames ≈ 0.57 s, smootherstep speed ramp, peak ≈ 40°/frame), centred on the cut 1109 → 1110 — the cut sits at the fastest, blurriest instant (shutter 1.0 on the turn frames, 0.5 elsewhere; ≥ 6 motion-blur steps). Scene 6 finishes the turn and ends level in the stadium. 35 mm both sides. Shared module `blender/scripts/common/vertical_flip.py` (timing, angle, blur).

### X — Black-hole vortex (6 → 7) — user revision 2026-11-30, replaces W
| Property | EXIT 1349 | ENTRY 1350 |
|---|---|---|
| Frame content | darkness: the camera is inside the vortex tunnel behind goal A's mouth — near-black (≤ 3/255) with a faint deep-blue drift | the same darkness; scene 7 (IT room) opens from it |
| Camera | 24 mm, moving forward-and-down ≈ 0.32 m/frame, roll finished (360° right → left, 1314–1342) | scene 7: a camera-space darkness veil (same near-black + deep-blue drift) covers the frame; an iris opens on the dark IT room 1351–1368 (35 mm, slow forward drift) — the lens/speed change is never visible |
| Light | none in frame (vortex glow behind the camera) | — |
| Module | `scene_06_football.py` (vortex layers, tunnel, `EXIT_ANCHOR_X`); `_common.HANDOFF_TYPES["X"]` | |

### N — Wall dive into navy streaks (7 → 8) — user brief 2026-12-09, replaces S
| Property | EXIT 1604 | ENTRY 1605 |
|---|---|---|
| Frame content | clean, mostly navy #0B1F4B frame with soft horizontal light streaks (cyan, a few gold) drifting sideways, gentle dark vignette; frames 1601–1604 are all this frame | scene 8 opens from the same navy streak frame (streaks continue, then dissolve/iris into the cafeteria) |
| Camera | 35 mm, flying forward-and-down (pitch −5°) through the left wall after an exponential ease-in (contact 1598); motion blur shutter 1.2 at peak; RGB split (lens dispersion ≤ 0.05) peaks ≈ 1596 and is 0 by 1599 | scene 8 defines its own start pose behind the veil (the streak frame hides it) |
| Module | `scene_07_it.py` (`veil_navy_streaks` camera-space plane, properties `nv`/`st`; `EXIT_ANCHOR_N`); `_common.HANDOFF_TYPES["N"]` | scene 8 must reproduce the streak shader (copy `veil_material(…, "streak")` with the `st` value continuing from 1604) |

### H — Haze match (8 → 9)
| Property | EXIT 1844 | ENTRY 1845 |
|---|---|---|
| Frame content | steam volume fills the frame: uniform warm white haze (target luminance 0.85, 3200 K tint) | the dormitory's frosted ceiling-lamp diffuser glow filling the frame, same luminance and tint |
| Camera | looking straight down, 35 mm, descending 0.06 m/frame | same |
| Fallback | S | |

### P and L (Remotion)
Defined in scenes 10 and 11.

---

## Scene 1 — Digital website universe (0–269, 9.0 s)

Concept (user decision 2026-11-26, replaces the former desk / code-melt board): a large premium floating display in a dark hazy void scrolls through a strip of invented websites and stops on the ZIYO YOG’DUSI website; a cursor clicks its hero button and the camera dives into the screen until the real entrance photo fills the frame. Built by `blender/scripts/scene_01_website.py` → `blender/scenes/s01_website.blend`. Beats: `S01_BEATS` in `src/timeline.ts`.

**ENTRY:** film start. Black → fade up 0–12.
**EXIT:** D at frame 269 — the website hero (the real entrance photo, sky replaced) fills the frame, pushed in 1.174× around its centre (Remotion lays the exact photo pixels over the render 252–258 → 269).

Website strip (`blender/kit/textures/website_strip.png`, made by `npm run website:render` + `tools/build_website_strip.py`): 6 invented generic sites (travel, store, news, fitness, bank-like dashboard, portfolio — invented names, readable words, no real brands) and the school site last. The school page shows only the wordmark **ZIYO YOG’DUSI** (U+2019, no quotes, no symbol; empty logo slot while `logoFile` is `null`), Uzbek navigation (Bosh sahifa, Biz haqimizda, Qabul, Aloqa) and facts only (Samarqand viloyati, 1–11-sinflar, xususiy maktab). Hero image = the approved real photo `assets/hero/entrance_hero_1920.png`.

| KF | Frame | In frame | Camera / lens | Light | Motion |
|---|---|---|---|---|---|
| 1a | 0–14 | Floating display (thin bevelled aluminium rim, black border, glass cover), tilted diagonally (top edge rising to the right), in a dark void with subtle haze; first page (travel site) on screen | 35 mm, oblique (36° around the display), f/4 on the screen centre; slow drift in | Teal and amber rim lights behind the display, a top light shaft in the haze, cool screen spill | Fade up 0–12 |
| 1b | 14–102 | The strip starts to scroll slowly, then accelerates | camera keeps drifting in, orbit 36° → 22° | same | Scroll F-curve: flat start, peak 0.30 pages/frame at 102 |
| 1c | 102–190 | Pages fly past (3 passes of the 6 sites; strong shutter blur), decelerate and land **exactly** on the school site at 190 | same | same | Smooth landing, zero speed at 190 |
| 1d | 194–215 | Cursor (generic arrow, no hand) fades in, glides on an eased arc to "Maktab bilan tanishing", hover at 210, press + soft ripple at 215 | camera settles to rest at the click (218) | same | Eased path; press scale 0.955 |
| 1e | 218–269 | Website UI fades away (221–236) leaving only the photo; the camera dives square-on into the screen (aligned, roll matched, at 246); the photo fills the frame and keeps pushing at the D rate | 35 mm; distance from `s01PhotoScale(frame)` (shared curve, `blender/timeline.json`) | the photo's morning light; haze thins out 226–246 | Hermite ease into the constant D push rate (last 6 frames) |

**Sound cues:** see `docs/sound-cues.md` → Scene 1 (scroll whoosh 14 → peak 102 → 190, scroll stop 190, hover 210, click 215, dive whoosh 218 → 270).

---

## Scene 2 — Turnstile with Face ID (270–509, 8.0 s)

Real layout (user, 2026-11-27): the school has **one** Face ID turnstile, at the entrance, in the passage between the laser-cut gate and the guard booth (qorovul xonasi) on the right of the entrance photo — facility confirmed. The building straight ahead after the turnstile is the school **cafeteria with a glass facade** (user, 2026-11-27). Built by `blender/scripts/scene_02_turnstile.py` → `blender/scenes/s02_turnstile.blend`, on the approved replica (`blender/kit/entrance.blend`, appended; the gate stays closed) with two deliberate replacements: the courtyard building's door, barred windows and wall AC units → the cafeteria glass wall + interior (`blender/scripts/kit_cafeteria.py`, **shared with scene 8**), and the low-poly potted palms → modelled potted palms (`blender/scripts/kit_plants.py`). Beats: `S02_BEATS` in `src/timeline.ts`. Face ID display: Remotion composition `S02-FaceID-Screen` (`src/s02/FaceIdScreen.tsx`) → `npm run faceid:render` → `renders/_faceid/` (image-sequence texture).

**ENTRY:** D at 270 — the photo (pushed in 1.174×) dissolves into the 3D replica. The photo layer (`ENTRANCE_PROJ` in `entrance.blend` → `renders/s02_turnstile_proj/`, alpha) lies over the scene-2 render in Remotion (`<S02EntryPhoto>`) and is fully transparent at 300. Camera path, 18 mm lens and lens shift 270–300 are identical to `CAM_S02_START`. Seen through the gate, the photo shows the old courtyard facade (door, barred windows), the old palms and an open passage; the 3D shows the glass cafeteria, the modelled palms and the turnstile — these fade in with the 3D during the dissolve (the photo itself is unchanged).
**EXIT:** S at 509 — the camera sinks through the courtyard paving in front of the cafeteria into the kit slab under it (24 mm, straight down, 0.12 m/frame, frames 503–509). The slab is turned to the camera's final heading, so the camera arrives in exactly the pose of scene 3's existing ENTRY (same kit slab, same anchor) — **scene 3 is not re-rendered**.
**Atmosphere** (`docs/design-language.md` → Room atmospheres): early morning, the approved replica light and look · brushed steel, clear glass; the cafeteria glass is **reflective tinted (one-way mirror)**: it reflects the sky, the courtyard and the palms, the interior is not visible and its lights are not built in this scene — the room is revealed only in scene 8 (user, 2026-11-28) · camera language: **precise moves with exact stops**, then one fast slide-and-dive · mood: security, then welcome. **Verticals stay vertical:** the camera pitch is locked level until the final tilt into the paving (2f); vertical framing uses lens shift only.

**Face ID UI rule:** the terminal display shows only an abstract **dot/mesh grid** — a rounded-SQUARE lattice of 20 × 20 points (only the 4 corner points trimmed) joined by thin triangulated lines, gently undulating like a surface. There is **no face, head, silhouette or body shape**: no oval outline, no eyes, nose, mouth or shoulders. No text (colour, three indicator dots and one generic check glyph only). Red while locked/scanning, green when granted.

| KF | Frame | In frame | Camera / lens | Light | Motion |
|---|---|---|---|---|---|
| 2a | 270–300 | The photo dissolves into the 3D replica: signboard “ZIYO YOG’DUSI” XUSUSIY MAKTABI, grooved pillars, laser-cut gate, guard booth, canopy frame; through the gate the mirror-glass cafeteria reflects the morning | 18 mm + photo lens shift, forward 0.03 → 0.07 m/frame | Approved replica morning light | Hand-off path of `CAM_S02_START` |
| 2b | 300–358 | The camera glides toward the guard booth; the turnstile in the passage between gate and booth: one brushed-steel cabinet against the gate's end post, one glass wing, the Face ID terminal on a post at its entry end | level; 18 → 35 mm (330) → 85 mm, lens shift eases to 0 by 330; pans onto the display; exact eased stop at 358, 1.35 m from the terminal; DOF on | Morning light under the entrance soffit | Smooth deceleration |
| 2c | 366–412 | Scan (slower since 2026-11-28): a horizontal scan line sweeps the lattice top → bottom (366–408); dots red, lighting as it passes; turnstile LEDs red | 85 mm, f/4, locked | Display; red spill on the bezel | Sweep ease-in-out |
| 2d | 412 | All dots turn green; a check glyph draws in; the cabinet's LED line and entry bar turn green | 85 mm | Green display + spill | — |
| 2e | 418–465 | The glass wing swings open (418–448, a calm motorised swing, flat against the cabinet); the camera leaves the terminal at 424, moves into the 0.64 m lane beside the booth and passes the wing line at 465 | 85 → 24 mm, back onto the lane axis; DOF off | Daylight | Wing: eased start, ≈1 % overshoot, settle |
| 2f | 465–509 | **Fast courtyard slide + dive (≈ 1.5 s, user 2026-11-28):** straight out of the lane past the booth's back corner, the camera sweeps into the courtyard toward the mirror-glass cafeteria (reflecting the sky, the courtyard and the palms), the palms flash past on the left, and it arcs down into the paving in front of the glass and on into the slab under it | 24 mm; one Bezier path with a speed ramp: 0.07 m/frame out of the lane → peak ≈ 0.15 → exactly the S speed 0.12 m/frame at 503 (zero acceleration there); yaw 0 → 12°; pitch level → straight down 472–503; S hold 503–509; **motion blur** only here (shutter 0 → 0.5 over 459–473) | Morning courtyard; colour settings switch to scene 3's inside the solid deck (505) | Ease-in, fast middle, no sudden jumps |

Per-frame clearance check in the build script: the camera never comes closer than **0.16 m** to any geometry (the fast pass by the booth's back corner, 481).

**Sound cues:** `docs/sound-cues.md` → Scene 2.

---

## Scene 3 — CCTV security (510–659, 5.0 s)

Concept (user decisions 2026-11-26, replace the former security-room board): a school corridor from the kit; three real surveillance cameras slide out, pan, then lock onto a soft glowing light point (no people); the wall security monitor shows their live feeds; the camera ends inside the dome camera's lens (C). Indoor CCTV in corridors and classrooms is real (user). Built by `blender/scripts/scene_03_cctv.py` → `blender/scenes/s03_cctv.blend`; feeds `renders/_cctv_feeds/`.

Frames below are FILM frames; in `s03_cctv.blend` (and the script/notes inside it) every number is 60 lower (film 510 = `.blend` 450).

**ENTRY:** S at 510 (slab above the corridor ceiling, 24 mm, looking straight down, 0.12 m/frame).
**EXIT:** C at 659 (inside the dome camera's lens).
**Atmosphere** (`docs/design-language.md` → Room atmospheres): morning · cool neutral (≈ 5600–6000 K), slightly dim, small blue status LEDs · cool light-grey walls, pale grey-washed floor · camera language: **vertical swoop + slow axial push** · mood: calm watchfulness. The only scene with CCTV cameras.

| KF | Frame | In frame | Camera / lens | Light | Motion |
|---|---|---|---|---|---|
| 3a | 510–530 | Slab → the camera drops through the ceiling into a warm-modern corridor (oak floor, white walls, oak doors, tile ceiling with downlights + LED slots, window at the far end) | 24 mm straight down, swoops into a forward glide; lens 24 → 35 mm by 544 | cool neutral, slightly dim (room light set in the scene file); slab isolation 510–513 | Descent bends into forward motion (no overshoot), tilt up to look down the corridor |
| 3b | 544–570 | Cameras appear: bullet L slides out of its wall housing on twin rails (544), the dome lowers from a ceiling hatch on a pendant rod (548), bullet R slides out (552). Security monitor (wall, right) shows their live feeds from 544 | 35 mm, slow forward dolly | same | Eased rail slides (smootherstep), staggered |
| 3c | 570–613 | Servo pans: LEFT 35° (570/572/574), pause 0.5 s, RIGHT 70° (595/597/599) | 35 mm; glance toward the monitor 576–628 | same | Quick start, smooth stop, tiny overshoot + settle |
| 3d | 610–648 | A soft glowing light point appears at the far end and travels down the corridor past the camera; cameras lock on (blue LEDs pulse brighter at 627/629/631) and track it | 35 mm | the point lights walls and floor as it passes | Locked Track (pan) + Damped Track (tilt) on lagged targets (3/5/7 frames) |
| 3e | 628–659 | The dome turns to face the camera; push forward-and-down into its multi-coated lens | 35 mm, DOF on the lens | lens coating reflections | Hermite ease into the constant C speed (0.01 m/frame) |

Cameras: dome = pendant turret (white ball in a shroud, black face plate, coated lens, LED); bullets = white housing tube, sun shield, bezel, coated lens with IR LED ring, yoke on a pan joint, carriage on twin steel rails out of a white wall housing. HUD (thin focus brackets) is optional and will be added in Remotion — nothing baked into the 3D render.

**Sound cues:** `docs/sound-cues.md` → Scene 3.

---

## Scene 4 — English class (660–899, 8.0 s)

Concept (user brief 2026-11-28, revised the same day after the first draft: "too plain, does not read as an English class"): a warm, sunny English classroom that is unmistakably an English class; a breeze through a window wakes the books on the desks; they lift off one by one and spiral toward the camera in a building vortex; a hero book stops in front of the lens, pages riffling — golden light bursts out of it and the camera enters it: the book portal B hands over to scene 5 (user decision 2026-11-30, replaces the page wipe). Built by `blender/scripts/scene_04_english.py` → `blender/scenes/s04_english.blend` (choreography and cue frames: `renders/_s04/events.json`, written by the build).

**On-screen text (CLAUDE.md exception, user 2026-11-28 — only here):** the whiteboard, handwritten in bold marker (Caveat Bold — a static wght-700 instance of Caveat, SIL OFL, `assets/fonts/caveat/`): `Welcome to English class!` (dark blue, letters 0.285 m) and the word list `Hello — Salom`, `Book — Kitob`, `Friend — Do’st`, `School — Maktab` (0.205 m; English near-black, Uzbek dark red; ’ = U+2019, — = U+2014); alphabet cards `Aa Bb Cc … Zz` (26 large cards 0.29 × 0.30 m, Montserrat Bold 0.175 m, dark inks) in one row across the whole front wall above the board. Spelling is asserted in the build script. No other words in the room: book covers, pages (unreadable dash lines + pictures), map, posters and flags carry no text.

**ENTRY:** C at 660 — the lens-pass darkness (camera 35 mm, high back-right corner, forward-and-down 2.3°, 0.01 m/frame 660–666); 660–677 the darkness opens like a soft iris onto the room (a black soft-edged aperture in front of the lens — no camera object in the room, no CCTV look).
**EXIT:** B at 899 — inside the book-portal tunnel (the lens passed through the hero's glowing page at 895), see Transitions → B.
**Atmosphere** (`docs/design-language.md` → Room atmospheres): warm sunny morning · low sun 4700 K through three windows with clearly defined volumetric light shafts (thin haze only inside the sunbeams, lit only by the sun, thinned at the glass so the window never turns milky), soft window sky light, a warm bounce from the sunlit floor behind the camera; AgX Medium High Contrast, exposure −0.55, highlights hold (no clipped pixels in the stills) · warm white + **teal** · whiteboard + alphabet cards, flag bunting (triangular pennants with the UK, USA, Canada and Australia flags, hung in three sagging swags across the room under the ceiling), three framed pictures above the map (Big Ben, a London bus, the Statue of Liberty — generic flat illustrations), world map (no text), globe, a red apple on the teacher's desk, a bookcase of colourful books, sheer curtains · outside: a cream three-storey wing with a brown roof edge in the style of the real left building, real trees, out of focus · camera language: **slow glide from the high corner, a gentle pan toward the window side, then a near-hold** while the books spiral in; shallow DOF; macro on the hero book · mood: open, curious, alive.

| KF | Frame | In frame | Camera / lens | Light | Motion |
|---|---|---|---|---|---|
| 4a | 660–744 | **Beat 1 — calm.** The iris opens; the room from the high corner: whiteboard with the greeting and word list (readable), alphabet cards, bunting, pictures, bookcase, map, globe, apple; books lying on the desks (some open, some closed); sunbeams through the windows | 35 mm, f/2.8, focus 7.6 m (the board); one slow Hermite glide down-and-forward (6.78 / 1.7 / 2.02 m at 760) | Sun patches, light shafts | Only the camera moves (curtains, books, dust still) |
| 4b | 745–779 | **Beat 2 — the breeze.** A window sash beside the bookcase swings open (745–761, small settle); the sheer curtains billow strongly into the room (full within 10 frames); the pennants swing; five loose sheets lift one after another off the teacher's desk (751, 756, 761, 766, 771), flutter up and later join the vortex; dust motes swirl in the sunbeams; the pages of the open books on the desks riffle visibly (756–760); the covers of the closed books lift and flap; two closed books spring open (760, 790) | gentle pan toward the window side (745–807), focus to 4.4 m | Shafts flicker with the moving haze | Eased sash swing; curtain billow follows the wind |
| 4c | 780–842 | **Beat 3 — lift-off.** The books lift off one by one (780 … 828, every ≈ 4 frames), already open, pages fluttering: straight up to eye level, then into the vortex | near-hold (creep 0.0025 m/frame), focus 2.6 m | — | Lift eased from rest; spiral joins smoothly (C1 Hermite) |
| 4d | 806–885 | The vortex builds: books circle the view axis while they fly at the camera, faster and closer, and pass beside the lens (844 … 885, left / right / over); 23 loose pages peel off and join the swirl | motion blur 180° | Paper glows where the sun catches it | The spiral opens up near the lens so books leave at the frame edges (≥ 0.12 m from the lens) |
| 4e | 826–885 | The **hero book** (burgundy leather, gold-tooled) rises from the far desk, spirals in and stops 0.5 m in front of the lens at 869, upright, pages riffling fast (macro; last flip starts 885) | rack focus to the hero (846–864); creep ramps to 0.01 m/frame at 893 | A bounce fill keeps the pages bright | Arrives with zero relative speed; gentle rock |
| 4f | 872–894 | **Book portal, part 1:** the pages glow from inside (872); golden light bursts out from between them (880): volumetric shafts radiating from the gutter past the book's edges, glowing sparks drifting toward the lens; the camera pushes into the book (884, ease-in) | 35 mm; focus follows the page | The white bounce fill gives way to the gold light inside the book (876–890) | `common/book_portal.py` (`glow`, `push`) + the burst in `scene_04_english.py` |
| 4g | 895–899 | **Book portal, part 2:** the lens passes through the middle of the right-hand page (895) into the golden tunnel — swirl, streaks, page scraps and sparks streaming past; EXIT B | 35 mm, forward 0.01 m/frame from 893; DOF off from 895 | Emission only (tunnel) | `book_portal.build`, `key_look` |

Books: 13 rigged flying books (12 + the hero) and 5 closed books that stay — hardcovers in navy, burgundy, forest green, mustard and other deep classics, cloth (woven) or leather (grain), a debossed tooled frame on the covers (gold-filled on some), raised bands with gold fillets on the rounded spines; no titles or brands. Printed pages: unreadable dash-text lines plus pictures, maps and charts (`tools/s04_textures.py` → `assets/textures/s04/page_atlas.png`, eight layouts chosen per page), slightly off-white, single thin sheets, translucent so they glow when backlit. Rig per book: two hinged covers carrying page blocks, a Geometry-Nodes spine following both cover angles, 7 page sheets flipping on the spine axis with a Simple Deform bend (tip trailing + wind flutter), recycled invisibly at the stacks. Per-frame clearance checks in the build (book–book, book–room/furniture, book–resting book, book–camera ≥ 0.12 m, page–camera ≥ 0.05 m, page–room; book portal: no flipping hero page within 0.05 m of the lens, the lens enters mid-page, nothing of the room in front of the tunnel on 895–899): **0 issues** (2026-11-30).

**Sound cues:** `docs/sound-cues.md` → Scene 4.

---

## Scene 5 — Russian class (900–1109, 7.0 s)

Concept (user brief 2026-11-30): the camera emerges from the book portal into a completely **empty** Russian classroom — bare walls and floor, desaturated, cool and dim, a few dust motes; empty and waiting, never ruined. A bright warm light beam sweeps across the room from the right-hand (window) wall to the left, and colour flows in behind it (a world-space colour/saturation mask driven by the sweep — not a global fade): burgundy wainscot and feature panel, warm cream walls, dark walnut floor. Then, following the light from right to left, everything falls into place with weight. Built by `blender/scripts/scene_05_russian.py` → `blender/scenes/s05_russian.blend` (cue frames: `renders/_s05/events.json`).

**On-screen text (CLAUDE.md exception, user 2026-11-30 — only here):** chalkboard, written letter by letter in chalk (Caveat Bold): `Добро пожаловать на урок русского языка!` (two lines, underlined) and `Привет — Salom`, `Книга — Kitob`, `Друг — Do’st`, `Школа — Maktab` (’ = U+2019); 33 Cyrillic alphabet cards `Аа … Яя` incl. `Ёё` (Montserrat Bold) on a string above the board. Spelling asserted in the build. No other words: book spines, painting and props carry no text; matryoshka dolls have floral fronts and no painted faces (no people, CLAUDE.md).

**ENTRY:** B at 900 — inside the book-portal tunnel (same module, keyed from 895); the tunnel dissolves from its far end 905–913 and the camera emerges into the empty room; the glow is gone by 918. See Transitions → B.
**EXIT:** V at 1109 — tilt-up 1087, one fast 360° pitch turn 1101–1118 around the cut 1109 → 1110. See Transitions → V.
**Atmosphere:** empty: cool and dim (cool fill 9000 K, ceiling lights off, sun low) → after the sweep: warm late morning (sun 5000 K through the right-hand windows, warm window light) · burgundy + cream + dark walnut · green-shaded desk lamp (2900 K), opal pendant globes · camera language: **lateral track** at seated eye height from the right aisle to the left aisle, then a near-hold on the board · mood: a room waking up, classic and warm.

| KF | Frame | In frame | Camera / lens | Light | Motion |
|---|---|---|---|---|---|
| 5a | 900–918 | The portal tunnel opens (905–913) onto the empty, grey classroom; the glow fades by 918 | 35 mm, forward 0.01 m/frame (B) 900–906, then eases down toward desk height | Portal emission → cool, dim room | `book_portal` |
| 5b | 918–944 | **Beat 1 — empty and waiting.** Bare walls and floor, desaturated; a few dust motes | settles low in the right aisle (950) and starts the lateral track left | Cool fill, dim | Only the camera and the motes move |
| 5c | 945–990 | **Beat 2 — the light sweep.** A bright warm beam sweeps right → left; colour flows in behind it (burgundy, cream, walnut) | lateral track continues | Beam (3900 K spot, haze makes it visible); the room warms | World-space colour mask follows the beam |
| 5d | 966–1016 | **Beat 3 — everything falls into place**, right → left behind the light: sideboard 966, teacher's desk 972, 12 walnut desks 976–1010 (heavy thuds, small vibration, rows perfectly aligned), 24 chairs 981–1016; chalkboard slides down onto the wall 979 and locks 993; pendant lights drop on their cords and sway 1000–1016; alphabet string 1012, cards drop and swing 1015; bookcase of leather volumes 1016 | track continues | Pendants catch the light | Keyed physically based falls (ballistic, restitution per mass, damped rocking, contact vibration; no clipping — checked every frame) |
| 5e | 996–1054 | Chalk writing, letter by letter (title underlined 1034); painting falls onto its nail 1021 and swings; matryoshka dolls bounce lightly 1025–1034; desk lamp lands 1034 and clicks on 1046; book stack 1040 | track ends left aisle 1084, board centred, focus 7.95 m | Desk lamp on | — |
| 5f | 1087–1109 | Tilt up 7° toward the ceiling (1087–1099), hold, then the very fast full pitch turn nose-down begins (1101): the view drops past the desks and the floor and on around; cut at the blurriest instant | 35 mm, position fixed | — | `vertical_flip.py`; shutter 1.0 on the turn |

**Sound cues:** `docs/sound-cues.md` → Scene 5 (from `renders/_s05/events.json`).

---

## Scene 6 — Covered football pitch (1110–1349, 8.0 s)

User revision 2026-11-30 (replaces the first draft of the same day). Built by `blender/scripts/scene_06_football.py` → `blender/scenes/s06_football.blend`; cue frames `renders/_s06/events.json`. **No dust anywhere.**

**Space:** pitch 40 × 20 m (futsal size), turf 42 × 22 m, rubber-crumb (EPDM) track edge to 12.8 m / 22.8 m, green mesh fence (3 m sides, 4 m ends), benches along both sides. **Covered:** 9 steel arched trusses (6 m apart) on columns along both sides (bottom chord 6.0 → 9.0 m), purlins, translucent opal + clearer polycarbonate strips with opaque glazing bars (transparent shadows → patterned light on the turf, soft shafts in a thin haze), 14 LED floodlights on the trusses. Heavy steel goals (3 × 2 m, 12 cm white-painted welded posts, dark steel base frame, gusset brackets and lifting eyes), knotted nets with sag (cloth). Beside the pitch: the school building modelled after the real left building (cream plaster with stains, brown roof edge + hip roof, recessed windows with sills, ground-floor grilles in three patterns, AC units, downpipes, grey plinth, entrance with a small canopy; curtains/blinds/open sashes vary per window). Background: Samarkand trees — plane trees (chinor), a row of Lombardy poplars, mulberries — with leaf geometry; neighbouring low houses with profiled-metal and flat roofs; distant soft mountains to the south; cloudy-sky HDRI. Atmospheric perspective in the distant materials.
**ENTRY:** V at 1110 — end of the nose-down 360° turn (1110–1118), fixed position 0.48 m above the bare ground, 5 m in front of the near goal (B), looking along the pitch 9° up (low-angle hero: roof in frame), 35 mm.
**EXIT:** X at 1349 (black-hole vortex, see Transitions → X).
**Atmosphere:** bright midday (sun 5600 K, 52°, backlighting the view along the pitch; filtered through the roof) · rich saturated greens, two-tone mowing stripes, wear in the goal mouths and the centre · camera language: **low hero → under-the-roll → low glide → lift, roll and dive** · mood: energy.

| KF | Frame | In frame | Camera / lens | Motion |
|---|---|---|---|---|
| 6a | 1110–1126 | Turn ends level and low; bare compacted ground, the turf roll far away at the opposite end, goal A hanging under the roof trusses | 35 → 24 mm (1118–1134), fixed position | `vertical_flip.py` |
| 6b | 1120–1161 | Push (rocks back 6 cm, 1120–1123); the roll unrolls toward the camera, grows in perspective, passes right under the lens at 1161 — blades fill the foreground | rises to 0.95 m and tilts down (−16°) so the roll clears the lens | rolling-carpet rig (PC2), max 1.14 m/frame |
| 6c | 1154–1180 | Deceleration behind the camera; the last 0.9 m uncoils and flops flat (1180), small ripple runs back | tilts up, starts the low glide | — |
| 6d | 1152–1197 | Goal B (behind the camera) drops from its lifting beam, impact 1185 (heard), turf tears | low glide toward goal A (to 0.55 m) | free fall g, hop + rattle, settle |
| 6e | 1178–1230 | Goal A drops from the roof truss: fast acceleration, hard impact 1211, hop + rattle, net whips, heavy settle; turf tears at the four feet, flaps curl up, soil clumps | 24 → 35 mm (1188–1206), camera 9 m from the goal | same; tears = real geometry |
| 6f | 1222–1319 | The ball drops from the roof: impact 1260 with a small tear/dent and soil, bounces 1285, 1297, 1301, rolls to a stop (1319) | slow drift | keyed ballistic + rolling |
| 6g | 1298–1349 | The goal mouth becomes a swirling black hole (1298–1314); the camera lifts off (1300–1318), rolls right → left 360° (1314–1342) and dives in; darkness 1345–1349 | 35 → 24 mm | X |

**Sound cues:** `docs/sound-cues.md` → Scene 6.

---

## Scene 7 — IT & Programming Room (1350–1604, 8.5 s) — user brief 2026-12-09

**ENTRY:** X at 1350 — the scene-6 vortex darkness; an iris opens on the dark room.
**EXIT:** N at 1604 — wall dive into the navy streak frame.
**Atmosphere — revision v3 (user brief 2026-12-10, overrides the earlier line):** a modern IT / coding lab, **late afternoon (clock 15:40; user-approved 2026-12-10)** — blinds almost closed, a low gold sun only as accents · darker and contrasty: the **screens are the key light** (board, 13 monitors, LED strips, cyan under-desk LEDs, backlit keyboards; cyan pools on desks and chairs) · walls deep navy-charcoal #0E1530, acoustic panels with faint cyan #7DD3FC PCB traces (≈ 10–15 %) · ceiling dimmed, cooler (≈ 5600 K), darker local copy of the kit ceiling material + tiles near the camera at 35 % / 70 % (scene 7 only; the shared kit is unchanged), real darkness in corners and upper wall · dark, slightly reflective floor · colour balance ≈ 60 % navy / 30 % cyan / 10 % gold · thin local beams only, tight bloom on small sources · IT props in view: glass-door server rack at the left edge (rows of blinking LEDs, coloured patch cables behind the glass, faint cyan edge light), a second “</>” neon sign above the Python poster, cable tray along the top of the front wall, wall shelf with a robot kit and a 3D printer · camera language: **slow drift → yaw → dive** (3/4 view from the back; ≈ 3 % dolly) · mood: tech, focus.
**Text (CLAUDE.md exception 2026-12-09, + chips and second sign 2026-12-10):** only the smart-board code + output, the two status chips “AI” and “Python” on the board's AI interface, the two “</>” signs and the posters “Python”, “Web”, “AI”. No caption (user decision 2026-12-09). Code (JetBrains Mono, OFL):
```
maktab = "ZIYO YOG’DUSI"
fanlar = ["Python", "Web", "AI"]

for fan in fanlar:
    print(f"{maktab}: {fan} ✓")
```
Output: `ZIYO YOG’DUSI: Python ✓` / `ZIYO YOG’DUSI: Web ✓` / `ZIYO YOG’DUSI: AI ✓` (verified by executing the code in `tools/s07_textures.py`).

| KF | Frame (local) | In frame | Camera / lens | Light | Motion |
|---|---|---|---|---|---|
| 7a | 1350–1368 (0–18) | darkness → iris opens (1351–1362) on the dark room, **dim but legible** (revision 2026-12-10): navy ambient fill, cool daylight through the blinds, monitors in standby (navy glow + power LED), LED strips + “</>” at 25 %, cool rim on desk edges and chair backs; no area > 10 % of the frame pure black | 35 mm, 3/4 from the back right toward the board | dark (navy) | slow forward drift starts |
| 7b | 1368–1410 (18–60) | faulty LED driver: tiles flicker in seeded bursts 1372/1381/1392/1402 (≤ 45 % of final, < 3 bright pulses/s); spark + falling sparks at 1392 | same | flicker | — |
| 7c | 1410–1428 (60–78) | relay CLUNK 1410 → tiles light front → back, overshoot ≈ 110 %, settle; LED strips, sign, rack LEDs live | one decaying jolt (≈ 5 px) | warm-gold ceiling | — |
| 7d | 1422–1452 (72–102) | 13 monitors boot one by one (≈ 2 frames apart), cyan pools, keyboard backlights | same | screens | — |
| 7e | 1446–1506 (96–156) | board wakes 1446 as a glowing AI screen (orb, neural-network graph, waveform, thinking dots, chips “AI” / “Python”); **v3: crisp code** — separate 4096 px code layer, JetBrains Mono Medium on panel #0A1630, each line ≈ 3.7 % of the frame height, keywords gold #FFC93C, strings cyan #7DD3FC, names/punctuation #EAF2FF, numbers/line numbers muted blue-grey; text emission below the bloom threshold, no diagonal glare across the code; typing 1454–1492, output panel 1495–1502 | same | board + monitors (key) | — |
| 7f | 1506–1563 (156–213) | **v3 melt: the code layer melts like a thick layer of softened butter** (3D: dense skin mesh deformed per frame → PC2 cache + Solidify, plus a metaball family `code_goo`): **soften** 1506–1516 (glyphs swell, creamy sheen, top lines sag first) · **slump and slide** 1516–1550 (top moves faster, the layer piles into folds, glyphs stay readable but stretched, it rolls into a thick rounded bulge at the lower edge) · **overflow and drop** 1550–1563 (the bulge hangs over the edge and pours in thick ropes with rounded heads that neck and drop heavy blobs; two masses slide down the wall with a glossy trail; ropes start during the slump at 1534) · floor: soft heavy splats (no splash) build thick creamy pools with a raised rounded rim; code fragments (“AI”, “fan”, later “Web”, “✓”) are back-projected from the camera at 1561 so they read upright from the lens · material: opaque navy cream body, satin + clear coat, sheen, slight SSS, colour smears in the syntax colours along the flow | same | board + melt kick spot | — |
| 7g | 1560–1578 (210–228) | yaw left 38° toward the rack and the sign, sliding left (parallax) | ease in-out | — | whip pan |
| 7h | 1578–1604 (228–254) | exponential dive into the left wall, “</>” rushes past, RGB split, through into the navy streak frame (1601–1604 clean) | forward-and-down, pitch −5° | — | N |

Exact cue frames: `renders/_s07/events.json` → `docs/sound-cues.md` → Scene 7.

---

## Scene 8 — Cafeteria, plov (1605–1844, 8.0 s)

**ENTRY:** S at 1590.
**EXIT:** H at 1844 (into the steam).
**Same building as scene 2:** the cafeteria's glass wall and interior come from `blender/scripts/kit_cafeteria.py` (`glass_wall()`, `interior()`, `materials()`), which scene 2 already shows from the courtyard (user, 2041-11-27: the cafeteria has a glass facade). Scene 8 builds the room from the same module, so the glass wall, frames, floor, tables, ceramics and pendant lamps match.
**Atmosphere** (`docs/design-language.md` → Room atmospheres): afternoon · warm golden light through a glass wall (≈ 3800–4200 K) · cream + terracotta, Uzbek blue-and-white ceramic accents (unbranded) · camera language: **top-down** bird's-eye glides, vertical descent into the steam · mood: home, hospitality.

| KF | Frame | In frame | Camera / lens | Light | Motion |
|---|---|---|---|---|---|
| 8a | 1605 | Top-down onto a clean, bright cafeteria: long tables, set places | 24 mm | Warm golden afternoon light through the glass wall; cream + terracotta, blue-and-white ceramics | Top-down glide along the tables |
| 8b | 1655 | Large kazan on the serving counter, lid on | 50 mm, top-down glide over the counter onto the kazan | Golden key on the kazan | Lid lifts and slides aside; steam billows (volume) |
| 8c | 1710 | Close on the plov: glossy rice, carrot strips, chickpeas, meat | 100 mm, shallow DOF, f/2 | Warm backlight through the steam | Steam drifts; slow rack focus |
| 8d | 1755 | A plate on the table receives the plov: rice grains cascade and settle into a mound, garnish lands | 50 mm, slight top angle | Warm | GN drop-and-settle; small bounce of grains |
| 8e | 1805–1844 | Camera rises over the kazan and descends straight down into the steam column until warm haze fills the frame | 35 mm, top-down | Steam lit warm 3200 K | Ease into H |

**Sound cues**
- 1605 — soft cafeteria room tone (no voices)
- 1655 — heavy metal lid lift; 1670 — lid set down clank
- 1655 — steam hiss swell
- 1755–1775 — rice pour / grain cascade
- 1777 — plate settle tap
- 1815–1844 — steam hiss rising into a soft airy whoosh

---

## Scene 9 — Dormitory (1845–2054, 7.0 s)

**ENTRY:** H at 1845 (warm haze resolves into the frosted ceiling-lamp glow).
**EXIT:** S at 2054 → handed to Remotion as the first frame of scene 10.
**Atmosphere** (`docs/design-language.md` → Room atmospheres): evening · warm lamps (≈ 2700–2900 K), deep blue window light · muted sage + beige, soft textiles · camera language: **slow lateral slide**, gentle drift · mood: cozy, safe.

| KF | Frame | In frame | Camera / lens | Light | Motion |
|---|---|---|---|---|---|
| 9a | 1845 | Lamp glow pulls into focus; the camera descends past the lamp; the tidy dorm room below: beds, desks, wardrobes | 35 mm, top-down → tilt to horizontal | Evening, warm 2800 K lamps, deep blue window light | Ease out of H |
| 9b | 1885 | A folded blanket on a bed unfolds and settles across the mattress | 35 mm | Warm lamps | Cloth sim: lift, unfold, drape, settle |
| 9c | 1945 | Pillow drops lightly into place; bedside lamp clicks on | 50 mm, shallow DOF | Lamp key turns on | Pillow compression is physical (shape key), no cartoon squash |
| 9d | 1995 | Window: curtains close gently; night sky outside | 35 mm, slow lateral slide to the window | Moonlight cool rim + warm interior | Curtain cloth |
| 9e | 2030–2054 | Tilt down → slab | → 24 mm, S | — | Ease into S |

**Sound cues**
- 1845 — warm low pad swell (music)
- 1885 — blanket fabric whoosh; 1915 — soft settle
- 1945 — pillow soft thump; 1957 — lamp switch click
- 1995 — curtain rings slide
- 2035–2054 — deep downward whoosh (bigger, builds into the rewind)

---

## Scene 10 — Rewind (2055–2174, 4.0 s) — Remotion

Pending decision Q1 in `docs/production-plan.md`. Proposal below. Shortened 5 → 4 s on 2041-11-28 (user: the second goes to scene 4).

**ENTRY:** 2055 = slab frame identical to the scene 9 exit (Remotion shows the rendered S frame).
**EXIT:** 2174 = scene 1's first frame (website glow), shrinking to a point of light at the centre of scene 11's wordmark (transition L).

| KF | Frame | In frame | Motion |
|---|---|---|---|
| 10a | 2055 | Slab frame (from the scene 9 exit) | Transition P: the frame shrinks into one cell of a vertical film strip |
| 10b | 2079 | The full strip: scenes 1–9 as stacked frames with thin separators, each playing its footage in reverse | The strip scrolls **upward** past a fixed camera (the camera never goes up), accelerating |
| 10c | 2127 | Strip at peak speed; motion-blurred frames | Speed-ramp peak |
| 10d | 2159 | The strip decelerates and stops on scene 1's frame (monitor glow) | Ease out |
| 10e | 2174 | Scene 1's frame shrinks to a point of light | Transition L |

**Sound cues**
- 2055 — tape/vinyl rewind "zip" start, pitch rising to 2127
- 2127 — music build peak
- 2159 — brake/stop thud
- 2167–2174 — reverse-reverb swell into the reveal

---

## Scene 11 — Brand reveal (2175–2354, 6.0 s)

**ENTRY:** L at 2175 — point of light at the frame centre (matches 10e).
**EXIT:** 2354 — final frame, wordmark held; fade to black 2340–2339.

Built as a Blender light/background plate + the wordmark composited in Remotion. **No symbol or emblem.** An optional logo slot (`src/brand.ts` → `logoFile`, currently `null`) sits above the wordmark; when it is empty, the wordmark is centred and the layout is complete without it.

| KF | Frame | In frame | Camera / lens | Light | Motion |
|---|---|---|---|---|---|
| 11a | 2175 | Point of light on a deep dark background | 50 mm, locked | Single warm light | The light blooms into a soft horizontal glow |
| 11b | 2205 | The wordmark **ZIYO YOG’DUSI** (U+2034, font verified) resolves out of the glow, letters stepping in left → right | Locked, very slow push-in (scale 1.00 → 1.03) | Warm key + soft rim | Per-letter opacity/tracking ease-in, no bounce |
| 11c | 2255 | Full wordmark; a light sweep passes across the letters | Locked | Light sweep | Sweep ease-in-out |
| 11d | 2305 | Hold | Locked | — | Still |
| 11e | 2340–2354 | Fade to black | — | — | — |

If a logo is added later: it fades/scales in above the wordmark at 2205–2235 and the wordmark follows at 2235; all frame numbers stay inside this scene.

**Sound cues**
- 2175 — soft shimmer
- 2205–2245 — subtle airy "letter" ticks (one per letter group)
- 2255 — brand chime (final musical accent)
- 2354 — music end (tail cut/fade to fit)
