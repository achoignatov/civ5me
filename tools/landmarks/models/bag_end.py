"""Bag End v13 (2026-12-07, the HYBRID: v12 hand-built, its hill turf and oak leaves from ComfyUI Qwen-Image
photographs, textures/PROMPTS.txt; a whole TRELLIS image-to-3D Bag End, models/bag_end_ai.py, fell apart at the game's
polycount). v12: the landmark of the Hobbits' capital, The Shire (an IMPROVEMENT, docs/LANDMARKS.md).

2026-11-30, a complete redesign (the user: "impressive and noticeable like Barad-dur, Minas Tirith and Treebeard";
the area marked in screenshots/bag-end-old.png). v1-v11 (the garden in its own hex, Bilbo and Gandalf smoking) are in
git history.

  * THE HILL, a Gauss bell (44 high) that spills over the neighbouring tiles to the west, east, north-west and
    north-east and melts into them, but never crosses the river along the southern tiles: its southern edge follows
    the river (the default start of the Hobbits: a river along the south-west and south-east edges of the capital's
    tile; RIVER below), 5.5 units clear of its middle. Wherever the city is founded the model stays the same.
  * BAG END cut into the hill's southern foot, right on the shore: "a perfectly round door like a porthole, painted
    green, with a shiny yellow brass knob in the exact middle" (The Hobbit, ch. 1), 14.4 across, in an arch of dressed
    stones; "deep-set round windows looking over his garden and meadows beyond, sloping down to the river" (ibid.):
    four round windows (two large beside the door, two smaller further along), warm candlelight in them; a curved
    front of field stone under a thick lip of turf; a strip of garden between the front and the river: stepping
    stones from the door to the gate, a low fence along the shore, sunflowers, flower beds, a window box, a bench.
  * THE OAK above Bag End (the film's tree over the hill), crowning the summit: built like Minas Tirith's White Tree
    (a trunk of twisted strands, four orders of branches) but green and dense, oak-leaf clusters in cut-out cards.
  * The brick chimney on the hill (its smoke unchanged: the user's "don't touch the chimney").

Models (Minas Tirith's proven layout: a static main part + extra statics, each with its own 2048 texture, + a small
skinned part on the still bone that carries the effect bones):
  main  = the hill, the stone front with its arches, the doorstep, the chimney;
  front = the door, the windows, the garden (flowers, sunflowers, stepping stones, window box);
  grass = ~3,300 cut-out tufts of meadow grass over the hill;
  tree  = the oak;
  eye   = the fence and gate along the shore, the bench (nothing moves); bones: the windows' glow and candle flicker,
          the chimney's smoke.
Natural and real (landmark-realism): muted greens, weathered stone and timber, faded paint.
"""
import math
import os
import random

from mathutils import Vector
import numpy as np

import blib
import sprites
from blib import material, hexcol as h, box, cyl, lathe, blob, ring, T
from moria_v4 import smooth, fbm, tube, _spline as spline
from erebor import oriented, seg_dist, slab_xz, bar_xz

BAKE = True
BAKE_PX = 2048
EYE_PX = 1024
EYE_AO = 16
PART_AO = 24
TINY_PX = 12
PIVOT_MATS = set()                 # nothing moves

HEX = 33.6
FLOOR = -1.0
G0 = 0.45                          # the meadow, just above the game's ground

# The hill: a Gauss bell, narrower to the north, broader to the south (so the front cut into it stands tall)
HILL = (0.0, 6.0)
HH = 49.0                          # v12b (user: "a little taller and wider at its top"): 44 -> 54, a flatter top
SX, SYN, SYS = 31.0, 21.0, 31.0         # v12c: 49 high (between v12 and v12b), a little less spread
PB = 1.4                           # super-Gaussian: exp(-q^PB) is flatter on top than a Gauss bell (PB = 1)
WALL_H = 21.0                      # the stone front's height; above it a steep bank of turf climbs to the hill
BANK = 1.25                        # the bank's slope above the front (rise per unit back)
FOOT_X, FOOT_N, FOOT_S = 56.0, 34.0, 37.0   # its outline: an ellipse +-64 east-west (half-way into the W/E
                                           # tiles), 38 north / 40 south of HILL (the shore cuts the south)
# The river along the southern edges of the capital's tile and its W/E neighbours (the edges zigzag between y -38.8
# under each tile's centre and -19.4 at the corners; the game draws the river smoothed: about -35 under the centre and
# -25 at the corners, measured on screenshots/bag-end-old.png). Nothing of the model stands south of RIVER + MARGIN.
RIVER_MARGIN = 5.5

# Bag End's front: centre (x, y), facing south (270), half-width W, curvature c (y = c l^2: the ends curve back)
BAG = dict(x=0.0, y=-22.0, deg=270, W=27.5, c=0.012)
DOOR_R = 7.2
DOOR_ZC = DOOR_R + 0.4
WINDOWS = [(-15.0, 8.8, 3.9), (15.0, 8.8, 3.9), (-22.3, 7.9, 2.9), (22.3, 7.9, 2.9)]    # (l, centre z, radius)
GATE_X = 7.5                       # the garden gate in the fence along the shore
# v12d (the user: "two trees on top of the hill"): the approved oak moved as it is to the right (east) slope, a
# sibling with a TALLER trunk on the left (west) slope, its limbs towards its neighbour held short, so the two crowns
# stand side by side at different heights and never collide
TREES = [dict(key='', pos=(19.0, 8.0), seed=1419, fork=24.0, away=None),          # right: the v12c oak, as it is
         dict(key='2', pos=(-20.0, 11.0), seed=2077, fork=33.0, away=(1.0, 0.0))]  # left: taller trunk
TREE = TREES[0]['pos']
SEAT = (-23.5, 4.5)                # v12e: Bilbo sits here, in the shade of the left oak (screenshots/bilbo.png)
BILBO_YAW = -40.0                  # he faces down the slope to the south-west (a three-quarter view)
SHELF_R = 3.0                      # round each trunk the slope eases (55 %), blending out over 8 units
CHIM = (12.5, 14.0, 9.0)           # the chimney: local (l, back), height above the turf
TUFTS = 6800
TUFTS2 = 4500                      # the second grass part (v12c)
CROWN = {}
LOOP = 24.0                        # the candle flicker's loop (s)
IDLE_T = 600.0                     # v12e: the landmark's idle (every lasting effect, Bilbo's smoke, restarts with it)


# ----------------------------------------------------------------------------------------------- frames
def frame(hd):
    a = math.radians(hd['deg'])
    d = (math.cos(a), math.sin(a))
    return d, (-d[1], d[0])


def to_local(hd, x, y):
    d, t = frame(hd)
    px, py = x - hd['x'], y - hd['y']
    return px * t[0] + py * t[1], -(px * d[0] + py * d[1])        # (l, back): back > 0 = into the hill


def to_world(hd, l, back):
    d, t = frame(hd)
    return hd['x'] + l * t[0] - back * d[0], hd['y'] + l * t[1] - back * d[1]


def M_of(hd):
    return T(hd['x'], hd['y'], hd['z'], rz=hd['deg'] + 90)


class Local:
    """A builder proxy: everything added through it is placed by the matrix M."""
    def __init__(self, b, M):
        self.b, self.M = b, M

    def add(self, verts, faces, mat, smooth=False, M=None):
        self.b.add(verts, faces, mat, smooth=smooth, M=self.M @ M if M is not None else self.M)

    def __getattr__(self, k):
        return getattr(self.b, k)


# ----------------------------------------------------------------------------------------------- the land
def river_y(x):
    """The river's line (smoothed zigzag along the southern hex edges of the row of tiles through the capital)."""
    return -30.0 - 5.0 * math.cos(2 * math.pi * x / (2 * HEX))


def shore_y(x):
    return river_y(x) + RIVER_MARGIN


def d_out(x, y):
    """Distance (about, in units) inside the hill's outline, an ellipse (the shore cuts its south)."""
    dy = (y - HILL[1]) / (FOOT_N if y > HILL[1] else FOOT_S)
    return (1.0 - math.hypot(x / FOOT_X, dy)) * FOOT_N


def d_shore(x, y):
    return y - shore_y(x)


def bell(x, y):
    dx = (x - HILL[0]) / SX
    dy = (y - HILL[1]) / (SYN if y > HILL[1] else SYS)
    q = dx * dx + dy * dy
    return HH * (0.7 * math.exp(-q ** PB) + 0.3 * math.exp(-q))     # a broad top, and a Gaussian skirt


def bell_land(x, y):
    """The bell, a little uneven, fading into the neighbouring tiles and down to the shore."""
    f = smooth(d_out(x, y) / 10.0) * smooth(d_shore(x, y) / 9.0)
    z = bell(x, y) + 0.7 * fbm(x * 0.07, y * 0.07, 3, 71) + 0.15 * fbm(x * 0.45, y * 0.45, 2, 72)
    return G0 + max(0.0, z) * f


def raw_h(x, y):
    """The hill without the cut of Bag End's front: the bell, held down to WALL_H at the front and climbing from
    there in a steep bank of turf (room above the house, and the front stays a hobbit-hole's height)."""
    z = bell_land(x, y)
    r_ = math.hypot(x - SEAT[0], y - SEAT[1])
    if r_ < 10.0:                      # Bilbo's seat: a grassy nook where the slope eases under him
        z = z + (bell_land(*SEAT) - z) * 0.82 * smooth((10.0 - r_) / 6.5)
    for t_ in TREES:                   # a level root shelf round each oak (a knoll on the slope: the root plate)
        r_ = math.hypot(x - t_['pos'][0], y - t_['pos'][1])
        if r_ < SHELF_R + 10.0:
            z = z + (bell_land(*t_['pos']) - z) * 0.5 * smooth((SHELF_R + 10.0 - r_) / 10.0)
    hd = BAG
    l, back = to_local(hd, x, y)
    lw = abs(l) - hd['W']
    if lw < 7.0:
        zc = hd['z'] + WALL_H + BANK * max(0.0, back - wall_y(l) - 1.0)
        if zc < z:
            z = z + (zc - z) * smooth((7.0 - lw) / 7.0)
    return z


def wall_y(l):
    return BAG['c'] * l * l


def height(x, y):
    z = raw_h(x, y)
    hd = BAG
    l, back = to_local(hd, x, y)
    # the garden: level before the front, cut 1 unit BEHIND the wall's face so the step from the garden to the hill
    # top is hidden behind the wall (the wall's top samples the hill further back); beyond the wall's ends the cut
    # softens into the banks (no wall hides a step there)
    lw = abs(l) - hd['W']
    tw = 0.05 + 1.3 * max(0.0, lw)
    if back < wall_y(l) + 1.0 + tw and lw < 8.0:
        w = smooth((wall_y(l) + 1.0 + tw - back) / (2 * tw)) * smooth((7.0 - lw) / 7.0)
        if z > hd['z']:
            w *= 1.0 - 0.25 * smooth(lw / 4.0)
        z = z + (hd['z'] - z) * w
    e = min(d_out(x, y), d_shore(x, y))
    return FLOOR + (z - FLOOR) * smooth((e + 0.3) / 2.0)     # under the game's ground at the outline


def ground(x, y):
    return max(height(x, y), 0.0)


def lground(l, y):
    """The land's height at a local point (l, y) of Bag End's frame (y < 0 = in front), relative to its garden."""
    return ground(*to_world(BAG, l, y)) - BAG['z']


def ground_mat(x, y, z, s):
    if math.hypot(x - SEAT[0], y - SEAT[1]) < 12.0:          # Bilbo's nook stays green
        return 'grass'
    return 'earth' if s > 2.6 else 'grass'


BAG['z'] = G0 + 0.05


def check_shore(b, what):
    """Nothing of the model may stand above the ground south of the shore line (it would hide the river)."""
    bad = [v for v in b.verts if v[2] > 0.1 and v[1] < shore_y(v[0]) - 0.3]
    if bad:
        raise SystemExit('Bag End %s: %d vertices over the river (e.g. %s)' % (what, len(bad), bad[0]))


# ----------------------------------------------------------------------------------------------- sprites and cards
_SPRITES = {}


def _sprite(name, make):
    if name not in _SPRITES:
        _SPRITES[name] = make()
    return _SPRITES[name]


def card(b, mat, c, facing, w, hgt, up=(0.0, 0.0, 1.0), roll=0.0):
    """A cut-out card (bake.py SPRITES) centred on c, its face towards `facing` (single-sided: the game's camera never
    turns), w x hgt, the sprite's top towards `up`, turned by roll degrees in its plane."""
    f = Vector(facing).normalized()
    U = Vector(up)
    ey = (U - f * f.dot(U)).normalized()
    ex = ey.cross(f)
    r = math.radians(roll)
    ex, ey = ex * math.cos(r) + ey * math.sin(r), -ex * math.sin(r) + ey * math.cos(r)
    ex, ey = ex * (w / 2), ey * (hgt / 2)
    C = Vector(c)
    v = [tuple(C - ex - ey), tuple(C + ex - ey), tuple(C + ex + ey), tuple(C - ex + ey)]
    b.add(v, [(0, 1, 2, 3)], mat)
    if not hasattr(b, 'sprite_uv'):
        b.sprite_uv = {}
    b.sprite_uv[len(b.faces) - 1] = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]


CARD_N = {}                        # card vertex (rounded) -> its normal, set where the card is made


def _nkey(p):
    return (round(p[0], 2), round(p[1], 2), round(p[2], 2))


def normals(p, mat):
    """Custom normals (bake.py): each grass tuft lit like the hill's surface under it, each leaf card like the outside
    of its leaf mass (set when the card is made, CARD_N); otherwise leaves lit as one crown."""
    if mat.startswith('grassS') or mat.startswith('grassT') or mat.startswith('leafS'):
        n = CARD_N.get(_nkey(p))
        if n is not None:
            return n
    if mat.startswith('grassS') or mat.startswith('grassT'):
        return (0.0, 0.0, 1.0)
    if mat.startswith('leafS') and CROWN:
        (cx, cy, cz), (rx, ry, rz) = CROWN['c'], CROWN['r']
        n = Vector(((p[0] - cx) / rx, (p[1] - cy) / ry, (p[2] - cz) / rz + 0.35))
        return tuple(n.normalized()) if n.length > 1e-6 else (0.0, 0.0, 1.0)
    return None


def card_n(b, mat, c, facing, w, hgt, n, roll=0.0):
    """card() whose four corners get the normal n (CARD_N)."""
    k0 = len(b.verts)
    card(b, mat, c, facing, w, hgt, roll=roll)
    nn = tuple(Vector(n).normalized())
    for v in b.verts[k0:]:
        CARD_N[_nkey(v)] = nn


# ----------------------------------------------------------------------------------------------- materials
# v13 (the hybrid, 2026-12-07): the hill's turf is a photographic texture from ComfyUI's Qwen-Image
# (textures/turf_qwen_s3.png, its prompt in textures/PROMPTS.txt), made seamless, graded to the v12c green and
# painted over the hill from above; everything else stays hand-built
TURF_PNG = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'textures', 'turf_qwen_s3.png')
TURF_PERIOD = 18.0                 # units per repeat of the 1024 px photo
TURF_MEAN = (0.31, 0.55, 0.15)     # sRGB mean it is graded to (the v12c grass, a touch warmer)
TURF_DETAIL = 1.0                  # its variation about the mean (1 = as photographed)
_TURF = {}


def turf_maps():
    """(height HxW float 0..1, albedo HxWx3 uint8 sRGB): the Qwen turf, seamless, graded."""
    if 'maps' in _TURF:
        return _TURF['maps']
    from PIL import Image
    im = np.asarray(Image.open(TURF_PNG).convert('RGB'), dtype=np.float32) / 255.0
    n = min(im.shape[:2])
    im = im[:n, :n]
    # seamless: cross-fade with a copy rolled by half a tile, each weighted by its distance from its own seams
    t = (np.arange(n) + 0.5) / n
    ea = np.minimum(t, 1.0 - t)
    eb = np.abs(t - 0.5)
    wa = np.minimum.outer(ea, ea) ** 2
    wb = np.minimum.outer(eb, eb) ** 2
    w = (wa / (wa + wb + 1e-9))[..., None]
    im = im * w + np.roll(im, (n // 2, n // 2), (0, 1)) * (1.0 - w)
    # grade: the photo moved as it is to the v12c green (an additive shift keeps its own blades, clover and dry tips)
    lum = im @ np.asarray((0.3, 0.6, 0.1), np.float32)
    alb = np.asarray(TURF_MEAN, np.float32) + TURF_DETAIL * (im - im.reshape(-1, 3).mean(0))
    alb = np.rint(np.clip(alb, 0.0, 1.0) * 255).astype(np.uint8)
    # height: the luminance with its broad shading taken out (blades and clover up, the gaps down)
    f = np.fft.fftfreq(n)
    g = np.exp(-(np.add.outer(f ** 2, f ** 2)) * (2 * math.pi * 24.0) ** 2 / 2.0)
    hp = lum - np.real(np.fft.ifft2(np.fft.fft2(lum) * g))
    hh = np.clip(0.5 + hp / (4.0 * hp.std()), 0.0, 1.0).astype(np.float32)
    _TURF['maps'] = (hh, alb)
    return _TURF['maps']


def land_palette():
    # v12c (the user: "more saturated green"): a lush summer green
    material('grass', h('4a8e24'), h('3f7d1f'), zramp=[(FLOOR, h('3f7d1e')), (8.0, h('478a22')), (24.0, h('4f9626')),
                                                       (50.0, h('57a02a'))],
             slope_color=h('3d761d'), slope_start=0.8)
    blib.PALETTE['grass'].update(scale=0.35, cavity=0.45,
                                 speckle=[(3.5, 0.05, h('eeeee4')), (2.6, 0.04, h('e8c62a')), (1.6, 0.22, h('2c6514')),
                                          (2.2, 0.16, h('6cb236')), (3.0, 0.02, h('c8467a'))])
    hh, alb = turf_maps()
    blib.PALETTE['grass'].update(heightimg=dict(key='turf', height=hh, albedo=alb, map='top', period=TURF_PERIOD,
                                                bump=0.05, cavity=0.3, mix=0.8))
    material('earth', h('6d5e45'), h('5a4d39'))
    blib.PALETTE['earth'].update(scale=0.6, cracks=0.8, cavity=0.4, speckle=[(2.5, 0.2, h('5f7a3a'))])
    material('stone', h('948670'), h('7f735f'))                       # mortared field stone, warm
    blib.PALETTE['stone'].update(scale=1.1, cracks=3.4, cavity=0.85, strata=3.0, strata_amp=0.16,
                                 moss=(h('6a7a45'), 2.0), speckle=[(4.0, 0.12, h('a89a80')), (5.0, 0.08, h('6e6556'))])
    material('dstone', h('a0978a'), h('8a8275'))                      # dressed stones: the arches, the doorstep
    blib.PALETTE['dstone'].update(scale=0.9, cracks=1.6, cavity=0.6, moss=(h('6b7848'), 2.5))
    material('brick', h('8a5642'), h('7a4a38'))
    blib.PALETTE['brick'].update(scale=0.5, strata=6.0, strata_amp=0.16, cracks=1.4, cavity=0.6)
    material('timber', h('5c4835'), h('4c3c2d'))
    blib.PALETTE['timber'].update(scale=1.6, vcracks=(0.6, 0.35), cavity=0.55)


# v12c: the new painters (sprites.meadow_tuft / oak_spray: fewer, larger, light-modelled blades and leaves). Each
# grass part has six kinds in the same ROLES (the placement picks a role): meadow, flowers A, dry, lush, sunlit,
# flowers B.
GRASS_SPRITES = {
    'grassS': [lambda: sprites.meadow_tuft(21, kind='meadow'), lambda: sprites.meadow_tuft(22, kind='daisies'),
               lambda: sprites.meadow_tuft(23, kind='dry'), lambda: sprites.meadow_tuft(24, kind='lush'),
               lambda: sprites.meadow_tuft(25, kind='sunlit'), lambda: sprites.meadow_tuft(26, kind='buttercups')],
    'grassT': [lambda: sprites.meadow_tuft(31, kind='meadow', light=0.04), lambda: sprites.meadow_tuft(32, kind='clover'),
               lambda: sprites.meadow_tuft(33, kind='seeds'), lambda: sprites.meadow_tuft(34, kind='lush'),
               lambda: sprites.meadow_tuft(35, kind='sunlit'), lambda: sprites.meadow_tuft(36, kind='seeds', light=0.06)]}
_TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'textures')
_OAK = lambda s: os.path.join(_TEX_DIR, 'oak_qwen_s%d.png' % s)
# v13 (the hybrid): six oak sprigs, from the crown's shade to its sun, cut out of three PHOTOGRAPHS made with
# ComfyUI's Qwen-Image (textures/PROMPTS.txt); v12c painted them (sprites.oak_spray)
LEAF_SPRITES = [
    ('leafS0', lambda: sprites.photo_spray(_OAK(5), light=-0.46, sat=0.2)),
    ('leafS1', lambda: sprites.photo_spray(_OAK(9), light=-0.40, sat=0.2)),
    ('leafS2', lambda: sprites.photo_spray(_OAK(14), light=-0.33, sat=0.2)),
    ('leafS3', lambda: sprites.photo_spray(_OAK(5), light=-0.27, sat=0.2)),
    ('leafS4', lambda: sprites.photo_spray(_OAK(9), light=-0.20, sat=0.15)),
    ('leafS5', lambda: sprites.photo_spray(_OAK(14), light=-0.13, sat=0.15))]


def grass_palette(prefix='grassS'):
    land_palette()
    for i, img in enumerate(GRASS_SPRITES[prefix]):
        name = '%s%d' % (prefix, i)
        material(name, h('3f7d1f'), ao=False, spec=0.14, refl=5)
        blib.PALETTE[name].update(sprite=_sprite(name, img))


def bark_palette():
    land_palette()
    material('bark', h('5a4e40'), h('463c31'))                        # oak: grey-brown, deeply fissured
    blib.PALETTE['bark'].update(scale=1.1, vcracks=(0.9, 0.5), cavity=0.75, moss=(h('5e6b3c'), 1.6))


def leaf_palette():
    land_palette()
    for name, img in LEAF_SPRITES:
        material(name, h('3a7a1c'), ao=False, spec=0.28, refl=10)       # a little waxy sheen
        blib.PALETTE[name].update(sprite=_sprite(name, img))


def life_palette():
    land_palette()
    material('door_green', h('2f5a33'), h('2a5230'), spec=0.45, refl=40)
    blib.PALETTE['door_green'].update(scale=2.0, vcracks=(0.5, 0.15), cavity=0.5)
    material('brass', h('c8a34e'), spec=0.9, refl=170, ao=False)
    blib.PALETTE['brass'].update(solid=True)
    material('paint', h('d8d3c4'), h('cbc6b8'))                       # weathered white
    blib.PALETTE['paint'].update(scale=1.2, vcracks=(0.5, 0.1), cavity=0.45)
    material('gatewood', h('4f6a3c'), h('465f36'))                    # the gate: faded green paint
    blib.PALETTE['gatewood'].update(scale=1.4, vcracks=(0.6, 0.25), cavity=0.5)
    material('litwin', h('c98d47'), ao=False)
    blib.PALETTE['litwin'].update(solid=True)
    material('iron', h('2c2a28'), spec=0.5, refl=40)
    blib.PALETTE['iron'].update(solid=True)
    for name, c in (('flowR', 'b4503f'), ('flowY', 'd2b04a'), ('flowP', '8f70a0'), ('flowW', 'e2ddd0')):
        material(name, h('557532'), h('4b6a2d'))              # a green clump, dotted with blossoms
        blib.PALETTE[name].update(scale=5.0, cavity=0.7, speckle=[(9.0, 0.34, h(c)), (6.0, 0.12, h(c))])
    material('stalk', h('5d7434'), h('4f6630'))
    blib.PALETTE['stalk'].update(scale=3.0, cavity=0.5)
    material('petal', h('d9a92e'), h('c99a28'))
    blib.PALETTE['petal'].update(scale=4.0, cavity=0.4)
    material('seed', h('4a3423'))
    blib.PALETTE['seed'].update(solid=True)
    material('soil', h('4a3b2c'), h('3f3226'))
    blib.PALETTE['soil'].update(scale=2.0, cavity=0.5)


# ----------------------------------------------------------------------------------------------- shared shapes
def wall_top(l):
    """The front's top above the garden: the hill a little behind the face (where the garden's cut climbs back)."""
    x, y = to_world(BAG, l, wall_y(l) + 2.4)
    return max(raw_h(x, y), BAG['z'] + 1.0) - BAG['z'] + 0.15


def win_turn(l):
    """A window lies along the curved front (its tangent at the centre: slope 2 c l), degrees about z."""
    return math.degrees(math.atan(2 * BAG['c'] * l))


def win_light_y(l, r):
    """The plane of a window's light: just before the front at the window's inner edge (the nearest part of the
    wall round it), so the glow is never clipped by the wall or its arch."""
    return BAG['y'] + BAG['c'] * max(0.0, abs(l) - r) ** 2 - 1.2


def disc(b, mat, x, y, z, r, depth, n=24):
    cyl(b, mat, 0, 0, 0, r, depth, n=n, M=T(x, y, z, rx=90))


def arch_stones(L, cz, r_in, thick, n, rng, proud=0.8, y0=0.0):
    """A ring of dressed stones (voussoirs) round an opening on the wall plane (x, z), the keystone on top; each
    stone a little different, standing proud of the wall."""
    for k in range(n):
        a = math.pi / 2 + 2 * math.pi * k / n
        w = 2 * math.pi * (r_in + thick / 2) / n * rng.uniform(0.86, 0.93)
        ln = thick * (1.18 if k == 0 else rng.uniform(0.88, 1.05))
        M = T(r_in * math.cos(a), y0, cz + r_in * math.sin(a), ry=90.0 - math.degrees(a))
        box(L, 'dstone', 0.0, 0.0, 0.0, w, proud * rng.uniform(0.9, 1.1), ln, M=M)


def round_window(b, x, y, z, r, rng):
    """A deep-set round window: dark reveal, the lit glass, a timber ring with a cross of mullions and smaller panes,
    the arch of stones round it (on the wall: built in the main part)."""
    k = r / 1.3
    cyl(b, 'iron', 0, 0, 0, r + 0.05, 0.8, n=32, M=T(x, y + 0.85, z, rx=90))          # the dark reveal
    disc(b, 'litwin', x, y - 0.02, z, r, 0.05, n=32)                                    # (front at y - 0.07)
    ring(b, 'timber', r - 0.02, r + 0.2 * k, 0.0, 0.12 * k, n=32, M=T(x, y - 0.05, z, rx=90))
    for (x0, z0, x1, z1) in ((x - r, z, x + r, z), (x, z - r, x, z + r)):                # the mullions
        bar_xz(b, 'timber', x0, z0, x1, z1, 0.1 * k, y - 0.09, 0.08 * k)
    for e in (-1, 1):
        q = r * 0.5
        hz = math.sqrt(r * r - q * q)
        bar_xz(b, 'timber', x + e * q, z - hz, x + e * q, z + hz, 0.05 * k, y - 0.08, 0.06 * k)
        bar_xz(b, 'timber', x - hz, z + e * q, x + hz, z + e * q, 0.05 * k, y - 0.08, 0.06 * k)
    del rng


def round_door(b, y, zc, r):
    """The round green door: planks, its frame, the brass knob in the exact middle, black hinges."""
    k = r / 2.4
    cyl(b, 'iron', 0, 0, 0, r + 0.1, 0.75, n=48, M=T(0.0, y + 0.85, zc, rx=90))        # the dark reveal
    disc(b, 'door_green', 0.0, y + 0.03, zc, r, 0.16 * k, n=48)
    yf = y + 0.03 - 0.16 * k                                                             # the door's face
    ring(b, 'timber', r, r + 0.24 * k, 0.0, 0.22 * k, n=48, M=T(0, y + 0.03, zc, rx=90))  # its frame
    for i in range(-5, 6):                                                               # the planks' joints
        x = i * r / 5.6
        hz = math.sqrt(max(0.0, r * r - x * x)) * 0.96
        bar_xz(b, 'door_green', x - 0.012 * k, zc - hz, x + 0.012 * k, zc + hz, 0.03 * k, yf + 0.01, 0.03 * k)
    cyl(b, 'brass', 0, 0, 0, 0.3 * k, 0.04 * k, n=16, M=T(0.0, yf + 0.01, zc, rx=90))   # the knob's rose
    cyl(b, 'brass', 0, 0, 0, 0.09 * k, 0.16 * k, n=10, M=T(0.0, yf + 0.01, zc, rx=90))
    blib.sphere(b, 'brass', 0.0, yf - 0.3 * k, zc, 0.19 * k, n=14, rings=8)            # in the exact middle
    for zz in (zc - r * 0.5, zc + r * 0.5):                                             # hinges
        bar_xz(b, 'iron', -r * 0.97, zz, -r * 0.25, zz, 0.12 * k, yf + 0.01, 0.05 * k)
        blib.sphere(b, 'iron', -r * 0.25, yf - 0.06 * k, zz, 0.08 * k, n=6, rings=4)


def sunflower(b, rng, x, y, z, hgt):
    """A tall sunflower: a stalk, broad leaves, the head of petals round a dark seed disc, turned to the south."""
    top = (x + rng.uniform(-0.15, 0.15), y - 0.25, z + hgt)
    tube(b, 'stalk', spline([(x, y, z - 0.1), (x, y - 0.05, z + hgt * 0.5), top], 6), [0.07] * 7, n=5, tip=False)
    for k in range(4):                                       # leaves: drooping blades on both sides
        zz = z + hgt * (0.25 + 0.17 * k)
        s = 1 if k % 2 else -1
        p0 = (x, y, zz)
        p1 = (x + s * 0.45, y - 0.1, zz + 0.12)
        p2 = (x + s * 0.8, y - 0.15, zz - 0.15)
        tube(b, 'stalk', spline([p0, p1, p2], 5), [0.05, 0.15, 0.2, 0.18, 0.12, 0.02], n=5)
    tx, ty, tz = top
    M = T(tx, ty, tz, rx=72)                                 # the head faces south, a little down
    for k in range(14):
        a = 2 * math.pi * k / 14
        box(b, 'petal', 0, 0, -0.03, 0.17, 0.42, 0.06,
            M=M @ T(0.42 * math.cos(a), 0.42 * math.sin(a), 0, rz=math.degrees(a) + 90))
    cyl(b, 'seed', 0, 0, 0, 0.3, 0.12, n=12, M=M)
    cyl(b, 'stalk', 0, 0, 0, 0.32, 0.08, n=12, M=M @ T(0, 0, -0.08))


def path_pts():
    """The stepping stones' line, from the doorstep to the gate in the fence (world)."""
    x0, y0 = to_world(BAG, 0.0, -2.6)
    gx, gy = GATE_X, fence_y(GATE_X)
    return [(p[0], p[1]) for p in spline([(x0, y0, 0.0), (x0 + 1.2, y0 - 2.0, 0.0), (gx - 1.5, gy + 1.6, 0.0),
                                          (gx, gy + 0.3, 0.0)], 30)]


def fence_y(x):
    return shore_y(x) + 1.4


# ----------------------------------------------------------------------------------------------- main static part
def build(b, eye=False):
    """The hill, Bag End's stone front (arches, doorstep), the chimney."""
    b.normal_fn = normals
    b.tiny_px = 0
    b.ao_distance = 5.0
    land_palette()
    blib.SKIRT_MAT[0] = 'earth'
    blib.terrain(b, height, -68.0, 68.0, -31.5, 46.5, 136, 78, ground_mat,
                 keep=lambda x, y: min(d_out(x, y), d_shore(x, y)) > -1.2 and height(x, y) > -0.1, smooth=True,
                 skirt=FLOOR - 1.0)
    rng = random.Random(1937)
    hd = BAG
    L = Local(b, M_of(hd))
    W = hd['W']
    # the curved front of field stone, from under the garden to the turf
    n, nz = 64, 16
    v, f = [], []
    for i in range(n + 1):
        l = -W + 2 * W * i / n
        top = wall_top(l)
        for k in range(nz + 1):
            v.append((l, wall_y(l), -0.6 + (top + 0.6) * k / nz))
    for i in range(n):
        for k in range(nz):
            a = i * (nz + 1) + k
            f.append((a, a + nz + 1, a + nz + 2, a + 1))
    L.add(v, oriented(v, f, (0, -1, 0)), 'stone', smooth=True)
    # the turf lip: a thick rounded edge of sod hanging over the top of the front
    P = [(l, wall_y(l) - 0.5, wall_top(max(-W, min(W, l))) + 0.1) for l in [-W - 0.8 + (2 * W + 1.6) * i / 64
                                                                             for i in range(65)]]
    tube(L, 'grass', P, [1.7] * len(P), n=9, tip=False)
    for e in (-1, 1):                                       # rough stone ends where the front meets the banks
        l = e * W
        for k in range(7):
            blob(L, 'stone', l + e * 0.6, wall_y(l) - 0.4 + 0.7 * k, 0.9 + 2.3 * k, 2.1, n=7, rings=4, squash=0.8,
                 jitter=0.25)
    # the arches: dressed stones round the door and each window, standing proud of the wall
    arch_stones(L, DOOR_ZC, DOOR_R + 0.35, 1.75, 27, rng, proud=1.1, y0=-0.35)
    for (l, zc, r) in WINDOWS:
        Wn = Local(b, M_of(hd) @ T(l, wall_y(l), 0.0, rz=win_turn(l)))
        arch_stones(Wn, zc, r + 0.3, 1.15 * r / 3.9 + 0.35, 17 if r > 3.5 else 15, rng, proud=0.95, y0=-0.3)
    # the doorstep: two broad steps of dressed stone
    slab_xz(L, 'dstone', [(-5.5, -0.9), (5.5, -0.9), (5.5, 0.4), (-5.5, 0.4)], 0.3, 2.6)
    slab_xz(L, 'dstone', [(-4.2, 0.35), (4.2, 0.35), (4.2, 0.75), (-4.2, 0.75)], 0.3, 1.5)
    # the chimney on the hill: a tall brick stack and its pot
    cl, cb, ch = CHIM
    x, y = to_world(hd, cl, cb)
    z = raw_h(x, y)
    lathe(b, 'brick', [(2.1, -2.5), (2.1, ch * 0.6), (1.7, ch), (2.1, ch + 0.06), (2.1, ch + 0.9),
                       (1.5, ch + 0.9), (0.0, ch + 0.9)], 14, x, y, z, smooth=False)
    cyl(b, 'brick', x, y, z + ch + 0.9, 0.8, 1.3, n=12)
    check_shore(b, 'main')


# ----------------------------------------------------------------------------------------------- front (extra static)
def build_front(b):
    """The door, the windows, the garden before the front."""
    b.normal_fn = normals
    b.tiny_px = TINY_PX
    b.ao_distance = 3.0
    life_palette()
    rng = random.Random(1954)
    hd = BAG
    L = Local(b, M_of(hd))
    round_door(L, -0.1, DOOR_ZC, DOOR_R)
    for (l, zc, r) in WINDOWS:
        Wn = Local(b, M_of(hd) @ T(l, wall_y(l) - 0.05, 0.0, rz=win_turn(l)))   # along the wall
        round_window(Wn, 0.0, 0.0, zc, r, rng)
        s = r / 3.0
        box(Wn, 'dstone', 0.0, -0.75 * s, zc - r - 1.25 * s, 2.0 * r + 0.8, 1.5 * s, 0.45 * s)          # the sill
    # a window box of flowers under the big left window
    l, zc, r = WINDOWS[0]
    Wn = Local(b, M_of(hd) @ T(l, wall_y(l) - 0.05, 0.0, rz=win_turn(l)))
    box(Wn, 'timber', 0.0, -1.6, zc - r - 2.9, 2 * r, 1.3, 1.1)
    for i in range(6):
        u = -r + 0.35 + (2 * r - 0.7) * i / 5
        blob(Wn, rng.choice(('flowR', 'flowY', 'flowW')), u, -1.65, zc - r - 1.75, 0.75, n=8, rings=4, squash=0.8,
             jitter=0.3)
    # sunflowers by the outer windows
    for (l, yy, hg) in ((-25.6, -1.6, 9.6), (-27.4, -3.6, 8.2), (-24.0, -3.9, 10.4), (25.4, -1.8, 9.0),
                        (27.2, -3.8, 10.2), (18.8, -1.9, 7.8)):
        sunflower(Local(b, M_of(hd) @ T(l, wall_y(l) + yy, lground(l, wall_y(l) + yy), s=1.7)), rng, 0.0, 0.0, 0.0,
                  hg / 1.7)
    # flower beds along the foot of the front
    for l in (-10.2, -8.6, 8.9, -18.7, -20.0, 18.4, -5.8, 6.1, 10.6, -12.0):
        m = rng.choice(('flowR', 'flowY', 'flowP', 'flowW'))
        blob(L, m, l, wall_y(l) - 1.4, -0.15, rng.uniform(1.2, 1.6), n=8, rings=4, squash=0.6, jitter=0.3)
    # stepping stones from the door to the gate
    path = path_pts()
    for i in range(0, len(path), 2):
        x, y = path[i]
        r = 1.2 + 0.15 * math.sin(i * 1.7)
        lathe(b, 'dstone', [(0.0, 0.0), (r, 0.0), (r * 0.92, 0.16), (0.0, 0.2)], 10, x, y, ground(x, y) - 0.08,
              smooth=False)
    check_shore(b, 'front')


# ----------------------------------------------------------------------------------------------- grass (extra static)
SUN = Vector((0.35, -0.55, 0.76)).normalized()


def land_normal(x, y, d=0.8):
    gx = (ground(x + d, y) - ground(x - d, y)) / (2 * d)
    gy = (ground(x, y + d) - ground(x, y - d)) / (2 * d)
    return Vector((-gx, -gy, 1.0)).normalized()


def build_grass(b, prefix='grassS', seed=1954, n=None):
    b.normal_fn = normals
    b.tiny_px = 0
    b.ao_distance = 3.0
    b.sprite_v = 0.75                  # cards only: the sprite strip may take most of the texture (6 kinds)
    grass_palette(prefix)
    made = grass_tufts(b, random.Random(seed), n or TUFTS, prefix)
    print('  Bag End: %d grass tufts (%s)' % (made, prefix))
    check_shore(b, 'grass')


def build_grass2(b):
    build_grass(b, 'grassT', 2954, TUFTS2)


def grass_tufts(b, rng, n, prefix='grassS'):
    """Tufts of meadow grass (v12b: smaller, twice as many, six kinds): one cut-out card each (painted blades,
    sprites.grass_tuft), facing the game's camera and leaning back a little, LIT LIKE THE HILL'S SURFACE under it (its
    normal), so the bell's shape reads through the grass; lush and dark in the hollows and low down, sunlit and dry on
    the slopes facing the sun, flowers here and there in drifts. None on the path, in the flower beds, by the tree's
    trunk or the chimney, nor where the hill meets the tiles around (the game's own grass takes over there)."""
    hd = BAG
    path = path_pts()
    cx, cy = to_world(hd, CHIM[0], CHIM[1])
    made = tries = 0
    while made < n and tries < n * 60:
        tries += 1
        x, y = rng.uniform(-66.0, 66.0), rng.uniform(-30.0, 45.0)
        e = min(d_out(x, y), d_shore(x, y))
        if e < 2.5:
            continue
        l, back = to_local(hd, x, y)
        if abs(l) < hd['W'] + 1.0 and -3.0 < back - wall_y(l) < 2.6:
            continue                                               # the flower beds and the wall's foot
        if seg_dist(x, y, path) < 1.6 or math.hypot(x - cx, y - cy) < 3.4 or \
                any(math.hypot(x - t_['pos'][0], y - t_['pos'][1]) < 3.8 for t_ in TREES) or \
                _in_bilbo(x, y):
            continue
        if math.hypot(x - GATE_X, y - fence_y(GATE_X)) < 2.5:
            continue
        hill = smooth((raw_h(x, y) - G0 - 0.6) / 4.0) * smooth((e - 2.5) / 6.0)
        if rng.random() > 0.25 + 0.75 * hill:
            continue
        z = ground(x, y) - 0.1
        nrm = land_normal(x, y)
        sun = nrm.dot(SUN)
        s = rng.uniform(0.75, 1.25) * (1.0 + 0.2 * hill)
        w, hgt = 2.4 * s, 2.0 * s
        drift = fbm(x * 0.09, y * 0.09, 2, 91)                     # flowers in drifts, dry patches in others
        r = rng.random()
        if drift > 0.18 and r < 0.45:
            role = rng.choice((1, 5))                              # flowers, in drifts
        elif sun > 0.86 and r < 0.4:
            role = rng.choice((4, 2))                              # sunlit, dry
        elif sun < 0.72 or z < 3.0:
            role = 3 if r < 0.6 else 0                             # lush in the shade and low down
        else:
            role = (0, 0, 3, 4, 2)[int(r * 5)]
        m = '%s%d' % (prefix, role)
        a = math.radians(-90 + rng.uniform(-22, 22))
        f = (math.cos(a), math.sin(a), 0.34)                       # leaning back: seen from above too
        card_n(b, m, (x, y, z + hgt / 2), f, w, hgt, tuple(nrm * 0.85 + Vector((0, 0, 0.15))), roll=rng.uniform(-6, 6))
        made += 1
    return made


# ----------------------------------------------------------------------------------------------- the oak (extra statics)
CAM = Vector((0.0, -0.62, 0.78))                    # towards the game's camera
FORK_H = 24.0                      # v12b (user: "a visible trunk ... the tree should be taller"): 12 -> 24
TW = 3.3                           # the trunk's girth


class _Null:
    """A builder that keeps nothing: the oak is built twice with the same random draws (wood, then leaves) and each
    pass keeps only its own half."""
    verts, faces = [], []

    def add(self, *a, **k):
        pass


def _oak_of(tree, wb, lb, tb):
    x, y = tree['pos']
    oak(wb, lb, tb, random.Random(tree['seed']), x, y, raw_h(x, y), fork_h=tree['fork'], away=tree['away'])


def build_wood(b, tree=None):
    b.normal_fn = normals
    b.tiny_px = 0
    b.ao_distance = 6.0
    bark_palette()
    # fissured bark at no vertex cost (Treebeard's relief bake)
    b.relief = dict(mats=['bark'], levels=2, scale=0.9, stretch=4.0, strength=0.45, emboss=0.9)
    _oak_of(tree or TREES[0], b, _Null(), _Null())
    check_shore(b, 'wood')


def build_twigs(b, tree=None):
    """v12c: the oak's FINE TWIGS (a fifth order, its own model: thin tubes double their vertices in the bake), seen
    through the gaps between the leaf masses."""
    b.normal_fn = normals
    b.tiny_px = 0
    b.ao_distance = 3.0
    bark_palette()
    _oak_of(tree or TREES[0], _Null(), _Null(), b)
    check_shore(b, 'twigs')


def build_crown(b, tree=None):
    b.normal_fn = normals
    b.tiny_px = 0
    b.ao_distance = 4.0
    b.sprite_v = 0.75
    leaf_palette()
    _oak_of(tree or TREES[0], _Null(), b, _Null())
    check_shore(b, 'crown')


def oak(wb, lb, tb, rng, x, y, z, fork_h=None, away=None):
    """The oak over Bag End (wood into wb, leaves into lb): a massive trunk of twisted strands flaring into buttress
    roots that grip the hilltop, rising bare to FORK_H, seven great limbs climbing and spreading (shorter and steeper
    towards the camera, so the crown does not hide the trunk), three more orders of gnarled branches; the foliage in
    LUMPY MASSES round the outer branches (each mass a cloud of small cut-out cards lit like its own outside: sunlit
    tops, shaded undersides, dark gaps between the masses), nothing hanging below the limbs."""
    fork_h = fork_h or FORK_H
    # on a slope: the trunk's foot starts under the lowest ground round it, so no buttress floats downhill
    z0 = min(raw_h(x + 5.0 * math.cos(a_), y + 5.0 * math.sin(a_)) for a_ in [k_ * math.pi / 4 for k_ in range(8)])
    z0 = min(z0, z)
    axis = spline([(x, y, z0 - 1.0), (x + 0.5, y - 0.3, z + 0.3 * fork_h), (x - 0.45, y + 0.3, z + 0.62 * fork_h),
                   (x + 0.3, y + 0.2, z + fork_h)], 18)
    n_ax = len(axis)
    tube(wb, 'bark', axis, [(0.62 - 0.2 * i / (n_ax - 1)) * TW for i in range(n_ax)], n=14, tip=False)
    strand_tops = []
    for i in range(7):                                                      # the bark's strands, a slow twist
        th0 = 2 * math.pi * i / 7 + rng.uniform(-0.15, 0.15)
        pts, rad = [], []
        for j, p in enumerate(axis):
            t = j / (n_ax - 1)
            th = th0 + 1.1 * t
            ro = (0.5 * (1 - 0.25 * t) + 0.6 * max(0.0, 1 - t / 0.14) ** 2) * TW   # flaring into buttresses
            sx_, sy_ = p[0] + math.cos(th) * ro, p[1] + math.sin(th) * ro
            sz_ = p[2] - 0.4 * max(0.0, 1 - t / 0.1)
            if t < 0.2:                                                     # the buttresses follow the slope down
                sz_ = sz_ + (raw_h(sx_, sy_) - 0.5 - sz_) * (1.0 - smooth(t / 0.2)) if p[2] > raw_h(sx_, sy_) - 0.5 \
                    else sz_
            pts.append((sx_, sy_, sz_))
            rad.append((0.25 * (1 - 0.2 * t) + 0.12 * max(0.0, 1 - t / 0.14)) * TW)
        tube(wb, 'bark', pts, rad, n=7, tip=False)
        strand_tops.append(Vector(pts[-1]))
    for k in range(8):                                                      # roots over the turf, down the slope
        a = 2 * math.pi * k / 8 + rng.uniform(-0.2, 0.2)
        pts = []
        for i in range(7):
            t = i / 6
            rr = (0.75 + 1.3 * t) * TW
            px_, py_ = x + math.cos(a + 0.2 * t) * rr, y + math.sin(a + 0.2 * t) * rr
            pts.append((px_, py_, raw_h(px_, py_) + 0.12 * (1 - t) ** 2 * TW - 0.6 * t))    # sinking into the turf
        P = spline(pts, 12)
        tube(wb, 'bark', P, [(0.32 * (1 - 0.7 * i / (len(P) - 1)) ** 1.3 + 0.04) * TW for i in range(len(P))], n=6,
             tip=False)                                                     # blunt ends, sunk in the turf
    CROWN.update(c=(x, y + 3.0, z + fork_h + 11.0), r=(22.0, 18.0, 13.0))
    masses = []
    SIDES = (9, 6, 5, 4)
    NSEC = (12, 8, 5, 3)
    KIDS = (4, 3, 3, 0)

    def branch(p0, d0, L, r0, depth):
        d = Vector(d0).normalized()
        ctrl = [Vector(p0)]
        p = Vector(p0)
        for i in range(4):
            if depth == 0:
                bend = Vector((0, 0, -0.1 - 0.05 * i))                    # climb, then reach out
            elif depth == 1:
                bend = Vector((0, 0, -0.03))
            else:
                bend = Vector((0, 0, -0.05))
            jit = Vector((rng.gauss(0, 0.22), rng.gauss(0, 0.22), rng.gauss(0, 0.12)))     # gnarled
            d = (d + bend + jit).normalized()
            p = p + d * (L / 4)
            ctrl.append(p.copy())
        path = [Vector(q) for q in spline([tuple(c) for c in ctrl], NSEC[depth] * 2)]
        step = max(1, len(path) // NSEC[depth])
        path = path[::step] + ([path[-1]] if (len(path) - 1) % step else [])
        nn = len(path)
        radii = [max(0.06, r0 * (1.0 - 0.5 * i / (nn - 1))) for i in range(nn)]
        tube(wb, 'bark', [tuple(q) for q in path], radii, n=SIDES[depth], tip=depth >= 3)
        if depth == 2:
            masses.append((path[-1], rng.uniform(3.6, 5.2), 26))           # a mass at each branch's end
        elif depth == 3:
            masses.append((path[-1], rng.uniform(2.2, 3.2), 11))           # a small one at each twig
            for kk in range(3):                                             # fine twigs (their own model, tb)
                i = min(nn - 1, 1 + kk)
                q = path[i]
                dd = (path[-1] - path[0]).normalized()
                dd = (dd + Vector((rng.gauss(0, 0.6), rng.gauss(0, 0.6), rng.gauss(0.25, 0.4)))).normalized()
                ft = [q, q + dd * L * 0.28, q + dd * L * 0.5 + Vector((0, 0, L * 0.06))]
                tube(tb, 'bark', [tuple(v_) for v_ in ft], [radii[i] * 0.55, radii[i] * 0.35, 0.05], n=3, tip=True)
        if KIDS[depth] == 0:
            return
        nk = KIDS[depth] + (1 if depth == 2 and rng.random() < 0.3 else 0)
        for c in range(nk):
            t = 0.3 + 0.7 * (c + 1) / nk + rng.uniform(-0.08, 0.05)
            i = min(nn - 1, max(1, int(t * (nn - 1))))
            q = path[i]
            tang = (path[min(nn - 1, i + 1)] - path[i - 1]).normalized()
            side = -1 if c % 2 else 1
            yaw = math.radians(side * rng.uniform(30, 62))
            ca, sa = math.cos(yaw), math.sin(yaw)
            nd = Vector((tang.x * ca - tang.y * sa, tang.x * sa + tang.y * ca, tang.z))
            nd.z += (0.25 if depth == 0 else 0.14) + rng.uniform(-0.12, 0.12)
            Ls = L * rng.uniform(0.55, 0.66)
            branch(q, nd, Ls, radii[i] * 0.7, depth + 1)
    for i in range(7):                                                      # the seven limbs
        top = strand_tops[i]
        yd = -90.0 + 360.0 * i / 7 + rng.uniform(-12, 12)
        south = max(0.0, -math.sin(math.radians(yd)))                       # 1 = straight at the camera
        pitch = math.radians(rng.uniform(40, 56) + 16 * south)
        d = Vector((math.cos(math.radians(yd)) * math.cos(pitch), math.sin(math.radians(yd)) * math.cos(pitch),
                    math.sin(pitch)))
        Ln = rng.uniform(16.0, 19.0) * (1.0 - 0.3 * south)
        if away is not None:                                                # held back towards the neighbour
            toward = max(0.0, math.cos(math.radians(yd)) * away[0] + math.sin(math.radians(yd)) * away[1])
            Ln *= 1.0 - 0.6 * toward
            d = (d + Vector((0, 0, 0.6 * toward))).normalized()
        branch(top, d, Ln, 0.36 * TW * 1.2, 0)
    cx, cy, cz = CROWN['c']
    rx, ry, rz = CROWN['r']
    ncard = 0
    floor_z = z + fork_h + 2.0                                              # no leaves hanging over the trunk
    for (mc, mr, k) in masses:
        mc = mc + Vector((0, 0, mr * 0.35))
        mc.z = max(mc.z, floor_z + mr * 0.6)
        out = Vector(((mc.x - cx) / rx, (mc.y - cy) / ry, (mc.z - cz) / rz))
        for _ in range(k):
            # cards over the mass's outside, more on its top and outer side; a few inside (shade)
            v = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)))
            if v.length < 1e-6:
                continue
            v.normalize()
            if v.dot(out.normalized() if out.length > 1e-6 else v) < -0.3 and rng.random() < 0.6:
                v = -v
            if v.z < -0.5:
                v.z = -v.z * 0.5
            depth_ = rng.uniform(0.55, 1.0)
            p = mc + Vector((v.x * mr, v.y * mr, v.z * mr * 0.75)) * depth_
            nrm = (v * 0.7 + out * 0.35 + Vector((0, 0, 0.25))).normalized()
            lit = nrm.dot(SUN)
            shade = depth_ < 0.7 or v.z < -0.2
            m = LEAF_SPRITES[0 if shade and lit < 0.5 else (1 if shade else
                             (2 if lit < 0.45 else (3 if lit < 0.65 else (4 if lit < 0.82 else 5))))][0]
            yaw = math.radians(rng.uniform(-40, 40))
            f = Vector((CAM.x * math.cos(yaw) - CAM.y * math.sin(yaw), CAM.x * math.sin(yaw) + CAM.y * math.cos(yaw),
                        CAM.z))
            sz = rng.uniform(2.9, 4.3) * (mr / 4.4) ** 0.5
            card_n(lb, m, tuple(p), tuple(f), sz, sz, tuple(nrm), roll=rng.uniform(-35, 35))
            ncard += 1
    print('  the oak: %d leaf cards in %d masses' % (ncard, len(masses)))


# ----------------------------------------------------------------------------------------------- skinned part
def build_eye(b):
    """The fence along the shore with its gate, the bench under the right window (all on the still bone)."""
    b.normal_fn = normals
    b.tiny_px = TINY_PX
    life_palette()
    fence(b)
    l, zc, r = WINDOWS[1]
    Bn = Local(b, M_of(BAG) @ T(l, wall_y(l) - 2.0, 0.0, rz=win_turn(l)))
    for sx in (-2.4, 2.4):                                                 # the bench: legs, seat, back
        box(Bn, 'timber', sx, 0.0, -0.1, 0.35, 1.1, 1.6)
    box(Bn, 'timber', 0.0, 0.0, 1.5, 5.6, 1.4, 0.28)
    box(Bn, 'timber', 0.0, 0.75, 1.75, 5.6, 0.2, 1.4)
    check_shore(b, 'eye')


def fence(b):
    """A low fence of split rails along the shore, from bank to bank, the gate (faded green) where the stepping
    stones end, a small sign on it."""
    xs = [-25.0 + 50.0 * i / 40 for i in range(41)]
    posts = []
    for x in xs:
        if abs(x - GATE_X) < 1.9:
            continue
        posts.append((x, fence_y(x)))
    for i, (x, y) in enumerate(posts):
        z = ground(x, y)
        box(b, 'timber', x, y, z - 0.3, 0.32, 0.32, 2.0 + (0.25 if i % 4 == 0 else 0.0))
    for (a, c) in zip(posts, posts[1:]):
        if c[0] - a[0] > 2.0:
            continue                                                       # the gate's gap
        for hz in (0.65, 1.45):
            mx, my = (a[0] + c[0]) / 2, (a[1] + c[1]) / 2
            ang = math.degrees(math.atan2(c[1] - a[1], c[0] - a[0]))
            z = (ground(*a) + ground(*c)) / 2
            box(b, 'timber', mx, my + 0.1, z + hz, math.hypot(c[0] - a[0], c[1] - a[1]) + 0.15, 0.16, 0.2, rz=ang)
    gy = fence_y(GATE_X)
    gz = ground(GATE_X, gy)
    for e in (-1, 1):                                                      # gate posts
        box(b, 'gatewood', GATE_X + e * 1.75, gy, gz - 0.3, 0.42, 0.42, 2.6)
        blib.sphere(b, 'gatewood', GATE_X + e * 1.75, gy, gz + 2.35, 0.26, n=8, rings=5)
    for k in range(7):                                                     # the gate itself, closed
        u = -1.35 + 2.7 * k / 6
        box(b, 'gatewood', GATE_X + u, gy - 0.05, gz + 0.2, 0.26, 0.12, 1.55)
    for hz in (0.5, 1.45):
        box(b, 'gatewood', GATE_X, gy - 0.12, gz + hz, 3.0, 0.1, 0.2)
    slab_xz(b, 'paint', [(GATE_X - 0.8, gz + 0.85), (GATE_X + 0.8, gz + 0.85), (GATE_X + 0.8, gz + 1.25),
                         (GATE_X - 0.8, gz + 1.25)], gy - 0.2, 0.06)                     # "No admittance..."


# ----------------------------------------------------------------------------------------------- rig and effects
def win_world(l, zc):
    x, y = to_world(BAG, l, wall_y(l))
    return x, y, BAG['z'] + zc


def glow_frame():
    """The glow's bone (in front of the door, at the windows' height) and the picture's box (world x, z)."""
    pad = 2.0
    X0 = min(l - r - pad for l, _, r in WINDOWS)
    X1 = max(l + r + pad for l, _, r in WINDOWS)
    Z0 = BAG['z'] + min(zc - r - pad for _, zc, r in WINDOWS)
    Z1 = BAG['z'] + max(zc + r + pad for _, zc, r in WINDOWS)
    return (BAG['x'], BAG['y'] - 1.5, BAG['z'] + 8.5), (X0, X1, Z0, Z1)


def glow_effect(k):
    """The warm light of the four windows (tools/landmarks/glow.py): one picture, one quad per window at its own
    depth along the curved front (FILE units, relative to the bone), each showing its part of the picture."""
    pos, (X0, X1, Z0, Z1) = glow_frame()
    quads, lines = [], []
    for (l, zc, r) in WINDOWS:
        wx, _, wz = win_world(l, zc)
        x0, x1, z0, z1 = wx - r - 2.0, wx + r + 2.0, wz - r - 2.0, wz + r + 2.0
        y = win_light_y(l, r)
        quads.append(((x0 - pos[0]) * k, (x1 - pos[0]) * k, (z0 - pos[2]) * k, (z1 - pos[2]) * k, (y - pos[1]) * k,
                      (x0 - X0) / (X1 - X0), (x1 - X0) / (X1 - X0), (Z1 - z0) / (Z1 - Z0), (Z1 - z1) / (Z1 - Z0)))
        lines.append((wx, wz - 0.01, wx, wz + 0.01, r * 1.3))
    return dict(name='MEC_BagEndGlow', quads=quads,
                tex_args=dict(lines=lines, box=(X0, X1, Z0, Z1), px=1024, color=(255, 170, 84), halo=0.1, core=0.0,
                              sigma=(0.3, 0.7)))


def smoke_spots():
    """The chimney's pot: continuous smoke (bone, position, effect key)."""
    cl, cb, ch = CHIM
    x, y = to_world(BAG, cl, cb)
    return [('smoke0', (x, y, raw_h(x, y) + ch + 2.2 + 1.8), 'CHIMNEY_SMOKE')]


def candle(seed):
    """Brightness 0.3..1 of a candle in a window over the loop: slow breathing, quicker wavering, a fast shimmer and
    a few brief gutterings (frequencies rounded so the loop is seamless)."""
    rng = random.Random(seed)
    waves = [(round(rng.uniform(lo, hi) * LOOP) / LOOP, rng.uniform(0, 2 * math.pi), amp)
             for lo, hi, amp in ((0.25, 0.5, 0.06), (1.2, 2.2, 0.10), (4.0, 6.0, 0.07), (8.0, 11.0, 0.05))]
    dips = [(rng.uniform(0, LOOP), rng.uniform(0.25, 0.4), rng.uniform(0.08, 0.16)) for _ in range(4)]

    def b(t):
        v = 0.74 + sum(a * math.sin(2 * math.pi * f * t + p) for f, p, a in waves)
        for (t0, depth, w) in dips:
            d = min(abs(t - t0), LOOP - abs(t - t0))
            v -= depth * math.exp(-(d / w) ** 2)
        return min(1.0, max(0.3, v))
    return b


def flick_pos():
    return glow_frame()[0]


def flicker_cards(k):
    """[(half size, fn, yaw_fn)]: two warm glow layers before each window's panes (puffs.write). The width of a
    card is its light (additive): yaw = acos(brightness). The wide halo breathes slowly, the core flickers and drifts
    a little as a flame does; each window has its own candle."""
    bx, by, bz = flick_pos()
    out = []
    for i, (l, zc, r) in enumerate(WINDOWS):
        wx, _, wz = win_world(l, zc)
        wy = win_light_y(l, r) - 0.1
        seed = 31 + 16 * i
        slow, fast = candle(seed), candle(seed + 1)
        for li, (hs, br, jig) in enumerate(((r * 1.5, slow, 0.0), (r * 1.05, fast, 0.1))):
            def fn(t, wx=wx, wy=wy, wz=wz, jig=jig, li=li, seed=seed):
                dz = jig * math.sin(2 * math.pi * round(1.3 * LOOP) / LOOP * t + seed)
                dx = jig * 0.6 * math.sin(2 * math.pi * round(0.7 * LOOP) / LOOP * t + 2 * seed)
                return ((wx + dx - bx) * k, (wy - 0.05 * li - by) * k, (wz + dz - bz) * k)

            def yaw_fn(t, br=br):
                return math.degrees(math.acos(br(t)))
            out.append((hs * k, fn, yaw_fn))
    return out


def model_effects(out_dir, k):
    """Our animated model effect besides the glow (build_models.py): the candlelight."""
    import puffs
    files = puffs.write(out_dir, 'MEC_BagEndFlicker', flicker_cards(k), LOOP, tex_fn=puffs.glow_texture,
                        yaw_spans=1200)
    return files + smoke_effect(out_dir, k)


def preview_overlays(out_dir):
    """For the preview only (in-game units, additive): the candlelight 0.3 s into the loop, and GUIDES that are not
    part of the model: the river's line (blue) and the shore line nothing may cross (red)."""
    import dds
    import numpy as np
    out = []
    gimg = dds.decode_dxt3(os.path.join(out_dir, 'MEC_BagEndFlicker_DIFF.dds'))
    fx, fy, fz = flick_pos()
    for hs, fn, yaw_fn in flicker_cards(1.0):
        x, y, z = fn(0.3)
        x, y, z = x + fx, y + fy, z + fz
        wv = hs * math.cos(math.radians(yaw_fn(0.3)))
        P = [(x - wv, y, z - hs), (x + wv, y, z - hs), (x + wv, y, z + hs), (x - wv, y, z + hs)]
        out.append((P, [(0, 1, 2, 3)], [(0.0, 1.0), (1.0, 1.0), (1.0, 0.0), (0.0, 0.0)], gimg))
    out += smoke_overlays(out_dir)
    for fn_, half, col in ((river_y, 3.0, (40, 90, 230, 255)), (shore_y, 0.25, (230, 40, 40, 255))):
        img = np.zeros((4, 4, 4), np.uint8)
        img[...] = col
        xs = [-110.0 + 4.0 * i for i in range(56)]
        for x0, x1 in zip(xs, xs[1:]):
            P = [(x0, fn_(x0) - half, 0.15), (x1, fn_(x1) - half, 0.15), (x1, fn_(x1) + half, 0.15),
                 (x0, fn_(x0) + half, 0.15)]
            out.append((P, [(0, 1, 2, 3)], [(0.0, 1.0), (1.0, 1.0), (1.0, 0.0), (0.0, 0.0)], img))
    return out


# ----------------------------------------------------------------------------------------------- Bilbo (v12e)
import bilbo as _bilbo                                         # noqa: E402
BILBO_H = _bilbo.H
_BJ = {}


def _in_bilbo(x, y):
    """Inside the patch of grass he sits on (his footprint, turned with him): no tufts through his body."""
    f = _bilbo.rz(-BILBO_YAW) @ np.array((x - SEAT[0], y - SEAT[1], 0.0)) / BILBO_H
    return -0.24 < f[0] < 0.24 and -0.5 < f[1] < 0.3


def _seat():
    return np.array((SEAT[0], SEAT[1], raw_h(*SEAT)))


def _ground_fig(x, y):
    """The ground under Bilbo in his figure units (0 under his seat)."""
    o = _seat()
    w = _bilbo.rz(BILBO_YAW) @ np.array((x, y, 0.0)) * BILBO_H
    return (raw_h(o[0] + w[0], o[1] + w[1]) - o[2]) / BILBO_H


def bilbo_joints():
    if not _BJ:
        o = _seat()
        R = _bilbo.rz(BILBO_YAW)
        _BJ.update({k: o + R @ (v * BILBO_H) for k, v in _bilbo.pose(_ground_fig).items()})
    return _BJ


def build_bilbo(b):
    """Bilbo sitting on the grass in the shade of the left oak, smoking his pipe (models/bilbo.py: an SDF sculpt,
    its own model and 2048 texture; the full sculpt is the source of the baked AO and relief)."""
    b.normal_fn = None
    b.tiny_px = 0
    b.ao_distance = 1.2
    _bilbo.build(b, _seat(), _ground_fig, yaw=BILBO_YAW)
    check_shore(b, 'bilbo')


# His pipe smoke (v12e, the user: "a realistic puff of smoke without visual glitches, looped"): the game's own
# flicker-free way (the Balrog's fire, Carn Dum's fog, Smaug's jet): still cards with the stock fire material, the
# SHADER scrolling the smoke through a fixed mask, nothing animated on bones. Two strips of cards:
#   * the PUFF: from his lips forward and up, widening; its scrolling texture holds ONE soft billowing cloud per
#     tile, so a puff leaves his mouth, rises, swells and thins away, then the next; the texture runs along the strip
#     FAST at his lips and slower higher up (v = 1 - s^1.5), so each puff is blown out quickly, then slows and
#     spreads like real smoke; the mask fades it in at his lips and out above;
#   * the WISP: a thin thread of smoke curling up from the glowing bowl all the time.
# The scroll rates are the UV maps' A (vertical speed, like the stock maps: 255 fastest, 105 'slow', 58 'slow02');
# the puff's period = one tile at that rate (a guess to tune in game: PUFF_SPEED).
PUFF_SPEED = 46
WISP_SPEED = 30
CAMV = np.array((0.0, -0.62, 0.78)) / np.linalg.norm((0.0, -0.62, 0.78))


def _strip(path_fn, width_fn, n, vfn):
    """Quads along a path, each facing the camera: [(bl, br, tr, tl, (v_bottom, v_top))] in world units."""
    out = []
    S = [i / n for i in range(n + 1)]
    P = [np.array(path_fn(s_)) for s_ in S]
    for i in range(n):
        t = P[i + 1] - P[i]
        t = t / np.linalg.norm(t)
        side = np.cross(t, CAMV)
        side /= np.linalg.norm(side)
        w0, w1 = width_fn(S[i]) / 2, width_fn(S[i + 1]) / 2
        out.append((P[i] - side * w0, P[i] + side * w0, P[i + 1] + side * w1, P[i + 1] - side * w1,
                    (vfn(S[i]), vfn(S[i + 1]))))
    return out


def smoke_strips():
    J = bilbo_joints()
    m = J['mouth'] + np.array((0.0, -0.2, 0.0))
    bowl = J['bowl'] + np.array((0.0, 0.0, 0.06 * BILBO_H))

    def puff_path(s_):
        return m + np.array((2.4 * s_ ** 1.6, -1.9 * (1 - math.exp(-5 * s_)), 0.3 * s_ + 8.8 * s_ ** 1.35))

    def wisp_path(s_):
        return bowl + np.array((1.0 * s_ ** 1.5 + 0.25 * math.sin(7 * s_), -0.35 * s_, 6.5 * s_))
    puff = _strip(puff_path, lambda s_: 0.45 + 5.6 * s_ ** 0.85, 16, lambda s_: 1.0 - s_ ** 1.5)
    wisp = _strip(wisp_path, lambda s_: 0.22 + 1.7 * s_, 10, lambda s_: 1.0 - s_)
    return puff, wisp


def _smoke_textures():
    """(puff base, puff mask, wisp base, wisp mask) as RGBA float images, top row first (row 0 = v 0 = the strip's
    far end)."""
    import flames
    rng = np.random.default_rng(77)
    h_, w_ = 256, 128
    V = (np.arange(h_)[:, None] + 0.5) / h_
    U = (np.arange(w_)[None, :] + 0.5) / w_
    # the puff: one cloud per tile (seamless: nothing at the tile's ends), billowing inside, ragged outline
    cl = flames.periodic_cloud(w_, h_, 501, beta=1.8)
    cl2 = flames.periodic_cloud(w_, h_, 502, beta=1.2, lo_cut=6.0)
    warp = (flames.periodic_cloud(w_, h_, 503, beta=2.2) - 0.5) * 0.5
    r = np.hypot((U - 0.5 + 0.12 * warp) / 0.44, (V - 0.5 + 0.08 * warp) / 0.2)
    blob = np.clip(1.0 - r ** 2.2, 0, 1) ** 0.8
    dens = blob * (0.55 + 0.45 * cl) * (0.8 + 0.2 * cl2)
    pb = np.zeros((h_, w_, 4), np.float32)
    pb[..., 0] = 214 * (0.7 + 0.3 * dens)
    pb[..., 1] = 218 * (0.7 + 0.3 * dens)
    pb[..., 2] = 226 * (0.7 + 0.3 * dens)
    pb[..., 3] = 255 * np.clip(dens * 1.45, 0, 1)
    # its mask on the strip: in at the lips, out above; soft sides
    s_ = (1.0 - V) ** (1 / 1.5)                     # where on the strip a row lies
    pm = np.zeros((h_, w_, 4), np.float32)
    pm[..., :3] = 255
    side = np.clip((1 - np.abs(2 * U - 1)) / 0.3, 0, 1)
    pm[..., 3] = 255 * np.clip(s_ / 0.07, 0, 1) * np.clip((1.0 - s_) / 0.55, 0, 1) ** 1.2 * side
    # the wisp: thin threads, streaked along the flow
    th = flames.periodic_cloud(w_, h_ // 4, 504, beta=1.6)
    th = np.repeat(th, 4, axis=0)
    thread = np.clip(1.0 - np.abs(th - 0.5) / 0.08, 0, 1) ** 1.5
    wb = np.zeros((h_, w_, 4), np.float32)
    wb[..., :3] = 225
    wb[..., 3] = 255 * thread
    wm = np.zeros((h_, w_, 4), np.float32)
    wm[..., :3] = 255
    sw = 1.0 - V
    wm[..., 3] = 255 * np.clip(sw / 0.05, 0, 1) * np.clip(1.0 - sw, 0, 1) ** 1.6 * \
        np.clip((1 - np.abs(2 * U - 1)) / 0.4, 0, 1) * 0.55
    del rng
    return pb, pm, wb, wm


def smoke_effect(out_dir, k):
    """Writes MEC_BilboSmoke (gr2, fxsxml) and its textures; returns the file names."""
    import dds
    import flames
    pb, pm, wb, wm = _smoke_textures()
    files = []
    pairs = []
    for pre, base, mask, speed in (('MEC_BilboPuff', pb, pm, PUFF_SPEED), ('MEC_BilboWisp', wb, wm, WISP_SPEED)):
        bn, mn = pre + '_FireB0.dds', pre + '_FireM0.dds'
        dds.write_dxt3(os.path.join(out_dir, bn), np.clip(base, 0, 255).astype(np.uint8))
        dds.write_dxt3(os.path.join(out_dir, mn), np.clip(mask, 0, 255).astype(np.uint8))
        flames.uv_map(os.path.join(out_dir, pre + '_FireUV.dds'), 133, 255, 0, speed)     # up the strip = outwards
        flames.uv_map(os.path.join(out_dir, pre + '_EmberUV.dds'), 255, 255, 0, 0)
        dds.write_dxt3(os.path.join(out_dir, pre + '_Ember.dds'), np.zeros((64, 64, 4), np.uint8))   # no embers
        files += [bn, mn, pre + '_FireUV.dds', pre + '_EmberUV.dds', pre + '_Ember.dds']
        pairs.append((bn, mn))
    bone = bilbo_joints()['mouth']
    quads = []
    for combo, strip in enumerate(smoke_strips()):
        for (bl, br, tr, tl, vv) in strip:
            quads.append(tuple(tuple((p - bone) * k) for p in (bl, br, tr, tl)) + (combo, vv))
    files += flames.write_fire_quads(out_dir, 'MEC_BilboSmoke', quads, None, None, pairs=pairs)
    return files


def smoke_overlays(out_dir):
    """The smoke for the preview: each strip with its texture at one moment (base x mask), additive."""
    pb, pm, wb, wm = _smoke_textures()
    out = []
    for (base, mask), strip in zip(((pb, pm), (wb, wm)), smoke_strips()):
        shift = np.roll(base, -int(0.35 * base.shape[0]), axis=0)     # a puff on its way
        img = shift.copy()
        img[..., 3] = shift[..., 3] * mask[..., 3] / 255.0
        img = np.clip(img, 0, 255).astype(np.uint8)
        for (bl, br, tr, tl, (vb, vt)) in strip:
            out.append(([tuple(bl), tuple(br), tuple(tr), tuple(tl)], [(0, 1, 2, 3)],
                        [(0.0, vb), (1.0, vb), (1.0, vt), (0.0, vt)], img))
    return out


def rig():
    """Bones in in-game units: (name, parent, position, effect key or None)."""
    bones = [('fxglow', 'eyeroot', glow_frame()[0], 'WINDOW_GLOW')]
    for name, p, key in smoke_spots():
        bones.append((name, 'eyeroot', p, key))
    bones.append(('fxflick', 'eyeroot', flick_pos(), 'WINDOW_FLICKER'))
    bones.append(('fxsmoke', 'eyeroot', tuple(bilbo_joints()['mouth']), 'BILBO_SMOKE'))
    return bones


def _still(t):
    return 0.0


GAZE = dict(fn=_still, T=IDLE_T, spans=60)
EYE_C = (BAG['x'], BAG['y'], BAG['z'])

EXTRA_STATICS = [('front', build_front, 2048), ('grass', build_grass, 2048), ('grass2', build_grass2, 2048),
                 ('bilbo', lambda b: build_bilbo(b), 2048)]
for _t in TREES:                    # v12d: each oak = wood + fine twigs + crown, three models of its own
    EXTRA_STATICS += [('wood' + _t['key'], lambda b, t=_t: build_wood(b, t), 2048),
                      ('twigs' + _t['key'], lambda b, t=_t: build_twigs(b, t), 2048),
                      ('crown' + _t['key'], lambda b, t=_t: build_crown(b, t), 2048)]

PREVIEW = [((0, -190, 250), (0, 6, 34), 34),                                     # the game's view
           ((0, -95, 48), (0, -20, 14), 40),                                       # Bag End's front
           ((-120, -120, 100), (0, 0, 22), 38),                                    # from the south-west
           ((0, -150, 150), (0, 9, 78), 40),                                       # the two oaks
           ((-40, -70, 70), (0, 9, 60), 40),                                       # their trunks
           ((14, -52, 14), (0, -24, 8), 34),                                       # the door
           ((-23.5, -16, 40), (-23.5, 2.0, 32), 34),                               # Bilbo
           ((-19, -6, 36), (-23.0, 3.0, 33.5), 30),                                # Bilbo close
           ((-23.5, -40, 60), (-21, 6, 42), 36)]                                   # his smoke
PREVIEW_EYE = [((0, -60, 30), (0, -26, 2), 36)]
