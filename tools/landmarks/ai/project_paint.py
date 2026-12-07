"""Paint a TRELLIS.2 mesh with the picture it was made from (2026-12-07, the AI Balrog).

TRELLIS keeps the shape of the picture well but not its colours: the Balrog's network of glowing lava seams came back
as a few orange specks on black. This projects the source picture back onto the mesh from the picture's own view:

  1. the view: an orthographic camera looking at the mesh's front (-Y) from `pitch` degrees above, fitted by the
     best overlap of the mesh's silhouette with the picture's (the background is plain grey: |pixel - corner| mask);
  2. the GLB's own UV layout: every texel's 3D position and normal, baked (Cycles, EMIT);
  3. a depth map from that view (z-buffer of the dense mesh's points): texels hidden from the view keep the GLB's
     colour, visible ones take the picture's, weighted by how squarely they face the view.

Writes <out>.png: a new base-colour texture in the GLB's UV layout (glbmesh.load(..., albedo=<out>.png)), and
<out>_fit.png: the picture with the fitted silhouette outline (check it).

Run: blender -b --factory-startup -P tools/landmarks/ai/project_paint.py -- <mesh.glb> <picture.png> <out> [px]
"""
import math
import sys

import bpy
import numpy as np

argv = sys.argv[sys.argv.index('--') + 1:]
GLB, PIC, OUT = argv[:3]
PX = int(argv[3]) if len(argv) > 3 else 4096
ZB = 768                    # depth map resolution


def load_glb():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=GLB)
    ob = [o for o in bpy.data.objects if o.type == 'MESH'][0]
    me = ob.data
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', v)
    v = v.reshape(-1, 3) @ np.array(ob.matrix_world.to_3x3()).T + np.array(ob.matrix_world.translation)
    img = None
    for nd in ob.active_material.node_tree.nodes:
        if nd.type == 'TEX_IMAGE' and any(l.to_socket.name == 'Base Color' for l in nd.outputs['Color'].links):
            img = nd.image
    return ob, v, img


def picture():
    """The picture and its figure mask. Best: TRELLIS's own input crop (*_input_*.png: background removed by
    BiRefNet, filled black), so the mask is exact; else a plain background (distance from the corners' colour)."""
    from PIL import Image
    from scipy import ndimage
    a = np.asarray(Image.open(PIC).convert('RGB')).astype(np.float32) / 255.0
    corners = np.concatenate([a[:8, :8].reshape(-1, 3), a[:8, -8:].reshape(-1, 3)])
    if corners.max() < 0.01:
        mask = a.max(-1) > 1.5 / 255.0
    else:
        mask = np.abs(a - np.median(corners, 0)).max(-1) > 0.06
    mask = ndimage.binary_opening(mask, iterations=2)      # (holes kept: the gaps between arms and body fit the view)
    return a, mask


def axes(pitch, yaw):
    """Right, up, towards-camera unit vectors of the view (pitch above the horizon, yaw round Z)."""
    p, y = math.radians(pitch), math.radians(yaw)
    d = np.array((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)))     # mesh -> camera
    right = np.array((math.cos(y), math.sin(y), 0.0))
    up = np.cross(d, right)
    up /= np.linalg.norm(up)
    return right, up, d


def proj(pts, right, up, d, dist):
    """Image-plane coordinates of the points: orthographic (dist None) or a pinhole camera at dist along d."""
    if dist is None:
        return pts @ right, pts @ up
    z = dist - pts @ d
    return (pts @ right) / z, (pts @ up) / z


def splat_mask(pts, right, up, H, W, box, d=None, dist=None):
    """The silhouette of the points in a picture-sized grid, fitted into the picture mask's bounding box."""
    x, y = proj(pts, right, up, d, dist)
    x0, x1, y0, y1 = x.min(), x.max(), y.min(), y.max()
    r0, r1, c0, c1 = box
    s = min((c1 - c0) / (x1 - x0), (r1 - r0) / (y1 - y0))
    col = c0 + (x - x0) * s + ((c1 - c0) - (x1 - x0) * s) / 2
    row = r1 - (y - y0) * s - ((r1 - r0) - (y1 - y0) * s) / 2
    m = np.zeros((H, W), bool)
    m[np.clip(row.astype(int), 0, H - 1), np.clip(col.astype(int), 0, W - 1)] = True
    from scipy import ndimage
    m = ndimage.binary_closing(m, iterations=3)
    return m, (x0, y0, s, c0 + ((c1 - c0) - (x1 - x0) * s) / 2, r1 - ((r1 - r0) - (y1 - y0) * s) / 2)


def _try(sub, mask, box, pitch, yaw, dist, best):
    H, W = mask.shape
    r, u, d = axes(pitch, yaw)
    m, tr = splat_mask(sub, r, u, H, W, box, d, dist)
    iou = (m & mask).sum() / (m | mask).sum()
    return (iou, pitch, yaw, dist, tr) if best is None or iou > best[0] else best


def fit(pts, mask):
    H, W = mask.shape
    rows, cols = np.nonzero(mask)
    box = (rows.min(), rows.max(), cols.min(), cols.max())
    sub = pts[np.random.default_rng(0).choice(len(pts), min(len(pts), 400000), replace=False)]
    best = None
    for dist in (None, 6.0, 3.5, 2.5, 1.8, 1.4):         # the mesh is ~1 across: dist = camera distance / size
        for pitch in np.arange(-10.0, 60.1, 5.0):       # coarse, then fine round the best
            for yaw in np.arange(-25.0, 25.1, 5.0):
                best = _try(sub, mask, box, pitch, yaw, dist, best)
    p0, y0_, dist = best[1], best[2], best[3]
    for pitch in np.arange(p0 - 4.0, p0 + 4.1, 1.0):
        for yaw in np.arange(y0_ - 4.0, y0_ + 4.1, 1.0):
            best = _try(sub, mask, box, pitch, yaw, dist, best)
    print('project_paint: best view pitch %.1f yaw %.1f dist %s, silhouette IoU %.3f' % (
        best[1], best[2], best[3], best[0]))
    return best


def bake_maps(ob, px):
    """Position and normal (world) of every texel of the GLB's UV layout."""
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 1
    sc.cycles.device = 'CPU'
    mat = ob.active_material
    nt = mat.node_tree
    out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    em = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    res = {}
    for key in ('Position', 'Normal'):
        img = bpy.data.images.new('bake_' + key, px, px, float_buffer=True, alpha=True)
        img.colorspace_settings.name = 'Non-Color'
        tn = nt.nodes.new('ShaderNodeTexImage')
        tn.image = img
        nt.nodes.active = tn
        nt.links.new(geo.outputs[key], em.inputs['Color'])
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        bpy.ops.object.bake(type='EMIT', margin=4)
        a = np.empty(px * px * 4, np.float32)
        img.pixels.foreach_get(a)
        res[key] = a.reshape(px, px, 4)      # bottom row first (Blender)
        print('project_paint: baked', key)
    return res


def main():
    ob, verts, img = load_glb()
    me = ob.data
    me.calc_loop_triangles()
    tri = np.empty(len(me.loop_triangles) * 3, np.int64)
    me.loop_triangles.foreach_get('vertices', tri)
    tri = tri.reshape(-1, 3)
    pts = np.concatenate([verts, verts[tri].mean(1)])
    pic, mask = picture()
    H, W = mask.shape
    iou, pitch, yaw, dist, (x0, y0, s, cx0, ry0) = fit(pts, mask)
    r, u, d = axes(pitch, yaw)

    def to_pic(p):
        x, y = proj(p, r, u, d, dist)
        return ry0 - (y - y0) * s, cx0 + (x - x0) * s          # row, col (float)

    # the outline of the fit, for a check by eye
    from PIL import Image
    from scipy import ndimage
    m, _ = splat_mask(pts, r, u, H, W, (np.nonzero(mask)[0].min(), np.nonzero(mask)[0].max(),
                                        np.nonzero(mask)[1].min(), np.nonzero(mask)[1].max()), d, dist)
    edge = m ^ ndimage.binary_erosion(m, iterations=2)
    chk = (pic * 255).astype(np.uint8)
    chk[edge] = (0, 255, 255)
    Image.fromarray(chk).save(OUT + '_fit.png')

    # depth map (towards the camera = larger) in picture space at ZB resolution
    k = ZB / max(H, W)
    rr, cc = to_pic(pts)
    dep = pts @ d
    zb = np.full((ZB, ZB), -1e9, np.float32)
    ri = np.clip((rr * k).astype(int), 0, ZB - 1)
    ci = np.clip((cc * k).astype(int), 0, ZB - 1)
    np.maximum.at(zb, (ri, ci), dep)
    zb = ndimage.grey_dilation(zb, size=3)          # close the gaps between points (front surfaces win)
    ext = np.ptp(verts, 0).max()

    maps = bake_maps(ob, PX)
    P = maps['Position'][..., :3].reshape(-1, 3)
    N = maps['Normal'][..., :3].reshape(-1, 3)
    valid = maps['Position'][..., 3].reshape(-1) > 0.5
    pr, pc = to_pic(P)
    zr = np.clip((pr * k).astype(int), 0, ZB - 1)
    zc = np.clip((pc * k).astype(int), 0, ZB - 1)
    vis = valid & (P @ d >= zb[zr, zc] - 0.012 * ext)
    facing = np.clip((N @ d - 0.15) / 0.45, 0.0, 1.0)
    inside = (pr >= 0) & (pr < H - 1) & (pc >= 0) & (pc < W - 1)
    w = (vis & inside) * facing
    # bilinear sample of the picture
    r0 = np.clip(np.floor(pr).astype(int), 0, H - 2)
    c0 = np.clip(np.floor(pc).astype(int), 0, W - 2)
    fr = np.clip(pr - r0, 0, 1)[:, None]
    fc = np.clip(pc - c0, 0, 1)[:, None]
    col = (pic[r0, c0] * (1 - fr) * (1 - fc) + pic[r0 + 1, c0] * fr * (1 - fc) + pic[r0, c0 + 1] * (1 - fr) * fc
           + pic[r0 + 1, c0 + 1] * fr * fc)
    # the GLB's own texture at the bake's resolution (bottom row first like the bakes)
    gw, gh = img.size
    g = np.empty(gw * gh * 4, np.float32)
    img.pixels.foreach_get(g)
    g = g.reshape(gh, gw, 4)[..., :3]
    if gw != PX:
        g = np.asarray(Image.fromarray((np.clip(g, 0, 1) * 255).astype(np.uint8)).resize((PX, PX), Image.LANCZOS),
                       np.float32) / 255.0
    g = g.reshape(-1, 3)
    # (byte images: pixels are the stored sRGB values, as glbmesh.load reads them; float ones are linear)
    if img.is_float:
        g = np.clip(g, 0, 1) ** (1 / 2.2)
    outc = g * (1 - w[:, None]) + col * w[:, None]
    outc = outc.reshape(PX, PX, 3)[::-1]                       # top row first
    Image.fromarray((np.clip(outc, 0, 1) * 255 + 0.5).astype(np.uint8)).save(OUT + '.png')
    print('project_paint: %.1f%% of the texels painted from the picture -> %s.png' % (
        100.0 * (w > 0.5).sum() / max(1, valid.sum()), OUT))


main()
