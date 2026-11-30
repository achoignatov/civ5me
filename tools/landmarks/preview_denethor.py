"""Render Denethor's loop FROM THE WRITTEN GAME FILES (2026-11-30): video + contact sheet.

Run:  blender -b --factory-startup -P tools/landmarks/preview_denethor.py -- [--t0 0] [--t1 10] [--fps 24]
          [--view follow|game|side|close] [--size 960x540] [--engine eevee|cycles] [--samples 16] [--tag name]
Output: build/landmarks/denethor/<tag>_<view>.mp4 and <tag>_<view>_sheet.png

Everything is posed like the engine from MEC_LM_MinasTirith.gr2 + _Idle.gr2 (curves decoded with curvefit's
decoders: the stored knots and controls), skinned with the stored 4 weights per vertex; the city's static models
drawn with their baked textures; the flames = the shader-fire cards of his effects, on their bones, additive
(the fire photo through the flame silhouette; the game scrolls it, here it stands still).
"""
import math
import os
import re
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'capitals')]
sys.path.append(os.path.join(HERE, '..', '..', 'build', 'venv', 'lib', 'python%d.%d' % sys.version_info[:2],
                             'site-packages'))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import curvefit  # noqa: E402
import dds  # noqa: E402
import gr2  # noqa: E402
from landmarks import EFFECTS, OUT  # noqa: E402
from preview_lean import read_meshes  # noqa: E402
from render_gif import gmat  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
NAME = 'MEC_LM_MinasTirith'
DST = os.path.join(ROOT, 'build', 'landmarks', 'denethor')
SCALE = 0.25


class Anim:
    """Decoded tracks of the skinned model, evaluated in bulk for a list of times."""

    def __init__(self, path, model):
        r = gr2.read(path).root()
        self.T = float(r['Animations'][0]['Duration'])
        tg = [g for g in r['TrackGroups'] if g['Name'] == model][0]
        self.tr = {t['Name']: t for t in tg['TransformTracks']}

    def locals(self, times):
        """{bone: [4x4 local matrices per time]}"""
        out = {}
        ts = np.array(times) % self.T
        for bn, t in self.tr.items():
            pc, oc = t['PositionCurve']['CurveData'], t['OrientationCurve']['CurveData']
            pn, on = pc.members[0].name, oc.members[0].name
            if pn.endswith('DaK32fC32f'):                # v5: free-knot float curves (the one fall)
                U, C = curvefit.decode_float(pc.value)
                P = curvefit.basis_matrix_u(ts, U) @ C
            elif pn.endswith('D3K8uC8u'):
                P = curvefit.PosTrack(pc.value).at(ts)
            elif pn.endswith('D3Constant32f'):
                P = np.tile(pc.value['Controls'], (len(ts), 1))
            else:
                P = np.zeros((len(ts), 3))
            if on.endswith('DaK32fC32f'):
                U, C = curvefit.decode_float(oc.value)
                Q = curvefit.basis_matrix_u(ts, U) @ C
                Q = Q / np.linalg.norm(Q, axis=1, keepdims=True)
            elif on.endswith('D4nK16uC15u'):
                qt = curvefit.QuatTrack(oc.value)
                Q = qt.at(qt.matrix(ts))
            else:
                Q = np.tile([0.0, 0.0, 0.0, 1.0], (len(ts), 1))
            Ms = []
            for p, q in zip(P, Q):
                M = np.eye(4)
                M[:3, :3] = curvefit.quat_to_mat(q)
                M[:3, 3] = p
                Ms.append(M)
            out[bn] = Ms
        return out


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []

    def opt(k, d):
        return argv[argv.index(k) + 1] if k in argv else d
    t0, t1, fps = float(opt('--t0', 0)), float(opt('--t1', 10)), float(opt('--fps', 24))
    view = opt('--view', 'follow')
    W, Hh = (int(x) for x in opt('--size', '960x540').split('x'))
    tag = opt('--tag', 'den')
    times = list(np.arange(t0, t1, 1.0 / fps))
    meshes = read_meshes(os.path.join(OUT, NAME + '.gr2'))
    anim = Anim(os.path.join(OUT, NAME + '_' + opt('--idle', 'Fall') + '.gr2'), NAME + '_Eye')   # Fall / Rest
    LOC = anim.locals(times)
    skel = [(m, b) for m, b, me in meshes if m == NAME + '_Eye'][0][1]
    # world matrices of the skinned model's bones per frame
    WORLD = []
    for fi in range(len(times)):
        w = {}
        for name, parent, rest, _inv in skel:
            L = Matrix(LOC[name][fi].tolist()) if name in LOC else rest
            w[name] = (w[skel[parent][0]] @ L) if parent >= 0 else L
        WORLD.append(w)
    inv = {n: i for n, _, _, i in skel}

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    skin_objs = []
    for model, bones, me in meshes:
        bm = bpy.data.meshes.new(me['name'])
        P = np.array(me['pos'], np.float64) * SCALE
        bm.from_pydata([tuple(p) for p in P], [], me['tris'])
        bm.update()
        uvl = bm.uv_layers.new()
        for poly in bm.polygons:
            for li in poly.loop_indices:
                u, v = me['uv'][bm.loops[li].vertex_index]
                uvl.data[li].uv = (u, 1.0 - v)
        bm.polygons.foreach_set('use_smooth', [True] * len(bm.polygons))
        img = dds.decode_dxt3(os.path.join(OUT, me['tex']))
        im = bpy.data.images.new(me['name'], img.shape[1], img.shape[0], alpha=True)
        im.pixels.foreach_set((np.flipud(img).astype(np.float32) / 255.0).ravel())
        mat = bpy.data.materials.new(me['name'])
        mat.use_nodes = True
        nt = mat.node_tree
        tn = nt.nodes.new('ShaderNodeTexImage')
        tn.image = im
        bsdf = nt.nodes['Principled BSDF']
        nt.links.new(tn.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = 0.85
        if model == NAME + '_Eye':          # the burning seams of his clothes glow (the bake's lava crust)
            nt.links.new(tn.outputs['Color'], bsdf.inputs['Emission Color'])
            bsdf.inputs['Emission Strength'].default_value = 0.6
        else:                                # cut-out sprites (the Tree's leaves): alpha test at 0.5 like the game
            mth = nt.nodes.new('ShaderNodeMath')
            mth.operation = 'GREATER_THAN'
            mth.inputs[1].default_value = 0.5
            nt.links.new(tn.outputs['Alpha'], mth.inputs[0])
            nt.links.new(mth.outputs[0], bsdf.inputs['Alpha'])
            try:
                mat.blend_method = 'CLIP'
            except Exception:
                pass
        bm.materials.append(mat)
        ob = bpy.data.objects.new(me['name'], bm)
        sc.collection.objects.link(ob)
        if model == NAME + '_Eye':
            binds = me['binds']
            Wt = np.zeros((len(P), len(binds)))
            for i, ws in enumerate(me['w']):
                for bi, w in ws:
                    Wt[i, bi] += w
            skin_objs.append((ob, np.array(me['pos'], np.float64), binds, Wt))
    # effects: bone -> card quads (static fire meshes)
    trig = open(os.path.join(OUT, 'FX_Triggers_%s.ftsxml' % NAME)).read()
    pairs = re.findall(r'event="([^"]+)" bone="([^"]+)"', trig)
    by_name = {e['name']: e for e in EFFECTS.values()}
    fx = []
    if '--nofire' in argv:
        pairs = []
    for ev, bone in pairs:
        e = by_name[ev]
        txt = open(os.path.join(OUT, e['file'])).read()
        mesh = re.search(r'Mesh file="([^"]+)"', txt).group(1)
        r = gr2.read(os.path.join(OUT, mesh)).root()
        for me in r['Meshes']:
            v = me['PrimaryVertexData']['Vertices'].value
            if isinstance(v, (bytes, bytearray)):
                recs = [struct.unpack_from('<15f', v, i * 60) for i in range(len(v) // 60)]
            else:
                recs = [tuple(x['Position']) + (0,) * 9 + tuple(x['TextureCoordinates0'][:2]) for x in v]
            mat = me['MaterialBindings'][0]['Material']
            texs = []

            def walk(o):
                if isinstance(o, dict):
                    for vv in o.values():
                        walk(vv)
                elif isinstance(o, list):
                    for vv in o:
                        walk(vv)
                elif isinstance(o, gr2.Variant):
                    walk(o.value)
                elif isinstance(o, str) and o.lower().endswith('.dds'):
                    texs.append(o)
            walk(mat)
            base = [t for t in texs if '_FireB' in t][0]
            mask = [t for t in texs if '_FireM' in t][0]
            fx.append((bone, [r_[0:3] for r_ in recs], [r_[12:14] for r_ in recs], base, mask))
    fmats = {}

    def fire_mat(base, mask):
        key = base + mask
        if key in fmats:
            return fmats[key]
        b = dds.decode_dxt3(os.path.join(OUT, base)).astype(np.float32) / 255.0
        m = dds.decode_dxt3(os.path.join(OUT, mask)).astype(np.float32) / 255.0
        if m.shape != b.shape:
            m = np.array(m[np.linspace(0, m.shape[0] - 1, b.shape[0]).astype(int)][:, np.linspace(
                0, m.shape[1] - 1, b.shape[1]).astype(int)])
        rgb = b[..., :3] * (b[..., 3:4] * m[..., 3:4])
        img = np.concatenate([rgb, np.ones_like(rgb[..., :1])], -1)
        im = bpy.data.images.new(key, img.shape[1], img.shape[0])
        im.pixels.foreach_set(np.flipud(img).ravel())
        mt = bpy.data.materials.new(key)
        mt.use_nodes = True
        nt = mt.node_tree
        nt.nodes.remove(nt.nodes['Principled BSDF'])
        tn = nt.nodes.new('ShaderNodeTexImage')
        tn.image = im
        em = nt.nodes.new('ShaderNodeEmission')
        em.inputs['Strength'].default_value = 2.2
        nt.links.new(tn.outputs['Color'], em.inputs['Color'])
        tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        ad = nt.nodes.new('ShaderNodeAddShader')
        nt.links.new(tr.outputs[0], ad.inputs[0])
        nt.links.new(em.outputs[0], ad.inputs[1])
        nt.links.new(ad.outputs[0], nt.nodes['Material Output'].inputs[0])
        try:
            mt.blend_method = 'BLEND'
        except Exception:
            pass
        fmats[key] = mt
        return mt
    fx_objs = []
    for bone, pos, uvs, base, mask in fx:
        n = len(pos) // 4
        bm = bpy.data.meshes.new('fx')
        bm.from_pydata([(0, 0, 0)] * len(pos), [], [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(n)])
        bm.update()
        uvl = bm.uv_layers.new()
        for poly in bm.polygons:
            for li in poly.loop_indices:
                u, v = uvs[bm.loops[li].vertex_index]
                uvl.data[li].uv = (u, 1.0 - v)
        bm.materials.append(fire_mat(base, mask))
        ob = bpy.data.objects.new('fx', bm)
        ob.visible_shadow = False
        sc.collection.objects.link(ob)
        fx_objs.append((ob, bone, np.array(pos)))
    # ground, light, world, camera
    bpy.ops.mesh.primitive_plane_add(size=900, location=(0, 0, -0.02))
    g = bpy.context.active_object
    gm = bpy.data.materials.new('g')
    gm.use_nodes = True
    gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.25, 0.3, 0.18, 1)
    g.data.materials.append(gm)
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 3.2
    sun.rotation_euler = (math.radians(48), math.radians(-22), math.radians(-35))
    sc.collection.objects.link(sun)
    wd = bpy.data.worlds.new('w')
    wd.use_nodes = True
    wd.node_tree.nodes['Background'].inputs['Color'].default_value = (0.5, 0.56, 0.66, 1)
    wd.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.7
    sc.world = wd
    eng = opt('--engine', 'eevee')
    if eng == 'eevee':
        sc.render.engine = 'BLENDER_EEVEE_NEXT'
        sc.eevee.taa_render_samples = int(opt('--samples', 16))
    else:
        sc.render.engine = 'CYCLES'
        sc.cycles.samples = int(opt('--samples', 16))
        sc.cycles.use_denoising = True
        sc.cycles.transparent_max_bounces = 128
    sc.render.resolution_x, sc.render.resolution_y = W, Hh
    sc.view_settings.view_transform = 'Standard'
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    cam.data.clip_end = 3000
    sc.collection.objects.link(cam)
    sc.camera = cam
    os.makedirs(os.path.join(DST, 'frames'), exist_ok=True)
    frames = []
    smooth_c = None
    for fi, t in enumerate(times):
        w = WORLD[fi]
        for ob, P0, binds, Wt in skin_objs:
            Ms = [np.array((w[b] @ inv[b]), dtype=np.float64).reshape(4, 4) for b in binds]
            Ph = np.c_[P0, np.ones(len(P0))]
            acc = np.zeros((len(P0), 3))
            for j, M in enumerate(Ms):
                acc += Wt[:, j:j + 1] * (Ph @ M.T)[:, :3]
            ob.data.vertices.foreach_set('co', (acc * SCALE).astype(np.float32).ravel())
            ob.data.update()
        for ob, bone, pos in fx_objs:
            M = np.array(w[bone].to_4x4(), dtype=np.float64).reshape(4, 4)      # effects hang on the bone itself
            Pw = (np.c_[pos.reshape(-1, 3), np.ones(len(pos))] @ M.T)[:, :3] * SCALE
            ob.data.vertices.foreach_set('co', Pw.astype(np.float32).ravel())
            ob.data.update()
        hips = np.array(w['hips'].to_translation()) * SCALE
        if view == 'follow':                  # a tracking camera, south-west of him and a little above
            c = hips if smooth_c is None else 0.75 * smooth_c + 0.25 * hips
            smooth_c = c
            loc = c + np.array([-9.0, -13.0, 6.0])
            tgt, lens = c + np.array([0, 0, 0.3]), 50
        elif view == 'side':                  # from the west, level with him
            c = hips if smooth_c is None else 0.75 * smooth_c + 0.25 * hips
            smooth_c = c
            loc, tgt, lens = c + np.array([-16.0, 0.0, 1.5]), c, 45
        elif view.startswith('track:'):       # a camera locked to him at an offset 'track:dx,dy,dz' (no lag)
            off = np.array([float(v) for v in view[6:].split(',')])
            loc, tgt, lens = hips + off, hips + np.array([0, 0, 0.3]), 50
        elif view == 'close':                 # the game's angle, zoomed on the prow
            loc, tgt, lens = np.array([0.0, -95.0, 150.0]), np.array([0.0, -22.0, 62.0]), 50
        else:                                 # the game's camera, the whole city
            loc, tgt, lens = np.array([0.0, -205.0, 255.0]), np.array([0.0, -6.0, 40.0]), 36
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = lens
        p = os.path.join(DST, 'frames', '%s_%s_%04d.png' % (tag, view, fi))
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        frames.append(p)
        print('frame %d/%d t=%.2f' % (fi + 1, len(times), t))
    mp4 = os.path.join(DST, '%s_%s.mp4' % (tag, view))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i',
                    os.path.join(DST, 'frames', '%s_%s_%%04d.png' % (tag, view)), '-pix_fmt', 'yuv420p',
                    '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2', mp4], check=True)
    py = os.path.join(ROOT, 'build', 'venv', 'bin', 'python')
    sel = frames[::max(1, len(frames) // 24)][:24]
    code = ('import sys; from PIL import Image; fs=[Image.open(p).convert("RGB") for p in sys.argv[2:]];'
            'c=6; r=(len(fs)+c-1)//c; w,h=fs[0].size; s=Image.new("RGB",(c*w//2,r*h//2));'
            '[s.paste(f.resize((w//2,h//2)),((i%c)*w//2,(i//c)*h//2)) for i,f in enumerate(fs)]; s.save(sys.argv[1])')
    sheet = os.path.join(DST, '%s_%s_sheet.png' % (tag, view))
    subprocess.run([py, '-I', '-c', code, sheet] + sel, check=True)
    print('preview:', mp4, sheet)


if __name__ == '__main__':
    main()
