"""Denethor's run (Minas Tirith, 2026-11-30): the city's REAL geometry along his way, for planning and checking.

Run:  blender -b --factory-startup -P tools/landmarks/denethor_env.py
Output: build/landmarks/work/denethor_env.npz
  * hz, hx0, hy0, hstep: a height map (the highest surface under ZC + 3.2, i.e. the ground he runs on, the lawn,
    the tree's roots, the kerb, the paving, the prow's parapets and the lookout at its point), from rays cast down;
  * occ: the same rays cast from high above (everything that would be over his head counts there);
  * V, F: every triangle of the city near his way (main, walls, town, citadel, tree; within the region), for the
    clipping check of the posed figure (denethor_check.py).
Built from the model module's own build functions (no bake), so it is exactly the geometry that ships.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, 'models'), os.path.join(HERE, '..', 'capitals')]
sys.path.append(os.path.join(HERE, '..', '..', 'build', 'venv', 'lib', 'python%d.%d' % sys.version_info[:2],
                             'site-packages'))
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import blib  # noqa: E402
import pipeline  # noqa: E402
import minas_tirith as mt  # noqa: E402

OUT = os.path.join(HERE, '..', '..', 'build', 'landmarks', 'work', 'denethor_env.npz')
REGION = (-9.0, 9.0, -33.0, 10.0)            # x0, x1, y0, y1: the court, the prow, the landing below its point
STEP = 0.05


def part(fn, *a):
    pipeline.reset()
    blib.SEG[0] = blib.FILL[0] = 1.0
    b = blib.Builder(seed=1)
    fn(b, *a)
    V = np.array(b.verts, np.float64)
    tris = []
    for f in b.faces:
        for i in range(1, len(f) - 1):
            tris.append((f[0], f[i], f[i + 1]))
    return V, np.array(tris, np.int64)


def main():
    parts = [part(mt.build), part(mt.build_walls), part(mt.build_town), part(mt.build_town2),
             part(mt.build_citadel), part(mt.build_tree)]
    Vs, Fs, off = [], [], 0
    x0, x1, y0, y1 = REGION
    for V, F in parts:
        c = V[F].mean(1)
        keep = (c[:, 0] > x0 - 2) & (c[:, 0] < x1 + 2) & (c[:, 1] > y0 - 2) & (c[:, 1] < y1 + 2)
        F = F[keep]
        Vs.append(V)
        Fs.append(F + off)
        off += len(V)
    V = np.concatenate(Vs)
    F = np.concatenate(Fs)
    used = np.unique(F)
    remap = -np.ones(len(V), np.int64)
    remap[used] = np.arange(len(used))
    V, F = V[used], remap[F]
    print('env: %d triangles near the way' % len(F))
    bvh = BVHTree.FromPolygons([tuple(p) for p in V], [tuple(f) for f in F])
    xs = np.arange(x0, x1 + 1e-9, STEP)
    ys = np.arange(y0, y1 + 1e-9, STEP)
    hz = np.full((len(ys), len(xs)), -50.0)
    occ = np.full((len(ys), len(xs)), -50.0)
    down = Vector((0.0, 0.0, -1.0))
    z_low = mt.ZC + 3.2                       # rays for the ground start here (under the Tree's crown)
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            hit = bvh.ray_cast(Vector((x, y, z_low)), down, 200.0)
            if hit[0] is not None:
                hz[j, i] = hit[0].z
            hit = bvh.ray_cast(Vector((x, y, 400.0)), down, 600.0)
            if hit[0] is not None:
                occ[j, i] = hit[0].z
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    np.savez_compressed(OUT, hz=hz, occ=occ, hx0=x0, hy0=y0, hstep=STEP, V=V, F=F, ZC=mt.ZC)
    print('env saved:', OUT, hz.shape)


main()
