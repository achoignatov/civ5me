"""The Balrog of Moria, AI version (2026-12-07): the Goblins' capital landmark, after the user's "redo the custom model
for Moria ... use Comfy to make an extremely detailed Balrog true to the films ... emerging from the ground from the
waist up ... taller ... flames engulfing the head and horns".

The figure is not sculpted here but GENERATED on the local GPU (docs/SPLASH.md, tools/landmarks/ai/):
Qwen-Image 2.1 painted the film's Balrog rising waist-deep from a ring of broken rock (tools/landmarks/ai/
balrog_prompt.txt, seed 3), TRELLIS.2 turned that picture into a textured mesh (tools/landmarks/ai/to_3d.py ->
build/landmarks/ai/balrog/*.glb). This module places that mesh on the tile, splits it into static parts (each its own
2048 texture and 32k budget) and bakes its own colours (glbmesh.py, bake.py albedo_src; the glowing lava seams are
kept bright: b.hot_keep). Unlike Bag End's AI hill (thin flowers and fences became shards), a creature is one solid
body: it survives the decimation.

Kept from the sculpted Balrog (balrog.py, v1-v8, approved size and fire): the rocky mound with the molten rift that
hides the stock houses (balrog.build), the three stones in the rift carrying the effect bones (balrog.build_eye),
and the FIRE: the stock fire pit's shader-scrolled fire on still cards (flames.write_fire; the only fire that never
flickered in game), now placed on the generated body's own surface: the skull and BOTH HORNS engulfed (two new sets),
the shoulders, the back, the arms.
"""
import math
import os
import random
import zlib

import numpy as np
from mathutils import Vector

import blib
import glbmesh
import balrog as B

BAKE = True
BAKE_PX = 2048
EYE_PX = B.EYE_PX
EYE_AO = B.EYE_AO
PART_AO = 32
HEX = B.HEX

GLB = os.environ.get('BALROG_GLB', os.path.join(os.path.dirname(__file__), '..', '..', '..', 'build', 'landmarks',
                                                'ai', 'balrog', 'balrog_s3_trellis_00001.glb'))
YAW = float(os.environ.get('BALROG_YAW', '0'))       # turns the generated mesh so his face looks to -Y (the camera)
HEIGHT = float(os.environ.get('BALROG_H', '160'))    # the mesh's height BEFORE he is tipped back (top ends ~140; v8: ~97)
XSCALE = 0.92          # a little narrower: his hands stay where v8's were, in the neighbouring hexes
SINK = float(os.environ.get('BALROG_SINK', '1.5'))   # the bottom of his rock ring below the game's ground
CENTER = (0.0, 2.0)
SAT, CONTRAST, GAMMA = 1.15, 1.08, 1.0               # the generated texture is a little paler than its picture
TRIS = 22000           # per part: the bake's unwrap about doubles the vertices of a noisy surface (Bag End AI)
N_PARTS = 6            # parts of the figure (k-d split, balanced triangle counts)

_M = {}


PAINT = os.environ.get('BALROG_PAINT', GLB.replace('_trellis_00001.glb', '_paint.png'))   # ai/project_paint.py


def level(v):
    """TRELLIS builds the mesh in the picture's camera frame: the picture looked down on him, so his base ring is
    tilted. Turn about X (and Y) so the base is flattest: the most vertices in a thin band above the lowest point."""
    def rot(v, ax, deg):
        c, s_ = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        v = v.copy()
        i, j = (1, 2) if ax == 'x' else (0, 2)
        v[:, i], v[:, j] = c * v[:, i] - s_ * v[:, j], s_ * v[:, i] + c * v[:, j]
        return v

    sub = v[::7]
    h = np.ptp(sub[:, 2])

    def score(w):
        return int((w[:, 2] < w[:, 2].min() + 0.025 * h).sum())
    best = (score(sub), 0.0, 0.0)
    for ax_x in np.arange(-40.0, 40.1, 1.0):
        w = rot(sub, 'x', ax_x)
        best = max(best, (score(w), ax_x, 0.0))
    for ax_y in np.arange(-12.0, 12.1, 1.0):
        w = rot(rot(sub, 'x', best[1]), 'y', ax_y)
        best = max(best, (score(w), best[1], ax_y))
    print('balrog_ai: levelled by %.0f deg about X, %.0f about Y' % best[1:])
    return rot(rot(v, 'x', best[1]), 'y', best[2])


TILT = float(os.environ.get('BALROG_TILT', '24'))    # degrees he is tipped back (the generated pose crouched forward)
RUBBLE_Z = 13.0        # the generated rock ring and rubble below this (before tipping) are cut: our mound replaces them
RUBBLE_R = 52.0
RING_Z = 30.0          # the ring's wall round his waist (outside WAIST_R) up to this
WAIST_R = 22.0
BACK_Y, BACK_K = 40.0, 0.6
HAND_X = 38.0          # ...but not the hands (|x| beyond this)


def _big_pieces(t, keep, nv, share=0.01):
    """Triangles of the kept connected pieces holding at least `share` of the kept triangles."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    k = t[keep]
    e = np.concatenate([k[:, [0, 1]], k[:, [1, 2]]])
    g = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nv, nv))
    _, lab = connected_components(g, directed=False)
    tl = lab[k[:, 0]]
    cnt = np.bincount(tl)
    big = cnt[tl] >= share * len(k)
    out = np.zeros(len(t), bool)
    out[np.nonzero(keep)[0][big]] = True
    print('balrog_ai: %d pieces, kept %d (dropped %d crumbs)' % (int((cnt > 0).sum()), int((cnt >= share * len(k)).sum()),
                                                              int((~big).sum())))
    return out


def rear_up(m):
    """The generated pose crouches forward like the picture (seen from in front): from the game's camera high above
    only the top of his skull showed. Tip him back about the line of his planted hands (they stay on the ground),
    then cut the generated rock ring and rubble (our mound and rift take their place) and all below the ground."""
    v, t, uv = m['verts'], m['tris'], m['uv']
    c0 = v[t].mean(1)
    low = v[(v[:, 2] < 6.0) & (np.abs(v[:, 0]) > HAND_X) & (v[:, 1] < CENTER[1] - 10.0)]      # the claws, in front
    yp = float(np.median(low[:, 1])) if len(low) else -35.0
    a = math.radians(TILT)
    Y, Z = v[:, 1] - yp, v[:, 2].copy()
    v = v.copy()
    v[:, 1] = yp + Y * math.cos(a) + Z * math.sin(a)
    v[:, 2] = -Y * math.sin(a) + Z * math.cos(a)
    # the wings reach far back into the hex behind: fold their back edges in (the render envelope, hex_in 100)
    yb = v[:, 1] > BACK_Y
    v[yb, 1] = BACK_Y + (v[yb, 1] - BACK_Y) * BACK_K
    c = v[t].mean(1)
    r0 = np.hypot(c0[:, 0] - CENTER[0], c0[:, 1] - CENTER[1])
    rubble = ((c0[:, 2] < RUBBLE_Z) & (r0 < RUBBLE_R) & (np.abs(c0[:, 0]) < HAND_X)) | (
        (c0[:, 2] < RING_Z) & (r0 > WAIST_R) & (r0 < RUBBLE_R) & (np.abs(c0[:, 0]) < HAND_X))     # the ring's wall
    keep = ~rubble & (v[t][:, :, 2].min(1) > -2.9)
    keep &= _big_pieces(t, keep, len(v))        # the leftover crumbs of the cut ring
    print('balrog_ai: tipped back %.0f deg about the hands (y %.1f), cut %d rubble + %d underground triangles' % (
        TILT, yp, int(rubble.sum()), int((~rubble & ~keep).sum())))
    return dict(m, verts=v, tris=t[keep], uv=uv[keep])


def mesh():
    if 'm' not in _M:
        from PIL import Image
        m = glbmesh.load(GLB)
        if os.path.exists(PAINT):        # the source picture projected back onto the mesh (lava seams, eyes, maw)
            m['albedo'] = np.asarray(Image.open(PAINT).convert('RGB'), np.uint8)
        m['albedo'] = glbmesh.grade(m['albedo'], sat=SAT, contrast=CONTRAST, gamma=GAMMA)
        m['verts'] = level(m['verts'])
        m = glbmesh.place(m, yaw=YAW, height=HEIGHT, center=CENTER, sink=SINK)
        m['verts'][:, 0] = CENTER[0] + (m['verts'][:, 0] - CENTER[0]) * XSCALE
        _M['m'] = rear_up(m)
        v = _M['m']['verts']
        print('balrog_ai: %d verts %d tris, bbox %s .. %s' % (len(v), len(m['tris']), v.min(0).round(1),
                                                               v.max(0).round(1)))
    return _M['m']


def lo():
    """The game mesh (all parts), decimated once; and its k-d split into N_PARTS groups of whole triangles."""
    if 'lo' not in _M:
        v, t = glbmesh.game_mesh(mesh(), N_PARTS * TRIS)
        _M['lo'] = (v, t)
        _M['part'] = _kd_split(v[t].mean(1), N_PARTS)
        print('balrog_ai: game mesh %d verts %d tris, parts %s' % (len(v), len(t), np.bincount(_M['part'])))
    return _M['lo']


def _kd_split(c, n):
    """Label centroids c with n parts of about equal size: recursive halving along the longest extent."""
    lab = np.zeros(len(c), np.int64)
    groups = [(np.arange(len(c)), n, 0)]
    while groups:
        idx, k, base = groups.pop()
        if k == 1:
            lab[idx] = base
            continue
        ext = np.ptp(c[idx], 0)
        ax = int(np.argmax(ext[:2] * 1.0)) if ext[2] < max(ext[:2]) else 2
        order = idx[np.argsort(c[idx, ax])]
        k1 = k // 2
        cut = len(order) * k1 // k
        groups.append((order[:cut], k1, base))
        groups.append((order[cut:], k - k1, base + k1))
    return lab


def _part_fn(i):
    def build_part(b):
        b.ao_distance = 4.0
        b.tiny_px = 0
        b.normal_fn = None
        b.hires_emboss = 0.6         # the generated texture already has its own shading: a lighter relief on top
        b.hires_extrusion = 0.8
        b.uv_angle = 80
        b.hot_keep = (0.06, 0.25)    # the lava seams, eyes and maw stay bright (bake.py)
        glbmesh.material('balai', spec=0.2, refl=14)
        lo()
        n = glbmesh.to_builder(b, mesh(), _M['lo'], 'balai', lambda c, i=i: _sel_by_index(c, i))
        print('balrog_ai part %d: %d verts %d tris' % ((i,) + n))
    return build_part


def _sel_by_index(c, i):
    # to_builder hands the centroids of the whole game mesh in order: the part labels are per triangle
    return _M['part'] == i


# --------------------------------------------------------------------------- the main static part: v8's mound
def build(b, eye=False):
    for s, p in HANDS.items():
        B.ARMS[s]['palm'] = Vector(p)          # the rubble craters of the mound under his hands
    B.build(b, eye)


def build_eye(b):
    B.build_eye(b)


# --------------------------------------------------------------------------- landmarks on the generated body
# measured on the placed mesh (in-game units; see the preview), set after the first look
HANDS = {-1: (-60.0, -38.0, 3.0), 1: (60.0, -38.0, 3.0)}      # the rubble craters of the mound under his claws


def _faces():
    """The game mesh's faces: centroids, normals, areas."""
    if 'faces' not in _M:
        v, t = lo()
        p = v[t]
        c = p.mean(1)
        n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        a = np.linalg.norm(n, axis=1)
        n = n / np.maximum(a[:, None], 1e-9)
        _M['faces'] = (c, n, a * 0.5)
    return _M['faces']


CAM = np.array((0.0, -0.55, 0.83))       # towards the game camera (from above, from the south)


def surface_pts(sel, n, seed, face_min=0.0, lift=0.6, up_min=-1.0, front_max=1.0):
    """n points spread over the selected part of the body's surface (farthest-point sampling), each lifted a little
    off it along its normal; only faces turned towards the game camera (or up) by at least face_min, turned up by at
    least up_min (fire rises from the tops of limbs, not their sides), and facing south (the camera) by at most
    front_max (no cards in front of the face)."""
    c, nr, a = _faces()
    m = sel(c) & ((nr @ CAM) >= face_min) & (nr[:, 2] >= up_min) & (-nr[:, 1] <= front_max)
    idx = np.nonzero(m)[0]
    if len(idx) == 0:
        return []
    rng = np.random.default_rng(seed)
    pick = [int(rng.choice(idx, p=a[idx] / a[idx].sum()))]
    d = np.linalg.norm(c[idx] - c[pick[0]], axis=1)
    while len(pick) < min(n, len(idx)):
        j = int(np.argmax(d))
        pick.append(int(idx[j]))
        d = np.minimum(d, np.linalg.norm(c[idx] - c[idx[j]], axis=1))
    return [Vector(c[i] + nr[i] * lift) for i in pick]


def _box(lo_, hi_):
    lo_, hi_ = np.array(lo_), np.array(hi_)
    return lambda c: np.all((c >= lo_) & (c <= hi_), axis=1)


# regions (in-game units), set after the first look at the placed mesh
R_CROWN = _box((-14, -26, 118), (14, 22, 150))                     # the skull's crown between the horns
R_HORN = {-1: _box((-70, -40, 100), (-14, 30, 150)), 1: _box((14, -40, 100), (70, 30, 150))}
R_HEAD = _box((-20, -36, 84), (20, 18, 118))                      # brow, cheeks, jaw, the back of the skull
R_MANE = _box((-46, -5, 68), (46, 45, 102))                       # neck and shoulders behind the head
R_BODY = _box((-26, 20, 55), (26, 70, 100))                       # the upper back between the wings
R_UPPER = {-1: _box((-78, -25, 40), (-32, 40, 92)), 1: _box((32, -25, 40), (78, 40, 92))}
R_FORE = {-1: _box((-82, -52, 4), (-38, 12, 45)), 1: _box((38, -52, 4), (82, 12, 45))}


def _emit(sel, n, seed, scale, **kw):
    return [(p, scale) for p in surface_pts(sel, n, seed, **kw)]


def _crown_emitters():
    return _emit(R_CROWN, 14, 1, 1.0, face_min=-0.3, up_min=0.0)


def _horn_emitters(s):
    return _emit(R_HORN[s], 15, 2 + s, 0.95, face_min=-0.4, up_min=-0.1)


def _head_emitters():
    """The sides and back of the skull: the face stays clear (its glowing eyes and maw)."""
    return _emit(R_HEAD, 12, 5, 0.85, face_min=-0.3, up_min=-0.2, front_max=0.2)


def _mane_emitters():
    return _emit(R_MANE, 15, 6, 1.0, face_min=0.0, up_min=0.3)


def _body_emitters():
    return _emit(R_BODY, 12, 7, 0.9, face_min=-0.2, up_min=0.2)


def _upper_emitters(s):
    return _emit(R_UPPER[s], 8, 8 + s, 1.1, face_min=0.1, up_min=0.45)


def _fore_emitters(s):
    return _emit(R_FORE[s], 6, 11 + s, 0.95, face_min=0.1, up_min=0.5)


def _mid(sel):
    c, _, _ = _faces()
    m = sel(c)
    return tuple(c[m].mean(0)) if m.any() else (0.0, 0.0, 60.0)


T_FLAME = B.T_FLAME
FLAME_SETS = {      # key -> (effect file, bone, emitters fn, tongue height (in-game units), per emitter, glow, lean back)
    'BALROG_CROWN': ('MEC_BalrogCrown', 'fxcrown', _crown_emitters, 34.0, 2, True, None),
    'BALROG_HORNL': ('MEC_BalrogHornL', 'fxhornl', lambda: _horn_emitters(-1), 26.0, 2, False, None),
    'BALROG_HORNR': ('MEC_BalrogHornR', 'fxhornr', lambda: _horn_emitters(1), 26.0, 2, False, None),
    'BALROG_HEAD': ('MEC_BalrogHead', 'fxheadf', _head_emitters, 24.0, 2, False, None),
    'BALROG_MANE': ('MEC_BalrogMane', 'fxmane', _mane_emitters, 30.0, 2, False, None),
    'BALROG_BODY': ('MEC_BalrogBody', 'fxbody', _body_emitters, 24.0, 2, False, -30.0),
    'BALROG_ARML': ('MEC_BalrogArmL', 'fxarml', lambda: _upper_emitters(-1), 28.0, 2, False, -10.0),
    'BALROG_ARMR': ('MEC_BalrogArmR', 'fxarmr', lambda: _upper_emitters(1), 28.0, 2, False, -10.0),
    'BALROG_FOREL': ('MEC_BalrogForeL', 'fxforel', lambda: _fore_emitters(-1), 22.0, 2, False, -10.0),
    'BALROG_FORER': ('MEC_BalrogForeR', 'fxforer', lambda: _fore_emitters(1), 22.0, 2, False, -10.0),
}
_REGION = {'fxcrown': R_CROWN, 'fxhornl': R_HORN[-1], 'fxhornr': R_HORN[1], 'fxheadf': R_HEAD, 'fxmane': R_MANE,
           'fxbody': R_BODY, 'fxarml': R_UPPER[-1], 'fxarmr': R_UPPER[1], 'fxforel': R_FORE[-1],
           'fxforer': R_FORE[1]}


def rig():
    """Bones of the skinned part (in-game units): (name, parent, position, effect key). Every bone sits in the middle
    of its flame set (the cards are written relative to it)."""
    out = []
    for key, (_, bone, _, _, _, _, _) in FLAME_SETS.items():
        out.append((bone, 'eyeroot', _mid(_REGION[bone]), key))
    return out


EYE_C = B.EYE_C
GAZE = B.GAZE


def flame_tongues(key, k):
    import flames
    name, bone, emf, hgt, per, glow, tilt = FLAME_SETS[key]
    bw = Vector(next(r[2] for r in rig() if r[0] == bone))
    rng = random.Random(zlib.crc32(name.encode()) & 0xffff)
    em = [(((p - bw) * k).x, ((p - bw) * k).y, ((p - bw) * k).z, s) for p, s in emf()]
    tongues = flames.steady_tongues(em, T_FLAME, rng, per=per, size=hgt * k, tilt=tilt)
    if glow:      # a big soft heat glow behind the head
        tongues = tongues[:29]
        tongues.append(flames.Tongue((0.0, 6.0 * k, 2.0 * k), 52.0 * k, 60.0 * k, flames.GLOW_CELL, T_FLAME, 1, 0.0,
                                     0.0, 0.0, glow=True, seed=3))
    return tongues[:30]


def model_effects(out_dir, k):
    """The fire: the flame cards in their steady places, drawn with the stock fire pit's shader-animated fire."""
    import flames
    bases, masks = flames.fire_textures(out_dir, 'MEC_Balrog')
    files = bases + masks + ['MEC_Balrog_FireUV.dds', 'MEC_Balrog_EmberUV.dds']
    for key, (name, bone, _, _, _, glow, _) in FLAME_SETS.items():
        tg = [t for t in flame_tongues(key, k) if not t.glow]
        files += flames.write_fire(out_dir, name, tg, bases, masks)
    return files


def preview_overlays(out_dir):
    """The fire for the preview: every card with one frame of the stock fire (fire photo x silhouette), additive."""
    import dds
    import flames
    b = dds.decode_dxt3(os.path.join(out_dir, 'MEC_Balrog_FireB0.dds')).astype(np.float32)
    m = dds.decode_dxt3(os.path.join(out_dir, 'MEC_Balrog_FireM0.dds')).astype(np.float32)
    img = b.copy()
    img[..., 3] = b[..., 3] * m[..., 3] / 255.0
    img = np.clip(img, 0, 255).astype(np.uint8)
    out = []
    for key, (name, bone, _, _, _, _, _) in FLAME_SETS.items():
        bw = next(r[2] for r in rig() if r[0] == bone)
        for tg in flame_tongues(key, 4.0):
            if tg.glow:
                continue
            q = flames.rest_quat(tg)
            hw = tg.w / 2
            P = []
            for (x, z) in ((-hw, -0.06 * tg.h), (hw, -0.06 * tg.h), (hw, 0.94 * tg.h), (-hw, 0.94 * tg.h)):
                rx, ry, rz = flames.qrotate(q, (x, 0.0, z))
                P.append((bw[0] + (tg.base[0] + rx) / 4.0, bw[1] + (tg.base[1] + ry) / 4.0,
                          bw[2] + (tg.base[2] + rz) / 4.0))
            out.append((P, [(0, 1, 2, 3)], [(0.0, 1.0), (1.0, 1.0), (1.0, 0.0), (0.0, 0.0)], img))
    return out


EXTRA_STATICS = [('ai%d' % i, _part_fn(i), 2048) for i in range(N_PARTS)]

# preview views: the game's camera on the whole landmark, the head, a hand, the side
PREVIEW = [((0, -230, 290), (0, -8, 50), 38),
           ((0, -120, 150), (0, -15, 100), 34),
           ((-40, -110, 60), (-60, -40, 6), 30),
           ((180, -80, 110), (0, 0, 60), 36)]
PREVIEW_EYE = B.PREVIEW_EYE
