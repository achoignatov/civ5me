"""Painted cut-out sprites for landmark cards (bake.py SPRITES): leaf clusters and tufts of grass, made with numpy.

The stock game draws vegetation this way (the Hanging Gardens' palms and bushes are painted cut-outs on cards,
BuildingShader with AlphaMode 8 / AlphaRef 128): a few flat cards whose texture is a painting of MANY leaves or
blades with see-through gaps look far more real than solid blobs, for a fraction of the vertices.
Every image: HxWx4 uint8 sRGB, top row first; alpha = coverage (anti-aliased edges; the game cuts at 128).
Reproducible from the seed.
"""
import math

import numpy as np


def _over(img, rgb, cov, x0, y0):
    """Paint colour rgb (HxWx3 or 3) with coverage cov (HxW, 0..1) into img at (x0, y0), over what is there."""
    h, w = cov.shape
    H, W = img.shape[:2]
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xa >= xb or ya >= yb:
        return
    c = cov[ya - y0:yb - y0, xa - x0:xb - x0][..., None]
    col = rgb[ya - y0:yb - y0, xa - x0:xb - x0] if np.ndim(rgb) == 3 else np.asarray(rgb, np.float32)
    dst = img[ya:yb, xa:xb]
    dst[..., :3] = dst[..., :3] * (1 - c) + col * c
    dst[..., 3:4] = np.maximum(dst[..., 3:4], c)


def _hsv(rgb, dh=0.0, ds=0.0, dv=0.0):
    """Shift an RGB colour (0..1) in hue/saturation/value."""
    import colorsys
    hh, ss, vv = colorsys.rgb_to_hsv(*rgb)
    return np.array(colorsys.hsv_to_rgb((hh + dh) % 1.0, min(1, max(0, ss + ds)), min(1, max(0, vv + dv))), np.float32)


def leaf_cluster(seed, base=(0.30, 0.42, 0.16), light=0.0, px=512, n=950, autumn=0.0):
    """A cluster of oak leaves: an irregular rounded mass of lobed leaves (darker midribs, a lit and a shaded half,
    each leaf its own hue), lighter towards the top (sunlit) and darker at the bottom and inside; a few twigs.
    light: -0.15 (a cluster deep in the crown) .. +0.15 (sunlit top)."""
    rng = np.random.default_rng(seed)
    img = np.zeros((px, px, 4), np.float32)
    s = px / 512.0
    lobes = [(0.5, 0.55, 0.30)] + [(0.5 + 0.22 * math.cos(a), 0.52 + 0.2 * math.sin(a), rng.uniform(0.17, 0.23))
                                   for a in np.linspace(0, 2 * math.pi, 7)[:-1] + rng.uniform(0, 1)]

    def inside(x, y):
        return any((x - cx) ** 2 + (y - cy) ** 2 < r * r for cx, cy, r in lobes)
    # twigs: from the bottom middle towards the lobes
    bark = np.array((0.27, 0.21, 0.15), np.float32)
    for cx, cy, r in lobes[1:]:
        x0, y0 = 0.5 * px, 0.97 * px
        x1, y1 = cx * px, cy * px
        L = int(math.hypot(x1 - x0, y1 - y0))
        for t in np.linspace(0, 1, max(2, L // 2)):
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            rr = (2.6 - 1.9 * t) * s
            g = int(rr) + 2
            yy, xx = np.mgrid[-g:g + 1, -g:g + 1]
            cov = np.clip(rr - np.hypot(xx, yy) + 0.5, 0, 1)
            _over(img, bark, cov, int(x) - g, int(y) - g)
    # leaves, back (deep, dark) to front (outer, lit)
    pts = []
    while len(pts) < n:
        x, y = rng.uniform(0.04, 0.96), rng.uniform(0.04, 0.96)
        if inside(x, y):
            pts.append((x, y, rng.uniform()))
    pts.sort(key=lambda p: p[2])
    base = np.array(base, np.float32)
    for (x, y, depth) in pts:
        L = rng.uniform(20, 36) * s
        W = L * rng.uniform(0.38, 0.5)
        dx, dy = x - 0.5, y - 0.55
        ang = math.atan2(dy, dx) + rng.normal(0, 0.9)            # mostly pointing outwards
        g = int(L / 2 + 3)
        yy, xx = np.mgrid[-g:g + 1, -g:g + 1].astype(np.float32)
        ca, sa = math.cos(ang), math.sin(ang)
        u = xx * ca + yy * sa
        v = -xx * sa + yy * ca
        t = np.clip(u / L + 0.5, 0, 1)
        lobed = 1.0 + 0.16 * np.cos(t * 7 * math.pi)            # the oak's lobes
        half = 0.5 * W * np.clip(np.sin(np.pi * t), 0, 1) ** 0.75 * lobed
        d = np.abs(v) - half
        d = np.where((u < -L / 2) | (u > L / 2), 99.0, d)
        cov = np.clip(0.5 - d, 0, 1)
        # colour: its own hue; lighter at the top of the cluster and towards the front; lit half and shaded half
        shade = 0.72 + 0.42 * (1.0 - y) + 0.22 * depth + light
        col = _hsv(base, rng.normal(0, 0.025), rng.normal(0, 0.06), rng.normal(0, 0.04)) * shade
        if autumn > 0 and rng.uniform() < autumn:          # Treebeard's crown: some leaves turning ochre / rust
            col = _hsv(AUTUMN[int(rng.integers(len(AUTUMN)))], rng.normal(0, 0.02), rng.normal(0, 0.05),
                       rng.normal(0, 0.04)) * shade
        rgbimg = np.broadcast_to(col, xx.shape + (3,)).copy()
        rgbimg *= np.where(v > 0, 1.08, 0.9)[..., None]
        rgbimg *= np.where(np.abs(v) < 0.9 * s, 0.75, 1.0)[..., None]      # the midrib
        _over(img, np.clip(rgbimg, 0, 1), cov, int(x * px) - g, int(y * px) - g)
    return np.clip(np.rint(img * 255), 0, 255).astype(np.uint8)


AUTUMN = [np.array(c, np.float32) for c in ((0.48, 0.42, 0.20), (0.47, 0.33, 0.16), (0.42, 0.40, 0.20),
                                             (0.42, 0.29, 0.15))]      # ochre, rust, olive-gold, russet (muted)


def grass_tuft(seed, px=512, n=300, dry=0.15, flowers=0, base=(0.22, 0.33, 0.12), tip=(0.52, 0.64, 0.30)):
    """A tuft of meadow grass: tapering, curving blades from the bottom edge, darker at the base and lighter at the
    tips, some dry and yellowish; flowers: that many daisies / buttercups / clover leaves among them."""
    rng = np.random.default_rng(seed)
    img = np.zeros((px, px, 4), np.float32)
    s = px / 512.0
    base, tip = np.array(base, np.float32), np.array(tip, np.float32)
    drycol = np.array((0.62, 0.58, 0.34), np.float32)
    blades = []
    for _ in range(n):
        x0 = rng.uniform(0.08, 0.92) ** 1.0
        h = rng.uniform(0.18, 1.0) ** 1.4 * 0.97 * (1.0 - 0.5 * abs(x0 - 0.5))   # many short, a few tall
        bend = rng.normal(0, 0.22) + (x0 - 0.5) * 0.5                 # leaning outwards
        w0 = rng.uniform(6.0, 12.0) * s
        blades.append((h, x0, bend, w0, rng.uniform() < dry))
    blades.sort(key=lambda b: -b[0])                                  # tall ones behind
    for (h, x0, bend, w0, is_dry) in blades:
        steps = int(h * px / 2.0)
        tcol = drycol if is_dry else _hsv(tip, rng.normal(0, 0.02), rng.normal(0, 0.05), rng.normal(0, 0.05))
        for i in range(steps):
            t = i / max(1, steps - 1)
            x = (x0 + bend * h * t * t) * px
            y = px - 1 - t * h * px
            r = max(0.6, w0 * 0.5 * (1.0 - t) ** 0.9)
            g = int(r) + 2
            yy, xx = np.mgrid[-g:g + 1, -g:g + 1]
            cov = np.clip(r - np.hypot(xx - (x - int(x)), yy - (y - int(y))) + 0.5, 0, 1)
            col = base * (1 - t) + tcol * t
            col = col * (0.9 + 0.2 * rng.uniform())
            _over(img, np.clip(col, 0, 1), cov, int(x) - g, int(y) - g)
    for k in range(flowers):                                          # daisies, buttercups, clover
        kind = k % 3
        x, y = rng.uniform(0.15, 0.85) * px, rng.uniform(0.35, 0.8) * px
        if kind == 2:                                                 # clover: three round leaflets
            for a in (0.0, 2.1, 4.2):
                cx, cy = x + 7 * s * math.cos(a), y + 7 * s * math.sin(a)
                g = int(8 * s) + 2
                yy, xx = np.mgrid[-g:g + 1, -g:g + 1]
                cov = np.clip(6.5 * s - np.hypot(xx, yy) + 0.5, 0, 1)
                _over(img, np.array((0.27, 0.42, 0.17), np.float32), cov, int(cx) - g, int(cy) - g)
            continue
        petal = np.array((0.95, 0.94, 0.9), np.float32) if kind == 0 else np.array((0.93, 0.78, 0.18), np.float32)
        for a in np.linspace(0, 2 * math.pi, 9)[:-1]:
            cx, cy = x + 7 * s * math.cos(a), y + 5 * s * math.sin(a)
            g = int(7 * s) + 2
            yy, xx = np.mgrid[-g:g + 1, -g:g + 1]
            cov = np.clip(4.6 * s - np.hypot((xx) * 0.8, yy * 1.2) + 0.5, 0, 1)
            _over(img, petal, cov, int(cx) - g, int(cy) - g)
        g = int(5 * s) + 2
        yy, xx = np.mgrid[-g:g + 1, -g:g + 1]
        cov = np.clip(3.6 * s - np.hypot(xx, yy) + 0.5, 0, 1)
        _over(img, np.array((0.9, 0.7, 0.15), np.float32) if kind == 0 else np.array((0.85, 0.6, 0.1), np.float32),
              cov, int(x) - g, int(y) - g)
    return np.clip(np.rint(img * 255), 0, 255).astype(np.uint8)


def hanging_moss(seed, px=512, n=230, base=(0.42, 0.45, 0.33), tip=(0.62, 0.65, 0.5), twigs=14, taper=0.55,
                 ragged=0.22):
    """Beard lichen / hanging moss (Treebeard's beard: "bushy, almost twiggy at the roots, thin and mossy at the
    ends"): many thin wavy strands from the top edge, falling with lengths 0.35..1, grey-green, lighter towards
    the tips, each with short side filaments (like Usnea); a few brown twigs among them at the top. The bundle
    narrows towards the bottom (taper: 0 = a curtain, 1 = a point)."""
    rng = np.random.default_rng(seed)
    img = np.zeros((px, px, 4), np.float32)
    s = px / 512.0
    base, tip = np.array(base, np.float32), np.array(tip, np.float32)

    def dot(x, y, r, col):
        g = int(r) + 2
        yy, xx = np.mgrid[-g:g + 1, -g:g + 1]
        cov = np.clip(r - np.hypot(xx - (x - int(x)), yy - (y - int(y))) + 0.5, 0, 1)
        _over(img, np.clip(col, 0, 1), cov, int(x) - g, int(y) - g)
    # twigs first (behind): thicker, brown-grey, short, from the top
    for _ in range(twigs):
        x0 = rng.uniform(0.12, 0.88)
        L = rng.uniform(0.15, 0.42)
        ang = rng.normal(0, 0.35)
        col = np.array((0.33, 0.28, 0.22), np.float32) * rng.uniform(0.85, 1.15)
        steps = int(L * px / 1.5)
        for i in range(steps):
            t = i / max(1, steps - 1)
            x = (x0 + math.sin(ang) * L * t + 0.02 * math.sin(t * 9 + x0 * 20)) * px
            y = (0.01 + math.cos(ang) * L * t) * px
            dot(x, y, max(0.8, (3.4 - 2.4 * t) * s), col)
    strands = []
    locks = [(rng.uniform(0.06, 0.94), rng.uniform(0.45, 1.0)) for _ in range(max(6, n // 12))]
    for _ in range(n):                                     # strands gather in locks (clumps), not a curtain
        cx, lmax = locks[int(rng.integers(len(locks)))]
        x0 = min(0.97, max(0.03, cx + rng.normal(0, 0.035)))
        L = lmax * rng.uniform(0.45, 1.0) * 0.97
        y0 = rng.uniform(0.0, ragged) * (0.4 + 0.6 * abs(x0 - 0.5) * 2)      # ragged top, higher in the middle
        strands.append((min(L, 0.98 - y0), x0, cx, rng.uniform(0, 6.3), rng.uniform(0.55, 1.0), y0))
    strands.sort(key=lambda q: -q[0])                     # long ones behind
    for (L, x0, cx, ph, w, y0) in strands:
        steps = int(L * px / 1.6)
        drift = (0.5 - cx) * taper                        # the locks gather towards the middle as they fall
        tcol = _hsv(tip, rng.normal(0, 0.02), rng.normal(0, 0.06), rng.normal(0, 0.08))
        bcol = _hsv(base, rng.normal(0, 0.02), rng.normal(0, 0.06), rng.normal(0, 0.07))
        twist = rng.uniform(0.01, 0.03)
        for i in range(steps):
            t = i / max(1, steps - 1)
            x = (x0 + (cx - x0) * 0.6 * t + drift * t * L + twist * math.sin(ph + t * 9.0)) * px
            y = (0.015 + y0 + t * L) * px
            r = max(0.7, (2.0 * w - 1.1 * t) * s) * min(1.0, 0.4 + i / 12.0)
            col = bcol * (1 - t) + tcol * t
            dot(x, y, r, col * (0.9 + 0.2 * math.sin(ph * 3 + t * 23)))
            if t > 0.2 and rng.uniform() < 0.035:         # side filaments, irregular, falling outwards
                sgn = 1 if rng.uniform() < 0.5 else -1
                fl = rng.uniform(4, 13) * s
                dy = rng.uniform(0.6, 1.6)
                for j in range(int(fl)):
                    dot(x + sgn * j * 0.7, y + j * dy, max(0.55, 0.85 * s), col * 1.06)
    return np.clip(np.rint(img * 255), 0, 255).astype(np.uint8)


def fern(seed, px=512, fronds=9, base=(0.24, 0.36, 0.13), tip=(0.42, 0.55, 0.22), dry=0.15):
    """A fern seen from the side and a little above: fronds arching out of the bottom middle, each a curved rachis
    with paired leaflets shrinking towards the tip; a few fronds brown and dry."""
    rng = np.random.default_rng(seed)
    img = np.zeros((px, px, 4), np.float32)
    s = px / 512.0
    base, tip = np.array(base, np.float32), np.array(tip, np.float32)
    drycol = np.array((0.50, 0.38, 0.20), np.float32)
    angs = sorted(rng.uniform(-1.55, 1.55, fronds), key=lambda a: -abs(a))   # outer (low) fronds behind
    for a in angs:
        L = rng.uniform(0.55, 0.9) * (1.0 - 0.25 * abs(a))
        isdry = rng.uniform() < dry
        c0 = drycol if isdry else _hsv(base, rng.normal(0, 0.02), 0, rng.normal(0, 0.04))
        c1 = drycol * 1.1 if isdry else _hsv(tip, rng.normal(0, 0.02), 0, rng.normal(0, 0.05))
        steps = int(L * px / 2.0)
        prev = None
        for i in range(steps):
            t = i / max(1, steps - 1)
            th = a * (0.55 + 0.75 * t)                    # arching out, the tip drooping
            x = 0.5 * px + math.sin(th) * L * px * t * 0.92
            y = px * 0.98 - (math.cos(th) * t - 0.55 * abs(a) * t * t) * L * px * 0.95
            col = c0 * (1 - t) + c1 * t
            g = 3
            yy, xx = np.mgrid[-g:g + 1, -g:g + 1]
            cov = np.clip(1.4 * s - np.hypot(xx - (x - int(x)), yy - (y - int(y))) + 0.5, 0, 1)
            _over(img, col, cov, int(x) - g, int(y) - g)
            if prev is not None and i % 3 == 0 and t > 0.06:
                dx, dy = x - prev[0], y - prev[1]
                d = math.hypot(dx, dy) or 1.0
                nx, ny = -dy / d, dx / d
                ll = (1.0 - t) ** 0.8 * 40 * s * rng.uniform(0.85, 1.1)
                for sgn in (-1, 1):                       # a pair of leaflets, swept towards the tip
                    for j in range(int(ll)):
                        u = j / max(1, ll - 1)
                        lx = x + sgn * nx * j + dx / d * j * 0.35
                        ly = y + sgn * ny * j + dy / d * j * 0.35
                        rr = max(0.6, 3.6 * s * (1 - u) ** 0.6)
                        gg = int(rr) + 2
                        yy, xx = np.mgrid[-gg:gg + 1, -gg:gg + 1]
                        cov = np.clip(rr - np.hypot(xx - (lx - int(lx)), yy - (ly - int(ly))) + 0.5, 0, 1)
                        _over(img, np.clip(col * (0.9 + 0.2 * u), 0, 1), cov, int(lx) - gg, int(ly) - gg)
            prev = (x, y)
    return np.clip(np.rint(img * 255), 0, 255).astype(np.uint8)


# ------------------------------------------------------------------------------------------- the White Tree (Gondor)
def _leaf(img, x, y, ang, L, W, col, rib, s):
    """One long, shapely (lanceolate) leaf with its stalk at (x, y) pointing along ang, painted over img: widest a
    third of the way out, a fine point, a lit and a shaded half, the midrib in `rib`."""
    g = int(L + 4)
    yy, xx = np.mgrid[-g:g + 1, -g:g + 1].astype(np.float32)
    ca, sa = math.cos(ang), math.sin(ang)
    u = (xx + 0.5) * ca + (yy + 0.5) * sa
    v = -(xx + 0.5) * sa + (yy + 0.5) * ca
    t = np.clip(u / L, 0, 1)
    half = 0.5 * W * np.clip(np.sin(np.pi * t ** 0.75), 0, 1) ** 0.8
    d = np.abs(v) - half
    d = np.where((u < 0) | (u > L), 99.0, d)
    cov = np.clip(0.5 - d, 0, 1)
    rgb = np.broadcast_to(np.asarray(col, np.float32), xx.shape + (3,)).copy()
    rgb *= np.where(v > 0, 1.07, 0.9)[..., None]
    rgb = np.where((np.abs(v) < 0.7 * s)[..., None] & (t > 0.04)[..., None] & (t < 0.9)[..., None],
                   np.asarray(rib, np.float32), rgb)
    _over(img, np.clip(rgb, 0, 1), cov, int(x) - g, int(y) - g)


def _twig_line(img, pts, r0, r1, col, s):
    n = len(pts)
    for i in range(n - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        L = int(math.hypot(x1 - x0, y1 - y0)) + 1
        for t in np.linspace(0, 1, max(2, L)):
            q = (i + t) / (n - 1)
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            r = (r0 + (r1 - r0) * q) * s
            g = int(r) + 2
            yy, xx = np.mgrid[-g:g + 1, -g:g + 1]
            cov = np.clip(r - np.hypot(xx - (x - int(x)), yy - (y - int(y))) + 0.5, 0, 1)
            _over(img, np.asarray(col, np.float32), cov, int(x) - g, int(y) - g)


TREE_GREEN = (0.13, 0.22, 0.13)       # Tolkien: the leaves "dark above and silver beneath"
TREE_SILVER = (0.76, 0.80, 0.79)


def white_tree_spray(seed, px=512, silver=0.4, light=0.0):
    """A HANGING spray of the White Tree (the sapling Aragorn found: "leaves long and shapely, dark above and silver
    beneath"): a pale twig from the top middle (where the card hangs from its branch) falling and forking, its long
    leaves hanging from it on short stalks, some turned to show the silver underside. light: -0.15 .. +0.15."""
    rng = np.random.default_rng(seed)
    img = np.zeros((px, px, 4), np.float32)
    s = px / 512.0
    bark = (0.80, 0.78, 0.72)
    stems = []

    def stem(x, y, ang, L, r0, depth):
        pts = [(x, y)]
        a = ang
        for i in range(8):
            a += rng.normal(0, 0.08) + 0.04 * math.copysign(1, math.sin(a)) * 0      # gentle wander
            x, y = x + math.sin(a) * L / 8, y + math.cos(a) * L / 8
            pts.append((x, y))
        stems.append((pts, r0, depth))
        if depth < 3:
            for k in range((4, 2, 1)[depth]):
                j = int(rng.integers(1, 6))
                side = -1 if (k + depth) % 2 else 1
                stem(pts[j][0], pts[j][1], a + side * rng.uniform(0.4, 0.85), L * rng.uniform(0.4, 0.62), r0 * 0.6,
                     depth + 1)
    stem(0.5 * px + rng.normal(0, 6 * s), 0.0, rng.normal(0, 0.1), 0.8 * px, 3.2, 0)
    # leaves first along every stem (back ones darker), the twigs drawn over them
    leaves = []
    for pts, r0, depth in stems:
        for i in range(1, len(pts)):
            for _ in range(3 if depth < 2 else 2):
                x, y = pts[i]
                side = rng.choice((-1, 1))
                tx, ty = pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]
                base = math.atan2(ty, tx)
                ang = base + side * rng.uniform(0.35, 0.95)                    # out and down along the twig
                ang = ang * 0.75 + math.pi / 2 * 0.25                          # gravity: they hang
                L = rng.uniform(38, 62) * s * (1.0 - 0.12 * depth)
                leaves.append((x, y, ang, L, L * rng.uniform(0.2, 0.26), rng.uniform()))
    leaves.sort(key=lambda q: q[5])
    for (x, y, ang, L, W, depth) in leaves:
        sh = 0.78 + 0.3 * depth + light + 0.12 * (1 - y / px)
        if rng.uniform() < silver:
            col = _hsv(TREE_SILVER, rng.normal(0, 0.01), rng.normal(0, 0.03), rng.normal(0, 0.04)) * min(1.1, sh)
            rib = col * 1.06
        else:
            col = _hsv(TREE_GREEN, rng.normal(0, 0.02), rng.normal(0, 0.06), rng.normal(0, 0.03)) * sh
            rib = col * 1.35
        _leaf(img, x, y, ang, L, W, col, rib, s)
    for pts, r0, depth in stems:
        _twig_line(img, pts, r0, max(0.7, r0 * 0.35), bark, s)
    return np.clip(np.rint(img * 255), 0, 255).astype(np.uint8)


def white_blossom(seed, px=512, n=58, leaves=34):
    """A cluster of the White Tree's flowers ("white petals shone like the sunlit snow"): five-petalled blossoms in a
    rounded head over a few dark leaves; each petal cupped (lit at the top, shaded below), a pale gold heart with
    stamens."""
    rng = np.random.default_rng(seed)
    img = np.zeros((px, px, 4), np.float32)
    s = px / 512.0
    lobes = [(0.5, 0.5, 0.3)] + [(0.5 + 0.2 * math.cos(a), 0.5 + 0.18 * math.sin(a), rng.uniform(0.15, 0.21))
                                 for a in np.linspace(0, 2 * math.pi, 6)[:-1] + rng.uniform(0, 1)]

    def inside(x, y):
        return any((x - cx) ** 2 + (y - cy) ** 2 < r * r for cx, cy, r in lobes)
    for _ in range(leaves):                                   # dark leaves behind the flowers, pointing out
        while True:
            x, y = rng.uniform(0.1, 0.9), rng.uniform(0.1, 0.9)
            if inside(x, y):
                break
        ang = math.atan2(y - 0.5, x - 0.5) + rng.normal(0, 0.5)
        L = rng.uniform(55, 80) * s
        col = _hsv(TREE_GREEN, rng.normal(0, 0.02), rng.normal(0, 0.05), rng.normal(0, 0.03)) * rng.uniform(0.8, 1.05)
        if rng.uniform() < 0.3:
            col = np.asarray(TREE_SILVER, np.float32) * rng.uniform(0.85, 1.0)
        _leaf(img, x * px, y * px, ang, L, L * 0.24, col, col * 1.2, s)
    flowers = []
    while len(flowers) < n:
        x, y = rng.uniform(0.12, 0.88), rng.uniform(0.12, 0.88)
        if inside(x, y):
            flowers.append((x, y, rng.uniform()))
    flowers.sort(key=lambda q: q[2])
    for (x, y, depth) in flowers:
        r = rng.uniform(20, 30) * s
        phi = rng.uniform(0, 2 * math.pi)
        tone = 0.8 + 0.2 * depth
        for p in range(5):
            a = phi + 2 * math.pi * p / 5
            cx, cy = x * px + 0.52 * r * math.cos(a), y * px + 0.52 * r * math.sin(a)
            g = int(r) + 2
            yy, xx = np.mgrid[-g:g + 1, -g:g + 1].astype(np.float32)
            dx, dy = xx + (cx - int(cx)), yy + (cy - int(cy))
            u = dx * math.cos(a) + dy * math.sin(a)
            v = -dx * math.sin(a) + dy * math.cos(a)
            e = np.hypot(u / (0.56 * r), v / (0.42 * r))
            cov = np.clip((1.0 - e) * 0.45 * r + 0.5, 0, 1)
            lit = 1.0 - 0.13 * (dy / r) - 0.08 * e                                 # sun from above
            col = np.asarray((0.97, 0.97, 0.95), np.float32) * tone
            rgb = np.clip(col[None, None, :] * lit[..., None], 0, 1)
            _over(img, rgb, cov, int(cx) - g, int(cy) - g)
        g = int(0.3 * r) + 2
        yy, xx = np.mgrid[-g:g + 1, -g:g + 1]
        cov = np.clip(0.2 * r - np.hypot(xx, yy) + 0.5, 0, 1)
        _over(img, np.asarray((0.86, 0.80, 0.52), np.float32) * tone, cov, int(x * px) - g, int(y * px) - g)
        for k in range(7):                                    # stamens
            a = rng.uniform(0, 2 * math.pi)
            sx, sy = x * px + 0.24 * r * math.cos(a), y * px + 0.24 * r * math.sin(a)
            cov = np.clip(1.6 * s - np.hypot(*np.mgrid[-3:4, -3:4]) + 0.5, 0, 1)
            _over(img, np.asarray((0.62, 0.52, 0.26), np.float32), cov, int(sx) - 3, int(sy) - 3)
    return np.clip(np.rint(img * 255), 0, 255).astype(np.uint8)


# ---------------------------------------------------------------------------------------------------------------------
# Bag End v12c (2026-11-30, the user: "believable and high-resolution grass and tree leaves ... more saturated green
# ... make Bag End look alive"). The building shader has NO normal map (BuildingTextures: Diffuse, BuildingSREF + the
# engine's irradiance/spec ramps), so every leaf's and blade's light and shade is painted here: fewer, LARGER leaves
# and blades than the v8 painters (each readable at the game's zoom), each modelled in light (a lit and a shaded
# half, a curl darkening its edges, a midrib, veins, a bright rim on the sunny side), in a saturated summer green.
OAK_GREEN = (0.16, 0.40, 0.06)


def _oak_leaf(img, x, y, ang, L, W, col, s, rng):
    """One oak leaf, stalk at (x, y) pointing along ang: obovate (widest two thirds out), five to seven rounded
    lobes with deep sinuses (alternating on the two sides), a short stalk; painted in light: the half towards the sun
    (upper left) lighter, the edges darker where the leaf curls, a pale midrib and faint lateral veins, a bright rim
    along the sunny edge."""
    g = int(L + 4)
    yy, xx = np.mgrid[-g:g + 1, -g:g + 1].astype(np.float32)
    ca, sa = math.cos(ang), math.sin(ang)
    u = (xx + 0.5) * ca + (yy + 0.5) * sa
    v = -(xx + 0.5) * sa + (yy + 0.5) * ca
    stalk = 0.08
    t = np.clip((u / L - stalk) / (1 - stalk), 0, 1)
    nl = rng.uniform(2.6, 3.6)                                          # lobes per side
    env = 0.5 * W * np.clip(np.sin(np.pi * t ** 0.72), 0, 1) ** 0.65
    side = np.where(v > 0, 0.0, 0.5)
    lobe = 0.58 + 0.42 * np.abs(np.cos((t * nl + side) * np.pi)) ** 0.55
    half = env * lobe
    d = np.abs(v) - half
    d = np.where((u < stalk * L) | (u > L), 99.0, d)
    cov = np.clip(0.6 - d, 0, 1)
    st = (u >= 0) & (u < stalk * L + 1) & (np.abs(v) < 0.9 * s)          # the stalk
    cov = np.maximum(cov, st.astype(np.float32))
    rel = np.clip(np.abs(v) / np.maximum(half, 1e-3), 0, 1)
    lit_side = np.sign(-sa * -0.7 + ca * -0.7 * 0.0 + 1e-6)            # which half faces the sun (upper left)
    shade = np.where(v * lit_side > 0, 1.12, 0.84)
    shade = shade * (1.0 - 0.28 * rel ** 2.2)                           # curl: darker towards the edges
    shade = shade * (0.9 + 0.2 * t)                                     # the tip catches more light
    rgb = np.asarray(col, np.float32)[None, None, :] * shade[..., None]
    vein = (np.abs(v) < 0.7 * s) & (t > 0.0) & (t < 0.92)
    lat = (np.abs(((t * nl * 2 + rel * 0.6) % 1.0) - 0.5) < 0.06) & (rel < 0.8) & (rel > 0.12)
    rgb = np.where(vein[..., None], np.minimum(1, np.asarray(col) * 1.55 + 0.04), rgb)
    rgb = np.where(lat[..., None], rgb * 1.12, rgb)
    rim = (d > -1.4 * s) & (d < 0.6) & (v * lit_side > 0)
    rgb = np.where(rim[..., None], np.minimum(1, rgb * 1.25 + 0.03), rgb)
    _over(img, np.clip(rgb, 0, 1), cov, int(x) - g, int(y) - g)


def oak_spray(seed, px=512, light=0.0, hue=0.0, sat=0.0, young=0.15, bark=(0.30, 0.25, 0.19)):
    """A shoot of an oak in summer: a forking twig from the bottom middle, and at the end of every shoot a rosette
    of four to seven leaves (oaks bunch their leaves at the shoot tips), back leaves darker, front ones lighter, some
    young leaves a fresher yellow-green. light / hue / sat shift the whole painting (the crown's shade to its sun)."""
    rng = np.random.default_rng(seed)
    img = np.zeros((px, px, 4), np.float32)
    s = px / 512.0
    ends, twigs = [], []

    def shoot(x, y, a, L, r, depth):
        pts = [(x, y)]
        for _ in range(6):
            a += rng.normal(0, 0.12)
            x, y = x + math.sin(a) * L / 6, y - math.cos(a) * L / 6
            pts.append((x, y))
        twigs.append((pts, r))
        if depth < 2:
            for k in range(int(rng.integers(3, 5))):
                j = int(rng.integers(1, 6))
                sd = -1 if k % 2 else 1
                shoot(pts[j][0], pts[j][1], a + sd * rng.uniform(0.5, 1.15), L * rng.uniform(0.5, 0.7), r * 0.6,
                      depth + 1)
        ends.append((x, y, a))
        if depth >= 1:                                                  # a few leaves along the shoot too
            for j in (2, 4):
                ends.append((pts[j][0], pts[j][1], a + rng.choice((-1, 1)) * 1.1))
    shoot(0.5 * px + rng.normal(0, 10 * s), 0.99 * px, rng.normal(0, 0.15), 0.4 * px, 3.4, 0)
    leaves = []
    for (x, y, a) in ends:
        n = int(rng.integers(4, 7))
        for k in range(n):
            la = a + (k - (n - 1) / 2) * rng.uniform(0.45, 0.7) + rng.normal(0, 0.15)
            L = rng.uniform(56, 88) * s
            leaves.append((x, y, la, L, L * rng.uniform(0.48, 0.6), rng.uniform()))
    leaves.sort(key=lambda q: q[5])                                     # back (dark) to front (light)
    base = _hsv(OAK_GREEN, hue, sat, 0.0)
    for (x, y, la, L, W, depth) in leaves:
        sh = 0.68 + 0.5 * depth + light + 0.12 * (1 - y / px)
        if rng.uniform() < young:
            c = _hsv(np.array((0.36, 0.58, 0.10), np.float32), rng.normal(0, 0.015), rng.normal(0, 0.05), 0.0)
        else:
            c = _hsv(base, rng.normal(0, 0.02), rng.normal(0, 0.06), rng.normal(0, 0.035))
        # the twig shows through the rosette: the leaf lies along its own angle from the shoot's end
        _oak_leaf(img, x, y, la - math.pi / 2, L, W, np.clip(c * sh, 0, 1), s, rng)
    for pts, r in twigs:                                                # the twigs over the leaves' stalks
        _twig_line(img, pts, r, max(0.8, r * 0.45), bark, s)
    return np.clip(np.rint(img * 255), 0, 255).astype(np.uint8)


def photo_spray(path, px=512, light=0.0, warm=0.0, sat=0.0):
    """A cut-out from a PHOTOGRAPH of a sprig on a white ground (Bag End v13: ComfyUI Qwen-Image oak sprigs,
    textures/PROMPTS.txt): the white keyed out (and its spill taken off the leaf edges), cropped square round the
    sprig with its stem at the bottom middle, as oak_spray lays its twig. light scales the brightness (the crown's
    shade to its sun), warm shifts it towards yellow-green (young leaves in the sun), sat scales the colourfulness."""
    from PIL import Image
    im = np.asarray(Image.open(path).convert('RGB'), np.float32) / 255.0
    d = 1.0 - im.min(axis=2)                                            # how far from white
    a = np.clip((d - 0.07) / 0.16, 0.0, 1.0)
    a = a * a * (3 - 2 * a)
    rgb = np.where(a[..., None] > 0.01, (im - (1.0 - a[..., None])) / np.maximum(a[..., None], 0.01), 0.0)
    rgb = np.clip(rgb, 0.0, 1.0)
    ys, xs = np.nonzero(a > 0.5)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    foot = a[y1 - max(4, (y1 - y0) // 30):y1, x0:x1]                    # the stem's foot: its x
    fx = x0 + float((foot.sum(0) * np.arange(x1 - x0)).sum() / max(1e-6, foot.sum()))
    S = int(max(y1 - y0, 2 * max(fx - x0, x1 - fx)) * 1.03) + 2
    out = np.zeros((S, S, 4), np.float32)
    ox, oy = int(round(fx - S / 2)), y1 - S                             # the foot at the bottom middle
    sx0, sy0 = max(0, ox), max(0, oy)
    sx1, sy1 = min(im.shape[1], ox + S), min(im.shape[0], oy + S)
    out[sy0 - oy:sy1 - oy, sx0 - ox:sx1 - ox, :3] = rgb[sy0:sy1, sx0:sx1]
    out[sy0 - oy:sy1 - oy, sx0 - ox:sx1 - ox, 3] = a[sy0:sy1, sx0:sx1]
    c = out[..., :3] * (1.0 + light) + np.asarray((0.6, 0.35, -0.2)) * warm
    lum = (c @ np.asarray((0.3, 0.6, 0.1)))[..., None]
    out[..., :3] = np.clip(lum + (c - lum) * (1.0 + sat), 0, 1)
    w = out[..., 3:4]                                                   # no dark fringe when it is scaled down
    mean = (out[..., :3] * w).sum((0, 1)) / max(1e-6, w.sum())
    out[..., :3] = np.where(w > 0.01, out[..., :3], mean)
    img = Image.fromarray(np.rint(out * 255).astype(np.uint8), 'RGBA').resize((px, px), Image.LANCZOS)
    return np.asarray(img).copy()


GRASS_DARK = (0.04, 0.15, 0.02)
GRASS_MID = (0.13, 0.40, 0.05)
GRASS_TIP = (0.36, 0.66, 0.12)


def _blade(img, x0, h, bend, w0, col_base, col_mid, col_tip, s, px, rng, fold=True):
    """One blade of grass from the bottom edge: tapering, curving, darker at its foot, its lit half lighter than its
    shaded half (a folded blade), a pale midrib catching the light, a tip that may be a little straw-coloured."""
    steps = max(4, int(h * px / 1.3))
    lean = rng.choice((-1, 1)) if fold else 1
    for i in range(steps):
        t = i / (steps - 1)
        x = (x0 + bend * h * t * t) * px
        y = px - 1 - t * h * px
        r = max(0.55 * s, w0 * 0.5 * (1.0 - t) ** 0.8)
        col = (col_base * (1 - t) ** 2 + col_mid * 2 * t * (1 - t) + col_tip * t * t)
        g = int(r) + 2
        yy, xx = np.mgrid[-g:g + 1, -g:g + 1].astype(np.float32)
        fx, fy = x - int(x), y - int(y)
        dist = np.hypot(xx - fx, yy - fy)
        cov = np.clip(r - dist + 0.5, 0, 1)
        side = np.clip((xx - fx) * lean / max(r, 1e-3), -1, 1)          # -1 shaded edge .. +1 lit edge
        sh = 0.86 + 0.22 * side
        rgb = col[None, None, :] * sh[..., None]
        rib = np.abs(xx - fx) < 0.5 * s
        rgb = np.where(rib[..., None] & (t < 0.85), np.minimum(1, rgb * 1.22 + 0.02), rgb)
        _over(img, np.clip(rgb, 0, 1), cov, int(x) - g, int(y) - g)


def meadow_tuft(seed, px=512, kind='meadow', light=0.0, n=None):
    """A tuft of Shire meadow grass, fewer and broader blades than grass_tuft (each readable), in a saturated summer
    green, the short ones in front and lighter, the tall ones behind; kinds: 'meadow', 'lush' (dense, deep green),
    'sunlit' (fresher, yellower tips), 'dry' (some straw blades), 'daisies', 'buttercups', 'clover' (trefoil leaves
    and white / pink heads among short grass), 'seeds' (flowering grass: drooping seed heads on fine stems)."""
    rng = np.random.default_rng(seed)
    img = np.zeros((px, px, 4), np.float32)
    s = px / 512.0
    nb = n or dict(meadow=110, lush=150, sunlit=100, dry=100, daisies=85, buttercups=85, clover=60, seeds=80)[kind]
    dark = np.array(GRASS_DARK, np.float32)
    mid = _hsv(np.array(GRASS_MID, np.float32), 0.0, 0.0, light)
    tip = np.array(GRASS_TIP, np.float32)
    if kind == 'lush':
        mid, tip = _hsv(mid, 0.01, 0.05, -0.06), _hsv(tip, 0.015, 0.05, -0.1)
    if kind == 'sunlit':
        mid, tip = _hsv(mid, -0.01, 0.0, 0.08), np.array((0.55, 0.76, 0.18), np.float32)
    blades = []
    for _ in range(nb):
        x0 = 0.5 + rng.normal(0, 0.17)
        if not 0.04 < x0 < 0.96:
            continue
        hh = rng.uniform(0.2, 1.0) ** 1.3 * 0.95 * (1.0 - 0.45 * abs(x0 - 0.5) * 2)
        if kind == 'clover':
            hh *= 0.6
        bend = rng.normal(0, 0.2) + (x0 - 0.5) * 0.7
        blades.append((hh, x0, bend, rng.uniform(9.0, 16.0) * s))
    blades.sort(key=lambda q: -q[0])                                    # tall ones behind
    for (hh, x0, bend, w0) in blades:
        dry = kind == 'dry' and rng.uniform() < 0.35 or rng.uniform() < 0.03
        c_mid = _hsv(mid, rng.normal(0, 0.015), rng.normal(0, 0.05), rng.normal(0, 0.05) + 0.12 * (1 - hh))
        c_tip = np.array((0.74, 0.68, 0.36), np.float32) if dry else _hsv(tip, rng.normal(0, 0.015), rng.normal(0, 0.05),
                                                                          rng.normal(0, 0.05))
        if dry:
            c_mid = c_mid * 0.6 + np.array((0.6, 0.56, 0.3), np.float32) * 0.4
        _blade(img, x0, hh, bend, w0, dark, c_mid, c_tip, s, px, rng)

    def disc(cx, cy, r, col, sq=1.0):
        g = int(r) + 2
        yy, xx = np.mgrid[-g:g + 1, -g:g + 1].astype(np.float32)
        cov = np.clip(r - np.hypot(xx, yy * sq) + 0.5, 0, 1)
        _over(img, np.asarray(col, np.float32), cov, int(cx) - g, int(cy) - g)
    if kind == 'seeds':                                                 # flowering grass
        for _ in range(int(rng.integers(5, 9))):
            x, top = rng.uniform(0.25, 0.75) * px, rng.uniform(0.05, 0.3) * px
            _twig_line(img, [(x, px - 1), (x + rng.normal(0, 8) * s, (px + top) / 2), (x + rng.normal(0, 14) * s, top)],
                       1.2, 0.8, (0.45, 0.55, 0.22), s)
            for k in range(18):
                a = rng.uniform(-0.7, 0.7)
                L = rng.uniform(10, 30) * s
                gx, gy = x + math.sin(a) * L, top + k * 4.2 * s + math.cos(a) * L * 0.4
                disc(gx, gy, 4.0 * s, _hsv(np.array((0.62, 0.55, 0.36), np.float32), rng.normal(0, 0.03),
                                           rng.normal(0, 0.05), rng.normal(0, 0.05)), sq=1.6)
    if kind in ('daisies', 'buttercups', 'clover'):
        nfl = dict(daisies=9, buttercups=10, clover=12)[kind]
        for k in range(nfl):
            x, y = rng.uniform(0.15, 0.85) * px, rng.uniform(0.3, 0.72) * px
            _twig_line(img, [(x, y), (x + rng.normal(0, 4) * s, px - 1)], 1.3, 1.1, GRASS_MID, s)
            if kind == 'clover':
                for a in (0.3, 2.4, 4.5):
                    disc(x + 10 * s * math.cos(a), y + 6 + 10 * s * math.sin(a), 8 * s,
                         _hsv(np.array((0.15, 0.38, 0.08), np.float32), 0, 0, rng.normal(0, 0.04)))
                hc = (0.95, 0.93, 0.92) if rng.uniform() < 0.6 else (0.86, 0.56, 0.66)
                disc(x, y - 12 * s, 9 * s, np.asarray(hc) * 0.82)
                for j in range(10):
                    disc(x + rng.normal(0, 4.5) * s, y - 12 * s + rng.normal(0, 4.5) * s, 2.6 * s, hc)
                continue
            if kind == 'daisies':
                for a in np.linspace(0, 2 * math.pi, 15)[:-1]:
                    disc(x + 14 * s * math.cos(a), y + 8.5 * s * math.sin(a), 5.6 * s, (0.97, 0.96, 0.93), sq=1.3)
                disc(x, y, 6.2 * s, (0.95, 0.74, 0.12))
                disc(x - 1.6 * s, y - 1.6 * s, 3.0 * s, (1.0, 0.88, 0.35))
            else:
                for a in np.linspace(0, 2 * math.pi, 6)[:-1]:
                    disc(x + 6 * s * math.cos(a), y + 4 * s * math.sin(a), 5.2 * s, (0.98, 0.84, 0.1))
                disc(x - 2 * s, y - 2 * s, 3.4 * s, (1.0, 0.96, 0.55))      # the glossy shine of a buttercup
                disc(x, y + 1.5 * s, 2.2 * s, (0.75, 0.55, 0.05))
    return np.clip(np.rint(img * 255), 0, 255).astype(np.uint8)


# ------------------------------------------------------------------------------------------- Rivendell (2026-12-02)
def _disc(img, x, y, r, col, sx=1.0, sy=1.0):
    """A soft elliptic dot (radius r, stretched sx/sy) of colour col at (x, y)."""
    g = int(r * max(sx, sy)) + 2
    yy, xx = np.mgrid[-g:g + 1, -g:g + 1].astype(np.float32)
    d = np.hypot((xx - (x - int(x))) / sx, (yy - (y - int(y))) / sy)
    cov = np.clip(r - d + 0.5, 0, 1)
    _over(img, np.clip(np.asarray(col, np.float32), 0, 1), cov, int(x) - g, int(y) - g)


def pine(seed, px=512, dark=(0.04, 0.08, 0.06), lit=(0.17, 0.26, 0.15), slim=1.0, light=0.0, rust=0.0):
    """A whole conifer of the valley's slopes (a Norway spruce / silver fir as in both Rivendell references), seen
    from the side: the straight stem, tiers of branches drooping and turning up at their tips, dense needle sprays
    painted as thousands of short strokes, dark inside, lit on the sun's side (upper left) and along the tier tops;
    the crown a narrow spire (slim < 1 narrower), the tip a single leader. rust: a few dry brown sprays."""
    rng = np.random.default_rng(seed)
    img = np.zeros((px, px, 4), np.float32)
    s = px / 512.0
    dark, lit = np.array(dark, np.float32), np.array(lit, np.float32)
    top, bot = 0.02 * px, 0.97 * px
    cx = 0.5 * px
    halfw = 0.30 * px * slim
    stem = np.array((0.24, 0.18, 0.13), np.float32)
    for y in np.arange(top + 0.06 * px, bot, 1.0):                       # the stem (shows between the tiers)
        t = (y - top) / (bot - top)
        _disc(img, cx + rng.normal(0, 0.2), y, (1.0 + 3.4 * t) * s, stem * (0.8 + 0.3 * rng.uniform()))
    strokes = []
    nt = int(rng.integers(26, 34))
    for i in range(nt):                                                   # tiers from the top down, overlapping
        t = (i + rng.uniform(0.0, 0.8)) / nt
        y0 = top + (bot - top) * (0.03 + 0.93 * t)
        L = halfw * (0.10 + 0.90 * t ** 0.8) * rng.uniform(0.75, 1.15)
        for side in (-1, 1):
            if rng.uniform() < 0.05 and t > 0.3:
                continue                                                  # a gap: the stem shows
            Lb = L * rng.uniform(0.75, 1.15)
            droop = rng.uniform(0.12, 0.38)
            n = int(Lb / (1.2 * s)) + 4
            thick0 = (0.10 + 0.07 * t) * px
            for j in range(n):
                u = j / (n - 1)
                x = cx + side * Lb * u
                y = y0 + Lb * (droop * u * u - 0.25 * u ** 4) + Lb * 0.05 * math.sin(u * 5 + i)
                # the needle spray hangs from the branch: a ragged band below it, thinning to the tip
                thick = thick0 * (0.85 * (1 - u) ** 0.7 + 0.25) * rng.uniform(0.7, 1.2)
                for _ in range(int(3 + 6 * (1 - u))):
                    dy = rng.uniform(-0.3, 1.0) * thick
                    xx = x + rng.normal(0, 3.0 * s) - side * abs(rng.normal(0, 4.0 * s)) * (dy / thick)
                    f = max(0.0, dy) / thick                      # 0 = the lit top of the spray .. 1 = its shaded skirt
                    lightness = (0.12 + 0.95 * (1 - f) ** 1.6 + 0.18 * (side < 0) + 0.15 * u
                                 + rng.normal(0, 0.08) + light)
                    strokes.append((-i, xx, y + dy, lightness, side))
    rng.shuffle(strokes)
    strokes.sort(key=lambda q: (q[0], q[3]))       # lower tiers first (the tier above hangs over them), dark first
    for (_, x, y, lv, side) in strokes:
        lv = float(np.clip(lv, 0.15, 1.3))
        col = dark + (lit - dark) * min(1.0, lv)
        col = _hsv(col, rng.normal(0, 0.012), rng.normal(0, 0.05), rng.normal(0, 0.02))
        if rust > 0 and rng.uniform() < rust:
            col = np.array((0.36, 0.22, 0.11), np.float32) * (0.7 + 0.5 * lv)
        r = rng.uniform(1.0, 1.7) * s
        _disc(img, x, y, r, col * (0.8 + 0.35 * min(1.0, lv)), sx=rng.uniform(2.2, 3.4), sy=0.7)
    for y in np.arange(top, top + 0.07 * px, 1.0):                         # the leader
        _disc(img, cx, y, 1.2 * s, lit * 0.9)
    return np.clip(np.rint(img * 255), 0, 255).astype(np.uint8)


AUTUMN_WARM = [np.array(c, np.float32) for c in ((0.86, 0.62, 0.16), (0.82, 0.46, 0.11), (0.66, 0.27, 0.09),
                                                  (0.90, 0.74, 0.27), (0.52, 0.48, 0.17), (0.74, 0.36, 0.12))]
#               gold, amber, rust, pale yellow, lingering olive, copper (beech, maple, birch of the valley in autumn)


def autumn_spray(seed, px=512, light=0.0, mix=(0.3, 0.25, 0.12, 0.18, 0.08, 0.07), n_scale=1.0,
                 bark=(0.27, 0.22, 0.17)):
    """A shoot of a broad-leaved tree of Rivendell in autumn (Frodo wakes there in late October): a forking twig from
    the bottom middle with oval, pointed beech-like leaves in gold, amber, rust and pale yellow (weights `mix` over
    AUTUMN_WARM), back leaves darker, front ones lighter; painted like oak_spray."""
    rng = np.random.default_rng(seed)
    img = np.zeros((px, px, 4), np.float32)
    s = px / 512.0
    ends, twigs = [], []
    w = np.array(mix, np.float64)
    w /= w.sum()

    def shoot(x, y, a, L, r, depth):
        pts = [(x, y)]
        for _ in range(6):
            a += rng.normal(0, 0.14)
            x, y = x + math.sin(a) * L / 6, y - math.cos(a) * L / 6
            pts.append((x, y))
        twigs.append((pts, r))
        if depth < 2:
            for k in range(int(rng.integers(3, 5))):
                j = int(rng.integers(1, 6))
                sd = -1 if k % 2 else 1
                shoot(pts[j][0], pts[j][1], a + sd * rng.uniform(0.5, 1.2), L * rng.uniform(0.5, 0.72), r * 0.6,
                      depth + 1)
        for j in range(1, 7):
            ends.append((pts[j][0], pts[j][1], a + rng.choice((-1, 1)) * rng.uniform(0.6, 1.3)))
        ends.append((x, y, a))
    shoot(0.5 * px + rng.normal(0, 10 * s), 0.99 * px, rng.normal(0, 0.15), 0.42 * px, 3.2, 0)
    leaves = []
    # each shoot's leaves share a colour family (a branch turns together), with leaf-to-leaf variation
    fam = {}
    for (x, y, a) in ends:
        key = (int(x // (60 * s)), int(y // (60 * s)))
        if key not in fam:
            fam[key] = int(rng.choice(len(AUTUMN_WARM), p=w))
        for k in range(int(rng.integers(2, 4) * n_scale)):
            la = a + rng.normal(0, 0.5)
            L = rng.uniform(30, 52) * s
            leaves.append((x, y, la, L, L * rng.uniform(0.5, 0.62), rng.uniform(), fam[key]))
    leaves.sort(key=lambda q: q[5])
    for (x, y, la, L, W, depth, c_i) in leaves:
        sh = 0.62 + 0.52 * depth + light + 0.14 * (1 - y / px)
        base = AUTUMN_WARM[c_i] if rng.uniform() < 0.8 else AUTUMN_WARM[int(rng.choice(len(AUTUMN_WARM), p=w))]
        c = _hsv(base, rng.normal(0, 0.012), rng.normal(0, 0.06), rng.normal(0, 0.05))
        col = np.clip(c * sh, 0, 1)
        _leaf(img, x, y, la - math.pi / 2, L, W, col, np.clip(col * 0.8, 0, 1), s)
    for pts, r in twigs:
        _twig_line(img, pts, r, max(0.8, r * 0.45), bark, s)
    return np.clip(np.rint(img * 255), 0, 255).astype(np.uint8)


def _stroke(img, pts, r, col, s):
    """A line through pts (pixels) of radius r*s, anti-aliased."""
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        L = int(math.hypot(x1 - x0, y1 - y0) * 1.5) + 1
        for t in np.linspace(0, 1, max(2, L)):
            _disc(img, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r * s, col)


def _ivory(v):
    """The pale, warm stone / white-painted wood of Rivendell's ornament, at lightness v."""
    return np.clip(np.array((0.93, 0.88, 0.76), np.float32) * v, 0, 1)


def elf_railing(seed=0, px=512, stretch=1.8):
    """One bay of an elven balustrade (the films' Art Nouveau railings): a moulded top rail and a plinth rail, posts
    at both ends and between two bays, each bay filled by a pointed arch of thin curved bars springing from the posts,
    a leaf-shaped tracery inside, and slim balusters. Painted to be STRETCHED `stretch` times wider on its card
    (cards are ~1.8 x 1 units), so shapes are drawn narrower; shade: lit top edges, shaded undersides."""
    img = np.zeros((px, px, 4), np.float32)
    s = px / 512.0
    k = 1.0 / stretch

    def X(u):                     # u in card units across (0..stretch) -> pixels
        return u * k * px
    H = px
    # rails
    for (y0, y1, v) in ((0.0, 0.10, 1.05), (0.10, 0.13, 0.75), (0.90, 1.0, 0.85)):
        yy = slice(int(y0 * H), int(y1 * H))
        img[yy, :, :3] = _ivory(v)
        img[yy, :, 3] = 1.0
    for x in (0.0, stretch / 2, stretch):                                 # posts
        xx = X(x)
        for y in np.arange(0.1 * H, 0.9 * H, 1.0):
            _disc(img, min(px - 4, max(3, xx)), y, 5.5, _ivory(0.92 if x < stretch else 0.8), sx=1.0, sy=1.0)
    for b in range(2):
        x0, x1 = b * stretch / 2, (b + 1) * stretch / 2
        xm = (x0 + x1) / 2
        hw = (x1 - x0) / 2
        # the pointed arch of two curved bars
        for sgn in (-1, 1):
            pts = []
            for i in range(25):
                t = i / 24
                u = xm + sgn * hw * (1 - t) ** 0.6 * 0.92
                v = 0.88 - 0.68 * math.sin(t * math.pi / 2) ** 0.9
                pts.append((X(u), v * H))
            _stroke(img, pts, 2.6, _ivory(0.95), s)
        # tracery: a leaf (vesica) under the arch's point, and a ring
        for sgn in (-1, 1):
            pts = [(X(xm + sgn * hw * 0.32 * math.sin(math.pi * i / 16)), (0.28 + 0.42 * i / 16) * H)
                   for i in range(17)]
            _stroke(img, pts, 2.0, _ivory(0.85), s)
        cxp, cyp, rr = X(xm), 0.76 * H, 0.06 * H
        _stroke(img, [(cxp + rr * math.cos(2 * math.pi * i / 24), cyp + rr * math.sin(2 * math.pi * i / 24))
                      for i in range(25)], 1.8, _ivory(0.85), s)
        for u in (x0 + hw * 0.35, x1 - hw * 0.35):                       # slim balusters at the arch's flanks
            _stroke(img, [(X(u), 0.55 * H), (X(u), 0.9 * H)], 1.6, _ivory(0.8), s)
    return np.clip(np.rint(img * 255), 0, 255).astype(np.uint8)


def elf_lattice(seed=0, px=512, glow=False):
    """The open tracery that fills the films' arches (the Rivendell arcade, the pavilion's bays): a round-headed
    frame, three slender mullions that branch at the top into interlacing curves (like tree limbs), a ring of leaves
    round a roundel, and fine diagonal glazing bars between. glow: the panes faintly lit (unused for now)."""
    rng = np.random.default_rng(seed)
    img = np.zeros((px, px, 4), np.float32)
    s = px / 512.0
    W = px
    cx = W / 2
    spring = 0.42 * W                       # where the round head starts (from the top)
    R = 0.47 * W

    def head(t):                           # the frame's outline: t in 0..1 left foot -> over the top -> right foot
        if t < 0.25:
            return (cx - R, W * 0.99 - (W * 0.99 - spring) * (t / 0.25))
        if t > 0.75:
            return (cx + R, spring + (W * 0.99 - spring) * ((t - 0.75) / 0.25))
        a = math.pi * (1 - (t - 0.25) / 0.5)
        return (cx + R * math.cos(a), spring - R * math.sin(a) * 0.82)
    _stroke(img, [head(i / 120) for i in range(121)], 7.0, _ivory(1.0), s)
    for m in (-1, 0, 1):                                                  # mullions branching into curves
        x0 = cx + m * R * 0.5
        _stroke(img, [(x0, W * 0.99), (x0, spring + 0.05 * W)], 3.4, _ivory(0.92), s)
        for sgn in (-1, 1):
            pts = []
            for i in range(30):
                t = i / 29
                pts.append((x0 + sgn * R * 0.5 * math.sin(t * math.pi / 2) * 1.02,
                            spring + 0.05 * W - (spring - 0.07 * W) * math.sin(t * math.pi / 2) ** 0.8 * 0.9))
            _stroke(img, pts, 2.2, _ivory(0.88), s)
    rr = 0.13 * W                                                         # the roundel with a ring of leaves
    cy = spring - 0.12 * W
    _stroke(img, [(cx + rr * math.cos(2 * math.pi * i / 40), cy + rr * math.sin(2 * math.pi * i / 40))
                  for i in range(41)], 2.6, _ivory(0.95), s)
    for i in range(8):
        a = 2 * math.pi * i / 8
        pts = [(cx + (rr * 0.25 + rr * 0.7 * t) * math.cos(a + 0.35 * math.sin(math.pi * t)),
                cy + (rr * 0.25 + rr * 0.7 * t) * math.sin(a + 0.35 * math.sin(math.pi * t))) for t in np.linspace(0, 1, 10)]
        _stroke(img, pts, 1.7, _ivory(0.85), s)
    for y in np.arange(spring + 0.08 * W, W * 0.98, 0.13 * W):           # a transom bar or two
        _stroke(img, [(cx - R, y), (cx + R, y)], 1.4, _ivory(0.8), s)
    del rng
    return np.clip(np.rint(img * 255), 0, 255).astype(np.uint8)
