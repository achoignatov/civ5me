"""High Elves loading-screen wallpaper: Rivendell in its gorge at the golden hour of an autumn evening (Cycles).

  blender -b --factory-startup -P tools/splash/elves.py -- [--res 960] [--samples 32] [--out build/splash/e1]
          [--detail 1.0] [--novol]

Writes <out>_rgb.exr (linear), <out>_z.exr (depth), <out>_meta.json; tools/splash/post.py (with the same base) turns
them into <out>_final.png and the DDS.

The scene (metres, the frame of the game's landmark: its front faces -y, the river runs along x):
  * THE LANDMARK ITSELF at full resolution: the great rock (the 650k-triangle SDF sculpt that the game model's
    texture is baked from), the valley-wall shoulder behind it with its three falls, and the elven buildings exactly
    as built for the game (tools/landmarks/models/rivendell.py), with real materials, lit windows and lanterns;
  * around it a Lauterbrunnen gorge (Tolkien's model for Rivendell): sheer walls of ~280 m streaked with ribbon falls,
    pine forest on the talus and on the rims, the Bruinen winding along the floor, autumn woods by the river;
  * the valley opens east towards the Misty Mountains; the sun sets low at the valley's end, behind golden haze
    and mist (the post-process adds aerial perspective, glow and rays).
Composition: the house on the left third, the sun on the right, the middle/right band (the game's info panel covers
screen x 0.49-0.67, y 0.28-0.70) kept to valley haze and wall.
"""
import os, sys, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [HERE, os.path.join(ROOT, 'tools', 'landmarks'), os.path.join(ROOT, 'tools', 'landmarks', 'models'),
                os.path.join(ROOT, 'tools', 'capitals')]
sys.path.append(os.path.join(ROOT, 'build', 'venv', 'lib', 'python%d.%d' % sys.version_info[:2], 'site-packages'))
import numpy as np
import bpy
from mathutils import Vector, Euler
import splashlib as SL
from splashlib import fbm, ridged, smoothstep, NB, rgb, ramp, noise, attr, mesh_obj, set_attr

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def arg(name, default):
    return type(default)(ARGS[ARGS.index(name) + 1]) if name in ARGS else default


RES_X = arg('--res', 960)
RES_Y = RES_X * 9 // 16
SAMPLES = arg('--samples', 32)
OUT = os.path.join(ROOT, arg('--out', 'build/splash/e1'))
DETAIL = arg('--detail', 1.0)
VOLUME = '--novol' not in ARGS

# --------------------------------------------------------------------------- layout
CAM = Vector((-196.0, -138.0, 86.0))
CAM_AZ = math.radians(74.0)              # compass-style: from +y towards +x
CAM_PITCH = math.radians(-7.0)
LENS = 32.0
SUN_AZ = math.radians(90.0)
SUN_EL = math.radians(8.0)
SUN_DIR = Vector((math.sin(SUN_AZ) * math.cos(SUN_EL), math.cos(SUN_AZ) * math.cos(SUN_EL), math.sin(SUN_EL)))
X_END = 3400.0                           # where the gorge ends and the mountains rise


def view_dir():
    return Vector((math.sin(CAM_AZ) * math.cos(CAM_PITCH), math.cos(CAM_AZ) * math.cos(CAM_PITCH), math.sin(CAM_PITCH)))


# --------------------------------------------------------------------------- the gorge (numpy)
def y_north(x):
    x = np.asarray(x, float)
    return 76.0 + 9.0 * np.sin(x / 150.0) + 7.0 * fbm(x / 70.0, 3.1, 3, 11) + 0.004 * np.maximum(x, 0)


def h_north(x):
    x = np.asarray(x, float)
    return 232.0 + 50.0 * fbm(x / 260.0, 1.7, 3, 12) + 22.0 * fbm(x / 60.0, 4.2, 2, 13)


def y_south(x):
    x = np.asarray(x, float)
    return -360.0 + 10.0 * np.sin(x / 190.0 + 1.0) + 7.0 * fbm(x / 80.0, 7.7, 3, 14) + 0.012 * np.maximum(x, 0)


def h_south(x):
    x = np.asarray(x, float)
    return (255.0 - 60.0 * smoothstep(600.0, 2200.0, x)) + 50.0 * fbm(x / 300.0, 2.9, 3, 15) + 22.0 * fbm(x / 70.0, 5.5, 2, 16)


def river_line(x):
    """The Bruinen: the landmark's own line along the rock, then out into the middle of the valley eastwards."""
    import rivendell as R
    x = np.asarray(x, float)
    near = R.river_y(np.clip(x, -40.0, 40.0))
    far = -150.0 + 35.0 * np.sin(x / 260.0 + 0.4) + 12.0 * np.sin(x / 83.0)
    t = smoothstep(25.0, 260.0, x)
    w = smoothstep(-40.0, -160.0, x)
    west = -40.0 + 10.0 * np.sin(x / 60.0)
    return near * (1 - t) * (1 - w) + far * t + west * w


ROCK_NOFADE = {}


def rock_band(x, y):
    """The landmark rock's own height field WITHOUT its hexagon fade (its talus and bank go on past the tile edge),
    used round the sculpt to bury the hexagon's cut edges."""
    import rivendell as R
    if not ROCK_NOFADE:
        ROCK_NOFADE['hex'] = R.HEX
    R.HEX = 1e6
    try:
        h = R.rock_h(x, y)
    finally:
        R.HEX = ROCK_NOFADE['hex']
    return h


def ground(x, y):
    """Valley floor, talus at the walls' feet, the foreground knoll, the mountains at the valley's end."""
    import rivendell as R
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    yr = river_line(x)
    dy = y - yr
    g = 0.7 + 3.0 * (1 - np.exp(-(dy / 45.0) ** 2)) + 1.6 * fbm(x / 30.0, y / 30.0, 4, 21) + 6.0 * np.clip(
        fbm(x / 120.0, y / 120.0, 3, 22), 0, 1)
    g = np.maximum(g, 1.1)
    wr = 4.6 + 6.0 * smoothstep(0, 400, x)
    kr = smoothstep(wr * 1.5, wr * 0.7, np.abs(dy))                                 # the river's bed
    g = g * (1 - kr) - 0.9 * kr
    dn = y_north(x) - y
    ds = y - y_south(x)
    g = g + 62.0 * np.exp(-np.maximum(dn, 0) / 26.0) * (0.75 + 0.5 * fbm(x / 50.0, y / 50.0, 3, 23))
    g = g + 70.0 * np.exp(-np.maximum(ds, 0) / 28.0) * (0.75 + 0.5 * fbm(x / 50.0, y / 50.0, 3, 24))
    g = np.where((dn < -2.0) | (ds < -2.0), -40.0, g)                                # behind the walls: hidden
    # the knoll the viewer stands on (bottom right of the picture) and its slope down to the river
    kn = 78.0 * np.exp(-(((x + 158.0) / 30.0) ** 2 + ((y + 147.0) / 24.0) ** 2)) * (0.9 + 0.2 * fbm(x / 9.0, y / 9.0, 3, 25))
    kl = 66.0 * np.exp(-(((x + 178.0) / 22.0) ** 2 + ((y + 117.0) / 20.0) ** 2)) * (0.9 + 0.2 * fbm(x / 9.0, y / 9.0, 3, 26))
    g = np.maximum(g, np.maximum(kn, kl))
    # round the rock: its own talus and bank, past the tile's hexagon
    near = (np.abs(x) < 60) & (np.abs(y) < 60)
    if np.any(near):
        hd = np.maximum(np.abs(x), 0.5 * np.abs(x) + 0.8660254 * np.abs(y))
        rb = np.minimum(rock_band(x, y), 18.0) - 0.4
        band = smoothstep(R.HEX - 7.0, R.HEX - 2.0, hd)
        g = np.where(near & (band > 0), np.maximum(g, rb * band + g * (1 - band)), g)
    # the mountains at the valley's end: ridges either side of a saddle where the sun goes down
    m = smoothstep(X_END - 900.0, X_END + 2500.0, x)
    sad = np.exp(-((y + 120.0) / (700.0 + 0.12 * np.maximum(x - X_END, 0))) ** 2)
    rid = ridged(x / 900.0, y / 900.0, 6, 31)
    mount = (450.0 + 2400.0 * rid ** 1.3) * (1 - 0.93 * sad) * m + 220.0 * m
    return np.maximum(g, np.where(m > 0.01, mount, -100.0))


# --------------------------------------------------------------------------- materials
MATS = {}


def M(name):
    return MATS[name]


def mat(name):
    m, nb = SL.new_material(name)
    MATS[name] = m
    return m, nb


def principled(nb, col, rough=0.8, spec=0.4, normal=None, sub=None):
    bs = nb.n('ShaderNodeBsdfPrincipled', i_Roughness=rough)
    bs.inputs['Specular IOR Level'].default_value = spec
    if isinstance(col, tuple):
        bs.inputs['Base Color'].default_value = col
    else:
        nb.l(col, bs.inputs['Base Color'])
    if normal is not None:
        nb.l(normal, bs.inputs['Normal'])
    return bs


def bump(nb, height, strength=0.4, dist=0.1):
    bp = nb.n('ShaderNodeBump', i_Strength=strength, i_Distance=dist)
    nb.l(height, bp.inputs['Height'])
    return bp.outputs['Normal']


def rock_material(name, base, scale=1.0, moss=0.62, streak=True):
    """Granite of the gorge: grey warmed by lichen, dark water streaks down the faces, moss and grass on every
    ledge, a strong bump from fluted noise."""
    m, nb = mat(name)
    geo = nb.n('ShaderNodeNewGeometry')
    pos = geo.outputs['Position']
    tc = nb.n('ShaderNodeMapping', i_Scale=(1.0 * scale, 1.0 * scale, 0.25 * scale))
    nb.l(pos, tc.inputs['Vector'])
    big = noise(nb, pos, 0.012 / scale, 5)
    mid = noise(nb, pos, 0.09 / scale, 6)
    fine = noise(nb, pos, 1.3 / scale, 8, 0.6)
    vstreak = noise(nb, tc.outputs['Vector'], 0.25, 4)
    vor = nb.n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE', i_Scale=0.35 / scale)
    nb.l(tc.outputs['Vector'], vor.inputs['Vector'])
    c = ramp(nb, base, big.outputs['Fac'])
    lic = ramp(nb, [(0.45, (0, 0, 0, 1)), (0.7, (1, 1, 1, 1))], mid.outputs['Fac'])
    col = nb.mix(nb.math('MULTIPLY', lic.outputs['Color'], 0.35), c.outputs['Color'], rgb('#8c7a52'))
    if streak:
        st = ramp(nb, [(0.35, (1, 1, 1, 1)), (0.62, (0.45, 0.43, 0.4, 1))], vstreak.outputs['Fac'])
        mm = nb.n('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY', i_Factor=1.0)
        nb.l(col, mm.inputs[6]); nb.l(st.outputs['Color'], mm.inputs[7])
        col = mm.outputs[2]
    crack = nb.maprange(vor.outputs['Distance'], 0.0, 0.05, 0.84, 1.0)
    mc = nb.n('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY', i_Factor=1.0)
    nb.l(col, mc.inputs[6]); nb.l(nb.n('ShaderNodeCombineColor').outputs[0], mc.inputs[7])
    cc = mc.inputs[7].links[0].from_node
    for i in range(3):
        nb.l(crack, cc.inputs[i])
    col = mc.outputs[2]
    # moss / grass on flat ground, warm-dry in places (autumn)
    sep = nb.n('ShaderNodeSeparateXYZ'); nb.l(geo.outputs['Normal'], sep.inputs[0])
    flat = nb.maprange(nb.math('ADD', sep.outputs['Z'], nb.math('MULTIPLY', fine.outputs['Fac'], 0.25)), moss, moss + 0.14)
    mossc = ramp(nb, [(0.3, '#1f2e12'), (0.55, '#3a4a1a'), (0.75, '#6d6424'), (0.9, '#8a5a22')], mid.outputs['Fac'])
    col = nb.mix(flat, col, mossc.outputs['Color'])
    hgt = nb.math('ADD', nb.math('MULTIPLY', fine.outputs['Fac'], 0.4), nb.math('MULTIPLY', crack, 0.6))
    bs = principled(nb, col, 0.88, 0.3, bump(nb, hgt, 0.55, 0.25))
    nb.l(bs.outputs[0], nb.out.inputs['Surface'])
    return m


def make_materials():
    rock_material('rock', [(0.25, '#46443f'), (0.5, '#736d62'), (0.78, '#9a917f')], 0.6)
    rock_material('cliff', [(0.2, '#3a3a38'), (0.5, '#6a655c'), (0.8, '#958a76')], 1.6, moss=0.55)
    # valley floor: autumn meadow, forest floor, gravel by the river
    m, nb = mat('floor')
    geo = nb.n('ShaderNodeNewGeometry'); pos = geo.outputs['Position']
    big = noise(nb, pos, 0.02, 5); mid = noise(nb, pos, 0.2, 6); fine = noise(nb, pos, 3.0, 8)
    g = ramp(nb, [(0.3, '#2c3a14'), (0.5, '#4d5a1e'), (0.7, '#7d7428'), (0.85, '#8e6426')], big.outputs['Fac'])
    leafl = ramp(nb, [(0.4, (0, 0, 0, 1)), (0.65, (1, 1, 1, 1))], mid.outputs['Fac'])
    col = nb.mix(nb.math('MULTIPLY', leafl.outputs['Color'], 0.45), g.outputs['Color'], rgb('#7a4a1c'))
    sep = nb.n('ShaderNodeSeparateXYZ'); nb.l(geo.outputs['Normal'], sep.inputs[0])
    steep = nb.maprange(sep.outputs['Z'], 0.8, 0.6)
    col = nb.mix(steep, col, rgb('#5c574c'))
    bs = principled(nb, col, 0.92, 0.3, bump(nb, fine.outputs['Fac'], 0.3, 0.05))
    nb.l(bs.outputs[0], nb.out.inputs['Surface'])
    # far mountains: rock, snow by height and flatness, cool
    m, nb = mat('mountain')
    geo = nb.n('ShaderNodeNewGeometry'); pos = geo.outputs['Position']
    sep = nb.n('ShaderNodeSeparateXYZ'); nb.l(pos, sep.inputs[0])
    sepn = nb.n('ShaderNodeSeparateXYZ'); nb.l(geo.outputs['Normal'], sepn.inputs[0])
    nz = noise(nb, pos, 0.003, 6)
    hz = nb.math('ADD', sep.outputs['Z'], nb.math('MULTIPLY', nz.outputs['Fac'], 600.0))
    snow = nb.math('MULTIPLY', nb.maprange(hz, 1100.0, 1500.0), nb.maprange(sepn.outputs['Z'], 0.45, 0.62))
    rk = ramp(nb, [(0.3, '#3d3d40'), (0.7, '#6e6a66')], noise(nb, pos, 0.02, 6).outputs['Fac'])
    forest = nb.maprange(hz, 900.0, 700.0)
    col = nb.mix(forest, rk.outputs['Color'], rgb('#26301a'))
    col = nb.mix(snow, col, rgb('#e9edf2'))
    bs = principled(nb, col, 0.75, 0.4, bump(nb, noise(nb, pos, 0.05, 6).outputs['Fac'], 0.5, 2.0))
    nb.l(bs.outputs[0], nb.out.inputs['Surface'])
    # water: dark, glossy, rippled
    m, nb = mat('water')
    geo = nb.n('ShaderNodeNewGeometry'); pos = geo.outputs['Position']
    mp = nb.n('ShaderNodeMapping', i_Scale=(0.15, 1.0, 1.0)); nb.l(pos, mp.inputs['Vector'])
    rip = noise(nb, mp.outputs['Vector'], 1.2, 6)
    bs = principled(nb, rgb('#0e1616'), 0.38, 0.035, bump(nb, rip.outputs['Fac'], 0.15, 0.05))
    nb.l(bs.outputs[0], nb.out.inputs['Surface'])
    # the elven buildings
    def simple(name, col, rough, spec=0.4, metal=0.0, nscale=1.0, var=0.12, bmp=0.15, emit=None):
        m, nb = mat(name)
        geo = nb.n('ShaderNodeNewGeometry'); pos = geo.outputs['Position']
        n1 = noise(nb, pos, 2.5 * nscale, 6)
        c = rgb(col)
        dark = tuple(v * (1 - var) for v in c[:3]) + (1.0,)
        light = tuple(min(1.0, v * (1 + var)) for v in c[:3]) + (1.0,)
        cr = ramp(nb, [(0.3, dark), (0.7, light)], n1.outputs['Fac'])
        bs = principled(nb, cr.outputs['Color'], rough, spec, bump(nb, n1.outputs['Fac'], bmp, 0.02))
        bs.inputs['Metallic'].default_value = metal
        if emit:
            em = nb.n('ShaderNodeEmission', i_Strength=emit[1], i_Color=rgb(emit[0]))
            ad = nb.n('ShaderNodeAddShader'); nb.l(bs.outputs[0], ad.inputs[0]); nb.l(em.outputs[0], ad.inputs[1])
            nb.l(ad.outputs[0], nb.out.inputs['Surface'])
        else:
            nb.l(bs.outputs[0], nb.out.inputs['Surface'])
        return m
    simple('wall', '#e6dbc0', 0.62, 0.45, var=0.08)
    simple('stone', '#a89e88', 0.8, 0.35, var=0.18, bmp=0.3)
    simple('pave', '#b7aa8e', 0.75, 0.35, var=0.15)
    simple('trim', '#7a5a38', 0.5, 0.5, var=0.15, nscale=4.0)
    simple('ivory', '#efe6cf', 0.45, 0.5, var=0.05)
    simple('bronze', '#b08a4a', 0.32, 0.6, metal=0.85, var=0.1)
    simple('bed', '#3c3a33', 0.4, 0.5)
    simple('dark', '#1a1714', 0.8)
    simple('glass', '#7d969e', 0.08, 0.9, var=0.05)
    simple('lawn', '#5a5e2a', 0.9, 0.3, var=0.35, nscale=0.5, bmp=0.3)
    simple('bark', '#4a4038', 0.85, 0.3, var=0.2, nscale=3.0, bmp=0.5)
    # roofs: green-grey shingles in courses
    m, nb = mat('roof')
    geo = nb.n('ShaderNodeNewGeometry'); pos = geo.outputs['Position']
    sep = nb.n('ShaderNodeSeparateXYZ'); nb.l(pos, sep.inputs[0])
    course = nb.math('FRACT', nb.math('MULTIPLY', sep.outputs['Z'], 3.2))
    n1 = noise(nb, pos, 1.4, 6)
    cr = ramp(nb, [(0.2, '#3f4c33'), (0.55, '#5c6b47'), (0.85, '#7a7f52')], n1.outputs['Fac'])
    shade = nb.maprange(course, 0.0, 0.25, 0.6, 1.0)
    cc = nb.n('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY', i_Factor=1.0)
    nb.l(cr.outputs['Color'], cc.inputs[6])
    comb = nb.n('ShaderNodeCombineColor')
    for i in range(3):
        nb.l(shade, comb.inputs[i])
    nb.l(comb.outputs[0], cc.inputs[7])
    bs = principled(nb, cc.outputs[2], 0.55, 0.45, bump(nb, nb.math('ADD', course, nb.math('MULTIPLY', n1.outputs['Fac'], 0.5)),
                                                            0.35, 0.03))
    nb.l(bs.outputs[0], nb.out.inputs['Surface'])
    # window light: warm, a little uneven (curtains, lamps deep inside)
    for name, col, strength in (('lit', '#ffbe6a', 14.0), ('lamp', '#ffd89a', 40.0)):
        m, nb = mat(name)
        geo = nb.n('ShaderNodeNewGeometry')
        n1 = noise(nb, geo.outputs['Position'], 3.0, 3)
        k = nb.maprange(n1.outputs['Fac'], 0.3, 0.7, 0.55, 1.15)
        em = nb.n('ShaderNodeEmission', i_Color=rgb(col))
        nb.l(nb.math('MULTIPLY', k, strength), em.inputs['Strength'])
        nb.l(em.outputs[0], nb.out.inputs['Surface'])
    # foliage (per-leaf brightness 'lv' -> colour ramp; translucent so the low sun glows through)
    LEAVES = {'needle': [(0.0, '#0d1a10'), (0.55, '#1c2e1a'), (1.0, '#3a4a26')],
              'gold': [(0.0, '#5a4a12'), (0.5, '#b8861e'), (1.0, '#f0c040')],
              'amber': [(0.0, '#5a2e0e'), (0.5, '#b8601a'), (1.0, '#e8962c')],
              'rust': [(0.0, '#3e1a0a'), (0.5, '#8e3412'), (1.0, '#c85a1e')],
              'birch': [(0.0, '#6a6018'), (0.5, '#c8aa30'), (1.0, '#f4dc6a')],
              'olive': [(0.0, '#2c3410'), (0.5, '#5a6420'), (1.0, '#9a8a30')]}
    for nm, stops in LEAVES.items():
        m, nb = mat('leaf_' + nm)
        lv = attr(nb, 'lv')
        col = ramp(nb, stops, lv.outputs['Fac'])
        bs = principled(nb, col.outputs['Color'], 0.55, 0.35)
        tr = nb.n('ShaderNodeBsdfTranslucent')
        tc = nb.n('ShaderNodeHueSaturation', i_Saturation=1.05, i_Value=1.15 if nm != 'needle' else 0.8)
        nb.l(col.outputs['Color'], tc.inputs['Color']); nb.l(tc.outputs['Color'], tr.inputs['Color'])
        mx = nb.n('ShaderNodeMixShader', i_Fac=0.38 if nm != 'needle' else 0.15)
        nb.l(bs.outputs[0], mx.inputs[1]); nb.l(tr.outputs[0], mx.inputs[2])
        nb.l(mx.outputs[0], nb.out.inputs['Surface'])
    # grass blades
    m, nb = mat('grass')
    t = attr(nb, 't')
    pos = nb.n('ShaderNodeNewGeometry').outputs['Position']
    var = noise(nb, pos, 0.08, 3)
    base = ramp(nb, [(0.2, '#2a3812'), (0.5, '#5a6020'), (0.8, '#a08a3a')], var.outputs['Fac'])
    col = nb.mix(t.outputs['Fac'], rgb('#1a240c'), base.outputs['Color'])
    bs = principled(nb, col, 0.6, 0.35)
    tr = nb.n('ShaderNodeBsdfTranslucent'); nb.l(col, tr.inputs['Color'])
    mx = nb.n('ShaderNodeMixShader', i_Fac=0.35)
    nb.l(bs.outputs[0], mx.inputs[1]); nb.l(tr.outputs[0], mx.inputs[2])
    nb.l(mx.outputs[0], nb.out.inputs['Surface'])
    # falling water: streaks of white water running down (object 'flow' coordinate), see-through between them,
    # glowing a little where the low sun shines through the spray
    def water_mat(name, streaky):
        m, nb = mat(name)
        fl = attr(nb, 'flow'); ac = attr(nb, 'across'); ed = attr(nb, 'edge'); en = attr(nb, 'ends')
        dn = attr(nb, 'down')
        vec = nb.n('ShaderNodeCombineXYZ')
        nb.l(nb.math('MULTIPLY', ac.outputs['Fac'], 7.5 if streaky else 1.2), vec.inputs[0])
        nb.l(nb.math('MULTIPLY', fl.outputs['Fac'], 0.035 if streaky else 0.02), vec.inputs[1])
        st = noise(nb, vec.outputs['Vector'], 1.0, 8, 0.62)
        if streaky:     # threads of white water, thinning and breaking up as they fall
            thr = nb.maprange(nb.math('SUBTRACT', st.outputs['Fac'], nb.math('MULTIPLY', dn.outputs['Fac'], 0.08)), 0.5, 0.72)
            a = nb.math('ADD', nb.math('MULTIPLY', thr, 0.9), 0.12)
            a = nb.math('MULTIPLY', a, nb.math('POWER', ed.outputs['Fac'], 1.4))
            a = nb.math('MULTIPLY', a, nb.math('SUBTRACT', 1.0, nb.math('MULTIPLY', dn.outputs['Fac'], 0.35)))
        else:           # the veil of spray round a fall, thickening towards its foot
            a = nb.math('MULTIPLY', nb.maprange(st.outputs['Fac'], 0.3, 0.8, 0.3, 1.0),
                        nb.math('MULTIPLY', nb.math('POWER', ed.outputs['Fac'], 2.0),
                                nb.math('ADD', 0.08, nb.math('POWER', dn.outputs['Fac'], 1.6))))
            a = nb.math('MULTIPLY', a, 0.42)
        a = nb.math('MULTIPLY', a, en.outputs['Fac'])
        a = nb.math('MINIMUM', a, 0.95)
        wcol = rgb('#f2f5f6')
        tr = nb.n('ShaderNodeBsdfTranslucent', i_Color=wcol)
        df = nb.n('ShaderNodeBsdfDiffuse', i_Color=wcol)
        em = nb.n('ShaderNodeEmission', i_Color=rgb('#eef0f0'), i_Strength=0.35 if streaky else 0.2)
        ad = nb.n('ShaderNodeAddShader'); mx0 = nb.n('ShaderNodeMixShader', i_Fac=0.5)
        nb.l(tr.outputs[0], mx0.inputs[1]); nb.l(df.outputs[0], mx0.inputs[2])
        nb.l(mx0.outputs[0], ad.inputs[0]); nb.l(em.outputs[0], ad.inputs[1])
        tp = nb.n('ShaderNodeBsdfTransparent')
        mx = nb.n('ShaderNodeMixShader'); nb.l(a, mx.inputs[0])
        nb.l(tp.outputs[0], mx.inputs[1]); nb.l(ad.outputs[0], mx.inputs[2])
        nb.l(mx.outputs[0], nb.out.inputs['Surface'])
    water_mat('fall', True)
    water_mat('veil', False)
    # cut-out sprites of the landmark (railings, lattice, creeper) are made in sprite_material()


def sprite_material(name, img):
    """A cut-out card material from a sprites.* painting (RGBA uint8, top row first)."""
    if name in MATS:
        return MATS[name]
    h_, w_ = img.shape[:2]
    im = bpy.data.images.new('spr_' + name, w_, h_, alpha=True)
    px = np.flipud(img).astype(np.float32) / 255.0
    rgbl = np.where(px[..., :3] <= 0.04045, px[..., :3] / 12.92, ((px[..., :3] + 0.055) / 1.055) ** 2.4)
    px[..., :3] = rgbl
    im.pixels.foreach_set(px.ravel())
    im.colorspace_settings.name = 'Linear Rec.709' if 'Linear Rec.709' in [c.identifier for c in
                                                                          im.colorspace_settings.bl_rna.properties['name'].enum_items] else 'Non-Color'
    m, nb = mat(name)
    tx = nb.n('ShaderNodeTexImage'); tx.image = im; tx.interpolation = 'Cubic'
    bs = principled(nb, tx.outputs['Color'], 0.6, 0.4)
    tp = nb.n('ShaderNodeBsdfTransparent')
    mx = nb.n('ShaderNodeMixShader')
    nb.l(nb.maprange(tx.outputs['Alpha'], 0.45, 0.55), mx.inputs[0])
    nb.l(tp.outputs[0], mx.inputs[1]); nb.l(bs.outputs[0], mx.inputs[2])
    nb.l(mx.outputs[0], nb.out.inputs['Surface'])
    return m


# --------------------------------------------------------------------------- the landmark at full resolution
def builder_obj(name, b, extra_v=None):
    """A blib.Builder's geometry as a Blender object with this scene's materials (names as in the landmark's
    palette; sprite cards get their own image materials and their 0..1 UVs)."""
    import blib
    V = np.asarray(b.verts, np.float64)
    F = [list(f) for f in b.faces]
    ob = mesh_obj(name, V, F, recalc=False)
    me = ob.data
    slots = []
    for nm in b.mat_names:
        p = blib.PALETTE.get(nm, {})
        if p.get('sprite') is not None:
            slots.append(sprite_material(nm, np.asarray(p['sprite'])))
        elif nm in MATS:
            slots.append(MATS[nm])
        else:
            slots.append(MATS['stone'])
    for m in slots:
        me.materials.append(m)
    me.polygons.foreach_set('material_index', np.asarray(b.fmat, np.int32))
    me.polygons.foreach_set('use_smooth', np.asarray(b.fsmooth, bool))
    su = getattr(b, 'sprite_uv', {})
    if su:
        uv = me.uv_layers.new(name='UVMap')
        for fi, uvs in su.items():
            poly = me.polygons[fi]
            for k, li in enumerate(poly.loop_indices):
                uv.data[li].uv = uvs[k]
    return ob


def build_landmark():
    import blib
    import rivendell as R
    blib.SEG[0] = blib.FILL[0] = 1.0
    captured = []

    def capture(b, field, target_tris, mat_fn):
        import sdf
        v, t = field.mesh()
        v, t = sdf.drop_small(v, t, 300)
        v = sdf.smooth_mesh(v, t, 1, 0.5)
        captured.append((v, t))
    R._finish = capture
    orig_waters = R.waters

    def waters(b):                        # the stream on the rock and its pools (the river is the scene's own)
        cpts = [(float(R.chan_x(y)), y) for y in np.linspace(17.5, -12.0, 40)]
        R.flat_ribbon(b, 'water', cpts, [1.9 + 0.8 * math.exp(-((y - 15.5) / 2.5) ** 2) for _, y in cpts], R.PLAT - 1.4)
        R.POOLS[:] = [(p[-1][0], p[-1][1] + 0.4) for key, p, _, _ in R.falls() if key in ('west', 'eastw')]
        for (px_, py_) in R.POOLS:
            ring = [(px_ + 1.7 * math.cos(2 * math.pi * k / 12), py_ + 1.5 * math.sin(2 * math.pi * k / 12))
                    for k in range(12)]
            blib.prism(b, 'water', ring, R.PLAT - 1.4, 0.02)
    R.waters = waters
    b = blib.Builder(seed=1)
    R.build(b)
    rock_v, rock_t = captured[0]
    o = mesh_obj('rock', rock_v, rock_t.tolist(), recalc=False)
    o.data.materials.append(M('rock'))
    o.data.polygons.foreach_set('use_smooth', np.ones(len(o.data.polygons), bool))
    builder_obj('rock_bits', b)
    bc = blib.Builder(seed=2)
    R.build_cliff(bc)
    cv, ct = captured[1]
    o = mesh_obj('shoulder', cv, ct.tolist(), recalc=False)
    o.data.materials.append(M('cliff'))
    o.data.polygons.foreach_set('use_smooth', np.ones(len(o.data.polygons), bool))
    for nm, fn in (('house', R.build_house), ('east', R.build_east), ('arcade', R.build_arcade)):
        bb = blib.Builder(seed=3)
        fn(bb)
        builder_obj(nm, bb)
    R.waters = orig_waters
    print('landmark: rock %d tris, shoulder %d tris, %d windows, %d lamps' % (len(rock_t), len(ct), len(R.WINDOWS),
                                                                              len(R.LAMPS)))


# --------------------------------------------------------------------------- terrain meshes
def polar_ground():
    """The valley floor and the far mountains as one height field on a grid fanned out from the camera (its cells
    grow with the distance, so every cell covers a few pixels)."""
    nr = int(900 * min(1.0, DETAIL) + 100)
    na = int(1100 * min(1.0, DETAIL) + 100)
    r = 6.0 * (16000.0 / 6.0) ** (np.arange(nr) / (nr - 1))
    a = CAM_AZ + np.radians(np.linspace(-40.0, 40.0, na))
    R_, A = np.meshgrid(r, a, indexing='ij')
    X = CAM.x + R_ * np.sin(A)
    Y = CAM.y + R_ * np.cos(A)
    Z = ground(X, Y)
    V = np.stack([X, Y, Z], -1).reshape(-1, 3)
    F = SL.grid_faces(nr, na)
    keep = Z.reshape(-1)[F].max(1) > -39.0
    F = F[keep]
    o = mesh_obj('ground', V, F.tolist(), recalc=False)
    o.data.polygons.foreach_set('use_smooth', np.ones(len(o.data.polygons), bool))
    # far land is mountain; near land is valley floor
    o.data.materials.append(M('floor')); o.data.materials.append(M('mountain'))
    cen = V[F].mean(1)
    o.data.polygons.foreach_set('material_index', (cen[:, 0] > X_END - 300).astype(np.int32))
    return o


def wall_mesh(name, side):
    """A sheer valley wall as a SIDEWAYS height field: columns along x (spaced by the distance from the camera),
    rows up the face; the face recedes into the wall by fluted noise (vertical ribs, buttresses, ledges). Its top
    rolls back into the rim."""
    xs = [-260.0]
    while xs[-1] < X_END + 200:
        x = xs[-1]
        yb = float(y_north(x) if side > 0 else y_south(x))
        d = math.hypot(x - CAM.x, yb - CAM.y)
        xs.append(x + max(0.25, d * 0.0016 / max(0.4, DETAIL)))
    xs = np.array(xs)
    nz = int(340 * min(1.0, DETAIL) + 60)
    s = np.linspace(0.0, 1.14, nz)
    S, X = np.meshgrid(s, xs, indexing='ij')
    base = y_north(X) if side > 0 else y_south(X)
    H = h_north(X) if side > 0 else h_south(X)
    Z = -15.0 + S * (H + 15.0)
    top = S > 1.0
    k = np.clip((S - 1.0) / 0.14, 0, 1)
    zf = np.minimum(Z, H)
    rec = wall_recess(X, zf, side)
    Y = base + side * np.maximum(rec, 0.0)
    Y = np.where(top, Y + side * k * 160.0, Y)
    Z = np.where(top, H + k * 45.0 + 8.0 * fbm(X / 40.0, k * 3.0, 3, 51), Z)
    V = np.stack([X, Y, Z], -1).reshape(-1, 3)
    F = SL.grid_faces(nz, len(xs))
    if side < 0:
        F = F[:, ::-1]
    o = mesh_obj(name, V, F.tolist(), recalc=False)
    o.data.materials.append(M('cliff'))
    o.data.polygons.foreach_set('use_smooth', np.ones(len(o.data.polygons), bool))
    print(name, 'columns', len(xs), 'rows', nz)
    return o


def wall_recess(X, zf, side):
    return (7.0 * ridged(X / 8.0, zf / 75.0, 4, 41 + side) + 6.0 * (fbm(X / 45.0, zf / 38.0, 4, 43 + side) + 0.5)
            + 2.5 * (fbm(X / 11.0, zf / 9.0, 3, 47 + side) + 0.5)
            + 5.0 * smoothstep(0.55, 0.75, fbm(X / 90.0, zf / 14.0, 2, 49 + side) + 0.5))     # ledges, bands


def wall_face(side, x, z):
    """The face's outermost line at (x, z) (no recess)."""
    return float(y_north(x) if side > 0 else y_south(x))


# --------------------------------------------------------------------------- water
def ribbon(name, path, w0, w1, matname='fall', facing=None):
    """A strip of falling water along path (top first): attributes flow (distance from the top), across (0..1),
    edge (soft edges); its face turned towards the camera."""
    P = np.array(path, float)
    n = len(P)
    L = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    V, F, fl, ac, ed, en, dn = [], [], [], [], [], [], []
    K = 7
    for i in range(n):
        t = P[min(i + 1, n - 1)] - P[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        to_cam = np.array(CAM) - P[i]
        side = np.cross(t, to_cam); side /= np.linalg.norm(side)
        w = (w0 + (w1 - w0) * i / (n - 1)) / 2
        for k in range(K):
            u = k / (K - 1)
            V.append(P[i] + side * w * (2 * u - 1) + np.cross(side, t) * 0.25 * math.sin(u * math.pi))
            fl.append(L[i]); ac.append(u * w * 2); ed.append(math.sin(u * math.pi) ** 0.8)
            en.append(min(1.0, L[i] / 3.0) * min(1.0, (L[-1] - L[i]) / (0.18 * L[-1] + 1.0)) ** 0.7)
            dn.append(L[i] / L[-1])
    for i in range(n - 1):
        for k in range(K - 1):
            a = i * K + k
            F.append((a, a + 1, a + K + 1, a + K))
    o = mesh_obj(name, V, F, recalc=False)
    o.data.materials.append(M(matname))
    set_attr(o, 'flow', fl); set_attr(o, 'across', ac); set_attr(o, 'edge', ed); set_attr(o, 'ends', en); set_attr(o, 'down', dn)
    o.data.polygons.foreach_set('use_smooth', np.ones(len(o.data.polygons), bool))
    return o


WALL_FALLS = [(1, 140.0, 6.0, None), (1, 300.0, 9.0, None), (1, 520.0, 7.0, None), (1, 920.0, 12.0, None),
              (1, 1500.0, 14.0, None), (1, 2200.0, 16.0, None), (-1, 820.0, 14.0, None), (-1, 1320.0, 18.0, None),
              (-1, 2000.0, 20.0, None), (1, -90.0, 5.0, None)]


def build_water():
    import rivendell as R
    for key, path, w0, w1 in R.falls():
        ribbon('fall_' + key, path, w0 * 1.15, w1 * 1.4)
        ribbon('veil_' + key, [(p[0], p[1] - 0.4, p[2]) for p in path], w0 * 1.6, w1 * 3.2, 'veil')
    for i, (side, x, w, link) in enumerate(WALL_FALLS):
        H = float(h_north(x) if side > 0 else h_south(x))
        z1 = 30.0
        if link == 'great':                          # down the gorge wall into the cleft of the rock's shoulder
            z1 = float(R.cliff_top(5.0)) - 6.0
        pts = []
        for k in range(60):
            t = k / 59
            z = H - 2.0 - (H - 2.0 - z1) * t
            yb = wall_face(side, x, z) - side * (3.5 + 0.9 * math.sqrt(max(0.0, H - z)) * 0.35)
            pts.append((x + 2.0 * math.sin(t * 5 + i), yb, z))
        ribbon('wfall%d' % i, pts, w * 0.45, w * 2.0)
        ribbon('wveil%d' % i, [(p[0], p[1] - side * 1.5, p[2]) for p in pts], w * 0.9, w * 5.0, 'veil')
    # the river surface: one plane; the bed is carved below it
    V = [(-400, -260, 0.32), (X_END, -260, 0.32), (X_END, 60, 0.32), (-400, 60, 0.32)]
    o = mesh_obj('river', V, [(0, 1, 2, 3)])
    o.data.materials.append(M('water'))


# --------------------------------------------------------------------------- trees
SRC = None


def src_collection(name):
    c = bpy.data.collections.new(name)
    SRC.children.link(c)
    return c


def tube_mesh(branches, ring=6):
    V, F = [], []
    for pts, rad in branches:
        pts = np.asarray(pts); n = len(pts)
        k = ring if rad[0] > 0.08 else 4
        tang = np.gradient(pts, axis=0)
        tang /= np.linalg.norm(tang, axis=1)[:, None] + 1e-9
        up = np.array([0, 0, 1.0]) if abs(tang[0][2]) < 0.9 else np.array([1.0, 0, 0])
        nr = np.cross(tang[0], up); nr /= np.linalg.norm(nr)
        base = len(V)
        for i in range(n):
            t = tang[i]
            nr = nr - t * np.dot(nr, t); nr /= np.linalg.norm(nr) + 1e-9
            bn = np.cross(t, nr)
            for j in range(k):
                a = j / k * 6.283
                V.append(pts[i] + rad[i] * (math.cos(a) * nr + math.sin(a) * bn))
        for i in range(n - 1):
            for j in range(k):
                a = base + i * k + j; b = base + i * k + (j + 1) % k
                F.append((a, b, b + k, a + k))
    return np.array(V).reshape(-1, 3), F


def leaves_mesh(L, rng, size, upness=0.8, elong=0.45):
    nl = len(L)
    nr = rng.normal(0, 1, (nl, 3)); nr[:, 2] += upness
    nr /= np.linalg.norm(nr, axis=1)[:, None]
    tg = np.cross(nr, rng.normal(0, 1, (nl, 3))); tg /= np.linalg.norm(tg, axis=1)[:, None]
    bt = np.cross(nr, tg)
    s = size * rng.uniform(0.7, 1.3, nl)[:, None]
    v0 = L - tg * s; v2 = L + tg * s
    v1 = L + bt * s * elong + tg * s * 0.1; v3 = L - bt * s * elong + tg * s * 0.1
    return np.stack([v0, v1, v2, v3], 1).reshape(-1, 3), np.arange(nl * 4).reshape(nl, 4)


def finish_tree(name, bv, bf, lv, lf, col, leafmat, coll):
    V = np.concatenate([bv, lv]); F = list(bf) + (lf + len(bv)).tolist()
    ob = mesh_obj(name, V, F, coll, recalc=False)
    ob.data.materials.append(M('bark')); ob.data.materials.append(M(leafmat))
    mi = np.concatenate([np.zeros(len(bf), np.int32), np.ones(len(lf), np.int32)])
    ob.data.polygons.foreach_set('material_index', mi)
    ob.data.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    set_attr(ob, 'lv', np.concatenate([np.full(len(bv), 0.5), np.repeat(col, 4)]))
    return ob


def make_conifer(name, seed, h, coll, slim=1.0):
    """A spruce / silver fir: straight stem, whorls of drooping branches shortening upwards, dense needle tufts on
    them (small quads, dark, lighter at the tips and on top)."""
    rng = np.random.default_rng(seed)
    branches = [(np.array([[0, 0, -0.5], [0, 0, h]]), np.array([h * 0.018 + 0.05, 0.02]))]
    tufts = []
    z = h * 0.12
    while z < h * 0.97:
        t = (z - h * 0.12) / (h * 0.85)
        L = (0.30 * h * slim) * (1 - t) ** 0.95 + 0.25
        nb = rng.integers(7, 10)
        for j in range(nb):
            a = j / nb * 6.283 + rng.uniform(-0.3, 0.3) + z
            d = np.array([math.cos(a), math.sin(a), 0.0])
            pts = []
            m = 6
            for k in range(m + 1):
                u = k / m
                pts.append(np.array([0, 0, z]) + d * L * u + np.array([0, 0, -0.22 * L * u * u + 0.12 * L * u ** 3]))
            pts = np.array(pts)
            branches.append((pts, np.array([0.035 + 0.01 * (1 - t)] * (m + 1)) * np.linspace(1, 0.4, m + 1)))
            for k in range(int(30 + 90 * L / (0.3 * h + 0.2))):
                u = rng.uniform(0.08, 1.0)
                p = pts[int(u * m)] + rng.normal(0, 0.18 + 0.22 * L / h * 3, 3) * np.array([1, 1, 0.45])
                tufts.append(p)
        z += rng.uniform(0.25, 0.42) * (1 + h / 40)
    for k in range(25):                                   # the leader
        tufts.append(np.array([0, 0, h * (0.93 + 0.07 * k / 25)]) + rng.normal(0, 0.06, 3))
    bv, bf = tube_mesh(branches)
    T = np.array(tufts)
    lv, lf = leaves_mesh(T, rng, 0.22 + h * 0.005, upness=0.6, elong=0.45)
    r = np.hypot(T[:, 0], T[:, 1])
    col = np.clip(0.2 + 0.5 * (T[:, 2] / h) * 0.6 + 0.4 * r / (0.3 * h + 0.2) + rng.normal(0, 0.15, len(T)), 0, 1)
    return finish_tree(name, bv, bf, lv, lf, col, 'leaf_needle', coll)


def make_broadleaf(name, seed, h, spread, leafmat, coll, n_leaf=140, leaf=0.16, levels=3):
    """A beech / birch / maple in autumn (the Shire's tree grower): trunk, limbs, twigs, clusters of leaves."""
    rng = np.random.default_rng(seed)
    branches, twigs = [], []

    def grow(p0, d, length, r0, level):
        n = max(4, int(length / (0.4 if level == 0 else 0.25)))
        pts = [np.array(p0, float)]; rads = [r0]
        d = np.array(d, float) / np.linalg.norm(d)
        step = length / n
        for i in range(1, n + 1):
            d = d + rng.normal(0, 0.12 + 0.06 * level, 3)
            if level == 0: d[2] += 0.3
            elif level == 1: d[2] += 0.08
            d /= np.linalg.norm(d)
            pts.append(pts[-1] + d * step); rads.append(r0 * (1 - 0.72 * i / n))
        branches.append((np.array(pts), np.array(rads)))
        if level >= levels:
            twigs.append(np.array(pts)); return
        nk = rng.integers(4, 6) if level == 0 else rng.integers(3, 6)
        t0 = 0.35 if level == 0 else 0.25
        for c in range(nk):
            t = t0 + (1 - t0) * (c + rng.uniform(0.2, 0.9)) / nk
            i = min(n - 1, int(t * n))
            pd = pts[min(i + 1, n)] - pts[i]; pd /= np.linalg.norm(pd)
            az = rng.uniform(0, 6.283)
            side = np.array([math.cos(az), math.sin(az), 0.0]); side -= pd * np.dot(side, pd)
            side /= np.linalg.norm(side) + 1e-9
            ang = rng.uniform(0.5, 1.0)
            cd = pd * math.cos(ang) + side * math.sin(ang)
            cl = spread * rng.uniform(0.45, 0.6) if level == 0 else length * rng.uniform(0.45, 0.65)
            grow(pts[i], cd, cl, rads[i] * (0.6 if level == 0 else 0.55), level + 1)
    grow((0, 0, -0.3), (rng.normal(0, 0.1), rng.normal(0, 0.1), 1), h * 0.42, h * 0.022 + 0.08, 0)
    bv, bf = tube_mesh(branches)
    Lp = []
    for tw in twigs:
        sel = tw[len(tw) // 3:]
        for _ in range(n_leaf // 4):
            Lp.append(sel[rng.integers(0, len(sel))] + rng.normal(0, 0.45, 3) * np.array([1, 1, 0.7]))
    Lp = np.array(Lp)
    lv, lf = leaves_mesh(Lp, rng, leaf)
    zr = (Lp[:, 2] - Lp[:, 2].min()) / (np.ptp(Lp[:, 2]) + 1e-6)
    col = np.clip(0.25 + 0.5 * zr + rng.normal(0, 0.2, len(Lp)), 0, 1)
    return finish_tree(name, bv, bf, lv, lf, col, leafmat, coll)


def make_instancer(name, pts, rot, scale, index, collection):
    ob = mesh_obj(name, pts, [], recalc=False)
    set_attr(ob, 'rot', rot, typ='FLOAT_VECTOR')
    set_attr(ob, 'sc', scale)
    a = ob.data.attributes.new('vi', 'INT', 'POINT'); a.data.foreach_set('value', np.asarray(index, np.int32))
    ng = bpy.data.node_groups.new(name + '_gn', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = ng.nodes; Lk = ng.links
    gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    iop = N.new('GeometryNodeInstanceOnPoints')
    ci = N.new('GeometryNodeCollectionInfo')
    ci.inputs['Collection'].default_value = collection
    ci.inputs['Separate Children'].default_value = True
    ci.inputs['Reset Children'].default_value = True
    na_r = N.new('GeometryNodeInputNamedAttribute'); na_r.data_type = 'FLOAT_VECTOR'; na_r.inputs['Name'].default_value = 'rot'
    na_s = N.new('GeometryNodeInputNamedAttribute'); na_s.data_type = 'FLOAT'; na_s.inputs['Name'].default_value = 'sc'
    na_i = N.new('GeometryNodeInputNamedAttribute'); na_i.data_type = 'INT'; na_i.inputs['Name'].default_value = 'vi'
    e2r = N.new('FunctionNodeEulerToRotation')
    Lk.new(gi.outputs[0], iop.inputs['Points'])
    Lk.new(ci.outputs[0], iop.inputs['Instance'])
    iop.inputs['Pick Instance'].default_value = True
    Lk.new(na_i.outputs['Attribute'], iop.inputs['Instance Index'])
    Lk.new(na_r.outputs['Attribute'], e2r.inputs[0])
    Lk.new(e2r.outputs[0], iop.inputs['Rotation'])
    Lk.new(na_s.outputs['Attribute'], iop.inputs['Scale'])
    Lk.new(iop.outputs[0], go.inputs[0])
    md = ob.modifiers.new('inst', 'NODES'); md.node_group = ng
    return ob


def in_view(x, y, margin=0.0):
    a = np.arctan2(x - CAM.x, y - CAM.y)
    return np.abs(((a - CAM_AZ + math.pi) % (2 * math.pi)) - math.pi) < math.radians(31.0 + margin)


def scatter_trees():
    import rivendell as R
    rng = np.random.default_rng(7)
    conif = src_collection('src_conifers')
    cvar = [make_conifer('con%d' % i, 100 + i, h, conif, slim) for i, (h, slim) in
            enumerate(((22, 1.0), (28, 0.8), (17, 1.1), (32, 0.75), (12, 1.2)))]
    broad = src_collection('src_broad')
    bvar = [make_broadleaf('bl%d' % i, 200 + i, h, sp, lm, broad, n_leaf=int(900 * max(0.3, DETAIL)))
            for i, (h, sp, lm) in enumerate(((14, 10, 'leaf_gold'), (12, 9, 'leaf_amber'), (15, 9, 'leaf_rust'),
                                             (13, 6, 'leaf_birch'), (11, 9, 'leaf_olive'), (16, 11, 'leaf_gold')))]
    # --- the valley: candidate points, thinned with the distance (a far tree is a few pixels)
    N = int(260000 * DETAIL)
    u = rng.random(N)
    r = 15.0 * (3600.0 / 15.0) ** u
    a = CAM_AZ + np.radians(rng.uniform(-34, 34, N))
    X = CAM.x + r * np.sin(a); Y = CAM.y + r * np.cos(a)
    keep = (X < X_END - 200) & (Y < y_north(X) - 2.0) & (Y > y_south(X) + 2.0)
    X, Y = X[keep], Y[keep]
    Z = ground(X, Y)
    dr = np.abs(Y - river_line(X))
    hd = np.maximum(np.abs(X), 0.5 * np.abs(X) + 0.8660254 * np.abs(Y))
    dens = 0.3 + 0.9 * fbm(X / 160.0, Y / 160.0, 3, 61)                   # woods and golden glades
    ok = (dr > 9.0) & (Z > 0.6) & (hd > R.HEX + 2.0) & (rng.random(len(X)) < np.clip(dens, 0, 1))
    ok &= ~((np.hypot(X - CAM.x, Y - CAM.y) < 70.0))                     # the frame trees are placed by hand
    rock_az = math.atan2(0.0 - CAM.x, -10.0 - CAM.y)
    da = np.abs(((np.arctan2(X - CAM.x, Y - CAM.y) - rock_az + math.pi) % (2 * math.pi)) - math.pi)
    dist = np.hypot(X - CAM.x, Y - CAM.y)
    ok &= ~((da < math.radians(9.0)) & (dist < 215.0) & (rng.random(len(X)) < 0.85))   # the view to the rock's foot
    X, Y, Z = X[ok], Y[ok], Z[ok]
    nearr = dr[ok] < 40.0
    is_broad = (rng.random(len(X)) < np.where(nearr, 0.7, 0.42)) & (Z < 50.0)
    # conifers
    cx, cy, cz = X[~is_broad], Y[~is_broad], Z[~is_broad]
    n = len(cx)
    make_instancer('valley_conifers', np.stack([cx, cy, cz - 0.4], 1),
                   np.stack([rng.normal(0, 0.03, n), rng.normal(0, 0.03, n), rng.uniform(0, 6.283, n)], 1),
                   rng.uniform(0.45, 0.85, n), rng.integers(0, len(cvar), n), conif)
    bx, by, bz = X[is_broad], Y[is_broad], Z[is_broad]
    n2 = len(bx)
    make_instancer('valley_broad', np.stack([bx, by, bz - 0.3], 1),
                   np.stack([np.zeros(n2), np.zeros(n2), rng.uniform(0, 6.283, n2)], 1),
                   rng.uniform(0.6, 1.05, n2), rng.integers(0, len(bvar), n2), broad)
    print('valley trees: %d conifers, %d broadleaf' % (n, n2))
    # --- the rims of the gorge: a fringe of pines against the sky
    P, S, I = [], [], []
    for side in (1, -1):
        xs = rng.uniform(-200, X_END - 400, int(9000 * DETAIL))
        H = h_north(xs) if side > 0 else h_south(xs)
        base = y_north(xs) if side > 0 else y_south(xs)
        k = rng.uniform(0.02, 0.5, len(xs))
        yy = base + side * (14.0 + k * 160.0)
        zz = H + k * 45.0 + 8.0 * fbm(xs / 40.0, k * 3.0 * 7, 3, 51) - 1.0
        P.append(np.stack([xs, yy, zz], 1)); S.append(rng.uniform(0.55, 0.95, len(xs))); I.append(rng.integers(0, 5, len(xs)))
    P = np.concatenate(P); n3 = len(P)
    make_instancer('rim_conifers', P, np.stack([np.zeros(n3), np.zeros(n3), rng.uniform(0, 6.283, n3)], 1),
                   np.concatenate(S), np.concatenate(I), conif)
    # --- growth clinging to the walls: small spruces and autumn bushes on the ledges (thicker low down)
    WP, WS, WI, WB = [], [], [], []
    for side in (1, -1):
        n6 = int(26000 * DETAIL)
        xs = rng.uniform(-150, X_END - 600, n6)
        H = h_north(xs) if side > 0 else h_south(xs)
        zz = H * rng.random(n6) ** 1.8
        base = y_north(xs) if side > 0 else y_south(xs)
        rec = wall_recess(xs, zz, side)
        ledge = smoothstep(0.55, 0.75, fbm(xs / 90.0, zz / 14.0, 2, 49 + side) + 0.5)
        keep = (rng.random(n6) < 0.25 + 0.75 * ledge) & (zz > 25.0) & in_view(xs, base, 4.0)
        yy = base + side * (np.maximum(rec, 0.0) - 0.6)
        WP.append(np.stack([xs, yy, zz - 0.5], 1)[keep]); WS.append(rng.uniform(0.18, 0.4, n6)[keep])
        WB.append(rng.random(n6)[keep] < 0.3)
    WP = np.concatenate(WP); WS = np.concatenate(WS); WB = np.concatenate(WB)
    n6 = len(WP)
    make_instancer('wall_conifers', WP[~WB], np.stack([np.zeros((~WB).sum()), np.zeros((~WB).sum()),
                                                       rng.uniform(0, 6.283, (~WB).sum())], 1),
                   WS[~WB], rng.integers(0, 5, (~WB).sum()), conif)
    make_instancer('wall_bushes', WP[WB], np.stack([np.zeros(WB.sum()), np.zeros(WB.sum()), rng.uniform(0, 6.283, WB.sum())], 1),
                   WS[WB] * 0.9, rng.integers(0, len(bvar), WB.sum()), broad)
    print('wall growth', n6)
    # --- the rock: its gardens' trees, pines on the ledges, the talus and the shoulder (the landmark's spots)
    GP, GI, GS = [], [], []
    for t in R.GARDEN_TREES:
        x, y, hgt = t[0], t[1], t[2]
        z0 = t[5] if len(t) > 5 else R.PLAT
        cols = t[4]
        idx = {'autG': 0, 'autA': 1, 'autR': 2, 'autY': 3, 'autO': 4}[cols[0]]
        GP.append((x, y, z0 - 0.2)); GI.append(idx); GS.append(hgt / 13.0 * 1.05)
    n4 = len(GP)
    make_instancer('garden_trees', np.array(GP), np.stack([np.zeros(n4), np.zeros(n4), rng.uniform(0, 6.283, n4)], 1),
                   np.array(GS), np.array(GI), broad)
    pts = []
    for _ in range(int(30000 * DETAIL)):
        x, y = rng.uniform(-33.5, 33.5), rng.uniform(-38.5, 38.5)
        if R.hex_d(x, y) > R.HEX - 1.0 or R.kept_out(x, y):
            continue
        z = R.ground_at(x, y)
        if z < 0.3 or R.slope_at(x, y) > 2.4:
            continue
        top = float(R.rock_h(x, y)) > R.PLAT - 1.0 and y < 15.0 and float(R.cliff_h(x, y)) < R.PLAT
        if top and not (abs(x) > 19.0 or y > 10.5):
            continue
        if z > R.PLAT - 4.0 and y < 12.0:
            continue                                     # nothing tall before the houses on the rock's top
        if any((x - p[0]) ** 2 + (y - p[1]) ** 2 < 3.2 for p in pts[-300:]):
            continue
        pts.append((x, y, z - 0.4))
    n5 = len(pts)
    make_instancer('rock_conifers', np.array(pts), np.stack([np.zeros(n5), np.zeros(n5), rng.uniform(0, 6.283, n5)], 1),
                   rng.uniform(0.3, 0.5, n5), rng.integers(0, 5, n5), conif)
    print('rock: %d garden trees, %d conifers' % (n4, n5))
    # --- the frame: a great golden beech on the knoll at the right edge, birches by it, a dark spruce at the left
    fg = src_collection('src_fg')
    beech = make_broadleaf('fg_beech', 301, 22, 18, 'leaf_gold', fg, n_leaf=int(20000 * max(0.3, DETAIL)), leaf=0.085,
                           levels=4)
    birch = make_broadleaf('fg_birch', 302, 16, 7, 'leaf_birch', fg, n_leaf=int(4000 * max(0.3, DETAIL)), leaf=0.1,
                           levels=4)
    maple = make_broadleaf('fg_maple', 303, 12, 10, 'leaf_rust', fg, n_leaf=int(4000 * max(0.3, DETAIL)), leaf=0.11,
                           levels=4)
    spruce = make_conifer('fg_spruce', 304, 34, fg, 0.9)
    spots = [(-154.0, -153.0, 0, 1.05), (-160.0, -140.0, 1, 1.0), (-149.0, -140.0, 2, 0.85), (-168.0, -99.0, 2, 1.1),
             (-146.0, -160.0, 1, 0.9)]
    FP = np.array([(x, y, float(ground(x, y)) - 0.3) for x, y, _, _ in spots])
    nf = len(spots)
    make_instancer('frame_trees', FP, np.stack([np.zeros(nf), np.zeros(nf), np.array([0.3, 1.9, 4.0, 2.2, 5.1])], 1),
                   np.array([s for *_, s in spots]), np.array([i for _, _, i, _ in spots]), fg)


def scatter_grass():
    """Grass and autumn tufts on the knoll before the viewer and on the rock's lawns."""
    import rivendell as R
    rng = np.random.default_rng(9)
    coll = src_collection('src_grass')
    clumps = []
    for i in range(6):
        V, F, T = [], [], []
        for bl in range(60):
            r = 0.35 * math.sqrt(rng.random()); a = rng.random() * 6.283
            bx, by = r * math.cos(a), r * math.sin(a)
            h = rng.uniform(0.25, 0.7)
            w = rng.uniform(0.008, 0.014)
            lean = rng.uniform(0.15, 0.6) * h; la = rng.random() * 6.283
            fx, fy = math.cos(la + 1.57), math.sin(la + 1.57)
            base = len(V)
            for s in range(5):
                t = s / 4
                off = lean * t ** 1.8
                cx, cy, cz = bx + off * math.cos(la), by + off * math.sin(la), h * t
                ww = w * (1 - t ** 1.5)
                V += [(cx - fx * ww, cy - fy * ww, cz), (cx + fx * ww, cy + fy * ww, cz)]
                T += [t, t]
            for s in range(4):
                j = base + 2 * s
                F.append((j, j + 1, j + 3, j + 2))
        o = mesh_obj('grass%d' % i, V, F, coll, recalc=False)
        set_attr(o, 't', T)
        o.data.materials.append(M('grass'))
        o.data.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
        clumps.append(o)
    # the knoll
    N = int(90000 * DETAIL)
    x = CAM.x + rng.uniform(-5, 80, N); y = CAM.y + rng.uniform(-45, 45, N)
    z = ground(x, y)
    ok = (z > 58.0) & in_view(x, y, 6.0)
    x, y, z = x[ok], y[ok], z[ok]
    n = len(x)
    make_instancer('knoll_grass', np.stack([x, y, z - 0.03], 1),
                   np.stack([np.zeros(n), np.zeros(n), rng.uniform(0, 6.28, n)], 1), rng.uniform(1.0, 2.2, n),
                   rng.integers(0, 6, n), coll)
    # the rock's lawns
    N = int(60000 * DETAIL)
    x = rng.uniform(-30, 30, N); y = rng.uniform(-16, 25, N)
    keep = []
    for xi, yi in zip(x, y):
        if R.hex_d(xi, yi) > R.HEX - 1.0 or R.kept_out(xi, yi):
            keep.append(False); continue
        keep.append(abs(float(R.rock_h(xi, yi)) - R.PLAT) < 0.6 and float(R.poly_sdf(xi, yi, R.PLATEAU)) < -0.6)
    keep = np.array(keep)
    x, y = x[keep], y[keep]
    n = len(x)
    make_instancer('lawn_grass', np.stack([x, y, np.full(n, R.PLAT - 0.15)], 1),
                   np.stack([np.zeros(n), np.zeros(n), rng.uniform(0, 6.28, n)], 1), rng.uniform(0.8, 1.3, n),
                   rng.integers(0, 6, n), coll)
    print('grass: knoll + %d lawn clumps' % n)


# --------------------------------------------------------------------------- mist
def build_mist():
    """Mist lying in the gorge (thick by the river, thinning upwards), denser round the falls' feet: the low sun
    scatters in it (forward scattering) and draws shafts of light between the trees and the walls."""
    if not VOLUME:
        return
    def box(name, c, size, dens, falloff, nscale, col='#ffffff', aniso=0.55):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=c)
        o = bpy.context.active_object; o.name = name
        o.scale = size
        m, nb = mat(name)
        geo = nb.n('ShaderNodeNewGeometry'); pos = geo.outputs['Position']
        sep = nb.n('ShaderNodeSeparateXYZ'); nb.l(pos, sep.inputs[0])
        hz = nb.math('EXPONENT', nb.math('MULTIPLY', sep.outputs['Z'], -1.0 / falloff))
        n1 = noise(nb, pos, nscale, 4, 0.55)
        d = nb.math('MULTIPLY', hz, nb.maprange(n1.outputs['Fac'], 0.35, 0.75, 0.15, 1.3))
        vol = nb.n('ShaderNodeVolumePrincipled', i_Anisotropy=aniso)
        vol.inputs['Color'].default_value = rgb(col)
        nb.l(nb.math('MULTIPLY', d, dens), vol.inputs['Density'])
        nb.l(vol.outputs[0], nb.out.inputs['Volume'])
        o.data.materials.append(m)
        return o
    # layers of UNIFORM mist (Cycles samples a homogeneous volume far more smoothly than a textured one): thick by
    # the river, thinner above; the gorge's own length gives the depth
    for i, (z0, z1, d) in enumerate(((0.0, 9.0, 0.0005), (9.0, 22.0, 0.00018))):
        hbox('mist%d' % i, (-120.0, X_END - 200.0), (-300.0, 70.0), (z0, z1), d)


def hbox(name, xr, yr, zr, dens, col='#fff2e2', aniso=0.6):
    V = [(x, y, z) for z in zr for y in yr for x in xr]
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = mesh_obj(name, V, F)
    m, nb = mat(name)
    vol = nb.n('ShaderNodeVolumePrincipled', i_Anisotropy=aniso, i_Density=dens)
    vol.inputs['Color'].default_value = rgb(col)
    nb.l(vol.outputs[0], nb.out.inputs['Volume'])
    o.data.materials.append(m)
    return o


# --------------------------------------------------------------------------- world, camera, render
def build_world():
    w = bpy.data.worlds.new('sky'); bpy.context.scene.world = w
    w.use_nodes = True
    t = w.node_tree; t.nodes.clear()
    sky = t.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'NISHITA'
    sky.sun_disc = False
    sky.sun_elevation = SUN_EL
    sky.sun_rotation = -SUN_AZ
    sky.altitude = 400
    sky.air_density = 1.4
    sky.dust_density = 2.2
    sky.ozone_density = 1.2
    bg = t.nodes.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = 0.2
    out = t.nodes.new('ShaderNodeOutputWorld')
    t.links.new(sky.outputs[0], bg.inputs[0]); t.links.new(bg.outputs[0], out.inputs[0])
    bpy.ops.object.light_add(type='SUN')
    sun = bpy.context.active_object
    sun.data.energy = 4.6
    sun.data.color = (1.0, 0.70, 0.43)
    sun.data.angle = math.radians(0.6)
    sun.rotation_euler = (-SUN_DIR).to_track_quat('-Z', 'Y').to_euler()
    bpy.ops.mesh.primitive_uv_sphere_add(radius=170, segments=32, ring_count=16)
    sd = bpy.context.active_object; sd.name = 'sundisc'
    sd.location = CAM + SUN_DIR * 30000
    m, nb = mat('sundisc')
    em = nb.n('ShaderNodeEmission', i_Strength=110.0, i_Color=(1.0, 0.8, 0.52, 1))
    nb.l(em.outputs[0], nb.out.inputs['Surface'])
    sd.data.materials.append(m)
    sd.visible_shadow = False; sd.visible_diffuse = False; sd.visible_volume_scatter = False
    sd.visible_glossy = False
    cam_d = bpy.data.cameras.new('cam'); cam_d.lens = LENS; cam_d.sensor_width = 36
    cam_d.clip_start = 0.1; cam_d.clip_end = 60000
    cam = bpy.data.objects.new('cam', cam_d); bpy.context.scene.collection.objects.link(cam)
    cam.location = CAM
    cam.rotation_euler = Euler((math.pi / 2 + CAM_PITCH, 0, -CAM_AZ), 'XYZ')
    bpy.context.scene.camera = cam


def build_clouds():
    """Thin sunset clouds high over the valley's end (a sheet of wisps, lit warm from below by the low sun)."""
    V = [(1500, -9000, 1150), (26000, -9000, 1650), (26000, 9000, 1650), (1500, 9000, 1150)]
    o = mesh_obj('clouds', V, [(0, 1, 2, 3)])
    m, nb = mat('clouds')
    pos = nb.n('ShaderNodeNewGeometry').outputs['Position']
    mp = nb.n('ShaderNodeMapping', i_Scale=(0.00022, 0.0007, 1.0)); nb.l(pos, mp.inputs['Vector'])
    n1 = noise(nb, mp.outputs['Vector'], 1.0, 9, 0.62)
    n2 = noise(nb, mp.outputs['Vector'], 3.0, 6, 0.6)
    d = nb.maprange(nb.math('ADD', n1.outputs['Fac'], nb.math('MULTIPLY', n2.outputs['Fac'], 0.35)), 0.62, 1.05)
    a = nb.math('MULTIPLY', d, 0.85)
    col = ramp(nb, [(0.0, '#ffb070'), (0.6, '#ffd6a0'), (1.0, '#fff0d8')], n2.outputs['Fac'])
    em = nb.n('ShaderNodeEmission', i_Strength=1.6); nb.l(col.outputs['Color'], em.inputs['Color'])
    tr = nb.n('ShaderNodeBsdfTranslucent'); nb.l(col.outputs['Color'], tr.inputs['Color'])
    ad = nb.n('ShaderNodeAddShader'); nb.l(em.outputs[0], ad.inputs[0]); nb.l(tr.outputs[0], ad.inputs[1])
    tp = nb.n('ShaderNodeBsdfTransparent')
    mx = nb.n('ShaderNodeMixShader'); nb.l(a, mx.inputs[0]); nb.l(tp.outputs[0], mx.inputs[1]); nb.l(ad.outputs[0], mx.inputs[2])
    nb.l(mx.outputs[0], nb.out.inputs['Surface'])
    o.data.materials.append(m)
    o.visible_shadow = False


def write_meta():
    cam = bpy.context.scene.camera
    bpy.context.view_layer.update()
    json.dump({'cam_matrix': [list(r) for r in cam.matrix_world], 'lens': cam.data.lens, 'sensor': cam.data.sensor_width,
               'sun_dir': list(SUN_DIR), 'res': [RES_X, RES_Y]}, open(OUT + '_meta.json', 'w'))


def main():
    global SRC
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    SRC = bpy.data.collections.new('SOURCES')
    bpy.context.scene.collection.children.link(SRC)
    make_materials()
    build_world()
    build_landmark()
    polar_ground()
    wall_mesh('wall_north', 1)
    wall_mesh('wall_south', -1)
    build_water()
    scatter_trees()
    scatter_grass()
    build_mist()
    # (sunset clouds: tried, invisible against the bright sky near the sun; build_clouds kept for later)
    bpy.context.view_layer.layer_collection.children['SOURCES'].exclude = True
    if '--save-blend' in ARGS:
        bpy.ops.wm.save_as_mainfile(filepath=OUT + '.blend')
    write_meta()
    sc = bpy.context.scene
    sc.cycles.volume_step_rate = 4.0
    sc.cycles.volume_max_steps = 256
    SL.render(OUT, RES_X, RES_Y, SAMPLES, threshold=0.006 if RES_X > 2000 else 0.02, bounces=(6, 3, 2, 1))


main()
