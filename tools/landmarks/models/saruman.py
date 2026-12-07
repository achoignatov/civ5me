"""Saruman the White on the summit of Orthanc (Orthanc v2, 2026-12-07; the user: "make the model of Saruman at the
top very detailed. It must stand out ... great attention to Saruman's model at the top and the fiery palantir").

Sculpted in signed distance fields like Bilbo and Denethor (tools/landmarks/sdf.py): the full-resolution sculpt is
the source of the baked AO and relief shading, the game mesh is it decimated. Authored in FIGURE units (his height
H = 1; origin = the floor between his feet, facing -Y = the game's camera, Z up), placed by orthanc.py.

After the book ("Saruman the White ... his robes, which had seemed white, were not so, but were woven of all colours"
only when he became Saruman of Many Colours: in the films and here he is white) and Christopher Lee's Saruman in the
films: tall and gaunt, a long narrow face with high cheekbones, deep-set eyes under heavy dark-grey brows, a hooked
nose; long straight white hair parted in the middle falling behind his shoulders to the middle of his back, a long
white beard narrowing to a point at his belly, the moustache drooping into it; layered white robes: a long inner
robe, a long over-robe open in front with silvery borders and a high standing collar, wide sleeves; the black staff
of Orthanc in his right hand, its head a black claw of curved tines round a white stone; the palantir raised high
in his left hand, beside his head, burning with the red-orange fire of the Eye.
"""
import math

import numpy as np

import blib
import sdf
from blib import material, hexcol as h

H = 24.0                       # his height in in-game units (the summit floor of the tower is ~19 across)
STEP = 0.0032                  # sculpt grid (figure units): 0.077 in-game units
TARGET_TRIS = 36000
PAL_C = np.array((0.225, -0.215, 1.075))      # the palantir's centre (figure units)
PAL_R = 0.058
STAFF = np.array((-0.255, -0.075))           # where the staff stands on the floor
STAFF_TOP = 1.18                              # the top of the shaft (the claw above it)
STONE_C = np.array((STAFF[0], STAFF[1], STAFF_TOP + 0.085))   # the white stone in the claw


def palette():
    material('sRobe', h('e9e6dd'), h('dcd8cd'), spec=0.25, refl=16)          # the over-robe: ivory white
    blib.PALETTE['sRobe'].update(scale=0.05, cavity=0.75, vcracks=(0.5, 0.06))
    material('sInner', h('f2f1ec'), h('e3e2dc'), spec=0.3, refl=20)          # the inner robe: whiter, finer
    blib.PALETTE['sInner'].update(scale=0.05, cavity=0.7)
    material('sTrim', h('b9b8b4'), h('a5a49f'), spec=0.7, refl=90)          # silvery borders
    blib.PALETTE['sTrim'].update(scale=0.03, cavity=0.6, speckle=[(40.0, 0.08, h('d8d6cf'))])
    material('sSkin', h('d3b29c'), h('c19e88'), spec=0.22, refl=12)          # old, pale
    blib.PALETTE['sSkin'].update(scale=0.04, cavity=0.8)
    material('sHair', h('eeece6'), h('d9d6cd'), spec=0.4, refl=30)          # white, a silver sheen
    blib.PALETTE['sHair'].update(scale=0.03, cavity=0.9, vcracks=(1.8, 0.16))
    material('sBrow', h('5a5754'), h('4a4744'), spec=0.2, refl=10)          # the heavy dark-grey brows
    material('sEye', h('1c1b1a'), spec=0.9, refl=140)
    material('sLip', h('a87d72'), h('9a7067'), spec=0.3, refl=14)
    material('sStaff', h('16161a'), h('101013'), spec=0.75, refl=120)       # black metal, polished
    blib.PALETTE['sStaff'].update(solid=True)
    material('sStone', h('f6f8ff'), ao=False)                               # the white stone in the claw
    blib.PALETTE['sStone'].update(solid=True)
    material('sPal', h('ff7a1e'), h('ffb347'), ao=False)                    # the palantir: the Eye's fire in it
    blib.PALETTE['sPal'].update(scale=0.012, speckle=[(9.0, 0.35, h('fff0a8')), (5.0, 0.3, h('c2260c'))])
    material('sRing', h('d8b25c'), spec=0.95, refl=200)                     # a gold ring (he made his own)
    blib.PALETTE['sRing'].update(solid=True)


# --------------------------------------------------------------------------------------------- geometry helpers
def _v(*a):
    return np.array(a, float)


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-12)


def frame_z(d, hint=(0.0, 0.0, 1.0)):
    z = unit(d)
    x = np.cross(hint, z)
    if np.linalg.norm(x) < 1e-6:
        x = np.cross((1.0, 0.0, 0.0), z)
    x = unit(x)
    y = np.cross(z, x)
    return np.stack([x, y, z], 1)


def ik(a, c, l1, l2, pole):
    a, c = _v(*a), _v(*c)
    d = c - a
    L = min(np.linalg.norm(d), (l1 + l2) * 0.999)
    u = unit(d)
    x = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
    hh = math.sqrt(max(0.0, l1 * l1 - x * x))
    p = unit(_v(*pole) - u * (u @ _v(*pole)))
    return a + u * x + p * hh


class Sculpt:
    """Primitives into a field (world units), each with a tag (the materials)."""
    def __init__(self, origin, lo, hi):
        self.o = _v(*origin)
        self.F = sdf.Field(self.o + _v(*lo) * H, self.o + _v(*hi) * H, STEP * H, far=0.05 * H)
        self.tagged = []

    def W(self, p):
        return self.o + _v(*p) * H

    def ell(self, tag, c, r, R=None, k=0.006, sub=False):
        self._put(tag, sdf.ellipsoid(self.W(c), _v(*r) * H, np.eye(3) if R is None else np.asarray(R)), k, sub)

    def cone(self, tag, a, b, ra, rb, k=0.006, sub=False):
        self._put(tag, sdf.cone(self.W(a), self.W(b), ra * H, rb * H), k, sub)

    def box(self, tag, c, half, R=None, rad=0.004, k=0.004, sub=False):
        self._put(tag, sdf.rbox(self.W(c), _v(*half) * H, np.eye(3) if R is None else np.asarray(R), rad * H), k,
                  sub)

    def chain(self, tag, pts, radii, k=0.004):
        for i in range(len(pts) - 1):
            self.cone(tag, pts[i], pts[i + 1], radii[i], radii[i + 1], k)

    def _put(self, tag, prim, k, sub):
        if sub:
            self.F.sub(prim, k * H)
        else:
            self.F.add(prim, k * H)
            self.tagged.append((tag, prim))


def spline(pts, n):
    """Catmull-Rom through pts, n samples per segment."""
    P = [np.asarray(p, float) for p in pts]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t +
                              (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2])
    return out


# --------------------------------------------------------------------------------------------- the pose
def pose():
    J = {}
    J['head'] = _v(0.0, -0.005, 0.918)        # the skull's centre
    J['neck'] = _v(0.0, 0.012, 0.845)
    J['chest'] = _v(0.0, 0.012, 0.72)
    J['waist'] = _v(0.0, 0.01, 0.585)
    J['hips'] = _v(0.0, 0.012, 0.5)
    for s, sx in (('l', 1.0), ('r', -1.0)):
        J['shoulder_' + s] = _v(sx * 0.118, 0.014, 0.818)
    # the right hand grips the staff a little below the chest, the forearm forward and out
    J['grip'] = _v(STAFF[0], STAFF[1], 0.665)
    J['wrist_r'] = J['grip'] + _v(0.03, 0.006, 0.0)
    J['elbow_r'] = ik(J['shoulder_r'], J['wrist_r'], 0.19, 0.165, (-0.6, 0.55, -1.0))
    # the left hand raised beside his head, palm up under the palantir
    J['wrist_l'] = PAL_C + _v(-0.022, 0.03, -0.085)
    J['elbow_l'] = ik(J['shoulder_l'], J['wrist_l'], 0.19, 0.165, (1.0, 0.25, -0.9))
    return J


# --------------------------------------------------------------------------------------------- the sculpt
def head(S, J, rng):
    c = J['head']

    def hc(d):
        return c + _v(*d)
    # a long narrow skull and face
    S.ell('sSkin', c, (0.054, 0.062, 0.066), k=0.0)                             # cranium
    S.ell('sSkin', hc((0, -0.024, -0.04)), (0.044, 0.044, 0.05), k=0.02)       # the face, long
    S.ell('sSkin', hc((0, -0.034, -0.082)), (0.026, 0.026, 0.024), k=0.016)    # jaw and chin (under the beard)
    for sx in (-1, 1):
        S.ell('sSkin', hc((sx * 0.033, -0.04, -0.02)), (0.016, 0.014, 0.013), k=0.012)   # high cheekbones
        S.ell('sSkin', hc((sx * 0.03, -0.046, -0.05)), (0.012, 0.012, 0.018), k=0.008, sub=True)  # gaunt cheeks
        S.ell('sSkin', hc((sx * 0.02, -0.052, 0.002)), (0.015, 0.012, 0.011), k=0.004, sub=True)  # deep sockets
        S.ell('sEye', hc((sx * 0.02, -0.047, 0.001)), (0.0085, 0.0075, 0.0075), k=0.0)
        S.ell('sSkin', hc((sx * 0.02, -0.053, 0.008)), (0.012, 0.005, 0.0045), k=0.002)       # heavy upper lids
        S.ell('sSkin', hc((sx * 0.02, -0.052, -0.008)), (0.011, 0.004, 0.004), k=0.002)       # lower lids, bags
        # the brows: heavy, dark, drawn down towards the nose (a stern frown)
        b0, b1 = hc((sx * 0.006, -0.06, 0.014)), hc((sx * 0.036, -0.053, 0.022))
        S.chain('sBrow', [b0, (b0 + b1) / 2 + _v(0, -0.002, 0.003), b1], [0.0048, 0.0055, 0.0038], k=0.003)
        for k_ in range(5):                                       # bristling hairs of the brows
            u = (k_ + 0.5) / 5
            p = b0 + (b1 - b0) * u
            S.cone('sBrow', p, p + _v(sx * 0.008, -0.006, 0.006 + 0.002 * (k_ % 2)), 0.0026, 0.001, k=0.0015)
        S.ell('sSkin', hc((sx * 0.055, 0.004, -0.004)), (0.008, 0.014, 0.02), k=0.006)       # ears (in the hair)
        S.cone('sSkin', hc((sx * 0.011, -0.058, -0.04)), hc((sx * 0.026, -0.05, -0.065)), 0.0025, 0.002,
               k=0.002, sub=True)                                                             # nasolabial folds
    for k_ in range(3):                                           # forehead lines
        z = 0.03 + 0.011 * k_
        S.cone('sSkin', hc((-0.025, -0.058 + 0.004 * k_, z)), hc((0.025, -0.058 + 0.004 * k_, z)), 0.0018, 0.0018,
               k=0.0015, sub=True)
    S.cone('sSkin', hc((0, -0.061, 0.014)), hc((0, -0.062, 0.03)), 0.002, 0.0016, k=0.0015, sub=True)  # the frown
    # the nose: long, high-bridged and hooked
    S.cone('sSkin', hc((0, -0.058, 0.004)), hc((0, -0.077, -0.03)), 0.0075, 0.0095, k=0.007)
    S.ell('sSkin', hc((0, -0.074, -0.014)), (0.006, 0.007, 0.008), k=0.005)    # the hook of the bridge
    S.ell('sSkin', hc((0, -0.077, -0.036)), (0.0095, 0.009, 0.0085), k=0.005)
    for sx in (-1, 1):
        S.ell('sSkin', hc((sx * 0.009, -0.07, -0.04)), (0.0065, 0.0065, 0.005), k=0.004)
        S.ell('sSkin', hc((sx * 0.006, -0.073, -0.044)), (0.0028, 0.0034, 0.0024), k=0.0015, sub=True)
    return c


def hair_and_beard(S, J, rng):
    c = J['head']
    # the cap of hair over the skull, parted in the middle
    S.ell('sHair', c + _v(0, 0.008, 0.012), (0.058, 0.066, 0.064), k=0.008)
    S.cone('sSkin', c + _v(0, -0.055, 0.045), c + _v(0, 0.02, 0.07), 0.002, 0.002, k=0.0015, sub=True)   # the parting
    # the mass at the nape, then strands from the parting over the skull and down the back along its surface; a
    # few locks in front of the shoulders onto the chest
    S.ell('sHair', c + _v(0, 0.045, -0.05), (0.062, 0.034, 0.07), k=0.03)
    for i in range(170):
        sx = -1.0 if i % 2 else 1.0
        a = rng.uniform(0.15, 1.45)                    # round the head from the parting (0) to the back (pi/2)
        front = rng.random() < 0.16
        start = c + _v(sx * 0.012 * math.cos(a) * 0.5, -0.04 * math.cos(a) + 0.03 * math.sin(a), 0.064)
        side = c + _v(sx * (0.058 + 0.006 * rng.random()), 0.012 + 0.048 * math.sin(a), -0.005)
        if front:
            pts = [start, side, _v(sx * rng.uniform(0.07, 0.085), rng.uniform(-0.005, 0.015), 0.81),
                   _v(sx * rng.uniform(0.075, 0.095), over_front(0.085, 0.72) - 0.008, 0.72),
                   _v(sx * rng.uniform(0.07, 0.1), over_front(0.085, 0.66) - 0.006, rng.uniform(0.63, 0.67))]
        else:
            x1 = sx * rng.uniform(0.0, 0.11)
            end_z = rng.uniform(0.55, 0.66)
            pts = [start, side]
            for z in (0.84, 0.78, 0.72, end_z):
                x = x1 * (0.75 + 0.25 * (0.84 - z) / 0.29)
                pts.append(_v(x, back_y(x, z) + 0.006 + 0.004 * rng.random(), z))
        pts = spline(pts, 3)
        r0 = rng.uniform(0.0048, 0.0065)
        S.chain('sHair', pts, [r0 * (1.0 - 0.5 * k_ / (len(pts) - 1)) for k_ in range(len(pts))], k=0.003)
    # the beard: from the jaw and the cheeks down the chest, narrowing to a point at his belly
    top = c + _v(0, -0.05, -0.062)
    S.ell('sHair', c + _v(0, -0.044, -0.1), (0.044, 0.024, 0.045), k=0.02)
    S.cone('sHair', c + _v(0, -0.061, -0.12), _v(0, -0.094, 0.6), 0.034, 0.004, k=0.02)
    for sx in (-1, 1):
        S.ell('sHair', c + _v(sx * 0.038, -0.03, -0.06), (0.016, 0.02, 0.035), k=0.016)    # the cheeks' beard
        # the moustache: drooping from under the nose into the beard
        m0 = c + _v(sx * 0.004, -0.08, -0.05)
        S.chain('sHair', [m0, m0 + _v(sx * 0.016, 0.003, -0.008), m0 + _v(sx * 0.025, 0.004, -0.04),
                          m0 + _v(sx * 0.02, -0.002, -0.08)], [0.0075, 0.008, 0.0065, 0.004], k=0.003)
    for i in range(90):
        sx = rng.uniform(-1, 1)
        p0 = top + _v(sx * 0.035, rng.uniform(0.0, 0.02), rng.uniform(-0.03, 0.01))
        L = rng.uniform(0.18, 0.31)
        end = _v(sx * 0.006 + rng.uniform(-0.006, 0.006), -0.092 + rng.uniform(-0.006, 0.004), p0[2] - L)
        end[2] = max(end[2], 0.595 + 0.04 * abs(sx))
        mid = (p0 + end) / 2 + _v(sx * 0.012, -0.012, 0)
        pts = spline([p0, mid, end], 3)
        r0 = rng.uniform(0.0045, 0.006)
        S.chain('sHair', pts, [r0 * (1.0 - 0.6 * k_ / (len(pts) - 1)) for k_ in range(len(pts))], k=0.0025)


def _front(cy, r, x):
    return cy - math.sqrt(max(r * r - x * x, 0.0)) if abs(x) < r else 1.0


def inner_front(x, z):
    """y of the inner robe's front at (x, z) (the panel showing in the over-robe's opening)."""
    if z >= 0.585:
        t = (0.77 - z) / 0.185
        return _front(-0.01 - 0.002 * t, 0.06 + 0.005 * t, x)
    t = (0.585 - z) / 0.535
    return _front(-0.012 - 0.013 * t, 0.065 + 0.08 * t, x)


def over_front(x, z):
    """y of the over-robe's front at (x, z)."""
    if z < 0.585:
        t = (0.585 - z) / 0.555
        return _front(0.045 + 0.005 * t, 0.112 + 0.073 * t, x)
    out = 1.0
    for (cy, cz, rx, ry, rz) in ((0.032, 0.70, 0.125, 0.078, 0.12), (0.026, 0.78, 0.135, 0.085, 0.07)):
        q = 1 - (x / rx) ** 2 - ((z - cz) / rz) ** 2
        if q > 0:
            out = min(out, cy - ry * math.sqrt(q))
    return out


def back_y(x, z):
    """y of the over-robe's back at (x, z) (where his hair lies)."""
    out = -1.0
    for (cy, cz, rx, ry, rz) in ((0.032, 0.70, 0.125, 0.078, 0.12), (0.026, 0.78, 0.135, 0.085, 0.07)):
        q = 1 - (x / rx) ** 2 - ((z - cz) / rz) ** 2
        if q > 0:
            out = max(out, cy + ry * math.sqrt(q))
    if z < 0.66:
        t = max(0.0, (0.585 - z) / 0.555)
        r = 0.112 + 0.073 * t
        if abs(x) < r:
            out = max(out, 0.045 + 0.005 * t + math.sqrt(r * r - x * x))
    return max(out, 0.06)


def edge_x(z):
    """Where the inner robe's panel meets the over-robe (the opening's edge) at height z."""
    lo, hi = 0.0, 0.2
    for _ in range(40):
        m = (lo + hi) / 2
        if inner_front(m, z) < over_front(m, z):
            lo = m
        else:
            hi = m
    return lo


def body(S, J, rng):
    # under-body (hidden by the robes)
    S.ell('sInner', J['chest'], (0.1, 0.07, 0.1), k=0.0)
    S.ell('sInner', J['waist'], (0.085, 0.062, 0.09), k=0.03)
    # the OVER-ROBE: shoulders, a broad back, long panels to the floor (open in front: the inner robe stands out in
    # the opening, its panel further forward than the over-robe's front)
    S.ell('sRobe', _v(0, 0.026, 0.78), (0.135, 0.085, 0.07), k=0.025)                          # shoulders
    S.ell('sRobe', _v(0, 0.032, 0.70), (0.125, 0.078, 0.12), k=0.03)
    S.cone('sRobe', _v(0, 0.045, 0.585), _v(0, 0.05, 0.03), 0.112, 0.185, k=0.035)            # the long panels
    S.ell('sRobe', _v(0, 0.05, 0.015), (0.2, 0.17, 0.035), k=0.03)                             # hem on the floor
    S.ell('sRobe', _v(0, 0.14, 0.012), (0.13, 0.11, 0.02), k=0.04)                             # the train behind
    # the INNER ROBE's front panel, from the collar to the floor
    S.cone('sInner', _v(0, -0.01, 0.77), _v(0, -0.012, 0.585), 0.06, 0.065, k=0.02)
    S.cone('sInner', _v(0, -0.012, 0.585), _v(0, -0.025, 0.05), 0.065, 0.145, k=0.025)
    S.ell('sInner', _v(0, -0.03, 0.03), (0.15, 0.08, 0.03), k=0.03)
    # the silvery borders down both edges of the opening and round the hem
    for sx in (-1, 1):
        pts = []
        for i in range(16):
            z = 0.79 - 0.75 * i / 15
            x = edge_x(z)
            y = over_front(x, z)
            if y < 0.3:                                         # (1.0 = past the over-robe's side: no edge)
                pts.append(_v(sx * x, y - 0.002, z))
        S.chain('sTrim', pts, [0.008] * len(pts), k=0.004)
    hem = [_v(0.186 * math.cos(a), 0.05 + 0.186 * math.sin(a), 0.04) for a in np.linspace(math.pi * 1.06, math.pi * 1.94, 14)]
    hem = [p for p in hem if abs(p[0]) > edge_x(0.04) - 0.01]
    for side in (-1, 1):
        pts = [p for p in hem if p[0] * side > 0]
        if len(pts) > 1:
            S.chain('sTrim', pts, [0.0065] * len(pts), k=0.004)
    # the high standing collar behind his neck, open in front
    S.cone('sRobe', J['neck'] + _v(0, 0.03, -0.035), J['neck'] + _v(0, 0.036, 0.055), 0.072, 0.074, k=0.01)
    S.cone('sRobe', J['neck'] + _v(0, -0.01, -0.02), J['neck'] + _v(0, -0.01, 0.06), 0.06, 0.068, k=0.0, sub=True)
    S.cone('sTrim', J['neck'] + _v(0, 0.036, 0.05), J['neck'] + _v(0, 0.037, 0.062), 0.075, 0.075, k=0.003)
    S.cone('sTrim', J['neck'] + _v(0, -0.01, 0.045), J['neck'] + _v(0, -0.01, 0.07), 0.064, 0.064, k=0.0, sub=True)
    S.cone('sSkin', J['chest'] + _v(0, 0, 0.08), J['neck'] + _v(0, 0, 0.04), 0.028, 0.025, k=0.012)       # neck
    # a belt of silver links at the waist of the inner robe (in the opening)
    for i in range(9):
        a = -math.pi / 2 + (i - 4) * 0.16
        p = _v(0.068 * math.cos(a), -0.012 + 0.068 * math.sin(a), 0.585 + 0.004 * math.cos(3 * a))
        S.ell('sTrim', p, (0.008, 0.006, 0.0075), k=0.002)


def arms(S, J, rng):
    for s, sx in (('l', 1.0), ('r', -1.0)):
        sh, el, wr = J['shoulder_' + s], J['elbow_' + s], J['wrist_' + s]
        S.cone('sRobe', sh, el, 0.046, 0.04, k=0.015)                    # the over-robe's sleeve on the upper arm
        S.ell('sRobe', el, (0.042, 0.042, 0.042), k=0.012)
        for k_ in range(3):                                              # folds on the sleeves
            q = sh + (el - sh) * (0.3 + 0.2 * k_)
            S.cone('sRobe', q, q + (el - sh) * 0.06, 0.047, 0.045, k=0.006)
        # the over-robe's wide sleeve: flaring from the elbow along the forearm, open at its mouth (on the raised
        # arm it has slid down towards the elbow), a silver border round the mouth
        fwd = unit(wr - el)
        m1 = el + (wr - el) * (0.38 if s == 'l' else 0.58)
        S.cone('sRobe', el - fwd * 0.01, m1, 0.046, 0.062, k=0.012)
        S.cone('sTrim', m1 - fwd * 0.008, m1 + fwd * 0.004, 0.064, 0.065, k=0.003)
        S.cone('sRobe', m1 - fwd * 0.05, m1 + fwd * 0.03, 0.034, 0.054, k=0.004, sub=True)
        # the inner sleeve, close on the forearm, out of the wide one (after its hollowing)
        S.cone('sInner', el, wr + (el - wr) * 0.15, 0.034, 0.028, k=0.01)
        S.cone('sInner', wr + (el - wr) * 0.15, wr, 0.028, 0.022, k=0.006)
        S.cone('sTrim', wr + (el - wr) * 0.13, wr + (el - wr) * 0.07, 0.03, 0.03, k=0.003)   # its cuff


def right_hand(S, J):
    """The right hand round the staff: the knuckles forward, the thumb over the fingers."""
    g = J['grip']
    wr = J['wrist_r']
    S.cone('sSkin', wr, wr + (J['elbow_r'] - wr) * 0.12, 0.018, 0.021, k=0.008)                 # wrist
    S.ell('sSkin', g + _v(0.022, 0.0, 0.0), (0.016, 0.024, 0.03), k=0.008)                     # palm (outside)
    for f in range(4):
        z = g[2] + 0.021 - 0.0135 * f
        pts = []
        for k_ in range(4):
            a = math.radians(-20 - 70 * k_)                     # round the shaft from the palm side, forwards
            pts.append(_v(g[0] + 0.024 * math.cos(a) * (1 - 0.1 * k_), g[1] + 0.024 * math.sin(a) * (1 - 0.1 * k_),
                          z - 0.001 * k_))
        S.chain('sSkin', pts, [0.0068, 0.0064, 0.0058, 0.005], k=0.003)
        S.ell('sSkin', pts[1] + _v(0, -0.003, 0), (0.007, 0.007, 0.006), k=0.003)                # knuckle
    S.chain('sSkin', [g + _v(0.02, -0.018, 0.024), g + _v(0.004, -0.028, 0.026), g + _v(-0.01, -0.026, 0.02)],
            [0.0075, 0.0066, 0.0055], k=0.004)                                                     # thumb
    S.ell('sRing', g + _v(0.008, -0.026, 0.008), (0.0065, 0.004, 0.0035), k=0.0)               # a ring


def left_hand(S, J):
    """The left hand raised, palm up under the palantir, long fingers spread round it."""
    wr = J['wrist_l']
    S.cone('sSkin', wr, wr + (J['elbow_l'] - wr) * 0.12, 0.017, 0.02, k=0.008)
    palm = PAL_C + _v(-0.01, 0.012, -PAL_R - 0.016)
    S.ell('sSkin', palm, (0.026, 0.03, 0.012), R=frame_z((0.2, 0.1, 1.0), hint=(1, 0, 0)), k=0.01)
    S.cone('sSkin', wr, palm, 0.018, 0.02, k=0.01)
    for f in range(4):
        a = math.radians(-150 + 48 * f)                         # round the stone's lower half, from the front
        d = _v(math.cos(a), math.sin(a), 0.0)
        p0 = palm + d * 0.02 + _v(0, 0, 0.004)
        p1 = PAL_C + d * (PAL_R + 0.008) + _v(0, 0, -0.03)
        p2 = PAL_C + d * (PAL_R + 0.006) + _v(0, 0, -0.004)
        S.chain('sSkin', [p0, p1, p2], [0.0064, 0.0056, 0.0046], k=0.003)
    a = math.radians(70)                                        # the thumb up the stone's back-left
    d = _v(math.cos(a), math.sin(a), 0.0)
    S.chain('sSkin', [palm + _v(-0.02, -0.004, 0.006), PAL_C + d * (PAL_R + 0.008) + _v(-0.02, 0, -0.035),
                      PAL_C + d * (PAL_R + 0.006) + _v(-0.026, 0, -0.012)], [0.008, 0.0065, 0.0052], k=0.004)


def staff(S, J):
    """The black staff of Orthanc: a tall shaft with rings, its head a claw of curved tines round the white stone."""
    x, y = STAFF
    S.cone('sStaff', (x, y, 0.0), (x, y, STAFF_TOP), 0.0105, 0.012, k=0.0)
    for z in (0.02, 0.45, 0.86, STAFF_TOP - 0.03):
        S.cone('sStaff', (x, y, z), (x, y, z + 0.018), 0.017, 0.017, k=0.003)
    S.cone('sStaff', (x, y, STAFF_TOP - 0.02), (x, y, STAFF_TOP + 0.03), 0.014, 0.024, k=0.004)        # the collar
    c = STONE_C
    S.ell('sStone', c, (0.026, 0.026, 0.034), k=0.0)
    n = 6
    for i in range(n):
        a = 2 * math.pi * i / n + 0.3
        d = _v(math.cos(a), math.sin(a), 0.0)
        p0 = _v(x, y, STAFF_TOP + 0.025) + d * 0.012
        p1 = c + d * 0.046 + _v(0, 0, -0.045)
        p2 = c + d * 0.054 + _v(0, 0, 0.0)
        p3 = c + d * 0.04 + _v(0, 0, 0.05)
        p4 = c + d * 0.012 + _v(0, 0, 0.085 + 0.012 * (i % 2))                 # the points, curling in over it
        pts = spline([p0, p1, p2, p3, p4], 3)
        S.chain('sStaff', pts, [0.0075 * (1.0 - 0.8 * k_ / (len(pts) - 1)) + 0.0012 for k_ in range(len(pts))],
                k=0.002)
        S.cone('sStaff', p2, p2 + d * 0.022 + _v(0, 0, -0.008), 0.004, 0.0008, k=0.0015)  # a barb outwards


def palantir(S):
    S.ell('sPal', PAL_C, (PAL_R, PAL_R, PAL_R), k=0.0)


def sculpt(origin, rng):
    J = pose()
    S = Sculpt(origin, (-0.33, -0.32, -0.005), (0.32, 0.25, 1.30))
    body(S, J, rng)
    arms(S, J, rng)
    head(S, J, rng)
    hair_and_beard(S, J, rng)
    right_hand(S, J)
    left_hand(S, J)
    staff(S, J)
    palantir(S)

    # cloth: deep vertical folds in the long robes (deeper towards the hem), fine creases everywhere on the cloth
    keep = [(J['head'], 0.13), (PAL_C, 0.11), (J['grip'], 0.06), (STONE_C, 0.12), (J['wrist_l'], 0.05)]
    sx_, sy_ = STAFF

    def folds(X, Y, Z):
        P = np.stack([X, Y, Z], 1)
        q = (P - S.o) / H
        w = np.ones(len(X))
        for cc, r in keep:
            d = np.linalg.norm(q - cc, axis=1) / r
            w *= np.clip((d - 1.0) / 0.25, 0, 1)
        dst = np.hypot(q[:, 0] - sx_, q[:, 1] - sy_)
        w *= np.clip((dst - 0.02) / 0.02, 0, 1)                           # not on the staff
        a = np.arctan2(q[:, 1] - 0.03, q[:, 0])
        low = np.clip((0.62 - q[:, 2]) / 0.45, 0, 1)
        n1 = sdf.vnoise3(q[:, 0] * 10, q[:, 1] * 10, q[:, 2] * 3, 7)
        fold = np.sin(a * 16 + n1 * 5.0) * (0.0035 + 0.0055 * low) * low
        n2 = sdf.ridged3(q[:, 0] * 40, q[:, 1] * 40, q[:, 2] * 12, 3, 13)
        return H * (fold + 0.0012 * (n2 - 0.5)) * w
    S.F.displace(folds, band=0.012 * H)
    V, T = S.F.mesh()
    V, T = sdf.drop_small(V, T, min_tris=60)
    V = sdf.smooth_mesh(V, T, iters=1, lam=0.4)
    print('  Saruman: sculpt %d tris, %d tagged primitives' % (len(T), len(S.tagged)))
    return V, T, S.tagged, J


def materials(cen, tagged):
    best = np.full(len(cen), 1e9)
    out = np.full(len(cen), 'sRobe', dtype=object)
    X, Y, Z = cen[:, 0], cen[:, 1], cen[:, 2]
    for tag, (f, bb) in tagged:
        lo, hi = bb[0] - 0.02 * H, bb[1] + 0.02 * H
        sel = np.nonzero((X > lo[0]) & (X < hi[0]) & (Y > lo[1]) & (Y < hi[1]) & (Z > lo[2]) & (Z < hi[2]))[0]
        if not len(sel):
            continue
        d = np.abs(f(X[sel], Y[sel], Z[sel]))
        if tag in ('sEye', 'sRing', 'sBrow', 'sStone'):
            d = d * 0.5
        m = d < best[sel]
        best[sel[m]] = d[m]
        out[sel[m]] = tag
    return out


def build(b, origin, seed=1954):
    """Into a blib Builder; origin = the floor point between his feet (world, in-game units). Returns the world
    positions of the palantir's centre and the white stone in the staff's claw."""
    palette()
    rng = np.random.default_rng(seed)
    V, T, tagged, J = sculpt(origin, rng)
    Vd, Td = sdf.decimate(V, T, TARGET_TRIS, name='saruman')
    sdf.add_to_builder(b, Vd, Td, lambda cen: list(materials(cen, tagged)), hires=(V, T))
    print('  Saruman: %d verts / %d tris in game' % (len(Vd), len(Td)))
    return world_points(origin)


def world_points(origin):
    o = _v(*origin)
    return dict(palantir=o + PAL_C * H, stone=o + STONE_C * H, pal_r=PAL_R * H)
