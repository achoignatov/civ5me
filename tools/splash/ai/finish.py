"""Turn an AI-generated picture (ComfyUI, see docs/SPLASH.md) into a loading-screen DDS.

  python3 tools/splash/ai/finish.py in.png out.dds [--panel preview.png] [--exposure 1.0] [--contrast 1.0]
                                    [--vignette 0.0]

Fits the image to 3840x2160 (scale to cover, centre crop), applies an optional light grade and writes an
uncompressed A8R8G8B8 DDS (the format the other DOM_*.dds pictures use). --panel also saves a preview with the
loading screen's info panel outlined (screen x 0.49-0.67, y 0.28-0.70), to check the composition.
Needs only numpy + Pillow (system python), no Blender.
"""
import sys, struct, argparse
import numpy as np
from PIL import Image, ImageDraw

W, H = 3840, 2160


def save_dds(path, rgb8):
    h, w, _ = rgb8.shape
    hdr = struct.pack('<4sIIIIIII44x', b'DDS ', 124, 0x1 | 0x2 | 0x4 | 0x8 | 0x1000, h, w, w * 4, 0, 1)
    pf = struct.pack('<IIIIIIII', 32, 0x41, 0, 32, 0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000)
    caps = struct.pack('<IIII4x', 0x1000, 0, 0, 0)
    bgra = np.empty((h, w, 4), np.uint8)
    bgra[..., 0], bgra[..., 1], bgra[..., 2], bgra[..., 3] = rgb8[..., 2], rgb8[..., 1], rgb8[..., 0], 255
    with open(path, 'wb') as f:
        f.write(hdr + pf + caps + bgra.tobytes())


def main():
    p = argparse.ArgumentParser()
    p.add_argument('src'); p.add_argument('dds')
    p.add_argument('--panel'); p.add_argument('--exposure', type=float, default=1.0)
    p.add_argument('--contrast', type=float, default=1.0); p.add_argument('--vignette', type=float, default=0.0)
    a = p.parse_args()

    im = Image.open(a.src).convert('RGB')
    s = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x0, y0 = (im.width - W) // 2, (im.height - H) // 2
    im = im.crop((x0, y0, x0 + W, y0 + H))

    f = np.asarray(im, np.float32) / 255.0
    f = f * a.exposure
    if a.contrast != 1.0:
        f = np.clip((f - 0.5) * a.contrast + 0.5, 0, None)
    if a.vignette:
        u = np.linspace(-1, 1, W)[None, :]; v = np.linspace(-1, 1, H)[:, None]
        f *= (1 - a.vignette * np.clip(u * u * 0.6 + v * v * 0.8, 0, 1) ** 1.5)[..., None]
    rgb8 = (np.clip(f, 0, 1) * 255 + 0.5).astype(np.uint8)
    save_dds(a.dds, rgb8)
    print('wrote', a.dds, rgb8.shape)

    if a.panel:
        pv = Image.fromarray(rgb8).resize((1920, 1080), Image.LANCZOS)
        ImageDraw.Draw(pv).rectangle((0.49 * 1920, 0.28 * 1080, 0.67 * 1920, 0.70 * 1080), outline=(0, 255, 0), width=3)
        pv.save(a.panel)
        print('wrote', a.panel)


if __name__ == '__main__':
    main()
