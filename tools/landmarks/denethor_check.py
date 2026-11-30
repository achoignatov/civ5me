"""Checks and quick looks for Denethor's motion (no Blender): run with build/venv/bin/python.

  build/venv/bin/python tools/landmarks/denethor_check.py [--decoded] [--sheet t0,t1,n] [--out name]

Measures, over the whole loop at 240 Hz (from the motion itself, or with --decoded from the WRITTEN idle animation,
curves decoded as the game stores them):
  * foot slip: how far each planted foot's pivot (heel while striking, the whole foot when flat, the ball while
    the heel rises) moves during its stance; the toes' tips while the heel rises;
  * reach: the leg's hip-ankle distance / its length (1.0 = locked straight: the IK could not reach);
  * the soles against the ground (penetration while swinging, height while planted);
  * knee and elbow angles (a knee bending backwards, an elbow past straight);
and draws stick-figure contact sheets (side view following him, and the game's camera) for a first look.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402

import denethor as dn  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
ENV = os.path.join(ROOT, 'build', 'landmarks', 'work', 'denethor_env.npz')
OUTD = os.path.join(ROOT, 'build', 'landmarks', 'denethor')

LINKS = [('hips', 'spine'), ('spine', 'chest'), ('chest', 'neck'), ('neck', 'head'), ('head', 'TOP')] + \
    [(a + s, b + s) for s in ('_l', '_r') for a, b in (('chest', 'uarm'), ('uarm', 'farm'),
                                                       ('farm', 'HAND'), ('hips', 'thigh'),
                                                       ('thigh', 'shin'), ('shin', 'foot'), ('foot', 'toe'),
                                                       ('toe', 'TIP'), ('foot', 'HEEL'))]


def joints(P, L):
    W, R = dn.fk(P - dn.REST['hips'], L)
    J = dict(W)
    J['TOP'] = W['head'] + R['head'] @ (dn.HEAD_TOP - dn.REST['head'])
    for s in 'lr':
        J['hand_end_' + s] = W['farm_' + s] + R['farm_' + s] @ (dn.REST['hand_' + s] - dn.REST['farm_' + s] +
                                                               dn.ARM_DIR[s] * dn.HAND_LEN)
        J['tip_' + s] = W['toe_' + s] + R['toe_' + s] @ dn.TIP_PT
        J['heel_' + s] = W['foot_' + s] + R['foot_' + s] @ dn.HEEL_PT
        J['ball_' + s] = W['foot_' + s] + R['foot_' + s] @ dn.BALL_PT
    return J, W, R


def link_pts(J, a, b):
    def get(n):
        if n.startswith('chest_'):
            return J['chest']
        if n.startswith('hips_'):
            return J['hips']
        base, _, s = n.partition('_')
        m = {'HAND': 'hand_end_', 'TIP': 'tip_', 'HEEL': 'heel_'}
        if base in m:
            return J[m[base] + s]
        return J[n]
    return get(a), get(b)


class Decoded:
    """Poses from the written idle animation (curves decoded as the game stores them, curvefit's decoders)."""

    def __init__(self, idle_path, name, fps=240):
        sys.path.insert(0, os.path.join(HERE, '..', 'capitals'))
        import gr2
        import curvefit
        r = gr2.read(idle_path).root()
        self.T = float(r['Animations'][0]['Duration'])
        tg = [g for g in r['TrackGroups'] if g['Name'] == name + '_Eye'][0]
        tr = {t['Name']: t for t in tg['TransformTracks']}
        self.fps = fps
        ts = np.arange(0, int(round(self.T * fps))) / fps
        self.pos = {b: curvefit.PosTrack(tr[b]['PositionCurve']['CurveData'].value).at(ts) for b in ('mover', 'hips')}
        A = None
        self.rot = {}
        for b in dn.BODY:
            qt = curvefit.QuatTrack(tr[b]['OrientationCurve']['CurveData'].value)
            if A is None:
                A = qt.matrix(ts)
            self.rot[b] = qt.at(A)

    def pose(self, t, k=4.0):
        i = int(round(t * self.fps)) % len(self.pos['mover'])
        P = (self.pos['mover'][i] + self.pos['hips'][i]) / k
        return P, {b: dn.quat_mat(self.rot[b][i]) for b in dn.BODY}


def measure(src, motion, fps=240):
    T = dn.LOOP
    ts = np.arange(0, T, 1.0 / fps)
    rec = []
    for t in ts:
        P, L = src.pose(t)
        J, W, R = joints(P, L)
        rec.append((t, J, W, R))
    report = {}
    # foot slip per stance
    slips = []
    for st in motion.steps:
        if st.t1 <= 0 or st.t0 >= T:
            continue
        s = st.side
        seg = [(t, J) for t, J, _, _ in rec if st.t0 + 1e-6 <= t <= st.t1 - 1e-6]
        if len(seg) < 3:
            continue
        ph = {'strike': [], 'flat': [], 'rise': []}
        for t, J in seg:
            if t < st.t_flat:
                ph['strike'].append(J['heel_' + s])
            elif t < st.t_rise:
                ph['flat'].append((J['heel_' + s], J['ball_' + s]))
            else:
                ph['rise'].append((J['ball_' + s], J['tip_' + s]))
        worst = 0.0
        if ph['strike']:
            a = np.array(ph['strike'])
            worst = max(worst, float(np.max(np.linalg.norm(a - st.heel, axis=1))))
        if ph['flat']:
            a = np.array([x[0] for x in ph['flat']])
            b = np.array([x[1] for x in ph['flat']])
            worst = max(worst, float(np.max(np.linalg.norm(a - st.heel, axis=1))),
                        float(np.max(np.linalg.norm(b - st.ball, axis=1))))
        if ph['rise']:
            a = np.array([x[0] for x in ph['rise']])
            worst = max(worst, float(np.max(np.linalg.norm(a - st.ball, axis=1))))
        slips.append((st.k, s, worst))
    report['slip'] = slips
    # knee / elbow angles, reach, sole vs ground
    kne, elb, pen = [], [], []
    for t, J, W, R in rec:
        for s in 'lr':
            th = J['shin_' + s] - J['thigh_' + s]
            sh = J['foot_' + s] - J['shin_' + s]
            ang = math.degrees(math.acos(np.clip(th @ sh / np.linalg.norm(th) / np.linalg.norm(sh), -1, 1)))
            # sign: knee should bend backwards (shin behind the thigh's line, seen from the side of the hinge)
            hinge = R['thigh_' + s] @ np.array([-1.0, 0, 0])
            sgn = np.sign(np.cross(th, sh) @ hinge)
            kne.append((t, s, ang * (1 if sgn >= 0 else -1)))
            ua = J['farm_' + s] - J['uarm_' + s]
            fa = J['hand_end_' + s] - J['farm_' + s]
            elb.append((t, s, math.degrees(math.acos(np.clip(ua @ fa / np.linalg.norm(ua) / np.linalg.norm(fa),
                                                                -1, 1)))))
            if t < motion.t_TO:
                for nm in ('heel_', 'ball_', 'tip_'):
                    p = J[nm + s]
                    g = motion.gh(p[0], p[1])
                    pen.append((t, s, nm, p[2] - g))
    report['knee'] = kne
    report['elbow'] = elb
    report['pen'] = pen
    return rec, report


def summary(rec, rep, motion):
    sl = rep['slip']
    print('foot slip per stance (units; his height %.1f):' % dn.H)
    print('  ' + ', '.join('%d%s %.3f' % (k, s, w) for k, s, w in sl))
    print('  worst %.4f' % max(w for _, _, w in sl))
    kn = rep['knee']
    print('knee bend %.0f..%.0f deg (negative = hyperextended)' % (min(k[2] for k in kn), max(k[2] for k in kn)))
    el = rep['elbow']
    print('elbow bend %.0f..%.0f deg' % (min(e[2] for e in el), max(e[2] for e in el)))
    pen = rep['pen']
    worst = min(pen, key=lambda x: x[3])
    print('lowest sole point vs ground during the run: %.3f (t %.2f %s %s)' % (worst[3], worst[0], worst[1],
                                                                             worst[2]))
    under = [p for p in pen if p[3] < -0.02]
    if under:
        ts = sorted({round(p[0], 2) for p in under})
        print('  under the ground (< -0.02) at %d samples, times %s' % (len(under), ts[:12]))


def draw_sheet(rec, motion, times, path, view='side', size=(360, 360), cols=8):
    from PIL import Image, ImageDraw
    ims = []
    for tq in times:
        i = int(round(tq * 240)) % len(rec)
        t, J, W, R = rec[i]
        im = Image.new('RGB', size, (238, 236, 230))
        d = ImageDraw.Draw(im)
        c = J['hips']
        if view == 'side':                     # looking along +X (from his left when running south): y right
            sc = size[1] / (dn.H * 1.6)

            def pr(p):
                return (size[0] / 2 + (p[1] - c[1]) * sc, size[1] * 0.55 - (p[2] - c[2]) * sc)
            # ground profile under him
            ys = np.linspace(c[1] - 4, c[1] + 4, 120)
            gz = [motion.gh(c[0], y) for y in ys]
            d.line([pr((c[0], y, z)) for y, z in zip(ys, gz)], fill=(120, 110, 90), width=2)
        elif view == 'front':                  # from the south (the camera's side), x right
            sc = size[1] / (dn.H * 1.6)

            def pr(p):
                return (size[0] / 2 + (p[0] - c[0]) * sc, size[1] * 0.55 - (p[2] - c[2]) * sc)
        else:                                  # the game's camera (elevation 47 deg from the south), whole fall
            sc = size[1] / 110.0
            e = math.radians(47)

            def pr(p):
                y2 = p[2] * math.cos(e) + p[1] * math.sin(e)
                return (size[0] / 2 + p[0] * sc * 3, size[1] * 0.95 - (y2 + 10) * sc)
        for a, b in LINKS:
            pa, pb = link_pts(J, a, b)
            col = (200, 40, 30) if a.endswith('_l') or b.endswith('_l') else (
                (30, 60, 200) if a.endswith('_r') or b.endswith('_r') else (20, 20, 20))
            d.line([pr(pa), pr(pb)], fill=col, width=3)
        d.text((4, 4), 't=%.2f' % t, fill=(0, 0, 0))
        ims.append(im)
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * size[0], rows * size[1]), (255, 255, 255))
    for k, im in enumerate(ims):
        sheet.paste(im, ((k % cols) * size[0], (k // cols) * size[1]))
    sheet.save(path)
    return path


def main():
    argv = sys.argv[1:]

    def opt(k, d):
        return argv[argv.index(k) + 1] if k in argv else d
    motion = dn.build(ENV)
    if '--decoded' in argv:
        src = Decoded(opt('--idle', os.path.join(ROOT, 'build', 'landmarks', 'out', 'MEC_LM_MinasTirith_Idle.gr2')),
                      'MEC_LM_MinasTirith')
    else:
        src = motion
    rec, rep = measure(src, motion)
    summary(rec, rep, motion)
    fall_clearance(rec, motion)
    os.makedirs(OUTD, exist_ok=True)
    tag = opt('--out', 'check')
    a, b, n = (float(x) for x in opt('--sheet', '0.0,1.0,24').split(','))
    times = list(np.linspace(a, b, int(n)))
    for v in opt('--views', 'side,front').split(','):
        print(draw_sheet(rec, motion, times, os.path.join(OUTD, '%s_%s.png' % (tag, v)), view=v))



# --------------------------------------------------------------------------------------------- the prow's rock
_R6, _PR1, _KEEL_R0, _ZT0, _FLARE = 9.0, 28.6, 27.0, 6.5, 0.03
_PR0 = _R6 - 0.8


def _hw_top(r):
    t = min(1.0, max(0.0, (r - _PR0) / (_PR1 - _PR0)))
    return 0.3 + 4.7 * (1.0 - t) ** 0.85


def _keel_z(r):
    if r <= _KEEL_R0:
        return -1e9
    u = min(1.0, (r - _KEEL_R0) / (_PR1 - _KEEL_R0))
    return _ZT0 + (dn.ZC - _ZT0) * u ** (1 / 0.7)


def prow_depth(p, bulge=0.9):
    """How deep a point is inside the prow (minas_tirith.in_prow, widened by the sides' rock bulges): > 0 = inside."""
    x, y, z = p
    r = math.hypot(x, y)
    if y > 0 or z > dn.ZC or r < _PR0:
        return -1.0
    hw = _hw_top(r) + _FLARE * max(0.0, dn.ZC - z) + bulge * min(1.0, max(0.0, (dn.ZC - z - 1.4) / 5.0))
    return min(hw - abs(x), (_PR1 - r) if r > _PR1 - 0.5 else 1.0, z - _keel_z(r))


def fall_clearance(rec, motion):
    worst = (-9, None)
    hits = []
    for t, J, W, R in rec:
        if not (motion.t_TO + 0.05 < t < motion.t_hidden):
            continue
        for a, b in LINKS:
            pa, pb = link_pts(J, a, b)
            for u in np.linspace(0, 1, 5):
                p = pa + (pb - pa) * u
                dpt = prow_depth(p)
                if dpt > worst[0]:
                    worst = (dpt, (round(t, 2), a, b, np.round(p, 2)))
                if dpt > 0:
                    hits.append(round(t, 2))
    roof = [(round(t, 2), a) for t, J, W, R in rec if motion.t_TO < t < motion.t_hidden
            for a, b in LINKS for p in link_pts(J, a, b) if p[1] < -30.3 and p[2] < 14.3 and abs(p[0]) < 3.0]
    print('fall vs the gatehouse roof (before he is hidden): %d samples %s' % (len(roof), roof[:6]))
    print('fall vs the prow: deepest %.3f at %s; inside at %d samples %s' % (worst[0], worst[1], len(hits),
                                                                         sorted(set(hits))[:10]))


if __name__ == '__main__':
    main()
