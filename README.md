# SuperReal

Explicit 3D procedural modeling and physically based path tracing — built in code, aiming for photorealism without shortcuts. No 3D Gaussian Splatting, no point clouds, no video generation.

Every scene in this repository is constructed programmatically in Python, verified against physical dimensions and optical behavior, and rendered in Blender Cycles.

## Latest Release · 02: Autonomous 5-Shot Real-to-Sim (`GPT-6.3 Astra · Codex`)

Showcase thread on X: [Watch the 5-shot thread](https://x.com/Apogeeio42/status/2136334219865735295)

Five real-world outdoor photos reconstructed **autonomously with zero human supervision** by **`GPT-6.3 Astra` (`Codex`, `xhigh`)** into explicit, multi-view 3D Python scenes for Blender Cycles — **no photo back-projection, no external HDRIs** — evaluated against **`Gemini 4 Neon`** using the exact same minimal prompt and AB/BA VLM realism judge.

- **Single-image mean:** **`95.6 / 100`** vs. `51.5 / 100` (`Gemini 4 Neon`, identical minimal prompt) · Ground truth: `96.2 / 100`
- **Paired AB/BA mean vs. real photo:** **`73.2 / 100`** (`2 wins / 5`) vs. `24.6 / 100` (`0 wins / 5`)
- **Total explicit 3D budget:** **`3,439,304` faces · `157` packed procedural textures · `4,228` LOC Python**
- **Download `.blend` scenes & uncompressed `1080p` videos:** [Scene 02 Guide & Downloads](scenes/02_autonomous_5shot_real2sim/README.md) · [Prompts & Controlled Comparison](scenes/02_autonomous_5shot_real2sim/WORKFLOW.md) · [Release `v0.2.0-autonomous-5shot`](https://github.com/apogeeio/SuperReal/releases/tag/v0.2.0-autonomous-5shot)

![5-shot autonomous comparison: real photo vs GPT-6.3 Astra vs Gemini 4 Neon](scenes/02_autonomous_5shot_real2sim/previews/hero_comparison_5shot.jpg)

![Off-angle 3D verification across B1-B5](scenes/02_autonomous_5shot_real2sim/previews/off_angle_5shot.jpg)

## Previous Release · 01: 550 ml Nongfu Spring

Showcase post on X: [Watch the 14s render](https://x.com/Apogeeio42/status/2135275978742194380)

- **Download Standalone `.blend` (recommended — zero setup, open & press `F12`):**
  [nongfu_bottle_550ml_standalone_16k.blend](https://github.com/apogeeio/SuperReal/releases/download/v0.1.0-nongfu-spring/nongfu_bottle_550ml_standalone_16k.blend) (368.6 MB — all 4K textures + 16K CC0 HDRI packed)
- **Download Lite `.blend` (4K textures packed, pair with `download_hdri.sh`):**
  [nongfu_bottle_550ml_lite.blend](https://github.com/apogeeio/SuperReal/releases/download/v0.1.0-nongfu-spring/nongfu_bottle_550ml_lite.blend) (11.0 MB)
- **Download 1080p Showcase Video:**
  [nongfu_showcase_1080p.mp4](https://github.com/apogeeio/SuperReal/releases/download/v0.1.0-nongfu-spring/nongfu_showcase_1080p.mp4) (17.7 MB, 14s seamless orbit, `1080×1920 @ 30 fps`)

| Clay / Geometry Diagnostics | Final Cycles Render (`Cam_01_Hero_Front`) |
| :---: | :---: |
| ![Clay diagnostics](scenes/01_nongfu_spring_550ml/previews/clay_diagnostics.jpg) | ![Hero front render](scenes/01_nongfu_spring_550ml/previews/hero_front.jpg) |

![14s Showcase Video Storyboard](scenes/01_nongfu_spring_550ml/previews/video_storyboard.jpg)

## Scenes

SuperReal is an evolving multi-scene series. New scenes will be added here as each one reaches production quality.

| # | Scene | Engine | Specs | Docs & Workflow | Download |
| :---: | :--- | :--- | :--- | :--- | :--- |
| 02 | **Autonomous 5-Shot Real-to-Sim** (`02_autonomous_5shot_real2sim`) | Blender Cycles (5.2+) | 5 scenes · 3.44M faces · 157 packed maps · 4,228 LOC · `95.6` single / `73.2` pair (`2` wins vs. real) | [Scene Guide](scenes/02_autonomous_5shot_real2sim/README.md) · [Prompts & Benchmark](scenes/02_autonomous_5shot_real2sim/WORKFLOW.md) | [Release `v0.2.0-autonomous-5shot`](https://github.com/apogeeio/SuperReal/releases/tag/v0.2.0-autonomous-5shot) |
| 01 | **550 ml Nongfu Spring** (`01_nongfu_spring_550ml`) | Blender Cycles (5.2+ / 5.3) | 337k faces · 657k tris · watertight · `98.0%` silhouette IoU · `0.227 mm` wall · `549.4 ml` water | [Scene Guide](scenes/01_nongfu_spring_550ml/README.md) · [Workflow & Prompts](scenes/01_nongfu_spring_550ml/WORKFLOW.md) | [Standalone `.blend`](https://github.com/apogeeio/SuperReal/releases/download/v0.1.0-nongfu-spring/nongfu_bottle_550ml_standalone_16k.blend) |

## Quickstart

1. Download any standalone `.blend` from Scene 01 or Scene 02 above (no extra files required).
2. Open it in **Blender 5.2.6 LTS** or **5.3+**.
3. Enable GPU rendering if available: `Edit > Preferences > System > Cycles Render Devices` (OptiX / Metal / HIP).
4. Press **`F12`** to render in Cycles.

Want to rebuild from pure Python instead? See [`scenes/02_autonomous_5shot_real2sim/README.md`](scenes/02_autonomous_5shot_real2sim/README.md#rebuild-from-scratch) or [`scenes/01_nongfu_spring_550ml/README.md`](scenes/01_nongfu_spring_550ml/README.md#rebuild-from-scratch).

## License & Notes

- **Code & documentation:** [MIT License](LICENSE).
- **Scene 02 reference photos:** Author-captured outdoor streetscape photographs with EXIF, XMP, ICC, and HDR gain-map metadata stripped, published strictly for non-commercial computer graphics and real-to-sim research reproducibility.
- **Scene 01 environment HDRI:** `chinese_garden` from [Poly Haven](https://polyhaven.com/a/chinese_garden) under **CC0 1.0 Universal**.
- **Trademark disclaimer:** Any recognizable commercial product likeness and packaging artwork (such as Nongfu Spring) is reconstructed strictly for non-commercial computer graphics, procedural modeling, and path-tracing research and education. All trademarks remain the property of their respective owners; this project is not affiliated with or endorsed by any brand.
