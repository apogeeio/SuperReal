<img src="assets/icon.svg" width="64" height="64" alt="SuperReal">

# SuperReal

Explicit 3D procedural modeling and physically based path tracing — built in code, aiming for photorealism without shortcuts. No 3D Gaussian Splatting, no point clouds, no video generation.

Every scene in this repository is constructed programmatically in Python, verified against physical dimensions and optical behavior, and rendered in Blender Cycles.

## Latest Release · 01: 550 ml Nongfu Spring

Showcase post on X: [Watch the 14s render](https://x.com/Apogeeio42/status/2135275978742194380)

- **Download Standalone `.blend` (recommended — zero setup, open & press `F12`):**
  [nongfu_bottle_550ml_standalone_16k.blend](https://github.com/apogeeio/SuperReal/releases/latest/download/nongfu_bottle_550ml_standalone_16k.blend) (368.6 MB — all 4K textures + 16K CC0 HDRI packed)
- **Download Lite `.blend` (4K textures packed, pair with `download_hdri.sh`):**
  [nongfu_bottle_550ml_lite.blend](https://github.com/apogeeio/SuperReal/releases/latest/download/nongfu_bottle_550ml_lite.blend) (11.0 MB)
- **Download 1080p Showcase Video:**
  [nongfu_showcase_1080p.mp4](https://github.com/apogeeio/SuperReal/releases/latest/download/nongfu_showcase_1080p.mp4) (17.7 MB, 14s seamless orbit, `1080×1920 @ 30 fps`)

| Clay / Geometry Diagnostics | Final Cycles Render (`Cam_01_Hero_Front`) |
| :---: | :---: |
| ![Clay diagnostics](scenes/01_nongfu_spring_550ml/previews/clay_diagnostics.jpg) | ![Hero front render](scenes/01_nongfu_spring_550ml/previews/hero_front.jpg) |

![14s Showcase Video Storyboard](scenes/01_nongfu_spring_550ml/previews/video_storyboard.jpg)

## Scenes

SuperReal is an evolving multi-scene series. New scenes will be added here as each one reaches production quality.

| # | Scene | Engine | Specs | Docs & Workflow | Download |
| :---: | :--- | :--- | :--- | :--- | :--- |
| 01 | **550 ml Nongfu Spring** (`01_nongfu_spring_550ml`) | Blender Cycles (5.2+ / 5.3) | 337k faces · 657k tris · watertight · `98.0%` silhouette IoU · `0.227 mm` wall · `549.4 ml` water | [Scene Guide](scenes/01_nongfu_spring_550ml/README.md) · [Workflow & Prompts](scenes/01_nongfu_spring_550ml/WORKFLOW.md) | [Standalone `.blend`](https://github.com/apogeeio/SuperReal/releases/latest/download/nongfu_bottle_550ml_standalone_16k.blend) |

## Quickstart

1. Download **`nongfu_bottle_550ml_standalone_16k.blend`** above (no extra files required).
2. Open it in **Blender 5.2.6 LTS** or **5.3+**. It opens cleanly in clay (`Solid`) viewport looking through `Cam_01_Hero_Front`.
3. Enable GPU rendering if available: `Edit > Preferences > System > Cycles Render Devices` (OptiX / Metal / HIP).
4. Press **`F12`** to render at `1080×1920`, `256 spp` adaptive sampling with OpenImageDenoise.

Want to rebuild from pure Python instead? See [`scenes/01_nongfu_spring_550ml/README.md`](scenes/01_nongfu_spring_550ml/README.md#rebuild-from-scratch).

## License & Notes

- **Code & documentation:** [MIT License](LICENSE).
- **Environment HDRI:** `chinese_garden` from [Poly Haven](https://polyhaven.com/a/chinese_garden) under **CC0 1.0 Universal**.
- **Trademark disclaimer:** Any recognizable commercial product likeness and packaging artwork (such as Nongfu Spring) is reconstructed strictly for non-commercial computer graphics, procedural modeling, and path-tracing research and education. All trademarks remain the property of their respective owners; this project is not affiliated with or endorsed by any brand.
