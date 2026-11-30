"""Denethor's body for Minas Tirith's skinned part (2026-11-30): sculpted in signed distance fields round the skeleton
of tools/landmarks/denethor.py, in its rest pose (an A-pose, facing -Y), at denethor.BIND (hidden inside the city:
if the animation ever failed to play, nothing would show).

Anatomy after the usual canon (8 heads tall, 1.8 m at his scale): pelvis, abdomen, ribcage, pectorals, shoulder
girdle, deltoids, tapering limbs with calves and knees, hands, a head with brow, nose and jaw. The Steward's dress
(v3, 2026-11-30, the user: "a cape or a cloak, not a robe"): a dark tunic, belted, to mid-thigh, close sleeves to the
wrist, dark trousers and boots, long grey hair to the shoulders; over it the Steward's CLOAK after the film's
over-robes (black velvet edged in near-black fur, lined in grey satin, a fur collar standing round the back of his
neck): a heavy black velvet cloak from the shoulders to his heels, open in front, its grey lining showing where it
turns, under a mantle of dark fur over the shoulders, held across the chest by a silver chain between two round
silver clasps. All of it charred and burning (the bake's lava crust: glowing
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
    material('dTunic', h('17120f'), h('231b16'), spec=0.18, refl=12)   # the same burning cloth (own name: the
    blib.PALETTE['dTunic'].update(dict(blib.PALETTE['dRobe']))            # skin weights)
    # the cloak: black velvet (dull, soft sheen) outside, grey satin inside; the fire has caught it in patches
    material('dCape', h('0d0b0b'), h('1a1616'), spec=0.12, refl=8)
    blib.PALETTE['dCape'].update(scale=0.06, cavity=0.75, lava=dict(crust, scale=0.2, width=0.014, hot=0.42,
                                                                    mask_scale=0.07, halo=0.3, warp=0.7,
                                                                    fine=(0.25, 0.04, 0.12), bump=0.2))
    material('dCapeIn', h('4b4a4f'), h('5c5b61'), spec=0.55, refl=40)
    blib.PALETTE['dCapeIn'].update(scale=0.05, cavity=0.5, lava=dict(crust, scale=0.2, width=0.012, hot=0.3,
                                                                     mask_scale=0.07, halo=0.25, warp=0.7,
                                                                     fine=(0.2, 0.04, 0.1), bump=0.1))
    material('dFur', h('211e1c'), h('2e2a27'), spec=0.08, refl=6)
    blib.PALETTE['dFur'].update(scale=0.012, cavity=0.9)                 # singed, not glowing (v1 read as a lava ring)
    material('dSilver', h('6f7177'), h('8d9096'), spec=0.8, refl=60)    # sooted silver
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
    # the tunic on the trunk (the cloth over the chest, the back, the belly), a high collar and a broad belt; its
    # skirt is a cloth shell of its own (tunic_skirt), and so is the cloak (cloak)
    F.add(_ell((0, 0.006, 0.62), (0.092, 0.07, 0.07)), 0.012 * H)
    F.add(_cone((0, 0.014, 0.795), (0, 0.012, 0.84), 0.05, 0.042), 0.012 * H)                # collar
    F.add(sdf.rbox(np.array([0, 0.006, 0.585]) * H, np.array([0.097, 0.075, 0.02]) * H, rad=0.012 * H),
          0.004 * H)                                                                       # belt
    # the fur mantle: a thick roll of fur over the shoulders and round the back, standing up behind his neck,
    # open in front (the cloak hangs from under it)
    for a, b_ in zip(MANTLE[:-1], MANTLE[1:]):
        F.add(_cone(a[:3], b_[:3], a[3], b_[3]), 0.012 * H)
    # the clasps: two round silver brooches where the mantle ends, a chain of links slung between them
    for sx in (-1, 1):
        F.add(_ell((sx * CLASP_X, CLASP_Y, CLASP_Z), (0.016, 0.007, 0.016)), 0.003 * H)
    for i in range(CHAIN_N):
        c = chain_pt(i / (CHAIN_N - 1))
        F.add(_ell(c, (0.005, 0.003, 0.0035)), 0.002 * H)
    F.intersect(sdf.rbox(np.array([0, 0, 0.6]) * H, np.array([0.5, 0.5, 0.6]) * H, rad=0.001))   # nothing below 0
    V, T = F.mesh()
    V, T = sdf.drop_small(V, T)
    V = sdf.smooth_mesh(V, T, iters=2, lam=0.5)
    return V, T


# the mantle's roll: (x, y, z, radius) round from the front of one shoulder, over the back, to the other
MANTLE = []
for _i in range(15):
    _phi = math.radians(-128.0 + 256.0 * _i / 14)          # 0 = behind his neck
    _back = math.cos(_phi)
    MANTLE.append((0.112 * math.sin(_phi), 0.018 + 0.068 * _back, 0.812 + 0.03 * max(0.0, _back) ** 2,
                   0.026 + 0.012 * max(0.0, _back)))
CLASP_X, CLASP_Y, CLASP_Z = 0.074, -0.058, 0.79
CHAIN_N = 9


def chain_pt(u):
    """A point of the chain between the clasps (u 0..1), sagging in the middle."""
    return (CLASP_X * (2 * u - 1), CLASP_Y - 0.004, CLASP_Z - 0.006 - 0.03 * math.sin(math.pi * u))


def _mantle_dist(p):
    """Distance (figure units) from points p to the mantle's roll surface."""
    d = np.full(len(p), 9.0)
    for a, b_ in zip(MANTLE[:-1], MANTLE[1:]):
        A, B = np.array(a[:3]), np.array(b_[:3])
        ab = B - A
        t = np.clip(((p - A) @ ab) / (ab @ ab), 0, 1)
        r = a[3] + (b_[3] - a[3]) * t
        d = np.minimum(d, np.linalg.norm(p - (A + np.outer(t, ab)), axis=1) - r)
    return d


def material_of(p):
    """Material names for points p (N x 3, FIGURE units / H)."""
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    out = np.full(len(p), 'dRobe', dtype=object)
    r_tunic = np.hypot(x, y)
    legs = z < 0.42
    out[legs] = 'dLegs'
    out[z < 0.15] = 'dBoot'
    out[(np.abs(z - 0.585) < 0.019) & (r_tunic < 0.125)] = 'dBelt'
    out[_mantle_dist(p) < 0.01] = 'dFur'
    sil = np.zeros(len(p), bool)
    for sx in (-1, 1):
        sil |= np.linalg.norm((p - np.array([sx * CLASP_X, CLASP_Y, CLASP_Z])) / [0.022, 0.016, 0.022], axis=1) < 1
    for i in range(CHAIN_N):
        sil |= np.linalg.norm(p - np.array(chain_pt(i / (CHAIN_N - 1))), axis=1) < 0.008
    out[sil & (y < -0.03)] = 'dSilver'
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


def tunic_skirt():
    """The tunic's skirt, from under the belt to mid-thigh: a short bell hanging in shallow folds."""
    rings = []
    m, n = 12, 72
    z0, z1 = 0.592, TUNIC_HEM
    for i in range(m):
        u = i / (m - 1)
        z = z0 + (z1 - z0) * u
        rx_ = np.interp(u, [0, 0.3, 1.0], [0.096, 0.112, 0.13])
        ry_ = np.interp(u, [0, 0.3, 1.0], [0.075, 0.086, 0.1])
        amp = 0.0015 + 0.007 * u ** 1.4
        ring = []
        for j in range(n):
            th = 2 * math.pi * j / n
            fold = amp * math.sin(11 * th + 0.6 * u)
            zz = z + 0.005 * math.sin(5 * th + 1.3) * u ** 3
            ring.append(((rx_ + fold) * math.sin(th), 0.006 - (ry_ + fold) * math.cos(th), zz))
        rings.append(ring)
    return _shell(rings, thick=0.006)          # figure units (v2 passed 0.007 * H: a thick felt)


TUNIC_HEM = 0.40


def _sheet(rows, thick):
    """An open cloth sheet from rows of points (outer surface, first row = the top edge): the inner surface offset
    along each point's normal (towards the body) by the cloth's thickness; all four edges closed. Returns
    (V, F_outer_and_edges, F_inner): V = outer points then inner points."""
    R = np.array(rows, float)
    m, n, _ = R.shape
    du = np.gradient(R, axis=0)
    dv = np.gradient(R, axis=1)
    nrm = np.cross(dv, du)
    # outwards = away from his spine's axis (the sheet wraps round his back)
    radial = R - np.array([0.0, 0.0, 0.0])
    radial[..., 2] = 0.0
    sgn = np.sign(np.sum(nrm * radial))
    nrm *= sgn
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True) + 1e-12
    Rin = R - nrm * thick
    V = np.concatenate([R.reshape(-1, 3), Rin.reshape(-1, 3)])
    off = m * n
    Fo, Fi = [], []
    # the winding that faces outwards: (a, d, c, b) when the normal cross(dv, du) points out, flipped if not
    flip = sgn < 0
    for i in range(m - 1):
        for j in range(n - 1):
            a, b_, c_, d = i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j
            fo, fi = (a, d, c_, b_), (off + a, off + b_, off + c_, off + d)
            if flip:
                fo, fi = fo[::-1], fi[::-1]
            Fo.append(fo)
            Fi.append(fi)
    edges = []
    for i in (0, m - 1):                                     # top and hem
        for j in range(n - 1):
            a, b_ = i * n + j, i * n + j + 1
            edges.append((a, b_, off + b_, off + a) if i == m - 1 else (a, off + a, off + b_, b_))
    for j in (0, n - 1):                                     # the front edges
        for i in range(m - 1):
            a, d = i * n + j, (i + 1) * n + j
            edges.append((a, off + a, off + d, d) if j == n - 1 else (a, d, off + d, off + a))
    Fo += [e[::-1] for e in edges] if flip else edges
    return V, Fo, Fi


def cloak():
    """The cloak: from under the mantle to his heels, open in front. Across the shoulders it wraps over them to the
    front of the shoulders; below the armpits it falls behind the arms, round his back and sides, widening to a full
    hem that hangs in deep folds (velvet: a few broad ones). The hem is longest at the back."""
    rows = []
    m, n = 40, 58
    z0, z1 = dn.CAPE_TOP_Z + 0.012, dn.CAPE_HEM_Z
    for i in range(m):
        u = i / (m - 1)
        z = z0 + (z1 - z0) * u
        half = math.radians(np.interp(u, [0, 0.05, 0.14, 1.0], [118.0, 104.0, 84.0, 88.0]))
        rx_ = np.interp(u, [0, 0.06, 0.16, 0.45, 1.0], [0.128, 0.142, 0.15, 0.165, 0.215])
        yb = np.interp(u, [0, 0.08, 0.3, 1.0], [0.07, 0.094, 0.1, 0.12])
        ry_ = np.interp(u, [0, 0.06, 0.16, 0.45, 1.0], [0.098, 0.1, 0.1, 0.12, 0.17])
        amp = 0.0015 + 0.016 * u ** 1.25
        row = []
        for j in range(n):
            v = j / (n - 1)
            th = half * (2 * v - 1)
            fold = amp * (math.sin(17.0 * th + 0.5 + 1.1 * u) + 0.3 * math.sin(7.0 * th + 2.0))
            r_x, r_y = rx_ + fold, ry_ + fold
            hem = 0.035 * (1 - math.cos(th)) * u ** 6 + 0.005 * math.sin(9 * th) * u ** 6
            row.append((r_x * math.sin(th), yb - ry_ + r_y * math.cos(th), z + hem))
        rows.append(row)
    return _sheet(rows, 0.0075)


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
    Vc, Fco, Fci = cloak()
    nc = len(Vc) // 2
    parts = [('dTunic', tunic_skirt()), ('dCape', (Vc, Fco)),
             ('dCapeIn', (Vc[nc:], [tuple(q - nc for q in f) for f in Fci]))]
    for name, (Vs, Fs) in parts:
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
        if mt == 'dTunic':                       # the tunic's skirt: the hips at the belt, the thighs at the hem
            th = math.atan2(x, -(y - 0.006))
            u = min(1.0, max(0.0, (0.592 - z) / (0.592 - TUNIC_HEM)))
            sd = 'l' if x > 0 else 'r'
            w_t = smooth01((u - 0.15) / 0.85) * abs(math.sin(th)) ** 0.7 * (0.55 + 0.45 * max(0.0, -math.cos(th)))
            ws = [('hips', 1 - w_t), ('thigh_' + sd, w_t)]
        elif mt in ('dCape', 'dCapeIn'):         # the cloak: the chest at the top, the upper then the lower segments
            w_c = smooth01((z - (dn.CAPE_TOP_Z - 0.03)) / 0.04)
            w_lo = smooth01(((dn.CAPE_MID_Z + 0.06) - z) / 0.12)
            w_l = smooth01((x + 0.17) / 0.34)                # the halves blend right across his back
            ws = [('chest', w_c)] + [(k, (1 - w_c) * wh * ww) for k, wh, ww in
                                      (('cape_ul', 1 - w_lo, w_l), ('cape_ur', 1 - w_lo, 1 - w_l),
                                       ('cape_ll', w_lo, w_l), ('cape_lr', w_lo, 1 - w_l))]
            ws = sorted(ws, key=lambda q: -q[1])[:4]
        out.append([(n, float(w)) for n, w in ws if w > 1e-3])
    return out


def smooth01(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)
