"""Denethor's body for Minas Tirith's skinned part (2026-11-30): sculpted in signed distance fields round the skeleton
of tools/landmarks/denethor.py, in its rest pose (an A-pose, facing -Y), at denethor.BIND (hidden inside the city:
if the animation ever failed to play, nothing would show).

Anatomy after the usual canon (8 heads tall, 1.8 m at his scale): pelvis, abdomen, ribcage, pectorals, shoulder
girdle, deltoids, tapering limbs with calves and knees, hands, a head with brow, nose and jaw. The Steward's dress
of the film (Return of the King, the pyre): a long dark tunic, belted, to mid-thigh, sleeves to the wrist, dark
trousers and boots, long grey hair to the shoulders. All of it charred and burning (the bake's lava crust: glowing
seams on black). The flames themselves are shader fire on bones (minas_tirith.model_effects).
"""
import math

import numpy as np

import blib
import denethor as dn
import sdf
from blib import material, hexcol as h

H = dn.H
STEP = 0.0062 * H
TARGET_TRIS = 7600


def palette():
    crust = dict(cold=h('0b0807'), warm=h('ff6a14'), core=h('ffd27a'), halo_color=h('6e1a06'))
    material('dRobe', h('17120f'), h('231b16'), spec=0.18, refl=12)
    blib.PALETTE['dRobe'].update(scale=0.05, cavity=0.7, lava=dict(crust, scale=0.16, width=0.018, hot=0.55,
                                                                   mask_scale=0.05, halo=0.35, warp=0.6,
                                                                   fine=(0.25, 0.04, 0.15), bump=0.25))
    material('dSkin', h('3b231a'), h('4a2c20'), spec=0.25, refl=18)
    blib.PALETTE['dSkin'].update(scale=0.05, cavity=0.8, lava=dict(crust, scale=0.13, width=0.016, hot=0.6,
                                                                   mask_scale=0.04, halo=0.3, warp=0.5,
                                                                   fine=(0.2, 0.04, 0.1), bump=0.15))
    for nm in ('dSkirt', 'dSleeve'):                     # the same burning cloth (own names: the skin weights)
        material(nm, h('17120f'), h('231b16'), spec=0.18, refl=12)
        blib.PALETTE[nm].update(dict(blib.PALETTE['dRobe']))
    material('dHair', h('8d8780'), h('6f6963'), spec=0.3, refl=20)
    blib.PALETTE['dHair'].update(scale=0.04, cavity=0.6)
    material('dLegs', h('1c1613'), h('261d18'), spec=0.2, refl=12)
    blib.PALETTE['dLegs'].update(scale=0.05, cavity=0.7, lava=dict(crust, scale=0.15, width=0.017, hot=0.58,
                                                                   mask_scale=0.05, halo=0.3, warp=0.6,
                                                                   fine=(0.25, 0.04, 0.12), bump=0.2))
    material('dBoot', h('120e0c'), h('1d1714'), spec=0.35, refl=25)
    blib.PALETTE['dBoot'].update(scale=0.05, cavity=0.7)
    material('dBelt', h('2a1d14'), h('3a2a1c'), spec=0.4, refl=30)


def J(name):
    return dn.REST[name] / H


def _ell(c, r, R=None):
    return sdf.ellipsoid(np.asarray(c) * H, np.asarray(r) * H, R)


def _cone(a, b, ra, rb):
    return sdf.cone(np.asarray(a) * H, np.asarray(b) * H, ra * H, rb * H)


def sculpt():
    """The body as a signed distance field in FIGURE coordinates (feet at the origin), meshed; returns (V, F) in
    units (not yet at BIND)."""
    lo = np.array([-0.42, -0.2, -0.01]) * H
    hi = np.array([0.42, 0.2, 1.04]) * H
    F = sdf.Field(lo, hi, STEP, far=0.06 * H)
    k = 0.009 * H                               # blend radius
    # trunk (under the tunic: the cloth is a few hundredths thicker)
    F.add(_ell((0, 0.008, 0.54), (0.082, 0.058, 0.058)), k)                    # pelvis
    F.add(_ell((0, 0.024, 0.515), (0.074, 0.05, 0.05)), k)                    # buttocks
    F.add(_ell((0, -0.002, 0.615), (0.078, 0.056, 0.07)), k)                  # abdomen / waist
    F.add(_ell((0, 0.006, 0.71), (0.1, 0.066, 0.095)), k)                    # ribcage
    F.add(_ell((0, -0.02, 0.745), (0.09, 0.046, 0.055)), k)                  # pectorals
    F.add(_ell((0, 0.03, 0.75), (0.095, 0.038, 0.075)), k)                    # back, scapulae
    for sx in (-1, 1):                                                         # trapezius: neck to shoulder
        F.add(_cone((sx * 0.02, 0.014, 0.83), (sx * 0.1, 0.008, 0.8), 0.036, 0.034), 0.02 * H)
    # neck and head
    F.add(_cone((0, 0.016, 0.80), (0, 0.008, 0.89), 0.033, 0.03), 0.01 * H)
    F.add(_ell((0, 0.01, 0.944), (0.049, 0.058, 0.058)), 0.008 * H)          # cranium
    F.add(_ell((0, -0.016, 0.912), (0.04, 0.04, 0.048)), 0.01 * H)           # face and jaw
    F.add(_ell((0, -0.05, 0.926), (0.008, 0.015, 0.017)), 0.005 * H)         # nose
    F.add(_ell((0, -0.042, 0.95), (0.038, 0.011, 0.009)), 0.006 * H)         # the brow
    F.add(_ell((0, -0.03, 0.882), (0.019, 0.018, 0.012)), 0.006 * H)         # chin
    for sx in (-1, 1):
        F.add(_ell((sx * 0.048, 0.004, 0.925), (0.007, 0.012, 0.017)), 0.004 * H)  # ears
        F.sub(_ell((sx * 0.018, -0.046, 0.935), (0.012, 0.01, 0.007)), 0.004 * H)  # eye sockets
    # hair: long, grey, close to the skull, falling behind to the shoulders
    F.add(_ell((0, 0.016, 0.95), (0.052, 0.061, 0.058)), 0.006 * H)
    F.add(sdf.rbox(np.array([0, 0.05, 0.885]) * H, np.array([0.046, 0.014, 0.06]) * H, rad=0.012 * H),
          0.02 * H)
    # arms (sleeves to the wrist), hands
    for s in 'lr':
        sx = 1 if s == 'l' else -1
        d = dn.ARM_DIR[s]
        sh, el, wr = J('uarm_' + s), J('farm_' + s), J('hand_' + s)
        F.add(_ell(sh + np.array([sx * 0.006, 0.0, -0.016]), (0.036, 0.04, 0.042)), k)     # deltoid
        F.add(_cone(sh, el, 0.037, 0.029), k)
        F.add(_ell(sh + 0.45 * (el - sh) + np.array([0, -0.006, 0]), (0.03, 0.033, 0.05)), k)   # biceps
        F.add(_cone(el, wr, 0.03, 0.021), k)
        F.add(_ell(el + 0.28 * (wr - el), (0.03, 0.03, 0.045)), 0.008 * H)                # forearm
        hand_c = wr + d * 0.045
        R = np.array(dn.swing_to(np.array([0, 0, -1.0]), d))
        F.add(_ell(hand_c, (0.011, 0.023, 0.046), R), 0.008 * H)                         # palm + fingers
        F.add(_ell(wr + d * 0.03 + np.array([0, -0.02, 0]), (0.008, 0.011, 0.02), R), 0.005 * H)  # thumb
        # legs: thighs, knees, calves, boots
        hp, kn, an, to = J('thigh_' + s), J('shin_' + s), J('foot_' + s), J('toe_' + s)
        F.add(_cone(hp + np.array([0, 0, 0.02]), kn, 0.066, 0.042), k)
        F.add(_ell(hp + 0.35 * (kn - hp) + np.array([sx * 0.006, -0.004, 0]), (0.06, 0.062, 0.09)), k)
        F.add(_ell(kn + np.array([0, -0.014, 0.0]), (0.035, 0.032, 0.034)), 0.008 * H)   # knee
        F.add(_cone(kn, an, 0.04, 0.03), k)
        F.add(_ell(kn + 0.3 * (an - kn) + np.array([0, 0.016, 0]), (0.037, 0.038, 0.075)), k)  # calf
        # boot: a shaft to mid-calf, the heel, the instep sloping down to the toes
        F.add(_cone(an + np.array([0, 0.004, -0.01]), an + np.array([0, 0.006, 0.13]), 0.036, 0.041), 0.006 * H)
        F.add(_ell(an + np.array([0, 0.022, -0.02]), (0.03, 0.032, 0.024)), 0.01 * H)     # heel
        F.add(_cone(an + np.array([0, -0.01, -0.012]), to + np.array([0, -0.004, -0.002]), 0.032, 0.022),
              0.012 * H)                                                                   # instep
        F.add(_ell(to + np.array([0, -0.028, -0.002]), (0.027, 0.036, 0.014)), 0.01 * H)  # toes
    # the robe on the trunk (the cloth over the chest, the back, the belly), a high collar and a broad sash; the
    # skirt and the sleeves are cloth shells of their own (robe_skirt, robe_sleeve: v2, 2026-11-30)
    F.add(_ell((0, 0.006, 0.62), (0.092, 0.07, 0.07)), 0.012 * H)
    F.add(_cone((0, 0.014, 0.795), (0, 0.012, 0.84), 0.05, 0.042), 0.012 * H)                # collar
    F.add(sdf.rbox(np.array([0, 0.006, 0.585]) * H, np.array([0.097, 0.075, 0.02]) * H, rad=0.012 * H),
          0.004 * H)                                                                       # sash
    F.intersect(sdf.rbox(np.array([0, 0, 0.6]) * H, np.array([0.5, 0.5, 0.6]) * H, rad=0.001))   # nothing below 0
    V, T = F.mesh()
    V, T = sdf.drop_small(V, T)
    V = sdf.smooth_mesh(V, T, iters=2, lam=0.5)
    return V, T


def material_of(p):
    """Material names for points p (N x 3, FIGURE units / H)."""
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    out = np.full(len(p), 'dRobe', dtype=object)
    r_tunic = np.hypot(x, y)
    legs = z < 0.42
    out[legs] = 'dLegs'
    out[z < 0.15] = 'dBoot'
    out[(np.abs(z - 0.585) < 0.019) & (r_tunic < 0.125)] = 'dBelt'
    head = z > 0.875
    face = head & (y < -0.012) & (z < 0.985)
    out[head] = 'dHair'
    out[face] = 'dSkin'
    out[(z > 0.86) & (z <= 0.875) & (y < 0.0)] = 'dSkin'          # throat
    # hands: beyond the wrists
    for s in 'lr':
        d = dn.ARM_DIR[s]
        wr = dn.REST['hand_' + s] / H
        along = (p - wr) @ d
        out[(along > -0.005) & (np.abs(x) > 0.15)] = 'dSkin'
    return out


def _shell(rings, closed=True, thick=0.007 * H):
    """A cloth shell from rings of points (outer surface, first ring = the attached edge): the inner surface offset
    inwards by the cloth's thickness, the free edge rolled over (a hem), the attached edge closed too. Returns
    (V, F) (quads). Both faces of the cloth are real geometry: the inside shows when the cloth swings open."""
    R = np.array(rings, float)                     # (m, n, 3)
    m, n, _ = R.shape
    c = R.mean(1, keepdims=True)
    inward = c - R
    inward /= np.linalg.norm(inward, axis=2, keepdims=True) + 1e-12
    Rin = R + inward * thick
    V = np.concatenate([R.reshape(-1, 3), Rin.reshape(-1, 3)])
    off = m * n
    F = []
    nn = n if closed else n - 1
    for i in range(m - 1):
        for j in range(nn):
            a, b_, c_, d = i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j
            F.append((a, d, c_, b_))                                  # outer (facing out)
            F.append((off + a, off + b_, off + c_, off + d))          # inner (facing in)
    for i in (0, m - 1):                                              # the edges: join outer and inner
        for j in range(nn):
            a, b_ = i * n + j, i * n + (j + 1) % n
            F.append((a, b_, off + b_, off + a) if i == m - 1 else (a, off + a, off + b_, b_))
    return V, F


def robe_skirt():
    """The skirt of the robe, from under the sash to mid-calf: an elliptical bell flaring down, hanging in folds
    that deepen towards the hem (13 round the body, drifting a little with the height), the hem itself uneven."""
    rings = []
    m, n = 26, 84
    z0, z1 = 0.592, SKIRT_HEM
    for i in range(m):
        u = i / (m - 1)
        z = z0 + (z1 - z0) * u
        rx_ = np.interp(u, [0, 0.12, 0.35, 1.0], [0.096, 0.112, 0.128, 0.172])
        ry_ = np.interp(u, [0, 0.12, 0.35, 1.0], [0.075, 0.088, 0.1, 0.142])
        amp = 0.002 + 0.016 * u ** 1.4
        ring = []
        for j in range(n):
            th = 2 * math.pi * j / n
            fold = amp * (math.sin(13 * th + 0.9 * u) + 0.35 * math.sin(7 * th + 2.1) * u)
            zz = z + (0.012 * math.sin(5 * th + 1.3) + 0.006 * math.sin(11 * th)) * u ** 3
            ring.append(((rx_ + fold) * math.sin(th), 0.006 - (ry_ + fold) * math.cos(th), zz))
        rings.append(ring)
    return _shell(rings)


SKIRT_HEM = dn.SKIRT_HEM_Z / H


def robe_sleeve(s):
    """A wide bell sleeve from the shoulder to past the wrist: it widens towards the cuff and hangs in folds."""
    d = dn.ARM_DIR[s]
    sh, wr = dn.REST['uarm_' + s] / H, dn.REST['hand_' + s] / H
    e1 = np.cross(d, np.array([0.0, -1.0, 0.0]))
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(d, e1)
    L = float(np.linalg.norm(wr - sh)) + 0.012
    rings = []
    m, n = 18, 36
    for i in range(m):
        u = i / (m - 1)
        cpt = sh + d * (L * u - 0.01)
        r = np.interp(u, [0, 0.45, 0.62, 1.0], [0.048, 0.044, 0.052, 0.082])
        amp = 0.0015 + 0.007 * u ** 1.5
        ring = []
        for j in range(n):
            th = 2 * math.pi * j / n
            rr = r + amp * math.sin(7 * th + 1.7 * u)
            sag = 0.012 * u ** 2 * max(0.0, -math.sin(th))            # the cuff's lower lip hangs a little
            ring.append(tuple(cpt + e1 * rr * math.cos(th) + e2 * rr * math.sin(th) - np.array([0, 0, sag])))
        rings.append(ring)
    return _shell(rings, thick=0.005 * H)


def build(b):
    """Into a blib Builder, at BIND (authoring units)."""
    palette()
    V, T = sculpt()
    Vd, Td = sdf.decimate(V, T, TARGET_TRIS, name='denethor')
    off = dn.BIND

    def mats(cen):
        return list(material_of((cen - off) / H))
    sdf.add_to_builder(b, Vd + off, Td, mats, hires=(V + off, T))
    nv = len(Vd)
    for name, (Vs, Fs) in [('dSkirt', robe_skirt())] + [('dSleeve', robe_sleeve(s_)) for s_ in 'lr']:
        Vw = Vs * H + off
        b.add([tuple(p) for p in Vw], Fs, name, smooth=True)
        tris = np.array([t for f in Fs for t in ((f[0], f[1], f[2]), (f[0], f[2], f[3]))])
        b.hires.append((Vw, tris))
        nv += len(Vs)
    print('  Denethor: %d verts (body %d) / sculpt %d tris' % (nv, len(Vd), len(T)))


# --------------------------------------------------------------------------------------------- skin weights
def segments():
    S = []

    def seg(b, a, c):
        S.append((b, np.asarray(a, float) / H, np.asarray(c, float) / H))
    R = dn.REST
    seg('hips', R['hips'] + np.array([0, 0, -0.06 * H]), R['spine'])
    seg('spine', R['spine'], R['chest'])
    seg('chest', R['chest'], R['neck'])
    seg('neck', R['neck'], R['head'])
    seg('head', R['head'], dn.HEAD_TOP)
    for s in 'lr':
        seg('uarm_' + s, R['uarm_' + s], R['farm_' + s])
        seg('farm_' + s, R['farm_' + s], R['hand_' + s] + dn.ARM_DIR[s] * dn.HAND_LEN)    # the hand rides along
        seg('thigh_' + s, R['thigh_' + s], R['shin_' + s])
        seg('shin_' + s, R['shin_' + s], R['foot_' + s])
        seg('foot_' + s, R['foot_' + s] + dn.HEEL_PT, R['toe_' + s])
        seg('toe_' + s, R['toe_' + s], R['toe_' + s] + dn.TIP_PT)
    return S


def _dist(p, a, c):
    ab = c - a
    t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - (a + np.outer(t, ab)), axis=1), t


CHILDREN = {}
for _b, _p in dn.PARENT.items():
    CHILDREN.setdefault(_p, []).append(_b)


def weights(points, mats=None):
    """[[(bone, w)]] for points (N x 3, authoring units at BIND): nearest-bone skinning blended over the joints
    (each vertex: its nearest bone with its parent and children, by inverse distance), limbs of one side never
    pulling the other's flesh, the tunic's skirt shared between the hips and the thigh of its side."""
    P = (np.asarray(points, float) - dn.BIND) / H
    S = segments()
    names = [s[0] for s in S]
    D = np.stack([_dist(P, a, c)[0] for _, a, c in S], 1)
    side = np.where(P[:, 0] > 0.02, 'l', np.where(P[:, 0] < -0.02, 'r', ''))
    for j, n in enumerate(names):
        if n.endswith('_l'):
            D[side == 'r', j] = 9.0
        if n.endswith('_r'):
            D[side == 'l', j] = 9.0
    # the legs only take flesh below the crotch; the arms only flesh out beyond the chest's side
    zc = P[:, 2]
    for j, n in enumerate(names):
        if n.startswith('thigh'):
            D[zc > 0.53, j] = 9.0
        if n.startswith('uarm'):
            D[(np.abs(P[:, 0]) < 0.075) & (zc < 0.8), j] = 9.0
    out = []
    idx = {n: i for i, n in enumerate(names)}
    for i in range(len(P)):
        d = D[i]
        j = int(np.argmin(d))
        b = names[j]
        cand = [b] + ([dn.PARENT[b]] if dn.PARENT.get(b) in idx else []) + [c for c in CHILDREN.get(b, []) if c in idx]
        ds = np.array([max(d[idx[c]], 1e-4) for c in cand])
        w = (ds.min() / ds) ** 10
        w = w / w.sum()
        ws = sorted(zip(cand, w), key=lambda x: -x[1])[:4]
        x, y, z = P[i]
        mt = mats[i] if mats is not None else None
        if mt == 'dSkirt':                       # the robe's skirt: the hips at the sash, the panels down the cloth
            th = math.atan2(x, -(y - 0.006))
            u = min(1.0, max(0.0, (0.592 - z) / (0.592 - SKIRT_HEM)))
            w_sk = smooth01((u - 0.04) / 0.5)
            pf, pb = max(0.0, math.cos(th)) ** 2, max(0.0, -math.cos(th)) ** 2
            pl, pr = max(0.0, math.sin(th)) ** 2, max(0.0, -math.sin(th)) ** 2
            ws = [('hips', 1 - w_sk), ('skirt_f', w_sk * pf), ('skirt_b', w_sk * pb), ('skirt_l', w_sk * pl),
                  ('skirt_r', w_sk * pr)]
            ws = sorted(ws, key=lambda q: -q[1])[:4]
        elif mt == 'dSleeve':                    # the sleeve: upper arm / forearm (and the chest at the shoulder)
            sd = 'l' if x > 0 else 'r'
            d_u, t_u = _dist(P[i:i + 1], dn.REST['uarm_' + sd] / H, dn.REST['farm_' + sd] / H)
            d_f, t_f = _dist(P[i:i + 1], dn.REST['farm_' + sd] / H, dn.REST['hand_' + sd] / H + dn.ARM_DIR[sd] * 0.1)
            if d_u[0] < d_f[0] or t_f[0] <= 0.0:
                k = smooth01((t_u[0] - 0.75) / 0.25) * 0.5
                ws = [('chest', max(0.0, 0.3 - t_u[0]) / 0.3 * 0.4), ('uarm_' + sd, 1 - k), ('farm_' + sd, k)]
            else:
                k = smooth01(t_f[0] / 0.15) * 0.5 + 0.5
                ws = [('uarm_' + sd, 1 - k), ('farm_' + sd, k)]
        out.append([(n, float(w)) for n, w in ws if w > 1e-3])
    return out


def smooth01(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)
