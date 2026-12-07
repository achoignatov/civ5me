#!/usr/bin/env python3
"""TRELLIS.2 image -> textured 3D model (GLB) on the local ComfyUI, following Comfy's
3d_pixal3d_trellis2_image_to_model template (Trellis.2 branch).
Usage: python3 to_3d.py <reference.png> [seed] [1024] [name] [out_dir]  (civ5me copy of ~/Pictures/tmp/sentient6_3d/to_3d.py)"""
import sys, json, time, urllib.request, urllib.parse
from importlib.machinery import SourceFileLoader
from pathlib import Path

cg = SourceFileLoader("cg", str(Path.home() / "Apps/Comfy/bin/comfy-gen")).load_module()
HERE = Path(sys.argv[5]).resolve() if len(sys.argv) > 5 else Path.cwd()
src = Path(sys.argv[1])
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 42
res = int(sys.argv[3]) if len(sys.argv) > 3 else 1024
name = sys.argv[4] if len(sys.argv) > 4 else f"trellis_s{seed}"

img = cg.upload_image(src)
SHAPE_VAE, TEX_VAE = ["shape_vae", 0], ["tex_vae", 0]
g = {
    # inputs / models
    "img": {"class_type": "LoadImage", "inputs": {"image": img}},
    "bgm": {"class_type": "LoadBackgroundRemovalModel", "inputs": {"bg_removal_name": "birefnet.safetensors"}},
    "bg": {"class_type": "RemoveBackground", "inputs": {"bg_removal_model": ["bgm", 0], "image": ["img", 0]}},
    "crop": {"class_type": "ImageCropToMask",
             "inputs": {"images": ["img", 0], "masks": ["bg", 0], "width": 1024, "height": 1024,
                        "pad_factor": 1.1, "grow_mask": 0, "background": "#000000"}},
    "dino": {"class_type": "CLIPVisionLoader", "inputs": {"clip_name": "dino_v3_vit_l.safetensors"}},
    "cond": {"class_type": "Trellis2Conditioning", "inputs": {"clip_vision_model": ["dino", 0], "image": ["crop", 0]}},
    "unet": {"class_type": "UNETLoader", "inputs": {"unet_name": "trellis_2_bf16.safetensors", "weight_dtype": "default"}},
    "shape_vae": {"class_type": "VAELoader", "inputs": {"vae_name": "trellis_2_shape_vae_bf16.safetensors"}},
    "tex_vae": {"class_type": "VAELoader", "inputs": {"vae_name": "trellis_2_texture_vae_bf16.safetensors"}},
    # stage 1: sparse structure
    "m1a": {"class_type": "CFGOverride", "inputs": {"model": ["unet", 0], "cfg": 1, "start_percent": 0.667, "end_percent": 1}},
    "m1b": {"class_type": "RescaleCFG", "inputs": {"model": ["m1a", 0], "multiplier": 0.7}},
    "m1": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["m1b", 0], "shift": 5}},
    "lat0": {"class_type": "EmptyTrellis2LatentStructure", "inputs": {"batch_size": 1}},
    "ks_struct": {"class_type": "KSampler", "inputs": {"model": ["m1", 0], "positive": ["cond", 0], "negative": ["cond", 1],
                  "latent_image": ["lat0", 0], "seed": seed + 14, "steps": 12, "cfg": 7.5,
                  "sampler_name": "euler", "scheduler": "normal", "denoise": 1}},
    "voxel": {"class_type": "VaeDecodeStructureTrellis2", "inputs": {"samples": ["ks_struct", 0], "vae": SHAPE_VAE, "resolution": "32"}},
    # stage 2: shape, then upsample to 1536
    "m2a": {"class_type": "CFGOverride", "inputs": {"model": ["unet", 0], "cfg": 1, "start_percent": 0.769, "end_percent": 1}},
    "m2": {"class_type": "RescaleCFG", "inputs": {"model": ["m2a", 0], "multiplier": 0.5}},
    "shape_st": {"class_type": "Trellis2ShapeStage", "inputs": {"positive": ["cond", 0], "negative": ["cond", 1], "voxel": ["voxel", 0]}},
    "ks_shape": {"class_type": "KSampler", "inputs": {"model": ["m2", 0], "positive": ["shape_st", 0], "negative": ["shape_st", 1],
                 "latent_image": ["shape_st", 2], "seed": seed, "steps": 20, "cfg": 7.5,
                 "sampler_name": "euler", "scheduler": "normal", "denoise": 1}},
    "up_st": {"class_type": "Trellis2UpsampleStage", "inputs": {"positive": ["shape_st", 0], "negative": ["shape_st", 1],
              "shape_latent": ["ks_shape", 0], "vae": SHAPE_VAE, "target_resolution": res}},
    "ks_up": {"class_type": "KSampler", "inputs": {"model": ["m2", 0], "positive": ["up_st", 0], "negative": ["up_st", 1],
              "latent_image": ["up_st", 2], "seed": seed, "steps": 12, "cfg": 7.5,
              "sampler_name": "euler", "scheduler": "simple", "denoise": 1}},
    "shape": {"class_type": "VaeDecodeShapeTrellis", "inputs": {"samples": ["ks_up", 0], "vae": SHAPE_VAE}},
    # stage 3: texture voxels
    "tex_st": {"class_type": "Trellis2TextureStage", "inputs": {"positive": ["up_st", 0], "negative": ["up_st", 1], "shape_latent": ["ks_up", 0]}},
    "ks_tex": {"class_type": "KSampler", "inputs": {"model": ["unet", 0], "positive": ["tex_st", 0], "negative": ["tex_st", 1],
               "latent_image": ["tex_st", 2], "seed": seed + 1, "steps": 12, "cfg": 1,
               "sampler_name": "euler", "scheduler": "normal", "denoise": 1}},
    "colors": {"class_type": "VaeDecodeTextureTrellis", "inputs": {"samples": ["ks_tex", 0], "vae": TEX_VAE, "shape_subdivides": ["shape", 1]}},
    # quick preview: vertex-coloured raw mesh
    "paint": {"class_type": "PaintMesh", "inputs": {"mesh": ["shape", 0], "voxel_colors": ["colors", 0]}},
    "paint_f": {"class_type": "MeshToFile3D", "inputs": {"mesh": ["paint", 0]}},
    "save_raw": {"class_type": "Save3DAdvanced", "inputs": {"model_3d": ["paint_f", 0], "filename_prefix": f"3d/{name}_vertexcolor",
                 "viewport_state": {}, "width": 1024, "height": 1024}},
    # final: remesh, decimate, unwrap, bake PBR maps
    "info": {"class_type": "GetMeshInfo", "inputs": {"mesh": ["shape", 0]}},
    "remesh": {"class_type": "RemeshMesh", "inputs": {"mesh": ["info", 0], "resolution": 768, "sign_mode": "solid",
               "sign_mode.fill": 20, "sign_mode.qef": False, "band": 1, "project_back": 0, "fix_poles": False,
               "smooth_iters": 20, "drop_small_components": 0.01, "precluster_max_verts": 20000000}},
    "decim": {"class_type": "DecimateMesh", "inputs": {"mesh": ["remesh", 0], "target_face_count": 700000, "placement_mode": "midpoint"}},
    "smooth": {"class_type": "MeshSmoothNormals", "inputs": {"mesh": ["decim", 0], "crease_angle": 180}},
    "unwrap": {"class_type": "UnwrapMesh", "inputs": {"mesh": ["smooth", 0], "segmenter": "pec", "resolution": 4096,
               "padding": 1, "weld_distance": 0.0002}},
    "bake": {"class_type": "BakeTextureFromVoxel", "inputs": {"mesh": ["unwrap", 0], "voxel_colors": ["colors", 0],
             "texture_size": 4096, "reference_mesh": ["shape", 0]}},
    "ao": {"class_type": "BakeAmbientOcclusion", "inputs": {"low_poly": ["unwrap", 0], "high_poly": ["remesh", 0],
           "resolution": 1024, "samples": 64, "max_distance": 0.71, "strength": 1, "bias": 0.01}},
    "nrm": {"class_type": "BakeNormalMapFromMesh", "inputs": {"low_poly": ["unwrap", 0], "high_poly": ["remesh", 0],
            "resolution": 2048, "cage_distance": 0.05, "ignore_backfaces": True}},
    "apply": {"class_type": "ApplyTextureToMesh", "inputs": {"mesh": ["unwrap", 0], "base_color": ["bake", 0],
              "metallic": ["bake", 1], "roughness": ["bake", 2], "occlusion": ["ao", 0], "normal_map": ["nrm", 0]}},
    "smooth2": {"class_type": "MeshSmoothNormals", "inputs": {"mesh": ["apply", 0], "crease_angle": 180}},
    "final_f": {"class_type": "MeshToFile3D", "inputs": {"mesh": ["smooth2", 0]}},
    "save": {"class_type": "Save3DAdvanced", "inputs": {"model_3d": ["final_f", 0], "filename_prefix": f"3d/{name}",
             "viewport_state": {}, "width": 1024, "height": 1024}},
    "save_in": {"class_type": "SaveImage", "inputs": {"images": ["crop", 0], "filename_prefix": f"{name}_input"}},
}

pid = cg.call("/prompt", {"prompt": g})["prompt_id"]
print("queued", pid, flush=True)
t0 = time.time()
while True:
    h = cg.call(f"/history/{pid}")
    if pid in h:
        st = h[pid]["status"]
        if st.get("status_str") == "error":
            print(json.dumps(st.get("messages"), indent=1)[-4000:]); sys.exit(1)
        if st.get("completed"):
            break
    time.sleep(3)
out = Path.home() / "Apps/Comfy/ComfyUI/output"
for node in h[pid]["outputs"].values():
    for key in ("images", "3d", "model_3d", "result"):
        for f in node.get(key, []) if isinstance(node.get(key), list) else []:
            if isinstance(f, dict) and "filename" in f:
                p = out / f.get("subfolder", "") / f["filename"]
                if p.exists():
                    dst = HERE / f["filename"]; dst.write_bytes(p.read_bytes()); print("saved", dst)
print(json.dumps(h[pid]["outputs"])[:1500])
print(f"took {time.time() - t0:.0f}s")
