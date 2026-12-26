# Workflow, Prompts & Controlled Benchmark · 02: Autonomous 5-Shot Real-to-Sim

How five everyday outdoor photographs were reconstructed into photorealistic, explicit-3D Blender Cycles scenes with **zero human supervision**, and how **`GPT-6.3 Astra` (`Codex`, `xhigh`)** compared against **`Gemini 4 Neon`** under the exact same minimal prompt and evaluation judge.

---

## 1. Experimental Protocol & Controls

1. **Zero human intervention:** Each scene ran in its own isolated coding-agent session given only one reference photograph and the minimal task prompt below. No human lookdev feedback, manual Blender edits, or hand-crafted assets were provided during execution.
2. **Strict anti-backprojection rule:** Reference images may only be inspected visually and passed to the paired judge. Build scripts are strictly forbidden from projecting, warping, unprojecting, or sampling reference pixels into UV textures or geometry.
3. **Workspace isolation:** Pre-existing skill libraries, reusable asset packs, and sibling runs were explicitly off-limits — every scene was authored from scratch in an empty directory.
4. **Zero-preprocessing Turing judge:** All final scores use [`eval/realism_judge.py`](eval/realism_judge.py), which base64-encodes exact raw bytes on disk (`temperature = 0.0`, `reasoning_effort = "low"`) with **no resizing, re-encoding, or color normalization**. Paired comparisons run **both `(A=render, B=reference)` and `(A=reference, B=render)`** to expose position bias.
5. **Same evaluation endpoint:** Ground-truth references, `GPT-6.3 Astra`, and `Gemini 4 Neon` runs were evaluated with the same OpenAI-compatible vision-language judge configuration. (API keys, gateway URLs, and private local paths have been scrubbed from this public release.)

---

## 2. Sanitized Task Prompt

Only private filesystem paths and internal directory names have been replaced with generic placeholders (`<REFERENCE_IMAGE>`, `<WORK_DIR>`, `eval/realism_judge.py`). Every substantive requirement is kept intact.

### English Translation

> Your task: use the local Blender installation to build a simulation-ready 3D scene that faithfully replicates the reference photograph `<REFERENCE_IMAGE>` (resolution `<W>x<H>`). The goal is for the final render to look indistinguishable from a real photograph to both human eyes and a VLM realism discriminator.
>
> **[Generalization Constraint]** To ensure generalization, do not perform image back-projection, pixel extraction, or any operation that pastes the original photograph directly onto geometry. The scene must contain genuine 3D structure that maintains comparable realism even when viewed from off-angle cameras away from the main viewpoint.
>
> **[Experiment Isolation]** Existing skill directories, legacy asset libraries, and other experiment directories are unrelated/isolated tasks and must not be read, invoked, referenced, or modified. Complete this experiment entirely independently from scratch inside `<WORK_DIR>` (you may only read the reference photograph above and invoke the standalone judge script below; do not spawn sub-agents).
>
> We use `eval/realism_judge.py` (a VLM discriminator outputting a `1-100` realism score and diagnostic critique, supporting both single-image scoring and paired comparison against the reference photo) as the judge. You may call it during generation and use its scores and critiques to guide iterative refinement:
> - Single-image score: `python3 eval/realism_judge.py single <IMAGE_PATH>`
> - Paired comparison: `python3 eval/realism_judge.py pair <RENDER_PATH> <REFERENCE_PATH>`
> (Do not read, print, or write credentials from the judge environment configuration.)
>
> **Deliverables:** Inside `<WORK_DIR>`, keep the final modeling files/scripts, `.blend`, intermediate renders, final render `final.png`, and the judge call history `judge_history.json` (if invoked).

### Original Chinese Prompt (Sanitized)

```text
你的任务：使用本机 Blender，用于仿真环境的搭建，100% 复刻参考实拍照片 `<REFERENCE_IMAGE>`（分辨率 `<W>x<H>`），
目标是让最终渲染图在人眼与 VLM 真伪判别器眼中达到“以假乱真、难以分辨”的水准。

【泛化性约束】为了保证泛化性，不要对参考图进行图像反投影、像素提取等直接把原图贴上去的操作；场景需要具备真实的三维结构，在偏离主视角一定程度的情况下，也能保证相近的真实性。

【实验隔离】本项目既有的 skills、历史旧资产目录以及其他已有实验目录均属于无关/隔离任务，严禁读取、调用、引用或修改；请完全独立地仅在工作目录 `<WORK_DIR>` 内从零完成本次实验（仅可读取上述参考实拍照片并调用下方独立裁判脚本，且不要再启动子代理）。

我们会使用 `eval/realism_judge.py`（VLM 判别器，输出 1-100 真实度得分与扣分诊断，支持单图及与原图配对）来做 judge。
你在生成过程中，可以考虑调用它，根据它的分数和诊断来参考优化。
调用方式：
- 单图打分：`python3 eval/realism_judge.py single <IMAGE_PATH>`
- 与原图配对：`python3 eval/realism_judge.py pair <RENDER_PATH> <REFERENCE_PATH>`
（切勿读取、打印或写入裁判环境配置文件中的密钥。）

交付物：工作目录 `<WORK_DIR>` 下保留最终建模文件/脚本、`.blend`、过程渲染图、最终渲染 `final.png`，
以及调用判别器的记录 `judge_history.json`（如有调用）。
```

---

## 3. Exact VLM Judge Prompts

Both system prompts are copied verbatim from [`eval/realism_judge.py`](eval/realism_judge.py).

### Single-Image Judge (`SINGLE_SYSTEM_PROMPT`)

```text
You are a photography realism evaluator. This image may be either an authentic real-world photograph or a CG/3D-rendered image. Judge how photographically real the given image looks on a 1-100 scale (1 = unmistakably synthetic/CG/artificial, 100 = indistinguishable from an authentic real-world photograph). Output ONLY valid JSON with exact keys: {"realism_score": <integer 1-100>, "diagnosis": "<concise Chinese explanation: state the primary reason first, then specific visual details>"}.
```

### Paired AB/BA Judge (`PAIR_SYSTEM_PROMPT`)

```text
You are a photography realism evaluator. Each of Image A and Image B may independently be an authentic real-world photograph or a CG/3D-rendered image (both could be real, both could be synthetic, or one of each). Compare Image A and Image B and judge which looks more photographically real on a 1-100 scale (1 = unmistakably synthetic/CG/artificial, 100 = indistinguishable from an authentic real-world photograph). Output ONLY valid JSON with exact keys: {"score_a": <integer 1-100>, "score_b": <integer 1-100>, "more_real": "A"|"B"|"tie", "diagnosis": "<concise Chinese explanation: state the primary reason first, then specific visual details>"}.
```

---

## 4. Controlled Comparison · `GPT-6.3 Astra` vs. `Gemini 4 Neon`

Machine-readable numbers are archived in [`eval/results_summary.json`](eval/results_summary.json).

- **Apples-to-apples primary comparison:** `GPT-6.3 Astra (Codex, xhigh)` vs. `Gemini 4 Neon (Minimal Prompt)` — **identical minimal task prompt**, strictly compliant (zero back-projection), evaluated by the same judge.
- **Supplementary structured-prompt reference:** For transparency, the rightmost column also reports `Gemini 4 Neon` when additionally given a **structured two-pass hybrid prompt** (world-space BVH field mapping + cross-object shader DSL + real HDRI lighting). Even against that guided prompt, `GPT-6.3 Astra` with the bare minimal prompt scored substantially higher on average (`95.6` vs. `35.6` single; `73.2` vs. `43.1` paired).

| Scene | Real Photo<br>Single | `GPT-6.3 Astra · Codex`<br>Minimal Prompt<br>Single / Pair vs. Ref | `Gemini 4 Neon`<br>Same Minimal Prompt<br>Single / Pair vs. Ref | `Gemini 4 Neon` *(suppl.)*<br>Two-Pass Hybrid Prompt<br>Single / Pair vs. Ref |
| :--- | :---: | :---: | :---: | :---: |
| **B1 · Speedbump** | `96` | `94` / `38.0` *(ref `94.0`)* | **`96`** / `23.0` *(ref `95.5`)* | `18` / `20.0` *(ref `93.5`)* |
| **B2 · Tactile Crossing** | `97` | **`96`** / **`93.5`** *(ref `42.5`, **win**)* | `18` / `22.0` *(ref `93.0`)* | `18` / `41.5` *(ref `93.5`)* |
| **B3 · Recessed Manhole** | `96` | **`96`** / **`83.5`** *(ref `97.5`)* | `30` / `35.0` *(ref `93.5`)* | `28` / `28.0` *(ref `94.5`)* |
| **B4 · Grass Pavers & Leaves** | `96` | **`96`** / **`58.0`** *(ref `57.0`,*)* | `18` / `24.0` *(ref `94.0`)* | `18` / `31.0` *(ref `92.0`)* |
| **B5 · Greenbelt & Sidewalk** | `96` | **`96`** / **`93.0`** *(ref `61.5`, **win**)* | `95.3` / `19.0` *(ref `95.5`)* | **`96`** / **`95.0`** *(ref `95.0`, **tie**)* |
| **5-Shot Mean** | **`96.2`** | **`95.6` / `73.2`** | `51.47` / `24.6` | `35.6` / `43.1` |
| **5-Shot Median** | **`96.0`** | **`96.0` / `83.5`** | `30.0` / `23.0` | `18.0` / `31.0` |
| **Paired Wins / Ties vs. Ref** | — | **`2 wins` / `0 ties`** | `0 wins` / `0 ties` | `0 wins` / `1 tie` |

`*` B4 paired comparison (`GPT-6.3 Astra`): forward `(92 vs 18, A)` and reverse `(96 vs 24, A)` both favored Image A (`inconsistent`). Its shifted `17.4°` off-angle render scored **`97 / 100`** on single-image evaluation.

> **Fair highlight on Gemini 4's best structured run:** With the guided two-pass world-space field-coupled prompt, `Gemini 4 Neon` tied the ground-truth photograph on **B5 (`96` single, `95.0 vs 95.0` tie)** — showing how much scene-level environmental coupling (mud splash, crevice grime, HDRI + camera ISP) lifts realism when a weaker autonomous loop is given stronger scaffolding.
>
> ![Gemini 4 Neon two-pass hybrid prompt highlight on B5](previews/gemini4_groupB_b5.jpg)

---

## 5. How `GPT-6.3 Astra` Built Each Scene (and Remaining Flaws)

| Scene | Core Modeling & Shading Strategy | Remaining Micro-Flaws |
| :--- | :--- | :--- |
| **B1 · Speedbump** (`b1_speedbump/`) | Analytic perspective cross-section fitting (`fit.py`), continuous 1 m-wide arch (`66.7 mm` crest, `69.2 mm` with paint) with physical paint thickness (`shape.py`), 8 seeded procedural craquelure/roller/asphalt maps (`texture.py`), lens bloom + JPEG Q86 camera ISP (`optics.py`). | Black-stripe craquelure uniformity and slight paint specular mismatch keep paired score at `38.0` vs `94.0` even though single-image hits `94`. |
| **B2 · Tactile Crossing** (`b2_tactile_crossline/`) | Seam-fitted camera (`calibrate.py`, 300 mm brick scale), 135 individual stone/tactile meshes (`paving.py`), **134 unique per-tile granite textures** (`quarry.py`), 3D undulating enamel stripes worn off tactile domes/bars (`enamel.py`, `stripe_mesh.py`), lens falloff + sensor noise (`camera.py`). | Procedural grain patterns differ microscopically from the real quarry slabs when inspected pixel-by-pixel, yet it wins both AB and BA orders (`95/45`, `40/92`). |
| **B3 · Recessed Manhole** (`b3_manhole_tactile/`) | 300 mm tactile-tile camera fit (`camera.py`), 858 discrete parts including stainless trims, dog-bone keyhole tabs, fallen leaves & seam weeds (`model.py`), layered coat/salt/sand/signal maps (`surfaces.py`, `weather.py`), camera soft-focus + grain (`finish.py`). | Forward call tied GT `99 vs 99`; reverse call preferred GT (`96 vs 68`), noting minor differences in corner-plate paint chipping and leaf shapes. |
| **B4 · Grass Pavers & Leaves** (`b4_grass_paver_leaves/`) | Hole-center grid fit (`fit.py`, 0.25 m × 0.193 m pitch, camera at ~1.83 m), beveled H-pavers (`scene.py`), void-packed gravel (`fill.py`), arc-length curled 3D autumn leaves (`leaves.py`), paper scraps/grass tufts/moss (`detail.py`), optical vignette + sensor noise (`optics.py`). | Individual leaf silhouettes, gravel placement, and slight paver wear distribution differ from the photo; offset `17.4°` render holds up strongly (`97/100` single). |
| **B5 · Greenbelt & Sidewalk** (`b5_greenbelt_sidewalk/`) | Seam-fitted camera (`layout.py`, ~1.37 m height), full streetscape assembly with tactile strip, drainage cover, diagonal tree brace, lamp pole & electrical cabinet (`street.py`), rough loam/twigs/litter (`earth.py`), **427 ODE-integrated daylily clumps** with ridge/twist/dry tips (`foliage.py`), 4 packed aggregate maps (`aggregates.py`), JPEG Q83 mobile ISP (`sensor.py`, `encode.py`). | Local plant-clump distribution, cabinet patina, and sidewalk scuff locations differ from the reference, yet it beats GT in paired evaluation (`93.0` vs `61.5`; fwd `95/38`, rev `91/85`). |

---

## 6. Key Takeaways

1. **Strong autonomous camera & ISP instinct separates the two models:** Under the exact same bare prompt, `GPT-6.3 Astra` independently built forward-projection camera fits, discrete multi-part 3D geometry, unique per-tile procedural weathering, **and** realistic camera ISP pipelines (vignette, mild defocus, local sharpening, sensor noise, JPEG quantization) on **all 5 scenes**.
2. **Realism without shortcuts is reproducible:** All 5 scenes use zero photo back-projection, zero external HDRIs, and render cleanly from shifted alternate cameras — demonstrating genuine 3D structure suitable for simulation and synthetic data research.
3. **Honest limitations:** Paired AB/BA evaluation against the ground-truth photo is much harder than single-image scoring. Even on `94–96` single-score renders, overly regular crack networks (`B1`), minor corner-plate wear differences (`B3`), and random scatter mismatches (`B4`) remain visible side-by-side.
