"""Build the landmark models: Blender modelling -> texture atlas -> .gr2/.fxsxml/.dds (+ preview).

Run:  blender -b --factory-startup -P tools/landmarks/build_models.py -- [module ...] [--no-preview]
Output: build/landmarks/out/<model>.{gr2,fxsxml}, <model>_DIFF.dds, <model>_SREF.dds
        build/landmarks/preview/<model>.png

Landmarks now ship as tile improvements (docs/LANDMARKS.md); a row's own 'envelope' sets its limits.
Legacy defaults from the city-art path (landmarks.ENVELOPE):
  * models are authored in WORLD units (origin = tile centre, ground z = 0, south = -Y = towards the camera);
  * the build REFUSES a model outside the envelope: every vertex inside the city hexagon, height
    <= max_height, vertex/triangle counts <= the largest stock wonders;
  * written vertices are multiplied by 1/fScale, so the WonderArtInfo fScale stays at the proven 0.25;
  * flat shading only, the stock template's rectangular "Tree cut", 1 building model + tree cut,
    512x512 DIFF / 256x256 SREF, Wonder_DecisionTree, no effect bones (particles come later).
The model library (blib, atlas) and the .gr2 writer (civ5model, gr2) live in tools/capitals/.
"""
import importlib
import json
import math
import os
import sys
import time
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'models'))
sys.path.insert(0, os.path.join(HERE, '..', 'capitals'))
# numpy for Blender's Python: build/venv (same Python version as Blender)
sys.path.append(os.path.join(HERE, '..', '..', 'build', 'venv', 'lib', 'python%d.%d' % sys.version_info[:2],
                             'site-packages'))

import atlas  # noqa: E402
import blib  # noqa: E402
import civ5model  # noqa: E402
import dds  # noqa: E402
import gr2  # noqa: E402
import pipeline  # noqa: E402  (reset(), preview(), _shrink())
import numpy as np  # noqa: E402
from landmarks import ALL_LANDMARKS, ENVELOPE, LANDMARKS, OUT, PREVIEW, envelope, manifest_path  # noqa: E402

GAME_DIFF = 512
GAME_SREF = 256
BAKED_DIFF = 1024        # baked models (module BAKE = True): 1024 DIFF / 512 SREF, like the larger stock wonders
BAKED_SREF = 512
WORK = os.path.join(os.path.dirname(PREVIEW), 'work')
GLOW_KEYS = ('DOOR_GLOW', 'GATE_GLOW', 'STAFF_GLOW', 'WINDOW_GLOW', 'BALROG_GLOW', 'MORGUL_GLOW', 'CARN_GLOW', 'RIV_GLOW')   # rig effect keys drawn as a still additive picture (glow.py, glow_effect())


def in_hex(x, y, slack=0.05, env=ENVELOPE):
    """Pointy-top city hexagon: flat sides east/west at hex_in, corners north/south at hex_out."""
    hin = env['hex_in'] + slack
    for k in range(6):
        a = math.radians(60 * k)            # outward normals of the 6 sides: 0, 60, ... degrees
        if x * math.cos(a) + y * math.sin(a) > hin:
            return False
    return True


def check_envelope(name, verts, tris, env=ENVELOPE):
    ENVELOPE = env          # noqa: N806  (this landmark's envelope, see landmarks.envelope)
    errs = []
    if len(verts) > ENVELOPE['max_verts']:
        errs.append('%d vertices > %d' % (len(verts), ENVELOPE['max_verts']))
    if len(tris) > ENVELOPE['max_tris']:
        errs.append('%d triangles > %d' % (len(tris), ENVELOPE['max_tris']))
    zs = [v[0][2] for v in verts]
    if max(zs) > ENVELOPE['max_height']:
        errs.append('height %.1f > %.1f' % (max(zs), ENVELOPE['max_height']))
    if min(zs) < ENVELOPE['min_z']:
        errs.append('lowest point %.1f < %.1f' % (min(zs), ENVELOPE['min_z']))
    out = [v[0] for v in verts if not in_hex(v[0][0], v[0][1], env=env)]
    if out:
        far = max(out, key=lambda p: math.hypot(p[0], p[1]))
        errs.append('%d vertices outside the city hexagon (e.g. %.1f, %.1f)' % (len(out), far[0], far[1]))
    if errs:
        raise SystemExit('%s is OUTSIDE the render envelope: %s' % (name, '; '.join(errs)))


def _make(mod_fn, seed, baked=False, px=BAKED_DIFF):
    """Run a model function into a fresh Builder and texture it.
    baked=False: flat shading + the swatch atlas (tools/capitals/atlas.py);
    baked=True: the model's own smooth shading + a real unwrap and baked textures (bake.py, high fidelity)."""
    pipeline.reset()
    blib.SEG[0] = 1.0
    blib.FILL[0] = 1.0
    b = blib.Builder(seed=seed)
    mod_fn(b)
    if baked:
        import bake
        return bake.process(b, px=px)
    b.fsmooth = [False] * len(b.faces)          # flat shading everywhere (see module docstring)
    return atlas.process(b)


def _textures(res, base, diff_px=GAME_DIFF, sref_px=GAME_SREF):
    if getattr(res, 'has_sprites', False):      # cut-out cards (bake.py SPRITES): the alpha is the cut-out
        alpha = res.alpha[..., None]
    else:
        alpha = np.full(res.image.shape[:2] + (1,), 255, np.uint8)
    diff = np.concatenate([res.image, alpha], -1)
    dn, sn = base + '_DIFF.dds', base + '_SREF.dds'
    # cut-outs: smaller mip levels keep part of the max alpha, so foliage doesn't erode into nothing in the distance
    dds.write_dxt3(os.path.join(OUT, dn), pipeline._shrink(diff, diff_px),
                   alpha_keep=0.35 if getattr(res, 'has_sprites', False) else 0.0)
    dds.write_dxt3(os.path.join(OUT, sn), pipeline._shrink(res.sref, sref_px))
    return dn, sn


def _model_units(verts, k):
    return [((p[0] * k, p[1] * k, p[2] * k), n, t, bn, uv) for (p, n, t, bn, uv) in verts]


def _bbox(verts):
    zs = [v[0] for v in verts]
    return [(round(min(p[i] for p in zs), 1), round(max(p[i] for p in zs), 1)) for i in range(3)]


def _bake_part(fn, seed, px, ao_samples=48):
    import bake
    pipeline.reset()
    blib.SEG[0] = blib.FILL[0] = 1.0
    b = blib.Builder(seed=seed)
    fn(b)
    return bake.process(b, px=px, ao_samples=ao_samples)


def _cached(name, part, make):
    """A baked part, reused from build/landmarks/work/cache when LM_CACHE=1 (its textures stay in OUT): a skinned
    figure's animation can be rebuilt without baking a whole city again. The cache is refreshed on every real bake."""
    import pickle
    path = os.path.join(WORK, 'cache', '%s_%s.pkl' % (name, part))
    if os.environ.get('LM_CACHE') and os.path.exists(path):
        with open(path, 'rb') as f:
            print('%-20s %s: cached bake' % (name, part))
            return pickle.load(f)
    res = make()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    import types
    keep = types.SimpleNamespace()
    for a in ('verts', 'tris', 'image', 'sref', 'alpha', 'has_sprites', 'vmat'):
        if hasattr(res, a):
            setattr(keep, a, getattr(res, a))
    with open(path, 'wb') as f:
        pickle.dump(keep, f)
    return res


def verify_fitted(path, name, bones, ts, quats, positions, residual, extra_models):
    """Read a fitted idle back (curvefit decoders): every rotation within 1 degree of the sampled motion, the
    position pairs within 0.01 file units, the track groups and tracks as the model expects."""
    import curvefit
    r = gr2.read(path).root()
    tgs = {tg['Name']: tg for tg in r['TrackGroups']}
    assert set(tgs) == {'Tree cut', name, name + '_Eye'} | set(extra_models), set(tgs)
    tracks = {t['Name']: t for t in tgs[name + '_Eye']['TransformTracks']}
    assert list(tracks) == sorted(b[0] for b in bones), list(tracks)
    sel = np.arange(0, len(ts), 3)
    worst_r = 0.0
    A = None
    for bn, Q in quats.items():
        qt = curvefit.QuatTrack(tracks[bn]['OrientationCurve']['CurveData'].value)
        if A is None:
            A = qt.matrix(ts[sel])
        got = qt.at(A)
        want = curvefit.continuous(Q[sel])
        dots = np.abs(np.sum(got * want, 1)).clip(0, 1)
        worst_r = max(worst_r, float(np.degrees(2 * np.arccos(dots)).max()))
    dec = {bn: curvefit.PosTrack(tracks[bn]['PositionCurve']['CurveData'].value).at(ts[sel]) for bn in positions}
    worst_p = 0.0
    for bn, Pw in positions.items():
        if bn in residual.values():
            continue
        got = dec[bn] + (dec[residual[bn]] if bn in residual else 0.0)
        want = Pw[sel] + (positions[residual[bn]][sel] if bn in residual else 0.0)
        worst_p = max(worst_p, float(np.abs(got - want).max()))
    print('  fitted idle check: %d tracks, %d rotations worst %.3f deg, %d positions worst %.4f file units' % (
        len(tracks), len(quats), worst_r, len(positions), worst_p))
    assert worst_r < 5.0 and worst_p < 1.0, (worst_r, worst_p)      # (toes at the strike; the hidden return)


def build_skins(lm, mod, do_preview=True):
    """A model with a static part and ONE skinned model made of several meshes with blended weights (module
    SKIN_PARTS = [(suffix, build fn, texture px)], BONES = [(bone, parent, world position)], weights(res, suffix) ->
    [[(bone, w)] per vertex], MOTIONS = {bone: fn(t) -> (pitch, roll, yaw) degrees}, LOOP seconds, SPANS).
    Treebeard (2026-11-25): the whole Ent bends on a chain of bones from the ankles up, like a tree in the wind."""
    import lmodel
    t0 = time.time()
    name = lm['model']
    seed = zlib.crc32(name.encode()) & 0xffff
    k = 1.0 / lm['scale']
    env = envelope(lm)
    px = getattr(mod, 'BAKE_PX', BAKED_DIFF)
    static = _cached(name, 'static', lambda: _bake_part(lambda b: mod.build(b, eye=False), seed, px))
    sdn, ssn = _textures(static, name, px, px // 2)
    check_envelope(name + ' (static)', static.verts, static.tris, env)
    parts, files, imgs = [], [name + '.gr2', sdn, ssn], [(static, sdn)]
    tex = ['Generic_Grey_8.dds', sdn, ssn]
    # extra static models beside the skin (Minas Tirith v4: the city's five statics + Denethor, 2026-11-30)
    extras = []
    for i_, (xsuf, xfn, xpx) in enumerate(getattr(mod, 'EXTRA_STATICS', ())):
        xr = _cached(name, xsuf, lambda xfn=xfn, i_=i_, xpx=xpx: _bake_part(xfn, seed + 11 + i_, xpx,
                                                                           getattr(mod, 'PART_AO', 32)))
        xdn, xsn = _textures(xr, '%s_%d' % (name, i_ + 2), xpx, xpx // 2)
        check_envelope('%s (%s)' % (name, xsuf), xr.verts, xr.tris, env)
        print('%-20s extra static %-8s %6d verts %6d tris  %dpx' % (name, xsuf, len(xr.verts), len(xr.tris), xpx))
        extras.append((xr, xdn, xsn))
        files += [xdn, xsn]
        tex += [xdn, xsn]
    xnames = ['%s_%d' % (name, i_ + 2) for i_ in range(len(extras))]
    for i, (suffix, fn, ppx) in enumerate(mod.SKIN_PARTS):
        res = _bake_part(fn, seed + 1 + i, ppx, getattr(mod, 'EYE_AO', 16))
        tname = name + '_Eye' + ('' if i == 0 else str(i + 1))
        dn, sn = _textures(res, tname, ppx, ppx // 2)
        check_envelope('%s (skin %s)' % (name, suffix), res.verts, res.tris, env)
        ws = mod.weights(res, suffix)
        parts.append(dict(verts=_model_units(res.verts, k), tris=res.tris, diffuse=dn, sref=sn, weights=ws))
        files += [dn, sn]
        tex += [dn, sn]
        imgs.append((res, dn))
        print('%-20s skin %-8s %6d verts %6d tris  %dpx' % (name, suffix, len(res.verts), len(res.tris), ppx))
    print('%-20s static %d verts; skins %s (limit %d each)' % (
        name, len(static.verts), [len(p['verts']) for p in parts], env['max_verts']))
    for r, _ in imgs:
        assert len(r.verts) <= env['max_verts'] and len(r.tris) <= env['max_tris'], len(r.verts)
    bones = [(bn, par, tuple(c * k for c in pos)) for bn, par, pos in mod.BONES]
    size, bone_list = lmodel.write_building(
        OUT, name, dict(verts=_model_units(static.verts, k), tris=static.tris, diffuse=sdn, sref=ssn),
        skins=dict(bones=bones, parts=parts),
        extra_statics=[dict(verts=_model_units(xr.verts, k), tris=xr.tris, diffuse=xdn, sref=xsn)
                       for xr, xdn, xsn in extras])
    if hasattr(mod, 'once_samples'):            # v5: Denethor's ONE fall
        # the landmark stands still in both variants (its clip runs on a game-wide clock): Rest 10 s (the plain
        # landmark), Hold 3600 s (the FALL variant: its lasting trigger spawns him as a model effect, and the loop is
        # an hour so the trigger comes round again only after an hour)
        idle = lmodel.write_idle_rest(OUT, '%s_%s.gr2' % (name, mod.IDLE_REST), name, bone_list, 10.0,
                                      extra_models=xnames)
        hold = lmodel.write_idle_rest(OUT, '%s_Hold.gr2' % name, name, bone_list, mod.HOLD_T, extra_models=xnames)
        files += [hold]
        # Denethor himself: a skinned model effect (his body = the skin part's meshes and texture), his run + fall
        # (free-knot float curves) on the effect's own clock, his flames as the effect's own lasting triggers
        fxn = mod.FX_FIGURE
        fbones = lmodel.write_fx_skinned(OUT, fxn, bones, parts, parts[0]['diffuse'])
        ts_, Q_, P_, U_ = mod.once_samples(k)
        fx_idle, _ = lmodel.write_idle_float(OUT, '%s_Fall.gr2' % fxn, fxn, fbones, U_, ts_, Q_, P_, group=fxn)
        verify_float(os.path.join(OUT, fx_idle), fxn, ts_, Q_, P_, group=fxn)
        from landmarks import EFFECTS
        fx_trig = 'FX_Triggers_%s.ftsxml' % fxn
        lmodel.write_triggers(os.path.join(OUT, fx_trig), [(e[0], EFFECTS[e[1]]['name']) for e in mod.FIGURE_FLAMES],
                              mod.HOLD_T)
        L_ = ['<Asset>', '\t<Mesh file="%s.gr2"/>' % fxn,
              '\t<Animation file="%s" name="IdleA" ec="1000" source="Max"/>' % fx_idle,
              '\t<Texture file="FX_Blk_Blk4x4.dds"/>', '\t<Texture file="FX_Wht_Wht4x4.dds"/>',
              '\t<Texture file="%s"/>' % parts[0]['diffuse'], '\t<BoneUsage>'] + \
             ['\t\t<Bone name="%s"/>' % b for b in sorted({e[0] for e in mod.FIGURE_FLAMES})] + \
             ['\t</BoneUsage>', '\t<TimedTrigger file="%s" source="Tool" model="%s"/>' % (fx_trig, fxn),
              '\t<DecisionTree file="AnimatedModelEffect_DecisionTree.ddtxml" source="Tool"/>', '</Asset>']
        with open(os.path.join(OUT, fxn + '.fxsxml'), 'w', newline='\r\n') as fh:
            fh.write('\n'.join(L_) + '\n')
        files += [fxn + '.gr2', fx_idle, fx_trig, fxn + '.fxsxml']
        print('%-20s model effect %s: %d bones, clip %.0f s' % (name, fxn, len(fbones), U_[-1]))
    elif hasattr(mod, 'idle_samples'):          # sampled motion, fitted (Denethor's run)
        ts_, Q_, P_, res_ = mod.idle_samples(k)
        idle = lmodel.write_idle_fitted(OUT, name, bone_list, mod.LOOP, ts_, Q_, P_, residual=res_,
                                        rot_spans=mod.SPANS, extra_models=xnames)
        verify_fitted(os.path.join(OUT, idle), name, bone_list, ts_, Q_, P_, res_, xnames)
    else:
        positions = {bn: (lambda t, fn=fn: tuple(c * k for c in fn(t)))
                     for bn, fn in getattr(mod, 'POSITIONS', {}).items()}
        idle, cvals = lmodel.write_idle_tracks(OUT, name, bone_list, mod.MOTIONS, mod.LOOP, mod.SPANS, positions)
        verify_motions(os.path.join(OUT, idle), name, bone_list, mod.MOTIONS, mod.LOOP)
        if positions:
            verify_positions(os.path.join(OUT, idle), name, bone_list, positions, mod.LOOP)
    eff = getattr(mod, 'EFFECT_BONES', [])      # (bone, effect key): lasting effects from the loop's start
    trig = None
    if eff:                                     # Smaug's snore (2026-11-29): model effects on bones of the skin
        from landmarks import EFFECTS
        trig = 'FX_Triggers_%s.ftsxml' % name
        # (bone, key) = lasting from the loop's start; (bone, key, time, duration) = fired at that time of the idle
        # loop (Smaug's smoke: at the breath out, so it is in step whatever the effect's own clock does)
        lmodel.write_triggers(os.path.join(OUT, trig), [(e[0], EFFECTS[e[1]]['name']) + tuple(e[2:]) for e in eff],
                              max(10.0, getattr(mod, 'TRIGGER_HOLD', mod.LOOP)))
        files += [trig] + mod.model_effects(OUT, k)
    lmodel.write_fxsxml(os.path.join(OUT, name + '.fxsxml'), name + '.gr2', tex, animation=idle,
                        triggers_file=trig, trigger_model=name + '_Eye' if trig else None,
                        bones=[e[0] for e in eff], decision_tree=lmodel.ANIMATED_DT)
    files += [idle, name + '.fxsxml']
    for f_ in files:
        assert os.path.exists(os.path.join(OUT, f_)), f_
    json.dump({'files': sorted(set(files))}, open(manifest_path(lm), 'w'), indent=1)
    print('%-20s gr2 %d bytes, %d bones, loop %.1f s, bbox %s  (%.1fs)' % (
        name, size, len(bone_list), mod.LOOP, _bbox(static.verts + [v for r, _ in imgs[1:] for v in r.verts]),
        time.time() - t0))
    if do_preview and not os.environ.get('LM_FAST'):
        # every part together: their textures side by side (all the same size)
        n = len(imgs)
        pv, pt, pims = [], [], []
        for j, (r, dn) in enumerate(imgs):
            o = len(pv)
            pv += [(v[0], v[1], v[2], v[3], ((j + v[4][0]) / n, v[4][1])) for v in r.verts]
            pt += [(a + o, b + o, c + o) for a, b, c in r.tris]
            pims.append(dds.decode_dxt3(os.path.join(OUT, dn)))
        H = max(im.shape[0] for im in pims)           # smaller textures (the riders' 1024) blown up to match
        pimg = np.concatenate([np.repeat(np.repeat(im, H // im.shape[0], 0), H // im.shape[0], 1) for im in pims],
                              axis=1)
        hin, hout = blib.HEX_IN, blib.HEX_OUT
        pipeline.PREVIEW, pipeline.WORK = PREVIEW, WORK
        blib.HEX_IN, blib.HEX_OUT = env['hex_in'], env['hex_out']
        try:
            pipeline.preview(name, pv, pt, pimg, extra=getattr(mod, 'PREVIEW', ()))
            for j, (r, dn) in enumerate(imgs[1:]):
                if getattr(mod, 'PREVIEW_EYE', None):
                    pipeline.preview('%s_Eye%d' % (name, j + 1), r.verts, r.tris, pims[j + 1], extra=mod.PREVIEW_EYE)
        finally:
            blib.HEX_IN, blib.HEX_OUT = hin, hout


def verify_float(path, name, ts, quats, positions, group=None):
    """Read a written free-knot float idle back (v5, Denethor's one fall): every sampled rotation within 5 degrees and
    every position within 1 file unit of the motion (decoded from the stored knots and controls)."""
    import curvefit
    r = gr2.read(path).root()
    tg = [g for g in r['TrackGroups'] if g['Name'] == (group or name + '_Eye')][0]
    worst_r = worst_p = 0.0
    for t in tg['TransformTracks']:
        bn = t['Name']
        for key, want in (('OrientationCurve', quats.get(bn)), ('PositionCurve', positions.get(bn))):
            if want is None:
                continue
            U, C = curvefit.decode_float(t[key]['CurveData'].value)
            got = curvefit.basis_matrix_u(ts, U) @ C
            if key == 'OrientationCurve':
                got = got / np.linalg.norm(got, axis=1, keepdims=True)
                w = curvefit.continuous(want)
                dots = np.clip(np.abs(np.sum(got * w, axis=1)), 0, 1)
                worst_r = max(worst_r, float(np.degrees(2 * np.arccos(dots)).max()))
            else:
                worst_p = max(worst_p, float(np.abs(got - np.asarray(want)).max()))
    print('  float idle check: %d tracks, rotations worst %.3f deg, positions worst %.4f file units, clip %.0f s' % (
        len(tg['TransformTracks']), worst_r, worst_p, r['Animations'][0]['Duration']))
    assert worst_r < 5.0 and worst_p < 1.0, (worst_r, worst_p)      # as verify_fitted: the toes at the strike


def verify_motions(path, name, bones, motions, T):
    """Read the written idle animation back: one track per bone (sorted), each moving bone's decoded rotation
    follows its motion function within 0.25 degrees, the still ones are identity."""
    import granim
    r = gr2.read(path).root()
    tgs = {tg['Name']: tg for tg in r['TrackGroups']}
    assert set(tgs) == {'Tree cut', name, name + '_Eye'}, set(tgs)
    tracks = {t['Name']: t for t in tgs[name + '_Eye']['TransformTracks']}
    assert list(tracks) == sorted(b[0] for b in bones), list(tracks)
    worst = 0.0
    for bn, fn in motions.items():
        v = tracks[bn]['OrientationCurve']['CurveData'].value
        for i in range(241):
            t = T * i / 240
            got = granim.quat_euler_small(granim.sample_quat_curve(v, t))
            want = fn(t)
            worst = max(worst, max(abs(a - b_) for a, b_ in zip(got, want)))
    assert worst < 0.25, 'motion curves off by %.2f degrees' % worst
    print('  animation check: %d tracks, %d moving, worst error %.3f deg over the %.0f s loop' % (
        len(tracks), len(motions), worst, T))


def verify_positions(path, name, bones, positions, T):
    """Read the written position curves back (D3K8uC8u, decoded with puffs.evaluate): each moving bone follows rest
    offset + positions[bone](t) within 2 % of its travel."""
    import puffs
    r = gr2.read(path).root()
    tg = [tg for tg in r['TrackGroups'] if tg['Name'] == name + '_Eye'][0]
    tracks = {t['Name']: t for t in tg['TransformTracks']}
    local = {b[0]: b[3] for b in bones}
    worst, travel = 0.0, 0.0
    for bn, fn in positions.items():
        v = tracks[bn]['PositionCurve']['CurveData'].value
        for i in range(201):
            t = T * i / 200
            got = puffs.evaluate(v, T, t)
            want = [local[bn][j] + d for j, d in enumerate(fn(t))]
            worst = max(worst, max(abs(a - b_) for a, b_ in zip(got, want)))
            travel = max(travel, max(abs(d) for d in fn(t)))
    assert worst < 0.02 * travel + 1e-3, 'position curves off by %.3f (travel %.3f)' % (worst, travel)
    print('  position check: %d moving bones, travel %.2f file units, worst error %.4f' % (len(positions), travel,
                                                                                            worst))


def build_statics(lm, mod, do_preview=True):
    """A landmark of several STATIC models (module STATIC_PARTS = [(suffix, build fn, texture px)]; the first part
    is the module's build()): one model and texture per part, no animation (lmodel.write_static_models).
    Smaug's Lair (2026-11-26): the skinned model never drew there, the static one always did."""
    import lmodel
    t0 = time.time()
    name = lm['model']
    seed = zlib.crc32(name.encode()) & 0xffff
    k = 1.0 / lm['scale']
    env = envelope(lm)
    parts, files, imgs, tex = [], [name + '.gr2'], [], ['Generic_Grey_8.dds']
    for i, (suffix, fn, ppx) in enumerate(mod.STATIC_PARTS):
        res = _bake_part(fn, seed + i, ppx, getattr(mod, 'PART_AO', 32))
        tname = name if i == 0 else '%s_%d' % (name, i + 1)
        dn, sn = _textures(res, tname, ppx, ppx // 2)
        check_envelope('%s (%s)' % (name, suffix), res.verts, res.tris, env)
        parts.append(dict(verts=_model_units(res.verts, k), tris=res.tris, diffuse=dn, sref=sn))
        files += [dn, sn]
        tex += [dn, sn]
        imgs.append((res, dn))
        print('%-20s static part %-8s %6d verts %6d tris  %dpx' % (name, suffix, len(res.verts), len(res.tris), ppx))
    size = lmodel.write_static_models(OUT, name, parts)
    lmodel.write_fxsxml(os.path.join(OUT, name + '.fxsxml'), name + '.gr2', tex)
    files.append(name + '.fxsxml')
    for f_ in files:
        assert os.path.exists(os.path.join(OUT, f_)), f_
    json.dump({'files': sorted(set(files))}, open(manifest_path(lm), 'w'), indent=1)
    print('%-20s %d static models, gr2 %d bytes, bbox %s  (%.1fs)' % (
        name, len(parts), size, _bbox([v for r, _ in imgs for v in r.verts]), time.time() - t0))
    if do_preview:
        pv, pt, pims = [], [], []
        n = len(imgs)
        for j, (r, dn) in enumerate(imgs):
            o = len(pv)
            pv += [(v[0], v[1], v[2], v[3], ((j + v[4][0]) / n, v[4][1])) for v in r.verts]
            pt += [(a + o, b + o, c + o) for a, b, c in r.tris]
            pims.append(dds.decode_dxt3(os.path.join(OUT, dn)))
        H = max(im.shape[0] for im in pims)
        pimg = np.concatenate([np.repeat(np.repeat(im, H // im.shape[0], 0), H // im.shape[0], 1) for im in pims],
                              axis=1)
        hin, hout = blib.HEX_IN, blib.HEX_OUT
        pipeline.PREVIEW, pipeline.WORK = PREVIEW, WORK
        blib.HEX_IN, blib.HEX_OUT = env['hex_in'], env['hex_out']
        try:
            pipeline.preview(name, pv, pt, pimg, extra=getattr(mod, 'PREVIEW', ()))
        finally:
            blib.HEX_IN, blib.HEX_OUT = hin, hout


def build_one(lm, do_preview=True):
    t0 = time.time()
    name = lm['model']
    mod = importlib.import_module(lm['module'])
    importlib.reload(mod)
    if hasattr(mod, 'STATIC_PARTS'):
        return build_statics(lm, mod, do_preview)
    if hasattr(mod, 'SKIN_PARTS'):
        return build_skins(lm, mod, do_preview)
    seed = zlib.crc32(name.encode()) & 0xffff
    k = 1.0 / lm['scale']                       # world units -> model units at the WonderArtInfo fScale
    animated = lm.get('animated') and hasattr(mod, 'build_eye')
    files = []

    # the whole landmark as ONE static model: the proven form (and the envelope check of everything)
    args = lm.get('build_args', {})          # e.g. Moria's size variants (landmarks.py)
    baked = getattr(mod, 'BAKE', False)
    bake_px = getattr(mod, 'BAKE_PX', BAKED_DIFF)             # module override (Barad-dur v5: 2048)
    static_px = getattr(mod, 'STATIC_PX', BAKED_DIFF)     # a module may ask for a bigger static texture (Smaug: 2048)
    res = _make(lambda b: mod.build(b, **args), seed, baked, static_px) if not (animated and baked) else None
    env = envelope(lm)
    sname = name + '_Static' if animated else name
    cut = lm.get('tree_cut')
    glow_fx = None
    if res is not None:     # the whole landmark as one static model (skipped for baked animated models: their
        check_envelope(name, res.verts, res.tris, env)          # tower and Eye are baked and checked below)
        dn, sn = _textures(res, sname, *((static_px, static_px // 2) if baked else (GAME_DIFF, GAME_SREF)))
        size = civ5model.write_model(OUT, sname, _model_units(res.verts, k), res.tris, dn, sn, fx=(), wonder=True,
                                     hex_cut=False, tree_cut=cut * k if cut else None)
        files += [sname + '.gr2', dn, sn]
        print('%-20s tris %6d  verts %6d  gr2 %7d bytes  WORLD bbox %s  fScale %.2f  envelope OK' % (
            sname, len(res.tris), len(res.verts), size, _bbox(res.verts), lm['scale']))
        preview_res, preview_dn = res, dn
    if not animated:
        files.append(name + '.fxsxml')
    else:
        if res is not None:
            os.remove(os.path.join(OUT, sname + '.fxsxml'))  # the T1 variant gets its own .fxsxml below
        import beam
        import lmodel
        # the tower without the Eye, and the Eye alone (its own small texture); baked models bake both
        extras = []
        if baked:
            import bake
            pipeline.reset()
            blib.SEG[0] = blib.FILL[0] = 1.0
            bt = blib.Builder(seed=seed)
            mod.build(bt, eye=False)
            tower = bake.process(bt, px=bake_px)
            tdn, tsn = _textures(tower, name, bake_px, bake_px // 2)
            pipeline.reset()
            blib.SEG[0] = blib.FILL[0] = 1.0
            be = blib.Builder(seed=seed)
            mod.build_eye(be)
            epx = getattr(mod, 'EYE_PX', 512)          # Moria v4: the skinned part holds most of the model: 2048
            eye = bake.process(be, px=epx, ao_samples=getattr(mod, 'EYE_AO', 4))
            edn, esn = _textures(eye, name + '_Eye', epx, epx // 2)
            if hasattr(mod, 'PIVOT_MATS'):          # only these materials move with eyepivot; the rest stays still
                eye.still = [m_ not in mod.PIVOT_MATS for m_ in eye.vmat]
            for i_, (xsuf, xfn, xpx) in enumerate(getattr(mod, 'EXTRA_STATICS', ())):   # the Balrog: more static
                xr = _bake_part(xfn, seed + 11 + i_, xpx, getattr(mod, 'PART_AO', 32))      # models (own textures)
                xdn, xsn = _textures(xr, '%s_%d' % (name, i_ + 2), xpx, xpx // 2)
                check_envelope('%s (%s)' % (name, xsuf), xr.verts, xr.tris, env)
                print('%-20s extra static %-8s %6d verts %6d tris  %dpx' % (name, xsuf, len(xr.verts), len(xr.tris), xpx))
                extras.append((xr, xdn, xsn))
        else:
            tower = _make(lambda b: mod.build(b, eye=False), seed)
            tdn, tsn = _textures(tower, name)
            eye = _make(mod.build_eye, seed)
            edn, esn = _textures(eye, name + '_Eye', 256, 128)
        print('%-20s parts: static %d verts, skinned %d verts (limit %d each)' % (
            name, len(tower.verts), len(eye.verts), env['max_verts']))
        for part, r in (('tower', tower), ('eye', eye)):
            assert len(r.verts) <= env['max_verts'] and len(r.tris) <= env['max_tris'], (part, len(r.verts))
        check_envelope(name + ' (tower)', tower.verts, tower.tris, env)
        check_envelope(name + ' (eye)', eye.verts, eye.tris, env)
        print('%-20s baked tower: %d verts %d tris %spx, Eye: %d verts, WORLD bbox %s' % (
            name, len(tower.verts), len(tower.tris), bake_px if baked else GAME_DIFF, len(eye.verts),
            _bbox(tower.verts + eye.verts)))
        if res is None:
            preview_res, preview_dn = tower, tdn
        rig_raw = mod.rig()     # (bone, parent, position, effect key[, trigger times]): times = timed one-shot effects
        rig = [tuple(r[:4]) for r in rig_raw]
        times = {r[0]: r[4] for r in rig_raw if len(r) > 4 and r[4]}
        pivot = tuple(c * k for c in mod.EYE_C)
        bones = [(bn_, parent, tuple(c * k for c in pos)) for bn_, parent, pos, _ in rig]
        size, bone_list = lmodel.write_building(
            OUT, name, dict(verts=_model_units(tower.verts, k), tris=tower.tris, diffuse=tdn, sref=tsn),
            eye=dict(verts=_model_units(eye.verts, k), tris=eye.tris, diffuse=edn, sref=esn,
                     still=getattr(eye, 'still', None)),
            rig=dict(pivot=pivot, bones=bones),
            extra_statics=[dict(verts=_model_units(xr.verts, k), tris=xr.tris, diffuse=xdn, sref=xsn)
                           for xr, xdn, xsn in extras])
        xnames = ['%s_%d' % (name, i_ + 2) for i_ in range(len(extras))]
        idle, curve = lmodel.write_idle(OUT, name, bone_list, mod.GAZE, extra_models=xnames)
        verify_animation(os.path.join(OUT, idle), name, bone_list, mod.GAZE, extra_models=xnames)
        # effects
        from landmarks import EFFECTS, BEAM_TILT
        fire = []
        for bn_, _, _, key in rig:
            if key and key != 'EYE_BEAM':
                if bn_ in times:        # one-shot bursts at these seconds of the idle loop (like stock cannon smoke)
                    fire += [(bn_, EFFECTS[key]['name']) + (tuple(t_) if isinstance(t_, (tuple, list)) else (t_, 0))
                             for t_ in times[bn_]]          # (time, duration); a bare time = duration 0
                else:
                    fire.append((bn_, EFFECTS[key]['name']))
        beam_trig = [(bn_, EFFECTS[key]['name']) for bn_, _, _, key in rig if key == 'EYE_BEAM']
        trig_full, trig_fire = 'FX_Triggers_%s.ftsxml' % name, 'FX_Triggers_%s_Fire.ftsxml' % name
        hold = max(10.0, mod.GAZE['T'])     # lasting effects span the whole idle loop
        lmodel.write_triggers(os.path.join(OUT, trig_full), fire + beam_trig, hold)
        lmodel.write_triggers(os.path.join(OUT, trig_fire), fire, hold)
        if beam_trig:                       # only the Eye has the beam (it follows that model's GAZE)
            files += beam.write(OUT, mod.GAZE, getattr(mod, 'BEAM_TILT', BEAM_TILT))
        glow_fx = None
        if any(key in GLOW_KEYS for _, _, _, key in rig):     # a still, additive glowing picture (glow.py)
            import glow
            glow_fx = mod.glow_effect(k)
            files += glow.write(OUT, **glow_fx)
        if hasattr(mod, 'model_effects'):    # further animated model effects of the module (Bag End: the pipe puffs)
            files += mod.model_effects(OUT, k)
        ename = name + '_Eye'
        tex = ['Generic_Grey_8.dds', tdn, tsn] + [t_ for _, xdn, xsn in extras for t_ in (xdn, xsn)] + [edn, esn]
        fx_bones = [b_[0] for b_ in rig if b_[3]]
        fire_bones = [b_[0] for b_ in rig if b_[3] and b_[3] != 'EYE_BEAM']
        assert len(bone_list) <= 32, 'skinned part: at most 32 bones (SkinBoneCount)'
        W = lmodel.write_fxsxml
        W(os.path.join(OUT, name + '.fxsxml'), name + '.gr2', tex, animation=idle, triggers_file=trig_full,
          trigger_model=ename, bones=fx_bones, decision_tree=lmodel.ANIMATED_DT)                       # full
        if res is not None:
            W(os.path.join(OUT, name + '_T1.fxsxml'), sname + '.gr2', ['Generic_Grey_8.dds', dn, sn])  # static
        W(os.path.join(OUT, name + '_T2.fxsxml'), name + '.gr2', tex, animation=idle,
          decision_tree=lmodel.ANIMATED_DT)                                                             # + animation
        W(os.path.join(OUT, name + '_T3.fxsxml'), name + '.gr2', tex, animation=idle, triggers_file=trig_fire,
          trigger_model=ename, bones=fire_bones, decision_tree=lmodel.ANIMATED_DT)                     # + fire
        files += [t_ for _, xdn, xsn in extras for t_ in (xdn, xsn)]
        files += [name + '.gr2', idle, tdn, tsn, edn, esn, trig_full, trig_fire,
                  name + '.fxsxml', name + '_T2.fxsxml', name + '_T3.fxsxml'] + (
                     [name + '_T1.fxsxml'] if res is not None else [])
        print('%-20s animated: tower %d verts, Eye %d verts + %d bones, gaze loop %.1f s, %d effects  (%.1fs)' % (
            name, len(tower.verts), len(eye.verts), len(bone_list), mod.GAZE['T'], len(fire + beam_trig),
            time.time() - t0))
    for f_ in files:
        assert os.path.exists(os.path.join(OUT, f_)), f_
    json.dump({'files': sorted(set(files))}, open(manifest_path(lm), 'w'), indent=1)
    if do_preview:
        # preview in world units, with the true city hexagon (and its neighbours) drawn on the ground
        hin, hout = blib.HEX_IN, blib.HEX_OUT
        pipeline.PREVIEW, pipeline.WORK = PREVIEW, WORK
        # the hex grid drawn in the preview: the real tiles when the envelope is wider than a tile (Bag End v12)
        ph = env.get('preview_hex')
        blib.HEX_IN, blib.HEX_OUT = (ph, ph / 0.8660254) if ph else (env['hex_in'], env['hex_out'])
        try:
            overlays = []
            if animated and glow_fx:        # the additive glow, at its bone, in in-game units
                gpos = next(r[2] for r in mod.rig() if r[3] in GLOW_KEYS)
                for q in glow_fx['quads']:
                    x0, x1, z0, z1, y = q[:5]
                    u0, u1, vb0, vt0 = q[5:9] if len(q) >= 9 else (0.0, 1.0, 1.0, 0.0)
                    P = [(gpos[0] + x / k, gpos[1] + y / k, gpos[2] + z / k) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]
                    overlays.append((P, [(0, 1, 2, 3)], [(u0, vb0), (u1, vb0), (u1, vt0), (u0, vt0)],
                                     dds.decode_dxt3(os.path.join(OUT, glow_fx['name'] + '_DIFF.dds'))))
            if animated and hasattr(mod, 'preview_overlays'):   # e.g. Bag End's puffs, frozen mid-puff
                overlays += mod.preview_overlays(OUT)
            pv, pt, pimg = preview_res.verts, preview_res.tris, dds.decode_dxt3(os.path.join(OUT, preview_dn))
            if animated and baked and extras:
                # every part side by side: the static part, the extra statics, the skinned part
                parts_ = [(tower, tdn)] + [(xr, xdn) for xr, xdn, _ in extras] + [(eye, edn)]
                n_ = len(parts_)
                pv, pt, pims = [], [], []
                for j_, (r_, dn_) in enumerate(parts_):
                    o_ = len(pv)
                    pv += [(v[0], v[1], v[2], v[3], ((j_ + v[4][0]) / n_, v[4][1])) for v in r_.verts]
                    pt += [(a + o_, b_ + o_, c + o_) for a, b_, c in r_.tris]
                    pims.append(dds.decode_dxt3(os.path.join(OUT, dn_)))
                H_ = max(im.shape[0] for im in pims)
                pimg = np.concatenate([np.repeat(np.repeat(im, H_ // im.shape[0], 0), H_ // im.shape[0], 1)
                                       for im in pims], axis=1)
            elif animated and baked and hasattr(mod, 'PIVOT_MATS'):
                # the skinned part holds half the landmark: show both parts together (textures side by side)
                eimg = dds.decode_dxt3(os.path.join(OUT, edn))
                if eimg.shape == pimg.shape:
                    pv = [(v[0], v[1], v[2], v[3], (v[4][0] / 2, v[4][1])) for v in tower.verts] + \
                         [(v[0], v[1], v[2], v[3], (0.5 + v[4][0] / 2, v[4][1])) for v in eye.verts]
                    nt_ = len(tower.verts)
                    pt = list(tower.tris) + [(a + nt_, b + nt_, c + nt_) for a, b, c in eye.tris]
                    pimg = np.concatenate([pimg, eimg], axis=1)
            pipeline.preview(name, pv, pt, pimg, extra=getattr(mod, 'PREVIEW', ()), overlays=overlays)
            if animated and baked:      # the Eye on its own (its own texture), seen from the game's angle
                pipeline.preview(name + '_Eye', eye.verts, eye.tris, dds.decode_dxt3(os.path.join(OUT, edn)),
                                 extra=getattr(mod, 'PREVIEW_EYE', ()))
        finally:
            blib.HEX_IN, blib.HEX_OUT = hin, hout


def verify_animation(path, name, bones, gaze, extra_models=()):
    """Read the written idle animation back: track groups = models, tracks = bones (sorted), and the
    decoded gaze curve follows gaze['fn'] (within 3 degrees; the curve is a smoothed fit)."""
    import granim
    r = gr2.read(path).root()
    tgs = {tg['Name']: tg for tg in r['TrackGroups']}
    assert set(tgs) == {'Tree cut', name, name + '_Eye'} | set(extra_models), set(tgs)
    tracks = [t['Name'] for t in tgs[name + '_Eye']['TransformTracks']]
    assert tracks == sorted(b[0] for b in bones), tracks
    t = [t for t in tgs[name + '_Eye']['TransformTracks'] if t['Name'] == 'eyepivot'][0]
    v = t['OrientationCurve']['CurveData'].value
    kc = [x['UInt16'] for x in v['KnotsControls']]
    knots, quats = granim.decode_curve(kc, v['OneOverKnotScale'], v['ScaleOffsetTableEntries'])
    degs = [granim.quat_yaw_deg(q) for q in quats]
    T = gaze['T']
    worst = max(abs(granim.evaluate(degs, T, T * i / 240) - gaze['fn'](T * i / 240)) for i in range(241))
    pos = t['PositionCurve']['CurveData'].value['Controls']
    assert worst < 3.0, 'gaze curve off by %.1f degrees' % worst
    print('  animation check: %d track groups, eye tracks %s, gaze error max %.2f deg, pivot at %s' % (
        len(tgs), tracks, worst, [round(x, 1) for x in pos]))


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    names = [a for a in argv if not a.startswith('--')]
    for d in (OUT, PREVIEW, WORK):
        os.makedirs(d, exist_ok=True)
    for lm in (ALL_LANDMARKS if names else LANDMARKS):      # named modules: also rows not enabled
        if names and lm['module'] not in names:
            continue
        if lm.get('art_of'):                    # shows another row's files: nothing of its own to build
            continue
        build_one(lm, '--no-preview' not in argv)


if __name__ == '__main__':
    main()
