# Loading-screen pictures (Dawn of Man)

The pack replaces some civs' Dawn of Man pictures with full-screen 3840×2160 images. They are uncompressed
A8R8G8B8 DDS files at `src/MEC/<Civ>/Art/DOM_<Civ>.dds`, and every file listed in
`tools/splash/MEDLC_FullscreenDOM.lua` (name + pixel size) is stretched to cover the screen by the pack's
front-end `LoadScreen.lua` override (`build_dlc.build_loadscreen()`). Other civs keep the stock 1024×768 box.

**Composition rule:** the civ's info panel covers screen x 0.49–0.67, y 0.28–0.70. Keep faces, figures and
landmarks out of it; dark sky, smoke or plain there reads best.

| Civ | Picture | How it was made |
|---|---|---|
| Hobbits | a hobbit hole's green door under an oak, the Shire at golden hour | **ComfyUI** (2026-12-07): `tools/splash/ai/hobbits_prompt.txt` (seed 7) + `finish.py`. The older Blender scene (`shire.py` + `post.py`) no longer ships |
| High Elves | Rivendell in a gorge at autumn sunset | Blender: `tools/splash/elves.py` + `post.py --ray_gain 0.4 --exposure 1.18 --ray_top 0.3` |
| Goblins (Moria) | the Bridge of Khazad-dûm: the Balrog wreathed in fire (sword and whip) over a goblin horde on the left, the lone grey wizard with his staff of white light on the bridge on the right, the abyss and the Dwarrowdelf's pillars under the panel | **ComfyUI** (2026-12-07): `tools/splash/ai/moria_prompt.txt` (seed 11 of 11/23/37/5) + `finish.py` → `src/MEC/Goblins/Art/DOM_Goblins.dds` (overrides the original mod's picture) |
| Mordor | the Dark Lord on a crag, Mount Doom, Barad-dûr | **ComfyUI** (2026-12-07): `tools/splash/ai/mordor_prompt_v2.txt` (seed 11) + `finish.py`. The older Blender scene (`mordor.py`, `sauron.py`, `post_mordor.py`) is kept but no longer ships |

## Two ways to make one

### 1. AI image generation (ComfyUI, local GPU) — preferred for painterly/cinematic scenes

A local ComfyUI install lives in `~/Apps/Comfy` (outside this repo; read its `README.md`). It runs on the
RX 6900 XT (16 GB, ROCm). Commands in `~/Apps/Comfy/bin` (also on PATH in an interactive shell):

- `comfy-start --bg` / `comfy-stop` — the server (http://127.0.0.1:8188). **Stop it before the user plays:** it
  holds 10–16 GB of VRAM.
- `comfy-gen` — queues a text-to-image (or `--init-image` img2img) job and saves PNGs to `--out-dir`.

Models installed:

| `--model` | Model | Speed | Notes |
|---|---|---|---|
| `flux2` | FLUX.2 dev (Q6_K GGUF, Mistral-3 24B text encoder on GPU) | 1920×1088, 28 steps: ~15 min | **RAM hog: ~52 GB resident** (weights offloaded at fp16). Ran the 62 GB machine out of memory with Steam/browser open on 2026-12-07; only use with everything else closed |
| `qwen` (default) | Qwen-Image 2.1 (Q8 GGUF, Qwen3-VL text encoder on CPU) | 1664×928, 30 steps: ~5 min | **use this.** Strong prompt adherence (placement words work), cinematic results; made the Mordor picture |

Also: `RealESRGAN_x4plus` upscaler (`--upscale` saves a 3840×2160 copy), TRELLIS.2 image→3D, and
`blender-gpu` (Blender 5.3 with HIP, Cycles on the GPU — ~3× faster than the CPU-only system Blender).

Workflow:
```bash
comfy-start --bg
cd tools/splash/ai
# drafts: several seeds, compare
comfy-gen --prompt-file mordor_prompt.txt --width 1664 --height 928 --steps 30 --seed 11 --out-dir build/splash/ai
# final: hi-res pass on the chosen draft (same seed + prompt), plus a 3840x2160 Real-ESRGAN copy
comfy-gen --prompt-file mordor_prompt.txt --init-image <draft>.png --denoise 0.35 \
          --width 2560 --height 1440 --steps 45 --seed 11 --upscale --out-dir build/splash/ai
python3 tools/splash/ai/finish.py <final>_4k_00001_.png src/MEC/Mordor/Art/DOM_Mordor.dds --panel preview.png
comfy-stop
```
- **Watch RAM** (62 GB, no swap). Switching from Qwen to FLUX.2 in one server session got the server killed
  (`comfy-gen` then fails with `ConnectionResetError`); FLUX.2 alone still filled RAM. Never mix models in one
  session (`comfy-stop` / `comfy-start --bg` between them), and run a watchdog that calls `comfy-stop` when
  MemAvailable drops below ~5 GB. `comfy.log` is overwritten on every start.
- A different width/height with the same seed gives a different picture: finalize drafts with `--init-image`.
- Don't generate natively above 2560×1440 (VRAM); use `--upscale` for 4K.
- Write placement into the prompt ("on the left third", "far right distance", "the middle is an empty plain")
  so the info panel area stays empty.
- `finish.py` crops to 16:9, can grade (`--exposure`, `--contrast`, `--vignette`) and writes the DDS.

### 2. Blender scenes (procedural, Cycles)

`tools/splash/*.py` build the scene, render EXR passes (`build/splash/<name>_rgb.exr`, `_z.exr`, `_meta.json`),
and `post.py` / `post_mordor.py` add haze, bloom, tonemap and grain and write the DDS. Use this when the picture
must show the game's own landmark model (Rivendell does). Use `~/Apps/Comfy/bin/blender-gpu` instead of the
CPU-only system `blender` for much faster renders (Cycles → GPU Compute → HIP).

## Ship it

1. Put the DDS at `src/MEC/<Civ>/Art/DOM_<Civ>.dds` and add its size to `MEDLC_FullscreenDOM.lua`.
2. `python3 tools/build.py && python3 tools/build_dlc.py --zip`, install, move the game cache away.
