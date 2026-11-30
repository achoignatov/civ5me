"""Denethor's last run: the burning Steward runs from the White Tree down the prow of Minas Tirith, throws himself off
its point and falls to the first circle, 82 units below (the user, 2026-11-30: "a human figure engulfed in flames
running from the tree, jumping over the edge and falling to the ground ... the running and falling animation must be
flawless and true to the movie depiction"; The Return of the King, 2003).

Pure numpy (no Blender): the skeleton, the motion and its checks. minas_tirith.py builds his body (Blender) and the
writers turn the motion into the landmark's idle animation.

THE MOTION is synthesised the way a character animator would key it, from running biomechanics:
  * a PATH over the real ground of the Citadel (denethor_env.npz: the lawn, the Tree's roots, the kerb, the paving,
    the prow and the lookout at its point), a speed profile (he bursts out of the Tree's base, accelerates to a
    desperate run, slows for the last two strides) and a cadence that follows the speed;
  * FOOTSTEPS planned on it (stance and swing times from running data: contact 0.12 + 0.45/v s, v in m/s), each foot
    PLANTED in the world through its stance (strike, roll to flat, heel rise about the ball while the toes stay down):
    the legs are solved by two-bone IK to those planted feet, so a foot can not slide;
  * the PELVIS: lowest at mid-stance and highest in flight, rotating with the swinging leg, dropping on the swing
    side, leaning into the curve and with the acceleration; the trunk counter-rotates, the head stays on the way;
  * the ARMS of a man on fire: wide, flailing, out of the run's rhythm now and then;
  * the LEAP: the last foot lands on the lookout at the prow's point, the body gathers and springs up and out, both
    arms flung up; then the FALL: gravity with air drag (terminal speed), the body tilting and turning slowly, arms
    windmilling and legs kicking, straight down the prow's face to the first circle, behind the Great Gate's
    gatehouse (hidden from the game's camera); then, hidden, back under the Tree for the next loop.
Units: in-game (authoring) units, Z up; the figure faces -Y in the rest pose. 1 m = H / 1.8.
"""
import math

import numpy as np

H = 4.5                                   # his height
M = H / 1.8                               # units per metre at his scale
G = 9.81 * M                              # gravity at his scale
ZC = 87.5                                 # the Citadel's floor
LOOP = 10.0
FPS = 240                                 # synthesis rate (the curves are fitted to these samples)
BIND = np.array([-0.6, 0.6, 79.0])        # the bind pose stands here: inside the city, under the Tree (hidden)
ARM_A = math.radians(32.0)                # the rest pose's arms (an A-pose)

# --------------------------------------------------------------------------------------------- the skeleton
REST = {}


def _j(x, y, z):
    return np.array([x, y, z], float) * H


REST['hips'] = _j(0, 0.0, 0.53)
REST['spine'] = _j(0, 0.006, 0.60)
REST['chest'] = _j(0, 0.004, 0.70)
REST['neck'] = _j(0, 0.014, 0.832)
REST['head'] = _j(0, 0.006, 0.893)
HEAD_TOP = _j(0, 0.0, 1.0)
ARM_DIR = {}
for _s, _sx in (('l', 1.0), ('r', -1.0)):          # left = +X (he faces -Y)
    REST['clav_' + _s] = _j(0.02 * _sx, -0.006, 0.818)
    REST['uarm_' + _s] = _j(0.122 * _sx, 0.004, 0.812)
    _d = np.array([_sx * math.sin(ARM_A), 0.0, -math.cos(ARM_A)])
    ARM_DIR[_s] = _d
    REST['farm_' + _s] = REST['uarm_' + _s] + 0.186 * H * _d
    REST['hand_' + _s] = REST['farm_' + _s] + 0.146 * H * _d
    REST['thigh_' + _s] = _j(0.05 * _sx, 0.0, 0.505)
    REST['shin_' + _s] = _j(0.052 * _sx, -0.004, 0.283)
    REST['foot_' + _s] = _j(0.054 * _sx, 0.006, 0.042)
    REST['toe_' + _s] = _j(0.056 * _sx, -0.104, 0.012)
HAND_LEN = 0.108 * H
L_THIGH = float(np.linalg.norm(REST['shin_l'] - REST['thigh_l']))
L_SHIN = float(np.linalg.norm(REST['foot_l'] - REST['shin_l']))
L_LEG = L_THIGH + L_SHIN
ANKLE_H = REST['foot_l'][2]                                   # ankle above the sole
TOE_REL = REST['toe_l'] - REST['foot_l']                      # toe joint (ball) from the ankle, in the foot frame
HEEL_PT = np.array([0.0, 0.05 * H, -ANKLE_H])                 # sole points in the foot frame (from the ankle)
BALL_PT = np.array([0.0, TOE_REL[1], -ANKLE_H])
TIP_PT = np.array([0.0, -0.052 * H, -0.012 * H])              # toe tip from the toe joint (toe frame)

PARENT = {'mover': 'root', 'hips': 'mover', 'spine': 'hips', 'chest': 'spine', 'neck': 'chest', 'head': 'neck'}
for _s in 'lr':
    PARENT.update({'uarm_' + _s: 'chest', 'farm_' + _s: 'uarm_' + _s, 'thigh_' + _s: 'hips',
                   'shin_' + _s: 'thigh_' + _s, 'foot_' + _s: 'shin_' + _s, 'toe_' + _s: 'foot_' + _s})
# v3 (2026-11-30, the user: "I meant cape. Denethor is wearing a cape, not robes"): the long robe's skirt is gone (a
# belted tunic to mid-thigh now, skinned to the hips and thighs); a Steward's CLOAK hangs from his shoulders to his
# ankles, open in front, under a dark fur mantle. Four bones carry it, the four skirt panels' budget (32 in all): an
# UPPER segment per side hinged across his shoulder blades (child of the chest) and a LOWER one hinged at the small
# of his back (child of the upper): the cloth bends at the waist. Motion2._cape: a little cloth simulation.
CAPE_TOP_Z = 0.805                       # figure units (/H): the hinge across the shoulder blades
CAPE_MID_Z = 0.45                        # the second hinge
CAPE_HEM_Z = 0.055                       # the hem at the back: just above his heels
CAPE_Y = 0.078                           # the hinges' depth behind the spine
CAPE = ['cape_ul', 'cape_ur', 'cape_ll', 'cape_lr']
for _s, _sx in (('l', 1.0), ('r', -1.0)):
    REST['cape_u' + _s] = _j(0.06 * _sx, CAPE_Y, CAPE_TOP_Z)
    REST['cape_l' + _s] = _j(0.07 * _sx, CAPE_Y + 0.012, CAPE_MID_Z)
    PARENT['cape_u' + _s] = 'chest'
    PARENT['cape_l' + _s] = 'cape_u' + _s
L_CAPE_U = (CAPE_TOP_Z - CAPE_MID_Z) * H
L_CAPE_L = (CAPE_MID_Z - CAPE_HEM_Z) * H
BODY = ['hips', 'spine', 'chest', 'neck', 'head'] + [b + '_' + s for s in 'lr' for b in
                                                     ('uarm', 'farm', 'thigh', 'shin', 'foot', 'toe')] + CAPE
# effect bones: children of the mover, never turning (flames always stream UP), following points of the body
FX = {'fxhips': 'hips', 'fxchest': 'chest', 'fxhead': 'head', 'fxarml': 'farm_l', 'fxarmr': 'farm_r',
      'fxlegl': 'shin_l', 'fxlegr': 'shin_r', 'fxthil': 'thigh_l', 'fxthir': 'thigh_r'}     # 32 bones in all


def fx_point(name, W, R):
    """World position of an effect bone's body point (W, R: world positions / rotations of the body bones)."""
    b = FX[name]
    if b == 'hips':
        return W['hips'] + R['hips'] @ _j(0, 0.0, -0.02)
    if b == 'chest':
        return W['chest'] + R['chest'] @ _j(0, 0.0, 0.05)
    if b == 'head':
        return W['head'] + R['head'] @ _j(0, 0.0, 0.04)
    if b.startswith('farm'):
        s = b[-1]
        return W[b] + R[b] @ (0.5 * (REST['hand_' + s] - REST[b]))
    if b.startswith('thigh'):                        # mid-thigh
        s = b[-1]
        return W[b] + R[b] @ (0.5 * (REST['shin_' + s] - REST[b]))
    s = b[-1]                                        # mid-shin (v2: the flames reach the boots)
    return W[b] + R[b] @ (0.55 * (REST['foot_' + s] - REST[b]))


def bones_for_writer():
    """[(name, parent, world rest position)] for lmodel (authoring units): root, mover, the body, the effect bones."""
    out = [('root', None, (0.0, 0.0, 0.0)), ('mover', 'root', tuple(BIND))]
    for b in BODY:
        out.append((b, PARENT[b], tuple(BIND + REST[b])))
    for f in FX:
        out.append((f, 'mover', tuple(BIND)))
    return out


# --------------------------------------------------------------------------------------------- rotations
def rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], float)


def ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], float)


def rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)


def axis_angle(axis, a):
    k = np.asarray(axis, float)
    k = k / (np.linalg.norm(k) + 1e-12)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


def frame(a, b):
    a = a / np.linalg.norm(a)
    b = b - a * (a @ b)
    b = b / np.linalg.norm(b)
    return np.stack([a, b, np.cross(a, b)], 1)


def align(a0, b0, a1, b1):
    """The rotation taking the rest frame (a0, b0) onto (a1, b1) (a = the bone's axis, b = a reference direction)."""
    return frame(a1, b1) @ frame(a0, b0).T


def swing_to(a0, a1):
    """The smallest rotation taking direction a0 onto a1."""
    a0 = a0 / np.linalg.norm(a0)
    a1 = a1 / np.linalg.norm(a1)
    c = np.cross(a0, a1)
    s = np.linalg.norm(c)
    if s < 1e-9:
        return np.eye(3)
    return axis_angle(c, math.atan2(s, float(a0 @ a1)))


def mat_quat(R):
    """(x, y, z, w) of a rotation matrix."""
    t = R[0, 0] + R[1, 1] + R[2, 2]
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        q = ((R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s, 0.25 * s)
    elif R[0, 0] > R[1, 1] and R[0, 0] > R[2, 2]:
        s = math.sqrt(1.0 + R[0, 0] - R[1, 1] - R[2, 2]) * 2
        q = (0.25 * s, (R[0, 1] + R[1, 0]) / s, (R[0, 2] + R[2, 0]) / s, (R[2, 1] - R[1, 2]) / s)
    elif R[1, 1] > R[2, 2]:
        s = math.sqrt(1.0 + R[1, 1] - R[0, 0] - R[2, 2]) * 2
        q = ((R[0, 1] + R[1, 0]) / s, 0.25 * s, (R[1, 2] + R[2, 1]) / s, (R[0, 2] - R[2, 0]) / s)
    else:
        s = math.sqrt(1.0 + R[2, 2] - R[0, 0] - R[1, 1]) * 2
        q = ((R[0, 2] + R[2, 0]) / s, (R[1, 2] + R[2, 1]) / s, 0.25 * s, (R[1, 0] - R[0, 1]) / s)
    q = np.array(q)
    return q / np.linalg.norm(q)


def quat_mat(q):
    x, y, z, w = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def slerp_m(A, B, u):
    """Rotation between A (u = 0) and B (u = 1)."""
    if u <= 0:
        return A
    if u >= 1:
        return B
    D = A.T @ B
    q = mat_quat(D)
    if q[3] < 0:
        q = -q
    ang = 2 * math.atan2(np.linalg.norm(q[:3]), q[3])
    if ang < 1e-9:
        return A
    return A @ axis_angle(q[:3], ang * u)


def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def smoother(u):
    u = min(1.0, max(0.0, u))
    return u * u * u * (u * (6 * u - 15) + 10)


def hermite(p0, v0, p1, v1, T, t):
    """Cubic Hermite on [0, T]."""
    u = t / T
    h00 = 2 * u ** 3 - 3 * u ** 2 + 1
    h10 = u ** 3 - 2 * u ** 2 + u
    h01 = -2 * u ** 3 + 3 * u ** 2
    h11 = u ** 3 - u ** 2
    return h00 * p0 + h10 * T * v0 + h01 * p1 + h11 * T * v1


def hermite_v(p0, v0, p1, v1, T, t):
    u = t / T
    return ((6 * u ** 2 - 6 * u) * p0 + (3 * u ** 2 - 4 * u + 1) * T * v0 + (-6 * u ** 2 + 6 * u) * p1 +
            (3 * u ** 2 - 2 * u) * T * v1) / T


class Noise:
    """Smooth 1-D noise: a sum of sines of incommensurate frequencies (deterministic)."""

    def __init__(self, seed, freqs=(0.37, 0.61, 1.13, 1.71), amps=(0.45, 0.3, 0.17, 0.08)):
        rng = np.random.default_rng(seed)
        self.f = np.array(freqs) * (0.85 + 0.3 * rng.random(len(freqs)))
        self.a = np.array(amps)
        self.p = rng.random(len(freqs)) * 2 * math.pi

    def __call__(self, t):
        return float(np.sum(self.a * np.sin(2 * math.pi * self.f * t + self.p)))


# --------------------------------------------------------------------------------------------- forward kinematics
def fk(mover, local):
    """World positions / rotations of every body bone: mover = the mover's position (it never turns), local = {bone:
    3x3 local rotation} (hips included: its local rotation is its world rotation). Hips' local offset = its rest."""
    W, R = {'mover': np.asarray(mover, float)}, {'mover': np.eye(3)}
    W['hips'] = W['mover'] + REST['hips']
    R['hips'] = local['hips']
    for b in BODY[1:]:
        p = PARENT[b]
        R[b] = R[p] @ local.get(b, np.eye(3))
        W[b] = W[p] + R[p] @ (REST[b] - REST[p])
    return W, R


# --------------------------------------------------------------------------------------------- the ground
class Ground:
    """The Citadel's surfaces under his way (denethor_env.npz from the city's own build functions)."""

    def __init__(self, path):
        d = np.load(path)
        self.hz = d['hz']
        self.occ = d['occ']
        self.x0, self.y0, self.st = float(d['hx0']), float(d['hy0']), float(d['hstep'])
        self.V, self.F = d['V'], d['F']

    def h(self, x, y):
        """Bilinear height of the ground (the highest surface below ZC + 3.2)."""
        fx, fy = (x - self.x0) / self.st, (y - self.y0) / self.st
        i, j = int(math.floor(fx)), int(math.floor(fy))
        i = min(max(i, 0), self.hz.shape[1] - 2)
        j = min(max(j, 0), self.hz.shape[0] - 2)
        u, v = fx - i, fy - j
        z = self.hz[j:j + 2, i:i + 2]
        return float((1 - v) * ((1 - u) * z[0, 0] + u * z[0, 1]) + v * ((1 - u) * z[1, 0] + u * z[1, 1]))

    def hmax(self, pts):
        return max(self.h(p[0], p[1]) for p in pts)

    def near(self, x, y, r):
        """Highest ground within r (a foot's footprint)."""
        return max(self.h(x + dx, y + dy) for dx in (-r, 0, r) for dy in (-r, 0, r))


# --------------------------------------------------------------------------------------------- the path
# out of the Tree's base (south-west side, between its roots), across the lawn's clear lane, over the kerb, through the
# court between the colonnades, down the middle of the prow to the lookout at its point
WAYPOINTS = [(-0.35, 0.25), (-1.05, -0.85), (-1.55, -2.1), (-1.6, -3.45), (-1.3, -4.9), (-0.75, -6.4), (-0.2, -8.2),
             (0.0, -10.5), (0.0, -15.0), (0.0, -20.0), (0.0, -24.0), (0.0, -26.5), (0.0, -28.4)]
TAKEOFF_Y = -28.02                         # the takeoff foot's ankle on the lookout (its ball at the very edge)
BLOCK_TOP = ZC + 0.9


class Path:
    def __init__(self, pts, n=4000):
        P = np.array(pts, float)
        P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
        out = []
        for i in range(1, len(P) - 2):                       # centripetal Catmull-Rom
            p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
            t0 = 0.0
            t1 = t0 + np.linalg.norm(p1 - p0) ** 0.5
            t2 = t1 + np.linalg.norm(p2 - p1) ** 0.5
            t3 = t2 + np.linalg.norm(p3 - p2) ** 0.5
            for t in np.linspace(t1, t2, 80, endpoint=False):
                a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
                a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
                a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
                b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
                b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
                out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
        out.append(P[-2])
        Q = np.array(out)
        seg = np.linalg.norm(np.diff(Q, axis=0), axis=1)
        s = np.concatenate([[0], np.cumsum(seg)])
        self.L = float(s[-1])
        self.s = np.linspace(0, self.L, n)
        self.xy = np.stack([np.interp(self.s, s, Q[:, 0]), np.interp(self.s, s, Q[:, 1])], 1)
        d = np.gradient(self.xy, self.s, axis=0)
        self.head = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
        k = np.gradient(self.head, self.s)
        w = max(3, int(1.5 / (self.L / n)) | 1)                  # curvature, smoothed over ~1.5 units (the lean)
        ker = np.ones(w) / w
        self.kappa = np.convolve(np.convolve(np.pad(k, w, mode='edge'), ker, mode='same'), ker, mode='same')[w:-w]

    def at(self, s):
        s = min(max(s, 0.0), self.L)
        return (np.array([np.interp(s, self.s, self.xy[:, 0]), np.interp(s, self.s, self.xy[:, 1])]),
                float(np.interp(s, self.s, self.head)), float(np.interp(s, self.s, self.kappa)))

    def s_of_y(self, y):
        i = int(np.argmin(np.abs(self.xy[:, 1] - y)))
        return float(self.s[i])


# --------------------------------------------------------------------------------------------- the run
V0, VMAX, VEND = 5.4, 9.2, 5.8          # units/s: bursting out of the Tree, the desperate run, the last strides
LAT_A = 0.55 * G                        # the most sideways acceleration he takes in the turns


def contact_time(v):
    vm = max(v / M, 1.0)
    return 0.12 + 0.45 / vm


def cadence(v):
    """Steps per second at speed v (units/s)."""
    vm = v / M
    return 2.5 + 0.12 * vm


class Run:
    """The run from the Tree to the lookout: path, speed, footsteps, pelvis."""

    def __init__(self, ground):
        self.g = ground
        self.path = Path(WAYPOINTS)
        self.s_end = self.path.s_of_y(TAKEOFF_Y)
        # speed profile along the path
        ss = self.path.s
        v = np.full_like(ss, VMAX)
        v = np.minimum(v, V0 + (VMAX - V0) * np.clip(ss / 7.5, 0, 1) ** 0.7)
        brake = self.s_end - ss
        v = np.minimum(v, VEND + (VMAX - VEND) * np.clip(brake / 5.5, 0, 1) ** 0.8)
        v = np.minimum(v, np.sqrt(LAT_A / np.maximum(np.abs(self.path.kappa), 1e-3)))
        for _ in range(3):                                           # smooth it (no jerks)
            v = np.convolve(np.pad(v, 60, mode='edge'), np.ones(121) / 121, mode='valid')
        self.v_s = v
        # time along the path
        dt = np.diff(ss) / (0.5 * (v[1:] + v[:-1]))
        self.t_s = np.concatenate([[0], np.cumsum(dt)])

    def s_at(self, t):
        return float(np.interp(t, self.t_s, self.path.s))

    def v_at(self, t):
        return float(np.interp(self.s_at(t), self.path.s, self.v_s))

    def t_at_s(self, s):
        return float(np.interp(s, self.path.s, self.t_s))


# --------------------------------------------------------------------------------------------- the legs
def leg_ik(hipj, ankle, pole, side='l'):
    """Two-bone IK: world rotations of thigh and shin putting the ankle at `ankle` (or as near as the leg reaches),
    the knee bending towards `pole`. Returns (R_thigh, R_shin, reach ratio)."""
    D = ankle - hipj
    d0 = float(np.linalg.norm(D))
    Dn = D / d0
    d = min(max(d0, abs(L_THIGH - L_SHIN) + 1e-3), L_LEG * 0.9995)
    ca = (L_THIGH ** 2 + d * d - L_SHIN ** 2) / (2 * L_THIGH * d)
    sa = math.sqrt(max(0.0, 1 - ca * ca))
    P = pole - Dn * (pole @ Dn)
    P = P / np.linalg.norm(P)
    knee = hipj + L_THIGH * (ca * Dn + sa * P)
    end = hipj + Dn * d
    a_t, a_s = (knee - hipj) / L_THIGH, (end - knee) / L_SHIN
    fwd = np.array([0.0, -1.0, 0.0])
    a0t = REST['shin_' + side] - REST['thigh_' + side]
    a0s = REST['foot_' + side] - REST['shin_' + side]
    # the knee's forward direction: P turned with each bone (both share the hinge axis Dn x P)
    hinge = np.cross(Dn, P)
    Rt = align(a0t, fwd, a_t, np.cross(hinge, a_t))
    Rs = align(a0s, fwd, a_s, np.cross(hinge, a_s))
    return Rt, Rs, d0 / L_LEG


KNEE_MAX = math.radians(128.0)
D_MIN = math.sqrt(L_THIGH ** 2 + L_SHIN ** 2 - 2 * L_THIGH * L_SHIN * math.cos(math.pi - KNEE_MAX))


def knee_limit(hipj, A):
    """Keep the ankle far enough from the hip that the knee never folds past ~128 degrees (soft: eased in)."""
    D = A - hipj
    d = float(np.linalg.norm(D))
    lo = D_MIN * 1.12
    if d >= lo:
        return A
    x = (lo - d) / (lo - D_MIN * 0.6)              # 0..1 over the soft band
    d2 = lo - (lo - D_MIN) * (1 - math.exp(-3 * x)) / (1 - math.exp(-3)) if x < 1 else D_MIN
    return hipj + D / d * max(d2, D_MIN)


def knee_pole(hipj, ankle, Rh, side):
    """Where the knee points: the leg's direction turned 90 degrees forward about the pelvis's left-right axis (down
    -> forward, back -> down, forward -> up), a little outward: always at right angles to the leg, never singular."""
    lat = Rh @ np.array([1.0, 0.0, 0.0])                   # the pelvis's left
    Dn = ankle - hipj
    Dn = Dn / np.linalg.norm(Dn)
    pole = np.cross(Dn, lat)
    pole = pole / (np.linalg.norm(pole) + 1e-9)
    return pole + 0.1 * SIDES[side] * lat


def foot_rot(heading, pitch):
    """World rotation of a foot pointing along `heading` (radians), toes up by `pitch` (radians)."""
    return rz(heading + math.pi / 2) @ rx(-pitch)


class Step:
    """One foot's ground contact: strike on the heel, roll to flat, heel rise about the ball, toe-off."""

    def __init__(self, k, side, t0, tc, plant, heading, z, strike=math.radians(7), lift=math.radians(-38)):
        self.k, self.side, self.t0, self.tc, self.t1 = k, side, t0, tc, t0 + tc
        self.heading, self.z = heading, z
        self.strike, self.lift = strike, lift
        self.ankle_flat = np.array([plant[0], plant[1], z + ANKLE_H])
        R0 = foot_rot(heading, 0.0)
        self.heel = self.ankle_flat + R0 @ HEEL_PT
        self.ball = self.ankle_flat + R0 @ BALL_PT
        self.t_flat = t0 + 0.14 * tc
        self.t_rise = t0 + 0.5 * tc

    def pitch(self, t):
        if t < self.t_flat:
            return self.strike * (1 - smooth((t - self.t0) / (self.t_flat - self.t0)))
        if t < self.t_rise:
            return 0.0
        u = min(1.0, (t - self.t_rise) / (self.t1 - self.t_rise))
        return self.lift * u * u                                   # accelerating: the push-off

    def ankle(self, t):
        p = self.pitch(t)
        R = foot_rot(self.heading, p)
        if t < self.t_flat:
            return self.heel - R @ HEEL_PT, R
        return self.ball - R @ BALL_PT, R

    def toe(self, t):
        """World rotation of the toes: flat on the ground through the stance."""
        return foot_rot(self.heading, 0.0)


def sole_points(A, Rf, Rtoe):
    toe_j = A + Rf @ TOE_REL
    return [A + Rf @ HEEL_PT, A + Rf @ BALL_PT, toe_j + Rtoe @ TIP_PT]


# --------------------------------------------------------------------------------------------- the whole loop
TREE_C = np.array([0.0, 1.0])
LAWN_Z = ZC + 0.3
STANCE_W = 0.03 * H                       # feet land this far either side of the path (running: near the midline)
TOE_OUT = math.radians(6.0)
HIP_RUN = 0.468 * H                       # the pelvis (hips bone) over the ground while running, on average
BOB = 0.021 * H                           # its rise and fall, half
TAKEOFF_T = 0.27                          # the takeoff stance
TAKEOFF_ANGLE = math.radians(64.0)        # the pushing leg at toe-off, from the horizontal
V_TAKEOFF = (4.0, 3.5)                     # (forward, up) units/s as he leaves the lookout
DRIFT_TAU = 0.45                          # his forward drift dies away (the fall is straight down the prow's face)
VT = 33.0                                 # terminal speed (units/s)
HIDE_Z = -11.0                            # deep enough under the game's ground for the flames too
# v4 (2026-11-30, the user: "the model should keep facing the same direction while falling, which it was facing when
# it jumped"): no turn in the air. He faces south all the way down, so his trailing legs point at the prow's face
# (north) and his head at the gatehouse (south). To clear both he leaps out harder, dives at a steeper angle, then
# rights himself a little low down, drifting back behind the gatehouse (DRIFT_BACK: ~0.4 m over 2 s, unseen from the
# game's camera)
FALL_PITCH = 60.0                         # the dive: his long axis this far from the vertical
FALL_PITCH_LATE = 30.0                    # ... and low down, before he passes behind the gatehouse
FALL_LEAN = 0.0                           # degrees he comes to lie on his side (v3: 18, along the face)
DRIFT_BACK = 1.4                          # units back towards the face (north) late in the fall
FALL_YAW = 0.0                            # v4 (the user): he keeps facing the way he jumped (south)
SIDES = {'l': 1.0, 'r': -1.0}


def ground_fix(g):
    """The ground he runs on: the env height map, except inside the Tree's trunk (he starts there): the lawn."""
    def h(x, y):
        if math.hypot(x - TREE_C[0], y - TREE_C[1]) < 1.95:
            return LAWN_Z
        return g.h(x, y)
    return h


class Motion:
    def __init__(self, ground):
        self.g = ground
        self.gh = ground_fix(ground)
        self.run = Run(ground)
        self.noise = {k: Noise(i + 11) for i, k in enumerate(
            ('al_f', 'al_a', 'al_e', 'ar_f', 'ar_a', 'ar_e', 'head_y', 'head_p', 'spine', 'fl_p', 'fl_r', 'fl_y',
             'leg_l', 'leg_r', 'tw_l', 'tw_r'))}
        self._plan_steps()
        self._plan_takeoff()
        self._plan_fall()

    # ----------------------------------------------------------------------------------------- footsteps
    def _phase_integral(self, t):
        ts = np.linspace(0, t, max(2, int(t * 400)))
        return float(np.trapezoid([cadence(self.run.v_at(x)) for x in ts], ts))

    def _plan_steps(self):
        r = self.run
        s_end = r.s_end
        v_end = r.v_at(r.t_at_s(s_end))
        tc_end = contact_time(v_end)
        m_N = r.t_at_s(s_end)                     # the takeoff stance's middle: his pelvis over the lookout's foot
        t_N = m_N - 0.5 * tc_end
        phi0 = -0.62                              # at t = 0 he is in mid-flight (contact of step 0 shortly after)
        Phi = self._phase_integral(t_N)
        N = int(round(Phi + phi0))
        self.scale = (N - phi0) / Phi             # cadence scale so that contact N falls exactly at t_N
        # contact times by the scaled phase
        ts = np.linspace(-1.0, t_N + 0.5, 6000)
        ph = np.zeros_like(ts)
        for i in range(1, len(ts)):
            v = r.v_at(max(ts[i], 0.0)) if ts[i] > 0 else V0
            ph[i] = ph[i - 1] + cadence(v) * self.scale * (ts[i] - ts[i - 1])
        ph += phi0 - np.interp(0.0, ts, ph)
        self.ph_t, self.ph = ts, ph
        self.steps = []
        side = 'l' if N % 2 == 0 else 'r'          # the takeoff foot: steps alternate; step N is the takeoff
        sides = ['l', 'r'] if side == 'l' else ['r', 'l']
        for k in range(-2, N + 1):
            t0 = float(np.interp(k, ph, ts)) if k < N else t_N
            v = r.v_at(max(t0, 0.0))
            tc = contact_time(v) if k < N else TAKEOFF_T
            sd = sides[(k - N) % 2]
            if k < N:
                mid = t0 + 0.5 * tc
                xy, head, _ = self.path_at_t(mid)
                n = np.array([-math.sin(head), math.cos(head)])
                plant = xy + n * SIDES[sd] * STANCE_W
                fh = head + SIDES[sd] * TOE_OUT
            else:
                plant = np.array([SIDES[sd] * 0.02 * H, TAKEOFF_Y])
                fh = -math.pi / 2
            if k < N:
                plant = self.free_spot(plant, fh)
            R0 = foot_rot(fh, 0.0)
            pts = [np.array([plant[0], plant[1], 0.0]) + R0 @ p for p in (HEEL_PT, BALL_PT, np.zeros(3))]
            z = max(self.gh(p[0], p[1]) for p in pts)
            mk = lambda q, z_: Step(k, sd, t0, tc, q, fh, z_, strike=math.radians(7) if k < N else math.radians(2),
                                    lift=math.radians(-38) if k < N else math.radians(-34))
            st = mk(plant, z)
            if k < N:                       # balance the leg's reach at strike and toe-off along the heading
                f2 = np.array([math.cos(fh), math.sin(fh)])
                lo_, hi_ = -1.2, 0.6
                for _ in range(30):
                    dlt = 0.5 * (lo_ + hi_)
                    st = mk(plant + f2 * dlt, z)
                    self.steps.append(st)
                    a, b = self.reach(st, st.t0), self.reach(st, st.t1)
                    self.steps.pop()
                    if a > b:
                        hi_ = dlt
                    else:
                        lo_ = dlt
                q = self.free_spot(plant + f2 * dlt, fh)
                R0 = foot_rot(fh, 0.0)
                pts = [np.array([q[0], q[1], 0.0]) + R0 @ p_ for p_ in (HEEL_PT, BALL_PT, np.zeros(3))]
                st = mk(q, max(self.gh(p_[0], p_[1]) for p_ in pts))
            self.steps.append(st)
        self.N = N
        self.t_N = t_N
        for _ in range(4):                  # lower the pelvis over any stance where the leg would over-reach
            for st in self.steps[:-1]:
                worst = max(self.reach(st, t) for t in np.linspace(st.t0, st.t1, 7))
                if worst > 0.965:
                    st.drop = getattr(st, 'drop', 0.0) + (worst - 0.965) * L_LEG * 1.15
        self.t_TO = t_N + TAKEOFF_T
        self.by_side = {s: [st for st in self.steps if st.side == s] for s in 'lr'}

    def footprint(self, plant, fh):
        """Ground heights over a foot's sole (heel to toe tip, its width) planted at `plant` along heading fh."""
        R0 = foot_rot(fh, 0.0)
        out = []
        for fy in np.linspace(HEEL_PT[1] + 0.03, BALL_PT[1] + TIP_PT[1] - 0.03, 6):
            for fx in (-0.045 * H, 0.0, 0.045 * H):
                p = R0 @ np.array([fx, fy, 0.0])
                out.append(self.gh(plant[0] + p[0], plant[1] + p[1]))
        return np.array(out)

    def free_spot(self, plant, fh):
        """The nearest spot to `plant` where the whole sole lies flat on one surface (lawn, paving, the lookout):
        never on a root of the Tree, never astride the lawn's kerb."""
        f = np.array([math.cos(fh), math.sin(fh)])
        n = np.array([-f[1], f[0]])
        best = None
        for ds in np.arange(-0.9, 0.901, 0.05):
            for dn in np.arange(-0.35, 0.351, 0.05):
                c = ds * ds + 3.0 * dn * dn
                if best is not None and c >= best[0]:
                    continue
                q = plant + f * ds + n * dn
                z = self.footprint(q, fh)
                if z.max() - z.min() < 0.025:
                    best = (c, q)
        assert best is not None, ('no flat spot near', plant)
        return best[1]

    def reach(self, st, t):
        """The stance leg's hip-ankle distance / leg length at t (pelvis of the run)."""
        P, head, kap, v, ph, sg = self.pelvis_run(t)
        Rh = self.pelvis_rot_run(t, head, kap, v, ph, sg)[0]
        A, _ = st.ankle(t)
        return float(np.linalg.norm(A - (P + Rh @ (REST['thigh_' + st.side] - REST['hips'])))) / L_LEG

    def path_at_t(self, t):
        """Path point, heading, curvature at time t (before the path's start: extended straight back)."""
        r = self.run
        if t >= 0:
            return r.path.at(r.s_at(t))
        xy, hd, _ = r.path.at(0.0)
        return xy + V0 * t * np.array([math.cos(hd), math.sin(hd)]), hd, 0.0

    def phase(self, t):
        return float(np.interp(t, self.ph_t, self.ph))

    # ----------------------------------------------------------------------------------------- pelvis (run)
    def base_z(self, t):
        """The ground under the pelvis, eased from one stance's ground to the next's (mid-stance to mid-stance)."""
        mids = [(s.t0 + 0.5 * s.tc, s.z - getattr(s, 'drop', 0.0)) for s in self.steps]
        if t <= mids[0][0]:
            return mids[0][1]
        for (ta, za), (tb, zb) in zip(mids, mids[1:]):
            if t <= tb:
                return za + (zb - za) * smoother((t - ta) / (tb - ta))
        return mids[-1][1]

    def side_of_k(self, k):
        k0 = self.steps[0].k
        s0 = SIDES[self.steps[0].side]
        return s0 if (k - k0) % 2 == 0 else -s0

    def stance_side(self, t):
        """(step index, side) of the most recent contact before t."""
        last = None
        for s in self.steps:
            if s.t0 <= t:
                last = s
        return last

    def pelvis_run(self, t):
        xy, head, kap = self.path_at_t(t)
        v = self.run.v_at(max(t, 0.0)) if t >= 0 else V0
        ph = self.phase(t)
        k = math.floor(ph)
        sg = self.side_of_k(k)                  # the stance side from the same phase (no slivers of disagreement)
        u = ph - k
        n = np.array([-math.sin(head), math.cos(head)])
        sway = 0.011 * H * sg * math.sin(math.pi * min(1.0, u / 0.75))
        # lowest at mid-stance (u ~ 0.35 of the step), highest in flight
        tc = contact_time(v)
        step_dt = 1.0 / (cadence(v) * self.scale)
        um = 0.5 * tc / step_dt
        bob = -BOB * math.sqrt(min(1.0, v / VMAX)) * math.cos(2 * math.pi * (u - um))
        z = self.base_z(t) + HIP_RUN + bob
        P = np.array([xy[0] + n[0] * sway, xy[1] + n[1] * sway, z])
        return P, head, kap, v, ph, sg

    def pelvis_rot_run(self, t, head, kap, v, ph, sg):
        k = math.floor(ph)
        u = ph - k
        yaw = -sg * math.radians(7.0) * math.cos(math.pi * u)
        roll = -sg * math.radians(4.5) * math.sin(math.pi * min(1.0, u / 0.8))
        bank = 0.6 * math.atan2(v * v * kap, G)
        acc = (self.run.v_at(t + 0.05) - self.run.v_at(max(0.0, t - 0.05))) / 0.1 if t > 0.05 else 1.5
        pitch = math.radians(11.0) + 0.5 * math.atan2(acc, G)
        return rz(head + math.pi / 2 + yaw) @ ry(bank + roll) @ rx(pitch), yaw, roll, bank

    # ----------------------------------------------------------------------------------------- takeoff + fall
    def _plan_takeoff(self):
        st = self.steps[-1]
        self.st_TO = st
        dt = 1e-3
        P0, *_ = self.pelvis_run(self.t_N)
        P1, *_ = self.pelvis_run(self.t_N + dt)
        Pm, *_ = self.pelvis_run(self.t_N - dt)
        self.P_c, self.V_c = P0, (P1 - Pm) / (2 * dt)
        A_to, _ = st.ankle(st.t1)
        hd = np.array([0.0, -1.0, 0.0])
        up = np.array([0.0, 0.0, 1.0])
        dirn = hd * math.cos(TAKEOFF_ANGLE) + up * math.sin(TAKEOFF_ANGLE)
        hipj = A_to + 0.982 * L_LEG * dirn
        self.R_TO = rz(0.0) @ rx(math.radians(15.0))
        off = self.R_TO @ (REST['thigh_' + st.side] - REST['hips'])
        self.P_TO = hipj - off
        self.V_TO = hd * V_TAKEOFF[0] + up * V_TAKEOFF[1]

    def pelvis_takeoff(self, t):
        T = self.t_TO - self.t_N
        u = (t - self.t_N) / T
        P = hermite(self.P_c, self.V_c, self.P_TO, self.V_TO, T, t - self.t_N)
        P[2] -= 0.03 * H * math.sin(math.pi * u)                    # the gather
        return P

    def _plan_fall(self):
        """Integrate the fall from toe-off: gravity with quadratic drag (terminal VT) downwards, the forward drift
        dying away; until he is deep under the ground."""
        dt = 1.0 / FPS
        p = self.P_TO.copy()
        vz = self.V_TO[2]
        vh = self.V_TO[:2].copy()
        t = self.t_TO
        out = [(t, p.copy())]
        k = G / VT ** 2
        while p[2] > HIDE_Z and t < LOOP:
            vz += (-G - k * vz * abs(vz)) * dt
            p[2] += vz * dt
            p[:2] += vh * math.exp(-(t - self.t_TO) / DRIFT_TAU) * dt
            t += dt
            q = p.copy()
            q[1] += DRIFT_BACK * smooth((t - self.t_TO - 1.6) / 1.6)
            out.append((t, q))
        self.fall_t = np.array([o[0] for o in out])
        self.fall_p = np.array([o[1] for o in out])
        self.t_gone = t                                              # he is deep under the ground
        self.t_hidden = float(np.interp(-12.5, -self.fall_p[:, 2], self.fall_t))  # behind the gatehouse: z < 12.5

    def hip_any(self, t, side):
        """The hip joint's world position at any time of the run, takeoff and the start of the fall."""
        if t <= self.t_TO:
            P, Rh = self.pelvis_any(t)
        else:
            P, Rh = self.pelvis_fall(t), self.R_TO
        return P + Rh @ (REST['thigh_' + side] - REST['hips'])

    def pelvis_fall(self, t):
        return np.array([np.interp(t, self.fall_t, self.fall_p[:, i]) for i in range(3)])

    # ----------------------------------------------------------------------------------------- swings
    def hip_joint(self, P, Rh, side):
        return P + Rh @ (REST['thigh_' + side] - REST['hips'])

    def pelvis_any(self, t):
        """Pelvis position and rotation during the run and the takeoff stance."""
        if t < self.t_N:
            P, head, kap, v, ph, sg = self.pelvis_run(t)
            Rh = self.pelvis_rot_run(t, head, kap, v, ph, sg)[0]
            return P, Rh
        P = self.pelvis_takeoff(min(t, self.t_TO))
        u = smooth((t - self.t_N) / (self.t_TO - self.t_N))
        P1, h1, k1, v1, ph1, sg1 = self.pelvis_run(self.t_N)
        R0 = self.pelvis_rot_run(self.t_N, h1, k1, v1, ph1, sg1)[0]
        return P, slerp_m(R0, self.R_TO, u)

    def _swings(self, side):
        """Swing plans for one foot between its stances, in JOINT-ANGLE space (SwingJ); the free leg's last swing
        ends in the knee drive of the leap."""
        sts = self.by_side[side]
        out = []
        for a, b in zip(sts, sts[1:] + [None]):
            if b is None and a is self.st_TO:
                break                                               # the takeoff foot: flight takes over
            out.append(SwingJ(self, side, a, b))
        return out

    def stance_locals(self, st, t):
        """(thigh, shin, foot) local rotations of a stance leg at t (IK to its planted foot)."""
        P, Rh = self.pelvis_any(t)
        hj = self.hip_joint(P, Rh, st.side)
        A, Rf = st.ankle(min(max(t, st.t0), st.t1))
        Rt, Rs, _ = leg_ik(hj, A, knee_pole(hj, A, Rh, st.side), st.side)
        return Rh.T @ Rt, Rt.T @ Rs, Rs.T @ Rf


# the swing's inner keys (fraction of the swing, thigh angle forward of vertical, knee flexion), degrees, at full
# speed (running kinematics: the heel recovered high behind, the thigh passing the vertical with the knee folded
# tight, the knee driving forward and the shank unfolding to land)
SWING_KEYS = [(0.28, -24.0, 98.0), (0.5, 10.0, 122.0), (0.72, 44.0, 82.0)]


class Swing:
    """A foot's swing: a C1 cubic path through toe-off, the heel kicked up behind, the knee driving forward and the
    next contact; its keys move with the pelvis; raised until the sole clears the ground everywhere in between."""

    def __init__(self, mo, side, t0, t1, A0, VA0, R0, A1, V1, R1, landing):
        self.mo, self.side, self.t0, self.t1 = mo, side, t0, t1
        self.R0, self.R1, self.landing = R0, R1, landing
        self.keys = [(t0, A0, VA0)]
        T = t1 - t0
        lift = [0.0, 0.0]
        for it in range(6):
            ks = [(t0, A0, VA0)]
            for j, (u, th, kn) in enumerate(SWING_KEYS):
                tk = t0 + u * T
                v = mo.run.v_at(min(max(tk, 0.0), mo.t_N))
                sp = min(1.05, max(0.6, v / VMAX))
                head = mo.path_at_t(min(tk, mo.t_N))[1]
                fwd = np.array([math.cos(head), math.sin(head), 0.0])
                n = np.array([-math.sin(head), math.cos(head), 0.0])
                hj = mo.hip_any(tk, side)
                thr, knr = math.radians(th * (0.75 + 0.25 * sp)), math.radians(kn * (0.8 + 0.2 * sp))
                down = np.array([0.0, 0.0, -1.0])
                q = hj + L_THIGH * (fwd * math.sin(thr) + down * math.cos(thr)) + \
                    L_SHIN * (fwd * math.sin(thr - knr) + down * math.cos(thr - knr)) + n * SIDES[side] * 0.004 * H
                zg = mo.gh(q[0], q[1])
                q[2] = max(q[2], zg + ANKLE_H + 0.05 * H) + lift[min(j, 1)]
                ks.append((tk, q, None))
            ks.append((t1, A1, V1))
            # interpolate in the hip's moving frame (keys relative to the hip joint at their times)
            rel = []
            for tk, pk, vk in ks:
                h0 = mo.hip_any(tk, side)
                hv = (mo.hip_any(tk + 1e-3, side) - mo.hip_any(tk - 1e-3, side)) / 2e-3
                rel.append((tk, pk - h0, None if vk is None else vk - hv))
            for i in range(1, len(rel) - 1):                        # Catmull-Rom velocities at the inner keys
                (ta, pa, _), (tb, pb, _) = rel[i - 1], rel[i + 1]
                rel[i] = (rel[i][0], rel[i][1], (pb - pa) / (tb - ta))
            self.keys = rel
            deficit = self.clearance()
            if deficit <= 0:
                break
            lift = [lift[0] + deficit + 0.02, lift[1] + deficit + 0.02]

    def ankle(self, t):
        ks = self.keys
        h = self.mo.hip_any(t, self.side)
        for (ta, pa, va), (tb, pb, vb) in zip(ks, ks[1:]):
            if t <= tb:
                return h + hermite(pa, va, pb, vb, tb - ta, min(max(t - ta, 0.0), tb - ta))
        return h + ks[-1][1]

    def u(self, t):
        return (t - self.t0) / (self.t1 - self.t0)

    def clearance(self):
        """How far the ankle path dips under the needed clearance (sole ~ ankle - ANKLE_H) mid-swing."""
        worst = -1.0
        for i in range(1, 30):
            t = self.t0 + (self.t1 - self.t0) * i / 30
            u = i / 30
            if u < 0.12 or u > 0.9:
                continue
            A = self.ankle(t)
            if math.hypot(A[0] - TREE_C[0], A[1] - TREE_C[1]) < 2.9:
                continue
            need = max(self.mo.gh(A[0] + dx, A[1] + dy) for dx in (-0.25, 0, 0.25) for dy in (-0.45, 0, 0.45))
            worst = max(worst, need + ANKLE_H + 0.06 * H - A[2])
        return worst


def _qa(R, ref=None):
    q = mat_quat(R)
    if ref is not None and q @ ref < 0:
        q = -q
    return q


def swing_foot(sw, u, Rs, heading):
    """The swinging foot's local rotation (relative to the shank): relaxed plantar flexion after toe-off, then held
    near level in the world (toes pulled up as the shank swings forward) and set to its landing angle."""
    pf = float(np.interp(u, [0.0, 0.3, 1.0], [30, 26, 26])) * D2R
    L_rel = rx(pf)
    pitch = float(np.interp(u, [0.3, 0.55, 0.8, 1.0], [-35, -18, 2, 6])) * D2R    # world pitch, toes up +
    L_world = Rs.T @ foot_rot(heading, pitch)
    w = smooth((u - 0.3) / 0.25)
    Lf = slerp_m(L_rel, L_world, w)
    if u < 0.2:
        Lf = slerp_m(sw.foot0, Lf, smooth(u / 0.2))
    if u > 0.8 and sw.foot1 is not None:
        Lf = slerp_m(Lf, sw.foot1, smooth((u - 0.8) / 0.2))
    return Lf


class SwingJ:
    """A swing in joint-angle space: the thigh's and the shank's local rotations follow a C1 spline from the
    toe-off pose (the stance IK, with its angular velocity) through running-kinematics keys (SWING_KEYS: heel
    recovered behind, thigh passing vertical with the knee folded, knee drive) to the landing pose (the next
    stance's IK, with its angular velocity): exact plants at both ends, natural joint motion in between; the knee
    folds a little more where the sole would brush the ground (roots, the kerb, the lookout's step)."""

    def __init__(self, mo, side, a, b):
        self.mo, self.side, self.a, self.landing = mo, side, a, b
        self.t0 = a.t1
        eps = 1e-3
        L0 = mo.stance_locals(a, self.t0)
        Lm = mo.stance_locals(a, self.t0 - eps)
        self.R0 = foot_rot(a.heading, a.pitch(a.t1)) if False else a.ankle(a.t1)[1]
        if b is not None:
            self.t1 = b.t0
            L1 = mo.stance_locals(b, self.t1)
            Lp = mo.stance_locals(b, self.t1 + eps)
            self.R1 = b.ankle(b.t0)[1]
            self.foot1 = L1[2]
            d1 = [(_qa(Lp[i], _qa(L1[i])) - _qa(L1[i])) / eps for i in (0, 1)]
        else:                                                       # the free leg: the leap's knee drive
            self.t1 = mo.t_TO + 0.06
            kd = leg_locals(side, math.radians(82.0), math.radians(6.0), math.radians(88.0), math.radians(25.0))
            L1 = (kd['thigh_' + side], kd['shin_' + side], kd['foot_' + side])
            self.R1 = None
            self.foot1 = L1[2]
            d1 = [np.zeros(4), np.zeros(4)]
        self.foot0 = L0[2]
        self.heading = b.heading if b is not None else -math.pi / 2
        d0 = [(_qa(L0[i]) - _qa(Lm[i], _qa(L0[i]))) / eps for i in (0, 1)]
        self.lift = 0.0
        for _ in range(6):
            self._build(L0, d0, L1, d1)
            deficit = self.clearance()
            if deficit <= 0 or b is None:
                break
            self.lift = min(0.35, self.lift + deficit / L_SHIN * 1.2 + 0.02)

    def _build(self, L0, d0, L1, d1):
        T = self.t1 - self.t0
        keys_t, thighs, shins = [self.t0], [_qa(L0[0])], [_qa(L0[1])]
        sp = min(1.05, max(0.6, self.mo.run.v_at(min(max(self.t0, 0.0), self.mo.t_N)) / VMAX))
        for j, (u, th, kn) in enumerate(SWING_KEYS):
            if self.landing is None and u > 0.6:
                continue
            tk = self.t0 + u * T
            extra = self.lift if 0 < j < 3 else 0.0
            flex = math.radians(th * (0.7 + 0.3 * sp) + 11.0) + 0.35 * extra
            knee = math.radians(kn * (0.8 + 0.2 * sp)) + extra
            ll = leg_locals(self.side, flex, math.radians(3.0), knee, 0.0)
            keys_t.append(tk)
            thighs.append(_qa(ll['thigh_' + self.side], thighs[-1]))
            shins.append(_qa(ll['shin_' + self.side], shins[-1]))
        keys_t.append(self.t1)
        thighs.append(_qa(L1[0], thighs[-1]))
        shins.append(_qa(L1[1], shins[-1]))
        self.kt = keys_t
        self.splines = []
        for Q, (da, db) in ((thighs, (d0[0], d1[0])), (shins, (d0[1], d1[1]))):
            Q = [np.array(q) for q in Q]
            n = len(Q)
            V = [None] * n
            V[0] = da * (1.0 if Q[0] @ _qa(quat_mat(Q[0])) > 0 else -1.0)   # tangents in each key's hemisphere
            V[-1] = db * (1.0 if Q[-1] @ _qa(quat_mat(Q[-1])) > 0 else -1.0)
            for i in range(1, n - 1):
                V[i] = (Q[i + 1] - Q[i - 1]) / (keys_t[i + 1] - keys_t[i - 1])
            self.splines.append((Q, V))

    def u(self, t):
        return (t - self.t0) / (self.t1 - self.t0)

    def _eval(self, which, t):
        Q, V = self.splines[which]
        kt = self.kt
        t = min(max(t, kt[0]), kt[-1])
        for i in range(len(kt) - 1):
            if t <= kt[i + 1]:
                q = hermite(Q[i], V[i], Q[i + 1], V[i + 1], kt[i + 1] - kt[i], t - kt[i])
                return quat_mat(q / np.linalg.norm(q))
        return quat_mat(Q[-1])

    def leg(self, t):
        """(thigh, shin) local rotations at t."""
        return self._eval(0, t), self._eval(1, t)

    def clearance(self):
        worst = -1.0
        mo, s = self.mo, self.side
        for i in range(7, 19):
            t = self.t0 + (self.t1 - self.t0) * i / 24
            u = i / 24
            P, Rh = mo.pelvis_any(t)
            Lt, Ls = self.leg(t)
            hj = mo.hip_joint(P, Rh, s)
            Rt = Rh @ Lt
            knee = hj + Rt @ (REST['shin_' + s] - REST['thigh_' + s])
            Rs = Rt @ Ls
            A = knee + Rs @ (REST['foot_' + s] - REST['shin_' + s])
            if math.hypot(A[0] - TREE_C[0], A[1] - TREE_C[1]) < 2.9:
                continue
            Rf = Rs @ swing_foot(self, u, Rs, self.heading)
            for p in (A + Rf @ HEEL_PT, A + Rf @ BALL_PT, A + Rf @ (TOE_REL + TIP_PT)):
                g = max(mo.gh(p[0] + dx, p[1] + dy) for dx in (-0.2, 0, 0.2) for dy in (-0.2, 0, 0.2))
                worst = max(worst, g + 0.012 * H - p[2])
        return worst


# --------------------------------------------------------------------------------------------- arms, trunk
FWD = np.array([0.0, -1.0, 0.0])


def arm_locals(s, flex, abd, elbow, twist, elev=0.0, prot=0.0, wrist=0.0):
    """Local rotations of one arm from angles (radians): shoulder flexion (forward +), abduction (out +), elbow
    flexion, internal twist of the upper arm. (v2: no clavicle or wrist bones; elev/prot/wrist are ignored.)"""
    sg = SIDES[s]
    d = rx(-flex) @ ry(-sg * abd) @ np.array([0.0, 0.0, -1.0])
    R_up = axis_angle(d, sg * twist) @ swing_to(ARM_DIR[s], d)
    k = np.cross(ARM_DIR[s], FWD)
    return {'uarm_' + s: R_up, 'farm_' + s: axis_angle(k, elbow)}


def leg_locals(s, flex, abd, knee, pf, rot=0.0):
    sg = SIDES[s]
    return {'thigh_' + s: rz(sg * rot) @ ry(-sg * abd) @ rx(-flex), 'shin_' + s: rx(knee), 'foot_' + s: rx(pf),
            'toe_' + s: np.eye(3)}


def blend_params(a, b, w):
    return {k: a[k] * (1 - w) + b[k] * w for k in a}


D2R = math.pi / 180.0


class Motion2(Motion):
    """The whole loop: pose(t) -> (pelvis position, {bone: local rotation})."""

    def __init__(self, ground):
        super().__init__(ground)
        self.swings = {s: self._swings(s) for s in 'lr'}
        self._release = {}
        self.P0 = self.pelvis_run(0.0)[0]

    # ------------------------------------------------------------------------------------------- upper body
    def run_upper(self, t, yaw, roll, ph, sg, v):
        n = self.noise
        u = ph - math.floor(ph)
        sp = min(1.0, v / VMAX)
        prm = {'sy': -0.8 * yaw, 'sr': -0.6 * roll, 'sp': (1.5 + 2.5 * n['spine'](t)) * D2R,
               'cy': -1.0 * yaw, 'cr': -0.4 * roll, 'cp': (2.0 + 2.0 * n['spine'](t + 3.1)) * D2R,
               'hy': 14.0 * D2R * n['head_y'](1.3 * t), 'hp': (-5.0 + 8.0 * n['head_p'](1.2 * t)) * D2R}
        for s in 'lr':
            sa = SIDES[s] * (-sg) * math.cos(math.pi * (u - 0.07))      # +1: this arm forward
            f = n['a%s_f' % s[0]] if False else n['a' + s + '_f']
            prm[s + 'f'] = (12.0 + 40.0 * sp * sa + 26.0 * f(0.9 * t)) * D2R
            prm[s + 'a'] = (30.0 + 16.0 * n['a' + s + '_a'](0.8 * t) + 5.0 * sa) * D2R
            prm[s + 'e'] = (82.0 + 18.0 * sa + 24.0 * n['a' + s + '_e'](0.9 * t)) * D2R
            prm[s + 't'] = (16.0 + 10.0 * n['tw_' + s](0.7 * t)) * D2R
            prm[s + 'v'] = 0.0
            prm[s + 'p'] = (6.0 * sa) * D2R
            prm[s + 'w'] = 12.0 * D2R
        return prm

    def takeoff_upper(self, t):
        prm = {'sy': 0.0, 'sr': 0.0, 'sp': -9.0 * D2R, 'cy': 0.0, 'cr': 0.0, 'cp': -6.0 * D2R,
               'hy': 0.0, 'hp': -26.0 * D2R}
        for s in 'lr':
            prm[s + 'f'] = 148.0 * D2R
            prm[s + 'a'] = 48.0 * D2R
            prm[s + 'e'] = 22.0 * D2R
            prm[s + 't'] = 0.0
            prm[s + 'v'] = 22.0 * D2R
            prm[s + 'p'] = 8.0 * D2R
            prm[s + 'w'] = 0.0
        return prm

    def fall_upper(self, t):
        """Belly-down: back arched, head raised (he looks at the ground rushing up), arms flung out and clawing at
        the air, never in step."""
        tau = t - self.t_TO
        n = self.noise
        arch = smooth(tau / 1.0)
        prm = {'sy': 6.0 * D2R * n['spine'](0.8 * t), 'sr': 5.0 * D2R * math.sin(2 * math.pi * 0.47 * tau),
               'sp': (-6.0 - 8.0 * arch + 5.0 * math.sin(2 * math.pi * 0.9 * tau + 0.4)) * D2R, 'cy': 0.0,
               'cr': 0.0, 'cp': (-3.0 - 6.0 * arch + 4.0 * math.sin(2 * math.pi * 0.9 * tau + 1.0)) * D2R,
               'hy': 16.0 * D2R * n['head_y'](t), 'hp': (-22.0 - 14.0 * arch + 10.0 * math.sin(2 * math.pi * 0.6 * tau)) * D2R}
        for s, ph in (('l', 0.0), ('r', 2.3)):
            w = 2 * math.pi * 0.85 * tau + ph
            f0, fa = 88.0 * (1 - arch) + 45.0 * arch, 58.0 * (1 - arch) + 40.0 * arch
            late = smooth((tau - 2.2) / 0.9)          # v4: low down, arms flung up over his head (not over the roof)
            f0, fa = f0 + (150.0 - f0) * late, fa + (22.0 - fa) * late
            prm[s + 'f'] = (f0 + fa * math.sin(w)) * D2R
            # belly-down his arms claw forward and back, not straight out (the prow's face is a body-length away)
            prm[s + 'a'] = (72.0 * (1 - arch) + 16.0 * arch + 8.0 * math.sin(2 * math.pi * 0.63 * tau +
                                                                            1.3 * SIDES[s])) * D2R
            prm[s + 'e'] = (38.0 + 24.0 * math.sin(w + 1.6)) * D2R
            prm[s + 't'] = (6.0 * math.sin(w + 0.7)) * D2R
            prm[s + 'v'] = 0.0
            prm[s + 'p'] = 0.0
            prm[s + 'w'] = 0.0
        return prm

    def upper(self, t, Rh, prm, head_world=None):
        L = {'spine': rz(prm['sy']) @ ry(prm['sr']) @ rx(prm['sp']),
             'chest': rz(prm['cy']) @ ry(prm['cr']) @ rx(prm['cp'])}
        Rc = Rh @ L['spine'] @ L['chest']
        if head_world is None:
            D = rz(prm['hy']) @ rx(prm['hp'])
        else:
            D = Rc.T @ head_world
        L['neck'] = slerp_m(np.eye(3), D, 0.45)
        L['head'] = L['neck'].T @ D
        for s in 'lr':
            L.update(arm_locals(s, prm[s + 'f'], prm[s + 'a'], prm[s + 'e'], prm[s + 't'], prm[s + 'v'],
                                prm[s + 'p'], prm[s + 'w']))
        return L

    # ------------------------------------------------------------------------------------------- legs on the ground
    def leg_ground(self, t, side, P, Rh, pole_head):
        st = None
        for s in self.by_side[side]:
            if s.t0 <= t <= s.t1:
                st = s
        hj = self.hip_joint(P, Rh, side)
        if st is not None:
            A, Rf = st.ankle(t)
            Rtoe = st.toe(t)
            Rt, Rs, reach = leg_ik(hj, A, knee_pole(hj, A, Rh, side), side)
            mode = 'stance'
        else:
            sw = None
            for x in self.swings[side]:
                if x.t0 <= t <= x.t1:
                    sw = x
            Lt, Ls = sw.leg(t)
            Rt = Rh @ Lt
            Rs = Rt @ Ls
            reach = 0.0
            u = sw.u(t)
            # the foot in the ankle's own frame: from its toe-off angle to a relaxed plantar flexion, then to the
            # angle that lands it as planned
            Lf = swing_foot(sw, u, Rs, sw.heading)
            Rf = Rs @ Lf
            if not hasattr(sw, 'T0'):
                flat0 = foot_rot(math.atan2(-sw.R0[1, 1], -sw.R0[0, 1]), 0.0)
                sw.T0 = sw.R0.T @ flat0                          # the toes' bend at toe-off
            Rtoe = Rf @ slerp_m(sw.T0, np.eye(3), smooth((u - 0.02) / 0.4))
            mode = 'swing'
        return {'thigh_' + side: Rh.T @ Rt, 'shin_' + side: Rt.T @ Rs, 'foot_' + side: Rs.T @ Rf,
                'toe_' + side: Rf.T @ Rtoe}, reach, mode

    def _shin_local(self, sw, t, side, Rf_world):
        P, Rh = self.pelvis_any(t)
        hj = self.hip_joint(P, Rh, side)
        A = knee_limit(hj, sw.ankle(t))
        _, Rs, _ = leg_ik(hj, A, knee_pole(hj, A, Rh, side), side)
        return Rs.T @ Rf_world

    # ------------------------------------------------------------------------------------------- the pose at t
    def pose(self, t):
        """(pelvis, {bone: local rotation}): the body, then the cloak."""
        t = t % LOOP
        P, L = self.pose_body(t)
        L = dict(L)
        L.update(self.cape_at(t))
        return P, L

    def pose_body(self, t):
        t = t % LOOP
        if t < self.t_TO:
            return self.pose_ground(t)
        if t < self.t_gone:
            return self.pose_fall(t)
        return self.pose_hidden(t)

    # ------------------------------------------------------------------------------------------- the cloak
    def cape_at(self, t):
        if not hasattr(self, '_cp'):
            self._cape()
        ts, A = self._cp
        tt = t % LOOP
        out = {}
        for j, s in enumerate('lr'):
            au, al, su, sl = (float(np.interp(tt, ts, A[:, 4 * j + c])) for c in range(4))
            out['cape_u' + s] = ry(su) @ rx(au)
            out['cape_l' + s] = ry(sl - su) @ rx(al - au)
        return out

    def _cape(self):
        """The cloak's two halves, each two hinged segments. Every segment's angle (about the chest's left-right axis,
        + = its lower end swings BACK, measured in the chest's frame: the lower one absolute, not from the upper)
        follows a damped pendulum (heavy wool and velvet: 1.3 Hz upper, 1.7 Hz lower, a little under-damped) towards
        where gravity and the wind of his motion lay it: it streams out behind him as he runs and billows up off his
        back as he falls. Hard constraints: never into his back, never through his legs or arms (the knees, heels,
        elbows behind him push it out). A small sideways flare (about the forward axis) flutters with the wind.
        Simulated over two loops (the second is kept: periodic)."""
        dt = 1.0 / FPS
        n = int(round(LOOP * FPS))
        ts = np.arange(n + 1) * dt
        Y, Z = np.array([0.0, 1.0, 0.0]), np.array([0.0, 0.0, 1.0])
        k_air = 0.0075                                          # the run (~11 u/s) lays it back ~40 degrees
        clr = 0.04 * H
        w_u, w_l, zeta = 2 * math.pi * 1.3, 2 * math.pi * 1.7, 0.4
        PUSH = 14.0                                             # rad/s: how fast a limb can shove the cloth out
        st = {s: [0.0, 0.0, 0.0, 0.0] for s in 'lr'}           # au, vu, al, vl
        fl = {s: [0.0, 0.0] for s in 'lr'}                      # flare, its velocity
        out = np.zeros((n + 1, 8))
        prevP = None
        n_fl = {s: Noise(91 + i, freqs=(1.3, 2.1, 3.7), amps=(0.5, 0.3, 0.2)) for i, s in enumerate('lr')}
        for loop in range(2):
            for i, t in enumerate(ts):
                tt = t % LOOP
                P, L = self.pose_body(tt)
                W, R = fk(P - REST['hips'], L)
                Rc = R['chest']
                v = np.zeros(3) if prevP is None else (P - prevP) / dt
                if np.linalg.norm(v) > 60.0:                    # the hidden jumps of the return: no wind
                    v = np.zeros(3)
                prevP = P
                g = -Z - v * np.linalg.norm(v) * k_air
                gc = Rc.T @ g
                target = math.atan2(gc @ Y, -(gc @ Z)) if math.hypot(gc[1], gc[2]) > 1e-6 else 0.0
                wind = min(1.0, float(np.linalg.norm(v)) / 25.0)
                # obstacles in the chest frame: points of his legs and arms (with the half they can touch)
                obs = {'l': [], 'r': []}
                for sd in 'lr':
                    th, sh, ft = W['thigh_' + sd], W['shin_' + sd], W['foot_' + sd]
                    hl = ft + R['foot_' + sd] @ HEEL_PT
                    for q in (0.5 * (th + sh), sh, sh + 0.5 * (ft - sh), ft, hl):
                        obs[sd].append(Rc.T @ (q - W['chest']) + REST['chest'])
                    ua, fa = W['uarm_' + sd], W['farm_' + sd]
                    hd = fa + R['farm_' + sd] @ (REST['hand_' + sd] - REST['farm_' + sd])
                    for q in (0.5 * (ua + fa), fa, 0.5 * (fa + hd), hd):
                        qc = Rc.T @ (q - W['chest']) + REST['chest']
                        if abs(qc[0]) < 0.19 * H:                # only where the cloak is
                            obs[sd].append(qc)
                for j, sd in enumerate('lr'):
                    au, vu, al, vl = st[sd]
                    piv = REST['cape_u' + sd]
                    tu = min(max(target, -0.05), 2.0)
                    tl = min(max(target + 0.12 * wind, -0.05), 2.35)    # the lower half lifts further in the wind
                    # constraints: the upper segment from the back (and the arms), the lower from the legs
                    lim_u, lim_l = 0.0, -0.3
                    mid = piv + rx(au) @ np.array([0.0, 0.0, -L_CAPE_U])
                    for q in obs[sd]:
                        d = q - piv
                        hq = -(d @ Z)
                        if 0.12 * H < hq < L_CAPE_U * 1.05:           # not round the hinge itself
                            lim_u = max(lim_u, math.atan2(d @ Y + clr, hq))
                        d2 = q - mid
                        h2 = -(d2 @ Z)
                        if 0.06 * H < h2 < L_CAPE_L * 1.05:
                            lim_l = max(lim_l, math.atan2(d2 @ Y + clr, h2))
                    lim_u, lim_l = min(lim_u, 1.2), min(lim_l, 1.5)
                    vu += (w_u * w_u * (tu - au) - 2 * zeta * w_u * vu) * dt
                    au += vu * dt
                    if au < lim_u:                                 # pushed out, at most PUSH rad/s
                        au += min(lim_u - au, PUSH * dt)
                        vu = max(vu, 0.0)
                    au = min(au, 2.2)
                    # the lower segment: towards its target, and pulled along by the upper one (the cloth is one)
                    vl += (w_l * w_l * (tl - al) + 0.6 * w_l * w_l * (au - al) - 2 * zeta * w_l * vl) * dt
                    al += vl * dt
                    lim_l = max(lim_l, au - 0.35)                  # the cloth folds only so far at the waist
                    if al < lim_l:
                        al += min(lim_l - al, PUSH * dt)
                        vl = max(vl, 0.0)
                    al = min(al, au + 0.9, 2.5)
                    st[sd] = [au, vu, al, vl]
                    # the flare: out to its side, fluttering with the wind
                    sx = -1.0 if sd == 'l' else 1.0                 # ry(-a) swings +X: the left half out
                    ft_ = sx * (0.04 + 0.14 * wind * (0.6 + 0.4 * n_fl[sd](tt * 1.7)))
                    f, fv = fl[sd]
                    w_f = 2 * math.pi * 1.5
                    fv += (w_f * w_f * (ft_ - f) - 2 * 0.35 * w_f * fv) * dt
                    f += fv * dt
                    fl[sd] = [f, fv]
                    out[i, 4 * j:4 * j + 4] = (au, al, 0.6 * f, f)
        self._cp = (ts, out)

    def pose_ground(self, t):
        if t < self.t_N:
            P, head, kap, v, ph, sg = self.pelvis_run(t)
            Rh, yaw, roll, bank = self.pelvis_rot_run(t, head, kap, v, ph, sg)
        else:
            P, Rh = self.pelvis_any(t)
            _, head, kap, v, ph, sg = self.pelvis_run(self.t_N)
            _, yaw, roll, _ = self.pelvis_rot_run(self.t_N, head, kap, v, ph, sg)
            f = 1 - smooth((t - self.t_N) / (self.t_TO - self.t_N))
            yaw, roll = yaw * f, roll * f
        prm = self.run_upper(t, yaw, roll, ph, sg, v)
        w = smooth((t - (self.t_N - 0.14)) / (self.t_TO + 0.04 - (self.t_N - 0.14)))
        if w > 0:
            prm = blend_params(prm, self.takeoff_upper(t), w)
        hw = rz(head + math.pi / 2 + prm['hy']) @ rx(prm['hp'])
        L = {'hips': Rh}
        L.update(self.upper(t, Rh, prm, head_world=hw))
        self.last_reach = {}
        for s in 'lr':
            ll, reach, mode = self.leg_ground(t, s, P, Rh, head)
            L.update(ll)
            self.last_reach[s] = (reach, mode)
        return P, L

    def fall_rot(self, t):
        """v2 (the user: "he falls belly down, not feet down"): a twisting dive. He leaves the lookout leaning
        forward (the push rotates him forward), pitches over through ~1.1 s to lie belly-down, spread on the air,
        turning at the same time to face west-south-west so his legs trail along the prow's face, not into it;
        then rocks a little about that attitude as his limbs flail."""
        tau = t - self.t_TO
        n = self.noise
        p_in = 15.0 + (FALL_PITCH - 15.0) * smoother(tau / 1.15)         # angular momentum from the push
        rock = smooth((tau - 0.9) / 0.6)
        p_in += (FALL_PITCH_LATE - FALL_PITCH) * smooth((tau - 1.7) / 1.3)  # righting himself low down
        pitch = (p_in + rock * (5.0 * math.sin(2 * math.pi * 0.42 * tau + 0.6) +
                                3.0 * n['fl_p'](0.9 * t))) * D2R
        yaw = FALL_YAW * smoother(tau / 1.2) + rock * 3.0 * D2R * n["fl_y"](t)
        # rocking about his long axis, and leaning on his right side (north, the rock) as the fall goes on
        roll = (rock * 9.0 * math.sin(2 * math.pi * 0.33 * tau + 1.1) + 4.0 * n['fl_r'](t)
                + FALL_LEAN * smooth((tau - 1.2) / 1.5)) * D2R
        R = rz(yaw) @ ry(roll) @ rx(pitch)
        return slerp_m(self.R_TO, R, smooth(tau / 0.15)) if tau < 0.15 else R

    def fall_legs(self, t):
        """Belly-down: legs trailing, a little apart, kicking out of step (he is not a skydiver: he struggles)."""
        tau = t - self.t_TO
        L = {}
        for s, ph in (('l', 0.0), ('r', 2.6)):
            w = 2 * math.pi * 0.95 * tau + ph
            # v4: thighs a little forward, knees less bent (facing south his feet trail at the prow's face)
            L.update(leg_locals(s, (24.0 + 13.0 * math.sin(w)) * D2R,
                                (9.0 + 5.0 * math.sin(2 * math.pi * 0.45 * tau + ph)) * D2R,
                                max(8.0, 26.0 + 18.0 * math.sin(w + 0.9)) * D2R,
                                (30.0 + 12.0 * math.sin(w + 0.6)) * D2R, (10.0 * SIDES[s]) * D2R))
        return L

    def release(self, side):
        """The leg's local rotations at the moment it leaves the ground (stance leg) / ends its drive (free leg)."""
        if side not in self._release:
            if side == self.st_TO.side:
                _, L = self.pose_ground(self.t_TO - 1e-6)
                self._release[side] = (self.t_TO, {k: L[k] for k in L if k.endswith('_' + side) and
                                                   k.split('_')[0] in ('thigh', 'shin', 'foot', 'toe')})
            else:
                sw = self.swings[side][-1]
                t = sw.t1
                P = self.pelvis_fall(t)
                Rh = self.fall_rot(t)
                head = -math.pi / 2
                ll, _, _ = self.leg_swing_air(t, side, P, Rh, head, sw)
                self._release[side] = (t, ll)
        return self._release[side]

    def leg_swing_air(self, t, side, P, Rh, head, sw):
        Lt, Ls = sw.leg(t)
        u = sw.u(t)
        Lf = swing_foot(sw, u, Rh @ Lt @ Ls, sw.heading)
        return {'thigh_' + side: Lt, 'shin_' + side: Ls, 'foot_' + side: Lf, 'toe_' + side: np.eye(3)}, 0.0, 'air'

    def pose_fall(self, t):
        P = self.pelvis_fall(t)
        Rh = self.fall_rot(t)
        w_up = smooth((t - self.t_TO) / 0.55)
        prm = blend_params(self.takeoff_upper(t), self.fall_upper(t), w_up)
        L = {'hips': Rh}
        L.update(self.upper(t, Rh, prm))
        fk_l = self.fall_legs(t)
        for s in 'lr':
            sw = self.swings[s][-1] if s != self.st_TO.side else None
            if sw is not None and t <= sw.t1:
                ll, _, _ = self.leg_swing_air(t, s, P, Rh, -math.pi / 2, sw)
                L.update(ll)
                continue
            t_rel, Lr = self.release(s)
            w = smooth((t - t_rel) / 0.42)
            for k, R in Lr.items():
                L[k] = slerp_m(R, fk_l[k], w)
        return P, L

    # ------------------------------------------------------------------------------------------- hidden: back to the Tree
    def pose_hidden(self, t):
        if not hasattr(self, '_gone'):
            self._gone = self.pose_fall(self.t_gone - 1e-6)
            self._start = self.pose_ground(0.0)
        Pg, Lg = self._gone
        Ps, Ls = self._start
        span = LOOP - self.t_gone
        u = (t - self.t_gone) / span
        a = 0.3                                            # the first 30 %: under the ground to the Tree's column
        deep = np.array([Ps[0], Ps[1], HIDE_Z])
        if u < a:
            P = Pg + (deep - Pg) * smoother(u / a)
        else:
            P = deep + (Ps - deep) * smoother((u - a) / (1 - a))
        w = smoother(u)
        L = {k: slerp_m(Lg[k], Ls[k], w) for k in Lg}
        return P, L


def build(env_path):
    return Motion2(Ground(env_path))


# --------------------------------------------------------------------------------------------- samples for the writer
def samples(motion, k=4.0, fps=FPS):
    """The loop sampled for the curve writer: ts, {bone: N x 4 local quats}, {bone: N x 3 local positions, FILE
    units}: the mover (pelvis path), hips (its rest offset; the writer adds the mover's quantisation error), the
    effect bones (body points relative to the mover)."""
    ts = np.arange(0, int(round(LOOP * fps)) + 1) / fps
    Q = {b: [] for b in BODY}
    pos = {'mover': [], 'hips': []}
    pos.update({f: [] for f in FX})
    for t in ts:
        P, L = motion.pose(min(t, LOOP - 1e-9) if t < LOOP else 0.0)
        mover = P - REST['hips']
        W, R = fk(mover, L)
        for b in BODY:
            Q[b].append(mat_quat(L[b]))
        pos['mover'].append(mover * k)
        pos['hips'].append(REST['hips'] * k)
        for f in FX:
            pos[f].append((fx_point(f, W, R) - mover) * k)
    return ts, {b: np.array(v) for b, v in Q.items()}, {b: np.array(v) for b, v in pos.items()}


# --------------------------------------------------------------------------------------------- the ONE fall (v5)
# 2026-11-30, the user: "the animation played only once when the city is captured ... starts with Denethor running on
# top of the city and then falling". The capture swaps in the Fall variant of the landmark (a fresh model: its clip
# starts at 0 with him at the Tree); its clip is ONCE_T long: the run and the fall, then he lies hidden deep under the
# ground for the rest of the hour (the clip would only come round again after ONCE_T seconds on the same turn).
ONCE_T = 3600.0         # the in-game test (2026-11-30, 30 s cycle) showed a fresh FALL model starts at 0
ONCE_H = 1.0 / 50.0                      # knot spacing over the motion (his strides take 0.34 s)


def once_end(motion):
    """The end of the motion: he is deep under the ground (the loop's return to the Tree is not played)."""
    return motion.t_gone


def samples_once(motion, k=4.0, fps=FPS):
    """(ts, quats, positions, knots U) for lmodel.write_idle_float: the run + fall sampled densely from 0 to
    once_end, then the last pose held (a few samples out to ONCE_T pin the long span's controls)."""
    t_end = once_end(motion)
    ts_m = np.arange(0, int(t_end * fps) + 1) / fps
    hold = np.array([h for h in (t_end + 0.25, t_end + 0.5, t_end + 1.0, 20.0, 60.0, 600.0) if h < ONCE_T] + [ONCE_T])
    ts = np.concatenate([ts_m, hold])
    Q = {b: [] for b in BODY}
    pos = {'mover': [], 'hips': []}
    pos.update({f: [] for f in FX})
    last = None
    for t in ts:
        if t <= t_end - 1e-6:
            P, L = motion.pose(t)
        else:
            if last is None:
                last = motion.pose(t_end - 1e-6)
            P, L = last
        mover = P - REST['hips']
        W, R = fk(mover, L)
        for b in BODY:
            Q[b].append(mat_quat(L[b]))
        pos['mover'].append(mover * k)
        pos['hips'].append(REST['hips'] * k)
        for f in FX:
            pos[f].append((fx_point(f, W, R) - mover) * k)
    n_in = int(t_end / ONCE_H)
    interior = list(ONCE_H * np.arange(1, n_in + 1)) + [t_end + 0.5]
    import curvefit
    U = curvefit.full_knots(interior, ONCE_T)
    return ts, {b: np.array(v) for b, v in Q.items()}, {b: np.array(v) for b, v in pos.items()}, U
