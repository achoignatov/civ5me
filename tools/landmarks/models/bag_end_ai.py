"""Bag End, AI experiment (2026-12-07): the model is not built here but GENERATED on the local GPU:
Qwen-Image painted Bag End as an isolated diorama in the style of the new Hobbits loading screen, and TRELLIS.2
(ComfyUI, image->3D) turned that picture into a textured mesh (GLB). This module only places that mesh on the
tile and splits it into game parts; bake.py bakes its own texture, AO and relief like any other landmark.
The user: "use Comfy to create a 3D model of Bag End based on the Hobbits splash screen ... Could it look better
than the current version?" Compare with v12 (models/bag_end.py, hand-built).

Static parts (build_models.build_statics): the hill with the house and garden, and the oak (each its own 2048
texture and budget).
"""
import os

import numpy as np

import blib
import glbmesh

BAKE = True
BAKE_PX = 2048
PART_AO = 32

GLB = os.environ.get('BAGEND_GLB', os.path.join(os.path.dirname(__file__), '..', '..', '..', 'build', 'landmarks',
                                                 'ai', 'bag_end_ai.glb'))
YAW = float(os.environ.get('BAGEND_YAW', '0'))        # turns the generated mesh so the round door faces -Y (the camera)
SIZE = 84.0                                           # footprint: the hex is 67 across its flat sides
SINK = 2.4
TREE_Z = float(os.environ.get('BAGEND_TREE_Z', '0.55'))   # share of the height above which the oak is its own part

SAT, CONTRAST, GAMMA = 1.45, 1.12, 1.08      # the generated texture is paler than the picture it came from

_M = {}


def mesh():
    if 'm' not in _M:
        m = glbmesh.load(GLB)
        m['albedo'] = glbmesh.grade(m['albedo'], sat=SAT, contrast=CONTRAST, gamma=GAMMA)
        _M['m'] = glbmesh.place(m, yaw=YAW, size=SIZE, sink=SINK)
        v = _M['m']['verts']
        print('bag_end_ai: %d verts %d tris, bbox %s .. %s' % (len(v), len(m['tris']), v.min(0).round(1),
                                                                v.max(0).round(1)))
    return _M['m']


def lo():
    if 'lo' not in _M:
        _M['lo'] = glbmesh.game_mesh(mesh(), 3 * TRIS, voxel=VOXEL)
    return _M['lo']


def _tree(c):
    z1 = mesh()['verts'][:, 2].max()
    return c[:, 2] > TREE_Z * z1


def _front(c):
    return ~_tree(c) & (c[:, 1] < FRONT_Y)


def _back(c):
    return ~_tree(c) & (c[:, 1] >= FRONT_Y)


FRONT_Y = -6.0          # the garden, the door and the front of the hill south of this line
VOXEL = 0.5             # the remesh's voxel (in-game units)
TRIS = 15000            # per part: the bake's unwrap about doubles the vertices of this noisy surface


def _part(b, sel, label):
    b.ao_distance = 4.0
    b.tiny_px = 0
    b.normal_fn = None
    b.hires_emboss = 0.5            # the generated texture already has its own shading: a lighter relief on top
    b.hires_extrusion = 0.8
    b.uv_angle = 85                 # larger UV islands on this noisy surface (fewer split vertices)
    m = mesh()
    glbmesh.material('beai')
    n = glbmesh.to_builder(b, m, lo(), 'beai', sel)
    print('bag_end_ai %s: %d verts %d tris' % ((label,) + n))


def build(b, eye=False):
    _part(b, _front, 'front')


def build_back(b):
    _part(b, _back, 'back')


def build_tree_w(b):
    _part(b, lambda c: _tree(c) & (c[:, 0] < 0.0), 'tree W')


def build_tree_e(b):
    _part(b, lambda c: _tree(c) & (c[:, 0] >= 0.0), 'tree E')


STATIC_PARTS = [('front', build, 2048), ('back', build_back, 2048), ('treew', build_tree_w, 2048), ('treee', build_tree_e, 2048)]

PREVIEW = [((0, -150, 130), (0, 0, 22), 40),             # about the game's view
           ((0, -80, 40), (0, -10, 18), 40),             # the door
           ((-90, -90, 60), (0, 0, 25), 40),
           ((80, 80, 70), (0, 0, 25), 40)]               # from behind
