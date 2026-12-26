# 02 · Autonomous 5-Shot Real-to-Sim Benchmark (Blender Cycles)

Five real-world outdoor ground and streetscape photographs reconstructed **autonomously with zero human supervision** by **`GPT-6.3 Astra` (`Codex`, `xhigh`)** into explicit, multi-view 3D Python scenes for Blender Cycles — with **zero image back-projection, zero external HDRIs, and zero pixel copying**.

This folder also includes our **controlled comparison against `Gemini 4 Neon`** using the exact same minimal prompt and evaluation judge, the sanitized **reference photos** (author-captured, EXIF/XMP-stripped), the **pure-Python rebuild scripts** (`4,228` LOC), and the **minimalist VLM realism judge** ([`eval/realism_judge.py`](eval/realism_judge.py)).

- **Showcase thread on X:** [Watch the 5-shot thread](https://x.com/Apogeeio42/status/2136334219865735295)
- **Exact prompts, judge protocol & full comparison:** [WORKFLOW.md](WORKFLOW.md)
- **Structured benchmark scores (JSON):** [eval/results_summary.json](eval/results_summary.json)

![5-shot side-by-side comparison: real photo vs GPT-6.3 Astra vs Gemini 4 Neon](previews/hero_comparison_5shot.jpg)

## Downloads (GitHub Releases · `v0.2.0-autonomous-5shot`)

Every standalone `.blend` embeds all of its procedurally generated textures internally with relative `//textures/` paths — download, open in **Blender 5.2.6 LTS+**, and press **`F12`**. Because X caps non-Premium uploads at 720p (~1 Mbps), the full-bitrate `1920×1080` looping showcase MP4s are hosted here as well.

| Scene | Standalone `.blend` | Size | Uncompressed `1080p` Loop Video | Size |
| :--- | :--- | :---: | :--- | :---: |
| **B1 · Speedbump** | [`b1_speedbump_standalone.blend`](https://github.com/apogeeio/SuperReal/releases/download/v0.2.0-autonomous-5shot/b1_speedbump_standalone.blend) | `114.44 MiB` | [`b1_speedbump_showcase_1080p.mp4`](https://github.com/apogeeio/SuperReal/releases/download/v0.2.0-autonomous-5shot/b1_speedbump_showcase_1080p.mp4) | `26.06 MiB` |
| **B2 · Tactile Crossing** | [`b2_tactile_crossline_standalone.blend`](https://github.com/apogeeio/SuperReal/releases/download/v0.2.0-autonomous-5shot/b2_tactile_crossline_standalone.blend) | `98.45 MiB` | [`b2_tactile_crossline_showcase_1080p.mp4`](https://github.com/apogeeio/SuperReal/releases/download/v0.2.0-autonomous-5shot/b2_tactile_crossline_showcase_1080p.mp4) | `27.90 MiB` |
| **B3 · Recessed Manhole** | [`b3_manhole_tactile_standalone.blend`](https://github.com/apogeeio/SuperReal/releases/download/v0.2.0-autonomous-5shot/b3_manhole_tactile_standalone.blend) | `104.88 MiB` | [`b3_manhole_tactile_showcase_1080p.mp4`](https://github.com/apogeeio/SuperReal/releases/download/v0.2.0-autonomous-5shot/b3_manhole_tactile_showcase_1080p.mp4) | `28.84 MiB` |
| **B4 · Grass Pavers & Leaves** | [`b4_grass_paver_leaves_standalone.blend`](https://github.com/apogeeio/SuperReal/releases/download/v0.2.0-autonomous-5shot/b4_grass_paver_leaves_standalone.blend) | `31.88 MiB` | [`b4_grass_paver_leaves_showcase_1080p.mp4`](https://github.com/apogeeio/SuperReal/releases/download/v0.2.0-autonomous-5shot/b4_grass_paver_leaves_showcase_1080p.mp4) | `43.95 MiB` |
| **B5 · Greenbelt & Sidewalk** | [`b5_greenbelt_sidewalk_standalone.blend`](https://github.com/apogeeio/SuperReal/releases/download/v0.2.0-autonomous-5shot/b5_greenbelt_sidewalk_standalone.blend) | `78.93 MiB` | [`b5_greenbelt_sidewalk_showcase_1080p.mp4`](https://github.com/apogeeio/SuperReal/releases/download/v0.2.0-autonomous-5shot/b5_greenbelt_sidewalk_showcase_1080p.mp4) | `45.95 MiB` |

> **Note:** Local `.blend` and `.mp4` release files are sanitized and excluded from Git history (see `.gitignore`). In Blender, pressing `F12` renders the Cycles compositor output directly; the command-line post-processing scripts (`optics.py`, `camera.py`, `finish.py`, `encode.py`) additionally apply camera ISP / JPEG sensor modeling.

## Off-Angle 3D Generalization Check

To verify true explicit 3D modeling rather than view-dependent image projection, every scene includes secondary cameras shifted significantly away from the reference viewpoint.

![Off-angle 3D verification across B1-B5](previews/off_angle_5shot.jpg)

## Verified Scene Specs (`GPT-6.3 Astra · Codex`)

Total across all 5 scenes: **`3,439,304` faces · `4,157,676` vertices · `157` packed procedural textures · `4,228` lines of Python**.

| ID | Folder | Resolution | Meshes | Vertices | Faces | Packed Maps | Python LOC | Cameras | Single / Pair vs. Ref |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :---: |
| **B1** | [`b1_speedbump/`](b1_speedbump/) | `1440×1080` | `5` | `633,521` | `629,510` | `8` | `730` | `01 / Reference`, `02 / Left baseline` | `94` / `38.0` (ref `94.0`) |
| **B2** | [`b2_tactile_crossline/`](b2_tactile_crossline/) | `1080×1440` | `135` | `977,008` | `954,772` | `134` | `759` | `01 \| Crossing`, `02 \| Oblique`, `03 \| Kerb` | `96` / **`93.5`** (ref `42.5`, **win**) |
| **B3** | [`b3_manhole_tactile/`](b3_manhole_tactile/) | `1080×1440` | `858` | `273,649` | `222,006` | `9` | `662` | `Handheld · primary`, `Inspection · side` | `96` / `83.5` (ref `97.5`) |
| **B4** | [`b4_grass_paver_leaves/`](b4_grass_paver_leaves/) | `1080×1440` | `35` | `895,241` | `716,699` | `2` | `1,070` | `Main view`, `Offset view • 17.4°` (`97` single) | `96` / `58.0` (ref `57.0`)* |
| **B5** | [`b5_greenbelt_sidewalk/`](b5_greenbelt_sidewalk/) | `1080×1440` | `365` | `1,378,257` | `916,317` | `4` | `1,007` | `01 \| Sidewalk`, `02 \| From the planting edge`, `03 \| From the tactile strip` | `96` / **`93.0`** (ref `61.5`, **win**) |

`*` In B4's paired AB/BA evaluation, both forward and reverse calls favored whichever image appeared as Image A (`position_consistent = false`), so the verdict is recorded as `inconsistent`.

## Directory Layout

```text
02_autonomous_5shot_real2sim/
├── README.md                  # Overview, downloads, specs & rebuild guide
├── WORKFLOW.md                # Sanitized prompts (EN/ZH), judge prompts & controlled comparison
├── eval/
│   ├── realism_judge.py       # Minimalist OpenAI-compatible VLM judge (Single & AB/BA swapped Pair)
│   └── results_summary.json   # Sanitized scores across GT, GPT-6.3 Astra & Gemini 4 Neon
├── references/                # 5 author-captured reference photos (EXIF/XMP/HDR metadata stripped)
├── previews/                  # Editorial comparison sheets & compact single-view JPEGs
├── b1_speedbump/              # 9 Python scripts (730 LOC)
├── b2_tactile_crossline/      # 8 Python scripts (759 LOC) + reproduce.sh
├── b3_manhole_tactile/        # 7 Python scripts (662 LOC)
├── b4_grass_paver_leaves/     # 14 Python scripts (1,070 LOC) + run.sh
└── b5_greenbelt_sidewalk/     # 12 Python scripts (1,007 LOC)
```

## Rebuild From Scratch

Tested with **Blender 5.2.6 LTS** (Cycles CPU/Metal) and Python 3 with `numpy`, `opencv-python`, `scipy`, and `pillow`. None of the build or rendering scripts load files from `references/`.

```bash
# B1 · Speedbump (1440x1080)
cd scenes/02_autonomous_5shot_real2sim/b1_speedbump
python3 texture.py top road
blender -b --factory-startup -t 5 --python-exit-code 1 -P scene.py -- final 84 100 pack alt

# B2 · Tactile Paving & Crossed Line (1080x1440)
cd ../b2_tactile_crossline
./reproduce.sh

# B3 · Recessed Manhole & Tactile Strip (1080x1440)
cd ../b3_manhole_tactile
python3 surfaces.py
python3 weather.py
OUT=main_raw SAVE=1 SPP=22 blender -b -t 6 --factory-startup --python-exit-code 1 -P model.py
python3 finish.py main_raw.png final.png

# B4 · Grass Pavers, Gravel & Fallen Leaves (1080x1440; pass DEVICE=CPU on non-Metal systems)
cd ../b4_grass_paver_leaves
DEVICE=CPU ./run.sh

# B5 · Greenbelt Verge & Sidewalk Streetscape (1080x1440)
cd ../b5_greenbelt_sidewalk
python3 aggregates.py
blender -b -t 5 --factory-startup --python-exit-code 1 -P build.py
```

## Running the VLM Realism Judge

[`eval/realism_judge.py`](eval/realism_judge.py) is a dependency-free Python client (stdlib only) that sends **raw, unmodified image bytes** to any OpenAI-compatible vision endpoint:

```bash
export OPENAI_BASE_URL="https://api.openai.com/v1"   # or any compatible gateway
export OPENAI_API_KEY="your-api-key"
export OPENAI_MODEL="your-vision-model"

# Single-image realism score (1-100 + diagnosis)
python3 scenes/02_autonomous_5shot_real2sim/eval/realism_judge.py single path/to/render.png

# Position-swapped AB/BA paired comparison against the reference photo
python3 scenes/02_autonomous_5shot_real2sim/eval/realism_judge.py pair \
  path/to/render.png \
  scenes/02_autonomous_5shot_real2sim/references/b2_tactile_crossline.jpg
```

You can also invoke each scene's sanitized wrapper script (`b1_speedbump/assess.py`, `b3_manhole_tactile/assess.py`, `b4_grass_paver_leaves/score.py`, `b5_greenbelt_sidewalk/score.py`), which automatically resolves `../eval/realism_judge.py` and `../references/`.

For the exact prompts, experimental controls, and full comparison against `Gemini 4 Neon`, read **[WORKFLOW.md](WORKFLOW.md)**.
