"""Landmark IMPROVEMENTS (docs/LANDMARKS.md).

A landmark is a purely visual tile improvement that MEC_LandmarkImprovements.lua puts on a city's plot with
Plot:SetImprovementType. The city's own art (houses, buildings) is never touched. Improvement art is ordinary
ArtDefine_* database rows; effects use the DLC's VisEffect defines.

Which city gets which landmark: the city's name KEY (synchronised, the same with or without Dynamic City Naming),
or a name a player typed (aliases, case-insensitive). Every other city keeps stock art.

The art is vendored (vendor/landmarks/<Model>/): the exact files that drew in game, so the pack builds without
Blender. The Blender sources are tools/landmarks/models/*.py.

History of tests (all with this mechanism, 2026-11-24): Barad-dur v4 (static) on every city and city-state + control
plots (Elven Battle Tower, stock citadel art): all drew. Moria v3 on every city and city-state: all drew.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
VENDOR = os.path.join(ROOT, 'vendor', 'landmarks')

GAMEDATA_XML = 'MEDLC_LandmarkImprovements.xml'
TEXT_XML = 'MEDLC_Text_LandmarkImprovements.xml'
VISEFFECTS_XML = 'MEDLC_LandmarkImprovements_VisEffects.xml'
VISMODELS_XML = 'MEDLC_LandmarkImprovements_VisEffectModels.xml'
LUA = 'MEC_LandmarkImprovements.lua'

# One row per landmark.
#   key        -> IMPROVEMENT_MEC_LM_<key>, art tag ART_DEF_IMPROVEMENT_MEC_LM_<key>, fxsxml MEC_LMI_<Key>.fxsxml
#   dir        -> vendor/landmarks/<dir>: every file there is copied into the pack as-is
#   gr2 / textures -> what the generated .fxsxml names
#   scale      -> ArtDefine_Landmarks.Scale (in-game size = file size x scale; the hex is about +-32..41)
#   animation  -> (file, name) of an idle loop: played by the stock LandmarkDecisionTree (like the stock oil rig)
#   trigger    -> (ftsxml, model) TimedTrigger for effects on bones; bones = BoneUsage
#   name_keys / aliases -> which cities get it
#   civ        -> ...and that civilization's ORIGINAL capital, whatever it is called (2026-11-25: the Third Age maps'
#                 dynamic city names rename a capital by its founding tile, e.g. the Hobbits' to Bag End/Tuckborough)
#   minor      -> the same for a city-state (MinorCivilizations type): its original capital (Entwood: Treebeard)
BARAD_V5 = dict(dir='BaradDur5', gr2='MEC_LM_BaradDur5.gr2',
                textures=['Generic_Grey_8.dds', 'MEC_LM_BaradDur5_DIFF.dds', 'MEC_LM_BaradDur5_SREF.dds',
                          'MEC_LM_BaradDur5_Eye_DIFF.dds', 'MEC_LM_BaradDur5_Eye_SREF.dds'],
                animation=('MEC_LM_BaradDur5_Idle.gr2', 'Idle'),
                bones=['fxfire%d' % i for i in range(8)] + ['fxcore', 'fxbeam'] + ['fxtower%d' % i for i in range(6)],
                trigger=('FX_Triggers_MEC_LM_BaradDur5.ftsxml', 'MEC_LM_BaradDur5_Eye'))

IMPROVEMENTS = [
    # The Balrog of Moria (tools/landmarks/models/balrog.py, 2026-11-26; replaces Moria v4, the West-gate, kept in
    # vendor/landmarks/Moria4 but no longer packed): the upper half of the Balrog clawing his way out of a molten rift,
    # after the user's screenshots/balrog1.webp and balrog2.webp. Sculpted in signed distance fields (sdf.py), the
    # full sculpt baked into the textures; a hide of charred plates with fire in the seams. The rift (static), the
    # torso, both arms (the hands claw the ground in the neighbouring hexes) and the wings (half-spread) are static
    # models; the neck, head, ram horns and fangs are the skinned part (the head turns slowly, 12 s) carrying the
    # effects: animated flame tongues (flames.py: the crown of the head, the shoulders' mane, each arm; 4 x 30 cards),
    # the stock Great Lighthouse fire on the head (4), arms (6) and the rift (4), and the glow of the eyes and maw
    # (glow.py). Authored 1:1 in in-game units (Scale 0.25): about +-90 x (-62..+50), 100 high (the wings).
    # v2 (2026-11-26, after the first test: "too big; no face or horns; flames too quick, random flashes, crazy when
    # zoomed in"): Scale 0.125 (half: about +-45 x (-31..+25), 49 high); the head and horns a STATIC model (the skinned
    # head never drew, only the effects on its bones; the skinned part is now three stones carrying the bones);
    # ~115k vertices in all (v1 156k; Smaug's 112k draws); flames PERSISTENT (flames.Steady: always open, slow sway,
    # breathing width and bob on a 12 s loop, nothing turns edge-on) + a torso set (BALROG_BODY): 8 x 30 cards.
    # v3: the film's head (balrog1.webp); the flames' REST POSE is the finished fire (flames.write v3). v4 (user:
    # "one layer renders exactly as I want, another flickers massively when zoomed in: drop it; hide the stock
    # buildings"): the stock particle fires removed (only our flame tongues remain); he rises from a rocky mound 6.5
    # high in game (the stock houses, drawn at ground level, are under it), the magma pool on its top.
    # 2026-12-07 v9: the Balrog REDONE BY AI (models/balrog_ai.py): Qwen-Image picture -> TRELLIS.2 mesh, the picture
    # projected back on as its texture (tools/landmarks/ai/project_paint.py), tipped back to face the camera, ~140
    # high, in 6 static parts on v8's mound; the shader fire on the crown, BOTH HORNS (new sets), skull, shoulders,
    # back and arms (no eye glow quad: the painted eyes glow)
    dict(key='MORIA', civ='CIVILIZATION_MEC_GOBLINS', title='Moria', dir='Balrog',
         gr2='MEC_LM_Balrog.gr2',
         textures=['Generic_Grey_8.dds', 'MEC_LM_Balrog_DIFF.dds', 'MEC_LM_Balrog_SREF.dds'] +
                  ['MEC_LM_Balrog_%d_%s.dds' % (k, t) for k in (2, 3, 4, 5, 6, 7) for t in ('DIFF', 'SREF')] +
                  ['MEC_LM_Balrog_Eye_DIFF.dds', 'MEC_LM_Balrog_Eye_SREF.dds'],
         animation=('MEC_LM_Balrog_Idle.gr2', 'Idle'),
         bones=['fxcrown', 'fxhornl', 'fxhornr', 'fxheadf', 'fxmane', 'fxbody', 'fxarml', 'fxarmr', 'fxforel',
                'fxforer'],
         trigger=('FX_Triggers_MEC_LM_Balrog.ftsxml', 'MEC_LM_Balrog_Eye'),
         scale=0.125,     # v2 (user: 'around half the size')
         name_keys=['TXT_KEY_CITY_NAME_MEC_MORIA'],
         aliases=['Moria', 'Khazad-dum', 'Khazad-dûm', 'Khazad Dum', 'Khazad Dûm']),
    # Carn Dum (tools/landmarks/models/carn_dum.py, 2026-11-26), the Witch-king's capital, ANGMAR's (original) capital
    # whatever it is called, after the user's screenshots/carn-dum.webp, Tolkien (the capital "beneath the northernmost
    # peak" of the Mountains of Angmar; Angmar 'Iron Home', Carn Dum 'Red Halls'), LOTRO (a fortified city climbing the
    # slopes, iron gates, scaffolding and mining ledges, the castle's Watch over the city) and BFME II RotWK (the
    # fortress "resembles a crown"): the northernmost peak split into two jagged spires (132 and 116 high) rising from the
    # massif, the Red Halls cut in their faces (fire-lit windows, galleries, iron scaffolding); between them the keep
    # (88) with its CROWN of iron tines (to 112) and the Watch; the city of red stone climbing four walled terraces by a
    # grand stair through gatehouses; ~110 houses under snowy roofs; forge yards; arched causeways east and west; the
    # outer gate of iron; the fell-water. Effects: red shader fire (forges, braziers, the crown, the Watch), cold clouds
    # round the spires (v2: all round, full height) and low banks of ground fog round the foot and through the
    # lower terraces (v2, user: "more fog and mist, dark and creepy"), a pale light between their tips, the gate's firelight. Nothing moves (the skinned part = stones
    # carrying the bones, the Balrog's layout). Fits its own hex.
    dict(key='CARN_DUM', civ='CIVILIZATION_MEC_ANGMAR', title='Carn Dum', dir='CarnDum',
         gr2='MEC_LM_CarnDum.gr2',
         textures=['Generic_Grey_8.dds', 'MEC_LM_CarnDum_DIFF.dds', 'MEC_LM_CarnDum_SREF.dds'] +
                  ['MEC_LM_CarnDum_%d_%s.dds' % (k, t) for k in (2, 3, 4, 5, 6) for t in ('DIFF', 'SREF')] +
                  ['MEC_LM_CarnDum_Eye_DIFF.dds', 'MEC_LM_CarnDum_Eye_SREF.dds'],
         animation=('MEC_LM_CarnDum_Idle.gr2', 'Idle'),
         bones=['fxglow', 'fxfire', 'fxcrown', 'fxcloud', 'fxfog', 'fxhalo'],
         trigger=('FX_Triggers_MEC_LM_CarnDum.ftsxml', 'MEC_LM_CarnDum_Eye'),
         scale=0.25,
         name_keys=['TXT_KEY_CITY_NAME_MEC_CARN_DUN'],
         aliases=['Carn Dum', 'Carn Dûm', 'Carn-dum', 'Carn Dun']),
    # Rivendell (tools/landmarks/models/rivendell.py, 2026-12-02), the High Elves' capital, fitting its own hex, after
    # Tolkien (the hidden valley at the gorge of the Bruinen, the Last Homely House, the narrow stone bridge, the
    # zig-zag path, the terraces above the loud-flowing river, autumn) and screenshots/rivendell1.jpg / rivendell2.jpg:
    # THE GREAT ROCK carrying the house, the valley wall behind it with ribbon falls and pines; the stream crossing the
    # rock under the arcade bridge of lattice arches and pouring over the lip in two falls, a third from under the east
    # house; the Last Homely House (gallery over the cliff on arched piers), the Hall of Fire, the glass-roofed west
    # house, the east house, the library, the belvedere, the leaf-spired tower, the Council's pavilion; autumn woods.
    # Effects: every window's warm light and the lanterns (still glows); the falls, the river and the stream as
    # shader-scrolled water; spray at the falls' feet; mist in the gorge. Nothing moves in the model itself.
    dict(key='RIVENDELL', civ='CIVILIZATION_MEC_HIGH_ELVES', title='Rivendell', dir='Rivendell',
         gr2='MEC_LM_Rivendell.gr2',
         textures=['Generic_Grey_8.dds', 'MEC_LM_Rivendell_DIFF.dds', 'MEC_LM_Rivendell_SREF.dds'] +
                  ['MEC_LM_Rivendell_%d_%s.dds' % (k, t) for k in (2, 3, 4, 5, 6) for t in ('DIFF', 'SREF')] +
                  ['MEC_LM_Rivendell_Eye_DIFF.dds', 'MEC_LM_Rivendell_Eye_SREF.dds'],
         animation=('MEC_LM_Rivendell_Idle.gr2', 'Idle'),
         bones=['fxglow', 'fxlamp', 'fxfall', 'fxriver', 'fxspray', 'fxmist'],
         trigger=('FX_Triggers_MEC_LM_Rivendell.ftsxml', 'MEC_LM_Rivendell_Eye'),
         scale=0.25,
         name_keys=['TXT_KEY_CITY_NAME_MEC_RIVENDELL', 'TXT_KEY_CITY_NAME_MEC_IMLADRIS'],
         aliases=['Rivendell', 'Imladris', 'Karningul', 'Last Homely House']),
    # Minas Morgul (tools/landmarks/models/minas_morgul.py, 2026-11-26), the Witch-king's city, a MORDOR city matched by
    # its name (not the civ's capital: that is Barad-dur), fitting its own hex: after The Two Towers IV.8 and the film
    # (screenshots/minas-morgul1.webp, minas-morgul2.webp). A shelf of rock on the knees of the mountains; three tiers
    # of corpse-lit fluted walls with thorn crenellations, black curved blade-buttresses and spired towers; the gate
    # "shaped like an open mouth with gleaming teeth" under the defaced Moon; the long white bridge over the Morgulduin
    # lined with corrupt statues, pale flowers in the meads; ~110 dark houses with green-lit windows; the Tower of
    # Sorcery (clawed roots, three stepped stages, five thorned galleries with pinnacles, lancets of corpse-light) and
    # its REVOLVING top course, "a huge ghostly head leering into the night" (the skinned part, 24 s, +-38 degrees, the
    # Eye's proven mechanism). Effects: green witch-fire (the Balrog's shader fire tinted) on the crown, in the Mouth
    # and on the beacons; slow green vapour rising over the city and the stream; the glow of the Mouth and the Moon;
    # the film's PILLAR of green light from the top. Static models: the rock (+ bridge, stream), walls, city, tower.
    # About +-33 x (-36..+36), 140 high (the crown's spire).
    # 2026-11-26 (user): kept for later use; it was briefly on Angmar's capital Carn Dum (which now has its own,
    # CARN_DUM) and is back on cities named Minas Morgul only (a Mordor city).
    dict(key='MINAS_MORGUL', title='Minas Morgul', dir='MinasMorgul',
         gr2='MEC_LM_MinasMorgul.gr2',
         textures=['Generic_Grey_8.dds', 'MEC_LM_MinasMorgul_DIFF.dds', 'MEC_LM_MinasMorgul_SREF.dds'] +
                  ['MEC_LM_MinasMorgul_%d_%s.dds' % (k, t) for k in (2, 3, 4) for t in ('DIFF', 'SREF')] +
                  ['MEC_LM_MinasMorgul_Eye_DIFF.dds', 'MEC_LM_MinasMorgul_Eye_SREF.dds'],
         animation=('MEC_LM_MinasMorgul_Idle.gr2', 'Idle'),
         bones=['fxglow', 'fxbeam', 'fxcrown', 'fxgate', 'fxbeacon', 'fxmist'],
         trigger=('FX_Triggers_MEC_LM_MinasMorgul.ftsxml', 'MEC_LM_MinasMorgul_Eye'),
         scale=0.25,
         name_keys=['TXT_KEY_CITY_NAME_MEC_MINAS_MORGUL'],
         aliases=['Minas Morgul', 'MinasMorgul', 'Minas Ithil', 'Morgul']),
    # Minas Tirith v2 (tools/landmarks/models/minas_tirith.py, 2026-11-29, a complete redesign; v1 with Mount
    # Mindolluin in git history): Gondor's capital, fitting its own hex, NO mountain: the seven walled circles rising as
    # a tall stepped cone (Carn Dum's proportions), the prow of rock level with the Citadel out to its point over the
    # Great Gate, the staggered gates, houses stacked against the walls, and (v3, the user's wish) NO tower:
    # THE WHITE TREE, a giant in flower, crowns the city where the tower stood (its own model and texture: twisted
    # trunk, ~300 branches, hanging sprays of leaves dark above and silver beneath, white blossom). Static main + 5
    # extra statics (walls, town, town2, citadel, tree), each 2048 baked; a still skinned part (two benches).
    dict(key='MINAS_TIRITH', civ='CIVILIZATION_MEC_GONDOR', title='Minas Tirith', dir='MinasTirith',
         gr2='MEC_LM_MinasTirith.gr2',
         textures=['Generic_Grey_8.dds', 'MEC_LM_MinasTirith_DIFF.dds', 'MEC_LM_MinasTirith_SREF.dds'] +
                  ['MEC_LM_MinasTirith_%d_%s.dds' % (k, t) for k in (2, 3, 4, 5, 6) for t in ('DIFF', 'SREF')] +
                  ['MEC_LM_MinasTirith_Eye_DIFF.dds', 'MEC_LM_MinasTirith_Eye_SREF.dds'],
         # v5 (2026-11-30): Denethor waits hidden (the rest idle, no flames); he runs and falls only in the FALL
         # variant below, which MEC_LandmarkImprovements.lua swaps in when the city is captured
         animation=('MEC_LM_MinasTirith_Rest.gr2', 'Idle'),
         scale=0.25,
         name_keys=['TXT_KEY_CITY_NAME_MEC_MINAS_TIRITH'],
         aliases=['Minas Tirith', 'MinasTirith', 'Minas Anor']),
    # v5: the same model with Denethor's ONE run and fall (a fresh model at the capture: its clip starts at 0, the run
    # and fall take ~7.7 s, then he lies hidden for the rest of the hour-long clip) and his flames. Never matched by a
    # city's name: only swapped in by the script (fall_of), until the capturer's next turn.
    dict(key='MINAS_TIRITH_FALL', fall_of='MINAS_TIRITH', title='Minas Tirith (the fall of Denethor)',
         dir='MinasTirith', gr2='MEC_LM_MinasTirith.gr2',
         textures=['Generic_Grey_8.dds', 'MEC_LM_MinasTirith_DIFF.dds', 'MEC_LM_MinasTirith_SREF.dds'] +
                  ['MEC_LM_MinasTirith_%d_%s.dds' % (k, t) for k in (2, 3, 4, 5, 6) for t in ('DIFF', 'SREF')] +
                  ['MEC_LM_MinasTirith_Eye_DIFF.dds', 'MEC_LM_MinasTirith_Eye_SREF.dds'],
         # v5 final: the landmark itself stands still (its clip runs on a game-wide clock); its one LASTING trigger
         # spawns Denethor as a model effect when the game creates this model (at the capture), and the effect plays
         # his run and fall on its own clock from that moment (MEC_DenethorFall.fxsxml, with his flames)
         animation=('MEC_LM_MinasTirith_Hold.gr2', 'Idle'),
         # the in-game test of 2026-11-30: under SNAPSHOT (every other landmark) a NEW model did not start its clip
         # at 0 (a shared clock: nothing showed). ANIMATED = the stock animated landmarks' handler (the oil rig, the
         # polder, the camp animals): the experiment is whether it gives each model its own clock from its creation
         layout='ANIMATED',
         bones=['root', 'fxchest', 'fxhips', 'fxhead', 'fxarml', 'fxarmr', 'fxthil', 'fxthir', 'fxlegl', 'fxlegr'],
         trigger=('FX_Triggers_MEC_LM_MinasTirith.ftsxml', 'MEC_LM_MinasTirith_Eye'),
         scale=0.25, name_keys=[], aliases=[]),
    # Edoras v2 (tools/landmarks/models/edoras.py, 2026-11-25, after the user's film still edoras.jpg): a great crag
    # with a jointed sheer face and ledges over dry tussock slopes, ~100 weathered longhouses under heavy thatch on its
    # foot, the log wall with wall-walk, watchtowers and gatehouse, rail fences on the climbing road, a stone stair up a
    # spur to Meduseld's compound (antique-gold thatch, gold-bound posts, horse-head gables, lesser and spired halls),
    # the barrows with simbelmynë, the Snowbourn; the banner of the Mark swings (the only moving part). The plain is the
    # game's own ground. Static part 30.0k vertices (the land, stair, fences), skinned 28.9k (wall, buildings, banner).
    dict(key='EDORAS', civ='CIVILIZATION_MEC_ROHAN', title='Edoras', dir='Edoras',
         gr2='MEC_LM_Edoras.gr2',
         textures=['Generic_Grey_8.dds', 'MEC_LM_Edoras_DIFF.dds', 'MEC_LM_Edoras_SREF.dds',
                   'MEC_LM_Edoras_Eye_DIFF.dds', 'MEC_LM_Edoras_Eye_SREF.dds'],
         animation=('MEC_LM_Edoras_Idle.gr2', 'Idle'),
         scale=0.25,
         name_keys=['TXT_KEY_CITY_NAME_MEC_EDORAS'],
         aliases=['Edoras', 'Meduseld']),
    # Erebor (tools/landmarks/models/erebor.py, 2026-11-25), the Dwarves' capital, fitting its own hex: the Lonely
    # Mountain (snow-capped summit, ribbed gullies, arms; the gate valley between the southern ones), the Front Gate
    # cut in a dressed face (stepped portal, gable head with the gilded crown and seven stars, pilasters, a gallery of
    # lit windows, blue-and-gold banners), the doors ajar with a warm additive glow (model effect MEC_EreborGlow on
    # bone fxglow), two colossal dwarf warriors leaning on their axes, the River Running from culverts under the
    # threshold, a dwarven bridge, Ravenhill's guard-post; five braziers (fire0..4: gate x2, bridge x2, Ravenhill).
    # Nothing moves. Static part 23.1k vertices, skinned 10.7k; 2 x 2048 baked. About +-31.5 x (-37..+36), 59 high.
    dict(key='EREBOR', civ='CIVILIZATION_MEC_DWARVES', title='Erebor', dir='Erebor',
         gr2='MEC_LM_Erebor.gr2',
         textures=['Generic_Grey_8.dds', 'MEC_LM_Erebor_DIFF.dds', 'MEC_LM_Erebor_SREF.dds',
                   'MEC_LM_Erebor_Eye_DIFF.dds', 'MEC_LM_Erebor_Eye_SREF.dds'],
         animation=('MEC_LM_Erebor_Idle.gr2', 'Idle'),
         bones=['fxglow'] + ['fire%d' % i for i in range(5)],
         trigger=('FX_Triggers_MEC_LM_Erebor.ftsxml', 'MEC_LM_Erebor_Eye'),
         scale=0.25,
         name_keys=['TXT_KEY_CITY_NAME_MEC_EREBOR'],
         aliases=['Erebor', 'Lonely Mountain', 'The Lonely Mountain']),
    # Orthanc v2 (tools/landmarks/models/orthanc.py, 2026-12-07; v1 with the Ring of Isengard is in git history),
    # Isengard's capital: the tower alone, 242 high like the Eye of Barad-dur, its knife-edged roots filling the hex on
    # a low star of black rock: four many-sided piers round an octagonal core, deep channels with lancet windows, the
    # stair of 27 steps, the door, the balcony, the four horns round the summit floor written with signs; Saruman the
    # White on it (an SDF sculpt, his own model: the staff of Orthanc in his right hand, the palantir raised high in
    # his left). Effects: the white stone of the staff and the palantir's red glow (MEC_OrthancGlow, bone fxglow), the
    # palantir's shader fire (MEC_PalFire, bone fxpal). Nothing moves.
    dict(key='ORTHANC', civ='CIVILIZATION_MEC_ISENGARD', title='Orthanc', dir='Orthanc',
         gr2='MEC_LM_Orthanc.gr2',
         textures=['Generic_Grey_8.dds', 'MEC_LM_Orthanc_DIFF.dds', 'MEC_LM_Orthanc_SREF.dds'] +
                  ['MEC_LM_Orthanc_%d_%s.dds' % (k, t) for k in (2, 3) for t in ('DIFF', 'SREF')] +
                  ['MEC_LM_Orthanc_Eye_DIFF.dds', 'MEC_LM_Orthanc_Eye_SREF.dds'],
         animation=('MEC_LM_Orthanc_Idle.gr2', 'Idle'),
         bones=['fxglow', 'fxpal'],
         trigger=('FX_Triggers_MEC_LM_Orthanc.ftsxml', 'MEC_LM_Orthanc_Eye'),
         scale=0.25,
         name_keys=['TXT_KEY_CITY_NAME_MEC_ISENGARD'],
         aliases=['Isengard', 'Orthanc', 'Angrenost']),
    # Bag End v12 (tools/landmarks/models/bag_end.py, 2026-11-30, a complete redesign after the user's
    # screenshots/bag-end-old.png; v1-v11 with Bilbo and Gandalf smoking are in git history): a Gauss-bell HILL, 44
    # high, spilling over the W, E, NW and NE tiles and melting into them, its southern edge 5.5 clear of the river
    # along the southern tiles (the Hobbits' default start); Bag End cut into its foot right on the shore: the round
    # green door (14.4 across) with the brass knob in the middle, four deep-set round windows with candlelight
    # (MEC_BagEndGlow: one quad per window; MEC_BagEndFlicker), a curved stone front under a lip of turf, arches of
    # dressed stones; the garden strip (stepping stones, a fence and gate along the shore, sunflowers, a bench); the
    # OAK on the summit (to ~80); the brick chimney smoking (smoke0, CHIMNEY_SMOKE, unchanged). Main static + extra
    # statics front / grass / tree (2048 each) + a still skinned part (fence, gate, bench) carrying the bones.
    dict(key='BAG_END', civ='CIVILIZATION_MEC_HOBBITS', title='Bag End', dir='BagEnd',
         gr2='MEC_LM_BagEnd.gr2',
         textures=['Generic_Grey_8.dds', 'MEC_LM_BagEnd_DIFF.dds', 'MEC_LM_BagEnd_SREF.dds'] +
                  ['MEC_LM_BagEnd_%d_%s.dds' % (k, t) for k in range(2, 12) for t in ('DIFF', 'SREF')] +
                  ['MEC_LM_BagEnd_Eye_DIFF.dds', 'MEC_LM_BagEnd_Eye_SREF.dds'],
         animation=('MEC_LM_BagEnd_Idle.gr2', 'Idle'),
         bones=['fxglow', 'smoke0', 'fxflick', 'fxsmoke'],
         trigger=('FX_Triggers_MEC_LM_BagEnd.ftsxml', 'MEC_LM_BagEnd_Eye'),
         scale=0.25,
         name_keys=['TXT_KEY_CITY_NAME_MEC_THE_SHIRE'],
         aliases=['The Shire', 'Shire', 'Bag End', 'Bag-End']),
    # Treebeard with Merry and Pippin (tools/landmarks/models/treebeard.py, 2026-11-25, after the user's
    # screenshots/treebeard.webp, the book and the film): the landmark of the city-state of Entwood. The forest floor
    # (root mound, seven-toed feet running on as roots, ferns, stones) is static; Treebeard is ONE skinned model of
    # five meshes (bark body / the head and face at high resolution / crown, horns and leaves / lichen beard and
    # hanging moss / Merry and Pippin, small and detailed: v2 after the user's first test), every vertex weighted along
    # a chain of bones from the ankles up: the whole Ent bends slowly like a tree in the wind (24 s loop, two sways back
    # and forth and a side roll; the top travels about 7 units; user: "size and animation perfect"). Static part
    # 14.9k vertices, skins 23.1k / 24.4k / 19.4k / 23.0k / 31.6k; 5 x 2048 + 1024 baked (bark relief baked in). About
    # +-32 x +-34, 110 high. No effects. minor = the city-state's ORIGINAL capital gets it whatever it is called.
    dict(key='TREEBEARD', minor='MINOR_CIV_MECS_ENTWOOD', title='Treebeard', dir='Treebeard',
         gr2='MEC_LM_Treebeard.gr2',
         textures=['Generic_Grey_8.dds', 'MEC_LM_Treebeard_DIFF.dds', 'MEC_LM_Treebeard_SREF.dds',
                   'MEC_LM_Treebeard_Eye_DIFF.dds', 'MEC_LM_Treebeard_Eye_SREF.dds',
                   'MEC_LM_Treebeard_Eye2_DIFF.dds', 'MEC_LM_Treebeard_Eye2_SREF.dds',
                   'MEC_LM_Treebeard_Eye3_DIFF.dds', 'MEC_LM_Treebeard_Eye3_SREF.dds',
                   'MEC_LM_Treebeard_Eye4_DIFF.dds', 'MEC_LM_Treebeard_Eye4_SREF.dds',
                   'MEC_LM_Treebeard_Eye5_DIFF.dds', 'MEC_LM_Treebeard_Eye5_SREF.dds'],
         animation=('MEC_LM_Treebeard_Idle.gr2', 'Idle'),
         scale=0.25,
         name_keys=['TXT_KEY_CITYSTATE_MECS_ENTWOOD'],
         aliases=['Entwood', 'Treebeard']),
    # Smaug's Lair (tools/landmarks/models/smaug.py, 2026-11-26, first draft): the hoard of Erebor with Smaug asleep on
    # it. THE FIRST LANDMARK REACHING INTO THE NEIGHBOURING HEXES: the main heap (19 high) on the city's hex, a floor
    # of gold with lobes flowing into all six neighbours (fading into their ground, loose coins round the edges). Coins
    # and scales are PAINTED RELIEF (tools/landmarks/treasure.py + bake.py heightimg): a coin heap mapped from above,
    # a scale sheet in body coordinates; ~95 treasures (goblets, crowns, swords, shields, helms, chests, gems, the
    # Arkenstone), ~700 loose coins. Smaug: neck, body and tail lofted along a spine coiled over the heap, folded wings
    # with membranes, tucked hind legs, horns, teeth, dorsal spikes. Static part 24.3k vertices (the spills); one
    # skinned model of five meshes on a child bone driven by a still curve (Treebeard's proven layout: the first test,
    # six meshes bound only to the root of a one-bone skeleton without a curve, drew the static part only). v2: the
    # central heap 25 high, Smaug bigger, the film's umber-red hide with ember flecks, the crest round his head.
    # v3 (2026-11-26, after the v2 test drew the spills again but still not the skinned model): THE GOLD ALONE, AS ONE
    # STATIC MESH like every proven static landmark: the central heap (24 high, lumpy) and the spills are one height
    # field and one coin texture (2048), 120 loose coins, 26 treasures; 29.5k vertices. The dragon comes later.
    # v4 (2026-11-26, the user: "the gold piles are PERFECT"): Smaug asleep on the heap, as FOUR MORE STATIC MODELS in
    # the same file (gold, body, head, limbs, belly crust; one texture each; the stock improvements are built this way):
    # The Hobbit ch. 12, "turned partly on one side ... his long pale belly crusted with gems and fragments of gold",
    # the bare patch in the hollow of his left breast, "wings folded like an immeasurable bat", the huge coiled tail with
    # its tip by his snout; the film's wyvern anatomy and umber-red hide with ember flecks (screenshots/smaug-awake.png).
    # About +-73 x (-83..+77), 42 high.
    # v9 (2026-11-29, the user: "make the sleeping Smaug look realistic and alive"): he lies ON HIS BELLY; both wings
    # are one bat-like skin each (bones raised out of the membrane, shoulders and thighs part of his hide, the left
    # wing's membrane reaching his knee); HE BREATHES: the dragon is ONE SKINNED MODEL of four meshes (body, head,
    # limbs, left wing; Treebeard's proven layout) whose ribcage swells and settles on a 10 s loop (smaug.breath),
    # moved by five translation bones on D3K8uC8u position curves; the gold stays the static model.
    # smaug.ANIMATED = False rebuilds the v8 layout (all static: then textures _2.._5 and no animation).
    dict(key='SMAUG', minor='MINOR_CIV_MECS_SMAUGS_LAIR', title="Smaug's Lair", dir='Smaug',
         gr2='MEC_LM_Smaug.gr2',
         textures=['Generic_Grey_8.dds', 'MEC_LM_Smaug_DIFF.dds', 'MEC_LM_Smaug_SREF.dds'] +
                  ['MEC_LM_Smaug_Eye%s_%s.dds' % (k, t) for k in ('', '2', '3', '4') for t in ('DIFF', 'SREF')],
         animation=('MEC_LM_Smaug_Idle.gr2', 'Idle'),
         bones=['fxfume'],                                         # v13: the snore (smaug.EFFECT_BONES)
         trigger=('FX_Triggers_MEC_LM_Smaug.ftsxml', 'MEC_LM_Smaug_Eye'),
         scale=0.25,
         name_keys=['TXT_KEY_CITYSTATE_MECS_SMAUGS_LAIR'],
         aliases=["Smaug's Lair", 'Smaug']),
    # Barad-dur v5, the film's tower (tools/landmarks/models/barad_dur_v5.py, 2026-11-24 night): crag + five-stage
    # spire with clinging turrets + the two-pronged crown, baked 2048, 30.5k vertices; a skinned Eye (6.3k vertices)
    # with the 6 s look-around loop, a ring of fire + a blaze round it, the searching beam, six braziers on the
    # tower. Authored in in-game units and written x4, so Scale 0.25 = 1:1 (about +-33 x +-37, 121 high).
    # PRODUCTION SIZE x2 (user, 2026-11-24, after the size-ladder test drew every size on every city): Scale 0.5,
    # about +-66 x +-74 (two hexes), 242 high; the fires and beam grow with it.
    # (v3, the Eye of the first release, is kept in vendor/landmarks/BaradDur but no longer packed.)
    dict(BARAD_V5, key='BARAD_DUR', civ='CIVILIZATION_MEC_MORDOR', title='Barad-dûr', scale=0.5,
         name_keys=['TXT_KEY_CITY_NAME_MEC_BARAD_DUR'],
         aliases=['Barad Dur', 'Barad-dur', 'Barad-dûr', 'Barad Dûr', 'Baraddur']),
    # The size-ladder test rows (x0.5 / x1.5 / x2 on every other city, 2026-11-24) are described in docs/LANDMARKS.md
    # (all drew); add rows like dict(BARAD_V5, key='BARAD_X150', title=..., scale=0.375, name_keys=[], aliases=[])
    # and list them in TEST_LADDER to repeat it.
]

# Effects used by the triggers above (VisEffectInfoDefines / VisEffectModelDefines in the DLC package).
# Values as tuned for Barad-dur v3 in the old city-art path (tools/landmarks/landmarks.py EFFECTS, 2026-11-22).
VIS_EFFECTS = [
    # (name, rotation x, scale, particle effect or None, model effect or None)
    # v5: the Eye is 2.56x v3's (EX 3.2 vs 1.25), so its fires are 2.5x; the beam reaches the land from z 110 at
    # 38 degrees (~180 units: the stock beam is ~6.2 units per scale unit); braziers on the tower flanges.
    ('ART_DEF_VEFFECT_MEC_EYE_FIRE', 90.0, 1.0, 'ART_DEF_PEFFECT_GREAT_LIGHTHOUSE_FIRE', None),
    ('ART_DEF_VEFFECT_MEC_EYE_BLAZE', 90.0, 2.5, 'ART_DEF_PEFFECT_GREAT_LIGHTHOUSE_FIRE', None),
    ('ART_DEF_VEFFECT_MEC_TOWER_FIRE', 90.0, 0.6, 'ART_DEF_PEFFECT_GREAT_LIGHTHOUSE_FIRE', None),
    ('ART_DEF_VEFFECT_MEC_EYE_BEAM', 0.0, 29.0, None, 'ART_DEF_MEFFECT_MEC_EYE_BEAM'),
    # (Moria v4's ithildin glow ART_DEF_VEFFECT_MEC_DOOR_GLOW left with Moria v4: the Balrog replaced it 2026-11-26)
    # Erebor: the Front Gate's gold light (file units, Scale 1.0) and its braziers (a guess, about half the tower's
    # braziers of Barad-dur in file units; tune after the in-game test)
    ('ART_DEF_VEFFECT_MEC_GATE_GLOW', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_GATE_GLOW'),
    ('ART_DEF_VEFFECT_MEC_BRAZIER', 90.0, 0.35, 'ART_DEF_PEFFECT_GREAT_LIGHTHOUSE_FIRE', None),
    # Orthanc: the white light of Saruman's staff (file units, Scale 1.0)
    ('ART_DEF_VEFFECT_MEC_STAFF_GLOW', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_STAFF_GLOW'),
    ('ART_DEF_VEFFECT_MEC_PAL_FIRE', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_PAL_FIRE'),       # the palantir's fire
    # Bag End: the warm light of its windows (file units, Scale 1.0); chimney smoke = the stock idle smoke of the Dromon
    # (BNW particle), its size a guess (tune after the in-game test)
    ('ART_DEF_VEFFECT_MEC_WINDOW_GLOW', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_WINDOW_GLOW'),
    ('ART_DEF_VEFFECT_MEC_CHIMNEY_SMOKE', 90.0, 2.4, 'ART_DEF_PEFFECT_DROMON_IDLE_SMOKE', None),
    # Bag End: candlelight flickering in its windows (puffs.py cards: width = light), file units
    ('ART_DEF_VEFFECT_MEC_WINDOW_FLICKER', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_WINDOW_FLICKER'),
    ('ART_DEF_VEFFECT_MEC_BILBO_SMOKE', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_BILBO_SMOKE'),   # Bilbo's pipe
    # Smaug's snore: one fume of smoke out of his snout as he breathes out (puffs.py cards, file units, Scale 1.0)
    ('ART_DEF_VEFFECT_MEC_SMAUG_FUME', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_SMAUG_FUME'),
    ('ART_DEF_VEFFECT_MEC_DEN_BLAZE', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_DEN_BLAZE'),     # Denethor's flames
    ('ART_DEF_VEFFECT_MEC_DEN_FIRE', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_DEN_FIRE'),
    ('ART_DEF_VEFFECT_MEC_DEN_HEAD', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_DEN_HEAD'),
    ('ART_DEF_VEFFECT_MEC_DEN_LIMB', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_DEN_LIMB'),
    ('ART_DEF_VEFFECT_MEC_DEN_SHIN', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_DEN_SHIN'),
    ('ART_DEF_VEFFECT_MEC_DEN_FALL', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_DEN_FALL'),      # Denethor himself (v5)
    # the Balrog: the glow of the eyes and maw and the animated flame tongues are model effects in file units (Scale
    # 1.0); the stock Great Lighthouse fire on the head (blaze), arms and the rift, sized after the Eye's (blaze 2.5
    # at improvement Scale 0.5 round a ~21-unit Eye; the Balrog's head is ~30 units, at Scale 0.25). Tune in game.
    ('ART_DEF_VEFFECT_MEC_BALROG_GLOW', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_BALROG_GLOW'),
    ('ART_DEF_VEFFECT_MEC_BALROG_CROWN', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_BALROG_CROWN'),
    ('ART_DEF_VEFFECT_MEC_BALROG_MANE', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_BALROG_MANE'),
    ('ART_DEF_VEFFECT_MEC_BALROG_ARML', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_BALROG_ARML'),
    ('ART_DEF_VEFFECT_MEC_BALROG_ARMR', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_BALROG_ARMR'),
    ('ART_DEF_VEFFECT_MEC_BALROG_HEAD', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_BALROG_HEAD'),
    ('ART_DEF_VEFFECT_MEC_BALROG_BODY', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_BALROG_BODY'),
    ('ART_DEF_VEFFECT_MEC_BALROG_FOREL', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_BALROG_FOREL'),
    ('ART_DEF_VEFFECT_MEC_BALROG_FORER', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_BALROG_FORER'),
    ('ART_DEF_VEFFECT_MEC_BALROG_HORNL', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_BALROG_HORNL'),
    ('ART_DEF_VEFFECT_MEC_BALROG_HORNR', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_BALROG_HORNR'),
    # (v4: the stock lighthouse fires BALROG_BLAZE / FIRE / PIT were removed: they flickered wildly when zoomed in)
    # Carn Dum: model effects in file units (Scale 1.0)
    ('ART_DEF_VEFFECT_MEC_CARN_GLOW', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_CARN_GLOW'),
    ('ART_DEF_VEFFECT_MEC_CARN_FIRE', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_CARN_FIRE'),
    ('ART_DEF_VEFFECT_MEC_CARN_CROWN', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_CARN_CROWN'),
    ('ART_DEF_VEFFECT_MEC_CARN_CLOUD', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_CARN_CLOUD'),
    ('ART_DEF_VEFFECT_MEC_CARN_HALO', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_CARN_HALO'),
    ('ART_DEF_VEFFECT_MEC_CARN_FOG', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_CARN_FOG'),
    # Rivendell: model effects in file units (Scale 1.0)
    ('ART_DEF_VEFFECT_MEC_RIV_GLOW', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_RIV_GLOW'),
    ('ART_DEF_VEFFECT_MEC_RIV_LAMPS', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_RIV_LAMPS'),
    ('ART_DEF_VEFFECT_MEC_RIV_FALLS', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_RIV_FALLS'),
    ('ART_DEF_VEFFECT_MEC_RIV_RIVER', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_RIV_RIVER'),
    ('ART_DEF_VEFFECT_MEC_RIV_SPRAY', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_RIV_SPRAY'),
    ('ART_DEF_VEFFECT_MEC_RIV_MIST', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_RIV_MIST'),
    # Minas Morgul: all model effects in file units (Scale 1.0)
    ('ART_DEF_VEFFECT_MEC_MORGUL_GLOW', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_MORGUL_GLOW'),
    ('ART_DEF_VEFFECT_MEC_MORGUL_BEAM', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_MORGUL_BEAM'),
    ('ART_DEF_VEFFECT_MEC_MORGUL_CROWN', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_MORGUL_CROWN'),
    ('ART_DEF_VEFFECT_MEC_MORGUL_GATE', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_MORGUL_GATE'),
    ('ART_DEF_VEFFECT_MEC_MORGUL_BEACONS', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_MORGUL_BEACONS'),
    ('ART_DEF_VEFFECT_MEC_MORGUL_MIST', 0.0, 1.0, None, 'ART_DEF_MEFFECT_MEC_MORGUL_MIST'),
]
# fScrollTime = a model effect's LOOP LENGTH: the game restarts the effect every fScrollTime seconds (the stock XCOM
# trooper effects use their animations' lengths, 2.56-3.26 s). Ours were all 1.0 (copied from the beam), so the
# Balrog's fire restarted every second: the scroll and its fade jumped back each second = the once-a-second surge in
# the user's video (screenshots/flame2.mp4), and earlier the 6-12 s flame animations were cut off every second (the
# "crazy" flicker). A row's optional 3rd item is the loop length; the fire gets a long one (it never visibly restarts).
BALROG_FIRE_LOOP = 600.0
SMAUG_LOOP = 10.0          # = smaug.LOOP (the breathing)
VIS_MODELS = [('ART_DEF_MEFFECT_MEC_EYE_BEAM', 'MEC_EyeBeam.fxsxml'),      # file in vendor/landmarks/BaradDur5
              ('ART_DEF_MEFFECT_MEC_GATE_GLOW', 'MEC_EreborGlow.fxsxml'),  # file in vendor/landmarks/Erebor
              ('ART_DEF_MEFFECT_MEC_STAFF_GLOW', 'MEC_OrthancGlow.fxsxml'),  # file in vendor/landmarks/Orthanc
              ('ART_DEF_MEFFECT_MEC_PAL_FIRE', 'MEC_PalFire.fxsxml', BALROG_FIRE_LOOP),  # Orthanc v2's palantir
              ('ART_DEF_MEFFECT_MEC_WINDOW_GLOW', 'MEC_BagEndGlow.fxsxml'),  # file in vendor/landmarks/BagEnd
              # the candles' 24 s flicker: fScrollTime = its loop (it restarted every second with the default 1.0)
              ('ART_DEF_MEFFECT_MEC_WINDOW_FLICKER', 'MEC_BagEndFlicker.fxsxml', 24.0),
              # Bilbo's pipe smoke scrolls in the shader: a long loop, it never visibly restarts
              ('ART_DEF_MEFFECT_MEC_BILBO_SMOKE', 'MEC_BilboSmoke.fxsxml', BALROG_FIRE_LOOP),
              ('ART_DEF_MEFFECT_MEC_BALROG_GLOW', 'MEC_BalrogGlow.fxsxml'),        # files in vendor/landmarks/Balrog
              ('ART_DEF_MEFFECT_MEC_BALROG_CROWN', 'MEC_BalrogCrown.fxsxml', BALROG_FIRE_LOOP),
              ('ART_DEF_MEFFECT_MEC_BALROG_MANE', 'MEC_BalrogMane.fxsxml', BALROG_FIRE_LOOP),
              ('ART_DEF_MEFFECT_MEC_BALROG_ARML', 'MEC_BalrogArmL.fxsxml', BALROG_FIRE_LOOP),
              ('ART_DEF_MEFFECT_MEC_BALROG_ARMR', 'MEC_BalrogArmR.fxsxml', BALROG_FIRE_LOOP),
              ('ART_DEF_MEFFECT_MEC_BALROG_HEAD', 'MEC_BalrogHead.fxsxml', BALROG_FIRE_LOOP),
              ('ART_DEF_MEFFECT_MEC_BALROG_BODY', 'MEC_BalrogBody.fxsxml', BALROG_FIRE_LOOP),
              ('ART_DEF_MEFFECT_MEC_BALROG_HORNL', 'MEC_BalrogHornL.fxsxml', BALROG_FIRE_LOOP),
              ('ART_DEF_MEFFECT_MEC_BALROG_HORNR', 'MEC_BalrogHornR.fxsxml', BALROG_FIRE_LOOP),
              ('ART_DEF_MEFFECT_MEC_BALROG_FOREL', 'MEC_BalrogForeL.fxsxml', BALROG_FIRE_LOOP),
              ('ART_DEF_MEFFECT_MEC_BALROG_FORER', 'MEC_BalrogForeR.fxsxml', BALROG_FIRE_LOOP),
              # Minas Morgul (files in vendor/landmarks/MinasMorgul): the glow and the pillar are still; the fires and
              # the vapour scroll in the shader and get the long loop (never a visible restart)
              ('ART_DEF_MEFFECT_MEC_MORGUL_GLOW', 'MEC_MorgulGlow.fxsxml'),
              ('ART_DEF_MEFFECT_MEC_MORGUL_BEAM', 'MEC_MorgulBeam.fxsxml'),
              ('ART_DEF_MEFFECT_MEC_MORGUL_CROWN', 'MEC_MorgulCrown.fxsxml', BALROG_FIRE_LOOP),
              ('ART_DEF_MEFFECT_MEC_MORGUL_GATE', 'MEC_MorgulGate.fxsxml', BALROG_FIRE_LOOP),
              ('ART_DEF_MEFFECT_MEC_MORGUL_BEACONS', 'MEC_MorgulBeacons.fxsxml', BALROG_FIRE_LOOP),
              ('ART_DEF_MEFFECT_MEC_MORGUL_MIST', 'MEC_MorgulMist.fxsxml', BALROG_FIRE_LOOP),
              # Carn Dum (files in vendor/landmarks/CarnDum)
              ('ART_DEF_MEFFECT_MEC_CARN_GLOW', 'MEC_CarnDumGlow.fxsxml'),
              ('ART_DEF_MEFFECT_MEC_CARN_HALO', 'MEC_CarnDumHalo.fxsxml'),
              ('ART_DEF_MEFFECT_MEC_CARN_FIRE', 'MEC_CarnDumFire.fxsxml', BALROG_FIRE_LOOP),
              ('ART_DEF_MEFFECT_MEC_CARN_CROWN', 'MEC_CarnDumCrown.fxsxml', BALROG_FIRE_LOOP),
              ('ART_DEF_MEFFECT_MEC_CARN_CLOUD', 'MEC_CarnDumCloud.fxsxml', BALROG_FIRE_LOOP),
              ('ART_DEF_MEFFECT_MEC_CARN_FOG', 'MEC_CarnDumFog.fxsxml', BALROG_FIRE_LOOP),
              # Rivendell (files in vendor/landmarks/Rivendell): the glows are still; the water, spray and mist scroll
              # in the shader and get the long loop (never a visible restart)
              ('ART_DEF_MEFFECT_MEC_RIV_GLOW', 'MEC_RivGlow.fxsxml'),
              ('ART_DEF_MEFFECT_MEC_RIV_LAMPS', 'MEC_RivLamps.fxsxml'),
              ('ART_DEF_MEFFECT_MEC_RIV_FALLS', 'MEC_RivFalls.fxsxml', BALROG_FIRE_LOOP),
              ('ART_DEF_MEFFECT_MEC_RIV_RIVER', 'MEC_RivRiver.fxsxml', BALROG_FIRE_LOOP),
              ('ART_DEF_MEFFECT_MEC_RIV_SPRAY', 'MEC_RivSpray.fxsxml', BALROG_FIRE_LOOP),
              ('ART_DEF_MEFFECT_MEC_RIV_MIST', 'MEC_RivMist.fxsxml', BALROG_FIRE_LOOP),
              # Smaug's snore: fired at each breath out for 9.9 s; fScrollTime 10 = longer than that (it never
              # restarts itself: each breath's trigger starts it afresh; v11 proved this in step in game)
              ('ART_DEF_MEFFECT_MEC_SMAUG_FUME', 'MEC_SmaugFume.fxsxml', SMAUG_LOOP),
              ('ART_DEF_MEFFECT_MEC_DEN_BLAZE', 'MEC_DenethorBlaze.fxsxml', BALROG_FIRE_LOOP),
              ('ART_DEF_MEFFECT_MEC_DEN_FIRE', 'MEC_DenethorFire.fxsxml', BALROG_FIRE_LOOP),
              ('ART_DEF_MEFFECT_MEC_DEN_HEAD', 'MEC_DenethorHead.fxsxml', BALROG_FIRE_LOOP),
              ('ART_DEF_MEFFECT_MEC_DEN_LIMB', 'MEC_DenethorLimb.fxsxml', BALROG_FIRE_LOOP),
              ('ART_DEF_MEFFECT_MEC_DEN_SHIN', 'MEC_DenethorShin.fxsxml', BALROG_FIRE_LOOP),
              # v5: his run + fall, once: the effect's loop is an hour (he lies hidden after 7.7 s)
              ('ART_DEF_MEFFECT_MEC_DEN_FALL', 'MEC_DenethorFall.fxsxml', 3600.0)]

# ----- test switches (all off in a release) -------------------------------------------------------------------
# A key of IMPROVEMENTS: EVERY city and city-state gets that landmark, ignoring the names (render tests).
ALL_CITIES = None
# Keys of IMPROVEMENTS: every city WITHOUT a landmark of its own gets one of them, picked by its map position
# ((5 x + 3 y) mod count, see MEC_LandmarkImprovements.lua; logged per city). [] = off.
TEST_LADDER = []
# Control plots next to the anchor capital: (letter, key). Test 1 used A Barad-dur / B Elven Battle Tower /
# C stock citadel art (all drew); those rows were removed after the test.
CONTROLS = []
ANCHOR_CIV = 'CIVILIZATION_MEC_MORDOR'      # fallback: the first human player's capital
# v5 test switch: founding a city with a fall variant (Minas Tirith) also plays the fall (a capture-free test).
FALL_ON_FOUND = False
# v5 capture test: when an AI founds a city with a fall variant (Gondor: Minas Tirith), the first human player meets
# and declares war on it and gets an army round the city: Musketmen on every free tile next to it, Artillery on every
# free tile two away (MEC_LandmarkImprovements.lua). Off in a release.
CAPTURE_TEST = False
WARD = 'BUILDING_MEC_FALL_WARD'
WARD_CLASS = 'BUILDINGCLASS_MEC_FALL_WARD'
WARD_HP = 10000
# Fog of war off for human teams.
REVEAL_MAP = True                           # True for render tests; False for a release


def improvement(row):
    return 'IMPROVEMENT_MEC_LM_' + row['key']


def art_tag(row):
    return 'ART_DEF_IMPROVEMENT_MEC_LM_' + row['key']


def own_fxsxml(row):
    return 'MEC_LMI_%s.fxsxml' % row['key'].title().replace('_', '')


def src_dir(row):
    return os.path.join(VENDOR, row['dir'])


def fxsxml_text(row):
    """Like the stock improvement files: mesh + textures; an animated model gets its idle animation and the stock
    LandmarkDecisionTree (Oil_Rig.fxsxml); effects are TimedTriggers on bones (the stock gold mine)."""
    L = ['<Asset>', '  <Mesh file="%s" source="Max" />' % row['gr2']]
    if row.get('animation'):
        L.append('  <Animation file="%s" name="%s" ec="1000" source="Max" layer="None" />' % row['animation'])
    L += ['  <Texture file="%s" source="Max" />' % t for t in row['textures']]
    if row.get('bones'):
        L += ['  <BoneUsage>'] + ['    <Bone name="%s" />' % b for b in row['bones']] + ['  </BoneUsage>']
    if row.get('trigger'):
        L.append('  <TimedTrigger file="%s" source="Tool" model="%s" state="0,1,2,3" />' % row['trigger'])
    if row.get('animation'):
        L.append('  <DecisionTree file="LandmarkDecisionTree.ddtxml" source="Tool" />')
    L.append('</Asset>')
    return '\n'.join(L) + '\n'


def _x(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def gamedata():
    L = ['<?xml version="1.0" encoding="utf-8"?>',
         '<!-- Middle-earth landmark improvements: purely visual, placed only by MEC_LandmarkImprovements.lua '
         '(no Build row, no yields) -->',
         '<GameData>', '\t<ArtDefine_LandmarkTypes>']
    for r in IMPROVEMENTS:
        L.append('\t\t<Row><Type>%s</Type><LandmarkType>Improvement</LandmarkType><FriendlyName>%s</FriendlyName></Row>'
                 % (art_tag(r), _x(r['title'])))
    L += ['\t</ArtDefine_LandmarkTypes>', '\t<ArtDefine_Landmarks>']
    for r in IMPROVEMENTS:
        for state in ('Constructed', 'Pillaged'):
            L.append('\t\t<Row><Era>Any</Era><State>%s</State><Scale>%s</Scale><ImprovementType>%s</ImprovementType>'
                     '<LayoutHandler>%s</LayoutHandler><ResourceType>ART_DEF_RESOURCE_ALL</ResourceType>'
                     '<Model>%s</Model><TerrainContour>1</TerrainContour></Row>'
                     % (state, r['scale'], art_tag(r), r.get('layout', 'SNAPSHOT'), own_fxsxml(r)))
    L += ['\t</ArtDefine_Landmarks>', '\t<ArtDefine_StrategicView>']
    for r in IMPROVEMENTS:
        L.append('\t\t<Row><StrategicViewType>%s</StrategicViewType><TileType>Improvement</TileType>'
                 '<Asset>SV_Citadel.dds</Asset></Row>' % art_tag(r))
    L += ['\t</ArtDefine_StrategicView>', '\t<Improvements>']
    for r in IMPROVEMENTS:
        t = improvement(r)
        L.append('\t\t<Row>')
        for k, v in (('Type', t), ('Description', 'TXT_KEY_' + t), ('Civilopedia', 'TXT_KEY_' + t + '_HELP'),
                     ('Help', 'TXT_KEY_' + t + '_HELP'), ('ArtDefineTag', art_tag(r)),
                     ('Permanent', 'true'), ('PillageGold', 0),
                     ('PortraitIndex', 35), ('IconAtlas', 'TERRAIN_ATLAS')):     # the citadel icon
            L.append('\t\t\t<%s>%s</%s>' % (k, _x(str(v)), k))
        L.append('\t\t</Row>')
    L += ['\t</Improvements>']
    if any(r.get('fall_of') for r in IMPROVEMENTS):
        # v5 (2026-11-30): the WARD that keeps a captured city with a fall from being taken again while the fall plays
        # (multiplayer): +WARD_HP hit points, from the capture (synced script) until the capturer's client SELLS it
        # when the Annex/Puppet popup appears (Network.SendSellBuilding: a synchronised command), else until the
        # capturer's next turn. Never built (the script's CityCanConstruct says no); GoldMaintenance 1 = sellable.
        L += ['\t<BuildingClasses>', '\t\t<Row>', '\t\t\t<Type>%s</Type>' % WARD_CLASS,
              '\t\t\t<DefaultBuilding>%s</DefaultBuilding>' % WARD, '\t\t\t<Description>TXT_KEY_%s</Description>' % WARD,
              '\t\t\t<NoLimit>true</NoLimit>', '\t\t</Row>', '\t</BuildingClasses>', '\t<Buildings>', '\t\t<Row>']
        for k, v in (('Type', WARD), ('BuildingClass', WARD_CLASS), ('Cost', 1), ('GoldMaintenance', 1),
                     ('HurryCostModifier', -1), ('ExtraCityHitPoints', WARD_HP), ('NeverCapture', 'true'),
                     ('NukeImmune', 'true'), ('ConquestProb', 0), ('Description', 'TXT_KEY_' + WARD),
                     ('Help', 'TXT_KEY_' + WARD + '_HELP'), ('Civilopedia', 'TXT_KEY_' + WARD + '_HELP'),
                     ('PortraitIndex', 19), ('IconAtlas', 'BW_ATLAS_1')):     # no art: a dummy (palace icon)
            L.append('\t\t\t<%s>%s</%s>' % (k, _x(str(v)), k))
        L += ['\t\t</Row>', '\t</Buildings>']
    L.append('</GameData>')
    return '\n'.join(L) + '\n'


def text():
    L = ['<?xml version="1.0" encoding="utf-8"?>', '<GameData>', '\t<Language_en_US>']
    for r in IMPROVEMENTS:
        t = improvement(r)
        L.append('\t\t<Row Tag="TXT_KEY_%s"><Text>%s (landmark)</Text></Row>' % (t, _x(r['title'])))
        L.append('\t\t<Row Tag="TXT_KEY_%s_HELP"><Text>The landmark of %s. Purely visual: no effect on the game.'
                 '</Text></Row>' % (t, _x(r['title'])))
    if any(r.get('fall_of') for r in IMPROVEMENTS):
        L.append('\t\t<Row Tag="TXT_KEY_%s"><Text>The Fall of the Steward</Text></Row>' % WARD)
        L.append('\t\t<Row Tag="TXT_KEY_%s_HELP"><Text>While the city\'s fall is told, it cannot be taken again.'
                 '</Text></Row>' % WARD)
    L += ['\t</Language_en_US>', '</GameData>']
    return '\n'.join(L) + '\n'


def vis_effects():
    L = ['<?xml version="1.0" encoding="utf-8"?>',
         '<VisEffectArtInfos xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
         'xsi:noNamespaceSchemaLocation="Civ5ArtDefines_VisEffects.xsd">']
    for name, rotx, scale, particle, model in VIS_EFFECTS:
        L += ['\t<VisEffectArtInfo>', '\t\t<Name>%s</Name>' % name, '\t\t<Transform>',
              '\t\t\t<Translation x="0.0" y="0.0" z="0.0"/>', '\t\t\t<Rotation x="%.1f" y="0.0" z="0.0"/>' % rotx,
              '\t\t\t<Scale>%s</Scale>' % scale, '\t\t</Transform>',
              '\t\t<fBaseDuration>0.01</fBaseDuration>', '\t\t<fBaseDurationScale>1.0</fBaseDurationScale>']
        if particle:
            L += ['\t\t<ParticleEffects>', '\t\t\t<ParticleEffect>', '\t\t\t\t<Name>%s</Name>' % particle,
                  '\t\t\t</ParticleEffect>', '\t\t</ParticleEffects>']
        if model:
            L += ['\t\t<ModelEffects>', '\t\t\t<ModelEffect>', '\t\t\t\t<Name>%s</Name>' % model,
                  '\t\t\t</ModelEffect>', '\t\t</ModelEffects>']
        L.append('\t</VisEffectArtInfo>')
    L.append('</VisEffectArtInfos>')
    return '\n'.join(L) + '\n'


def vis_effect_models():
    L = ['<?xml version="1.0" encoding="utf-8"?>',
         '<VisEffectModelArtInfos xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
         'xmlns:xsd="http://www.w3.org/2001/XMLSchema">']
    for row in VIS_MODELS:
        name, fx = row[:2]
        loop = row[2] if len(row) > 2 else 1.0
        L += ['\t<VisEffectModelArtInfo>', '\t\t<Name>%s</Name>' % name, '\t\t<File>%s</File>' % fx,
              '\t\t<fScale>1.0</fScale>', '\t\t<fScrollTime>%s</fScrollTime>' % loop, '\t</VisEffectModelArtInfo>']
    L.append('</VisEffectModelArtInfos>')
    return '\n'.join(L) + '\n'


def lua_table():
    """Replaces the -- @@LANDMARK_TABLE@@ line of MEC_LandmarkImprovements.lua."""
    def s(v):
        return '"%s"' % v if v is not None else 'false'

    def q(v):   # Lua string literal (UTF-8 kept)
        return '"%s"' % v.replace('\\', '\\\\').replace('"', '\\"')
    defs = ', '.join('{ Improvement = %s, Keys = { %s }, Aliases = { %s }, Civ = %s, Minor = %s }' % (
        q(improvement(r)), ', '.join(q(k) for k in r['name_keys']), ', '.join(q(a) for a in r['aliases']),
        q(r['civ']) if r.get('civ') else 'false', q(r['minor']) if r.get('minor') else 'false')
        for r in IMPROVEMENTS)
    all_cities = next((improvement(r) for r in IMPROVEMENTS if r['key'] == ALL_CITIES), None)
    return ('g_LandmarkDefs = { %s }\n' % defs
            + 'g_AllCities = %s\n' % s(all_cities)
            + 'g_Ladder = { %s }\n' % ', '.join('"IMPROVEMENT_MEC_LM_%s"' % k for k in TEST_LADDER)
            + 'g_Controls = { %s }\n' % ', '.join('{ "%s", "IMPROVEMENT_MEC_LM_%s" }' % (c, k) for c, k in CONTROLS)
            + 'g_FallOf = { %s }\n' % ', '.join('["%s"] = "%s"' % ('IMPROVEMENT_MEC_LM_' + r['fall_of'], improvement(r))
                                                for r in IMPROVEMENTS if r.get('fall_of'))
            + 'g_FallOnFound = %s\n' % ('true' if FALL_ON_FOUND else 'false')
            + 'g_FallWard = "%s"\n' % WARD
            + 'g_CaptureTest = %s\n' % ('true' if CAPTURE_TEST else 'false')
            + 'g_AnchorCiv = %s\n' % s(ANCHOR_CIV)
            + 'g_RevealMap = %s' % ('true' if REVEAL_MAP else 'false'))
