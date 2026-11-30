"""Build the Middle-earth pack as a custom DLC (Assets/DLC/MiddleEarth) that works in multiplayer WITHOUT MPPatch.

Input : dist/Middle Earth MP (v 1)   (the merged mod, built by build.py)
        vendor/civ5/vanilla_bnw.db        (the game's own database, BNW + all DLC, no mods)
        vendor/civ5/InGame_BNW.lua        (Assets/DLC/Expansion2/UI/InGame/InGame.lua)
Output: dist/DLC/MiddleEarth/ (+ zip)

How the mod parts are translated (DLC packages only accept XML data, no SQL, no InGameUIAddin):
  * database: the final modded DB is computed (mod XML + SQL replayed on the vanilla DB), diffed against
    vanilla, and written as plain XML (<Table>, <Delete>, <Update>, <Row>). Verified by replaying it.
  * text: Language_* tables are moved into <TextData> files.
  * audio: Audio_* rows are converted to the native AudioDefines / Audio2DScripts / Audio3DScripts format.
  * art & sounds: copied as loose files (as the original mods imported them into the VFS).
  * map scripts: self-contained files in Maps/ (<MapDirectory>).
  * in-game Lua: InGame.lua is overridden through a UISkin (like EUI / MP mod packs) to load the scripts.
  * loading screen: LoadScreen.lua is overridden in the front-end skin so chosen Dawn of Man pictures fill the screen.
"""
import os, re, sys, glob, shutil, sqlite3, hashlib, zipfile, collections, uuid
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dbreplay
sys.path.insert(0, os.path.join(HERE, 'landmarks'))
import landmarks

ROOT = os.path.normpath(os.path.join(HERE, '..'))
MOD = os.path.join(ROOT, 'dist', 'Middle Earth MP (v 1)')
MODINFO = os.path.join(MOD, 'Middle Earth MP (v 1).modinfo')
VANILLA = os.path.join(ROOT, 'vendor', 'civ5', 'vanilla_bnw.db')
INGAME_BNW = os.path.join(ROOT, 'vendor', 'civ5', 'InGame_BNW.lua')
LOADSCREEN_STOCK = os.path.join(ROOT, 'vendor', 'civ5', 'LoadScreen.lua')   # Assets/UI/FrontEnd/LoadScreen.lua
SRC = os.path.join(ROOT, 'src')
OUT = os.path.join(ROOT, 'dist', 'DLC', 'MiddleEarth')
TMP = os.path.join(ROOT, 'build', 'tmp')
DLC_GUID = '{3c9a6f2e-5b1d-4e7a-8f4c-2d6b9e1a7c53}'
MAP_KEYS = ['TaHugeRndWw', 'TaLrgRndNww', 'TaHugeRndNww', 'TaLrgRndWw', 'TaStdRndWw', 'TaStdRndNww']
DATA_EXT = ('.xml', '.sql', '.lua', '.modinfo', '.pdf', '.civ5map')
SKIP_TABLES_PREFIX = ('Language_', 'Audio_')
# LEGACY city-art landmarks (dummy buildings, git history up to 4f8d08e) were ON by default: the enabled rows of tools/landmarks/landmarks.py
# (2026-11-24: Moria only, our compact Blender model from build/landmarks/out), added one turn after founding.
# --no-landmarks: every city uses stock art (--landmarks is accepted and changes nothing).
# --landmark-tests: add the diagnostic variants ("Barad Test 1..3", animated landmarks only).
# --landmark-stock-art shows the stock Polynesian palace instead (diagnostic).
LANDMARKS_ON = '--no-landmarks' not in sys.argv
# Landmarks (docs/LANDMARKS.md) are tile IMPROVEMENTS placed by
# MEC_LandmarkImprovements.lua (tools/landmarks/improvements.py). The old city-art path (dummy buildings +
# WonderDefines, tools/landmarks/landmarks.py) is kept behind --landmark-buildings.
LANDMARK_BUILDINGS = LANDMARKS_ON and '--landmark-buildings' in sys.argv
LANDMARK_IMPROVEMENTS = LANDMARKS_ON and not LANDMARK_BUILDINGS
import improvements


def q(v):
    return escape(str(v), {'"': '&quot;'})


def colinfo(db, t):
    return [(c[1], (c[2] or '').lower(), c[4], c[5]) for c in db.execute('pragma table_info("%s")' % t)]


def fmt(v, typ):
    if isinstance(v, float):
        return repr(v)
    if typ == 'boolean' and isinstance(v, int) and v in (0, 1):
        return 'true' if v else 'false'
    return str(v)


# --------------------------------------------------------------------------- database diff
def build_db_xml(van, fin, outdir):
    files = []
    tables_f = [r[0] for r in fin.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%' order by name")]
    tables_v = set(r[0] for r in van.execute("select name from sqlite_master where type='table'"))

    # 1) new tables
    newdefs = []
    for t in tables_f:
        if t in tables_v or t.startswith(SKIP_TABLES_PREFIX):
            continue
        cols = []
        for name, typ, dflt, pk in colinfo(fin, t):
            a = 'name="%s" type="%s"' % (name, typ or 'text')
            if pk:
                a += ' primarykey="true"'
                if typ == 'integer':
                    a += ' autoincrement="true"'
            if dflt is not None:
                d = dflt.strip("'")
                a += ' default="%s"' % q(d)
            cols.append('\t\t<Column %s/>' % a)
        newdefs.append('\t<Table name="%s">\n%s\n\t</Table>' % (t, '\n'.join(cols)))
    if newdefs:
        p = os.path.join(outdir, 'MEDLC_000_Tables.xml')
        open(p, 'w', encoding='utf-8').write('<?xml version="1.0" encoding="utf-8"?>\n<GameData>\n%s\n</GameData>\n' % '\n'.join(newdefs))
        files.append(p)

    # 2) per table changes
    n = 0
    for t in tables_f:
        if t.startswith(SKIP_TABLES_PREFIX):
            continue
        cinf = colinfo(fin, t)
        types = {c[0]: c[1] for c in cinf}
        cols = [c[0] for c in cinf]
        vcols = [c[0] for c in colinfo(van, t)] if t in tables_v else []
        common = [c for c in cols if c in vcols] if vcols else cols
        out_cols = common  # columns added by ALTER TABLE are dropped (verified unused/default)
        frows = [dict(zip(cols, r)) for r in fin.execute('select * from "%s"' % t)]
        vrows = [dict(zip(vcols, r)) for r in van.execute('select * from "%s"' % t)] if vcols else []
        ops = []
        key = 'Type' if 'Type' in out_cols and len(set(r['Type'] for r in frows)) == len(frows) and \
              len(set(r['Type'] for r in vrows)) == len(vrows) else None
        noid = [c for c in out_cols if c != 'ID']

        def rowxml(r):
            body = ''.join('<%s>%s</%s>' % (c, q(fmt(r[c], types[c])), c) for c in noid if r.get(c) is not None)
            return '\t\t<Row>%s</Row>' % body

        if key:
            vmap = {r[key]: r for r in vrows}
            fmap = {r[key]: r for r in frows}
            for k in vmap:
                if k not in fmap:
                    ops.append('\t\t<Delete %s="%s"/>' % (key, q(k)))
            for r in frows:
                k = r[key]
                if k in vmap:
                    v = vmap[k]
                    ch = [c for c in noid if c in vcols and r.get(c) != v.get(c)]
                    if ch:
                        if any(r.get(c) is None for c in ch):
                            ops.append('\t\t<Delete %s="%s"/>' % (key, q(k)))
                            ops.append(rowxml(r))
                        else:
                            sets = ' '.join('%s="%s"' % (c, q(fmt(r[c], types[c]))) for c in ch)
                            ops.append('\t\t<Update><Where %s="%s"/><Set %s/></Update>' % (key, q(k), sets))
                else:
                    ops.append(rowxml(r))
        else:
            # multiset diff on the non-ID columns
            sig = lambda r: tuple(r.get(c) for c in noid)
            vc = collections.Counter(sig(r) for r in vrows)
            fc = collections.Counter(sig(r) for r in frows)
            removed = [s for s in vc if fc[s] < vc[s]]
            deleted_sigs = set()
            for s in removed:
                where = ' '.join('%s="%s"' % (c, q(fmt(v, types[c]))) for c, v in zip(noid, s) if v is not None)
                if not where:
                    continue
                ops.append('\t\t<Delete %s/>' % where)
                # a Delete matches every row agreeing on the non-null columns: track collateral removals
                for s2 in vc:
                    if all(v is None or v == v2 for v, v2 in zip(s, s2)):
                        deleted_sigs.add(s2)
            cur = collections.Counter({s: c for s, c in vc.items() if s not in deleted_sigs})
            for r in frows:
                s = sig(r)
                if cur[s] > 0:
                    cur[s] -= 1
                else:
                    ops.append(rowxml(r))
        if ops:
            n += 1
            p = os.path.join(outdir, 'MEDLC_%03d_%s.xml' % (n, t))
            open(p, 'w', encoding='utf-8').write('<?xml version="1.0" encoding="utf-8"?>\n<GameData>\n\t<%s>\n%s\n\t</%s>\n</GameData>\n' % (t, '\n'.join(ops), t))
            files.append(p)
    return files


def verify_db(files, fin):
    test = os.path.join(TMP, 'dlc_replay.db')
    shutil.copy(VANILLA, test)
    db = sqlite3.connect(test)
    errs = []
    for f in files:
        dbreplay.load_xml(db, f, errs)
    db.commit()
    bad = 0
    for (t,) in fin.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'"):
        if t.startswith(SKIP_TABLES_PREFIX):
            continue
        cols = [c for c in [c[1] for c in fin.execute('pragma table_info("%s")' % t)]
                if c != 'ID' and c in [x[1] for x in db.execute('pragma table_info("%s")' % t)]]
        sel = 'select %s from "%s"' % (','.join('"%s"' % c for c in cols), t)
        a = collections.Counter(fin.execute(sel).fetchall())
        try:
            b = collections.Counter(db.execute(sel).fetchall())
        except Exception as e:
            print('VERIFY: missing table', t, e); bad += 1; continue
        if a != b:
            bad += 1
            print('VERIFY MISMATCH', t, 'missing', list((a - b).items())[:2], 'extra', list((b - a).items())[:2])
    return errs, bad


# --------------------------------------------------------------------------- text
def build_text(outdir, actions):
    files = []
    for i, rel in enumerate(actions):
        if not rel.lower().endswith('.xml'):
            continue
        raw = open(os.path.join(MOD, rel), 'rb').read().decode('utf-8-sig', errors='replace')
        root = ET.fromstring(raw.encode('utf-8'))
        lang = [el for el in root if isinstance(el.tag, str) and el.tag.startswith('Language_')]
        if not lang:
            continue
        body = '\n'.join(ET.tostring(el, encoding='unicode') for el in lang)
        p = os.path.join(outdir, 'MEDLC_Text_%03d_%s' % (i, os.path.basename(rel)))
        open(p, 'w', encoding='utf-8').write('<?xml version="1.0" encoding="utf-8"?>\n<GameData>\n%s\n</GameData>\n' % body)
        files.append(p)
    return files


# --------------------------------------------------------------------------- audio
def build_audio(fin, outdir):
    sounds = fin.execute('select SoundID, FileName, LoadType, OnlyLoadOneVariationEachTime, DontCache from Audio_Sounds').fetchall()
    L = ['<?xml version="1.0" encoding="utf-8"?>', '<AudioDefinesFile>', '  <SoundDatas>']
    for sid, fn, lt, one, dc in sounds:
        L.append('    <SoundData>')
        L.append('      <SoundID>%s</SoundID>' % q(sid))
        L.append('      <Filename>%s</Filename>' % q(fn))
        if dc: L.append('      <bDontCache />')
        if one: L.append('      <bOnlyLoadOneVariationEachTime />')
        L.append('      <LoadType>%s</LoadType>' % ('STREAMED' if 'stream' in (lt or '').lower() else 'DYNAMIC_RES'))
        L.append('    </SoundData>')
    L += ['  </SoundDatas>', '</AudioDefinesFile>']
    open(os.path.join(outdir, 'MEDLC_AudioDefines.xml'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')

    def scripts(table, root, coll, item):
        cols = [c[1] for c in fin.execute('pragma table_info(%s)' % table)]
        L = ['<?xml version="1.0" encoding="utf-8"?>', '<%s>' % root, '  <%s>' % coll]
        for r in fin.execute('select * from %s' % table):
            d = dict(zip(cols, r))
            L.append('    <%s>' % item)
            L.append('      <ScriptID>%s</ScriptID>' % q(d['ScriptID']))
            L.append('      <SoundID>%s</SoundID>' % q(d['SoundID']))
            L.append('      <SoundType>%s</SoundType>' % q(d['SoundType']))
            L.append('      <iMaxVolume>%d</iMaxVolume>' % d['MaxVolume'])
            L.append('      <iMinVolume>%d</iMinVolume>' % d['MinVolume'])
            if d.get('IsMusic'): L.append('      <bIsMusic>True</bIsMusic>')
            if d.get('Looping'): L.append('      <bLooping>True</bLooping>')
            if d.get('PitchChangeDown'): L.append('      <iPitchChangeDown>%d</iPitchChangeDown>' % d['PitchChangeDown'])
            if d.get('PitchChangeUp'): L.append('      <iPitchChangeUp>%d</iPitchChangeUp>' % d['PitchChangeUp'])
            if d.get('Priority') not in (None, 1): L.append('      <iPriority>%d</iPriority>' % d['Priority'])
            L.append('    </%s>' % item)
        L += ['  </%s>' % coll, '</%s>' % root]
        return '\n'.join(L) + '\n'
    open(os.path.join(outdir, 'MEDLC_Audio2DScripts.xml'), 'w', encoding='utf-8').write(
        scripts('Audio_2DSounds', 'Script2DFile', 'Script2DSounds', 'Script2DSound'))
    open(os.path.join(outdir, 'MEDLC_Audio3DScripts.xml'), 'w', encoding='utf-8').write(
        scripts('Audio_3DSounds', 'Script3DFile', 'Script3DSounds', 'Script3DSound'))
    return len(sounds)


# --------------------------------------------------------------------------- lua
def strip_includes(src, names):
    for n in names:
        src = re.sub(r'^\s*include\("%s"\)\s*$' % n, '-- (inlined %s)' % n, src, flags=re.M)
    return src


def build_lua():
    lua = os.path.join(SRC, 'METSL', 'LUA')
    defs = open(os.path.join(lua, 'METSL_MapDefs.lua'), encoding='utf-8').read()
    core = strip_includes(open(os.path.join(lua, 'METSL_MapCore.lua'), encoding='utf-8').read(), ['METSL_MapDefs'])
    os.makedirs(os.path.join(OUT, 'Maps'), exist_ok=True)
    for k in MAP_KEYS:
        data = open(os.path.join(lua, 'METSL_MapData_%s.lua' % k), encoding='utf-8').read()
        body = ('-- METSL_%s : Middle-earth True Start Location map script (self-contained DLC build)\n' % k
                + defs + '\n' + data + '\n' + core + '\nMETSL_UseMap("%s")\n' % k)
        open(os.path.join(OUT, 'Maps', 'METSL_%s.lua' % k), 'w', encoding='utf-8', newline='\r\n').write(body)
    ui = os.path.join(OUT, 'UI')
    os.makedirs(ui, exist_ok=True)
    shutil.copy2(os.path.join(lua, 'METSL_MapDefs.lua'), ui)
    shutil.copy2(os.path.join(lua, 'METSL_InGame.lua'), ui)
    shutil.copy2(os.path.join(SRC, 'MEC', 'Wood Elves', 'LUA', 'Wood_Elves_Units_Promotions.lua'), ui)
    ig = open(INGAME_BNW, encoding='latin-1').read()
    anchor = 'g_uiAddins = {};'
    assert anchor in ig
    hook = (anchor + '\n-- Middle-earth DLC: in-game scripts (loaded like mod InGameUIAddins)\n'
            'table.insert(g_uiAddins, ContextPtr:LoadNewContext("METSL_InGame"));\n'
            'table.insert(g_uiAddins, ContextPtr:LoadNewContext("Wood_Elves_Units_Promotions"));\n')
    if LANDMARK_BUILDINGS:
        hook += 'table.insert(g_uiAddins, ContextPtr:LoadNewContext("MEC_Landmarks"));\n'
    if LANDMARK_IMPROVEMENTS:
        hook += 'table.insert(g_uiAddins, ContextPtr:LoadNewContext("%s"));\n' % improvements.LUA[:-4]
        hook += 'table.insert(g_uiAddins, ContextPtr:LoadNewContext("MEC_FallLeader"));\n'
    if '--redraw-button' in sys.argv:    # opt-in debug buttons (legacy empty-tile debugging)
        for ext in ('.lua', '.xml'):
            shutil.copy2(os.path.join(HERE, 'landmarks', 'MEC_RedrawCities' + ext), ui)
        hook += 'table.insert(g_uiAddins, ContextPtr:LoadNewContext("MEC_RedrawCities"));\n'
    if '--rendertest' in sys.argv:      # automated render test harness (tools/rendertest), never in normal builds
        shutil.copy2(os.path.join(HERE, 'rendertest', 'MEC_RenderTest.lua'), ui)
        hook += 'table.insert(g_uiAddins, ContextPtr:LoadNewContext("MEC_RenderTest"));\n'
    civs = [a.split('=', 1)[1] for a in sys.argv if a.startswith('--rendertest-civs=')]
    if civs:                            # test only: Play Now with exactly N major civs (front-end skin override)
        sp = open(os.path.join(os.path.dirname(INGAME_BNW), '..', 'FrontEnd', 'SinglePlayer.lua'), encoding='latin-1').read() \
            if os.path.exists(os.path.join(os.path.dirname(INGAME_BNW), '..', 'FrontEnd', 'SinglePlayer.lua')) else \
            open(os.path.expanduser("~/.local/share/Steam/steamapps/common/Sid Meier's Civilization V/Assets/UI/FrontEnd/SinglePlayer.lua"), encoding='latin-1').read()
        anchor2 = 'function StartGameClick()'
        assert anchor2 in sp
        rt = open(os.path.join(HERE, 'rendertest', 'RT_PlayNow.lua'), encoding='utf-8').read().replace('@@N@@', civs[0])
        os.makedirs(os.path.join(OUT, 'Art'), exist_ok=True)
        open(os.path.join(OUT, 'Art', 'SinglePlayer.lua'), 'w', encoding='latin-1').write(
            sp.replace(anchor2, rt + '\n' + anchor2 + '\n\tRT_SetupPlayers()', 1))
    open(os.path.join(ui, 'InGame.lua'), 'w', encoding='latin-1').write(ig.replace(anchor, hook, 1))
    build_loadscreen()
    if LANDMARK_IMPROVEMENTS:
        build_capture_popup()
        build_leader_hold()


def build_capture_popup():
    """Denethor's fall (2026-11-30): the Annex / Puppet / Raze popup waits until the fall has played. GenericPopup.lua
    includes every InGame/PopupsGeneric/*Popup.lua (base, Expansion2 and ours, in an order that changes), so we add
    MECFallHoldPopup.lua, which wraps whatever capture layout ends up there (replacing PuppetCityPopup.lua failed:
    in one session ours loaded first and the stock one won)."""
    d = os.path.join(OUT, 'UI', 'InGame', 'PopupsGeneric')
    os.makedirs(d, exist_ok=True)
    shutil.copy2(os.path.join(HERE, 'landmarks', 'MECFallHoldPopup.lua'), d)


LEADER_SCREENS = [   # (vendored stock file, its path under the pack's UI/, wrap the root's messages = forward them)
    ('LeaderHeadRoot_BNW.lua', 'InGame/LeaderHead/LeaderHeadRoot.lua', True),     # DLC/Expansion2/UI/...
    ('DiscussionDialog_BNW.lua', 'InGame/LeaderHead/DiscussionDialog.lua', False),  # DLC/Expansion2/UI/...
    ('DiploTrade_base.lua', 'InGame/LeaderHead/DiploTrade.lua', False),             # UI/... (BNW has none)
]


def build_leader_hold():
    """Denethor's fall (2026-11-30): leader messages (Aragorn's defeat) wait until the fall has played, then show
    (MEC_FallLeader context: the leader's scene picture + his words), then the Annex / Puppet popup. The stock leader
    screens get MEC_LeaderHold.lua and their AILeaderMessage handler wrapped; the context gets the leaders' pictures
    (each leader's scene XML names its FallbackImage)."""
    hold = open(os.path.join(HERE, 'landmarks', 'MEC_LeaderHold.lua'), encoding='utf-8').read()
    for src, rel, forward in LEADER_SCREENS:
        txt = open(os.path.join(ROOT, 'vendor', 'civ5', src), encoding='latin-1', newline='').read()
        nl = '\r\n' if '\r\n' in txt else '\n'
        add = 'Events.AILeaderMessage.Add( LeaderMessageHandler );'
        assert txt.count(add) == 1 and not txt.lstrip().startswith('--[['), ('stock leader screen changed', src)
        txt = txt.replace(add, 'Events.AILeaderMessage.Add( MEC_HeldLeaderMessage( LeaderMessageHandler, %s ) );'
                          % ('true' if forward else 'false'), 1)
        txt = hold.replace('\n', nl) + nl + txt
        dst = os.path.join(OUT, 'UI', *rel.split('/'))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, 'w', encoding='latin-1', newline='').write(txt)
    images = {}
    for f in glob.glob(os.path.join(ROOT, 'dist', 'Middle Earth MP (v 1)', '**', '*_scene.xml'), recursive=True):
        m = re.search(r'FallbackImage="([^"]+)"', open(f, encoding='utf-8', errors='replace').read())
        if m:
            images[os.path.basename(f).lower()] = m.group(1)
    assert images, 'no leader scene pictures found'
    lua = open(os.path.join(HERE, 'landmarks', 'MEC_FallLeader.lua'), encoding='utf-8').read()
    table = 'g_MEC_LeaderImages = { %s }' % ', '.join('["%s"] = "%s"' % kv for kv in sorted(images.items()))
    assert lua.count('-- @@LEADER_IMAGES@@') == 1
    lua = re.sub(r'^-- @@LEADER_IMAGES@@.*$', lambda m_: table, lua, count=1, flags=re.M)
    open(os.path.join(OUT, 'UI', 'MEC_FallLeader.lua'), 'w', encoding='utf-8').write(lua)
    shutil.copy2(os.path.join(HERE, 'landmarks', 'MEC_FallLeader.xml'), os.path.join(OUT, 'UI'))


def build_loadscreen():
    """Front-end override of LoadScreen.lua (Art/ is the pack's front-end <Skin> directory, like BNW's UI/Frontend):
    the Dawn of Man pictures listed in tools/splash/MEDLC_FullscreenDOM.lua fill the whole screen."""
    ls = open(LOADSCREEN_STOCK, encoding='latin-1', newline='').read()
    fit = open(os.path.join(HERE, 'splash', 'MEDLC_FullscreenDOM.lua'), encoding='utf-8').read().replace('\n', '\r\n')
    inc = 'include( "UniqueBonuses" );\r\n'
    call = 'Controls.Image:SetTexture(civ.DawnOfManImage);'
    assert ls.count(inc) == 1 and ls.count(call) == 1, 'stock LoadScreen.lua changed'
    ls = ls.replace(inc, inc + '\r\n' + fit + '\r\n', 1)
    ls = ls.replace(call, call + '\r\n\t\tMEDLC_FitDawnOfMan(civ.DawnOfManImage);', 1)
    os.makedirs(os.path.join(OUT, 'Art'), exist_ok=True)
    open(os.path.join(OUT, 'Art', 'LoadScreen.lua'), 'w', encoding='latin-1', newline='').write(ls)


# --------------------------------------------------------------------------- landmarks
def build_landmarks():
    """Landmark buildings + art + effects + in-game script.
    Returns (gamedata, text, wonders, [vis effect defines], [vis effect model defines]) file names.
    --landmark-tests adds the diagnostic variants ("Barad Test 1..3"); off by default (the old --no-landmark-tests is
    accepted and changes nothing)."""
    diag = '--landmark-tests' in sys.argv
    need = [f for lm in landmarks.LANDMARKS for f in landmarks.asset_files(lm)]
    missing = [f for f in need if not os.path.exists(os.path.join(landmarks.OUT, f))]
    if missing:
        sys.exit('landmark models missing (run: blender -b --factory-startup -P tools/landmarks/build_models.py): %s'
                 % missing)
    stock = '--landmark-stock-art' in sys.argv
    art = os.path.join(OUT, 'Art', 'Landmarks')
    os.makedirs(art, exist_ok=True)
    if not stock:
        import probes
        for f in sorted(set(need)):
            if f.endswith('.gr2'):      # stock section layout (legacy path)
                probes.to_stock_sections(os.path.join(landmarks.OUT, f), os.path.join(art, f), zero_obb=landmarks.ZERO_OBB)
            else:
                shutil.copy2(os.path.join(landmarks.OUT, f), art)
    for e in landmarks.entries(diag):      # rows with their own copy of another row's .fxsxml (landmarks own_fxsxml)
        if e.get('copy_from') and not stock:
            shutil.copy2(os.path.join(art, e['copy_from']), os.path.join(art, e['fxsxml']))
    if diag and not stock:   # Test 1 rewritten like stock files (hashed strings / zero OBB), tools/landmarks/probes.py
        import probes
        for model in sorted({landmarks.art_model(lm) for lm in landmarks.LANDMARKS if lm.get('animated')}):
            probes.build(model, landmarks.OUT, art)
    if diag:    # the _LOOSE probe: stock palace mesh bytes as a loose file under a new name
        shutil.copy2(os.path.join(ROOT, 'vendor', 'civ5', 'template_poly_palace.gr2'),
                     os.path.join(art, landmarks.LOOSE_MODEL + '.gr2'))
        open(os.path.join(art, landmarks.LOOSE_MODEL + '.fxsxml'), 'w', encoding='utf-8', newline='\r\n').write(
            landmarks.loose_probe_fxsxml())
    open(os.path.join(art, landmarks.WONDER_XML), 'w', encoding='utf-8', newline='\r\n').write(
        landmarks.wonder_defines(stock_art=stock, with_diagnostics=diag))
    vfx, vmodels = [], []
    if any(lm.get('animated') for lm in landmarks.LANDMARKS) and not stock:
        open(os.path.join(art, landmarks.VISEFFECTS_XML), 'w', encoding='utf-8', newline='\r\n').write(
            landmarks.vis_effects())
        open(os.path.join(art, landmarks.VISMODELS_XML), 'w', encoding='utf-8', newline='\r\n').write(
            landmarks.vis_effect_models())
        vfx, vmodels = [landmarks.VISEFFECTS_XML], [landmarks.VISMODELS_XML]
        for x in vfx + vmodels:
            ET.parse(os.path.join(art, x))
    gd = os.path.join(OUT, 'Gameplay', 'XML', landmarks.GAMEDATA_XML)
    open(gd, 'w', encoding='utf-8', newline='\r\n').write(landmarks.gamedata(with_diagnostics=diag))
    tx = os.path.join(OUT, 'Gameplay', 'XML', 'Text', landmarks.TEXT_XML)
    open(tx, 'w', encoding='utf-8', newline='\r\n').write(landmarks.text(with_diagnostics=diag))
    src = open(os.path.join(HERE, 'landmarks', landmarks.LUA), encoding='utf-8').read()
    marker = '-- @@LANDMARK_TABLE@@'
    assert src.count(marker) == 1
    src = re.sub(r'^-- @@LANDMARK_TABLE@@.*$', lambda m: landmarks.lua_table(with_diagnostics=diag), src, count=1,
                 flags=re.M)
    open(os.path.join(OUT, 'UI', landmarks.LUA), 'w', encoding='utf-8').write(src)

    # database check: the rows load without errors on top of the final modded database and touch
    # nothing else (only new rows in BuildingClasses / Buildings)
    test = os.path.join(TMP, 'landmarks_check.db')
    shutil.copy(os.path.join(TMP, 'final.db'), test)
    db = sqlite3.connect(test)
    before = {t: db.execute('select count(*) from "%s"' % t).fetchone()[0]
              for (t,) in db.execute("select name from sqlite_master where type='table'").fetchall()}
    errs = []
    dbreplay.load_xml(db, gd, errs)
    db.commit()
    assert not errs, errs
    for t, n in before.items():
        now = db.execute('select count(*) from "%s"' % t).fetchone()[0]
        exp = n + (len(landmarks.entries(diag)) if t in ('Buildings', 'BuildingClasses') else 0)
        assert now == exp, (t, n, now)
    for e in landmarks.entries(diag):
        r = db.execute('select Cost, ArtDefineTag, DisplayPosition, ArtInfoCulturalVariation, ArtInfoEraVariation, '
                       'ArtInfoRandomVariation from Buildings where Type=?', (e['building'],)).fetchone()
        assert r is not None and r[0] == (1 if landmarks.BUILDABLE and e['keys'] else -1) and r[1] == e['tag'], r
        assert os.path.exists(os.path.join(art, e['fxsxml'])) or stock or e.get('stock'), e['fxsxml']
        assert r[2] == e.get('display', landmarks.DISPLAY_POSITION) and not any(v in (1, 'true') for v in r[3:]), r
    db.close()
    print('landmarks: %d buildings (%s), %d files%s' % (
        len(landmarks.entries(diag)), ', '.join(e['title'] for e in landmarks.entries(diag)), len(need),
        '  [STOCK ART diagnostic]' if stock else ''))
    return landmarks.GAMEDATA_XML, landmarks.TEXT_XML, landmarks.WONDER_XML, vfx, vmodels


GAME = os.path.expanduser("~/.local/share/Steam/steamapps/common/Sid Meier's Civilization V")


def stock_file_names():
    """Lower-cased names of every file in the game's .fpk packs (only the file tables are read)."""
    import struct, glob
    names = set()
    for path in glob.glob(os.path.join(GAME, 'Resource', '*', '*.fpk')) + \
            glob.glob(os.path.join(GAME, 'Assets', 'DLC', '*', '*.fpk')):
        with open(path, 'rb') as f:
            head = f.read(8 << 20)
        if head[4:8] != b'FPK_':
            continue
        (count,) = struct.unpack_from('<I', head, 10)
        p = 14
        for _ in range(count):
            (n,) = struct.unpack_from('<I', head, p); p += 4
            names.add(head[p:p + n].decode('latin1').lower()); p += n
            p += (4 - n % 4) % 4 + 16
    if not names:
        sys.exit('no stock .fpk files found under ' + GAME)
    return names


def build_landmark_improvements():
    """Landmark improvements (docs/LANDMARKS.md): vendored art + generated .fxsxml, art rows + improvements, effect
    defines, in-game script. Returns (gamedata, text, [vis effect defines], [vis effect model defines])."""
    rows = improvements.IMPROVEMENTS
    art = os.path.join(OUT, 'Art', 'Landmarks')
    os.makedirs(art, exist_ok=True)
    for r in rows:      # the exact files that drew in game, copied as-is (no conversion)
        src = improvements.src_dir(r)
        assert os.path.isdir(src), src
        for f in sorted(os.listdir(src)):
            if not f.lower().endswith(('.md', '.txt')):
                shutil.copy2(os.path.join(src, f), art)
        open(os.path.join(art, improvements.own_fxsxml(r)), 'w', encoding='utf-8', newline='\r\n').write(
            improvements.fxsxml_text(r))
    vfx, vmodels = [], []
    if improvements.VIS_EFFECTS:
        open(os.path.join(art, improvements.VISEFFECTS_XML), 'w', encoding='utf-8', newline='\r\n').write(
            improvements.vis_effects())
        vfx = [improvements.VISEFFECTS_XML]
    if improvements.VIS_MODELS:
        open(os.path.join(art, improvements.VISMODELS_XML), 'w', encoding='utf-8', newline='\r\n').write(
            improvements.vis_effect_models())
        vmodels = [improvements.VISMODELS_XML]
    for x in vfx + vmodels:
        ET.parse(os.path.join(art, x))

    # every file an .fxsxml / .ftsxml names must be in the pack or in the game's own .fpk packs; every effect a
    # trigger fires must be defined (ours or stock); every model effect's .fxsxml must be in the pack
    packed = {f.lower(): os.path.join(dp, f) for dp, _, fs in os.walk(os.path.join(OUT, 'Art')) for f in fs}
    stock = stock_file_names()
    ours_fx = {v[0] for v in improvements.VIS_EFFECTS}
    todo = [improvements.own_fxsxml(r) for r in rows] + [m[1] for m in improvements.VIS_MODELS]
    for fx in todo:
        assert fx.lower() in packed, fx
        txt = open(packed[fx.lower()], encoding='utf-8', errors='replace').read()
        for ref in re.findall(r'file="([^"]+)"', txt):
            assert ref.lower() in packed or ref.lower() in stock, (fx, ref)
            if ref.lower().endswith('.ftsxml') and ref.lower() in packed:
                trig = open(packed[ref.lower()], encoding='utf-8', errors='replace').read()
                for ev in re.findall(r'event="([^"]+)"', trig):
                    assert ev in ours_fx or not ev.startswith('ART_DEF_VEFFECT_MEC'), (ref, ev)
                bones = set(re.findall(r'bone="([^"]+)"', trig))
                assert bones <= set(sum((r.get('bones', []) for r in rows), [])), (ref, bones)   # declared in BoneUsage
    gd = os.path.join(OUT, 'Gameplay', 'XML', improvements.GAMEDATA_XML)
    open(gd, 'w', encoding='utf-8', newline='\r\n').write(improvements.gamedata())
    tx = os.path.join(OUT, 'Gameplay', 'XML', 'Text', improvements.TEXT_XML)
    open(tx, 'w', encoding='utf-8', newline='\r\n').write(improvements.text())
    ET.parse(gd), ET.parse(tx)
    src = open(os.path.join(HERE, 'landmarks', improvements.LUA), encoding='utf-8').read()
    assert src.count('-- @@LANDMARK_TABLE@@') == 1
    src = re.sub(r'^-- @@LANDMARK_TABLE@@.*$', lambda m: improvements.lua_table(), src, count=1, flags=re.M)
    open(os.path.join(OUT, 'UI', improvements.LUA), 'w', encoding='utf-8').write(src)

    # database check: the rows load on top of the final modded database and only ADD rows to the 4 tables
    test = os.path.join(TMP, 'landmark_improvements_check.db')
    shutil.copy(os.path.join(TMP, 'final.db'), test)
    db = sqlite3.connect(test)
    tables = [t for (t,) in db.execute("select name from sqlite_master where type='table'").fetchall()]
    before = {t: db.execute('select count(*) from "%s"' % t).fetchone()[0] for t in tables}
    errs = []
    dbreplay.load_xml(db, gd, errs)
    db.commit()
    assert not errs, errs
    added = {'Improvements': len(rows), 'ArtDefine_LandmarkTypes': len(rows), 'ArtDefine_StrategicView': len(rows),
             'ArtDefine_Landmarks': 2 * len(rows)}
    if any(r.get('fall_of') for r in rows):      # v5: the fall ward (one building + its class)
        added.update({'Buildings': 1, 'BuildingClasses': 1})
    for t, n in before.items():
        now = db.execute('select count(*) from "%s"' % t).fetchone()[0]
        assert now == n + added.get(t, 0), (t, n, now)
    for r in rows:
        tag = db.execute('select ArtDefineTag from Improvements where Type=?', (improvements.improvement(r),)).fetchone()
        assert tag and tag[0] == improvements.art_tag(r), (r['key'], tag)
        assert db.execute('select count(*) from ArtDefine_Landmarks where ImprovementType=?', (tag[0],)).fetchone()[0] == 2
        assert not db.execute('select count(*) from Builds where ImprovementType=?',
                              (improvements.improvement(r),)).fetchone()[0]
        for k in r['name_keys']:    # the name keys must be real city names of the pack (civilizations or city-states)
            assert db.execute('select count(*) from Civilization_CityNames where CityName=?', (k,)).fetchone()[0] or \
                db.execute('select count(*) from MinorCivilization_CityNames where CityName=?', (k,)).fetchone()[0], k
        if r.get('civ'):            # ...and its civilization (its original capital gets the landmark) a real one
            assert db.execute('select count(*) from Civilizations where Type=?', (r['civ'],)).fetchone()[0], r['civ']
        if r.get('minor'):          # ...or its city-state
            assert db.execute('select count(*) from MinorCivilizations where Type=?', (r['minor'],)).fetchone()[0], \
                r['minor']
    db.close()
    print('landmark improvements: %s%s; effects %d; controls %d; fog %s' % (
        ', '.join('%s (%s)' % (improvements.improvement(r), '/'.join(r['name_keys'])) for r in rows),
        ('; TEST every city -> ' + improvements.ALL_CITIES) if improvements.ALL_CITIES else '',
        len(improvements.VIS_EFFECTS), len(improvements.CONTROLS),
        'OFF (test)' if improvements.REVEAL_MAP else 'on'))
    return improvements.GAMEDATA_XML, improvements.TEXT_XML, vfx, vmodels


# --------------------------------------------------------------------------- assets
def copy_assets(modinfo_text):
    n = 0
    for m in re.finditer(r'<File md5="\w+" import="(\d)">([^<]+)</File>', modinfo_text):
        imp, rel = m.group(1), m.group(2).replace('&amp;', '&')
        if imp != '1' or rel.lower().endswith(DATA_EXT):
            continue
        dst = os.path.join(OUT, 'Art', rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(MOD, rel), dst)
        n += 1
    return n


def main():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, 'Gameplay', 'XML', 'Text'))
    os.makedirs(os.path.join(OUT, 'Sounds', 'XML'))
    os.makedirs(TMP, exist_ok=True)

    final_path = os.path.join(TMP, 'final.db')
    fin, errs = dbreplay.replay(VANILLA, final_path, MODINFO)
    assert not errs, errs
    van = sqlite3.connect(VANILLA)

    gfiles = build_db_xml(van, fin, os.path.join(OUT, 'Gameplay', 'XML'))
    verrs, bad = verify_db(gfiles, fin)
    print('gameplay xml files: %d  replay errors: %d  mismatching tables: %d' % (len(gfiles), len(verrs), bad))
    for e in verrs[:10]:
        print('  ', e)
    if verrs or bad:
        sys.exit('database conversion not exact - aborting')

    mi = open(MODINFO, encoding='utf-8').read()
    actions = re.findall(r'<UpdateDatabase>([^<]+)</UpdateDatabase>', mi)
    tfiles = build_text(os.path.join(OUT, 'Gameplay', 'XML', 'Text'), [a.replace('&amp;', '&') for a in actions])
    nsnd = build_audio(fin, os.path.join(OUT, 'Sounds', 'XML'))
    build_lua()
    nart = copy_assets(mi)
    shutil.copy2(os.path.join(ROOT, 'README.md'), os.path.join(OUT, 'README.md'))
    lmk = build_landmarks() if LANDMARK_BUILDINGS else None
    lmi = build_landmark_improvements() if LANDMARK_IMPROVEMENTS else None

    P = ['<?xml version="1.0" encoding="utf-8"?>', '<Civ5Package>',
         '\t<GUID>%s</GUID>' % DLC_GUID,
         '\t<Version>1</Version>',
         '\t<Priority>350</Priority>',
         '\t<PTags>', '\t\t<Tag>Version</Tag>', '\t</PTags>',
         '\t<Name>', '\t\t<Value language="en_US">Middle-earth</Value>', '\t</Name>',
         '\t<Description>', '\t\t<Value language="en_US">Middle-earth civilizations, city-states, barbarians, soundtrack and True Start Location maps (multiplayer DLC build of Yenyang\'s mods)</Value>', '\t</Description>']
    for f in tfiles:
        P.append('\t<TextData>%s</TextData>' % os.path.basename(f))
    for f in gfiles:
        P.append('\t<GameData>%s</GameData>' % os.path.basename(f))
    if lmk:
        P.append('\t<TextData>%s</TextData>' % lmk[1])
        P.append('\t<GameData>%s</GameData>' % lmk[0])
        P.append('\t<WonderDefines>%s</WonderDefines>' % lmk[2])
        P += ['\t<VisEffectInfoDefines>%s</VisEffectInfoDefines>' % x for x in lmk[3]]
        P += ['\t<VisEffectModelDefines>%s</VisEffectModelDefines>' % x for x in lmk[4]]
    if lmi:
        P.append('\t<TextData>%s</TextData>' % lmi[1])
        P.append('\t<GameData>%s</GameData>' % lmi[0])
        P += ['\t<VisEffectInfoDefines>%s</VisEffectInfoDefines>' % x for x in lmi[2]]
        P += ['\t<VisEffectModelDefines>%s</VisEffectModelDefines>' % x for x in lmi[3]]
    P += ['\t<AudioDefines>MEDLC_AudioDefines.xml</AudioDefines>',
          '\t<AudioScripts2D>MEDLC_Audio2DScripts.xml</AudioScripts2D>',
          '\t<AudioScripts3D>MEDLC_Audio3DScripts.xml</AudioScripts3D>',
          '\t<Gameplay>', '\t\t<MapDirectory>Maps</MapDirectory>', '\t</Gameplay>',
          '\t<UISkin name="Expansion2Primary" set="Expansion2" platform="Common">',
          '\t\t<Skin>', '\t\t\t<Directory>Art</Directory>', '\t\t</Skin>',
          '\t\t<GameplaySkin>', '\t\t\t<Directory>UI</Directory>', '\t\t\t<Directory>Art</Directory>', '\t\t</GameplaySkin>',
          '\t</UISkin>', '</Civ5Package>']
    open(os.path.join(OUT, 'MiddleEarth.Civ5Pkg'), 'w', encoding='utf-8', newline='\r\n').write('\n'.join(P) + '\n')

    # every file referenced by name must exist exactly once
    names = collections.Counter(f.lower() for _, _, fs in os.walk(OUT) for f in fs)
    for f in re.findall(r'>([^<>]+\.xml)<', open(os.path.join(OUT, 'MiddleEarth.Civ5Pkg')).read()):
        assert names[f.lower()] == 1, f
    print('text files: %d  sounds: %d  art/sound assets: %d' % (len(tfiles), nsnd, nart))

    if False:
        with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
            for dp, _, fs in os.walk(OUT):
                for fn in fs:
                    full = os.path.join(dp, fn)
                    zf.write(full, os.path.relpath(full, os.path.dirname(OUT)))
        print('zip:', z, os.path.getsize(z) >> 20, 'MB')


# --------------------------------------------------------------------------- "Shared" packaging
# Civ 5 only registers packages whose <Key> signature (over GUID + PTags) is valid, and the signing secret is
# unknown. So the content is attached to the game's own free package "Upgrade 1" (Assets/DLC/Shared), whose
# signed header (GUID, SteamApp, Version, Ownership, Key, PTags) is kept byte-for-byte; we only add a load
# priority (after BNW and all DLC) and our entries. Files live in Assets/DLC/Shared/MiddleEarth/.
UPGRADE1_ORIG = os.path.join(ROOT, 'vendor', 'civ5', 'Upgrade1_original.Civ5Pkg')
SHARED_OUT = os.path.join(ROOT, 'dist', 'DLC_Shared', 'Shared')


def build_shared():
    if os.path.exists(os.path.dirname(SHARED_OUT)):
        shutil.rmtree(os.path.dirname(SHARED_OUT))
    os.makedirs(SHARED_OUT)
    shutil.copytree(OUT, os.path.join(SHARED_OUT, 'MiddleEarth'), ignore=shutil.ignore_patterns('*.Civ5Pkg'))
    ours = open(os.path.join(OUT, 'MiddleEarth.Civ5Pkg'), encoding='utf-8').read()
    body = re.search(r'</Description>\s*(.*?)</Civ5Package>', ours, re.S).group(1)
    body = body.replace('<MapDirectory>Maps</MapDirectory>', '<MapDirectory>MiddleEarth/Maps</MapDirectory>')
    body = body.replace('<Directory>Art</Directory>', '<Directory>MiddleEarth/Art</Directory>')
    body = body.replace('<Directory>UI</Directory>', '<Directory>MiddleEarth/UI</Directory>')
    orig = open(UPGRADE1_ORIG, 'rb').read().decode('ascii')
    assert '<Priority>' not in orig
    new = orig.replace('\t<Version>1</Version>\r\n', '\t<Version>1</Version>\r\n\t<Priority>400</Priority>\r\n', 1)
    new = new.replace('</Civ5Package>', '\r\n\t<!-- ===== Middle-earth pack (added) ===== -->\r\n\t'
                      + body.strip().replace('\n', '\r\n') + '\r\n</Civ5Package>', 1)
    assert new.count('<Priority>') == 1
    # signed header must be unchanged
    for tag in ('GUID', 'SteamApp', 'Version', 'Ownership', 'Key'):
        assert re.findall(r'<%s>[^<]*</%s>' % (tag, tag), orig)[0] in new
    open(os.path.join(SHARED_OUT, 'Upgrade1.Civ5Pkg'), 'wb').write(new.encode('ascii', 'xmlcharrefreplace'))
    ET.fromstring(new.encode())
    print('shared build:', SHARED_OUT)
    if '--zip' in sys.argv:
        z = os.path.join(ROOT, 'dist', 'MiddleEarth_DLC.zip')
        if os.path.exists(z):
            os.remove(z)
        with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
            for dp, _, fs in os.walk(SHARED_OUT):
                for fn in fs:
                    full = os.path.join(dp, fn)
                    zf.write(full, os.path.relpath(full, os.path.dirname(SHARED_OUT)))
        print('zip:', z, os.path.getsize(z) >> 20, 'MB')


if __name__ == '__main__':
    main()
    build_shared()
