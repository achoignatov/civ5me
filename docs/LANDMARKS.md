# Capital landmarks: custom 3D models for Middle-earth cities

Each Middle-earth capital gets its own hand-built, high-resolution 3D landmark. A landmark is drawn as a purely
visual **tile improvement** that a script places on the capital's tile. The city's own art (houses, palace,
wonders) is never touched. This works reliably on every city and city-state, at any size tested so far.

**Current state (production):**

| City | Landmark | Art |
|---|---|---|
| Barad-dûr (Mordor's capital) | The Dark Tower as in the films, with the living Eye of Sauron: 242 units high, about two hexes wide | `vendor/landmarks/BaradDur5` (model `tools/landmarks/models/barad_dur_v5.py`) |
| Moria (the Goblins' capital) | **The Balrog v9, AI-made** (2026-12-07, installed, awaiting the in-game verdict): `models/balrog_ai.py` — Qwen-Image painted the film's Balrog rising waist-deep from a rock ring (`tools/landmarks/ai/balrog_prompt.txt`, seed 3), TRELLIS.2 made the mesh (`ai/to_3d.py`), the picture is projected back on as its texture (`ai/project_paint.py`: pinhole view fitted by silhouette, depth test), tipped back 24° about his planted hands so he faces the game camera, generated rubble cut, ~140 high, 6 static parts of 22k tris on v8's mound and rift; shader fire on crown, both horns (new sets HORNL/HORNR), skull, shoulders, back, arms (face kept clear). v8 sculpt below kept in `balrog.py` (landmarks row `module='balrog'` to go back). **v8:** The Balrog (2026-11-26, first draft, awaiting the in-game test; replaces v4, the West-gate): the upper half of the Balrog clawing his way out of a molten rift, after `screenshots/balrog1.webp` / `balrog2.webp`: a hide of charred plates with fire in the seams, ram horns, a gaunt skull with burning eyes and a roaring maw full of fangs, talon hands with hooked claws dug into the ground of the neighbouring hexes, wings half-spread; **animated flames** on the head, the shoulders and both arms, stock fires on the head, arms and in the rift; the head turns slowly | `vendor/landmarks/Balrog` (model `tools/landmarks/models/balrog.py`) |
| Minas Tirith (Gondor's capital) | **v3** (2026-11-29; v1 with Mount Mindolluin and v2 with the Tower of Ecthelion are in git history): NO mountain and, at the user's wish, NO tower: the seven walled circles rise as a tall stepped cone like Carn Dûm's (the Citadel at 87.5); the first wall the tallest; the prow of pale rock splitting circles 2-7, level with the Citadel out to its point above the Great Gate; staggered gates; ~640 houses stacked against the walls and on the wall lines, houses built into the upper walls, white pennants; **the White Tree as a giant crowning the city** where the tower stood (its own model and texture): a 17-unit trunk of six twisted strands, four orders of ~300 branches, ~580 cut-out sprays of long leaves dark above and silver beneath hanging UNDER the branches, white blossom on the twig ends; around its roots the lawn, the pool, four Guards, Merethrond, the King's House, the Hall of the Kings; the skinned part is two benches (nothing moves); fits its own hex |
| Edoras (Rohan's capital) | v2, after the film (`edoras.jpg`): a great crag with a jointed sheer face over dry tussock slopes, ~100 weathered longhouses under heavy thatch on its foot, the log wall with wall-walk, watchtowers and gatehouse, a stone stair up a spur to Meduseld's compound (antique-gold thatch, horse-head gables, lesser and spired halls), barrows with simbelmynë, the Snowbourn; the banner of the Mark swings. The plain is the game's own ground | `vendor/landmarks/Edoras` (model `tools/landmarks/models/edoras.py`) |
| Erebor (the Dwarves' capital) | First draft, after the films' prologue: the Lonely Mountain (snow-capped summit, gullies, arms), the Front Gate cut in a dressed face at the head of its valley (stepped portal, gable head with the gilded crown and seven stars, pilasters, a gallery of lit windows, blue-and-gold banners), the doors ajar with a warm additive gold glow, two colossal dwarf warriors leaning on their axes, the River Running from culverts under the threshold, a dwarven bridge, Ravenhill's guard-post, five braziers; fits its own hex | `vendor/landmarks/Erebor` (model `tools/landmarks/models/erebor.py`) |
| Isengard (Saruman's capital) | **v2** (2026-12-07, awaiting the in-game test; v1 with the Ring of Isengard is in git history): after The Two Towers III.8 and the films, the tower ALONE, 242 high like the Eye of Barad-dûr, no ring and no plain (the game's ground round a low star of black rock): four many-sided piers (keen fins, flank ribs, collars) welded round an octagonal core, knife-edged buttress roots filling the hex, deep channels with rows of lancet windows (a few lit), the stair of 27 steps, the door, the balcony; near the summit the piers part into four horns sweeping out and up to spear points, lesser blades between them, the floor of polished stone written with signs. **Saruman the White** on it (models/saruman.py, an SDF sculpt with his own model and texture, 24 high, 36k tris: gaunt face, heavy brows, long white hair and forked beard, layered robes with trims and folds, the black staff of Orthanc with its claw round the white stone, the palantír raised in his left hand). Effects: the staff's white light and the palantír's glow (STAFF_GLOW), the palantír BURNING (PAL_FIRE: the stock shader fire on still cards) | `vendor/landmarks/Orthanc` (model `tools/landmarks/models/orthanc.py` + `saruman.py`) |
| The Shire (the Hobbits' capital) | **v12** (2026-11-30, a complete redesign after `screenshots/bag-end-old.png`; v4-v11 with Bilbo and Gandalf are in git history): a Gauss-bell HILL 44 high spilling over the W, E, NW and NE tiles and melting into them, its south edge 5.5 clear of the river of the Hobbits' default start (the model is tuned to that start, not to other sites); Bag End cut into its foot on the shore: the round green door 14.4 across with the brass knob in the middle, four deep-set round windows with candlelight, the curved stone front under a turf lip, arches of dressed stones; the garden strip (stepping stones, fence and gate, sunflowers, window box, bench); the OAK on the summit (to ~80, built like the White Tree); the chimney smoking as before. Main static + extra statics front/grass/tree + a still skinned part (fence, gate, bench) | `vendor/landmarks/BagEnd` (model `tools/landmarks/models/bag_end.py`) |
| Entwood (city-state) | v2 (2026-11-25, after `screenshots/treebeard.webp`, the book and the film; v1's size and sway approved in game): **Treebeard** filling his hex, 110 high, with a high-resolution face (its own mesh: wrinkles, knots, crow's feet, irises) and a denser beard (its own mesh); Merry and Pippin small and detailed (seated ~7 units: jackets, waistcoats with buttons, open Lórien cloaks with leaf brooches, faces, curls, hands, toes) on his shoulders; gnarled limbs of twisted bark cords, a hunched trunk, the tall head with the heavy brow, deep eyes under hooded lids, the long knotted nose, the lichen beard "twiggy at the roots, mossy at the ends", ram-like horns and a crown of branches with leaves (some turning), hanging moss; seven-toed feet running on as roots over a forest floor of ferns. **He leans slowly back and forth like a tree in the wind** (24 s loop, the whole body bending from the ankles) | `vendor/landmarks/Treebeard` (model `tools/landmarks/models/treebeard.py`) |
| Smaug's Lair (city-state) | v5 (2026-11-26; gold v3 and dragon v4 approved in game): **the hoard of Erebor spilling into all six neighbouring hexes** with treasures and the Arkenstone; **Smaug asleep on it** after *The Hobbit* ch. 12 and the film: coiled over the heap, rolled to show the long pale belly (the gem crust was removed 2026-11-26: in game it read as 'jelly beans'), painted scales, horns, fangs, dorsal spikes; the right wing folded over his back, **the left wing spread and draped over the gold inside his coil like a bat's** (humerus from under the chest, forearm, thumb claw hooked in the coins, four bowed knuckled fingers, membranes in slack folds with branching veins, scalloped trailing edge, the last panel hanging from his flank). Five static models in one gr2 (no skinned part). Still for now | `vendor/landmarks/Smaug` (model `tools/landmarks/models/smaug.py`) |
| Minas Morgul (a Mordor city, matched by name; the model was briefly on Carn Dum) | **First draft** (2026-11-26, after The Two Towers IV.8, the film and `screenshots/minas-morgul1.webp` / `minas-morgul2.webp`): a shelf of rock on the knees of the Ephel Dúath; three tiers of corpse-lit fluted walls with thorn crenellations, black curved blade-buttresses and spired towers; the gate "shaped like an open mouth with gleaming teeth" under the defaced Moon; the long white bridge over the Morgulduin lined with corrupt statues, pale flowers in the meads; ~110 dark houses with green-lit windows; the Tower of Sorcery (128 high: clawed roots, three stepped stages, five thorned galleries with pinnacles, lancets of corpse-light) and its **revolving top course**, "a huge ghostly head leering into the night" (skinned, ±38° over 24 s, to 140); green witch-fire (the Balrog's shader fire, tinted), rising green vapour, the glow of the Mouth and the Moon, the film's pillar of green light | `vendor/landmarks/MinasMorgul` (model `tools/landmarks/models/minas_morgul.py`) |
| Carn Dum (Angmar's capital, the Witch-king's) | **Done** (user 2026-11-27: "one of our best models so far. THE FOG IS AMAZING!"; built 2026-11-26 after `screenshots/carn-dum.webp`, Tolkien: the capital "beneath the northernmost peak" of the Mountains of Angmar, Angmar 'Iron Home', Carn Dûm 'Red Halls'; LOTRO; BFME II RotWK): the northernmost peak split into two jagged spires of rock columns (132/116, snow on the ledges, lesser needles on the shoulders) with the Red Halls cut in them (fire-lit windows, galleries, iron scaffolding); between them the keep (82) with its burning CROWN of iron tines (to 100) and the Watch; four walled terraces of dark red stone climbing by a grand stair through gatehouses, ~110 houses, forge yards, arched causeways east and west, the outer gate of iron, the fell-water; red shader fire; the whole fortress ENGULFED in dark fog (v5, 2026-11-27): standing banks through its whole height on rings narrowing with the model (8 heights, the front and flanks), threaded between the keep and the spires and aloft over the neighbouring tiles, a thin patchy haze lying over the tile and its six neighbours, curtains to look through south of the city; seamless cloud textures drifting SIDEWAYS only, never rising, no embers (`flames.fog_textures`); a faint light between the peaks | `vendor/landmarks/CarnDum` (model `tools/landmarks/models/carn_dum.py`) |
| Rivendell (the High Elves' capital; also Imladris) | **First draft** (2026-12-02, after Tolkien: the hidden valley at the gorge of the Bruinen modelled on Lauterbrunnen, the Last Homely House, the zig-zag path, "a narrow bridge of stone without a parapet", the terraces above "the loud-flowing Bruinen", oak, beech and pines, autumn; and `screenshots/rivendell1.jpg` / `rivendell2.jpg`): THE GREAT ROCK filling the tile (its top at 40, sheer fluted sides, a west and an east ledge, forested talus); the valley wall behind it (to ~74) with three ribbon falls and an upper hall on a terrace; the stream crossing the top in a channel under the ARCADE BRIDGE of lattice arches and little ribbed domes and pouring over the lip in two falls, a third from under the east house; the Last Homely House (two storeys, bell-cast green roofs with carved bargeboards and bronze finials, a cross gable, dormers, a gallery over the cliff on arched piers hung with autumn creeper), the Hall of Fire (tall lancets), the glass-roofed west house, the east house (its great arched window), the library, the belvedere, the slender tower with its ribbed leaf spire (to ~91), the Council's lattice pavilion on the east ledge, terraces with stone seats; every window lit warm, lanterns along the arcade; spruces and firs, autumn trees in gold, amber and rust, growth clinging to the faces. The falls, the river and the stream are shader-scrolled water; spray at the falls' feet; mist in the gorge | `vendor/landmarks/Rivendell` (model `tools/landmarks/models/rivendell.py`) |
| Every other city and city-state | Stock art | |

**Next:** the user's in-game verdict on the Balrog (does the skinned head draw beside four extra static models? do the animated flame tongues show and move? the stock fires' sizes), then on Treebeard (does the blended multi-mesh skin draw and sway?), on Erebor (glow, braziers' size) and Orthanc (Saruman's readability, the staff's light, pit fires) and Bag End (chimney smoke size, window glow), then the other 7 capitals one at a time (§7).

**Size rule (user, 2026-11-25):** a landmark fits its OWN hex and does not overlap the neighbouring tiles (Moria v4
at ±54 looked overwhelming next to stock mountains; at `Scale` 0.134 it is "perfect"). New models are authored 1:1
in in-game units (`Scale` 0.25) with the row's `envelope` `hex_in` ≈ 33.6, so the build refuses anything outside the
hex. (Barad-dûr v5 still spans two hexes; it predates the rule.)

## 1. How it works

```
GameEvents (synced, every client)      MEC_LandmarkImprovements.lua            the city's plot
  PlayerCityFounded   ---------------> Sync(city): wanted landmark?  -------> Plot:SetImprovementType(id, -1)
  CityCaptureComplete                  differs from the plot? set it                  |
  SetPopulation, PlayerDoTurn          same? do nothing                               v
  game load: all cities                                                  improvement art rows (GameData)
                                                                         ArtDefine_Landmarks -> .fxsxml -> .gr2
native houses + buildings (engine, untouched) ---------------------->    drawn together on the city tile
```

- **Which city:** a city gets a landmark when its name **key** is in the row's `name_keys`, or a player typed one of
  its `aliases` (case-insensitive), or it is the **original capital** of the row's `civ` whatever it is called
  (`City:IsOriginalCapital()`, `City:GetOriginalOwner()`, both used by stock scripts). The last rule exists because
  the Third Age maps' dynamic city names rename a city by its founding tile (2026-11-25: the Hobbits' capital
  founded as The Shire became Bag End and lost its landmark). A captured capital keeps its landmark; any other city
  renamed away loses it on the next turn.
- **The improvement:** no gameplay (no yields, no Build row, `Permanent`), so workers can never build it. Founding and
  capture clear a city plot's improvement (`CvCity::init` in the game DLL), so the script re-applies it on those
  events and checks every city on every turn. Syncing twice changes nothing.
- **Multiplayer:** only `GameEvents` and synchronised data (players, plots, name keys), so every client sets the same
  plots. Never use the localised city name. Never index `GameInfo.X["TYPE"]` directly (it returns wrong rows for some
  of our types); build lookups by iterating the rows.
- **Logging:** every change writes `MEC_LMI: city <key> (x,y) <old> -> <new>, plot now reports <new>` to `Lua.log`.

**Why it is reliable.** Improvements are drawn by the game's landmark system, the one that draws farms, mines and
citadels: one model per plot, at the plot centre, with a fixed layout, built for tile-filling models (stock ones
span ±45 to ±78 units). The DLL hands a city plot's improvement to the renderer like any other plot's
(`CvPlot::updateLayout`). Putting models *inside* the city's own art (dummy buildings + `WonderDefines`, the
project's first approach, in git history up to commit `4f8d08e`) failed at random because that system packs small
pieces into fixed slots around randomly laid-out houses. Do not go back to it.

## 2. Files

| Piece | Where |
|---|---|
| Landmark table, switches, XML/Lua generators | `tools/landmarks/improvements.py` |
| In-game script (template; the table is inserted at build time) | `tools/landmarks/MEC_LandmarkImprovements.lua` |
| Pack integration (art copy, fxsxml, GameData + text, effect defines, Lua hook, checks) | `tools/build_dlc.py` → `build_landmark_improvements()` |
| Offline Lua test (strict mock of the game API) | `tools/landmarks/test_improvements.py` |
| The art that ships: the exact files that drew in game | `vendor/landmarks/<Model>/` (provenance in `SOURCE.md`) |
| Model scripts (Blender) | `tools/landmarks/models/*.py`; first-generation drafts of all 14 capitals and 26 city-states in `tools/capitals/models/*.py` |
| Blender driver, texture baking, gr2 writers | `tools/landmarks/build_models.py`, `bake.py`, `lmodel.py`, `beam.py`, `granim.py`; `tools/capitals/` (`blib.py` primitives, `gr2.py`, `civ5model.py`) |
| Reference art | `eye-as-it-should-be.png` (the film still Barad-dûr v5 follows) |
| Local GPU tools (outside the repo) | `~/Apps/Comfy` (see its `README.md` and [`SPLASH.md`](SPLASH.md)): `blender-gpu` = Blender 5.3 with HIP Cycles on the RX 6900 XT (~3× faster renders/bakes than the CPU-only system `blender`; the build scripts have only been verified with the system Blender); ComfyUI image generation (reference/concept art, textures) and TRELLIS.2 image→3D (a first-pass mesh to sculpt from, not shippable as is) |

```
python3 tools/build.py && python3 tools/build_dlc.py --zip     # the pack, landmarks from vendor/ (no Blender needed)
build/venv/bin/python tools/landmarks/test_improvements.py      # Lua logic test (needs lupa in build/venv)
python3 tools/build_dlc.py --zip --no-landmarks                 # the pack without landmarks
```

The build fails if a vendored folder is missing, if an `.fxsxml` names a file (mesh, texture, animation, trigger,
decision tree) that is neither in the pack nor in the game's own `.fpk` packs, if a trigger fires an undefined
`ART_DEF_VEFFECT_MEC_*` effect or uses a bone missing from `BoneUsage`, if the rows change anything but the four
tables below, if a landmark has a Build row, or if a name key is not a real city name of the pack.

## 3. One landmark = these rows (generated from `improvements.IMPROVEMENTS`)

| Table | Row |
|---|---|
| `ArtDefine_LandmarkTypes` | `ART_DEF_IMPROVEMENT_MEC_LM_<KEY>`, LandmarkType `Improvement` |
| `ArtDefine_Landmarks` | Era `Any`, State `Constructed` and `Pillaged` → `MEC_LMI_<Key>.fxsxml`, `Scale`, LayoutHandler `SNAPSHOT`, ResourceType `ART_DEF_RESOURCE_ALL`, TerrainContour 1 |
| `ArtDefine_StrategicView` | TileType `Improvement`, an icon (`SV_Citadel.dds` for now) |
| `Improvements` | `IMPROVEMENT_MEC_LM_<KEY>`, `ArtDefineTag`, `Permanent`, no yields, text `TXT_KEY_IMPROVEMENT_MEC_LM_<KEY>` |

The `.fxsxml` is generated like the stock improvement files: one mesh plus its textures (`Anc_Citadel.fxsxml`). An
animated model adds its idle loop and the stock `LandmarkDecisionTree.ddtxml` (as `Oil_Rig.fxsxml` does); effects
are `TimedTrigger` files on bones listed in `BoneUsage` (as the stock gold mine does). Our effects
(`ART_DEF_VEFFECT_MEC_*`, `improvements.VIS_EFFECTS`) and the beam's model effect (`VIS_MODELS`) are written to
`MEDLC_LandmarkImprovements_VisEffects.xml` / `..._VisEffectModels.xml` and registered in the DLC package.

## 4. What the engine handles (proven in game)

| Item | Proven | Example |
|---|---|---|
| Size | 242 units high, about ±66 × ±74 (two hexes wide); every size from 61 to 242 drew on all 30 cities of one game | Barad-dûr v5 at `Scale` 0.125 to 0.5 |
| Detail | 30.5k vertices in one model part (the writer's limit is 32k: 16-bit indices); 2048² baked DIFF + 1024² SREF | Barad-dûr v5 tower |
| Animation | A skinned part (up to 32 bones) with a looping idle animation | The Eye, 18 bones, 6 s look-around loop |
| Effects | Particle fires and a model-effect beam on bones; they scale with the improvement's `Scale` | 8 Eye fires, a blaze, 6 braziers, the beam |
| Many at once | About 30 landmarks of several types in one game | Size-ladder test |
| Coexistence | Houses and city buildings draw with it | Both capitals |

**Not yet tried:** more than 242 high, more than one 32k part per model, several games in one game process.

**New in Moria v4 (untested in game until the user's test):**
- *The skinned part as a second 32k budget.* Its vertices can sit on two bones: `eyepivot` (moves) or `eyeroot`
  (never moves); a model module's `PIVOT_MATS` names the materials that move, the rest go on `eyeroot`
  (`bake.process` returns each vertex's material, `lmodel.write_building(eye=dict(still=...))`). Moria puts the
  massif in the static part and the doors, trees, lake and rocks in the skinned part; only the tentacles move.
- *A still, additive glowing picture* (`tools/landmarks/glow.py`): the lighthouse-beam FX material on our own quads,
  the picture in the texture's alpha, all tracks still. A rig bone with key `DOOR_GLOW` makes `build_models.py`
  write it; the preview draws it additively. Its quads are in the model's file units, so its VisEffect `Scale` is 1.0.
- *Bake options* (palette entries, opt-in): `tints` (regional colour discs), `snow` (z range + flatness),
  `cavity` (Cycles pointiness), `windows` (rows of dark windows on flat vertical walls, laid out along each wall
  from its normal; Minas Tirith's houses), and `b.ao_distance`.
- *Glow textures keep their lines in the distance:* `dds.write_dxt3(alpha_keep=...)` makes smaller mip levels keep
  part of the brightest alpha instead of the mean (Moria's doors read as a "glowing circle" without it).
- *Open ground is the game's own:* a model whose land is mostly flat (Edoras) sinks its plain just under z 0 and
  drops it (`terrain` `keep`), so the city's real terrain shows round it; only what rises above the ground is
  modelled (hill, barrows, river banks), and things on the plain stand on `max(height, 0)`. Water and roads that lie
  on the plain are ribbons a little above z 0 (the game's ground would hide anything below it).
- *More bake options:* `speckle` (dots of colour: flowers in grass, simbelmynë), and a `glow` with white lines and a
  tiny sigma paints a crisp emblem on a material (the white horse on Rohan's banner).
- *Realism lessons from Edoras v1 → v2 (user: "cartoonish... not a child's toy"):* match a reference image's palette
  (muted, weathered: dry tussock, dark timber, grey rock; no saturated greens or pure gold), its proportions (houses
  small beside the landmark's main mass), thickness (roofs as slabs with eaves and ridge rolls, footings into the
  slope), and density; drop toy-like props (blob trees, tube horses). `vcracks` (bake) paints vertical joints on
  steep rock; `uv_boost` keeps a small but important texture (the banner's emblem) sharp in a crowded atlas.
- *More than one glowing picture:* `build_models.GLOW_KEYS` lists the rig keys drawn by `glow.py` (`DOOR_GLOW`
  Moria, `GATE_GLOW` Erebor); each has its own model effect (`VIS_MODELS`) and file name (`glow_effect()['name']`),
  and its colour comes from `glow_effect()['tex_args']['color']` (Erebor: warm gold).
- *A skinned part where nothing moves* (Erebor: `PIVOT_MATS = set()`, `GAZE` fn = 0): everything is on the still
  bone; the part is just a second 32k budget that carries the effect bones (`fxglow`, `fire0..4`).
- *Orthanc:* a third glow key `STAFF_GLOW` (`MEC_OrthancGlow`: the staff's white light and the palantír's orange
  fire on one quad; a glow line may carry its own colour as a 6th item, `glow.texture`); pit fires reuse
  `TOWER_FIRE` (Barad-dûr's proven braziers); `loft_poly`/`wall_poly` in `orthanc.py` build hard-edged faceted solids
  from horizontal sections (counter-clockwise from above) and panels on an octagon's faces.
- *Bag End:* glow key `WINDOW_GLOW` (`MEC_BagEndGlow`); chimney smoke `CHIMNEY_SMOKE` = the stock BNW particle
  `ART_DEF_PEFFECT_DROMON_IDLE_SMOKE` at VisEffect `Scale` 1.2 (a guess); `PIPE_SMOKE` the same at 0.3 (v2's pipes). Holes are built in their own frame through
  `bag_end.Local` (a builder proxy that applies a matrix), each with a mound behind and a level yard cut in front of a
  curved front. Budget lesson: flat-shaded pieces roughly double their vertices when baked; `build_models.py` now
  prints both parts' counts before checking them.
- *Timed one-shot effects* (Bag End v4): a rig entry may carry a 5th item, trigger times in seconds of the idle loop;
  `build_models.py` then writes one trigger per time with `duration="0"` (as the stock artillery fires
  `CW_CANNON_SMOKE` at `time="0.844"`), so the effect plays once per loop. **Proven in game (v4 test): they re-fire
  on every loop.** A time may be `(time, duration)`: a lasting particle (Bag End: the gentle `DROMON_IDLE_SMOKE`)
  emitted for that long, then left to drift and fade. Lasting effects get `duration` = the loop's length (at least 10).
  Don't use musket/cannon smoke for gentle puffs: they flash and jet sideways ("ballistic missiles", the user).
- *Particle files:* `.psb` (binary, in the `.fpk` packs; the fpk record is `(0, 0, size, offset)`). Not edited yet:
  the stock particles are used as they are.
- *Animated positions* (`tools/landmarks/puffs.py`, Bag End's pipe puffs): a model effect whose bones MOVE, on
  `D3K8uC8u` position curves, the format of the stock oil rig's idle animation (`vendor/civ5/fx_oil_heavy_idlea.gr2`,
  extracted from the game's packs): a clamped quadratic B-spline, 8-bit knots (`OneOverKnotScaleTrunc` = the top 16
  bits of the float 255/duration) and 8-bit controls (byte * scale + offset per axis), one knot per tick. **Proven in
  game (v6): the cards move.** But the spline blends every jump over ~0.2 s, so a card hidden under the ground was
  seen rushing up to the face and back; v7 hides cards EDGE-ON (90 degrees about the vertical, on rotation curves; the
  game's camera never turns, so they have no width) and moves them to/from their hiding place only while edge-on.
  Scale is never animated (the stock game never does). `puffs.evaluate` + `granim.sample_quat_curve` decode written
  curves: always read the schedule back before shipping (it caught a late-binding bug that gave Gandalf Bilbo's
  times). The stock game has no gentle puff particle: musket/cannon smoke flash and jet ("ballistic missiles"), and
  the ship's idle smoke emitted for 0.8 s did not show.
- *Model effects of a module:* `model_effects(out_dir, k)` (files) and `preview_overlays(out_dir)` (additive quads
  for the preview) are picked up by `build_models.py`.
- *Cut-out SPRITES* (Bag End v8, `tools/landmarks/sprites.py` + `bake.py`): the building shader draws texels whose
  DIFF alpha is < 128 as holes (`AlphaMode 8`, `AlphaRef 128`, as in our template); the stock Hanging Gardens paint
  their palms and bushes this way. A palette entry `sprite=<RGBA image>` makes its faces cards: they keep their own
  0..1 coordinates (`b.sprite_uv`), skip the unwrap and all share one copy of the painting in a strip at the bottom
  quarter of the texture; `res.alpha` carries the cut-out into the DIFF (written with `alpha_keep` 0.35 so foliage
  doesn't erode in the far mip levels); `b.normal_fn` gives custom normals (leaves lit as one crown, grass lit like
  the lawn). Cards are single-sided, turned towards the game's camera (it never turns). Without sprite materials
  nothing changes. The preview cuts at 0.5 like the game. Untested in game: the cut-outs on our improvements.
- *Flickering light* (Bag End v9, `MEC_BagEndFlicker`): the same animated cards as the puffs (`puffs.write` with
  `tex_fn=puffs.glow_texture`): an additive card's width is its light, so yaw = acos(brightness) on the rotation
  curve (1,200 spans over 24 s) makes a candle: slow breathing, quick wavering, shimmer and a few gutterings, each
  window its own candle; the core drifts a little like a flame. The still glow (`MEC_BagEndGlow`) stays as the base.
- *Hiding the stock houses:* they can't be removed for one city (culture-wide, decided in the exe), but they are
  drawn at the game's ground level, so a landmark whose land stands above them (about 6 units) hides them, the way
  Erebor's mountain does. Bag End v3 raised its whole garden 6.5 for this; the user rejected the look ("a hexagonal
  pile of dirt"), so v4 is at ground level and only its big Hill covers the tile's middle. Units on the city tile are hidden the same way (their flags
  stay).
- *Grass tufts* (`bag_end.grass_tufts`): three-bladed tufts, each blade two faces a hair apart (one per side; the
  preview's red back-face marking then only shows as slivers at the edges).
- *Braziers* (`BRAZIER`): the Great Lighthouse fire at VisEffect `Scale` 0.35 (a guess; untested).
- *Blended skins of several meshes* (Treebeard, `lmodel.write_building(skins=...)`, `build_models.build_skins`;
  **proven in game 2026-11-25** with 3 meshes; v2 has 5): ONE skinned model `<name>_Eye` holding SEVERAL meshes (each its own
  32k budget and 2048 texture: `<name>_Eye`, `_Eye2`, `_Eye3` textures), every vertex with up to 4 bone weights
  (uint8, summing to 255) indexing the mesh's own BoneBindings, exactly the layout of the stock polder
  (`anc_polder.gr2`: 3 skinned meshes, 2 bindings each, weights 250/5). A module declares `SKIN_PARTS`, `BONES`
  (a chain), `weights(res, suffix)` (by height along the chain; by material for arms and riders) and `MOTIONS`
  (bone -> (pitch, roll, yaw) degrees over `LOOP`), written as D4nK16uC15u curves by `granim.rot_curve_value`
  and read back by `verify_motions`. `tools/landmarks/preview_lean.py` poses the WRITTEN files (decoded weights and
  curves) at several times and renders them: always run it before shipping a skin.
- *Relief bake* (`bake.py`, a builder's `b.relief`): a copy of the model, its bark faces subdivided ~64x and
  displaced by stretched Voronoi plates (F2-F1), is the source of the AO bake and of an object-space normal bake;
  the difference of its normals from those of an undisplaced copy with the same subdivision (not the game
  mesh's smooth normals: simple subdivision is faceted, which gave dark blotches), lit from the sun's side, multiplies
  the albedo. Fine bark
  fissures in the texture at no vertex cost (the building shader has no normal map).
- *Painted relief* (Smaug, `tools/landmarks/treasure.py` + `bake.py`): a palette entry `heightimg=dict(key, height,
  albedo, map='top'|'param', period, bump, cavity)` takes a painted colour map as the albedo and a height map that
  darkens the hollows and drives a Bump node; when any material has one, the bake compares object-space normals with
  and without the bumps (lit from the sun's side, a builder's `b.emboss`) and multiplies the albedo: every coin rim
  and scale edge in the texture, at no vertex cost. `map='top'` = object x, y / period (the coin heap, from above);
  `map='param'` = the builder's BODY COORDINATES (`b.param_uv[face] = [(u, v)]`, a `PARAM` UV layer; Smaug's
  `loft_param`: u = one scale row per perimeter / nv of length, v = angle / 2pi, so the scale count round the body
  is constant and scales shrink on the neck, the tail and the head). `treasure.dragon_scales` tiles in both
  directions (painted on an extended canvas and cropped).
- *A skinned model must not hang on the root bone alone* (Smaug v1, 2026-11-26: six meshes bound only to the root of
  a one-bone skeleton with no curve drew NOTHING in game, while the static part drew). Use a root plus a child bone
  carrying the vertices, driven by a real curve (`MOTIONS`), as Treebeard does, even when nothing should move yet.
- *Smaug v2 drew no skinned part either* (root + child bone with a curve, 5 meshes, spanning +-74): the cause is still
  open (left: a skinned part reaching beyond the own hex, or the number/size of textures). v3 ships the gold as ONE
  static mesh (`STATIC_PX` 2048); the dragon's meshes (`smaug.DRAGON_PARTS`) wait for a small skinned test.
- *Several static models in one landmark* (Smaug v4, `lmodel.write_static_models`, `build_models.build_statics`, a
  module's `STATIC_PARTS = [(suffix, build fn, px)]`, the first being `build`): the stencil plus one static model per
  part, each with its own mesh and texture (`<name>_2_DIFF.dds`...), no animation; the stock improvements are made
  this way (`anc_academy.gr2`: a dozen static models). Untested in game until the user's test.
- *Beyond the own hex:* Smaug's envelope `hex_in` 77.3 (about 2.3 hexes); the gold heightfield is split along the
  city's hexagon on ONE grid (the main heap a skinned mesh, the spills the static part), so the seam is exact.
- *Sprites:* `sprites.hanging_moss` (beard lichen / hanging moss, ragged top), `sprites.fern`,
  `leaf_cluster(autumn=)` (some leaves ochre and rust).
- *City-states:* a row's `minor` (a `MinorCivilizations` type) gives that city-state's ORIGINAL capital the
  landmark whatever it is called (`Player:IsMinorCiv`, `GetMinorCivType`); city-state name keys are checked
  against `MinorCivilization_CityNames`.
- *A skinned part with no effects* is fine: `rig()` may return `[]` (Minas Tirith: only its banner moves); the
  improvement row then has an animation but no `bones`/`trigger`, and its `FX_Triggers_*` file is not vendored.

- *The Balrog (2026-11-26), new techniques, untested in game until the user's test:*
  - **SDF sculpting** (`tools/landmarks/sdf.py`): signed distance fields on a numpy grid (ellipsoids, tapered capsules,
    rounded boxes; smooth-min blending, smooth-max carving, noise displacement), meshed by vectorised marching
    tetrahedra, Laplacian-smoothed, decimated in Blender to the budget (`sdf.add_to_builder`). The full-resolution
    sculpt is kept on the builder (`b.hires`) and is the source of the AO bake and of a **relief bake** (its normals
    against the game mesh's, lit from the game's sun side): every muscle and wrinkle the decimation removed comes back
    as shading. Explicit meshes (horns, teeth, claws, membranes) are added to `b.hires` too (`balrog.explicit`), or
    the selected-to-active bake finds nothing for them.
  - **Lava crust** (`bake.py` palette `lava=dict(...)`): Voronoi seams in object space with a white-yellow core, an
    orange rim and a red halo, a noise mask making some seams cold; a second fine scale; the plates raised by a bump
    (embossed like painted relief). The glowing part is exempt from AO and relief shading (emission blue = 1 - glow).
  - **Animated flame tongues** (`tools/landmarks/flames.py`): puffs.py's proven card machinery with an atlas of 7
    painted tongues + a soft glow, cards anchored at their foot, the full rotation `tilt * roll * yaw` (tilted back
    52 degrees to face the game camera; yaw = width, edge-on = hidden; roll = sway), a life cycle per tongue (born
    narrow, opens, rises and sways, thins away, drops back while edge-on), 6 s loop, 255 position ticks, 900 rotation
    spans; `flames.verify` reads the written curves back. Four effects of 30 cards (`BALROG_CROWN` on a bone under
    `eyepivot` so it turns with the head, `BALROG_MANE`, `BALROG_ARML`, `BALROG_ARMR`).
  - **Extra static models beside the skinned part** (`EXTRA_STATICS` in a module using `build_eye`/`rig`;
    `lmodel.write_building(extra_statics=)`): models `<name>_2.._5` between the main static model and `<name>_Eye`,
    each with a still track group in the idle animation. Combines Smaug's proven multi-static layout with the Eye's
    proven skinned part + effect bones (the combination itself is new).
  - `tools/landmarks/preview_flames.py` animates the WRITTEN files (models posed by the idle, flame cards from their
    decoded curves on their bones) into frames, a contact sheet and a GIF; `tools/landmarks/clay_preview.py` renders a
    module's geometry in clay in a minute (shape iteration before the slow bake).

- *Balrog test 1 (2026-11-26):* the skinned head did NOT draw (its effects did): the second skinned-part failure after
  Smaug. That file had 156k vertices in 7 models (the most ever), the skinned one last. **Put everything visible in
  static models** (Smaug: 5 static models drew); a skinned part only carries effect bones (Balrog v2: three stones).
  Keep a landmark's total near the proven ones (Smaug 112k, Treebeard 136k). Flames that open and close (edge-on
  cycling, ~1 s lives) looked like "random flashes" and went "crazy" when zoomed in (the perspective shows cards
  turning): v2 uses `flames.Steady`, persistent tongues that never turn edge-on (slow sway, breathing width, bob;
  12 s loop), leaning back towards the camera only on the head and shoulders and nearly upright on sloping limbs (else
  the card lies along the limb and is buried in it).

- *Balrog test 2:* size perfect at `Scale` 0.125. The persistent flames went "crazy" zoomed in exactly like v1's
  (perfect zoomed out), so the cause is in the engine and depends on zoom (suspected: the animation's level of detail,
  the rest pose far away and the full curves near). v3 `flames.write`: **the rest pose is the finished fire** (each
  card written in place on its own bone at its foot), the animation only turns the bones a little on the proven
  rotation curves, positions constant (no `D3K8uC8u` curves). Untested in game until the user's test.

- *Balrog test 3:* the rest-pose flame tongues rendered right at every zoom ("exactly as I want"); the stock Great
  Lighthouse fire at large VisEffect scales (2-5 at improvement `Scale` 0.125) was what flickered wildly zoomed in,
  so it was removed. For fire, use rest-pose flame cards (`flames.write`), not big stock particles. v4 also raises a
  crater mound of broken rock (6.5 high in game) over the tile's middle, hiding the stock houses.

- *Balrog test 4 (the user's video `screenshots/flame-flicker.mp4`):* a map of per-pixel change between frames showed
  the flame sets the engine animated (crown, head sides, left arm) jumping between poses every frame, while the sets it
  drew in their rest pose (shoulders, torso, right arm, the eye glow) were steady and did not move. Our per-card
  rotation curves on model effects are not reliable in game. v5: **all flame sets still**, in the proven glow layout
  (`flames.write_still`: every card baked in place on one bone, identity tracks). Animating flames safely is open.

- *Real fire, the game's own way (Balrog v6):* the stock fire pit (`fxm_fire_pit_01`, vendored in `vendor/civ5/`) is a
  STATIC mesh with no animation; its material (`FXShader`, a FireGrafix material, additive) has up to five layers of
  `BaseTextureMap` / `UVScrollingMap` / `AlphaLookupMap`, and the SHADER scrolls a photographic fire texture through a
  fixed flame-silhouette mask over elapsed time (layer 0) with rising embers (layer 1). The scrolling maps are tiny
  constant-colour textures (fire `133,255,0,184`). `flames.write_fire` draws our steady flame cards with clones of that
  material: four phase-shifted / mirrored copies of the fire photo and four silhouettes, the stock scrolling and ember
  textures by name. Moving fire with no bone animation for the engine to get wrong.

- *Minas Morgul (2026-11-26), new, untested in game:* `flames.fire_textures(tint=, speed=, soft=)` recolours the stock
  fire photo and its embers by brightness (green witch-fire; `<prefix>_Ember.dds` replaces the stock embers in
  `write_fire`), slows the scroll (vapour: 70) and swaps the flame silhouettes for soft rising columns
  (`soft_masks`); the pillar of light is a `glow.write` quad with its own tall texture, alpha dithered (DXT3 keeps 4
  bits: soft gradients band otherwise). The skinned part is a VISIBLE crown again (4.3k vertices, all on eyepivot,
  the Eye's layout) beside three extra statics: if it does not draw, the static spire core still tops the tower.

- ***Carn Dûm's fog (2026-11-26/27, approved: "THE FOG IS AMAZING!")*** - the recipe, after four rounds with the user:
  - *Not steam:* the fire's way (a photo scrolled UP through plume silhouettes, with rising embers) read as rising
    steam. `flames.fog_textures(prefix, tint, hspeed)` draws fog with the same stock fire material (`write_fire`), but:
    seamless cloud bases (`periodic_cloud`: white noise filtered to 1/f^beta by FFT, so they tile), bank silhouettes
    (`bank_masks`: soft ragged ovals fading to nothing at EVERY edge; v3's banks kept density at their top and bottom
    edges and, hundreds overlapping, showed as a patchwork of rectangles), a UV map scrolling SIDEWAYS ONLY (R 255,
    G 255, B = horizontal speed 10, A = vertical speed 0; the fire scrolls up at A 184) and an EMPTY ember texture.
    Verify the written UV map's bytes (`dds` offset 128: B, G, R, A) before shipping.
  - *Where:* fog must be IN FRONT of what it veils (cards behind the rock never show; cards rooted in the ground or
    behind walls are buried). Two kinds of cards: lying banks (`steady_tongues(tilt=-76)`, wide) for the ground haze,
    standing banks (the camera-facing default) through the model's whole height on rings that narrow with its
    silhouette, the front and flanks only (the camera never sees the back). Too much lying fog "looks like snow".
  - *How much:* additive layers add up: per-card colour stays dim (`FOG_STOPS` top 88, 94, 108; the effect can only add
    light, so "darker" = dimmer grey), density comes from the number of layers (Carn Dûm: 218 lying + 225 standing,
    plus the spires' banks). The fog may spread over the neighbouring tiles (hex measure 95 = their far edges): the
    effect is not checked against the envelope.
  - *Preview:* Cycles stops a ray after `transparent_max_bounces` (default 8) and renders BLACK beyond it: many
    overlapping additive cards showed as dark blocks that the game does not have. `pipeline.py` now sets 128.
- ***Rivendell (2026-12-02), new, untested in game:***
  - *Shader-scrolled WATER:* the falls, the Bruinen and the stream are `flames.write_fire_quads` strips (the stock fire
    material, as Bilbo's smoke) with OUR textures (`rivendell._water_base`: white water streaked along the flow with
    foam clumps; a softer veil; river ripples) and silhouettes constant ALONG the strip (`_water_mask`: soft sides only),
    so a strip may repeat the texture many times (v from N tiles at the source to 0 at its end, `FALL_TILE` 8 units).
    The proven upward scroll (UV map `133,255,0,A`) runs towards v = 0, so mapping v DECREASING along the flow makes the
    water run down the falls and along the river with no new scroll direction. Speeds `FALL_SPEED` 235, `VEIL_SPEED`
    150, `RIVER_SPEED` 70 and `SPRAY_SPEED` 40 are first guesses (the exe's rate per unit of A is unknown): tune from
    the user's verdict. Each fall = a core strip + a wider, slower veil; spray (`spray_textures`: cloud bases, soft
    rising columns, slow up-scroll, no embers) at the feet; gorge mist = Carn Dûm's fog recipe, pale and thin.
  - *Falls never in the rock:* each fall's path is computed from the analytic height field (free fall from its lip,
    never closer than `push` to the face) and the SDF gets a GROOVE carved behind it after the noise (`carve_falls`).
    A wall's real crest is the column maximum of the faded height field (v1 started the wall's falls at the unfaded
    `cliff_top` and they floated in the air).
  - *Height-field SDFs for sheer faces:* `(z - h) / sqrt(1 + |grad h|^2)` (a first-order distance, so the displacement
    noise works on vertical faces too); `faces_only` fades the fluting within ~3.5 units below the local top (v1's
    fluting threw up a crown of spikes round every brow).
  - *Elven architecture helpers:* `house` (plinth, walls, storey bands, pilasters, lit windows on every face, roof),
    `roof` (bell-cast slab with real thickness, gable walls with oculi, curling bargeboards, ridge roll, finials),
    `dormer`, `balcony` (slab, corbels, railing cards), `window` (round / pointed / circle; lit panes facing the camera
    are recorded in `WINDOWS` for the glow quads), `lamp` (`LAMPS`), `arch_band`, `substructure` (piers with tapered
    corbel feet into the rock). New sprites: `sprites.pine`, `autumn_spray`, `elf_railing`, `elf_lattice`.
  - *Cliff growth:* `face_growth` marches horizontally to the face (`face_hit`) and hangs small conifer and autumn
    bush cards on it, kept off the falls, piers and path; every foliage card is clipped to the hexagon (`card(clip=)`).
- *Carn Dûm's other techniques:* the spires are clusters of rock-column ribs around a thin core, each rib ending in its
  own point at a different height (one smooth cone per spire looked like a melted candle); `rock_face` ray-marches the
  cached spire field (`peaks_field`, trilinear `field_at`) to set windows, galleries and scaffolding on the rock; the
  helpers (`loft`, `tube`, `thorn`, `panel`, `wall_strip`, ...) come from `minas_morgul.py`; budget lessons: snow on
  roofs needs `snow` flatness ~0.8 (0.35 turned every roof white: "sugar cubes"), small towers get simple slit windows
  (a pointed-arch panel costs ~100 vertices after the bake).

- ***Smaug v9 (2026-11-29): belly-down, bat-wing skins, BREATHING*** (untested in game until the user's test):
  - *Breathing as an expansion field:* skinning only blends bone transforms, so a smooth outward swelling of the
    ribcage is built from FIVE TRANSLATION BONES, one per world direction (`brxp`, `brxn`, `bryp`, `bryn`, `brz`), each
    moving `BREATH_M` at the full breath on a D3K8uC8u position curve (`lmodel.write_idle_tracks(positions=)`, a
    module's `POSITIONS`; read back by `build_models.verify_positions`; `render_gif`/`preview_lean` decode it). A vertex
    that should move by d gets `|d.x| / M` on the x bone of d.x's sign (and so on), the rest on the still bone: the
    blend gives d exactly (to the 8-bit weights, ~0.01 units). d = the hide's outward direction (up on the back, out
    on the flanks, the belly only sideways) x `BREATH` (1.25 units) x a ramp along him (0 at the neck root, full over
    the ribcage, 0 behind the hips) x a fade with the distance off the hide (spikes and the folded wing ride along;
    the feet and the far parts of the spread wing stay on the coins). `smaug.breath(t)`: 4.2 s in, 0.7 s held,
    4.3 s out (quicker at first), a rest; 10 s loop, C1 everywhere.
  - *Layout:* the gold is the static model, the dragon ONE skinned model of four meshes (body, head, limbs, left wing)
    exactly like Treebeard's (proven), every mesh binding several bones (the head a 3 % hair on `brz`: the failed
    Smaug v2 meshes each bound one bone only, unlike Treebeard's). `smaug.ANIMATED = False` rebuilds the all-static v8
    layout if the skinned dragon does not draw.
  - *Bat wings as one skin* (`smaug.Skin`): membrane panels between edge-sample lists that share their edge vertices
    exactly (merged by position), the bones raised as RIDGES out of the skin along the merged mesh's normals (rounded
    top, soft fillet; no tubes on top, no ball joints), the bone faces in a hide colour (`wingbone`), a hem down round
    the free edges, veins half sunk. `push_out` keeps everything out of his body (the section with its `BULGES`:
    shoulder and thigh muscles that are part of the hide), so the membrane's root hugs his flank before it leaves it;
    the left wing's root runs on along the thigh to the knee as a bat's does. The right wing is folded as a bat folds
    it (humerus back, elbow raised over the back, forearm forward, fingers folded back along the flank in pleats).
  - *Pose:* `ROLL` 0 (v4-v8: 75, belly to the camera); each part leans with the heap's sideways slope (`SLOPE_ROLL`
    0.2 rad at most; 0.45 made him look half on his side again); both hind legs sprawled like a resting crocodile's.
  - `clay_preview.py` now renders `SKIN_PARTS`/`STATIC_PARTS` too, and takes custom views in `CLAY_VIEWS`.
- ***Smaug v10 (2026-11-29): the snore*** (v9 drew and breathed in game: "I really like the result"): breath out
  2.9 s (was 4.3), `BREATH` 1.75 (was 1.25); a `head` ROTATION bone (pivot at the back of the skull; the neck's last
  9 % blends onto it) lifts the head 1.7 degrees with the breath in, with a quick snort as the breath out starts;
  three model effects of puffs.py cards on bones at the snout (children of `head`), lasting triggers from the loop's
  start and `fScrollTime` 10 = the breathing's loop, so they stay in step: `MEC_SmaugGlow` (the fire inside lighting
  the nostrils), `MEC_SmaugFlame` (flickering tongues painted lying on their side, `smaug.flame_texture`; the card's
  width = the tongue's length, its centre moved to keep the base at the nostril), `MEC_SmaugSmoke` (puffs blown out by
  the breath, slowing, spreading, rising; ROUND most of their life and thinning quickly at the end: a card narrowed
  slowly reads as a vertical stripe). `build_skins` now writes triggers and effects for a module's `EFFECT_BONES` +
  `model_effects`; `preview_flames.py` takes `--cam` and `--t0` (it renders these effects from the written files).
- ***Smaug v11: in step with the breath; a spray of smoke.*** v10's effects played during the BREATH IN in game: an
  effect fired by a LASTING trigger at time 0 runs on its own clock from whenever the game creates it, which is not
  tied to the landmark's idle loop. **To sync an effect with a model's animation, fire it with a TIMED trigger at that
  moment of the idle loop** (`EFFECT_BONES` entries `(bone, key, time, duration)`; Smaug: 4.85 s = the breath out,
  living 9.9 s so the old one is gone before the next breath fires a new one: every breath re-syncs); the effect's
  time 0 is then that moment. `preview_flames.py` now starts each effect's clock at its trigger's time. Flames and
  glow dropped (the user: smoke only); two jets (`MEC_SmaugSprayL/R`, 30 cards each): puffs shot out at up to 30
  units/s, slowing (tau 0.5 s), fanning, rising, thinning in ~1.5 s; aimed east and up from the snout (the snout
  points almost at the camera: a jet along it was foreshortened into a clump; the tail's tip lies just beyond it).
  Pale additive smoke over bright gold has little contrast: strength 0.8.
- ***Smaug v12: a STEADY jet.*** v11's spray flickered in game (the user's video `screenshots/snoring-flicker.mp4`:
  groups of puffs vanishing for single frames, puffs jumping between spots): **fast per-card position/rotation curves
  on a model effect are not played back reliably** (as the Balrog's animated flame cards). v12 uses only what is
  smooth in game: the smoke MOVES IN THE SHADER (7 still cards with the stock fire material,
  `flames.write_fire_quads` + `flames.jet_textures`: cloud bases streaked along the flow, jet silhouettes narrow at the
  nostril and widening, the stock up-scroll = out of the nostril, speed 160, no embers, `fScrollTime` 600), and the
  effect's BONE moves in the landmark's own idle (in step with the breathing by construction): the cards lie in planes
  through the jet's axis (+x, east) facing the camera (elevation 50 degrees), so turning the bone about +x by
  90 x (1 - open) narrows them all (90 = edge-on); while closed the bone is parked 20 units under the gold (moved
  only while edge-on). Curve-fit lessons: acos(open) was too steep for the rotation curve (3.8 degrees off: use a
  linear angle) and a 20-unit drop in 0.15 s too sharp for the 8-bit position curve (ramps 0.35 s).
- ***Smaug v13: one fume.*** v12 in game: "for a fraction of a second several thin white plumes", nothing most of the
  breath: hiding cards edge-on by turning their bone depends on the camera's exact angle (do not rely on it). Back to
  v11's proven timing (timed trigger at the breath out) with Bag End's kind of puffs: `MEC_SmaugFume`, 24 large soft
  cards (2.6-3.8 units) leaving the snout one after another through the breath out along ONE path (out over the tail,
  ~9 units/s slowing, rising), so they overlap into a single fume; each opens over 0.3 s, stays round, thins over
  0.8 s; yaw curves 300 spans (v11: 1200 spans, 0.08 s openings, 30 units/s, 60 cards = flicker). Strength 0.8.

- ***Minas Tirith v2 (2026-11-29), notes:*** the White Tree is a whole extra static of its own (2048 texture, three
  sprite slots: `sprites.white_tree_spray` x2, `sprites.white_blossom`); thin tubes roughly DOUBLE their vertices in the
  bake (UV seams: 24k -> 49k with a fifth branch order), so the tree stops at four orders; leaf cards hang below and a
  little behind their twig so the pale branches show from the game's camera; `tree_normals` lights them as one crown.
  Bake gotchas: two coplanar top faces (a tower's shaft and its moulding) bake BLACK; a palette entry with `solid=True`
  skips the `glow` emblem painting (the banner came out plain black); `vcracks` on a long smooth rock face reads as wood
  grain. Walls are smooth rings (`strip_ring`), so the `windows` option (needs flat faces) is used on a faceted frieze.
- ***`fScrollTime` is a model effect's loop length*** (found 2026-11-26 from the user's video `screenshots/flame2.mp4`:
  the Balrog's fire surged for 0.2 s exactly once a second, every set in sync). The game restarts a model effect every
  `fScrollTime` seconds (`VisEffectModelArtInfo`; the stock XCOM trooper effects use their animations' lengths,
  2.56-3.26 s). Ours were all 1.0, copied from the beam, so every model effect restarted each second: the shader fire's
  scroll jumped back, and earlier the 6-12 s flame-card animations were cut off every second (the flicker of Balrog
  v1-v4). `improvements.VIS_MODELS` rows now take an optional third item, the loop length (the Balrog's fire: 600 s).
  Bag End's 24 s puffs and candle flicker probably need theirs set to 24 too.

- ***Minas Tirith v4: DENETHOR'S LAST RUN (2026-11-30)*** (v5: plays ONCE per capture, confirmed in game; see the v5 notes below). The skinned part
  (the two benches until v3; they are static now, in the court) is the burning Steward: a 10 s loop in which he
  bursts out of the White Tree's base, runs across the lawn (footsteps between the Tree's roots), the court and down
  the middle of the prow, steps onto the lookout at its point (the pennant moved to the east parapet), throws himself
  off and falls straight down the prow's face for ~3.4 s, disappearing behind the Great Gate's gatehouse (top z 14;
  below z 12.5 he is hidden from the game's camera), then returns hidden (under the ground, up inside the city's cone)
  to the Tree. Files: `tools/landmarks/denethor.py` (skeleton + motion, numpy), `models/denethor_body.py` (SDF body,
  ember-crusted clothes, skin weights), `denethor_env.py` (the city's real geometry along his way:
  `build/landmarks/work/denethor_env.npz`), `denethor_check.py` (foot slip, knee/elbow ranges, soles vs ground, the fall
  vs the prow's rock, stick-figure sheets; `--decoded` measures the WRITTEN curves), `curvefit.py`, `preview_denethor.py`
  (renders the written files: `build/landmarks/denethor/*.mp4`).
  - *Motion:* path + speed profile + cadence from running data; footsteps planned on flat spots (never on a root or
    the kerb), each foot PLANTED (heel strike, flat, heel rise about the ball) and the legs solved by two-bone IK
    (`knee_pole` = the leg turned 90 degrees forward about the pelvis's left-right axis: never singular); swings in
    JOINT-ANGLE space (`SwingJ`: from the toe-off pose to the landing pose with matched angular velocities, through
    heel-recovery / thigh-vertical / knee-drive keys); the swinging foot level in the world late in the swing (toes
    up); pelvis bob, rotation, obliquity, lean into curves; trunk counter-rotation; flailing arms. Leap: stance on the
    lookout, gather, takeoff at 64 degrees; fall with quadratic drag (terminal 33 u/s), drift dying away (tau 0.4 s),
    upright-ish tumble with windmilling arms and kicking legs (more pitch made his legs swing into the rock).
    Measured: foot slip 0 (decoded from the written curves <= 0.018 units), knee 15..158 deg (128 on flat ground).
  - *Curves:* LEAST-SQUARES fits (`lmodel.write_idle_fitted`): 21 rotation curves of 500 spans, the pelvis path on the
    8-bit D3K8uC8u (255 spans) with the 'hips' child carrying the mover's quantisation error (exact pair); the effect
    bones (children of the mover, never turning) follow body points. Bind pose hidden inside the city (`BIND`).
  - *Flames:* the Balrog's shader fire (`flames.write_fire_quads`), cards in front of him facing the camera, stock
    embers; lasting triggers, fScrollTime 600. v2 (the user: "MUCH MORE FLAME, ENGULF THE WHOLE BODY"): 5 effects,
    ~50 cards (`minas_tirith._cards`) on 9 bones (chest, hips, head, forearms, mid-thighs, mid-shins: 32 bones in all,
    the limit), three quarters of them in front of him. Still no animated cards: the flicker-free recipe.
  - *v3 (2026-11-30): the ROBE and a BELLY-DOWN fall.* The skirt (to just above the ankles) and wide bell sleeves are
    two-sided cloth SHELLS (`denethor_body.robe_skirt` / `robe_sleeve`: outer + inner surface, rolled hem, folds
    deepening to the hem); the skirt hangs from four PANEL bones (`skirt_f/b/l/r`, weights by angle round the body,
    the hips at the sash) driven by `Motion2._skirt`: a damped pendulum per panel (1.9 Hz, zeta 0.45) towards where
    gravity + the wind of his motion lay it (streams back in the run, up behind him in the fall), pushed out by the
    knees/shins/heels (hard constraint: never through his legs). The clavicle and wrist bones went to pay for the
    panels (still 32). The fall: a twisting dive (pitch 15 -> 87 degrees over 1.15 s with the push's momentum, yaw
    -90 so he lies along the prow's face, head west), back arched, head up, arms clawing forward/back (not out: the
    face is north of him, the gatehouse roof south), legs trailing and kicking; `denethor_check` now also checks the
    gatehouse roof (no part over it above z 14.3 before he is hidden).
  - *v4 (2026-11-30): a CLOAK, not a robe; no turn in the fall.* The user meant a cape: the long skirt and bell
    sleeves are gone (a belted tunic to mid-thigh, `tunic_skirt`, skinned hips -> thighs; close sleeves). The cloak
    (`denethor_body.cloak`, after the film's over-robes: black velvet, grey satin lining = its own material
    `dCapeIn`, near-black fur) hangs from under a fur mantle (`MANTLE`, standing up behind the neck) to his heels, open
    in front, two sooted silver clasps and a chain across the chest. Rig: the four skirt bones became `cape_ul/ur`
    (children of the chest, hinged across the shoulder blades) and `cape_ll/lr` (hinged at the small of the back);
    `Motion2._cape` simulates both halves (pendulums towards gravity + the wind of his motion, legs/arms push the
    cloth out at most 14 rad/s: an instant shove made it whirl). Fall: `FALL_YAW` 0 (the user: keep facing the way he
    jumped). Facing south his legs trail at the prow's face and his head points at the gatehouse, so: leap out at
    4 u/s, dive to 60 degrees (not 87), thighs forward and knees less bent, right himself to 30 degrees low down
    and drift 1.4 units back north (`DRIFT_BACK`) behind the gatehouse. `denethor_check` now really runs its
    prow/roof test (it sat after `__main__`): prow 0 samples, roof 2 at the hiding instant. `preview_denethor
    --view track:dx,dy,dz` locks the camera to him.
  - *v5 (2026-11-30): he falls ONCE, when the city is captured* (installed, the experiment awaiting the in-game
    test). Facts from the game's files: no stock decision tree plays a clip once (all 9 loop in every state, and a
    landmark has no state Lua can switch to), so the clip is made an HOUR long instead: two idles for one model,
    `MEC_LM_MinasTirith_Rest.gr2` (every bone at rest: he waits hidden inside the city, no flames; the
    `MINAS_TIRITH` row) and `_Fall.gr2` (the run + fall from the Tree, then held hidden deep under the ground to
    3600 s; the new row `MINAS_TIRITH_FALL` = same model + flame triggers held 3600 s, `fall_of`). The 8/16-bit knot
    formats can't carry that (255 uniform spans; 65535 ticks), so `_Fall` is written in the stock float format
    DaK32fC32f (free knots: every 0.02 s over the motion, then one span to 3600 s; template
    `vendor/civ5/theodora_neutral_idle.gr2`; `curvefit.full_knots/basis_matrix_u/float_variant`,
    `lmodel.write_idle_float/write_idle_rest`, `build_models.verify_float`). `MEC_LandmarkImprovements.lua`
    (synced events only): `CityCaptureComplete` -> the plot shows the FALL variant (`g_FallOf`; a NEW model even on a
    same-turn re-capture) until `PlayerDoTurn` of the capturer, then the plain landmark. Test switch
    `improvements.FALL_ON_FOUND` (ON now): founding Minas Tirith plays it too. The Annex/Puppet popup waits:
    `tools/landmarks/MEC_FallPopup.lua` spliced into BNW's `PuppetCityPopup.lua` (`build_dlc.build_capture_popup`,
    `UI/InGame/PopupsGeneric/`): while the captured tile shows a `*_FALL` improvement, the camera goes to the city and
    the stock popup is shown 8 s later (longer if another popup is open). **The experiment:** the whole design rests on
    a new landmark model starting its clip at 0 (the user saw him already falling when Minas Tirith was founded: most
    likely the 3.6 s of the founding animation and camera move). If he appears mid-run or not at all after a capture,
    the clip clock is not per model: then Denethor must move into a model effect (the stock XCOM trooper effects are
    skinned figures in FXShader_Skinned; effect clocks start when the effect is created).
  - *v5 multiplayer WARD + the capture test (2026-11-30).* No DLL hook can forbid an attack or a capture (no
    CanAttack/CanCapture GameEvent; `Game.SetPausePlayer` is a local hotseat pause), so: the synced capture handler
    gives the city `BUILDING_MEC_FALL_WARD` (+10000 hit points, never constructible: `CityCanConstruct`; maintenance
    1 so it is sellable); the capturer's client SELLS it when its delayed popup appears (`Network.SendSellBuilding`: a
    synchronised command, so every client lifts it together); if the sale is refused, or an AI captured, the
    capturer's next `PlayerDoTurn` lifts it. Test switches: `FALL_ON_FOUND` now False; `CAPTURE_TEST` True: when an AI
    founds a city with a fall (Gondor: Minas Tirith) the first human meets it, declares war and gets Musketmen on every
    free tile next to the city and Artillery on every free tile two away (log line `MEC_LMI: TEST capture army`).
  - *v5 the screens in order (2026-11-30; the user's test: Aragorn's defeat screen covered the fall).* The engine
    opens the leader view by itself on an AI leader message (Lua can only leave it: `UI.RequestLeaveLeader`), so:
    the capture (`MEC_LandmarkImprovements.lua`) fires `LuaEvents.MEC_FallCaptured` -> the new context
    `MEC_FallLeader` (this player's capture only) holds for 8 s (`MEC_FallHoldState`) and is busy (`MEC_FallBusy`);
    the stock leader screens (BNW LeaderHeadRoot + DiscussionDialog, base DiploTrade; `build_dlc.build_leader_hold`
    splices `MEC_LeaderHold.lua` and wraps their AILeaderMessage handler) swallow messages meanwhile, the root leaves
    the leader view and forwards them; after the fall `MEC_FallLeader` shows each one (the leader's scene picture =
    his scene XML's FallbackImage, 1600x900 filling the screen; title; words; Close), then the capture popup (which
    waits while busy, at most 60 s). `test_fall_ui.py` plays the whole order with the BUILT files in separate Lua
    states on one event bus. Untested in game: leaving the leader view the instant it opens; the message arriving
    after the capture event (if it comes first, it is not held).
  - *v5 in-game test 1 (2026-11-30): NOTHING played.* Lua.log: the FALL variant was set at the capture (a new
    model), the popup was held, the ward sold: all right. So under the SNAPSHOT layout handler a new landmark model
    does NOT start its clip at 0: the clip runs on a shared clock (with the hour-long clip he was always in the
    hidden part; the flame triggers ride the same clock). Also seen: during the capture the city briefly carried the
    new owner's default name (The Shire), so its tile got Bag End for an instant before the FALL variant (harmless).
    Experiment 2: the FALL row uses LayoutHandler ANIMATED (the stock animated landmarks: oil rig, polder, the camp
    animals; `improvements` row `layout`) and a 30 s cycle (`denethor.ONCE_T = 30`): if he bursts from the Tree at the
    capture, ANIMATED gives each model its own clock (then ONCE_T back to 3600); if he first appears at a random
    moment of the 30 s, the clock is shared there too (next: a unit or a model effect).
  - *v5 in-game test 2 (2026-11-30, ANIMATED + 30 s cycle; the user's video `screenshots/fall.mp4`).* Try 1: the fall
    played at the capture, then the popup. Try 2 (a second game in the same session): nothing during the 8 s, but
    1-2 s after ANNEX he burst from the Tree and ran the whole fall (video 0:17.5-0:22.5; Lua.log: nothing touched
    the tile at the annex). So under ANIMATED a FRESH model starts its clip at 0, but changing the improvement in the
    game state did not always rebuild the art at the capture, and any later rebuild of the city's art (annexing)
    replays it. Hence v5c: the fall is ART ONLY. The game state keeps the plain landmark (no g_Falling); the capture
    fires `LuaEvents.MEC_FallCaptured(x, y, capturer, plain, fall, isCapture)` on every client; `MEC_FallLeader.lua`
    (every client that has revealed the tile) swaps the tile's art on its own renderer 0.3 s later
    (`Events.SerialEventImprovementDestroyed` + `SerialEventImprovementCreated` with the FALL improvement, the stock
    DebugMode way, replaying the engine's own recorded arguments for that tile) and back to the plain art at 8.6 s.
    ONCE_T back to 3600 s. Untested in game: Lua firing those renderer events (DebugMode does).
  - *v5 in-game test 3 (2026-11-30, `screenshots/fall2.mp4`): art swap from Lua: the DESTROY worked, the CREATE (fall
    and plain) did not: the landmark vanished, the stock city showed (a reload restores it: the game state was
    plain all along). Likely: Destroyed + Created in one frame, the destroy processed last. Now the create comes
    0.25 s after the destroy; every art event for 30 s after a capture is logged (`MEC_FallLeader: [t] event ...`).
    Also: GenericPopup.lua includes EVERY `*Popup.lua` (base, Expansion2, ours) in a changing order and the last one
    wins: our PuppetCityPopup.lua replacement loaded first that session (popup not held). Now
    `MECFallHoldPopup.lua` WRAPS whatever capture layout ends up in PopupLayouts (metatable), holding it while
    `MEC_FallBusy`; the camera move is in MEC_FallLeader. `test_fall_ui.py` runs both include orders.
  - *v5 in-game test 4 (2026-11-30) + the final attempt.* Lua.log: `MECFallHoldPopup.lua:18: attempt to call global
    'rawget'`: the game's UI Lua has no rawget/rawset (the wrapper never ran: no hold). The Lua art events were
    delivered together ~0.9 s late (Destroyed + Created in one batch: the tile emptied), and the later, separate
    Created (plain) was ignored too: the renderer does not take a Lua SerialEventImprovementCreated. The engine's own
    order at a capture: our CityCaptureComplete script first, then CityCaptured + CityCreated (the city's art
    rebuilt). Final attempt = the game-state design of a4a4b57 + test 2's ANIMATED (`g_Falling`: the FALL variant
    from the capture to the capturer's next turn, hour-long clip) with: no Bag End blip (SetPopulation does not sync
    a plot the capture left cleared), the popup wrapper installed on the first frame after loading (no rawget), the
    ward, the held leader screen, the camera move and the 30 s art-event log. If it still fails, the capture
    animation is shelved (the user's decision).
  - *v5 in-game test 5 (2026-11-30): the city kept its model, the popup was held, but NO fall.* The log shows the
    engine itself created the FALL art 1.2 s after the capture (`ImprovementCreated(42, 22, 4, 4, 0, 50, ...)`), and
    nothing ran: a landmark's clip runs on a GAME-WIDE clock even under ANIMATED (test 2's runs at the capture and after
    the annex were the 30 s cycle coming round). No stock decision tree has a one-shot (`loop="false"`) sequence. Also:
    the engine's ImprovementCreated carries an ART index (50), not the improvement ID (35): why the Lua art swap drew
    nothing. Final design: DENETHOR IS A MODEL EFFECT (`MEC_DenethorFall`: the skin's meshes in a stock skinned
    effect file, FXShader_Skinned showing the baked texture, ZMode 4 like the XCOM troopers; his run + fall on the
    effect's own clock, an hour long; his flames = the effect's own lasting triggers on its effect bones;
    `lmodel.write_fx_skinned`, `build_models` FX_FIGURE). The FALL landmark stands still (`_Hold`, 3600 s) and its one
    lasting trigger on `root` spawns the effect when the game creates the FALL model (the capture). Popup hold 10 s.
  - ***v5 CONFIRMED in game (2026-11-30, the user: "Perfect, we made it ... the current approach works perfectly").***
    The rules this cost five tests to learn (they hold for every landmark):
    1. A landmark's idle clip runs on a GAME-WIDE clock (SNAPSHOT and ANIMATED alike): creating, swapping or
       rebuilding the model never restarts it. Never build a one-off moment on a landmark clip.
    2. A MODEL EFFECT spawned by a LASTING trigger (time 0, duration >= the landmark's loop) appears when the game
       creates the landmark's model and runs ITS OWN clip from that moment: the way to play something once, at a
       chosen moment. Set the effect's fScrollTime >= its clip (here 3600 s) so it never restarts.
    3. A skinned figure can be a model effect (FXShader_Skinned showing a baked texture, ZMode 4, like the stock XCOM
       troopers); its own TimedTrigger file can hang further effects (his flames) on its bones.
    4. Swap the improvement in the GAME STATE from a synchronised GameEvent (multiplayer-safe) to choose the moment;
       a Lua SerialEventImprovementCreated draws nothing (its 6th argument is an art index), Destroyed does work.
    5. The game's UI Lua has no rawget/rawset; GenericPopup.lua includes EVERY *Popup.lua in a changing order (wrap,
       don't replace); a held popup / leader message must wait for the effect (the art appears ~1.2 s after the
       capture).
    Release checklist: `improvements.CAPTURE_TEST` (the test army) and `REVEAL_MAP` off; `FALL_ON_FOUND` stays off.
  - *Build:* `build_skins` now takes `EXTRA_STATICS` + a module's `idle_samples`; `LM_CACHE=1` reuses the baked city
    (`build/landmarks/work/cache`), `LM_FAST=1` skips the big preview: a motion change rebuilds in ~25 s.
  - *Untested in game:* a 30-bone skinned figure beside five extra statics (Smaug v9's layout drew); 500-span rotation
    curves and the fitted 8-bit position pair; effects riding moving bones far from the bind pose.

- ***Bag End v12 (2026-11-30), notes:*** a landmark tuned to a civ's DEFAULT START: the river's line (`bag_end.river_y`,
  measured on the user's screenshot) bounds the model; `check_shore` refuses any vertex above ground south of it, and
  `preview_overlays` draws the river (blue) and the limit (red) as preview-only guides. A row's envelope may carry
  `preview_hex` (the real tile size) so the preview draws the true hex grid when `hex_in` is wider. `glow.write` quads
  may carry a UV range (items 6-9): one picture, one quad per window at its own depth along a curved front. The garden
  cut sits 1 unit BEHIND the wall's face (the step hides behind the wall) and softens into the banks beyond its ends.
  The candle flicker's `fScrollTime` is now its 24 s loop. Thin tubes still double in the bake: the oak (4 orders, 7
  limbs, 838 leaf cards) is 30.5k baked with SIDES (8, 6, 4, 4).
  **v12b (same day, the user: hill taller and wider on top, the tree "a bunch of leaves floating" without a trunk,
  taller, more realistic leaves and grass):** the bell 54 high, `0.7 exp(-q^1.4) + 0.3 exp(-q)` (a broad top, a
  Gaussian skirt); the front held at `WALL_H` 21 with a turf bank climbing behind it (`BANK` 1.25) = room above the
  house. The oak is TWO extra statics, `wood` (bark relief like Treebeard's, 28.6k) and `crown` (3,339 cards, 13.4k),
  built by one `oak(wb, lb, ...)` run twice with the same random draws (`_Null` builder for the other half); bare
  trunk to `FORK_H` 24 (girth 3.3), limbs towards the camera shorter and steeper and no leaves below the fork + 2, so
  the trunk shows from the game's camera; foliage in ~370 lumpy MASSES of small cards, each card's normal = the
  outside of its mass (`card_n` / `CARD_N`, looked up by position in `normals`), the painting chosen by that light
  (six `leaf_cluster` variants). Grass: 6,800 single cards in six kinds, each lit by the hill's surface normal under
  it, kinds by sun-facing, height and flower drifts. `bake.py`: a builder's `sprite_v` gives a cards-only part a
  taller sprite strip (a grid of 512 slots: 0.75 = 12 at 2048). Top of the tree ~110.
  **v12c (the user: hill between v12 and v12b, less spread, saturated greens, "believable and high-resolution grass
  and tree leaves ... look alive"):** hill 49 high, outline +-56 / 34 N / 37 S. Engine research: the BuildingShader's
  textures are only `Diffuse` + `BuildingSREF` (+ the engine's irradiance / spec ramps; no normal map for buildings:
  `ParameterSet1` of the stock material, shader names in the exe), so all leaf/blade light and shade is PAINTED:
  `sprites.oak_spray` (oak shoots: rosettes of lobed leaves, each with a lit/shaded half, curl, midrib, veins, sunny
  rim; young leaves yellow-green) and `sprites.meadow_tuft` (fewer, broader folded blades with a lit half and a midrib,
  kinds meadow/lush/sunlit/dry/daisies/buttercups/clover/seeds), saturated summer greens. Parts: front, grass (6,800
  tufts, `grassS*`), grass2 (4,500, `grassT*`: six more kinds), wood, twigs (a fifth order of fine twigs, its own
  model), crown (5,297 cards in 367 masses) = 147k vertices in 8 models (the most for a landmark so far; Balrog v1's
  156k was the skinned part failing). If parts go missing in game, cut grass2/twigs first.
  **v12d (the user: two oaks on top of the hill):** `TREES` = the approved oak moved as it is to the right slope
  (19, 8) and a sibling (seed 2077) with a taller trunk (`fork` 33) on the left slope (-20, 11), its limbs towards the
  neighbour held short (`away`); each oak = wood + twigs + crown models (`wood2`, `twigs2`, `crown2`): 11 models,
  ~218k vertices (by far the most; if parts go missing in game, cut grass2 and the twigs models first). On the 1.4-1.6
  slopes the hill eases by half round each trunk (`SHELF_R`), the roots are shorter, thinner and sunk in the turf,
  the trunk's foot starts under the lowest ground round it, grass grows to 3.8 from the trunks. (Level shelves read as
  steps; the trees nearer the summit made the crowns merge in the game's view.)
  **v12e (the user: Bilbo under the left oak, "detailed as hell", smoking, a looped puff without glitches):**
  `models/bilbo.py`, an SDF sculpt (Denethor's way: the 730k-triangle sculpt is the bake's AO/relief source, the
  game mesh decimated to 40k triangles = 31.6k vertices baked, its own extra static + 2048 texture). H 13 (the door is
  14.4); hobbit proportions; seated pose solved on the real ground (`pose(g)`: feet flat on the slope, leg and arm
  IK), turned -40 degrees to face down the slope (`BILBO_YAW`); ~270 helix curls on his head, pointed ears, face
  (sockets, lids, brows, nose, lips round the stem, smile lines); shirt collar/cuffs, burgundy waistcoat with six brass
  buttons and a watch chain, corduroy jacket (lapels, pocket flaps, cuffs with buttons, skirts on the grass), olive
  breeches with buttoned bands, bare shins, big feet (toes, nails, 60 curls of foot hair); the pipe with a glowing
  bowl; ridged-noise creases on the clothes. Materials = the tag of the primitive whose surface a face lies on
  (`materials`: nearest |distance|, small parts favoured). `SEAT` eases the slope into a nook (0.82, r 10) so he sits
  with his knees up (on the raw 55-degree slope his legs ran straight). Grass keeps off his footprint (`_in_bilbo`).
  **Smoke = shader only** (`smoke_effect`, `MEC_BilboSmoke`, bone `fxsmoke` at his lips, fScrollTime 600): two strips
  of camera-facing fire-material cards (`flames.write_fire_quads` now takes `pairs` and a per-card (v_bottom, v_top)):
  the PUFF strip from the lips forward and up, widening 0.45 -> 6, its texture one soft cloud per tile, run along the
  strip with v = 1 - s^1.5 (fast at the lips, slowing and spreading higher), mask in at the lips, out above; the WISP
  a thin thread from the bowl. Speeds = UV maps' A: `PUFF_SPEED` 46, `WISP_SPEED` 30 (the real rate is in the exe's
  compiled shaders: tune in game). The landmark's idle is now 600 s (`IDLE_T`; lasting effects re-fire per idle loop),
  the candles keep their 24 s. 12 models, ~250k vertices.

## 5. Making a model

**Authoring rules:** in-game units, Z up, origin at the hex centre, ground at z = 0, −Y = south = towards the
camera. The hex is about ±34 to its flat sides (E/W); a landmark may spill over the neighbouring hexes. Leave room
for the houses round the tile centre, or let the landmark rise from a crag or wall around them. Keep each part under
32k vertices; use baked textures (`BAKE = True`, `BAKE_PX = 2048`) for the high-fidelity look.

1. Write the model module in `tools/landmarks/models/` (`barad_dur_v5.py` is the template: materials, crag, stages,
   an optional skinned part with `build_eye()`, `rig()`, `GAZE` and effect bones; `PREVIEW` camera views).
2. Add a row to `ALL_LANDMARKS` in `tools/landmarks/landmarks.py` like `BARAD_DUR5`: `scale=0.25` (the writer
   multiplies the vertices by 4), its own `envelope` (size and vertex limits the build enforces), `animated` if it
   has a skinned part, `enabled=False` (the row only drives the Blender build). New effect keys go in
   `landmarks.EFFECTS` (names) and `improvements.VIS_EFFECTS` (sizes).
3. Build and look at the previews:
   `blender -b --factory-startup -P tools/landmarks/build_models.py -- <module>` → `build/landmarks/out/`,
   previews in `build/landmarks/preview/<model>.png` (and `<model>_Eye.png`).
4. Convert every `.gr2` to the stock section layout with zeroed bounding boxes and vendor the files:
   ```
   build/venv/bin/python -c "import sys,json,os,shutil; sys.path[:0]=['tools/landmarks','tools/capitals']; import probes
   M='<Model>'; o='build/landmarks/out'; d='vendor/landmarks/'+M; os.makedirs(d, exist_ok=True)
   for f in json.load(open(o+'/MEC_LM_'+M+'.files.json'))['files']:
       if f.endswith('.fxsxml') and f.startswith('MEC_LM_') or '_Fire.' in f: continue
       (probes.to_stock_sections(o+'/'+f, d+'/'+f, zero_obb=True) if f.endswith('.gr2') else shutil.copy2(o+'/'+f, d))"
   ```
   and add a line to `vendor/landmarks/SOURCE.md`.
5. Add its row to `improvements.IMPROVEMENTS` (key, title, dir, gr2, textures, `scale`, name_keys, aliases;
   animation, bones and trigger only if it has them). `Scale` 0.25 = authored size; 0.5 = twice that.
6. Render test: set `ALL_CITIES` to its key (and `REVEAL_MAP = True`), build, install, check every city and
   city-state draws it. To compare sizes, add rows with other `Scale`s and list them in `TEST_LADDER`: every city
   without a landmark of its own gets one of them by map position `(5x + 3y) mod n`, logged per city.
7. Reset the switches (§6), build, check it appears only on its capital, commit.

## 6. Switches (`tools/landmarks/improvements.py`)

| Switch | Production | Use |
|---|---|---|
| `ALL_CITIES` | `None` | A landmark key: every city and city-state gets it (render test) |
| `TEST_LADDER` | `[]` | Landmark keys spread over every city without its own landmark (size test) |
| `CONTROLS` | `[]` | Control plots next to Mordor's capital: `(letter, key)` |
| `REVEAL_MAP` | `False` | `True` removes the fog for human players (render tests) |

## 7. The capitals

| Civ | Capital (name key) | Model | Status |
|---|---|---|---|
| Mordor | Barad-dûr (`MEC_BARAD_DUR`) | `barad_dur_v5.py`, `Scale` 0.5 | **Done** |
| Goblins | Moria (`MEC_MORIA`) | `balrog.py` (the Balrog), `Scale` 0.25, hands and wings over the neighbouring hexes (v4 `moria_v4.py` kept in `vendor/landmarks/Moria4`, no longer packed) | **The Balrog: first draft installed** 2026-11-26, awaiting test |
| Gondor | Minas Tirith (`MEC_MINAS_TIRITH`) | `minas_tirith.py` v3, `Scale` 0.25, fits its hex, Carn Dûm's layout (main + 5 extra statics + a still skinned part, ~105k vertices) | v1 done ("amazing"); v2 "quite impressed"; **v3 (tower removed, the giant White Tree crowns the city) installed** 2026-11-29, awaiting test |
| Dwarves | Erebor (`MEC_EREBOR`) | `erebor.py`, `Scale` 0.25, fits its hex (ideas from the draft `dwarves.py`) | **First draft installed** 2026-11-25, awaiting test |
| Hobbits | The Shire (`MEC_THE_SHIRE`) | `bag_end.py` v12, `Scale` 0.25, the hill over the W/E/NW/NE tiles, never over the river (envelope `hex_in` 70, `preview_hex` 33.6) | **v12 first draft installed** 2026-11-30, awaiting test |
| High Elves | Rivendell (`MEC_RIVENDELL`, `MEC_IMLADRIS`, and the High Elves' original capital whatever its name) | `rivendell.py`, `Scale` 0.25, fits its hex; main static (the rock) + 5 extra statics (valley wall, house, east, arcade, woods) + stones carrying the effect bones, ~114k vertices | **First draft installed** 2026-12-02, awaiting test |
| Wood Elves | Northern Mirkwood (`MEC_NORTHERN_MIRKWOOD`) | draft `wood_elves.py` | To build |
| Isengard | Isengard (`MEC_ISENGARD`) | `orthanc.py`, `Scale` 0.25, fits its hex (ideas from the draft `isengard.py`); Saruman on the summit | **First draft installed** 2026-11-25, awaiting test |
| Rohan | Edoras (`MEC_EDORAS`) | `edoras.py` v2, `Scale` 0.25, fits its hex (v1 from the draft `rohan.py` was "cartoonish": rebuilt after the film still `edoras.jpg`) | **Done** (user: "look incredible") |
| Arnor | Annúminas (`MEC_ANNUMINAS`) | draft `arnor.py` | To build |
| Angmar | Carn Dûm (`MEC_CARN_DUN`, and Angmar's original capital whatever its name) | `carn_dum.py`, `Scale` 0.25, fits its hex; its fog spreads over the six neighbours (Minas Morgul's model was on it first by mistake; it is kept, on Minas Morgul) | **Done** (user: "one of our best models so far") |
| Easterlings | Rhûn (`MEC_RHUN`) | draft `easterlings.py` | To build |
| Southrons | Harad (`MEC_HARAD`) | draft `southrons.py` | To build |
| Umbar | Umbar (`MEC_UMBAR`) | draft `umbar.py` | To build |
| (city-state) Smaug's Lair | Smaug's Lair (`TXT_KEY_CITYSTATE_MECS_SMAUGS_LAIR`, minor `MINOR_CIV_MECS_SMAUGS_LAIR`) | `smaug.py`, `Scale` 0.25, spills into the 6 neighbours | v1 and v2: the spills drew, the skinned model never did; v3 (the gold alone, one static mesh) drew, "PERFECT"; v4-v8 static dragon approved; v9 (belly-down, bat-wing skins, breathing skinned dragon) drew and liked in game; v10 snore played on the breath in; v11 spray in step but flickered; v12 edge-on jet barely showed; **v13 (one fume of slow large puffs, timed trigger) installed** 2026-11-29, awaiting test |
| (city-state) Entwood | Entwood (`TXT_KEY_CITYSTATE_MECS_ENTWOOD`, minor `MINOR_CIV_MECS_ENTWOOD`) | `treebeard.py`, `Scale` 0.25, fits its hex | v1 size and sway approved; **v2 (detail) installed** 2026-11-25, awaiting test |

The drafts in `tools/capitals/models/` are first-generation, low-detail scripts for the old pipeline: use them for
ideas and layout, and build the real model in `tools/landmarks/models/` by §5.

## 8. Legacy code (not used by the pack)

The first approach's code is still in the tree but is not built by default: dummy landmark buildings
(`tools/landmarks/landmarks.py` rows and `gamedata()`/`wonder_defines()`, `MEC_Landmarks.lua`,
`build_dlc.py --landmark-buildings`), its debug tools (`MEC_RedrawCities.lua`, `probes.py` probes,
`outrig_probe.py`, `tools/rendertest/`) and Barad-dûr v3/v4 (`vendor/landmarks/BaradDur`, `models/barad_dur.py`).
Its notes and measurements are in git history (`docs/CITY_MODELS.md` up to commit `4f8d08e`).
`landmarks.py` is still needed: `ALL_LANDMARKS` rows and `EFFECTS` drive the Blender build, and
`probes.to_stock_sections` converts every shipped `.gr2`.
