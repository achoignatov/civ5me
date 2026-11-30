"""Least-squares Granny curves for long, detailed motion (Denethor's run, 2026-11-30), in the stock formats only.

Both formats are clamped quadratic B-splines with uniform interior knots (granim.py, puffs.py):
  * D4nK16uC15u orientations: any number of spans (16-bit knots); quaternion controls (15-bit);
  * D3K8uC8u positions: exactly 255 spans over the loop (8-bit knots), 8-bit controls per axis (scale + offset).
The controls are FITTED (least squares over densely sampled motion), not sampled at Greville points, so the curve
follows the motion as closely as the format allows. Positions that travel far (82 units of fall) lose precision to
the 8-bit controls (range / 255 per step); a CHILD bone with the same knots then carries the quantisation error of its
parent's controls (residual), to within (residual range) / 255: the pair is exact to ~1e-3 units.
Fast decoders (numpy) for checking the written curves are here too.
"""
import math
import struct

import numpy as np

import granim


def basis_matrix(ts, T, m):
    """N x (m + 2) values of the clamped uniform quadratic B-spline basis (m spans on [0, T]) at times ts."""
    ts = np.clip(np.asarray(ts, float), 0.0, T)
    h = T / m
    n = m + 2
    U = np.concatenate([[0.0, 0.0, 0.0], h * np.arange(1, m), [T, T, T]])
    A = np.zeros((len(ts), n))
    span = np.minimum((ts / h).astype(int), m - 1) + 2          # U[span] <= t < U[span + 1]
    for r, (t, i) in enumerate(zip(ts, span)):
        # Cox-de Boor for degree 2, the three non-zero functions N[i-2], N[i-1], N[i]
        left = [t - U[i + 1 - j] for j in range(3)]
        right = [U[i + j] - t for j in range(3)]
        Nv = [1.0, 0.0, 0.0]
        for j in range(1, 3):
            saved = 0.0
            for k in range(j):
                den = right[k + 1] + left[j - k]
                tmp = Nv[k] / den if den > 0 else 0.0
                Nv[k] = saved + right[k + 1] * tmp
                saved = left[j - k] * tmp
            Nv[j] = saved
        A[r, i - 2:i + 1] = Nv
    return A


def lsq(A, Y, smooth=1e-6):
    """Controls C minimising |A C - Y|^2 (+ a whisper of second-difference smoothing for ill-posed spans)."""
    n = A.shape[1]
    D = np.diff(np.eye(n), 2, axis=0)
    M = A.T @ A + smooth * D.T @ D
    return np.linalg.solve(M, A.T @ Y)


# --------------------------------------------------------------------------- positions (D3K8uC8u)
TICKS = 255


def ooks_trunc(T):
    ooks = 255.0 / T
    trunc = struct.unpack('<I', struct.pack('<f', ooks))[0] >> 16
    return trunc, struct.unpack('<f', struct.pack('<I', trunc << 16))[0]


def quantize3(C):
    """8-bit controls: (bytes, scale, offset, decoded controls)."""
    lo, hi = C.min(0), C.max(0)
    scale = np.where(hi - lo > 1e-7, (hi - lo) / 255.0, 1.0)
    q = np.clip(np.round((C - lo) / scale), 0, 255).astype(int)
    return q, scale, lo, q * scale + lo


def d3k8_variant(members, q, scale, lo, T):
    trunc, ooks_t = ooks_trunc(T)
    assert abs(TICKS / ooks_t - T) < 1e-4, 'the loop length %g is not exact in the truncated knot scale' % T
    knots = [0, 0] + list(range(1, TICKS)) + [TICKS]
    kc = knots + [int(c) for row in q for c in row]
    import gr2
    return gr2.Variant(members, {'CurveDataHeader_D3K8uC8u': {'Format': 11, 'Degree': 2},
                                 'OneOverKnotScaleTrunc': trunc,
                                 'ControlScales': [float(x) for x in scale],
                                 'ControlOffsets': [float(x) for x in lo],
                                 'KnotsControls': [{'UInt8': x} for x in kc]})


def fit_positions(ts, Y, T):
    """Fitted 257 controls (TICKS spans) for positions Y (N x 3) sampled at ts."""
    A = basis_matrix(ts, T, TICKS)
    return lsq(A, np.asarray(Y, float))


# --------------------------------------------------------------------------- orientations (D4nK16uC15u)
def continuous(Q):
    Q = np.array(Q, float)
    for i in range(1, len(Q)):
        if Q[i] @ Q[i - 1] < 0:
            Q[i] = -Q[i]
    return Q


def fit_quats(ts, Q, T, m):
    """Curve dict (lmodel.Curves.yaw format) of a rotation sampled as quaternions Q (N x 4, x y z w) at ts."""
    Q = continuous(Q)
    A = basis_matrix(ts, T, m)
    C = lsq(A, Q)
    C = C / np.linalg.norm(C, axis=1, keepdims=True)
    one_over = 65535.0 / T
    h = T / m
    knots = [0.0, 0.002] + [h * i for i in range(1, m)] + [T]
    cq = []
    for q in C:
        cq += list(granim.quat_encode(tuple(q)))
    return dict(knots=[int(round(k * one_over)) for k in knots], controls=cq, one_over=one_over, entries=0x0000)


# --------------------------------------------------------------------------- free knots, float (DaK32fC32f)
# v5 (2026-11-30, Denethor falls ONCE when the city is captured): a clip of an hour whose first seconds carry the
# motion and whose last span holds still. The 8/16-bit knot formats can't do that (255 uniform spans; 65535 ticks), so
# every track is the stock DaK32fC32f (float knots + float controls, any dimension; e.g. the Byzantine leader scene's
# positions, vendor/civ5/theodora_neutral_idle.gr2), a clamped quadratic B-spline on any knots.
FLOAT_TEMPLATE = None


def full_knots(interior, T):
    """The clamped degree-2 knot vector [0, 0, 0, interior..., T, T, T]."""
    return np.concatenate([[0.0, 0.0, 0.0], np.asarray(interior, float), [T, T, T]])


def basis_matrix_u(ts, U):
    """N x n values of the quadratic B-spline basis on the full knot vector U (n = len(U) - 3) at times ts."""
    T = U[-1]
    ts = np.clip(np.asarray(ts, float), 0.0, T)
    n = len(U) - 3
    A = np.zeros((len(ts), n))
    for r, t in enumerate(ts):
        i = int(np.searchsorted(U, t, side='right')) - 1
        i = min(max(i, 2), n - 1)                                  # U[i] <= t < U[i + 1], clamped to the last span
        left = [t - U[i + 1 - j] for j in range(3)]
        right = [U[i + j] - t for j in range(3)]
        Nv = [1.0, 0.0, 0.0]
        for j in range(1, 3):
            saved = 0.0
            for k in range(j):
                den = right[k + 1] + left[j - k]
                tmp = Nv[k] / den if den > 0 else 0.0
                Nv[k] = saved + right[k + 1] * tmp
                saved = left[j - k] * tmp
            Nv[j] = saved
        A[r, i - 2:i + 1] = Nv
    return A


def float_variant(U, C):
    """gr2.Variant of a DaK32fC32f curve: knots as Granny stores them (one per control: U[1:n+1], the second nudged
    off zero like the stock files), controls flattened."""
    import gr2
    global FLOAT_TEMPLATE
    if FLOAT_TEMPLATE is None:
        import os
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'vendor', 'civ5',
                            'theodora_neutral_idle.gr2')
        r = gr2.read(path).root()
        for tg in r['TrackGroups']:
            for t in tg['TransformTracks']:
                v = t['PositionCurve']['CurveData']
                if 'CurveDataHeader_DaK32fC32f' in v.value:
                    FLOAT_TEMPLATE = v.members
                    break
            if FLOAT_TEMPLATE is not None:
                break
    C = np.asarray(C, float)
    n = len(C)
    k = list(U[1:n + 1])
    k[1] = max(k[1], min(5e-4, k[2] * 0.5))
    return gr2.Variant(FLOAT_TEMPLATE, {'CurveDataHeader_DaK32fC32f': {'Format': 1, 'Degree': 2}, 'Padding': 0,
                                        'Knots': [{'Real32': float(x)} for x in k],
                                        'Controls': [{'Real32': float(x)} for x in C.ravel()]})


def decode_float(value):
    """(U, C) of a written DaK32fC32f curve (for the checks)."""
    k = [x['Real32'] for x in value['Knots']]
    c = np.array([x['Real32'] for x in value['Controls']])
    n = len(k)
    C = c.reshape(n, -1)
    U = np.concatenate([[0.0], [0.0, 0.0], k[2:], [k[-1], k[-1]]])
    return U, C


# --------------------------------------------------------------------------- fast decoders (checks)
class QuatTrack:
    def __init__(self, value):
        kc = [x['UInt16'] for x in value['KnotsControls']]
        knots, quats = granim.decode_curve(kc, value['OneOverKnotScale'], value['ScaleOffsetTableEntries'])
        self.Q = continuous(np.array(quats))
        self.T = knots[-1]
        self.n = len(quats)
        self.knots = knots

    def matrix(self, ts):
        m = self.n - 2
        return basis_matrix(ts, self.T, m)

    def at(self, A):
        q = A @ self.Q
        return q / np.linalg.norm(q, axis=1, keepdims=True)


class PosTrack:
    def __init__(self, value):
        kc = [x['UInt8'] for x in value['KnotsControls']]
        n = len(kc) // 4
        _, ooks = (None, struct.unpack('<f', struct.pack('<I', value['OneOverKnotScaleTrunc'] << 16))[0])
        self.T = kc[n - 1] / ooks
        sc, off = np.array(value['ControlScales']), np.array(value['ControlOffsets'])
        self.C = np.array(kc[n:], float).reshape(n, 3) * sc + off
        self.n = n

    def at(self, ts):
        return basis_matrix(ts, self.T, self.n - 2) @ self.C


def quat_to_mat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def self_test():
    T = 10.0
    ts = np.linspace(0, T, 2401)
    Y = np.stack([np.sin(ts), 30 * np.cos(0.3 * ts), -0.5 * 9.8 * (ts - 3) ** 2], 1)
    C = fit_positions(ts, Y, T)
    A = basis_matrix(ts, T, TICKS)
    err = np.abs(A @ C - Y).max()
    assert err < 2e-3, err
    q, sc, lo, dec = quantize3(C)
    R = C - dec                                      # the child's residual controls
    q2, sc2, lo2, dec2 = quantize3(R + np.array([0.0, 0.0, 2.0]))
    tot = A @ (dec + dec2 - np.array([0.0, 0.0, 2.0]))
    err2 = np.abs(tot - Y).max()
    assert err2 < 5e-3, err2
    return err, err2


if __name__ == '__main__':
    print('curvefit self-test: fit %.2e, quantised pair %.2e' % self_test())
