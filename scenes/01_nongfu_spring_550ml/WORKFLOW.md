# Workflow & Prompts · 01: 550 ml Nongfu Spring

How a 100% explicit, watertight 550 ml Nongfu Spring water bottle was built in Blender Cycles from Python — combining **~95 minutes of active AI coding/modeling** (Gemini 4 Neon) with **~half a day of human lookdev critique across 4 passes**.

> This document is a clean, edited English walkthrough of the actual research survey, starting prototype, and iterative refinement loop — focusing on the decisions, prompts, and visual fixes that drove the final result.

---

## 1. Inspiration & Reference Survey

Before writing a single line of Blender code, we surveyed photorealistic **explicit-3D** and physics-driven work posted on X (17 curated references spanning procedural modeling, physical deformation, and precision kinematics/shaders). Our rule from day one was strict: **real 3D geometry and physically based optics — no 3DGS, no point clouds, no video generation.**

### Primary Catalyst

- **Transparent PET plastic bottle street-scene photoreal rendering** — [`@gupon`](https://x.com/gupon/status/2134530320364101771)  
  This post proved that a single everyday transparent object — modeled explicitly with physically accurate refraction and sharp real-world lighting — can immediately cross the uncanny valley.

### Full Surveyed Reference List (17 Posts)

| Category | Reference | X Link |
| :--- | :--- | :--- |
| Photoreal 3D & Rendering | Transparent PET bottle street-scene fusion (`@gupon`) | [Post](https://x.com/gupon/status/2134530320364101771) |
| Photoreal 3D & Rendering | Code-driven Blender macro butterfly wings & feathers (658 prompts, `@ydmdv`) | [Post](https://x.com/ydmdv/status/2134625732886471142) |
| Photoreal 3D & Rendering | Three.js + SDF hybrid real-time interior photoreal lighting (`@ty_kra_lab`) | [Post](https://x.com/ty_kra_lab/status/2134730857613074644) |
| Photoreal 3D & Rendering | WebGPU + WGSL procedural rocks, moss & micro-flora (`@LuisBizarro`) | [Post](https://x.com/LuisBizarro/status/2134712340561977701) |
| Photoreal 3D & Rendering | C++ graphics pipeline recreating "pirate ship in a coffee cup" (`@petergostev`) | [Post](https://x.com/petergostev/status/2134444426130755726) |
| Photoreal 3D & Rendering | BlenderCLI ultra-high-poly anatomical human pipeline (23.16M tris, `@SamGCoder`) | [Post](https://x.com/SamGCoder/status/2134719641624998240) |
| Physics & Deformation | Thin-shell FEM hydraulic-press crushed aluminum can (58h, 20 papers, `@saturnddd`) | [Post](https://x.com/saturnddd/status/2134388371980226741) |
| Physics & Deformation | ThreadFit open-source real-time cloth solver (0.86 ms/char, `@dycwjb5992363`) | [Post](https://x.com/dycwjb5992363/status/2134526755847438392) |
| Physics & Deformation | NeDO ML-accelerated Blender cloth add-on (`@omakeworld_VRC`) | [Post](https://x.com/omakeworld_VRC/status/2134636820466119145) |
| Physics & Deformation | Three.js Rage Room multi-material fracture calibration (`@Linus_K_AI`) | [Post](https://x.com/Linus_K_AI/status/2134659825686520204) |
| Kinematics & Shaders | 1:1 fine finger pen-spinning mocap & trajectory reconstruction (`@eryidebiji`) | [Post](https://x.com/eryidebiji/status/2134221634269847689) |
| Kinematics & Shaders | Anatomy-constrained Blender gait & running mechanics (article) | [Article](https://x.com/i/article/2134484442400067584) |
| Kinematics & Shaders | Shader-driven millisecond-accurate stopwatch vs. video-gen artifacts (`@gokayfem`) | [Post](https://x.com/gokayfem/status/2134550045001146406) |
| Kinematics & Shaders | EnglandRPG open-source English countryside scene (`@SamGCoder`) | [Post](https://x.com/SamGCoder/status/2134570810618896737) |
| Kinematics & Shaders | Marker-driven tabletop finger-painting interaction (`@XRarchitect`) | [Post](https://x.com/XRarchitect/status/2134455139948019905) |
| Kinematics & Shaders | 3D spatial finger-painting AR overlay (`@XRarchitect`) | [Post](https://x.com/XRarchitect/status/2134792212945027329) |
| Kinematics & Shaders | Play as Salmon: interactive 3D web mini-game (`@petergostev`) | [Post](https://x.com/petergostev/status/2133740637417591225) |

---

## 2. Prologue — Starting from a Generic PET Bottle

A clear plastic bottle is an ideal first benchmark for photorealistic procedural 3D: there is no texture noise to hide behind, and the human eye instantly catches wrong wall thickness, blurry reflections, or broken total internal reflection.

Before pivoting to Nongfu Spring, we validated the core Blender Python + Cycles pipeline on a generic 2L PET bottle inspired by `@gupon`'s demo. That warm-up locked in three non-negotiable technical lessons carried directly into Scene 01:

1. **True watertight double walls, never thin-glass hacks:** Explicitly model both the outer and inner shell with real radial thickness (`~0.23 mm`) so light enters, bounces, and exits across physical air/PET/water interfaces.
2. **16K CC0 HDRI lighting:** Low-res HDRIs look soft and synthetic through curved refractive lenses. Switching to a sharp 16K outdoor EXR immediately restored believable specular bands and crisp refracted backgrounds.
3. **Keep surface relief below the total-internal-reflection threshold:** Overly steep ribs or aggressive micro-bump frequencies cause "shattered," noisy reflections along the bottle waist. Smooth low-slope profiles produce clean, glassy caustic highlights.

---

## 3. Building 550 ml Nongfu Spring — Turn-by-Turn Lookdev Loop

All five passes below are cleaned, concise English adaptations of the real human–agent collaboration loop (Gemini 4 Neon + Blender Cycles), starting at the pivot to Nongfu Spring.

### Pass 1 (`T19`) · High-Fidelity 550 ml Bottle + Lived-In Wear

**Human prompt (paraphrased):**
> The lighting pipeline looks good now. Let's move from the generic Japanese bottle to a familiar Chinese 550 ml mineral water bottle — start with Nongfu Spring. Aim for 100% geometric fidelity with water inside and the physical wrap-around label. Also, the bottle currently looks too sterile and pristine; add realistic real-world wear like subtle dust, scuffs, and hairline scratches.

**What was built:**
- First complete parametric bottle in [`build_nongfu_bottle.py`](build_nongfu_bottle.py): watertight double-walled PET shell (`~0.23 mm` wall thickness), nested water volume with capillary meniscus and submerged air bubbles (`IOR = 0.75`), physical 3D BOPP label with a `4 mm` lap seam, and a red PP screw cap with tamper ring and tear bridges.
- Initial 4K texture generator [`generate_textures.py`](generate_textures.py): label artwork plus subtle roughness, bump, scuff, and laser dot-matrix datecode maps — deliberately keeping **>90% of the PET optically clear** rather than foggy.
- Switched environment lighting to Poly Haven's CC0 16K `chinese_garden` HDRI.

---

### Pass 2 (`T20`) · Silhouette & Upper Shoulder Curvature Rebuild (`IoU = 98.0%`)

**Human prompt (paraphrased):**
> The overall silhouette is off — the upper section widens way too fast right below the cap. Look up official reference photos and fix the big shape first: on a real Nongfu Spring bottle, the transition from neck to body is much smoother and more gradual.

**What changed:**
- Pulled an official white-background orthographic front photo (`H/W = 3.559`) and extracted the exact alpha silhouette mask.
- **Root cause:** The initial shoulder transition was only `25.5 mm` tall with an overly steep dome profile.
- **Quantitative fix:** Stretched the elongated egg-shaped shoulder to **`67.3 mm`** (`z = 138.5 mm → 205.8 mm`) fitted with a 4th-order zero-slope polynomial (`0.68 mm` mean error, `1.10 mm` max deviation).
- **Verified metrics:** `H = 231.0 mm`, max OD `64.3 mm`, **`98.0%` silhouette IoU** vs. official reference, **`548–549 ml` water volume**, **`0.227 mm` radial wall thickness**, and **`0` non-manifold edges**. Re-aligned wear maps, dust, and datecode coordinates to the new profile.

---

### Pass 3 (`T21–T22`) · 360° Close-Up Critique & P0–P2 Lookdev Overhaul (`v2 → v3`)

**Human prompt (paraphrased):**
> Here is a 360° viewport recording orbiting close around the shoulder, cap, label, and base. Point out every remaining flaw that breaks realism, prioritize what matters most, and apply the approved fixes.

**What the human critique caught & what we fixed:**

1. **P0 — Dark "black hole" inside the water behind the upper label:**  
   Because `Label_BOPP` showed the dark front artwork on its inner face with zero light transmission (and refractive caustics off), downward rays hitting the inside of the label went dead black. Added a **`Backfacing` shader branch** (clean pearl-white frosted backing + `0.28` `Translucent BSDF` + `0.42` shadow-ray transmission).
2. **P0 — Cap looked jagged, pinky, and sprinkled with "white salt":**  
   Early `0.44 mm` solid-white dust spheres read like salt grains in macro view, and coarse protruding knurling gave a gear-like top silhouette. Replaced with **112 fine tapered recessed ribs** fading smoothly before the top chamfer, added an **injection-molding concentric groove and center gate dimple**, tuned red PP subsurface scattering (`0.045`) with a matte-top vs. glossy-chamfer roughness split, and shrank 3D dust **3–4×** (`0.025–0.080 mm` organic specks and micro-fibers, 70% nestled inside the top groove).
3. **P0 — Base looked metallic/noisy instead of thick clear PET:**  
   Rebuilt as a **5-petaloid thick rounded base** (`N_THETA = 320`, `n_base = 64`) with a milky-white crystalline injection gate and subtle bottom contact scuff ring.
4. **P1/P2 — Crisp shoulder waves, condensation & micro-details:**  
   Narrowed the shoulder wave grooves (`g_hw = 1.15 mm`, depth `0.28 / 0.25 mm`, max slope **`11.84°`**) so wide mirror-smooth bands sit cleanly between grooves; added **140 interior condensation droplets**, **72 submerged micro-bubbles**, mold parting lines, and the black laser dot-matrix datecode (`20261218 09:42 B3`).

![v2 to v3 close-up lookdev comparison](previews/showcase_sheet.jpg)

---

### Pass 4 (`T23`) · Rounded Mountain Reflection & Vector Wordmark (`v3 → v3.1`)

**Human prompt (paraphrased):**
> The new label texture actually looks worse than the previous version — the mountain reflection became too pointy and geometric. On the real bottle, the reflection is softly rounded. Check real public bottle imagery and rebuild the label artwork accurately.

**What changed:**
- Kept all `v3` geometry, cap, base, condensation, datecode, and lighting untouched; rebuilt only the label artwork.
- Cross-referenced official product imagery and high-resolution bottle photos, performed **inverse-cylindrical unwrapping, de-distortion, and 4× three-spot-color reconstruction** to produce [`assets/nongfu_mountain_emblem.png`](assets/nongfu_mountain_emblem.png) with the authentic rounded water-drop mountain reflection.
- Paired it with the Wikimedia Commons vector wordmark mask ([`assets/nongfu_wordmark.svg`](assets/nongfu_wordmark.svg)) for razor-sharp typography and crisp red-ink vs. white-paper varnish contrast.

![v3 to v3.1 label emblem comparison](previews/label_v31_compare.jpg)

---

### Pass 5 (`T27`) · Decoupled 14-Second Offline Cycles Showcase Video

**Human prompt (paraphrased):**
> Instead of wrestling with interactive viewport convergence, let's build a dedicated offline rendering script that showcases the bottle across wide hero views, tight macro passes, and smooth orbital motion.

**What was built:**
- Kept `nongfu_bottle.blend` completely untouched and created a standalone choreography script [`render_showcase_video.py`](render_showcase_video.py).
- **9-waypoint seamless spherical orbit** (`14s`, `420 frames @ 30 fps`, `1080×1920`) interpolated with pure-Python **Fritsch–Carlson monotone cubic Hermite (PCHIP)** splines for zero overshoot and sign-continuous look-at quaternions.
- **Per-frame dynamic rack focus** locked to the exact bottle surface distance, physical shutter motion blur (`0.22`), gentle buoyant bottle sway, and subtle internal capillary meniscus ripple shape keys.
- Rendered with `use_persistent_data = True` at `96 spp` adaptive + denoising (~21 min total on GPU).

![14s showcase video storyboard](previews/video_storyboard.jpg)

---

## 4. Core Principles — What Actually Makes It Pass as Real

1. **Measure silhouette before shading:** No material tweak can rescue a wrong shoulder curve. Extracting the alpha silhouette and targeting **`98.0%` IoU** eliminated the biggest giveaway in one pass.
2. **Respect nested dielectric optics:** Model explicit double walls (`0.227 mm`) and overlap the water meniscus `+0.06 mm` into the inner PET wall to kill fake air-gap mirrors.
3. **Imperfection works best in restraint:** Keep **>90%** of the plastic crystal clear. Scuff rings, `0.025–0.080 mm` dust tucked into cap grooves, faint datecodes, and tiny hairline scratches beat uniform blur or oversized "salt grain" dust every time.
4. **Never ignore backfaces and environment resolution:** A translucent pearl-white label backing plus a sharp 16K CC0 HDRI instantly lifts submerged water from murky grey-black to sparkling glass.
5. **Tight human macro critique beats blind generation:** The agent generated all `3,392` lines of code and geometric diagnostics rapidly; the leap from "good CG" to "is that a real photo?" came directly from rotating close in the viewport and ruthlessly rejecting pointy reflections, dark interior cavities, and oversized dust.
