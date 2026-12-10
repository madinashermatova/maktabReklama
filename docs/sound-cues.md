# Sound cue sheet

Every sound-synced event with its exact **absolute film frame** (30 fps). Frames come from `src/timeline.ts`; if a beat moves there, update this sheet and `src/soundCues.ts`.
SFX: only ElevenLabs `text_to_sound_effects` → `assets/audio/sfx/`. Music: only files you put in `assets/audio/music/`. **No voice, ever.**

State: cues are defined; no SFX file generated yet (`src/soundCues.ts` is still empty).

## Scene 1 — Digital website universe (0–269)

| Id | Frame(s) | Event (picture) | Sound |
|---|---|---|---|
| s01_music_in | 0 | fade up from black (0–12) | music start (soft intro) — needs your music file |
| s01_scroll_whoosh | 14 → 102 → 190 | strip starts moving at 14, **peak speed at 102**, lands at 190 | one long airy "digital scroll" whoosh: starts barely audible at 14, rises to its loudest/brightest at 102, falls away into 190 |
| s01_scroll_stop | 190 | strip stops exactly on the school website | soft, precise "settle" tick / low thump (no bounce) |
| s01_cursor_in | 194 | cursor fades in | (optional) very faint UI air |
| s01_hover | 210 | cursor reaches the button, button brightens | tiny soft hover tone |
| s01_click | 215 | button press + ripple | soft UI click |
| s01_dive_whoosh | 218 → 269 | camera dives into the screen; UI fades 221–236, square-on at 246, exact photo from 252 | rising pass-through whoosh: starts at 218, builds to the cut at 269/270 |
| s01_to_s02 | 270 | photo dissolves into the 3D entrance (scene 2) | whoosh tail (shared with scene 2's first cue) |

## Scene 2 — Turnstile with Face ID (270–509)

Frames from `S02_BEATS` (`src/timeline.ts`; real layout since 2026-11-27: one turnstile beside the guard booth). The wing swing settles with a ≈1 % overshoot near its end frame.

| Id | Frame(s) | Event (picture) | Sound |
|---|---|---|---|
| s02_dissolve | 270 → 300 | photo dissolves into the 3D entrance | tail of `s01_dive_whoosh`, settling into soft morning outdoor air |
| s02_approach | 300 → 358 | camera glides toward the guard booth and the turnstile, decelerating | soft airy glide that settles into stillness at 358 |
| s02_stop | 358 | exact stop on the Face ID terminal | (silence beat) |
| s02_scan | 366 → 408 | red scan line sweeps the dot lattice (slow) | soft rising scanning tone |
| s02_ticks | 370 → 408 | dots light up in rows | tiny digital ticks in small groups |
| s02_granted | 412 | lattice + LEDs red → green, check glyph | two-tone confirmation beep |
| s02_wing | 418 → 448 | the glass wing swings open (calm) | quiet servo whir, soft settle click at ≈ 448 |
| s02_pass | 440 → 465 | camera moves through the lane beside the booth | light close pass-by air |
| s02_slide_whoosh | 465 → 509 | fast slide into the courtyard past the mirror-glass cafeteria, palms flash by (≈ 482–492), arc down into the paving and the slab | quick building whoosh with a short leaf flick at ≈ 485 (no voices, no room tone — the glass is a mirror), peaking ≈ 485–495, carrying into scene 3's `s03_slab_tail` (no sudden hit) |

## Scene 3 — CCTV security (510–659)

Film frames (scene 3 moved 450 → 510 on 2026-11-27; `.blend` / render frame = film − 60). Servo moves have a short overshoot + settle: "stop" = the frame the move settles (start + 10 for the left pan, + 13 for the right pan). Three cameras: bullet L (left wall), dome (ceiling pendant), bullet R (right wall), staggered by 2–4 frames so they never sound (or move) identically.

| Id | Frame(s) | Event (picture) | Sound |
|---|---|---|---|
| s03_slab_tail | 510–516 | slab pass (ENTRY S), camera inside the slab | tail of scene 2's downward whoosh |
| s03_ceiling_out | 517 | camera emerges through the ceiling into the corridor | soft air "open" swell, corridor room tone fades in |
| s03_monitor_on | 544 | security monitor shows the live feeds | faint monitor tick / hum |
| s03_rail_L | 544 → 562 | bullet L slides out of its wall housing on rails | short smooth linear-rail glide, soft stop at 562 |
| s03_rail_dome | 548 → 566 | dome lowers from the ceiling hatch on its pendant rod | telescopic glide (slightly lower pitch), soft stop at 566 |
| s03_rail_R | 552 → 570 | bullet R slides out | rail glide, soft stop at 570 |
| s03_pan_left | start 570 / 572 / 574 → stop 580 / 582 / 584 | each camera pans LEFT 35° (L / dome / R) | quick servo whir, tiny settle click at each stop |
| s03_pan_right | start 595 / 597 / 599 → stop 608 / 610 / 612 | each camera pans RIGHT 70° | longer servo whir, settle click at each stop |
| s03_light_appear | 610 → 616 | the glowing light point appears at the far end | soft shimmer |
| s03_light_travel | 616 → 648 | the light travels down the corridor and passes the camera | gentle airy pass-by (doppler-ish, peak ≈ 638) |
| s03_track | 620 / 622 / 624 → | cameras start tracking (L / dome / R) | continuous fine servo micro-whirs |
| s03_lock_on | 627 / 629 / 631 | blue status LEDs pulse brighter: lock-on (L / dome / R) | three soft digital "lock" blips |
| s03_push_whoosh | 628 → 659 | camera pushes forward-and-down into the dome lens | rising whoosh, muffled as it enters the glass |
| s03_lens_pass | 656–659 | inside the coated lens (EXIT C) | soft glassy "thunk" / pressure drop into scene 4 |

## Scene 4 — English class (660–899)

Frames from the build (`renders/_s04/events.json`, written by `blender/scripts/scene_04_english.py`; update this table when the choreography changes). Revised 2026-11-28: three beats — calm room (660–744), a breeze (745–779), the book vortex (780–899). Close events are grouped so the mix never machine-guns identical sounds; vary every instance (pitch, size of book). No voices, no classroom chatter.

| Id | Frame(s) | Event (picture) | Sound |
|---|---|---|---|
| s04_iris_open | 660 → 677 | the lens-pass darkness opens like an iris onto the sunny classroom | tail of `s03_lens_pass` resolving into a quiet, warm room tone (faint outdoor birds through the glass) |
| s04_room_calm | 677 → 744 | beat 1: still room, only the camera glides | near-silence: room tone, a distant bird; leave space for the music |
| s04_window_open | 745 → 761 | a window sash beside the bookcase swings open (small settle at ≈ 758) | handle click at 745, soft hinge swing, gentle bump at ≈ 758 |
| s04_breeze | 747 → 899 | air flows in: the curtains billow (from 749), dust swirls; the wind keeps building through beat 3 | outdoor air rushing in at 747, a soft "whoosh" of curtain fabric at 749–760, the pennants rustle, then a wind bed that grows steadily to its loudest ≈ 860–882 |
| s04_desk_sheets | 751, 756, 761, 766, 771 | five loose sheets lift off the teacher's desk one after another and flutter up | light paper lift + flutter per sheet (thin, airy), the first one clear, the rest overlapping |
| s04_cover_flap | 754, 755, 755, 757, 762 | the covers of the five closed books lift and flap on the desks | light cardboard flutter, very low in the mix (one layer for all five) |
| s04_riffle_start | 756 – 760 (11 books: 756, 757, 757, 757, 757, 758, 758, 758, 759, 759, 760) · 774 · 804 | pages of the open books on the desks start to riffle by themselves | one page-riffle layer per book entering in quick succession (group: 756–760), becoming the paper-flutter bed; 775 and 805 = the two books that sprang open |
| s04_cover_open | 760, 790 | two closed books spring open on their desks | soft hardcover "flap" + tiny settle |
| s04_lift | 780, 785, 790, 792, 798, 802, 806, 810, 814, 818, 822, 826 (hero), 828 | beat 3: the books lift off one by one, already open | small air lift per book (alternate pitch); the first four clear and separate, then folding into the building flutter |
| s04_vortex | 806 → 885 | the books circle in a building vortex toward the camera; loose pages (from 806) join | swirling wind with a rising pitch, paper flutter thickening; peak density 838–846 |
| s04_pass | 844 (R) + 844 (L), 847 (R), 849 (over), 853 (R), 861 (R), 866 (R), 869 (L), 871 (R), 873 (L), 881 (R), 885 (L) | each book passes beside the lens | fast pass-by whooshes panned to their side; group the close ones: 844–849 = one double whoosh + one light pass, 866–873 = one rolling triple whoosh |
| s04_hero_arrive | 869 | the hero book stops in front of the lens (macro) | the wind drops back a little; a close, crisp page riffle (fast flipping) takes the foreground |
| s04_hero_riffle | 857 → 885 | the hero book's pages riffle fast (last flip starts 885, lands by 893) | close-mic'd paper riffle, steady, slightly brighter than the bed |
| s04_portal_glow | 872 → 880 | book portal: the pages begin to glow from inside | a low warm shimmer swelling under the riffle; the wind starts to fall away |
| s04_portal_burst | 880 → 894 | golden light bursts out from between the pages (rays, sparks drifting at the lens) | a bright, airy "bloom" at 880 (no cymbal, no voice), fine sparkling crackle for the sparks, rising |
| s04_portal_push | 884 → 895 | the camera pushes into the glowing book (ease-in) | rising, accelerating swell (reverse-swell character) peaking at 895 |
| s04_portal_enter | 895 | the lens passes through the glowing page into the tunnel | soft paper-membrane "whump" + air pressure drop; the classroom ambience cuts out |
| s04_to_s05_portal | 895 → 913 (across the cut 899 / 900) | the golden portal tunnel: swirling light, page scraps and sparks streaming past the lens | one continuous swirling whoosh with paper flutter passing left/right, Doppler pass-bys for the nearest scraps; one sound file spanning the cut so it cannot jump |

## Scene 5 — Russian class (900–1109)

Frames from the build (`renders/_s05/events.json`, written by `blender/scripts/scene_05_russian.py`). No voices. Thuds must feel heavy and physical (wood on wood floor), varied per object; group close landings.

| Id | Frame(s) | Event (picture) | Sound |
|---|---|---|---|
| s05_portal_open | 905 → 913 | the tunnel dissolves from the far end; the empty room appears | the swirl thins and recedes behind the listener; a soft airy release |
| s05_glow_fade | 913 → 918 | the last sparks fly past, the glow fades | faint sparkle tail fading to silence |
| s05_empty_room | 918 → 944 | the empty, grey, waiting room | near-silence: very quiet cool room tone, faint outdoor air through the windows |
| s05_light_sweep | 945 → 990 | a warm light beam sweeps right → left, colour flows in behind it | a slow warm swell travelling right → left in the stereo field |
| s05_furniture | 966 (sideboard), 972 (teacher's desk), 976–1010 (12 desks), 981–1016 (24 chairs), 1016 (bookcase) | everything falls into place right → left | heavy wooden thuds with a short floor resonance (desks), lighter knocks (chairs), one big low thud (bookcase); grouped per column so it rolls right → left |
| s05_board | 979 → 993 | the chalkboard slides down onto the wall and locks | low wooden slide, a firm "clack" lock at 993 |
| s05_chalk | 996 → 1054 (title underline 1034) | chalk writes letter by letter | dry chalk scratches/taps, rhythmic; a longer stroke for the underline |
| s05_pendants | 1000, 1008, 1016 | pendant lights drop and catch on their cords, sway | soft cord snap + faint glass chime per lamp |
| s05_alphabet | 1012 (string), 1015 (cards drop) | alphabet string catches, cards drop and swing | taut string twang (soft), card flutter |
| s05_painting | 1021, 1023 | the painting catches on its nail and swings once | small metal-on-wood knock, gentle frame creak |
| s05_matryoshka | 1025 → 1034 (5) | matryoshka dolls land and bounce lightly | hollow wooden "tok" sounds, smallest highest |
| s05_lamp | 1034 (lands), 1046 (clicks on) | the green desk lamp lands, then switches on | brass-base thud; a crisp switch click |
| s05_book_stack | 1040 | a stack of books lands on the teacher's desk | dense paper/cloth thump |
| s05_tilt | 1087 → 1099 | the camera tilts up slightly | quiet held breath; room tone only |
| s05_flip_whoosh | 1101 → 1118 (cut 1109 / 1110) | the very fast 360° pitch turn into scene 6 | one big whoosh peaking at the cut, spanning both scenes |

## Scene 6 — Covered football pitch (1110–1349)

Frames from the build (`renders/_s06/events.json`, written by `blender/scripts/scene_06_football.py`). No voices. Under a roof: a little more air/reverb than outdoors. Impacts heavy and metallic (steel goals on turf over soil). No dust → no dust "puffs" in the sound either.

| Id | Frame(s) | Event (picture) | Sound |
|---|---|---|---|
| s05_flip_whoosh (tail) | 1110 → 1118 | the turn ends level and low on the bare ground | tail of the scene-5 whoosh (one continuous SFX across the cut) |
| s06_ambience | 1110 → 1349 | covered pitch at midday | open-air room tone under a polycarbonate roof, light wind, distant birds |
| s06_roll_push | 1120 → 1123 | the roll rocks back, then gets going | heavy rubber-backed roll creak, low weighted thump |
| s06_roll_rumble | 1123 → 1172 (passes under the lens 1161, decelerates from 1154) | the roll rushes toward the camera and passes under it | low rolling rumble growing toward the listener, a close "whoom" + turf slap as it passes under (1161), then receding behind |
| s06_roll_flop | 1180 | the last metre flops flat behind the camera, small ripple | soft broad slap of turf, gentle |
| s06_goal_B_impact | 1185 | goal B lands behind the camera (off-screen) | heavy metallic thud + deep ground boom from behind, short metal rattle 1186–1197 |
| s06_goal_B_tear | 1185 | turf tears under goal B | short tearing rip (off-screen, muffled) |
| s06_goal_A_release | 1178 | goal A lets go of the roof beam | metallic release clank high up, then falling air |
| s06_goal_A_impact | 1211 | goal A hits the turf | heavy metallic thud + ground boom (the biggest hit of the scene) |
| s06_goal_A_tear | 1211 → 1214 | turf tears at the four feet, flaps curl up, soil clumps land | tearing turf rip + small soil patters |
| s06_goal_A_rattle | 1212 → 1223 | the frame hops and rattles, then settles | metal frame rattle/ring-out, decaying |
| s06_goal_A_net | 1212 → 1227 | the net whips | nylon net swish/snap |
| s06_ball_impact | 1260 | the ball hits the turf, small tear with soil | deep ball thump with a tearing crunch |
| s06_ball_bounces | 1285, 1297, 1301 | smaller bounces | ball bounces on turf, each softer |
| s06_ball_roll | 1301 → 1319 | rolls to a stop | soft rolling patter on turf, fading |
| s06_vortex | 1298 → 1349 | the goal mouth becomes a swirling black hole | deep swirling whoosh, low sub, rising |
| s06_dive | 1314 → 1349 | the camera lifts, rolls right → left and dives into the vortex | accelerating rolling whoosh, cut to near-silence in the darkness (1345–1349), continuing into scene 7 |

## Scene 7 — IT & Programming Room (1350–1604)

Frames from the build (`renders/_s07/events.json`, written by `blender/scripts/scene_07_it.py`; typing schedule from `tools/s07_textures.py` → `blender/cache/s07/board/typing.json`). User brief 2026-12-09; **revision 2026-12-10**: iris 1350–1362; **revision v3 (2026-12-10)**: the code layer melts like softened butter, 1506–1563 (4 frames from the hold; overlaps the whip-pan start by 3 frames) — soften / slump / overflow cues below replace the v2 drip/plop cues. No voices, no TTS. Mix: clicks and plips crisp but never louder than the earlier scenes' SFX. Seeded small pitch/volume variation per click/plip (deterministic).

| Id | Frame(s) | Event (picture) | Sound |
|---|---|---|---|
| s07_portal_tail | 1350 → 1362 | iris opens from the scene-6 vortex darkness onto the dark room | tail of the scene-6 dive whoosh fading into a low room tone |
| s07_flicker_buzz | 1372, 1381, 1402 (+ low buzz between, 1368–1409) | ceiling tiles flicker in bursts (faulty driver) | electrical buzz / crackle on every burst; faint buzz in between |
| s07_spark | 1392 | one downlight sparks, sparks fall | sharp "tzz" + tiny crackle |
| s07_clunk | **1410** (frame-accurate) | heavy relay → power-up | heavy relay CLUNK |
| s07_spool | 1411 → 1428 | lights come on front → back, overshoot + settle | rising engine/turbine spool |
| s07_hum | 1428 → 1560 | room lit | very low constant electrical hum |
| s07_blips | 1422, 1424, 1426, 1428, 1431, 1433, 1435, 1437, 1439, 1442, 1444, 1446, 1448 | 13 monitors boot one by one | tiny soft digital blip each, pitch rising one step per monitor (step = order 0–12) |
| s07_board_wake | 1446 | smart board wakes (gold edge glow) | soft warm power-on tone |
| s07_keys | 1454×3, 1455×3, 1456×3, 1457×3, 1458×3, 1459×3, 1460×3, 1461×3, 1463×3, 1464×3, 1465×3, 1466×3, 1467×3, 1468×3, 1469×3, 1470×3, 1471×3, 1472×2, 1473×3, 1475×2, 1476×3, 1477×3, 1478×2, 1479×3, 1480×3, 1481×2, 1482×2, 1483×3, 1484×3, 1485×2, 1486×3, 1487×3, 1488×3, 1489×3, 1490×2, 1491×3 | every typed character appears (101 keystrokes, 1454–1492) | mechanical keyboard click per character (×2 / ×3 = that many characters appear in that frame: spread the clicks ≈ 11 ms apart inside the frame) |
| s07_enter | 1462, 1474, 1474, 1481 | line breaks (two at 1474: the empty line) | soft "enter" thock |
| s07_ting | 1502 | output panel in place (slides up 1495–1502) | gentle success "ting" |
| s07_melt | 1506 → 1563 | the code layer melts like a thick layer of softened butter: soften 1506–1516 (glyphs swell, creamy sheen), slump 1516–1550, overflow 1550–1563 | low, slow, creamy "melt" swell (butter/wax, never watery); thickens with the slump |
| s07_slump | 1516 → 1550 | the layer slides down the board, top first, piling into folds | soft dense sliding / smearing, rising |
| s07_bulge_roll | 1522 → 1554 | a thick rounded bulge rolls along the board's lower edge | slow heavy squelch roll |
| s07_ropes | 1534 → 1550, 1536 → 1552, 1540 → 1556, 1542 → 1558, 1557 → 1570, 1559 → 1572 | thick ropes pour over the edge and stretch | viscous stretch (low, creamy) |
| s07_wall_slide | 1539 → 1569, 1544 → 1574 | two masses slide down the wall, leaving a glossy trail | very soft wet creep |
| s07_neck_snap | 1550, 1552, 1556, 1558, 1570, 1572 | a rope head necks and drops a heavy blob | soft thick "snap" |
| s07_splat | 1556 (×0.93), 1558 (×0.90), 1562 (×0.83), 1564 (×0.85), 1576 (×1.03), 1578 (×1.00) | a heavy blob lands and flattens (no splash) | soft heavy "splat", low (pitch factor in brackets) |
| s07_puddle | 1557 → 1604 | the thick creamy puddle spreads, code fragments surface | faint slow ooze under the whip / dive |
| s07_whip | 1560 → 1578 | camera yaws left 38° | short whip-pan whoosh |
| s07_dive | 1578 → 1604 | exponential dive into the left wall | rising whoosh |
| s07_thump | 1598 | the lens meets the wall and passes through | muffled "thump" |
| s07_handoff | 1601 → 1604 | clean navy streak frame | whoosh peak cut cleanly at 1604/1605 into scene 8 |

