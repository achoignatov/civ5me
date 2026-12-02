"""Bilbo Baggins for Bag End v12e (2026-11-30, the user: "detailed as hell ... curly hair, his jacket and pants
details ... sitting on the grass bare-foot ... smoking his pipe" in the shade of the left oak, screenshots/bilbo.png).

Sculpted in signed distance fields (tools/landmarks/sdf.py, Denethor's and the Balrog's way): the full-resolution
sculpt is the source of the baked AO and relief shading, the game mesh is it decimated, so every curl, crease and
button shows in the texture though the mesh is light. Authored in FIGURE units (his standing height H = 1; origin =
the ground under his seat, facing -Y = the game's camera, Z up), placed by bag_end.

Bilbo after The Hobbit (ch. 1: "a very well-to-do hobbit", fond of his pipe; the films' Bag End): hobbit proportions
(a big round head a sixth of his height, short legs, large hands and feet), "thick curling brown hair", pointed ears,
bare feet with "natural leathery soles and thick warm brown hair" on top. He sits on the slope leaning back on his
left hand planted behind him, knees up, bare feet flat on the grass below, his right elbow out and the right hand
holding his pipe's bowl, the stem between his lips. Dress after the films: a cream linen shirt (collar points, cuffs
showing), a burgundy waistcoat with brass buttons and a watch chain, a brown corduroy jacket open in front (lapels,
pocket flaps, turned-back cuffs, its skirts on the grass round him), dark olive breeches to mid-calf with buttoned
bands below the knee.
"""
import math

import numpy as np

import blib
import sdf
from blib import material, hexcol as h

H = 13.0                       # his standing height (in-game units): the round door is 14.4 across
STEP = 0.0036                  # sculpt grid (figure units): 0.047 in-game units
TARGET_TRIS = 40000


def palette():
    material('bSkin', h('d2a184'), h('c4937a'), spec=0.22, refl=12)
    blib.PALETTE['bSkin'].update(scale=0.04, cavity=0.7)
    material('bLip', h('b0726a'), h('a56860'), spec=0.3, refl=14)
    material('bHair', h('6a4326'), h('583720'), spec=0.32, refl=18)      # thick curling brown hair
    blib.PALETTE['bHair'].update(scale=0.03, cavity=0.95)
    material('bFootHair', h('5e3c22'), h('4f321c'), spec=0.2, refl=10)
    blib.PALETTE['bFootHair'].update(scale=0.02, cavity=0.9)
    material('bShirt', h('ece4cf'), h('dfd6c0'), spec=0.2, refl=12)        # cream linen
    blib.PALETTE['bShirt'].update(scale=0.05, cavity=0.6, vcracks=(0.35, 0.08))
    material('bWaist', h('7d2a22'), h('6e231d'), spec=0.35, refl=22)       # burgundy, a faint gold figure
    blib.PALETTE['bWaist'].update(scale=0.05, cavity=0.6, speckle=[(30.0, 0.05, h('a0743a')), (22.0, 0.04, h('5c1c17'))])
    material('bBrass', h('d2aa52'), spec=0.95, refl=180, ao=True)
    material('bJacket', h('5c4330'), h('4f3928'), spec=0.18, refl=10)      # brown corduroy: fine vertical ribs
    blib.PALETTE['bJacket'].update(scale=0.05, cavity=0.75, vcracks=(3.5, 0.22))
    material('bCuff', h('3f2f22'), h('362819'), spec=0.25, refl=14)        # velvet cuffs and collar
    blib.PALETTE['bCuff'].update(scale=0.04, cavity=0.7)
    material('bBreech', h('4a4a32'), h('3f3f2a'), spec=0.15, refl=8)       # dark olive wool
    blib.PALETTE['bBreech'].update(scale=0.05, cavity=0.7, vcracks=(0.6, 0.1))
    material('bBand', h('35321f'), h('2c2a1a'), spec=0.2, refl=10)
    material('bPipe', h('3a2314'), h('4a2e1a'), spec=0.65, refl=60)        # polished briar
    material('bEmber', h('ff7a26'), ao=False)
    blib.PALETTE['bEmber'].update(solid=True)
    material('bEye', h('3a2b1e'), spec=0.9, refl=120)
    material('bNail', h('e0bfa8'), h('d4b29a'), spec=0.4, refl=20)


# --------------------------------------------------------------------------------------------- geometry helpers
def _v(*a):
    return np.array(a, float)


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-12)


def frame_z(d, hint=(0.0, 0.0, 1.0)):
    """A rotation whose local Z is d (local X roughly across the hint)."""
    z = unit(d)
    x = np.cross(hint, z)
    if np.linalg.norm(x) < 1e-6:
        x = np.cross((1.0, 0.0, 0.0), z)
    x = unit(x)
    y = np.cross(z, x)
    return np.stack([x, y, z], 1)


def ik(a, c, l1, l2, pole):
    """Two-bone IK: the middle joint between a and c (bone lengths l1, l2), bent towards pole."""
    a, c = _v(*a), _v(*c)
    d = c - a
    L = np.linalg.norm(d)
    L = min(L, (l1 + l2) * 0.999)
    u = d / (np.linalg.norm(d) + 1e-12)
    x = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
    hh = math.sqrt(max(0.0, l1 * l1 - x * x))
    p = _v(*pole) - u * (u @ _v(*pole))
    p = unit(p)
    return a + u * x + p * hh


def rz(deg):
    a = math.radians(deg)
    return np.array([[math.cos(a), -math.sin(a), 0.0], [math.sin(a), math.cos(a), 0.0], [0.0, 0.0, 1.0]])


class Sculpt:
    """Primitives into a field (world units) with a tag each (for the materials). The figure is turned by `yaw`
    degrees about Z (facing -Y at 0)."""
    def __init__(self, origin, lo, hi, yaw=0.0):
        self.o = _v(*origin)
        self.R = rz(yaw)
        r = max(abs(lo[0]), abs(hi[0]), abs(lo[1]), abs(hi[1]))       # the turned box: a square round the seat
        self.F = sdf.Field(self.o + _v(-r, -r, lo[2]) * H, self.o + _v(r, r, hi[2]) * H, STEP * H, far=0.05 * H)
        self.tagged = []

    def W(self, p):
        return self.o + self.R @ (_v(*p) * H)

    def ell(self, tag, c, r, R=None, k=0.006, sub=False):
        prim = sdf.ellipsoid(self.W(c), _v(*r) * H, self.R @ (np.eye(3) if R is None else np.asarray(R)[:3, :3]))
        self._put(tag, prim, k, sub)

    def cone(self, tag, a, b, ra, rb, k=0.006, sub=False):
        prim = sdf.cone(self.W(a), self.W(b), ra * H, rb * H)
        self._put(tag, prim, k, sub)

    def box(self, tag, c, half, R=None, rad=0.004, k=0.004):
        prim = sdf.rbox(self.W(c), _v(*half) * H, self.R @ (np.eye(3) if R is None else np.asarray(R)[:3, :3]),
                        rad * H)
        self._put(tag, prim, k, False)

    def chain(self, tag, pts, radii, k=0.004):
        for i in range(len(pts) - 1):
            self.cone(tag, pts[i], pts[i + 1], radii[i], radii[i + 1], k)

    def _put(self, tag, prim, k, sub):
        if sub:
            self.F.sub(prim, k * H)
        else:
            self.F.add(prim, k * H)
            self.tagged.append((tag, prim))


# --------------------------------------------------------------------------------------------- the pose
def pose(g):
    """Joint positions (figure units) for the seated pose on the ground g(x, y) (figure units, 0 under his seat)."""
    J = {}
    J['pelvis'] = _v(0.0, 0.03, 0.10)
    J['belly'] = _v(0.0, -0.002, 0.19)
    J['chest'] = _v(0.0, 0.04, 0.30)
    J['neck'] = _v(0.0, 0.068, 0.415)
    J['head'] = _v(0.0, 0.058, 0.505)
    for s, sx in (('l', 1.0), ('r', -1.0)):
        hip = _v(sx * 0.072, 0.03, 0.105)
        J['hip_' + s] = hip
        # the foot: flat on the slope below him, the leg comfortably bent (hip to ankle 0.40)
        ax = sx * 0.125
        ay = -0.33
        for _ in range(8):
            az = g(ax, ay) + 0.045
            dz = hip[2] - az
            dy = math.sqrt(max(0.01, 0.40 ** 2 - dz * dz - (ax - hip[0]) ** 2))
            ay = hip[1] - dy
        ank = _v(ax, ay, g(ax, ay) + 0.045)
        J['ankle_' + s] = ank
        J['knee_' + s] = ik(hip, ank, 0.25, 0.24, (sx * 0.15, -0.4, 1.0))
        J['shoulder_' + s] = _v(sx * 0.122, 0.085, 0.39)
    # left hand planted behind him on the slope (fingers back), right hand at the pipe's bowl
    lw = _v(0.165, 0.24, 0.0)
    lw[2] = g(lw[0], lw[1]) + 0.028
    J['wrist_l'] = lw
    J['elbow_l'] = ik(J['shoulder_l'], lw, 0.18, 0.18, (1.0, 0.6, 0.1))
    J['mouth'] = J['head'] + _v(0.0, -0.094, -0.053)
    J['bowl'] = _v(-0.046, -0.152, 0.418)                  # the bottom of the pipe's bowl
    J['wrist_r'] = _v(-0.074, -0.118, 0.372)
    J['elbow_r'] = ik(J['shoulder_r'], J['wrist_r'], 0.18, 0.16, (-1.0, -0.15, -0.9))
    return J


# --------------------------------------------------------------------------------------------- the sculpt
def head(S, J, rng):
    c = J['head']
    hc = lambda d: c + _v(*d)                                                   # noqa: E731
    S.ell('bSkin', c, (0.074, 0.078, 0.082), k=0.0)                             # cranium
    S.ell('bSkin', hc((0, -0.03, -0.035)), (0.058, 0.05, 0.05), k=0.018)       # face, cheeks, jaw
    S.ell('bSkin', hc((0, -0.052, -0.072)), (0.026, 0.022, 0.018), k=0.012)    # chin
    for sx in (-1, 1):
        S.ell('bSkin', hc((sx * 0.034, -0.062, -0.022)), (0.02, 0.016, 0.016), k=0.012)   # cheekbones
        S.ell('bSkin', hc((sx * 0.026, -0.064, 0.016)), (0.019, 0.01, 0.007), k=0.008)    # brows
        S.ell('bSkin', hc((sx * 0.024, -0.062, 0.0)), (0.016, 0.012, 0.011), k=0.004, sub=True)  # eye sockets
        S.ell('bEye', hc((sx * 0.024, -0.058, 0.0)), (0.0105, 0.009, 0.0095), k=0.0)  # eyes
        S.ell('bSkin', hc((sx * 0.024, -0.064, 0.008)), (0.013, 0.006, 0.004), k=0.002)  # upper lids
        S.ell('bSkin', hc((sx * 0.044, -0.05, -0.05)), (0.012, 0.012, 0.015), k=0.012)   # jowls of a smile
        # the ears: rounded below, rising to a POINT behind the curls
        e = hc((sx * 0.074, 0.006, -0.005))
        R = frame_z((sx * 0.25, 0.25, 1.0))
        S.ell('bSkin', e, (0.008, 0.017, 0.024), R=R, k=0.006)
        S.cone('bSkin', e + _v(0, 0.002, 0.012), e + _v(sx * 0.012, 0.012, 0.05), 0.012, 0.002, k=0.004)
        S.ell('bSkin', e + _v(sx * 0.006, -0.004, 0.0), (0.004, 0.009, 0.014), R=R, k=0.003, sub=True)
    # the nose: a straight bridge, a rounded tip a little upturned, the nostrils
    S.cone('bSkin', hc((0, -0.068, 0.006)), hc((0, -0.088, -0.026)), 0.009, 0.011, k=0.008)
    S.ell('bSkin', hc((0, -0.09, -0.03)), (0.012, 0.011, 0.01), k=0.006)
    for sx in (-1, 1):
        S.ell('bSkin', hc((sx * 0.011, -0.082, -0.034)), (0.007, 0.007, 0.006), k=0.005)
        S.ell('bSkin', hc((sx * 0.008, -0.088, -0.038)), (0.0035, 0.004, 0.003), k=0.002, sub=True)
        S.cone('bSkin', hc((sx * 0.016, -0.078, -0.038)), hc((sx * 0.03, -0.068, -0.06)), 0.003, 0.002,
               k=0.003, sub=True)                                                # the smile lines
    # the mouth round the pipe's stem: lips a little pursed, the corner on the pipe side drawn up
    S.ell('bLip', hc((0, -0.083, -0.048)), (0.019, 0.008, 0.005), k=0.004)
    S.ell('bLip', hc((0, -0.08, -0.058)), (0.017, 0.008, 0.006), k=0.004)
    S.cone('bSkin', hc((-0.02, -0.085, -0.053)), hc((0.02, -0.085, -0.053)), 0.0024, 0.0024, k=0.002, sub=True)
    # the hair: a cap of curls over the skull, thick at the back and sides, down over the ears' roots and the nape,
    # a fringe of curls over the brow; each curl a little helix of beads (hundreds: the bake reads every one)
    S.ell('bHair', hc((0, 0.03, 0.03)), (0.077, 0.075, 0.08), k=0.01)
    S.ell('bHair', hc((0, 0.04, -0.03)), (0.07, 0.05, 0.06), k=0.02)               # the back of the head, nape
    n = 520
    gold = math.pi * (3 - math.sqrt(5))
    made = 0
    for i in range(n):
        zz = 1 - 2 * (i + 0.5) / n
        rr = math.sqrt(1 - zz * zz)
        d = _v(rr * math.cos(gold * i), rr * math.sin(gold * i), zz)
        front = d[1] < -0.35
        if front and d[2] < 0.42:            # the face
            continue
        if d[2] < -0.45 or (d[2] < -0.1 and d[1] < 0.15 and abs(d[0]) < 0.7):   # jaw, throat
            continue
        if abs(d[0]) > 0.75 and -0.45 < d[2] < 0.15 and d[1] < 0.25:            # in front of the ears: sideburns
            if rng.random() < 0.5:
                continue
        p = c + _v(0, 0.02, 0.02) + d * _v(0.079, 0.082, 0.084)
        curl(S, p, d, rng, big=1.0 + 0.25 * (d[2] < 0.3))
        made += 1
    return made


def curl(S, p, nrm, rng, big=1.0, tag='bHair', r0=0.0095):
    """One curl: a short helix of beads standing out of the surface along nrm, winding as it falls."""
    n = unit(nrm)
    t = unit(np.cross(n, _v(0.3, 0.2, 1.0)))
    b = np.cross(n, t)
    rad = r0 * 1.05 * big * rng.uniform(0.8, 1.2)
    ph = rng.uniform(0, 2 * math.pi)
    turns = rng.uniform(1.0, 1.6)
    down = _v(0, 0, -1)
    pts, radii = [], []
    for k in range(7):
        u = k / 6
        a = ph + 2 * math.pi * turns * u
        q = p + n * (0.004 + 0.012 * u) * big + (t * math.cos(a) + b * math.sin(a)) * rad + down * 0.008 * u * big
        pts.append(q)
        radii.append((0.0072 - 0.003 * u) * big)
    S.chain(tag, pts, radii, k=0.002)


def torso(S, J, rng):
    # the body under the clothes (the shirt where it shows: the collar, the V of the waistcoat, the cuffs)
    S.ell('bBreech', J['pelvis'], (0.1, 0.085, 0.07), k=0.0)
    S.ell('bBreech', J['pelvis'] + _v(0, 0.035, -0.02), (0.095, 0.07, 0.06), k=0.02)       # seat
    S.ell('bWaist', J['belly'], (0.104, 0.088, 0.085), k=0.03)                             # a comfortable belly
    S.ell('bWaist', J['chest'], (0.112, 0.075, 0.095), k=0.03)
    S.ell('bJacket', J['chest'] + _v(0, 0.022, 0.07), (0.12, 0.072, 0.052), k=0.02)        # shoulders (the jacket)
    S.cone('bSkin', J['chest'] + _v(0, 0.02, 0.09), J['neck'] + _v(0, 0.0, 0.03), 0.034, 0.03, k=0.012)   # neck
    S.cone('bShirt', J['neck'] + _v(0, -0.002, -0.006), J['neck'] + _v(0, 0.0, 0.012), 0.038, 0.036, k=0.003)
    for sx in (-1, 1):                                                                     # collar points
        R = frame_z((sx * 0.4, -0.5, -0.9))
        S.box('bShirt', J['neck'] + _v(sx * 0.024, -0.034, -0.012), (0.014, 0.003, 0.02), R=R, rad=0.002)
    # the waistcoat's buttons and the watch chain to the right pocket
    def front_y(z, x=0.0):                     # the waistcoat's front surface (the chest and belly ellipsoids)
        yb = J['belly'][1] - 0.088 * math.sqrt(max(0.0, 1 - (x / 0.104) ** 2 - ((z - J['belly'][2]) / 0.085) ** 2))
        yc = J['chest'][1] - 0.075 * math.sqrt(max(0.0, 1 - (x / 0.112) ** 2 - ((z - J['chest'][2]) / 0.095) ** 2))
        return min(yb, yc)
    for i in range(6):
        z = 0.355 - 0.031 * i
        S.ell('bBrass', _v(0.0, front_y(z) - 0.001, z), (0.0065, 0.004, 0.0065), k=0.0)
    for i in range(12):                        # the watch chain, sagging to the right pocket
        u = i / 11
        x, z = -0.075 * u, 0.25 - 0.04 * math.sin(math.pi * u) - 0.01 * u
        S.ell('bBrass', _v(x, front_y(z, x) - 0.002, z), (0.0035, 0.0035, 0.0028), k=0.0)
    # the jacket: open in front; back, sides, shoulders, lapels, pocket flaps, its skirts on the grass
    S.ell('bJacket', J['chest'] + _v(0, 0.04, 0.0), (0.126, 0.07, 0.11), k=0.012)          # back
    for sx in (-1, 1):
        S.ell('bJacket', J['chest'] + _v(sx * 0.085, 0.005, -0.03), (0.05, 0.075, 0.12), k=0.015)    # sides
        S.ell('bJacket', J['shoulder_' + ('l' if sx > 0 else 'r')] + _v(-sx * 0.01, 0, 0.006),
              (0.05, 0.05, 0.035), k=0.02)                                                  # shoulders
        R = frame_z((sx * -0.25, 0.25, 1.0), hint=(0, -1, 0))
        S.box('bJacket', J['chest'] + _v(sx * 0.058, -0.066, 0.04), (0.02, 0.0035, 0.066), R=R, rad=0.003, k=0.006)
        S.box('bJacket', J['belly'] + _v(sx * 0.085, -0.055, -0.04), (0.028, 0.006, 0.012),
              R=frame_z((sx * 0.6, -0.8, 0.0)), rad=0.003, k=0.003)                         # pocket flaps
        S.ell('bBrass', J['belly'] + _v(sx * 0.07, -0.074, -0.024), (0.005, 0.003, 0.005), k=0.0)
    S.cone('bCuff', J['neck'] + _v(0, 0.03, -0.01), J['neck'] + _v(0, 0.024, 0.024), 0.054, 0.05, k=0.008)  # collar
    S.ell('bJacket', _v(0.0, 0.07, 0.035), (0.15, 0.1, 0.03), k=0.03)                      # skirts on the grass
    for sx in (-1, 1):
        S.ell('bJacket', _v(sx * 0.12, 0.0, 0.04), (0.04, 0.09, 0.035), k=0.03)


def arms(S, J, rng):
    for s, sx in (('l', 1.0), ('r', -1.0)):
        sh, el, wr = J['shoulder_' + s], J['elbow_' + s], J['wrist_' + s]
        S.cone('bJacket', sh, el, 0.042, 0.036, k=0.012)                                     # sleeves
        S.ell('bJacket', el, (0.037, 0.037, 0.037), k=0.01)
        S.cone('bJacket', el, wr + (el - wr) * 0.12, 0.036, 0.032, k=0.008)
        cuff = wr + (el - wr) * 0.12
        S.cone('bCuff', cuff, cuff + (el - wr) * 0.17, 0.038, 0.037, k=0.003)                 # turned-back cuffs
        for k_ in range(2):
            S.ell('bBrass', cuff + (el - wr) * (0.05 + 0.08 * k_) + unit(np.cross(el - wr, (0, 0, 1))) * 0.037 * sx,
                  (0.004, 0.004, 0.004), k=0.0)
        S.cone('bShirt', wr + (el - wr) * 0.1, wr - (el - wr) * 0.02, 0.031, 0.026, k=0.004)  # the shirt's cuff
        # folds at the elbow and along the forearm
        for k_ in range(3):
            q = el + (wr - el) * (0.2 + 0.18 * k_)
            S.cone('bJacket', q, q + (wr - el) * 0.05, 0.035, 0.033, k=0.006)
    # left hand flat on the grass behind him, fingers back and a little out
    wl = J['wrist_l']
    fw = unit(_v(0.25, 1.0, 0.0))
    side = unit(np.cross(fw, (0, 0, 1)))
    palm = wl + fw * 0.03 + _v(0, 0, -0.004)
    S.ell('bSkin', palm, (0.025, 0.032, 0.011), R=frame_z((0, 0, 1), hint=tuple(fw)), k=0.008)
    S.cone('bSkin', wl + _v(0, 0, 0.004), wl + (J['elbow_l'] - wl) * 0.15, 0.019, 0.022, k=0.008)   # wrist
    for f in range(4):
        base = palm + fw * 0.026 + side * (f - 1.5) * 0.0125
        spread = unit(fw + side * (f - 1.5) * 0.18)
        L = (0.034, 0.04, 0.038, 0.03)[f]
        pts = [base, base + spread * L * 0.45 + _v(0, 0, 0.004), base + spread * L + _v(0, 0, -0.002)]
        S.chain('bSkin', pts, [0.0068, 0.006, 0.0052], k=0.003)
        S.ell('bNail', pts[-1] + _v(0, 0, 0.0035), (0.004, 0.005, 0.0015), k=0.0)
    S.chain('bSkin', [palm - side * 0.022 + fw * 0.0, palm - side * 0.038 + fw * 0.02, palm - side * 0.045 + fw * 0.04],
            [0.0085, 0.0072, 0.006], k=0.004)                                                 # thumb
    # right hand round the pipe's bowl: the palm below and behind it, fingers curled round its far side, the thumb
    # along the stem
    wr = J['wrist_r']
    bowl = J['bowl']
    S.cone('bSkin', wr, wr + (J['elbow_r'] - wr) * 0.15, 0.019, 0.022, k=0.008)
    palm = wr + (bowl - wr) * 0.45 + _v(-0.006, 0.006, -0.006)
    S.ell('bSkin', palm, (0.022, 0.016, 0.03), R=frame_z(bowl - wr, hint=(1, 0, 0)), k=0.01)
    for f in range(4):
        z = bowl[2] + 0.004 + 0.0105 * (f - 0.5) * 0.9 - 0.006
        a0 = -2.4
        pts = []
        for k_ in range(4):
            a = a0 + 0.95 * k_
            pts.append(_v(bowl[0] + 0.024 * math.cos(a), bowl[1] + 0.024 * math.sin(a), z - 0.002 * k_))
        pts[0] = palm + _v(0.006, -0.01, (f - 1.5) * 0.009)
        S.chain('bSkin', pts, [0.0066, 0.0062, 0.0058, 0.005], k=0.003)
    tb = palm + _v(0.012, -0.004, 0.022)
    S.chain('bSkin', [tb, tb + _v(0.012, -0.012, 0.014), tb + _v(0.02, -0.03, 0.022)], [0.008, 0.007, 0.0058], k=0.004)


def legs(S, J, rng):
    for s, sx in (('l', 1.0), ('r', -1.0)):
        hp, kn, an = J['hip_' + s], J['knee_' + s], J['ankle_' + s]
        S.cone('bBreech', hp, kn, 0.064, 0.047, k=0.02)                                       # thighs
        S.ell('bBreech', hp + (kn - hp) * 0.4, (0.06, 0.062, 0.062), k=0.02)
        S.ell('bBreech', kn, (0.046, 0.046, 0.046), k=0.01)                                   # knee
        mid = kn + (an - kn) * 0.42
        S.cone('bBreech', kn, mid, 0.045, 0.041, k=0.008)
        S.ell('bBreech', kn + (an - kn) * 0.24 + unit(np.cross(an - kn, (sx, 0, 0))) * 0.006, (0.042, 0.042, 0.05),
              R=frame_z(an - kn), k=0.012)                                                    # the calf's fullness
        S.cone('bBand', mid, mid + (an - kn) * 0.06, 0.044, 0.043, k=0.002)                   # the band
        for k_ in range(2):
            S.ell('bBrass', mid + (an - kn) * (0.015 + 0.03 * k_) + unit(np.cross(an - kn, (0, 0, 1))) * -0.044 * sx,
                  (0.0045, 0.0045, 0.0045), k=0.0)
        S.cone('bSkin', mid + (an - kn) * 0.04, an, 0.034, 0.028, k=0.006)                   # the bare shin
        # creases: across the back of the knee and over the thigh's top
        for k_ in range(3):
            q = hp + (kn - hp) * (0.55 + 0.12 * k_)
            S.cone('bBreech', q, q + (kn - hp) * 0.04, 0.061 - 0.004 * k_, 0.06 - 0.004 * k_, k=0.004)
        foot(S, an, sx, rng)


def foot(S, an, sx, rng):
    """A big bare hobbit foot, flat on the grass: ankle bones, a high instep, the heel, five toes (the big toe
    large), nails, and thick curling brown hair on top."""
    fw = _v(sx * 0.12, -1.0, 0.0)
    fw = unit(fw)
    side = unit(np.cross(fw, (0, 0, 1)))
    gz = an[2] - 0.045
    S.ell('bSkin', an + _v(0, 0.004, 0.0), (0.03, 0.03, 0.03), k=0.008)
    for e in (-1, 1):
        S.ell('bSkin', an + side * 0.026 * e + _v(0, 0, 0.004), (0.008, 0.009, 0.009), k=0.006)   # ankle bones
    S.ell('bSkin', _v(an[0], an[1], gz) - fw * 0.03 + _v(0, 0, 0.02), (0.03, 0.034, 0.022), k=0.012)  # heel
    mid = _v(an[0], an[1], gz) + fw * 0.06
    S.ell('bSkin', mid + _v(0, 0, 0.022), (0.046, 0.072, 0.024), R=frame_z((0, 0, 1), hint=tuple(fw)), k=0.016)
    S.cone('bSkin', an + _v(0, 0, -0.006), mid + fw * 0.03 + _v(0, 0, 0.014), 0.03, 0.026, k=0.016)   # instep
    ball = _v(an[0], an[1], gz) + fw * 0.125
    S.ell('bSkin', ball + _v(0, 0, 0.016), (0.05, 0.026, 0.018), R=frame_z((0, 0, 1), hint=tuple(fw)), k=0.012)
    toes = [(-0.032, 0.012, 0.0125), (-0.011, 0.006, 0.0095), (0.007, 0.002, 0.0088), (0.023, -0.003, 0.008),
            (0.037, -0.01, 0.0072)]
    for i, (o, f, r) in enumerate(toes):
        o *= -sx                                                    # the big toe on the inside
        b0 = ball + side * o + fw * (0.018 + f) + _v(0, 0, 0.013)
        b1 = b0 + fw * (0.022 + 0.004 * (i == 0)) + _v(0, 0, -0.002)
        S.cone('bSkin', b0, b1, r, r * 0.92, k=0.004)
        S.ell('bNail', b1 + fw * 0.004 + _v(0, 0, r * 0.55), (r * 0.7, r * 0.6, r * 0.22), k=0.0)
    for i in range(60):                                             # the hair on top, close and thick
        u, v_ = rng.uniform(0.1, 0.9), rng.uniform(-0.85, 0.85)
        p = _v(an[0], an[1], gz) + fw * (0.02 + 0.1 * u) + side * v_ * 0.032 + _v(0, 0, 0.04 - 0.016 * u)
        curl(S, p, _v(0, 0, 1) + fw * 0.6, rng, big=0.42, tag='bFootHair')


def pipe(S, J):
    """His pipe: a curved briar stem from his lips down and out to a round bowl held in his right hand, the
    tobacco glowing in it."""
    m, b = J['mouth'], J['bowl']
    S.ell('bPipe', m + _v(0, -0.004, 0), (0.0055, 0.008, 0.0045), k=0.0)               # the bit
    pts = [m, m + _v(-0.008, -0.04, -0.012), m + _v(-0.026, -0.08, -0.03), b + _v(0.012, 0.006, 0.012),
           b + _v(0.0, 0.0, 0.012)]
    S.chain('bPipe', pts, [0.0052, 0.0058, 0.0066, 0.0075, 0.009], k=0.003)
    S.cone('bPipe', b, b + _v(0, 0, 0.045), 0.017, 0.019, k=0.004)                       # the bowl
    S.cone('bPipe', b + _v(0, 0, 0.022), b + _v(0, 0, 0.06), 0.013, 0.014, k=0.002, sub=True)
    S.ell('bEmber', b + _v(0, 0, 0.037), (0.0125, 0.0125, 0.004), k=0.0)               # glowing tobacco


def sculpt(origin, g, rng, yaw=0.0):
    """The whole figure (world units, origin = the ground under his seat), meshed: returns (V, T, tagged)."""
    J = pose(g)
    lo = (-0.3, -0.56, min(-0.05, min(g(x, y) for x in (-0.2, 0.2) for y in (-0.5, -0.3)) - 0.06))
    S = Sculpt(origin, lo, (0.3, 0.36, 0.64), yaw)
    torso(S, J, rng)
    arms(S, J, rng)
    legs(S, J, rng)
    nh = head(S, J, rng)
    pipe(S, J)
    # cloth creases: fine ridged noise on the clothes (not on the face, the hands, the feet or the hair)
    keep = [(J['head'], 0.13), (J['wrist_l'] + (J['wrist_l'] - J['elbow_l']) * 0.3, 0.07),
            (J['wrist_r'], 0.07), (J['ankle_l'], 0.12), (J['ankle_r'], 0.12), (J['bowl'], 0.05)]

    def creases(X, Y, Z):
        P = np.stack([X, Y, Z], 1)
        w = np.ones(len(X))
        for c, r in keep:
            d = np.linalg.norm(P - S.W(c), axis=1) / (r * H)
            w *= np.clip((d - 1.0) / 0.25, 0, 1)
        q = P / H
        n = sdf.ridged3(q[:, 0] * 38, q[:, 1] * 38, q[:, 2] * 14, 3, 11)
        return (0.0016 * H) * (n - 0.5) * w
    S.F.displace(creases, band=0.01 * H)
    V, T = S.F.mesh()
    V, T = sdf.drop_small(V, T, min_tris=60)
    V = sdf.smooth_mesh(V, T, iters=1, lam=0.4)
    print('  Bilbo: sculpt %d tris, %d curls on his head, %d tagged primitives' % (len(T), nh, len(S.tagged)))
    return V, T, S.tagged, J


def materials(cen, tagged):
    """Each face's material: the tag of the primitive whose surface it lies on (the one nearest in |distance|)."""
    best = np.full(len(cen), 1e9)
    out = np.full(len(cen), 'bJacket', dtype=object)
    X, Y, Z = cen[:, 0], cen[:, 1], cen[:, 2]
    for tag, (f, bb) in tagged:
        lo, hi = bb[0] - 0.02 * H, bb[1] + 0.02 * H
        sel = np.nonzero((X > lo[0]) & (X < hi[0]) & (Y > lo[1]) & (Y < hi[1]) & (Z > lo[2]) & (Z < hi[2]))[0]
        if not len(sel):
            continue
        d = np.abs(f(X[sel], Y[sel], Z[sel]))
        # small things (buttons, nails, eyes, the ember) win near their surface
        if tag in ('bBrass', 'bNail', 'bEye', 'bEmber', 'bLip'):
            d = d * 0.5
        m = d < best[sel]
        best[sel[m]] = d[m]
        out[sel[m]] = tag
    return out


def build(b, origin, g, seed=1937, yaw=0.0):
    """Into a blib Builder: origin = the world point under his seat, g(x, y) = the ground (figure units)."""
    palette()
    rng = np.random.default_rng(seed)
    V, T, tagged, J = sculpt(origin, g, rng, yaw)
    Vd, Td = sdf.decimate(V, T, TARGET_TRIS, name='bilbo')
    sdf.add_to_builder(b, Vd, Td, lambda cen: list(materials(cen, tagged)), hires=(V, T))
    print('  Bilbo: %d verts / %d tris in game' % (len(Vd), len(Td)))
    return {k: origin + rz(yaw) @ (v * H) for k, v in J.items()}
