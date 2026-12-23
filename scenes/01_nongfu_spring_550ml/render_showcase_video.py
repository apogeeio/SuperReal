#!/usr/bin/env python3
"""
Standalone offline cinematic video renderer for Scene 01: 550 ml Nongfu Spring.
Loads the verified v3.1 nongfu_bottle.blend (read-only; never overwrites it),
choreographs a seamless 14-second, 30 fps (420 frames), 1080x1920 one-take
orbit showcase with:
  - Pure-Python Fritsch-Carlson monotone cubic Hermite (PCHIP) spherical camera
    covering hero establishing, shoulder condensation/datecode macro, crimson cap
    overhead macro, side panel & front/back authentic label macro, 5-petaloid
    underside base against blue sky, and smooth loop back to hero
  - Sign-continuous look-at quaternions + dynamic rack focus + physical motion blur
  - Subtle looping buoyant bottle sway + Water_Volume capillary surface ripples
  - GPU OptiX/Metal persistent-data rendering with crash-safe --skip-existing

Usage (headless Blender 5.2+/5.3):
  blender --background --factory-startup --python scenes/01_nongfu_spring_550ml/render_showcase_video.py -- --mode keyframes
  blender --background --factory-startup --python scenes/01_nongfu_spring_550ml/render_showcase_video.py -- --mode preview
  blender --background --factory-startup --python scenes/01_nongfu_spring_550ml/render_showcase_video.py -- --mode final
"""

import argparse
import math
import os
import sys
import time

import bpy
from mathutils import Euler, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_BLEND = os.path.join(SCRIPT_DIR, "nongfu_bottle.blend")
DEFAULT_OUTDIR = os.path.join(SCRIPT_DIR, "renders", "video_frames")

# Seamless 14-second (420 frames @ 30 fps) spherical orbit waypoints:
# (frame_norm_at_420, azim_deg, elev_deg, dist_m, target_z_m, lens_mm, fstop)
# azim=0° faces -Y (front "农夫山泉"); +azim orbits CCW toward +X (side panel A "2.00元").
WAYPOINTS_420 = [
    (1,   -16.0,   8.0, 0.430, 0.116, 42.0, 7.1),  # 0.0s Establishing Hero
    (65,   18.0,  12.0, 0.360, 0.125, 44.0, 6.3),  # 2.2s Hero orbit -> front-right
    (115,  34.0,  34.0, 0.140, 0.178, 52.0, 6.3),  # 3.8s Downward macro: condensation/waves/datecode
    (150,  46.0,  38.0, 0.132, 0.184, 54.0, 6.3),  # 5.0s Glide across datecode & droplets
    (195,  95.0,  68.0, 0.108, 0.224, 52.0, 7.1),  # 6.5s Overhead grazing crimson cap & micro-dust
    (245, 122.0,   6.0, 0.230, 0.110, 50.0, 8.0),  # 8.2s Sweep down side panel A (2.00元 & table)
    (290, 180.0,   2.0, 0.205, 0.100, 50.0, 8.0),  # 9.7s Tack-sharp label macro (back/front artwork)
    (350, 280.0, -62.0, 0.165, 0.020, 46.0, 7.1),  # 11.7s Dive underneath: 5-petaloid base vs blue sky
    (420, 344.0,   8.0, 0.430, 0.116, 42.0, 7.1),  # 14.0s Pull-back seamless loop finale (-16° = 344°)
]

KEYFRAME_BEATS = [1, 60, 115, 180, 240, 290, 345, 405]


def pchip_slopes(xs, ys):
    """Pure-Python Fritsch-Carlson monotone cubic Hermite slopes (zero overshoot)."""
    n = len(xs)
    assert n >= 2
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    delta = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [0.0] * n
    if n == 2:
        m[0] = m[1] = delta[0]
        return m

    for i in range(1, n - 1):
        if delta[i - 1] * delta[i] > 0.0:
            w1 = 2.0 * h[i] + h[i - 1]
            w2 = h[i] + 2.0 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / delta[i - 1] + w2 / delta[i])
        else:
            m[i] = 0.0

    # Endpoint slopes (shape-preserving one-sided estimate)
    m0 = ((2.0 * h[0] + h[1]) * delta[0] - h[0] * delta[1]) / (h[0] + h[1])
    if m0 * delta[0] <= 0.0:
        m0 = 0.0
    elif delta[0] * delta[1] < 0.0 and abs(m0) > abs(3.0 * delta[0]):
        m0 = 3.0 * delta[0]
    m[0] = m0

    mn = ((2.0 * h[-1] + h[-2]) * delta[-1] - h[-1] * delta[-2]) / (h[-1] + h[-2])
    if mn * delta[-1] <= 0.0:
        mn = 0.0
    elif delta[-1] * delta[-2] < 0.0 and abs(mn) > abs(3.0 * delta[-1]):
        mn = 3.0 * delta[-1]
    m[-1] = mn
    return m


def pchip_eval(xs, ys, slopes, x):
    """Evaluate Fritsch-Carlson cubic Hermite interpolator with linear endpoint clamp."""
    if x <= xs[0]:
        return ys[0] + slopes[0] * (x - xs[0])
    if x >= xs[-1]:
        return ys[-1] + slopes[-1] * (x - xs[-1])
    lo, hi = 0, len(xs) - 2
    while lo <= hi:
        mid = (lo + hi) // 2
        if xs[mid] <= x <= xs[mid + 1]:
            i = mid
            break
        elif x < xs[mid]:
            hi = mid - 1
        else:
            lo = mid + 1
    else:
        i = 0
    h = xs[i + 1] - xs[i]
    t = (x - xs[i]) / h
    t2 = t * t
    t3 = t2 * t
    h00 = 2.0 * t3 - 3.0 * t2 + 1.0
    h10 = t3 - 2.0 * t2 + t
    h01 = -2.0 * t3 + 3.0 * t2
    h11 = t3 - t2
    return h00 * ys[i] + h10 * h * slopes[i] + h01 * ys[i + 1] + h11 * h * slopes[i + 1]


def approx_surface_radius(target_z, elev_deg):
    """Approximate bottle surface offset along the viewing ray for crisp dynamic rack focus."""
    if target_z >= 0.212:
        r_body = 0.0158  # Red PP cap
    elif target_z >= 0.167:
        t = min(1.0, max(0.0, (target_z - 0.1385) / (0.2058 - 0.1385)))
        r_body = 0.03213 - 0.015755 * (t ** 2) + 0.000626 * (t ** 3) - 0.003605 * (t ** 4)
    elif target_z >= 0.034:
        r_body = 0.0315
    else:
        r_body = 0.022
    c_el = abs(math.cos(math.radians(elev_deg)))
    s_el = abs(math.sin(math.radians(elev_deg)))
    # Blend smoothly from cylindrical radius (side view) toward top/base surface offset
    r_polar = 0.007 if elev_deg > 0.0 else 0.016
    return r_body * c_el + r_polar * s_el


def configure_optix_video(scene, mode, res_x, res_y, samples, fps, total_frames):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    chosen = None
    enabled = []
    for backend in (("OPTIX", "CUDA") if sys.platform.startswith("linux") else ("METAL", "OPTIX", "CUDA")):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
        except Exception:
            continue
        gpus = [d for d in prefs.devices if d.type == backend]
        if gpus:
            chosen = backend
            for d in prefs.devices:
                d.use = (d.type == backend)
                if d.use:
                    enabled.append(d.name)
            break
    if chosen is None:
        prefs.compute_device_type = "NONE"
        scene.cycles.device = "CPU"
        print("[Cycles] backend=CPU", flush=True)
    else:
        scene.cycles.device = "GPU"
        print(f"[Cycles] backend={chosen} device=GPU gpus={enabled}", flush=True)

    c = scene.cycles
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.01 if mode in ("final", "keyframes") else 0.02
    c.use_animated_seed = True
    c.max_bounces = 24
    c.diffuse_bounces = 6
    c.glossy_bounces = 12
    c.transmission_bounces = 20
    c.transparent_max_bounces = 20
    c.volume_bounces = 0
    c.caustics_reflective = False
    c.caustics_refractive = False
    c.blur_glossy = 0.0
    c.sample_clamp_direct = 0.0
    c.sample_clamp_indirect = 15.0
    if hasattr(c, "use_light_tree"):
        c.use_light_tree = False

    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    c.denoising_prefilter = "ACCURATE"
    if hasattr(c, "denoising_use_gpu"):
        c.denoising_use_gpu = True
    if hasattr(c, "denoising_quality"):
        c.denoising_quality = "HIGH"

    r = scene.render
    r.resolution_x = res_x
    r.resolution_y = res_y
    r.resolution_percentage = 100
    r.fps = fps
    r.fps_base = 1.0
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.color_depth = "8"
    r.use_persistent_data = True
    r.use_motion_blur = True
    r.motion_blur_shutter = 0.22
    r.motion_blur_position = "CENTER"

    scene.frame_start = 1
    scene.frame_end = total_frames
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.12
    scene.view_settings.gamma = 1.0


def build_water_capillary_ripples(total_frames):
    """Add seamless looping Shape Keys displacing only interior free-surface water vertices."""
    water = bpy.data.objects.get("Water_Volume")
    if water is None:
        print("[Ripple] WARNING: Water_Volume not found, skipping ripples.", flush=True)
        return
    mesh = water.data
    if mesh.shape_keys:
        water.shape_key_clear()

    sk_basis = water.shape_key_add(name="Basis", from_mix=False)
    sk_sin = water.shape_key_add(name="Ripple_Sin", from_mix=False)
    sk_cos = water.shape_key_add(name="Ripple_Cos", from_mix=False)

    r_lim = 0.0155  # Well inside ~0.020 m inner shoulder wall -> zero meniscus separation
    amp = 0.00026   # ±0.26 mm gentle living capillary shimmer
    affected = 0
    for i, v in enumerate(mesh.vertices):
        co = sk_basis.data[i].co
        if co.z >= 0.1918:
            r = math.hypot(co.x, co.y)
            if r < r_lim:
                u = r / r_lim
                env = (1.0 - u * u) ** 2
                th = math.atan2(co.y, co.x)
                kr = 520.0
                kr2 = 340.0
                dz_s = amp * env * (math.sin(kr * r) * math.cos(th) + 0.55 * math.sin(kr2 * r))
                dz_c = amp * env * (math.sin(kr * r) * math.sin(th) + 0.55 * math.cos(kr2 * r))
                sk_sin.data[i].co = Vector((co.x, co.y, co.z + dz_s))
                sk_cos.data[i].co = Vector((co.x, co.y, co.z + dz_c))
                affected += 1
    print(f"[Ripple] Water_Volume interior vertices displaced: {affected} (r < {r_lim*1000:.1f} mm)", flush=True)

    # Set clean keyframe bounds [-1, 1]
    sk_sin.slider_min = -1.0
    sk_sin.slider_max = 1.0
    sk_cos.slider_min = -1.0
    sk_cos.slider_max = 1.0

    for f in range(0, total_frames + 2):
        t = (f - 1) / float(total_frames)
        sk_sin.value = math.sin(6.0 * math.pi * t)
        sk_cos.value = math.cos(6.0 * math.pi * t)
        sk_sin.keyframe_insert(data_path="value", frame=f)
        sk_cos.keyframe_insert(data_path="value", frame=f)


def build_choreography(scene, total_frames):
    """Replace 5-frame camera rig with smooth PCHIP looping spherical orbit + buoyant sway."""
    # Ensure optional ground shadow catcher stays hidden
    sc = bpy.data.objects.get("Ground_ShadowCatcher")
    if sc is not None:
        sc.hide_render = True
        sc.hide_viewport = True

    scene.timeline_markers.clear()

    pivot = bpy.data.objects.get("Bottle_Pivot")
    if pivot is not None:
        pivot.animation_data_clear()
        pivot.rotation_mode = "XYZ"
        for f in range(0, total_frames + 2):
            t = (f - 1) / float(total_frames)
            pivot.location = Vector((0.0, 0.0, 0.1155 + 0.0022 * math.sin(2.0 * math.pi * t)))
            pivot.rotation_euler = Euler((
                math.radians(3.2) * math.sin(2.0 * math.pi * t),
                math.radians(2.2) * math.sin(4.0 * math.pi * t),
                0.0,
            ), "XYZ")
            pivot.keyframe_insert(data_path="location", frame=f)
            pivot.keyframe_insert(data_path="rotation_euler", frame=f)
    else:
        print("[Choreo] WARNING: Bottle_Pivot not found!", flush=True)

    # Create fresh showcase camera
    cd = bpy.data.cameras.new("Showcase_Camera")
    cd.sensor_width = 36.0
    cd.clip_start = 0.003
    cd.clip_end = 100.0
    cd.dof.use_dof = True
    cam = bpy.data.objects.new("Showcase_Camera", cd)
    scene.collection.objects.link(cam)
    cam.rotation_mode = "QUATERNION"
    scene.camera = cam

    # Rescale waypoint frames if total_frames != 420
    scale = (total_frames - 1) / 419.0
    xs = [1.0 + (wp[0] - 1.0) * scale for wp in WAYPOINTS_420]
    channels = {}
    slopes = {}
    names = ("azim", "elev", "dist", "tz", "lens", "fstop")
    for idx, nm in enumerate(names, start=1):
        ys = [wp[idx] for wp in WAYPOINTS_420]
        channels[nm] = ys
        slopes[nm] = pchip_slopes(xs, ys)

    prev_quat = None
    for f in range(0, total_frames + 2):
        # Wrap f=0 and f=total_frames+1 gently using periodic extension around the loop
        fx = float(f)
        if f < 1:
            azim = pchip_eval(xs, channels["azim"], slopes["azim"], 1.0) - (
                pchip_eval(xs, channels["azim"], slopes["azim"], total_frames)
                - pchip_eval(xs, channels["azim"], slopes["azim"], total_frames - 1.0)
            )
            elev = channels["elev"][0]
            dist = channels["dist"][0]
            tz = channels["tz"][0]
            lens = channels["lens"][0]
            fstop = channels["fstop"][0]
        elif f > total_frames:
            azim = pchip_eval(xs, channels["azim"], slopes["azim"], float(total_frames)) + (
                pchip_eval(xs, channels["azim"], slopes["azim"], 2.0)
                - pchip_eval(xs, channels["azim"], slopes["azim"], 1.0)
            )
            elev = channels["elev"][-1]
            dist = channels["dist"][-1]
            tz = channels["tz"][-1]
            lens = channels["lens"][-1]
            fstop = channels["fstop"][-1]
        else:
            azim = pchip_eval(xs, channels["azim"], slopes["azim"], fx)
            elev = pchip_eval(xs, channels["elev"], slopes["elev"], fx)
            dist = pchip_eval(xs, channels["dist"], slopes["dist"], fx)
            tz = pchip_eval(xs, channels["tz"], slopes["tz"], fx)
            lens = pchip_eval(xs, channels["lens"], slopes["lens"], fx)
            fstop = pchip_eval(xs, channels["fstop"], slopes["fstop"], fx)

        az_r = math.radians(azim)
        el_r = math.radians(elev)
        loc = Vector((
            dist * math.cos(el_r) * math.sin(az_r),
            -dist * math.cos(el_r) * math.cos(az_r),
            tz + dist * math.sin(el_r),
        ))
        tgt = Vector((0.0, 0.0, tz))
        quat = (tgt - loc).to_track_quat("-Z", "Y")
        # Guarantee shortest-arc quaternion continuity so Motion Blur never flips 360°
        if prev_quat is not None and quat.dot(prev_quat) < 0.0:
            quat.negate()
        prev_quat = quat.copy()

        focus_d = max(0.02, dist - approx_surface_radius(tz, elev))

        cam.location = loc
        cam.rotation_quaternion = quat
        cd.lens = lens
        cd.dof.focus_distance = focus_d
        cd.dof.aperture_fstop = fstop

        cam.keyframe_insert(data_path="location", frame=f)
        cam.keyframe_insert(data_path="rotation_quaternion", frame=f)
        cd.keyframe_insert(data_path="lens", frame=f)
        cd.dof.keyframe_insert(data_path="focus_distance", frame=f)
        cd.dof.keyframe_insert(data_path="aperture_fstop", frame=f)

    # Set linear interpolation for dense per-frame keys (exact PCHIP trajectory preserved)
    for ob in (cam, cd, pivot):
        if ob is None or ob.animation_data is None or ob.animation_data.action is None:
            continue
        act = ob.animation_data.action
        fcs = getattr(act, "fcurves", None)
        if fcs is not None:
            for fc in fcs:
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"

    print(f"[Choreo] Built Showcase_Camera across frames 0..{total_frames+1} ({len(WAYPOINTS_420)} PCHIP waypoints)", flush=True)


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1 :] if "--" in argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--blend", type=str, default=DEFAULT_BLEND)
    p.add_argument("--outdir", type=str, default=DEFAULT_OUTDIR)
    p.add_argument("--mode", choices=["keyframes", "preview", "final"], default="keyframes")
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--frames", type=int, default=420)
    p.add_argument("--samples", type=int, default=0)
    p.add_argument("--no-skip-existing", action="store_true")
    return p.parse_args(argv)


def main():
    args = parse_args()
    blend_path = os.path.abspath(args.blend)
    assert os.path.exists(blend_path), f"Missing blend file: {blend_path}"

    bpy.ops.wm.open_mainfile(filepath=blend_path)
    scene = bpy.context.scene
    print(f"[Load] {blend_path} | mode={args.mode} | frames={args.frames} @ {args.fps} fps", flush=True)

    # Verify all linked external textures exist
    for img in bpy.data.images:
        if img.source != "FILE":
            continue
        fp = bpy.path.abspath(img.filepath)
        assert os.path.exists(fp), f"Missing external texture: {fp}"

    if args.mode == "keyframes":
        res_x, res_y = 1080, 1920
        samples = args.samples if args.samples > 0 else 64
        out_dir = os.path.join(os.path.abspath(args.outdir), "keyframes")
        frames_to_render = [f for f in KEYFRAME_BEATS if 1 <= f <= args.frames]
    elif args.mode == "preview":
        res_x, res_y = 540, 960
        samples = args.samples if args.samples > 0 else 24
        out_dir = os.path.join(os.path.abspath(args.outdir), "preview")
        frames_to_render = list(range(1, args.frames + 1))
    else:
        res_x, res_y = 1080, 1920
        samples = args.samples if args.samples > 0 else 96
        out_dir = os.path.abspath(args.outdir)
        frames_to_render = list(range(1, args.frames + 1))

    os.makedirs(out_dir, exist_ok=True)
    configure_optix_video(scene, args.mode, res_x, res_y, samples, args.fps, args.frames)
    build_water_capillary_ripples(args.frames)
    build_choreography(scene, args.frames)

    t_start = time.time()
    rendered = 0
    skipped = 0
    total = len(frames_to_render)
    for idx, f in enumerate(frames_to_render, start=1):
        fname = f"frame_{f:04d}.png"
        fpath = os.path.join(out_dir, fname)
        if (not args.no_skip_existing) and args.mode != "keyframes" and os.path.exists(fpath) and os.path.getsize(fpath) > 1024:
            skipped += 1
            continue
        scene.frame_set(f)
        scene.render.filepath = fpath
        tf0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - tf0
        rendered += 1
        elapsed = time.time() - t_start
        avg = elapsed / rendered
        rem = (total - idx) * avg
        print(
            f"[Frame {f:04d}/{args.frames} ({idx}/{total})] {dt:.2f}s | avg={avg:.2f}s | elapsed={elapsed:.1f}s | eta={rem/60.0:.1f}m",
            flush=True,
        )

    print(f"[Done] mode={args.mode} rendered={rendered} skipped={skipped} total_sec={time.time()-t_start:.1f}s -> {out_dir}", flush=True)


if __name__ == "__main__":
    main()
