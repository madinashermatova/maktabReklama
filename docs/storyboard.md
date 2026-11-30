# Storyboard — ZIYO YOG’DUSI commercial

30 fps · frames are absolute film frames (0–2309 since 2026-11-30; `src/timeline.ts` is the only source of ranges). Timeline revised 2026-11-27: scene 2 → 8 s (270–509), scene 3 moved to 510–659 (not re-rendered: its `.blend` and frames keep their 450–599 numbering, `blendFrom` in `src/timeline.ts`; Blender frame = film frame − 60), scene 5 → 5 s, scene 6 → 7 s; total still 75 s. **Revised 2026-11-28 (user):** scene 4 → 8 s (660–899), the second taken from scene 10 (5 → 4 s, 1950–2069); scenes 5–9 shift by +30 frames. **Revised 2026-11-30 (user brief, scene 5):** scene 5 → 7 s (900–1109); scenes 6–11 shift by +60 frames; total 77 s = 2310 frames. No people, no voice, no subtitles.
One school day, morning (scene 2) to evening (scene 9); every room has its own atmosphere and camera language (`docs/design-language.md` → Room atmospheres, binding). CCTV cameras only in scene 3 (exception: the real camera in the entrance photo / replica).
Lens values are full-frame equivalent (36 mm sensor). "KF" = key frame.
Sound cues listed here are copied into `docs/sound-cues.md` once frames are locked; all SFX are made with ElevenLabs `text_to_sound_effects` into `assets/audio/sfx/`. Music: your licensed instrumental track (`assets/audio/music/`), edited to hit the marked accents.

---

## Transitions

The floor-slab pass is the default; seven transition types are used in total. Every transition moves the camera downward (or forward-and-down) and has a matched EXIT/ENTRY definition. Camera paths on both sides of every cut come from one shared module (`blender/scripts/common/camera_handoff.py`).

| Cut | Frame (exit → entry) | Type | Motivation |
|---|---|---|---|
| 1 → 2 | 269 → 270 | **D — Photo-to-3D dissolve** (user decision 2026-11-26) | The camera pushes into the real entrance photo on the website; the photo dissolves into the 3D replica seen from the solved photo camera; the camera then moves toward the guard booth and the Face ID turnstile beside it |
| 2 → 3 | 509 → 510 | **S — Floor-slab pass** (default) | After the turnstile the camera glides into the courtyard toward the glass cafeteria, tilts down and sinks into the paving, on into the slab (matched to scene 3's existing ENTRY) |
| 3 → 4 | 659 → 660 | **C — Lens pass** (user decision 2026-11-26, replaces F) | The corridor dome camera turns to face us; the camera pushes forward-and-down into its coated lens; inside the lens the frame goes dark, and scene 4 opens from that darkness onto the English class from a high corner — no camera in the classroom, no CCTV look (rule: CCTV only in scene 3) |
| 4 → 5 | 899 → 900 | **B — Book portal** (user decision 2026-11-30; replaces the page wipe of 2026-11-28, which replaced S) | The breeze becomes a vortex of books; the hero book stops in front of the lens, riffling; golden light bursts out of it, the camera pushes into the book and through its page into a short golden portal tunnel; in scene 5 the tunnel dissolves and the camera emerges into the empty grey Russian classroom. Never a flat white frame |
| 5 → 6 | 1109 → 1110 | **V — Vertical flip** (user brief 2026-11-30; replaces W) | The filled classroom; the camera stays in place, tilts up slightly, then one very fast full pitch turn NOSE-DOWN (user, 2026-11-30); the cut sits at the fastest, blurriest instant; scene 6 ends the turn level in the stadium (`common/vertical_flip.py`) |
| 6 → 7 | 1319 → 1320 | **W — Window pass (facade)** | Camera descends along the school's glazed facade beside the field and passes through a window into the IT class |
| 7 → 8 | 1559 → 1560 | **S — Floor-slab pass** | — |
| 8 → 9 | 1799 → 1800 | **H — Haze match** | Camera descends into the plov steam; warm white haze fills the frame; it resolves into the glow of the dormitory's frosted ceiling lamp |
| 9 → 10 | 2009 → 2010 | **S → P — Slab, then film-strip pull-back** (Remotion) | The slab frame shrinks into one cell of the vertical film strip |
| 10 → 11 | 2129 → 2130 | **L — Point-of-light** | The last strip frame collapses to a point of light that blooms into the wordmark |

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

### W — Window / sky pass (6 → 7)
- **6 → 7:** EXIT 1319: the frame is filled by one window pane of the school's glazed facade (reflecting sky and field), 35 mm, looking horizontally, moving forward-and-down 0.05 m/frame. ENTRY 1320: the same pane from the inside (sky reflection matched), the camera continues through it into the IT class.
- **Design:** the Blender-designed building gives the Russian classroom and the IT class exterior windows, with the IT class facing the field (see the kit plan). Fallback: S.

### H — Haze match (8 → 9)
| Property | EXIT 1799 | ENTRY 1800 |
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

## Scene 6 — Football field (1110–1319, 7.0 s)

**ENTRY:** V at 1110 — the end of the 360° pitch turn (1110–1118), ending level in the stadium (`vertical_flip.py`). *(Scene 6 not built yet; its key frames below were planned for the old W entry and will be revised in its brief.)*
**EXIT:** W at 1319 (through a facade window into the IT class).
**Atmosphere** (`docs/design-language.md` → Room atmospheres): midday · bright high sun (≈ 5600 K), short shadows, clear sky · saturated green turf · camera language: **aerial descent + low fast tracking** · mood: energy.

| KF | Frame | In frame | Camera / lens | Light | Motion |
|---|---|---|---|---|---|
| 6a | 1110 | Bright sky settles; below, a green artificial-turf pitch with white markings and goals, the school beside it: the real left building from the entrance photo (cream/beige, 3 storeys, brown roof edge), extended in the same style, slightly out of focus, with trees | 35 mm, looking 45° down, high (aerial descent) | Bright midday sun, short crisp shadows, clear sky | Descent eases out |
| 6b | 1154 | Low over the grass; mown stripes; a ball (unbranded panels) rests on the centre spot | 24 mm, low fast tracking shot | Sun backlight, grass translucency | Camera glides at grass height |
| 6c | 1198 | The ball starts rolling (pushed by a gust — no player), accelerates toward goal | 35 mm, tracking alongside | Same | Rolling physics, bounces off a small bump |
| 6d | 1250 | The ball hits the net; the net ripples and catches the ball | 50 mm, behind the goal | Same | Net ripple (GN / light cloth), ball drops and settles |
| 6e | 1276–1319 | Camera turns toward that building's facade and descends along it toward a ground-floor window until one pane fills the frame | 35 mm, forward-and-down | Sky reflection in the glass | Ease into W speed |

**Sound cues**
- 1110 — wind/air ambience swell; light birds
- 1198 — ball thump (gust start)
- 1215, 1231 — soft ball bounces on the turf
- 1250 — net swish; 1261 — ball drop on the ground
- 1250 — music accent (big hit)
- 1303–1319 — soft glass "whoom" as the camera reaches the pane

---

## Scene 7 — IT class (1320–1559, 8.0 s)

**ENTRY:** W at 1320 (through the window pane from outside).
**EXIT:** S at 1559.
**Atmosphere** (`docs/design-language.md` → Room atmospheres): early afternoon, blinds down · dark, blue/violet LED accents, glossy surfaces, screens as key light · camera language: **orbit** · mood: tech, mystery.

| KF | Frame | In frame | Camera / lens | Light | Motion |
|---|---|---|---|---|---|
| 7a | 1320 | Through the glass: rows of desks with monitors (all off); the sky reflection fades as the camera passes the pane | 35 mm, forward-and-down to desk height | Dark room (blinds down, thin daylight slits); blue/violet LED accents, glossy dark surfaces | Ease out of W speed |
| 7b | 1360 | Monitors switch on in a wave down the rows; generic invented IDE/UI on the screens | 35 mm, slow orbit around the end of a row | Screens become the key light | Wave of power-on, 2-frame stagger |
| 7c | 1420 | Close: keyboard keys depress by themselves in a typing rhythm; code appears on the screen | 85 mm, shallow DOF | Screen glow | Key travel with bottom-out and release |
| 7d | 1480 | A small educational robot kit (generic) on a desk assembles: parts slide and click together, LEDs light up | 50 mm, orbit 30° | Screen + robot LEDs | Assemble with settles |
| 7e | 1530–1559 | Tilt down → slab | → 24 mm, S | — | Ease into S |

**Sound cues**
- 1320 — glass pass whoosh tail, interior hush
- 1360–1390 — power-on chirps cascade (one per monitor row, frames from the animation)
- 1420–1470 — mechanical keyboard typing (sync to key presses)
- 1480–1510 — plastic clicks as robot parts lock (≈5)
- 1510 — robot "ready" chirp
- 1535–1559 — downward whoosh

---

## Scene 8 — Cafeteria, plov (1560–1799, 8.0 s)

**ENTRY:** S at 1560.
**EXIT:** H at 1799 (into the steam).
**Same building as scene 2:** the cafeteria's glass wall and interior come from `blender/scripts/kit_cafeteria.py` (`glass_wall()`, `interior()`, `materials()`), which scene 2 already shows from the courtyard (user, 2026-11-27: the cafeteria has a glass facade). Scene 8 builds the room from the same module, so the glass wall, frames, floor, tables, ceramics and pendant lamps match.
**Atmosphere** (`docs/design-language.md` → Room atmospheres): afternoon · warm golden light through a glass wall (≈ 3800–4200 K) · cream + terracotta, Uzbek blue-and-white ceramic accents (unbranded) · camera language: **top-down** bird's-eye glides, vertical descent into the steam · mood: home, hospitality.

| KF | Frame | In frame | Camera / lens | Light | Motion |
|---|---|---|---|---|---|
| 8a | 1560 | Top-down onto a clean, bright cafeteria: long tables, set places | 24 mm | Warm golden afternoon light through the glass wall; cream + terracotta, blue-and-white ceramics | Top-down glide along the tables |
| 8b | 1610 | Large kazan on the serving counter, lid on | 50 mm, top-down glide over the counter onto the kazan | Golden key on the kazan | Lid lifts and slides aside; steam billows (volume) |
| 8c | 1665 | Close on the plov: glossy rice, carrot strips, chickpeas, meat | 100 mm, shallow DOF, f/2 | Warm backlight through the steam | Steam drifts; slow rack focus |
| 8d | 1710 | A plate on the table receives the plov: rice grains cascade and settle into a mound, garnish lands | 50 mm, slight top angle | Warm | GN drop-and-settle; small bounce of grains |
| 8e | 1760–1799 | Camera rises over the kazan and descends straight down into the steam column until warm haze fills the frame | 35 mm, top-down | Steam lit warm 3200 K | Ease into H |

**Sound cues**
- 1560 — soft cafeteria room tone (no voices)
- 1610 — heavy metal lid lift; 1625 — lid set down clank
- 1610 — steam hiss swell
- 1710–1730 — rice pour / grain cascade
- 1732 — plate settle tap
- 1770–1799 — steam hiss rising into a soft airy whoosh

---

## Scene 9 — Dormitory (1800–2009, 7.0 s)

**ENTRY:** H at 1800 (warm haze resolves into the frosted ceiling-lamp glow).
**EXIT:** S at 2009 → handed to Remotion as the first frame of scene 10.
**Atmosphere** (`docs/design-language.md` → Room atmospheres): evening · warm lamps (≈ 2700–2900 K), deep blue window light · muted sage + beige, soft textiles · camera language: **slow lateral slide**, gentle drift · mood: cozy, safe.

| KF | Frame | In frame | Camera / lens | Light | Motion |
|---|---|---|---|---|---|
| 9a | 1800 | Lamp glow pulls into focus; the camera descends past the lamp; the tidy dorm room below: beds, desks, wardrobes | 35 mm, top-down → tilt to horizontal | Evening, warm 2800 K lamps, deep blue window light | Ease out of H |
| 9b | 1840 | A folded blanket on a bed unfolds and settles across the mattress | 35 mm | Warm lamps | Cloth sim: lift, unfold, drape, settle |
| 9c | 1900 | Pillow drops lightly into place; bedside lamp clicks on | 50 mm, shallow DOF | Lamp key turns on | Pillow compression is physical (shape key), no cartoon squash |
| 9d | 1950 | Window: curtains close gently; night sky outside | 35 mm, slow lateral slide to the window | Moonlight cool rim + warm interior | Curtain cloth |
| 9e | 1985–2009 | Tilt down → slab | → 24 mm, S | — | Ease into S |

**Sound cues**
- 1800 — warm low pad swell (music)
- 1840 — blanket fabric whoosh; 1870 — soft settle
- 1900 — pillow soft thump; 1912 — lamp switch click
- 1950 — curtain rings slide
- 1990–2009 — deep downward whoosh (bigger, builds into the rewind)

---

## Scene 10 — Rewind (2010–2129, 4.0 s) — Remotion

Pending decision Q1 in `docs/production-plan.md`. Proposal below. Shortened 5 → 4 s on 2026-11-28 (user: the second goes to scene 4).

**ENTRY:** 2010 = slab frame identical to the scene 9 exit (Remotion shows the rendered S frame).
**EXIT:** 2129 = scene 1's first frame (website glow), shrinking to a point of light at the centre of scene 11's wordmark (transition L).

| KF | Frame | In frame | Motion |
|---|---|---|---|
| 10a | 2010 | Slab frame (from the scene 9 exit) | Transition P: the frame shrinks into one cell of a vertical film strip |
| 10b | 2034 | The full strip: scenes 1–9 as stacked frames with thin separators, each playing its footage in reverse | The strip scrolls **upward** past a fixed camera (the camera never goes up), accelerating |
| 10c | 2082 | Strip at peak speed; motion-blurred frames | Speed-ramp peak |
| 10d | 2114 | The strip decelerates and stops on scene 1's frame (monitor glow) | Ease out |
| 10e | 2129 | Scene 1's frame shrinks to a point of light | Transition L |

**Sound cues**
- 2010 — tape/vinyl rewind "zip" start, pitch rising to 2082
- 2082 — music build peak
- 2114 — brake/stop thud
- 2122–2129 — reverse-reverb swell into the reveal

---

## Scene 11 — Brand reveal (2130–2309, 6.0 s)

**ENTRY:** L at 2130 — point of light at the frame centre (matches 10e).
**EXIT:** 2309 — final frame, wordmark held; fade to black 2295–2309.

Built as a Blender light/background plate + the wordmark composited in Remotion. **No symbol or emblem.** An optional logo slot (`src/brand.ts` → `logoFile`, currently `null`) sits above the wordmark; when it is empty, the wordmark is centred and the layout is complete without it.

| KF | Frame | In frame | Camera / lens | Light | Motion |
|---|---|---|---|---|---|
| 11a | 2130 | Point of light on a deep dark background | 50 mm, locked | Single warm light | The light blooms into a soft horizontal glow |
| 11b | 2160 | The wordmark **ZIYO YOG’DUSI** (U+2019, font verified) resolves out of the glow, letters stepping in left → right | Locked, very slow push-in (scale 1.00 → 1.03) | Warm key + soft rim | Per-letter opacity/tracking ease-in, no bounce |
| 11c | 2210 | Full wordmark; a light sweep passes across the letters | Locked | Light sweep | Sweep ease-in-out |
| 11d | 2260 | Hold | Locked | — | Still |
| 11e | 2295–2309 | Fade to black | — | — | — |

If a logo is added later: it fades/scales in above the wordmark at 2160–2190 and the wordmark follows at 2190; all frame numbers stay inside this scene.

**Sound cues**
- 2130 — soft shimmer
- 2160–2200 — subtle airy "letter" ticks (one per letter group)
- 2210 — brand chime (final musical accent)
- 2309 — music end (tail cut/fade to fit)
