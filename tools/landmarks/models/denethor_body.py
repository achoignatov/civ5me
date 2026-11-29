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
    # the tunic: fitted on the trunk (a fold of cloth over the belt), its skirt flaring a little to mid-thigh
    for z, rx_, ry_ in ((0.57, 0.088, 0.068), (0.53, 0.093, 0.07), (0.49, 0.098, 0.074), (0.455, 0.103, 0.077)):
        F.add(_ell((0, 0.008, z), (rx_, ry_, 0.04)), 0.012 * H)
    F.add(sdf.rbox(np.array([0, 0.006, 0.595]) * H, np.array([0.086, 0.066, 0.011]) * H, rad=0.01 * H),
          0.003 * H)                                                                       # belt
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
    out[(np.abs(z - 0.595) < 0.013) & (r_tunic < 0.12)] = 'dBelt'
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


def build(b):
    """Into a blib Builder, at BIND (authoring units)."""
    palette()
    V, T = sculpt()
    Vd, Td = sdf.decimate(V, T, TARGET_TRIS, name='denethor')
    off = dn.BIND

    def mats(cen):
        return list(material_of((cen - off) / H))
    sdf.add_to_builder(b, Vd + off, Td, mats, hires=(V + off, T))
    print('  Denethor: %d verts / %d tris (sculpt %d tris)' % (len(Vd), len(Td), len(T)))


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
        seg('clav_' + s, R['clav_' + s], R['uarm_' + s])
        seg('uarm_' + s, R['uarm_' + s], R['farm_' + s])
        seg('farm_' + s, R['farm_' + s], R['hand_' + s])
        seg('hand_' + s, R['hand_' + s], R['hand_' + s] + dn.ARM_DIR[s] * dn.HAND_LEN)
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


def weights(points):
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
        if n.startswith('uarm') or n.startswith('clav'):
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
        # the skirt of the tunic (below the hips' flesh, around the thighs): hips + thigh of its side
        x, y, z = P[i]
        if 0.4 < z < 0.55 and math.hypot(x, y) > 0.06:
            f = min(1.0, max(0.0, (0.55 - z) / 0.13))           # 0 at the hips, 1 at the hem
            sx = min(1.0, max(0.0, 0.5 + x / 0.1))              # 1: left, 0: right, shared in the middle
            # cloth hangs from the hips: the front of the skirt follows the thighs a little (the knee drive lifts
            # it), the back and sides hardly (a thigh swinging back must not drag a flap out behind him)
            front = min(1.0, max(0.0, -y / 0.06))
            k = 0.45 * f * (0.35 + 0.65 * front)
            ws = [('hips', 1 - k), ('thigh_l', k * sx), ('thigh_r', k * (1 - sx))]
        out.append([(n, float(w)) for n, w in ws if w > 1e-3])
    return out
