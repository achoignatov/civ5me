"""A textured mesh from a GLB (TRELLIS.2 image->3D on the local ComfyUI, docs/SPLASH.md) into the landmark builder.

load(path) imports the GLB in Blender, reads it and removes it again: returns the triangles, the per-corner UVs and
the base-colour texture. place() turns, scales and moves it into in-game units. to_builder() decimates it to the game
budget and adds it to a blib.Builder with ONE material whose albedo is the GLB's own texture, sampled through the
PARAM UV layer (bake.py heightimg map='param'); the full mesh goes to b.hires (AO and relief come from it).
"""
import math

import bpy
import numpy as np

import blib


def load(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    obs = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']
    assert obs, 'no mesh in ' + path
    V, T, UV, img = [], [], [], None
    off = 0
    for ob in obs:
        me = ob.data
        me.calc_loop_triangles()
        M = ob.matrix_world
        v = np.array([tuple(M @ vv.co) for vv in me.vertices], np.float64)
        lt = me.loop_triangles
        tri = np.zeros((len(lt), 3), np.int64)
        lt.foreach_get('vertices', tri.ravel())
        loops = np.zeros((len(lt), 3), np.int64)
        lt.foreach_get('loops', loops.ravel())
        uvd = me.uv_layers.active.data
        uv_all = np.zeros((len(uvd), 2), np.float64)
        uvd.foreach_get('uv', uv_all.ravel())
        V.append(v)
        T.append(tri + off)
        UV.append(uv_all[loops])
        off += len(v)
        if img is None:
            for slot in ob.material_slots:
                for nd in slot.material.node_tree.nodes:
                    if nd.type == 'TEX_IMAGE' and nd.image is not None and any(
                            l.to_socket.name == 'Base Color' for l in nd.outputs['Color'].links):
                        img = nd.image
    assert img is not None, 'no base colour texture in ' + path
    w, h = img.size
    px = np.zeros(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    alb = np.flipud(px.reshape(h, w, 4)[..., :3])                        # top row first, as bake._np_image wants
    if img.is_float:                                                     # float buffers are linear: to sRGB
        alb = np.clip(alb, 0, 1) ** (1 / 2.2)
    alb = (np.clip(alb, 0, 1) * 255 + 0.5).astype(np.uint8)              # byte images: the stored sRGB values
    for ob in obs:
        bpy.data.objects.remove(ob, do_unlink=True)
    for o in [o for o in bpy.data.objects if o not in before]:
        bpy.data.objects.remove(o, do_unlink=True)
    V, T = np.concatenate(V), np.concatenate(T)
    # glTF splits vertices along UV seams: weld them by position (the UVs stay per corner), or every UV island is
    # a separate piece that decimates on its own and cracks open
    key = np.round(V / (np.ptp(V, 0).max() * 1e-6)).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    V, T = V[first], inv.ravel()[T]
    ok = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])
    return dict(verts=V, tris=T[ok], uv=np.concatenate(UV)[ok], albedo=alb)


def place(m, yaw=0.0, size=None, height=None, center=(0.0, 0.0), sink=0.0):
    """Turn by yaw degrees round Z, scale so the footprint's larger side is `size` (or the height is `height`), the
    footprint centred on `center`, the lowest point at -sink."""
    v = m['verts'].copy()
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    v[:, 0], v[:, 1] = c * v[:, 0] - s * v[:, 1], s * v[:, 0] + c * v[:, 1]
    lo, hi = v.min(0), v.max(0)
    k = size / max(hi[0] - lo[0], hi[1] - lo[1]) if size else height / (hi[2] - lo[2])
    v = (v - [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]]) * k
    v[:, 0] += center[0]
    v[:, 1] += center[1]
    v[:, 2] -= sink
    return dict(m, verts=v)


def decimate(verts, tris, uv, target):
    """Collapse-decimate to ~target triangles in Blender, keeping the per-corner UVs."""
    me = bpy.data.meshes.new('glbdec')
    me.from_pydata([tuple(p) for p in verts], [], [tuple(t) for t in tris])
    me.update()
    ul = me.uv_layers.new(name='UV')
    ul.data.foreach_set('uv', uv.reshape(-1, 2).astype(np.float32).ravel())
    ob = bpy.data.objects.new('glbdec', me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    mod = ob.modifiers.new('dec', 'DECIMATE')
    mod.ratio = min(1.0, target / max(1, len(tris)))
    mod.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get()
    em = ob.evaluated_get(dg).to_mesh()
    em.calc_loop_triangles()
    lt = em.loop_triangles
    v = np.array([tuple(p.co) for p in em.vertices], np.float64)
    t = np.zeros((len(lt), 3), np.int64)
    lt.foreach_get('vertices', t.ravel())
    lp = np.zeros((len(lt), 3), np.int64)
    lt.foreach_get('loops', lp.ravel())
    uva = np.zeros((len(em.uv_layers.active.data), 2), np.float64)
    em.uv_layers.active.data.foreach_get('uv', uva.ravel())
    ob.evaluated_get(dg).to_mesh_clear()
    bpy.data.objects.remove(ob, do_unlink=True)
    return v, t, uva[lp]


def material(name, albedo=None, spec=0.15, refl=8):
    """The game mesh's material: plain (its colour is baked from the GLB's texture), only SREF and AO from it."""
    blib.material(name, blib.hexcol('808080'), spec=spec, refl=refl)
    blib.PALETTE[name].update(scale=0.0, cracks=0.0, cavity=0.0, strata=0.0)


def game_mesh(m, target_tris, voxel=None):
    """The whole mesh remeshed (voxel, optional) and decimated once: (verts, tris), to be split into parts."""
    import sdf
    v, t = (remesh(m['verts'], m['tris'], voxel) if voxel else (m['verts'], m['tris']))
    dv, dt = sdf.decimate(v, t, target_tris)
    return np.asarray(dv, np.float64), np.asarray(dt, np.int64)


def _subset(v, t, sel):
    t = t[sel]
    used = np.unique(t)
    remap = np.full(len(v), -1, np.int64)
    remap[used] = np.arange(len(used))
    return v[used], remap[t]


def to_builder(b, m, lo, mat, keep, hires=True):
    """Add the triangles of the game mesh lo = (verts, tris) that keep(centroids) selects to the builder; the albedo
    (and the relief) are baked from the original mesh's triangles near them (b.albedo_src, b.hires; bake.py)."""
    import sdf
    lv, lt = _subset(lo[0], lo[1], keep(lo[0][lo[1]].mean(1)))
    # the source: the original triangles within reach of this part's bounding box
    v, t, uv = m['verts'], m['tris'], m['uv']
    c = v[t].mean(1)
    pad = 2.0
    near = np.all((c > lv.min(0) - pad) & (c < lv.max(0) + pad), axis=1)
    sv, st = _subset(v, t, near)
    if hires:
        b.hires = getattr(b, 'hires', None) or []
        b.hires.append((sv, st))
    b.albedo_src = getattr(b, 'albedo_src', None) or []
    b.albedo_src.append(dict(verts=sv, tris=st, uv=uv[near], albedo=m['albedo']))
    sdf.add_to_builder(b, lv, lt, mat)
    return len(lv), len(lt)


def remesh(v, t, voxel):
    """Blender's voxel remesh: a clean closed surface (tunnels under the voxel size filled) that decimates and
    unwraps well; the colour still comes from the original mesh (b.albedo_src)."""
    import sdf
    ob = sdf.to_blender('glbremesh', np.asarray(v), np.asarray(t))
    mod = ob.modifiers.new('R', 'REMESH')
    mod.mode = 'VOXEL'
    mod.voxel_size = voxel
    mod.adaptivity = 0.0
    nv, nt = sdf.from_blender(ob)
    me = ob.data
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    print('glbmesh remesh %.2f: %d -> %d tris' % (voxel, len(t), len(nt)))
    return np.asarray(nv), np.asarray(nt)


def grade(alb, sat=1.0, contrast=1.0, gamma=1.0):
    """A simple colour grade of an sRGB uint8 texture (TRELLIS textures come out paler than their source picture)."""
    a = alb.astype(np.float32) / 255.0
    lum = (a * [0.2126, 0.7152, 0.0722]).sum(-1, keepdims=True)
    a = lum + (a - lum) * sat
    a = 0.5 + (a - 0.5) * contrast
    a = np.clip(a, 0, 1) ** gamma
    return (a * 255 + 0.5).astype(np.uint8)
