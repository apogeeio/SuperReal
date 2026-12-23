#!/usr/bin/env python3
"""
Parametric 550ml Chinese Nongfu Spring (农夫山泉 饮用天然水) bottle reconstruction.
100% explicit 3D geometry in Blender 5.2+/5.3 Cycles:
  - Watertight double-walled PET bottle with 10-lobe scalloped punt base,
    2 shallow lower bumper grooves, recessed label panel, 6-fold interlocking
    water-ripple wave relief band (< 21° max slope), ogive shoulder & PCO 1881 neck
  - Nested watertight liquid water volume (+0.06 mm overlap) with concave meniscus
  - Explicit 3D air bubbles trapped along wave grooves & meniscus rim
  - Physical 3D wrap-around BOPP label with 4 mm lap seam & 4K artwork
  - Watertight 72-rib classic red PP screw cap + tamper ring + 12 tear bridges
  - Realistic lived-in wear: conveyor scuff rings, hairline scratches, finger-oil
    smudges, laser-etched dot-matrix production code, and explicit 3D dust/lint particles

Usage:
  blender --background --factory-startup --python scenes/01_nongfu_spring_550ml/build_nongfu_bottle.py -- --mode save_only
  blender --background --factory-startup --python scenes/01_nongfu_spring_550ml/build_nongfu_bottle.py -- --mode all
"""

import argparse
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(SCRIPT_DIR, "assets")
RENDERS_DIR = os.path.join(SCRIPT_DIR, "renders")
SHARED_HDRI = os.path.realpath(
    os.path.join(ASSETS_DIR, "chinese_garden_16k.exr")
)
FALLBACK_HDRIS = [
    os.path.join(ASSETS_DIR, "chinese_garden_8k.exr"),
    os.path.join(ASSETS_DIR, "chinese_garden_4k.exr"),
]
BLEND_PATH = os.path.join(SCRIPT_DIR, "nongfu_bottle.blend")

TEX_LABEL = os.path.join(ASSETS_DIR, "nongfu_label_4k.png")
TEX_LABEL_ROUGH = os.path.join(ASSETS_DIR, "label_wear_roughness_4k.png")
TEX_PET_ROUGH = os.path.join(ASSETS_DIR, "pet_wear_roughness_4k.png")
TEX_PET_BUMP = os.path.join(ASSETS_DIR, "pet_wear_bump_4k.png")
TEX_PET_SCUFF = os.path.join(ASSETS_DIR, "pet_wear_scuff_mask_4k.png")
TEX_DATECODE = os.path.join(ASSETS_DIR, "pet_datecode_mask_4k.png")

N_THETA = 320
THETA_SEAM = 0.75 * math.pi  # 135 deg back-left seam; u=0.375 faces -Y front hero

# Exact measured 550ml Nongfu Spring dimensions from yami_3.png alpha mask (H_total=231.0mm, H/D=3.5739)
R_MAX = 0.03215      # 64.3 mm max bumper OD
R_LABEL = 0.03140    # 62.8 mm recessed label cylinder OD
Z_LABEL_BOT = 0.0360
Z_LABEL_TOP = 0.1300 # 94.0 mm tall (2.10:1 matches 4096x1920 label 1:1)
Z_WAVE_BOT = 0.1315
Z_WAVE_TOP = 0.1665
Z_WATER = 0.1920     # ~540-550 ml high fill inside tall smooth egg-shoulder
NECK_BASE_Z = 0.2058
NECK_R_OUT = 0.0138  # 27.6 mm OD
NECK_R_IN = 0.0116   # 23.2 mm ID
FLANGE_Z0 = 0.2098
FLANGE_Z1 = 0.2114
FLANGE_R = 0.01605
BEAD_Z0 = 0.2124
BEAD_Z1 = 0.2136
BEAD_R = 0.0145
THREAD_Z0 = 0.2145
THREAD_Z1 = 0.2238
THREAD_PITCH = 0.0029
THREAD_DEPTH = 0.0011
LIP_TOP_Z = 0.2260


def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else (hi if x > hi else x)


def smoothstep(e0, e1, x):
    if e1 == e0:
        return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0))
    return t * t * (3.0 - 2.0 * t)


def angle_diff(a, b):
    d = (a - b + math.pi) % (2.0 * math.pi) - math.pi
    return d


def groove_profile(z, z_center, half_width, sharpness=2.2):
    u = abs(z - z_center) / half_width
    if u >= 2.6:
        return 0.0
    return math.exp(-(u ** sharpness))


def wave_relief_offset(z, theta):
    """
    4-fold sweeping interlocking Seigaiha-style water-ripple grooves (z=0.1315..0.1665)
    matching real 380ml_1.jpg & 6.jpg: narrow, crisp, shallow concentric arc grooves with
    smooth mirror-clear PET bands between them. Leaves ~40 mm of clear egg-shoulder above.
    """
    if z < Z_WAVE_BOT or z > Z_WAVE_TOP + 0.002:
        return 0.0

    env = smoothstep(0.1318, 0.1355, z) * (1.0 - smoothstep(0.1615, 0.1665, z))
    if env <= 1e-6:
        return 0.0

    period = 2.0 * math.pi / 4.0  # 90 deg (4 sweeping arches around circumference)
    arc_radii = (0.0115, 0.0185, 0.0255)
    g_hw = 0.00115
    depth_row1 = 0.00028
    depth_row2 = 0.00025

    def concentric_indent(d, depth):
        ind = 0.0
        for rr in arc_radii:
            u = abs(d - rr) / g_hw
            if u < 2.6:
                ind += depth * math.exp(-(u ** 2.0))
        return ind

    # Nearest Row 1 center: theta_c = k * 90 deg (hero arch dead-center at -Y = 270 deg)
    k1 = round(theta / period)
    th1 = k1 * period
    d1 = math.hypot(0.0315 * angle_diff(theta, th1), max(0.0, z - 0.1310))
    ind1 = concentric_indent(d1, depth_row1)

    # Nearest Row 2 center: theta_c = (k + 0.5) * 90 deg
    k2 = round(theta / period - 0.5)
    th2 = (k2 + 0.5) * period
    d2 = math.hypot(0.0310 * angle_diff(theta, th2), max(0.0, z - 0.1445))
    occ2 = smoothstep(0.0255, 0.0280, d1)
    ind2 = concentric_indent(d2, depth_row2) * occ2 * smoothstep(0.1430, 0.1460, z)

    return -min(0.00034, (ind1 + ind2)) * env


def mold_parting_seam(z, theta):
    """Ultra-subtle blow-mold clam-shell parting line at 0° and 180°."""
    if z < 0.018 or z > 0.205:
        return 0.0
    env = smoothstep(0.018, 0.022, z) * (1.0 - smoothstep(0.201, 0.205, z))
    d0 = angle_diff(theta, 0.0) / 0.0065
    d1 = angle_diff(theta, math.pi) / 0.0065
    bump = 0.0
    if abs(d0) < 3.0:
        bump += math.exp(-(d0 * d0))
    if abs(d1) < 3.0:
        bump += math.exp(-(d1 * d1))
    return 0.000035 * bump * env


def body_outer_radius(z, theta):
    """
    Exact measured 550ml Nongfu Spring silhouette (scaled from yami_3.png alpha mask, H=231.0mm):
      - Lower bumper & 2 shallow grooves: z = 0.0168..0.0360 m
      - Recessed label cylinder:          z = 0.0360..0.1300 m (R=31.40 mm)
      - Flare to shoulder peak:           z = 0.1300..0.1385 m (R=32.13 mm, dr/dz=0)
      - Tall gradual egg-ogive shoulder:  z = 0.1385..0.2058 m (67.3 mm taper, 0.15 mm RMSE)
    """
    seam = mold_parting_seam(z, theta)
    if z <= 0.0332:
        r = R_MAX
        # Subtle central bumper crest at z=25.3 mm between two shallow structural grooves (<20 deg slope)
        r += 0.00010 * math.exp(-(((z - 0.0253) / 0.0028) ** 2))
        indent = 0.0
        indent += 0.00095 * groove_profile(z, 0.0209, 0.0026, sharpness=2.2)
        indent += 0.00105 * groove_profile(z, 0.0294, 0.0029, sharpness=2.2)
        return r - indent + seam
    elif z <= Z_LABEL_BOT + 0.0006:
        t = smoothstep(0.0332, Z_LABEL_BOT + 0.0006, z)
        return R_MAX + (R_LABEL - R_MAX) * t + seam
    elif z <= Z_LABEL_TOP:
        return R_LABEL + seam
    elif z <= 0.1385:
        t = smoothstep(Z_LABEL_TOP, 0.1385, z)
        r = R_LABEL + (0.03213 - R_LABEL) * t
        return r + wave_relief_offset(z, theta) + seam
    else:
        # Fitted 4th-order zero-slope-at-base egg-ogive shoulder (67.3 mm gradual taper!)
        t = clamp((z - 0.1385) / (NECK_BASE_Z - 0.1385))
        r = 0.03213 - 0.015755 * (t ** 2) + 0.000626 * (t ** 3) - 0.003605 * (t ** 4)
        # Smooth tangential fillet meeting exposed neck collar (R=13.80 mm) at z=205.8 mm
        r += 0.00040 * smoothstep(0.2030, NECK_BASE_Z, z)
        return r + wave_relief_offset(z, theta) + seam


def base_surface_point(u, theta):
    """
    u in (0, 1]: authentic 5-petaloid smoothly rounded dome punt with gentle
    secondary flutes, soft injection gate nub, and rounded heel up to z=0.0168 m.
    """
    ang5 = 0.5 + 0.5 * math.cos(5.0 * theta)
    lobe5 = ang5 ** 2.2
    ang10 = 0.5 + 0.5 * math.cos(10.0 * theta)
    lobe10 = ang10 ** 2.0

    if u <= 0.74:
        f = u / 0.74
        r = f * 0.0285

        # Softened central concave push-up dome with gentle gate nub (pole z=0.0063 m)
        nub = -0.0015 * math.exp(-((r / 0.0025) ** 2.0))
        collar = -0.00022 * math.exp(-(((r - 0.0058) / 0.0020) ** 2))
        center_z = 0.0078 + nub + collar

        bowl_t = smoothstep(0.10, 0.78, f)
        z_lobe = center_z * (1.0 - bowl_t) ** 1.25
        edge_lift = 0.0022 * (smoothstep(0.84, 1.0, f) ** 1.8)

        # 5 broad rounded primary petaloid valleys + gentle secondary flutes
        rad_env = smoothstep(0.0048, 0.0115, r) * (1.0 - 0.30 * smoothstep(0.78, 1.0, f))
        valley_lift = (0.0031 * lobe5 + 0.00055 * lobe10) * rad_env
        r_scallop = r - 0.00026 * (ang5 ** 2.6) * smoothstep(0.70, 0.98, f)
        return r_scallop * math.cos(theta), r_scallop * math.sin(theta), z_lobe + edge_lift + valley_lift, "base"
    else:
        t = (u - 0.74) / 0.26
        z_start = 0.0022 + (0.0031 * lobe5 + 0.00055 * lobe10) * 0.70
        r_start = 0.0285 - 0.00026 * (ang5 ** 2.6)
        z_end = 0.0168
        r_end = R_MAX
        s_r = math.sin(t * math.pi * 0.5)
        s_z = 1.0 - math.cos(t * math.pi * 0.5)
        fade = 1.0 - smoothstep(0.0, 0.85, t)
        r = r_start + (r_end - r_start) * s_r - 0.00038 * lobe5 * fade
        z = z_start + (z_end - z_start) * (s_z ** 0.95)
        return r * math.cos(theta), r * math.sin(theta), z, "heel"


def neck_outer_radius(z, theta):
    """PCO 1881 neck cylinder, support flange, retention bead & 2.5-turn helical threads."""
    r = NECK_R_OUT
    if FLANGE_Z0 - 0.0004 <= z <= FLANGE_Z1 + 0.0004:
        if z < FLANGE_Z0:
            r = NECK_R_OUT + (FLANGE_R - NECK_R_OUT) * smoothstep(FLANGE_Z0 - 0.0004, FLANGE_Z0, z)
        elif z <= FLANGE_Z1:
            r = FLANGE_R
        else:
            r = FLANGE_R + (NECK_R_OUT - FLANGE_R) * smoothstep(FLANGE_Z1, FLANGE_Z1 + 0.0004, z)
    elif BEAD_Z0 - 0.0003 <= z <= BEAD_Z1 + 0.0003:
        mid = 0.5 * (BEAD_Z0 + BEAD_Z1)
        if z < mid:
            r = NECK_R_OUT + (BEAD_R - NECK_R_OUT) * smoothstep(BEAD_Z0 - 0.0003, BEAD_Z0 + 0.0002, z)
        else:
            r = NECK_R_OUT + (BEAD_R - NECK_R_OUT) * (1.0 - smoothstep(BEAD_Z1 - 0.0002, BEAD_Z1 + 0.0003, z))

    if THREAD_Z0 <= z <= THREAD_Z1:
        env = smoothstep(THREAD_Z0, THREAD_Z0 + 0.0008, z) * (1.0 - smoothstep(THREAD_Z1 - 0.0008, THREAD_Z1, z))
        phase = ((z - THREAD_Z0) / THREAD_PITCH - theta / (2.0 * math.pi)) % 1.0
        dist = abs(phase - 0.5)
        if dist < 0.28:
            crest = clamp(1.0 - ((dist / 0.28) ** 2.4))
            r += THREAD_DEPTH * min(1.0, crest * 1.1) * env
    return r


def build_profile_samples():
    samples = []
    # Base & heel (up to z = 0.0168 m)
    n_base = 64
    for i in range(1, n_base + 1):
        t = i / n_base
        u = (t / 0.32) ** 1.3 * 0.22 if t < 0.32 else 0.22 + ((t - 0.32) / 0.68) * 0.78
        samples.append(("base", u))

    # Lower bumper & 2 grooves (z = 0.0168..0.0360)
    for i in range(1, 38):
        samples.append(("body", 0.0168 + (0.0360 - 0.0168) * (i / 37.0)))

    # Smooth recessed label panel (z = 0.0360..0.1300)
    for i in range(1, 24):
        samples.append(("body", 0.0360 + (0.1300 - 0.0360) * (i / 23.0)))

    # Interlocking 4-fold wave relief band on lower shoulder (dense 96 rings, z=0.1300..0.1670)
    for i in range(1, 97):
        samples.append(("wave", 0.1300 + (0.1670 - 0.1300) * (i / 96.0)))

    # Tall smooth egg-ogive upper shoulder (56 rings, z=0.1670..NECK_BASE_Z=0.2058)
    for i in range(1, 57):
        samples.append(("shoulder", 0.1670 + (NECK_BASE_Z - 0.1670) * (i / 56.0)))

    # Exposed neck collar + clear support flange + bead + helical threads (z=0.2058..0.2260)
    for z in [0.2066, 0.2075, 0.2085, 0.2094, 0.2098, 0.2102, 0.2108, 0.2114, 0.2118, 0.2124, 0.2130, 0.2136, 0.2141]:
        samples.append(("neck", z))
    for i in range(1, 30):
        samples.append(("neck", THREAD_Z0 + (THREAD_Z1 - THREAD_Z0) * (i / 29.0)))
    for z in [0.2244, 0.2250, 0.2255, LIP_TOP_Z]:
        samples.append(("neck", z))
    return samples


def wall_thickness_at(x, y, z, region):
    r = math.hypot(x, y)
    if region == "base":
        ang5 = 0.5 + 0.5 * math.cos(5.0 * math.atan2(y, x))
        lobe_t = 0.00038 * (ang5 ** 2.0) * smoothstep(0.005, 0.014, r)
        nub_t = 0.00155 * math.exp(-((r / 0.0062) ** 2.0))
        return 0.00095 + lobe_t + nub_t
    elif region == "heel":
        t = clamp((z - 0.0022) / (0.0168 - 0.0022))
        return 0.00085 + (0.00024 - 0.00085) * smoothstep(0.0, 1.0, t)
    elif region in ("body", "wave"):
        return 0.00024
    elif region == "shoulder":
        t = smoothstep(0.1670, NECK_BASE_Z, z)
        return 0.00024 + 0.00058 * (t ** 1.5) + 0.00138 * (smoothstep(0.198, NECK_BASE_Z, z) ** 1.8)
    else:
        return NECK_R_OUT - NECK_R_IN


def compute_inward_normal(outer_grid, i, j, nt):
    nr = len(outer_grid)
    du = outer_grid[min(nr - 1, i + 1)][j] - outer_grid[max(0, i - 1)][j]
    dv = outer_grid[i][(j + 1) % nt] - outer_grid[i][(j - 1) % nt]
    n = du.cross(dv)
    if n.length < 1e-12:
        p = outer_grid[i][j]
        n = Vector((-p.x, -p.y, 0.0))
    return n.normalized()


def check_wave_and_groove_slopes():
    """Numerically verify wave relief & lower groove slopes remain well below PET TIR 39.4°."""
    dz = 1e-5
    dth = 1e-4
    max_wave_deg = 0.0
    for iz in range(180):
        z = Z_WAVE_BOT + (Z_WAVE_TOP - Z_WAVE_BOT) * (iz / 179.0)
        for it in range(180):
            th = 2.0 * math.pi * (it / 180.0)
            dr_dz = (wave_relief_offset(z + dz, th) - wave_relief_offset(z - dz, th)) / (2 * dz)
            dr_ds = (wave_relief_offset(z, th + dth) - wave_relief_offset(z, th - dth)) / (2 * dth * R_MAX)
            slope_deg = math.degrees(math.atan(math.hypot(dr_dz, dr_ds)))
            if slope_deg > max_wave_deg:
                max_wave_deg = slope_deg

    max_groove_deg = 0.0
    for iz in range(240):
        z = 0.0175 + (0.0355 - 0.0175) * (iz / 239.0)
        dr_dz = (body_outer_radius(z + dz, 0.0) - body_outer_radius(z - dz, 0.0)) / (2 * dz)
        deg = math.degrees(math.atan(abs(dr_dz)))
        if deg > max_groove_deg:
            max_groove_deg = deg
    print(f"[WaveSlopeCheck] max_wave_slope={max_wave_deg:.2f} deg max_lower_groove_slope={max_groove_deg:.2f} deg (TIR=39.4 deg)")
    assert max_wave_deg < 18.0, f"Wave slope too steep: {max_wave_deg:.2f} deg"


def load_image_cached(path, colorspace="sRGB"):
    assert os.path.exists(path), f"Missing required texture: {path}"
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    img.filepath = path
    return img


def assign_cylindrical_uvs(bm, uv_layer, u_offset_theta=THETA_SEAM, z_max=LIP_TOP_Z):
    """Wrap-aware cylindrical UV mapping so zero faces stretch across u=0/1 seam."""
    for f in bm.faces:
        us = []
        vs = []
        for loop in f.loops:
            co = loop.vert.co
            th = math.atan2(co.y, co.x)
            u = ((th - u_offset_theta) % (2.0 * math.pi)) / (2.0 * math.pi)
            v = clamp(co.z / z_max, 0.0, 1.0)
            us.append(u)
            vs.append(v)
        if max(us) - min(us) > 0.5:
            us = [u + 1.0 if u < 0.5 else u for u in us]
        for loop, u, v in zip(f.loops, us, vs):
            loop[uv_layer].uv = (u, v)


def create_pet_bottle_and_water():
    check_wave_and_groove_slopes()
    samples = build_profile_samples()
    nt = N_THETA
    nr = len(samples)

    outer_pole = Vector((0.0, 0.0, 0.0078 - 0.0015))  # 6.3 mm soft gate nub peak
    outer_grid = []
    regions = []
    for kind, param in samples:
        ring = []
        reg = kind
        for j in range(nt):
            theta = 2.0 * math.pi * (j / nt)
            if kind == "base":
                x, y, z, reg = base_surface_point(param, theta)
            elif kind in ("body", "wave", "shoulder"):
                z = param
                r = body_outer_radius(z, theta)
                x, y = r * math.cos(theta), r * math.sin(theta)
                reg = kind
            else:
                z = param
                r = neck_outer_radius(z, theta)
                x, y = r * math.cos(theta), r * math.sin(theta)
                reg = "neck"
            ring.append(Vector((x, y, z)))
        outer_grid.append(ring)
        regions.append(reg)

    inner_pole = Vector((0.0, 0.0, outer_pole.z + 0.0026))  # 2.6 mm solid gate nub lens
    inner_grid = []
    for i in range(nr):
        reg = regions[i]
        ring = []
        for j in range(nt):
            p_out = outer_grid[i][j]
            theta = 2.0 * math.pi * (j / nt)
            if reg == "neck":
                ring.append(Vector((NECK_R_IN * math.cos(theta), NECK_R_IN * math.sin(theta), p_out.z)))
            else:
                n_in = compute_inward_normal(outer_grid, i, j, nt)
                t = wall_thickness_at(p_out.x, p_out.y, p_out.z, reg)
                p_in = p_out + n_in * t
                if reg == "shoulder" and p_out.z > 0.1985:
                    blend = smoothstep(0.1985, NECK_BASE_Z, p_out.z)
                    r_cur = math.hypot(p_in.x, p_in.y)
                    r_tgt = r_cur + (NECK_R_IN - r_cur) * (blend ** 1.6)
                    ang = math.atan2(p_in.y, p_in.x)
                    p_in = Vector((r_tgt * math.cos(ang), r_tgt * math.sin(ang), p_out.z + n_in.z * t * (1.0 - blend)))
                if reg == "base":
                    rb = math.hypot(p_out.x, p_out.y)
                    if rb < 0.0095:
                        db = 1.0 - smoothstep(0.0035, 0.0095, rb)
                        zd = 0.0084 + 0.0014 * math.exp(-((rb / 0.0058) ** 2.0))
                        p_in = Vector((
                            p_in.x * (1.0 - db) + p_out.x * db,
                            p_in.y * (1.0 - db) + p_out.y * db,
                            p_in.z * (1.0 - db) + zd * db,
                        ))
                ring.append(p_in)
        inner_grid.append(ring)

    # Gentle inner smoothing in base/heel and shoulder transitions
    base_indices = [i for i, r in enumerate(regions) if r in ("base", "heel")]
    max_base_i = max(base_indices)
    for _ in range(3):
        cp = [[v.copy() for v in inner_grid[i]] for i in range(max_base_i + 2)]
        for i in range(1, max_base_i + 1):
            for j in range(nt):
                avg = (cp[i - 1][j] + cp[i + 1][j] + cp[i][(j - 1) % nt] + cp[i][(j + 1) % nt]) * 0.25
                inner_grid[i][j] = cp[i][j].lerp(avg, 0.40)

    sh_indices = [i for i, r in enumerate(regions) if r == "shoulder"]
    s0, s1 = min(sh_indices), max(sh_indices)
    for _ in range(2):
        cp = [[v.copy() for v in inner_grid[i]] for i in range(s0 - 1, s1 + 2)]
        for i in range(s0, s1 + 1):
            li = i - (s0 - 1)
            for j in range(nt):
                avg = (cp[li - 1][j] + cp[li + 1][j] + cp[li][(j - 1) % nt] + cp[li][(j + 1) % nt]) * 0.25
                inner_grid[i][j] = inner_grid[i][j].lerp(avg, 0.30)

    # Strict non-intersection clamp (thresholds strictly below 0.24 mm body wall!)
    clamped = 0
    for i in range(nr):
        reg = regions[i]
        for j in range(nt):
            p_out = outer_grid[i][j]
            p_in = inner_grid[i][j]
            if reg == "base":
                if p_in.z < p_out.z + 0.00065:
                    p_in.z = p_out.z + 0.00065
                    clamped += 1
            elif reg == "heel":
                ro = math.hypot(p_out.x, p_out.y)
                ri = math.hypot(p_in.x, p_in.y)
                if ri > ro - 0.00018 and p_in.z < p_out.z + 0.00035:
                    ang = math.atan2(p_out.y, p_out.x)
                    rn = ro - 0.00022
                    inner_grid[i][j] = Vector((rn * math.cos(ang), rn * math.sin(ang), max(p_in.z, p_out.z + 0.00035)))
                    clamped += 1
            elif reg in ("body", "wave", "shoulder"):
                ro = math.hypot(p_out.x, p_out.y)
                ri = math.hypot(p_in.x, p_in.y)
                if ri > ro - 0.00016:
                    ang = math.atan2(p_out.y, p_out.x)
                    rn = ro - 0.00020
                    inner_grid[i][j] = Vector((rn * math.cos(ang), rn * math.sin(ang), p_in.z))
                    clamped += 1

    body_idxs = [i for i, r in enumerate(regions) if r == "body"]
    mid_i = body_idxs[len(body_idxs) // 2]
    r_mid_out = math.hypot(outer_grid[mid_i][0].x, outer_grid[mid_i][0].y)
    r_mid_in = math.hypot(inner_grid[mid_i][0].x, inner_grid[mid_i][0].y)
    print(f"[WallCheck] mid-body r_out={r_mid_out*1000:.3f}mm r_in={r_mid_in*1000:.3f}mm wall={(r_mid_out-r_mid_in)*1000:.3f}mm")
    assert 0.00022 <= (r_mid_out - r_mid_in) <= 0.00026, "Mid-body wall thickness out of range!"
    bm_i = base_indices[len(base_indices) // 2]
    assert inner_grid[bm_i][0].z > outer_grid[bm_i][0].z

    # Rounded lip bridge
    lip_rings = []
    for k in range(1, 4):
        frac = k / 4.0
        ring = []
        for j in range(nt):
            pm = outer_grid[-1][j].lerp(inner_grid[-1][j], frac)
            pm.z = LIP_TOP_Z + 0.00045 * math.sin(frac * math.pi)
            ring.append(pm)
        lip_rings.append(ring)

    # Assemble bottle bmesh with dual material slots: 0=PET_Outer (outer+lip), 1=PET_Inner (inner)
    bm = bmesh.new()
    v_out_pole = bm.verts.new(outer_pole)
    bm_out = [[bm.verts.new(p) for p in ring] for ring in outer_grid]
    bm_lip = [[bm.verts.new(p) for p in ring] for ring in lip_rings]
    bm_in = [[bm.verts.new(p) for p in ring] for ring in inner_grid]
    v_in_pole = bm.verts.new(inner_pole)

    for j in range(nt):
        jn = (j + 1) % nt
        f = bm.faces.new((v_out_pole, bm_out[0][jn], bm_out[0][j]))
        f.material_index = 0

    chain = bm_out + bm_lip + list(reversed(bm_in))
    outer_end_idx = len(bm_out) + len(bm_lip) - 1
    for i in range(len(chain) - 1):
        r0, r1 = chain[i], chain[i + 1]
        mat_idx = 0 if i < outer_end_idx else 1
        for j in range(nt):
            jn = (j + 1) % nt
            f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            f.material_index = mat_idx

    for j in range(nt):
        jn = (j + 1) % nt
        f = bm.faces.new((v_in_pole, bm_in[0][j], bm_in[0][jn]))
        f.material_index = 1

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    assign_cylindrical_uvs(bm, uv_layer)

    nm = sum(1 for e in bm.edges if not e.is_manifold)
    za = sum(1 for f in bm.faces if f.calc_area() < 1e-12)
    print(f"[Nongfu_PET_Bottle] verts={len(bm.verts)} faces={len(bm.faces)} non_manifold={nm} zero_area={za} clamped={clamped}")
    assert nm == 0 and za == 0

    mesh = bpy.data.meshes.new("Nongfu_PET_Bottle_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()
    bottle_obj = bpy.data.objects.new("Nongfu_PET_Bottle", mesh)
    bpy.context.collection.objects.link(bottle_obj)

    # --- Build watertight nested Water_Volume (+0.06 mm overlap into PET wall) ---
    w_rings = []
    # Keep inner rings strictly below Z_WATER - 0.0006
    water_max_i = 0
    for i in range(nr):
        avg_z = sum(v.z for v in inner_grid[i]) / nt
        if avg_z <= Z_WATER - 0.0006:
            water_max_i = i
        else:
            break

    def expand_nested(p_in, p_out, reg):
        if reg == "base":
            # Push bottom face -0.05 mm slightly into thick PET base so zero gap
            return Vector((p_in.x, p_in.y, max(p_out.z + 0.00035, p_in.z - 0.00005)))
        ri = math.hypot(p_in.x, p_in.y)
        ro = math.hypot(p_out.x, p_out.y)
        rn = min(ri + 0.00006, ro - 0.00010)
        ang = math.atan2(p_in.y, p_in.x)
        return Vector((rn * math.cos(ang), rn * math.sin(ang), p_in.z))

    for i in range(water_max_i + 1):
        w_rings.append([expand_nested(inner_grid[i][j], outer_grid[i][j], regions[i]) for j in range(nt)])

    # Interpolate exact waterline ring at Z_WATER
    r_i0 = inner_grid[water_max_i]
    r_i1 = inner_grid[water_max_i + 1]
    r_o0 = outer_grid[water_max_i]
    r_o1 = outer_grid[water_max_i + 1]
    top_edge_ring = []
    for j in range(nt):
        t = clamp((Z_WATER - r_i0[j].z) / max(1e-6, r_i1[j].z - r_i0[j].z))
        pi = r_i0[j].lerp(r_i1[j], t)
        po = r_o0[j].lerp(r_o1[j], t)
        top_edge_ring.append(expand_nested(pi, po, "shoulder"))

    # Concave capillary meniscus rising +1.8 mm within ~3.5 mm of the wall,
    # clamped cleanly to the curving shoulder inner radius at each ring's actual z!
    n_men = 18
    men_rings = []
    for k in range(n_men, 0, -1):
        f = k / n_men  # 1.0 at wall -> small inner ring
        ring = []
        for j in range(nt):
            p_edge = top_edge_ring[j]
            theta = math.atan2(p_edge.y, p_edge.x)
            dz = 0.0018 * (f ** 6.0) + 0.000035 * math.sin(5.0 * theta + 0.4) * f * (1.0 - f)
            z_act = Z_WATER + dz
            r_out_act = body_outer_radius(z_act, theta)
            t_act = wall_thickness_at(r_out_act * math.cos(theta), r_out_act * math.sin(theta), z_act, "shoulder")
            r_wall_act = min(r_out_act - t_act + 0.00006, r_out_act - 0.00010)
            r_w = min(math.hypot(p_edge.x, p_edge.y), r_wall_act) * f
            if k == n_men:
                r_w = r_wall_act
            ring.append(Vector((r_w * math.cos(theta), r_w * math.sin(theta), z_act)))
        men_rings.append(ring)

    wbm = bmesh.new()
    vw_bot = wbm.verts.new(Vector((0.0, 0.0, inner_pole.z - 0.00005)))
    bm_wr = [[wbm.verts.new(p) for p in ring] for ring in w_rings + men_rings]
    vw_top = wbm.verts.new(Vector((0.0, 0.0, Z_WATER)))

    for j in range(nt):
        jn = (j + 1) % nt
        wbm.faces.new((vw_bot, bm_wr[0][jn], bm_wr[0][j]))
    for i in range(len(bm_wr) - 1):
        r0, r1 = bm_wr[i], bm_wr[i + 1]
        for j in range(nt):
            jn = (j + 1) % nt
            wbm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    for j in range(nt):
        jn = (j + 1) % nt
        wbm.faces.new((vw_top, bm_wr[-1][j], bm_wr[-1][jn]))

    bmesh.ops.recalc_face_normals(wbm, faces=wbm.faces)
    wnm = sum(1 for e in wbm.edges if not e.is_manifold)
    wza = sum(1 for f in wbm.faces if f.calc_area() < 1e-12)
    vol_ml = wbm.calc_volume() * 1e6
    print(f"[Water_Volume] verts={len(wbm.verts)} faces={len(wbm.faces)} non_manifold={wnm} zero_area={wza}")
    print(f"[VolumeCheck] water_volume={vol_ml:.1f}ml (target ~520-565ml)")
    assert wnm == 0 and wza == 0

    wmesh = bpy.data.meshes.new("Water_Volume_Mesh")
    wbm.to_mesh(wmesh)
    wbm.free()
    wmesh.polygons.foreach_set("use_smooth", [True] * len(wmesh.polygons))
    wmesh.update()
    water_obj = bpy.data.objects.new("Water_Volume", wmesh)
    bpy.context.collection.objects.link(water_obj)

    return bottle_obj, water_obj, inner_grid, outer_grid, regions


def create_air_bubbles(inner_grid, regions):
    """~72 explicit micro air bubbles in organic clusters of 2-5 along meniscus & wave grooves."""
    rng = random.Random(202602)
    bm = bmesh.new()
    nt = N_THETA

    def sample_inner_r(z_target, j):
        best_i = min(range(len(inner_grid)), key=lambda i: abs(inner_grid[i][j].z - z_target))
        p = inner_grid[best_i][j]
        return math.hypot(p.x, p.y), p.z

    bubble_specs = []
    # Meniscus clusters (target ~38 bubbles in organic groups of 2-5)
    while len(bubble_specs) < 38:
        jc = rng.randrange(nt)
        zc = rng.uniform(0.1888, 0.1918)
        grp_n = rng.randint(2, 5)
        for _ in range(grp_n):
            if len(bubble_specs) >= 38:
                break
            j = (jc + rng.randint(-5, 5)) % nt
            zb = clamp(zc + rng.uniform(-0.0016, 0.0012), 0.1876, 0.1920)
            rad = rng.uniform(0.00020, 0.00078)
            bubble_specs.append((j, zb, rad))

    # Wave-groove clusters (target ~26 bubbles)
    while len(bubble_specs) < 64:
        jc = rng.randrange(nt)
        zc = rng.uniform(0.1335, 0.1630)
        grp_n = rng.randint(2, 4)
        for _ in range(grp_n):
            if len(bubble_specs) >= 64:
                break
            j = (jc + rng.randint(-4, 4)) % nt
            zb = clamp(zc + rng.uniform(-0.0020, 0.0020), 0.1330, 0.1640)
            rad = rng.uniform(0.00018, 0.00062)
            bubble_specs.append((j, zb, rad))

    # 8 tiny heel bubbles
    for _ in range(8):
        j = rng.randrange(nt)
        zb = rng.uniform(0.020, 0.035)
        rad = rng.uniform(0.00022, 0.00052)
        bubble_specs.append((j, zb, rad))

    for j, zb, rad in bubble_specs:
        r_in, z_actual = sample_inner_r(zb, j)
        th = 2.0 * math.pi * (j / nt)
        rc = r_in - rad * 0.90 - 0.00016
        pos = Vector((rc * math.cos(th), rc * math.sin(th), z_actual))
        rot_z = Matrix.Rotation(th, 4, "Z")
        scale_m = Matrix.Diagonal((0.76, 1.0, 0.90, 1.0))  # gently flattened against wall
        xf = Matrix.Translation(pos) @ rot_z @ scale_m
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rad, matrix=xf)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Air_Bubbles_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()
    obj = bpy.data.objects.new("Air_Bubbles", mesh)
    bpy.context.collection.objects.link(obj)
    print(f"[Air_Bubbles] count={len(bubble_specs)} verts={len(mesh.vertices)}")
    return obj


def create_condensation_droplets():
    """
    ~140 explicit watertight flattened spherical-cap condensation water beads clinging
    to the inner PET shoulder wall in the dry air headspace (z = 0.1932..0.2052 m).
    Each bead embeds +0.04 mm into the inner wall (clamped <= r_out - 0.10 mm) so zero
    air-gap TIR dark rim and zero outer poke-through occur.
    """
    rng = random.Random(202607)
    bm = bmesh.new()

    specs = []
    for _ in range(22):
        specs.append((rng.uniform(0.1934, 0.2046), rng.uniform(0.0, 2.0 * math.pi), rng.uniform(0.00055, 0.00125), True))
    for _ in range(58):
        specs.append((rng.uniform(0.1932, 0.2051), rng.uniform(0.0, 2.0 * math.pi), rng.uniform(0.00022, 0.00052), False))
    for _ in range(60):
        specs.append((rng.uniform(0.1932, 0.2052), rng.uniform(0.0, 2.0 * math.pi), rng.uniform(0.00011, 0.00021), False))

    poked_clamps = 0
    for zc, th, rad, is_hero in specs:
        r_out = body_outer_radius(zc, th)
        dz_n = 0.0005
        dr_n = body_outer_radius(min(NECK_BASE_Z, zc + dz_n), th) - body_outer_radius(max(0.160, zc - dz_n), th)
        n_out = Vector((2.0 * dz_n * math.cos(th), 2.0 * dz_n * math.sin(th), -dr_n)).normalized()
        n_in = -n_out
        t_theta = Vector((-math.sin(th), math.cos(th), 0.0)).normalized()
        t_up = n_out.cross(t_theta).normalized()

        t_wall = wall_thickness_at(r_out * math.cos(th), r_out * math.sin(th), zc, "shoulder")
        r_in = r_out - t_wall
        base_pt = Vector((r_in * math.cos(th), r_in * math.sin(th), zc))

        height = rad * rng.uniform(0.45, 0.55)
        stretch_z = rng.uniform(1.15, 1.30) if is_hero else rng.uniform(1.02, 1.12)
        embed = 0.00004  # +0.04 mm into inner PET wall

        subd = 2 if (is_hero or rad >= 0.00032) else 1
        tmp = bmesh.ops.create_icosphere(bm, subdivisions=subd, radius=1.0)
        verts = tmp["verts"]
        for v in verts:
            lx, ly, lz = v.co.x, v.co.y, v.co.z
            grav_mul = (1.0 + 0.14 * (-lz)) if is_hero else 1.0
            if lx >= 0.0:
                pos_local = n_in * (lx * height) + t_theta * (ly * rad * grav_mul) + t_up * (lz * rad * stretch_z)
            else:
                pos_local = n_out * ((-lx) * embed) + t_theta * (ly * rad * grav_mul) + t_up * (lz * rad * stretch_z)
            wp = base_pt + pos_local
            rv = math.hypot(wp.x, wp.y)
            th_v = math.atan2(wp.y, wp.x)
            r_lim = body_outer_radius(clamp(wp.z, 0.167, NECK_BASE_Z), th_v) - 0.00010
            if rv > r_lim:
                wp.x *= r_lim / rv
                wp.y *= r_lim / rv
                poked_clamps += 1
            v.co = wp

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    za = sum(1 for f in bm.faces if f.calc_area() < 1e-13)
    mesh = bpy.data.meshes.new("Condensation_Drops_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()
    obj = bpy.data.objects.new("Condensation_Drops", mesh)
    bpy.context.collection.objects.link(obj)
    print(f"[Condensation_Drops] count={len(specs)} verts={len(mesh.vertices)} nm={nm} za={za} clamped={poked_clamps}")
    return obj


def create_label_bopp():
    """Physical 3D wrap-around BOPP label with 4 mm overlap lap seam & micro edge wrinkles."""
    n_th = 264  # wraps 360 + 7 deg (~3.8 mm overlap lap)
    n_z = 48
    span_rad = 2.0 * math.pi + math.radians(7.0)
    lap_start_rad = 2.0 * math.pi

    bm = bmesh.new()
    rings = []
    for iz in range(n_z + 1):
        v = iz / n_z
        z = Z_LABEL_BOT + (Z_LABEL_TOP - Z_LABEL_BOT) * v
        edge_env = math.exp(-((v / 0.09) ** 2)) + math.exp(-(((1.0 - v) / 0.09) ** 2))
        ring = []
        for it in range(n_th + 1):
            frac = it / n_th
            ang_rel = frac * span_rad
            theta = THETA_SEAM + ang_rel
            lap_step = 0.00007 * smoothstep(lap_start_rad - 0.015, lap_start_rad + 0.015, ang_rel)
            wrinkle = 0.000028 * edge_env * (
                0.6 * math.sin(13.0 * theta + 0.7) + 0.4 * math.cos(23.0 * theta - 0.4)
            )
            r = body_outer_radius(z, theta) + 0.00010 + lap_step + wrinkle
            ring.append(bm.verts.new((r * math.cos(theta), r * math.sin(theta), z)))
        rings.append(ring)

    uv_layer = bm.loops.layers.uv.new("UVMap")
    for iz in range(n_z):
        v0 = iz / n_z
        v1 = (iz + 1) / n_z
        for it in range(n_th):
            u0 = (it / n_th) * (span_rad / (2.0 * math.pi))
            u1 = ((it + 1) / n_th) * (span_rad / (2.0 * math.pi))
            f = bm.faces.new((rings[iz][it], rings[iz][it + 1], rings[iz + 1][it + 1], rings[iz + 1][it]))
            for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv_layer].uv = uv

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Label_BOPP_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()
    obj = bpy.data.objects.new("Label_BOPP", mesh)
    bpy.context.collection.objects.link(obj)
    print(f"[Label_BOPP] verts={len(mesh.vertices)} faces={len(mesh.polygons)} seam_deg={math.degrees(THETA_SEAM):.1f}")
    return obj


def create_red_cap():
    """Watertight 112-rib refined red PP screw cap (recessed fine knurling + molded step & gate dimple)."""
    n_th = 448  # 4 verts per fine grip rib
    bm = bmesh.new()

    def build_closed_revolve(prof_rz, knurl_mask=None):
        rings = []
        for idx, (r_base, z) in enumerate(prof_rz):
            k_amp = knurl_mask[idx] if knurl_mask is not None else 0.0
            ring = []
            for j in range(n_th):
                th = 2.0 * math.pi * (j / n_th)
                rib = 0.0
                if k_amp > 0.0:
                    wave = math.cos(112.0 * th)
                    rib = k_amp * math.tanh(1.6 * wave) / math.tanh(1.6)
                r = r_base + rib
                ring.append(bm.verts.new((r * math.cos(th), r * math.sin(th), z)))
            rings.append(ring)
        return rings

    # --- A. Main upper screw cap (z = 0.2164..0.23092 m, clean circular rim top-down) ---
    cap_prof = [
        (0.01410, 0.21640),
        (0.01535, 0.21640),
        (0.01577, 0.21690),
        (0.01577, 0.21960),
        (0.01577, 0.22300),
        (0.01577, 0.22600),
        (0.01580, 0.22660),  # knurl smoothly finishes BEFORE circular top bevel
        (0.01568, 0.22755),
        (0.01528, 0.22865),
        (0.01458, 0.22965),
        (0.01362, 0.23035),
        (0.01245, 0.23078),
        (0.01120, 0.23092),  # smooth domed outer rim crest
        (0.01085, 0.23082),  # outer step gutter transition
        (0.01060, 0.23076),  # subtle recessed outer step gutter (-0.16 mm)
        (0.01020, 0.23077),
        (0.00720, 0.23080),
        (0.00680, 0.23074),  # faint concentric molded inner ring (-0.06 mm)
        (0.00640, 0.23080),
        (0.00150, 0.23082),  # flat slightly crowned center face
        (0.00110, 0.23072),
        (0.00090, 0.23068),  # crisp central injection gate dimple
        (0.00045, 0.23079),  # tiny central sprue pin edge
    ]
    cap_knurl = [
        0.0, 0.0, 0.00005, 0.00008, 0.00008, 0.00008, 0.0, 0.0,
        0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
    ]
    rings = build_closed_revolve(cap_prof, cap_knurl)
    v_bot = bm.verts.new((0.0, 0.0, 0.21640))
    v_top = bm.verts.new((0.0, 0.0, 0.23080))
    for j in range(n_th):
        jn = (j + 1) % n_th
        bm.faces.new((v_bot, rings[0][jn], rings[0][j]))
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_th):
            jn = (j + 1) % n_th
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    for j in range(n_th):
        jn = (j + 1) % n_th
        bm.faces.new((v_top, rings[-1][j], rings[-1][jn]))

    # --- B. Lower tamper-evident ring (z = 0.2127..0.2155 m) ---
    tr_prof = [
        (0.01440, 0.21285),
        (0.01465, 0.21270),
        (0.01552, 0.21275),
        (0.01570, 0.21315),
        (0.01564, 0.21515),
        (0.01535, 0.21550),
        (0.01460, 0.21548),
        (0.01438, 0.21515),
    ]
    tr_rings = build_closed_revolve(tr_prof)
    ntr = len(tr_rings)
    for i in range(ntr):
        r0, r1 = tr_rings[i], tr_rings[(i + 1) % ntr]
        for j in range(n_th):
            jn = (j + 1) % n_th
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))

    # --- C. 12 small vertical tear bridges (z = 0.2155..0.2164 m) ---
    for k in range(12):
        th = 2.0 * math.pi * (k / 12.0)
        pos = Vector((0.01522 * math.cos(th), 0.01522 * math.sin(th), 0.21595))
        xf = Matrix.Translation(pos) @ Matrix.Rotation(th, 4, "Z") @ Matrix.Diagonal((0.00055, 0.00105, 0.00105, 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=xf)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    za = sum(1 for f in bm.faces if f.calc_area() < 1e-12)
    print(f"[Cap_Red_PP] verts={len(bm.verts)} faces={len(bm.faces)} non_manifold={nm} zero_area={za}")
    assert nm == 0 and za == 0

    mesh = bpy.data.meshes.new("Cap_Red_PP_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()
    obj = bpy.data.objects.new("Cap_Red_PP", mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def _cap_top_z(r):
    """Exact height of the molded cap top crown profile at radial offset r."""
    if r <= 0.00045:
        return 0.23080
    elif r <= 0.00090:
        return 0.23068
    elif r <= 0.00150:
        return 0.23082
    elif r <= 0.01020:
        return 0.23080
    elif r <= 0.01060:
        return 0.23076
    elif r <= 0.01120:
        return 0.23076 + (0.23092 - 0.23076) * ((r - 0.01060) / 0.00060)
    return 0.23090


def create_dust_particles():
    """Ultra-fine irregular dust specks (3-4x smaller) + 10 thin organically curled lint fibers."""
    rng = random.Random(202603)
    bm = bmesh.new()

    def surface_pt_and_n(z, th):
        r0 = body_outer_radius(z, th)
        dr = body_outer_radius(min(NECK_BASE_Z, z + 0.0004), th) - body_outer_radius(max(0.160, z - 0.0004), th)
        dz = 0.0008
        n = Vector((dz * math.cos(th), dz * math.sin(th), -dr)).normalized()
        return Vector((r0 * math.cos(th), r0 * math.sin(th), z)), n

    def add_irregular_speck(center, n, rad):
        rot = n.to_track_quat("Z", "X").to_matrix().to_4x4()
        sc = Matrix.Diagonal((rng.uniform(0.75, 1.35), rng.uniform(0.65, 1.25), 0.32, 1.0))
        res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rad)
        xf = Matrix.Translation(center + n * (rad * 0.14)) @ rot @ sc
        for v in res["verts"]:
            jx = rng.uniform(0.76, 1.24)
            jy = rng.uniform(0.76, 1.24)
            jz = rng.uniform(0.80, 1.18)
            v.co = xf @ Vector((v.co.x * jx, v.co.y * jy, v.co.z * jz))

    # 85 microscopic shoulder specks (0.028..0.080 mm)
    for _ in range(85):
        z = rng.uniform(0.164, 0.2045)
        th = rng.uniform(0.0, 2.0 * math.pi)
        pt, n = surface_pt_and_n(z, th)
        add_irregular_speck(pt, n, rng.uniform(0.000028, 0.000080))

    # 10 fine specks on exposed neck flange top (z=0.2114 m)
    for _ in range(10):
        rc = rng.uniform(0.0144, 0.0158)
        th = rng.uniform(0.0, 2.0 * math.pi)
        rad = rng.uniform(0.000025, 0.000065)
        add_irregular_speck(Vector((rc * math.cos(th), rc * math.sin(th), 0.2114)), Vector((0.0, 0.0, 1.0)), rad)

    # 22 microscopic cap specks (0.025..0.072 mm), 70% nestled inside outer recessed step gutter
    for ci in range(22):
        if ci < 15:
            rc = rng.uniform(0.0103, 0.0111)
        else:
            rc = math.sqrt(rng.uniform(0.0, 1.0)) * 0.0100
        th = rng.uniform(0.0, 2.0 * math.pi)
        rad = rng.uniform(0.000025, 0.000072)
        add_irregular_speck(Vector((rc * math.cos(th), rc * math.sin(th), _cap_top_z(rc))), Vector((0.0, 0.0, 1.0)), rad)

    # 10 ultra-thin organically curled lint fibers (max 2 near cap rim gutter, 8 on shoulder)
    for fi in range(10):
        if fi < 8:
            z = rng.uniform(0.168, 0.203)
            th = rng.uniform(0.0, 2.0 * math.pi)
            p0, n = surface_pt_and_n(z, th)
            t1 = Vector((-math.sin(th), math.cos(th), 0.0)).normalized()
            t2 = n.cross(t1).normalized()
        else:
            rc = rng.uniform(0.0101, 0.0109)
            th = rng.uniform(0.0, 2.0 * math.pi)
            p0 = Vector((rc * math.cos(th), rc * math.sin(th), _cap_top_z(rc)))
            n = Vector((0.0, 0.0, 1.0))
            t1 = Vector((math.cos(th), math.sin(th), 0.0))
            t2 = Vector((-math.sin(th), math.cos(th), 0.0))
        ang = rng.uniform(0.0, 2.0 * math.pi)
        fwd = (t1 * math.cos(ang) + t2 * math.sin(ang)).normalized()
        side = n.cross(fwd).normalized()
        flen = rng.uniform(0.00055, 0.00145)
        frad = rng.uniform(0.000010, 0.000016)
        n_seg = 8
        n_sides = 4
        rings = []
        curl_c = rng.uniform(-0.00032, 0.00032)
        curl_s = rng.uniform(-0.00016, 0.00016)
        for s in range(n_seg + 1):
            u = s / n_seg
            lat = curl_c * math.sin(u * math.pi) + curl_s * math.sin(u * math.pi * 2.0)
            c = p0 + n * (frad * 0.9) + fwd * ((u - 0.5) * flen) + side * lat
            if fi < 8:
                z_c = clamp(c.z, 0.168, 0.205)
                th_c = math.atan2(c.y, c.x)
                rs = body_outer_radius(z_c, th_c) + frad * 1.1
                c = Vector((rs * math.cos(th_c), rs * math.sin(th_c), z_c))
            else:
                r_c = min(math.hypot(c.x, c.y), 0.0111)
                th_c = math.atan2(c.y, c.x)
                c = Vector((r_c * math.cos(th_c), r_c * math.sin(th_c), _cap_top_z(r_c) + frad * 0.9))
            ring = []
            for k in range(n_sides):
                phi = 2.0 * math.pi * (k / n_sides)
                off = (n * math.cos(phi) + side * math.sin(phi)) * frad
                ring.append(bm.verts.new(c + off))
            rings.append(ring)
        for s in range(n_seg):
            for k in range(n_sides):
                kn = (k + 1) % n_sides
                bm.faces.new((rings[s][k], rings[s][kn], rings[s + 1][kn], rings[s + 1][k]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Dust_Particles_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()
    obj = bpy.data.objects.new("Dust_Particles", mesh)
    bpy.context.collection.objects.link(obj)
    print(f"[Dust_Particles] specks=117 fibers=10 verts={len(mesh.vertices)}")
    return obj


def build_materials():
    img_label = load_image_cached(TEX_LABEL, "sRGB")
    img_label_rough = load_image_cached(TEX_LABEL_ROUGH, "Non-Color")
    img_pet_rough = load_image_cached(TEX_PET_ROUGH, "Non-Color")
    img_pet_bump = load_image_cached(TEX_PET_BUMP, "Non-Color")
    img_pet_scuff = load_image_cached(TEX_PET_SCUFF, "Non-Color")
    img_datecode = load_image_cached(TEX_DATECODE, "Non-Color")

    # --- 1. PET_Inner (mirror-clear cavity wall) ---
    mat_in = bpy.data.materials.new("PET_Inner")
    mat_in.use_nodes = True
    nt = mat_in.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.996, 0.999, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.0
    bsdf.inputs["Transmission Weight"].default_value = 1.0
    bsdf.inputs["IOR"].default_value = 1.575
    bsdf.inputs["Specular IOR Level"].default_value = 0.50
    vol = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol.inputs["Color"].default_value = (0.945, 0.985, 0.996, 1.0)
    vol.inputs["Density"].default_value = 2.0
    lp = nt.nodes.new("ShaderNodeLightPath")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])

    # --- 2. PET_Outer (clear PET + gentle scuffs, base gate frost, pad scuffs & dark CIJ inkjet date code) ---
    mat_out = bpy.data.materials.new("PET_Outer")
    mat_out.use_nodes = True
    ont = mat_out.node_tree
    ont.nodes.clear()
    oout = ont.nodes.new("ShaderNodeOutputMaterial")
    oout.location = (1280, 0)

    uv = ont.nodes.new("ShaderNodeTexCoord")
    uv.location = (-1060, 0)

    def make_tex(img, loc):
        t = ont.nodes.new("ShaderNodeTexImage")
        t.image = img
        t.location = loc
        t.extension = "REPEAT"
        ont.links.new(uv.outputs["UV"], t.inputs["Vector"])
        return t

    t_rough = make_tex(img_pet_rough, (-760, 260))
    t_bump = make_tex(img_pet_bump, (-760, 0))
    t_scuff = make_tex(img_pet_scuff, (-760, -260))
    t_dc = make_tex(img_datecode, (-760, -520))
    t_dc.extension = "CLIP"

    # Object-space coordinates for base gate frost & bottom pad contact scuff ring
    osep = ont.nodes.new("ShaderNodeSeparateXYZ")
    osep.location = (-860, 620)
    ont.links.new(uv.outputs["Object"], osep.inputs["Vector"])
    ox2 = ont.nodes.new("ShaderNodeMath")
    ox2.operation = "MULTIPLY"
    ont.links.new(osep.outputs["X"], ox2.inputs[0])
    ont.links.new(osep.outputs["X"], ox2.inputs[1])
    oy2 = ont.nodes.new("ShaderNodeMath")
    oy2.operation = "MULTIPLY"
    ont.links.new(osep.outputs["Y"], oy2.inputs[0])
    ont.links.new(osep.outputs["Y"], oy2.inputs[1])
    or2 = ont.nodes.new("ShaderNodeMath")
    or2.operation = "ADD"
    ont.links.new(ox2.outputs["Value"], or2.inputs[0])
    ont.links.new(oy2.outputs["Value"], or2.inputs[1])
    orxy = ont.nodes.new("ShaderNodeMath")
    orxy.operation = "SQRT"
    ont.links.new(or2.outputs["Value"], orxy.inputs[0])

    # A. Base gate hazy-white crystalline frost (z < 0.010, r_xy < 0.0040, smooth falloff 0.0020..0.0040)
    gz_mr = ont.nodes.new("ShaderNodeMapRange")
    gz_mr.inputs["From Min"].default_value = 0.0085
    gz_mr.inputs["From Max"].default_value = 0.0105
    gz_mr.inputs["To Min"].default_value = 1.0
    gz_mr.inputs["To Max"].default_value = 0.0
    gz_mr.clamp = True
    ont.links.new(osep.outputs["Z"], gz_mr.inputs["Value"])
    gr_mr = ont.nodes.new("ShaderNodeMapRange")
    gr_mr.inputs["From Min"].default_value = 0.0020
    gr_mr.inputs["From Max"].default_value = 0.0040
    gr_mr.inputs["To Min"].default_value = 1.0
    gr_mr.inputs["To Max"].default_value = 0.0
    gr_mr.clamp = True
    ont.links.new(orxy.outputs["Value"], gr_mr.inputs["Value"])
    gate_mask = ont.nodes.new("ShaderNodeMath")
    gate_mask.operation = "MULTIPLY"
    ont.links.new(gz_mr.outputs["Result"], gate_mask.inputs[0])
    ont.links.new(gr_mr.outputs["Result"], gate_mask.inputs[1])

    # B. Bottom pad contact scuff ring (z < 0.0028, 0.016 < r_xy < 0.027, modulated by anisotropic fine noise)
    pz_mr = ont.nodes.new("ShaderNodeMapRange")
    pz_mr.inputs["From Min"].default_value = 0.0014
    pz_mr.inputs["From Max"].default_value = 0.0028
    pz_mr.inputs["To Min"].default_value = 1.0
    pz_mr.inputs["To Max"].default_value = 0.0
    pz_mr.clamp = True
    ont.links.new(osep.outputs["Z"], pz_mr.inputs["Value"])
    pr_in = ont.nodes.new("ShaderNodeMapRange")
    pr_in.inputs["From Min"].default_value = 0.0155
    pr_in.inputs["From Max"].default_value = 0.0185
    pr_in.inputs["To Min"].default_value = 0.0
    pr_in.inputs["To Max"].default_value = 1.0
    pr_in.clamp = True
    ont.links.new(orxy.outputs["Value"], pr_in.inputs["Value"])
    pr_out = ont.nodes.new("ShaderNodeMapRange")
    pr_out.inputs["From Min"].default_value = 0.0245
    pr_out.inputs["From Max"].default_value = 0.0272
    pr_out.inputs["To Min"].default_value = 1.0
    pr_out.inputs["To Max"].default_value = 0.0
    pr_out.clamp = True
    ont.links.new(orxy.outputs["Value"], pr_out.inputs["Value"])
    pr_band = ont.nodes.new("ShaderNodeMath")
    pr_band.operation = "MULTIPLY"
    ont.links.new(pr_in.outputs["Result"], pr_band.inputs[0])
    ont.links.new(pr_out.outputs["Result"], pr_band.inputs[1])
    pad_raw = ont.nodes.new("ShaderNodeMath")
    pad_raw.operation = "MULTIPLY"
    ont.links.new(pz_mr.outputs["Result"], pad_raw.inputs[0])
    ont.links.new(pr_band.outputs["Value"], pad_raw.inputs[1])
    p_map = ont.nodes.new("ShaderNodeMapping")
    p_map.inputs["Scale"].default_value = (120.0, 260.0, 120.0)
    ont.links.new(uv.outputs["Object"], p_map.inputs["Vector"])
    p_noise = ont.nodes.new("ShaderNodeTexNoise")
    p_noise.inputs["Scale"].default_value = 2.8
    p_noise.inputs["Detail"].default_value = 6.0
    p_noise.inputs["Roughness"].default_value = 0.65
    ont.links.new(p_map.outputs["Vector"], p_noise.inputs["Vector"])
    p_n_mr = ont.nodes.new("ShaderNodeMapRange")
    p_n_mr.inputs["From Min"].default_value = 0.35
    p_n_mr.inputs["From Max"].default_value = 0.78
    p_n_mr.inputs["To Min"].default_value = 0.15
    p_n_mr.inputs["To Max"].default_value = 1.0
    p_n_mr.clamp = True
    ont.links.new(p_noise.outputs["Fac"], p_n_mr.inputs["Value"])
    pad_mask = ont.nodes.new("ShaderNodeMath")
    pad_mask.operation = "MULTIPLY"
    ont.links.new(pad_raw.outputs["Value"], pad_mask.inputs[0])
    ont.links.new(p_n_mr.outputs["Result"], pad_mask.inputs[1])

    # Combine outer PET roughness: base texture -> gate frost (0.34) -> pad scuffs (0.18..0.34)
    r_gate = ont.nodes.new("ShaderNodeMix")
    r_gate.data_type = "FLOAT"
    r_gate.inputs["B"].default_value = 0.34
    ont.links.new(gate_mask.outputs["Value"], r_gate.inputs["Factor"])
    ont.links.new(t_rough.outputs["Color"], r_gate.inputs["A"])
    p_r_val = ont.nodes.new("ShaderNodeMapRange")
    p_r_val.inputs["From Min"].default_value = 0.0
    p_r_val.inputs["From Max"].default_value = 1.0
    p_r_val.inputs["To Min"].default_value = 0.18
    p_r_val.inputs["To Max"].default_value = 0.34
    p_r_val.clamp = True
    ont.links.new(p_noise.outputs["Fac"], p_r_val.inputs["Value"])
    r_pad = ont.nodes.new("ShaderNodeMix")
    r_pad.data_type = "FLOAT"
    ont.links.new(pad_mask.outputs["Value"], r_pad.inputs["Factor"])
    ont.links.new(r_gate.outputs["Result"], r_pad.inputs["A"])
    ont.links.new(p_r_val.outputs["Result"], r_pad.inputs["B"])

    obsdf = ont.nodes.new("ShaderNodeBsdfPrincipled")
    obsdf.location = (-220, 220)
    obsdf.inputs["Base Color"].default_value = (0.996, 0.999, 1.0, 1.0)
    obsdf.inputs["Transmission Weight"].default_value = 1.0
    obsdf.inputs["IOR"].default_value = 1.575
    obsdf.inputs["Specular IOR Level"].default_value = 0.50

    bump = ont.nodes.new("ShaderNodeBump")
    bump.location = (-440, 0)
    bump.inputs["Strength"].default_value = 0.018
    bump.inputs["Distance"].default_value = 0.00022
    ont.links.new(t_bump.outputs["Color"], bump.inputs["Height"])
    ont.links.new(r_pad.outputs["Result"], obsdf.inputs["Roughness"])
    ont.links.new(bump.outputs["Normal"], obsdf.inputs["Normal"])

    # Gentle milky satin scatter for scuffs, pad wear & frosted gate
    s_scuff = ont.nodes.new("ShaderNodeBsdfPrincipled")
    s_scuff.location = (-220, -180)
    s_scuff.inputs["Base Color"].default_value = (0.93, 0.95, 0.96, 1.0)
    s_scuff.inputs["Roughness"].default_value = 0.44
    s_scuff.inputs["Specular IOR Level"].default_value = 0.35

    m_scuff = ont.nodes.new("ShaderNodeMath")
    m_scuff.operation = "MULTIPLY"
    m_scuff.inputs[1].default_value = 0.18
    ont.links.new(t_scuff.outputs["Color"], m_scuff.inputs[0])

    m_gate_f = ont.nodes.new("ShaderNodeMath")
    m_gate_f.operation = "MULTIPLY"
    m_gate_f.inputs[1].default_value = 0.42
    ont.links.new(gate_mask.outputs["Value"], m_gate_f.inputs[0])

    m_pad_f = ont.nodes.new("ShaderNodeMath")
    m_pad_f.operation = "MULTIPLY"
    m_pad_f.inputs[1].default_value = 0.16
    ont.links.new(pad_mask.outputs["Value"], m_pad_f.inputs[0])

    m_gp = ont.nodes.new("ShaderNodeMath")
    m_gp.operation = "MAXIMUM"
    ont.links.new(m_gate_f.outputs["Value"], m_gp.inputs[0])
    ont.links.new(m_pad_f.outputs["Value"], m_gp.inputs[1])

    m_wear = ont.nodes.new("ShaderNodeMath")
    m_wear.operation = "MAXIMUM"
    m_wear.use_clamp = True
    ont.links.new(m_scuff.outputs["Value"], m_wear.inputs[0])
    ont.links.new(m_gp.outputs["Value"], m_wear.inputs[1])

    mix_wear = ont.nodes.new("ShaderNodeMixShader")
    mix_wear.location = (180, 60)
    ont.links.new(m_wear.outputs["Value"], mix_wear.inputs["Fac"])
    ont.links.new(obsdf.outputs["BSDF"], mix_wear.inputs[1])
    ont.links.new(s_scuff.outputs["BSDF"], mix_wear.inputs[2])

    # Dedicated dark charcoal CIJ inkjet production date code shader
    s_dc = ont.nodes.new("ShaderNodeBsdfPrincipled")
    s_dc.location = (180, -260)
    s_dc.inputs["Base Color"].default_value = (0.035, 0.040, 0.045, 1.0)
    s_dc.inputs["Roughness"].default_value = 0.52
    s_dc.inputs["Specular IOR Level"].default_value = 0.30

    m_dc = ont.nodes.new("ShaderNodeMath")
    m_dc.operation = "MULTIPLY"
    m_dc.inputs[1].default_value = 0.80
    m_dc.use_clamp = True
    ont.links.new(t_dc.outputs["Color"], m_dc.inputs[0])

    mix_dc = ont.nodes.new("ShaderNodeMixShader")
    mix_dc.location = (540, 40)
    ont.links.new(m_dc.outputs["Value"], mix_dc.inputs["Fac"])
    ont.links.new(mix_wear.outputs["Shader"], mix_dc.inputs[1])
    ont.links.new(s_dc.outputs["BSDF"], mix_dc.inputs[2])

    olp = ont.nodes.new("ShaderNodeLightPath")
    olp.location = (540, 260)
    otr = ont.nodes.new("ShaderNodeBsdfTransparent")
    otr.location = (540, 160)
    otr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    mix_sh = ont.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (920, 120)
    ont.links.new(olp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    ont.links.new(mix_dc.outputs["Shader"], mix_sh.inputs[1])
    ont.links.new(otr.outputs["BSDF"], mix_sh.inputs[2])
    ont.links.new(mix_sh.outputs["Shader"], oout.inputs["Surface"])

    ovol = ont.nodes.new("ShaderNodeVolumeAbsorption")
    ovol.location = (920, -180)
    ovol.inputs["Color"].default_value = (0.945, 0.985, 0.996, 1.0)
    ovol.inputs["Density"].default_value = 2.0
    ont.links.new(ovol.outputs["Volume"], oout.inputs["Volume"])

    # --- 3. Water_Clear ---
    mat_water = bpy.data.materials.new("Water_Clear")
    mat_water.use_nodes = True
    wnt = mat_water.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputMaterial")
    wbsdf = wnt.nodes.new("ShaderNodeBsdfPrincipled")
    wbsdf.inputs["Base Color"].default_value = (0.996, 0.999, 1.0, 1.0)
    wbsdf.inputs["Roughness"].default_value = 0.0
    wbsdf.inputs["Transmission Weight"].default_value = 1.0
    wbsdf.inputs["IOR"].default_value = 1.333
    wvol = wnt.nodes.new("ShaderNodeVolumeAbsorption")
    wvol.inputs["Color"].default_value = (0.96, 0.992, 0.998, 1.0)
    wvol.inputs["Density"].default_value = 0.8
    wlp = wnt.nodes.new("ShaderNodeLightPath")
    wtr = wnt.nodes.new("ShaderNodeBsdfTransparent")
    wtr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    wmx = wnt.nodes.new("ShaderNodeMixShader")
    wnt.links.new(wlp.outputs["Is Shadow Ray"], wmx.inputs["Fac"])
    wnt.links.new(wbsdf.outputs["BSDF"], wmx.inputs[1])
    wnt.links.new(wtr.outputs["BSDF"], wmx.inputs[2])
    wnt.links.new(wmx.outputs["Shader"], wout.inputs["Surface"])
    wnt.links.new(wvol.outputs["Volume"], wout.inputs["Volume"])

    # --- 4. Air_Bubble (IOR=0.75 inside water) ---
    mat_bub = bpy.data.materials.new("Air_Bubble")
    mat_bub.use_nodes = True
    bnt = mat_bub.node_tree
    bnt.nodes.clear()
    bout = bnt.nodes.new("ShaderNodeOutputMaterial")
    bbsdf = bnt.nodes.new("ShaderNodeBsdfPrincipled")
    bbsdf.inputs["Base Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    bbsdf.inputs["Roughness"].default_value = 0.0
    bbsdf.inputs["Transmission Weight"].default_value = 1.0
    bbsdf.inputs["IOR"].default_value = 0.75
    blp = bnt.nodes.new("ShaderNodeLightPath")
    btr = bnt.nodes.new("ShaderNodeBsdfTransparent")
    bmx = bnt.nodes.new("ShaderNodeMixShader")
    bnt.links.new(blp.outputs["Is Shadow Ray"], bmx.inputs["Fac"])
    bnt.links.new(bbsdf.outputs["BSDF"], bmx.inputs[1])
    bnt.links.new(btr.outputs["BSDF"], bmx.inputs[2])
    bnt.links.new(bmx.outputs["Shader"], bout.inputs["Surface"])

    # --- 5. Label_BOPP (Front artwork + pearlescent white translucent backing + shadow skylight) ---
    mat_lbl = bpy.data.materials.new("Label_BOPP")
    mat_lbl.use_nodes = True
    lnt = mat_lbl.node_tree
    lnt.nodes.clear()
    lout = lnt.nodes.new("ShaderNodeOutputMaterial")
    lout.location = (960, 0)

    luv = lnt.nodes.new("ShaderNodeTexCoord")
    t_lbl = lnt.nodes.new("ShaderNodeTexImage")
    t_lbl.image = img_label
    t_lbl.extension = "REPEAT"
    t_lr = lnt.nodes.new("ShaderNodeTexImage")
    t_lr.image = img_label_rough
    t_lr.extension = "REPEAT"
    lnt.links.new(luv.outputs["UV"], t_lbl.inputs["Vector"])
    lnt.links.new(luv.outputs["UV"], t_lr.inputs["Vector"])

    # Front printed BOPP + subtle translucency
    lbsdf = lnt.nodes.new("ShaderNodeBsdfPrincipled")
    lbsdf.inputs["Specular IOR Level"].default_value = 0.55
    lbsdf.inputs["Coat Weight"].default_value = 0.35
    lbsdf.inputs["Coat Roughness"].default_value = 0.06
    lnt.links.new(t_lbl.outputs["Color"], lbsdf.inputs["Base Color"])
    lnt.links.new(t_lr.outputs["Color"], lbsdf.inputs["Roughness"])

    l_tint = lnt.nodes.new("ShaderNodeMix")
    l_tint.data_type = "RGBA"
    l_tint.inputs["Factor"].default_value = 0.45
    l_tint.inputs["B"].default_value = (1.0, 1.0, 1.0, 1.0)
    lnt.links.new(t_lbl.outputs["Color"], l_tint.inputs["A"])
    l_trans_f = lnt.nodes.new("ShaderNodeBsdfTranslucent")
    lnt.links.new(l_tint.outputs["Result"], l_trans_f.inputs["Color"])
    l_mix_f = lnt.nodes.new("ShaderNodeMixShader")
    l_mix_f.inputs["Fac"].default_value = 0.08
    lnt.links.new(lbsdf.outputs["BSDF"], l_mix_f.inputs[1])
    lnt.links.new(l_trans_f.outputs["BSDF"], l_mix_f.inputs[2])

    # Back face: unprinted pearlescent white BOPP backing + 0.28 translucent (prevents black water hole!)
    b_bsdf = lnt.nodes.new("ShaderNodeBsdfPrincipled")
    b_bsdf.inputs["Base Color"].default_value = (0.91, 0.92, 0.91, 1.0)
    b_bsdf.inputs["Roughness"].default_value = 0.38
    b_bsdf.inputs["Specular IOR Level"].default_value = 0.35
    b_trans = lnt.nodes.new("ShaderNodeBsdfTranslucent")
    b_trans.inputs["Color"].default_value = (0.95, 0.96, 0.95, 1.0)
    l_mix_b = lnt.nodes.new("ShaderNodeMixShader")
    l_mix_b.inputs["Fac"].default_value = 0.28
    lnt.links.new(b_bsdf.outputs["BSDF"], l_mix_b.inputs[1])
    lnt.links.new(b_trans.outputs["BSDF"], l_mix_b.inputs[2])

    l_geom = lnt.nodes.new("ShaderNodeNewGeometry")
    l_fb = lnt.nodes.new("ShaderNodeMixShader")
    lnt.links.new(l_geom.outputs["Backfacing"], l_fb.inputs["Fac"])
    lnt.links.new(l_mix_f.outputs["Shader"], l_fb.inputs[1])
    lnt.links.new(l_mix_b.outputs["Shader"], l_fb.inputs[2])

    # Diffused skylight enters the water cavity through thin BOPP film
    l_lp = lnt.nodes.new("ShaderNodeLightPath")
    l_sh_fac = lnt.nodes.new("ShaderNodeMath")
    l_sh_fac.operation = "MULTIPLY"
    l_sh_fac.inputs[1].default_value = 0.42
    lnt.links.new(l_lp.outputs["Is Shadow Ray"], l_sh_fac.inputs[0])
    l_sh_tr = lnt.nodes.new("ShaderNodeBsdfTransparent")
    l_sh_tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    l_out_mix = lnt.nodes.new("ShaderNodeMixShader")
    lnt.links.new(l_sh_fac.outputs["Value"], l_out_mix.inputs["Fac"])
    lnt.links.new(l_fb.outputs["Shader"], l_out_mix.inputs[1])
    lnt.links.new(l_sh_tr.outputs["BSDF"], l_out_mix.inputs[2])
    lnt.links.new(l_out_mix.outputs["Shader"], lout.inputs["Surface"])

    # --- 6. Cap_PP_Red (deep Nongfu crimson PP, low SSS, matte EDM center face vs glossy bevel/ribs) ---
    mat_cap = bpy.data.materials.new("Cap_PP_Red")
    mat_cap.use_nodes = True
    cnt = mat_cap.node_tree
    cnt.nodes.clear()
    cout = cnt.nodes.new("ShaderNodeOutputMaterial")
    cbsdf = cnt.nodes.new("ShaderNodeBsdfPrincipled")
    cbsdf.inputs["Base Color"].default_value = (0.48, 0.014, 0.019, 1.0)
    cbsdf.inputs["Specular IOR Level"].default_value = 0.52
    cbsdf.inputs["Subsurface Weight"].default_value = 0.045
    cbsdf.inputs["Subsurface Scale"].default_value = 0.0007
    if "Subsurface Radius" in cbsdf.inputs:
        cbsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.18, 0.12)

    ctc = cnt.nodes.new("ShaderNodeTexCoord")
    csep_o = cnt.nodes.new("ShaderNodeSeparateXYZ")
    cnt.links.new(ctc.outputs["Object"], csep_o.inputs["Vector"])
    cx2 = cnt.nodes.new("ShaderNodeMath")
    cx2.operation = "MULTIPLY"
    cnt.links.new(csep_o.outputs["X"], cx2.inputs[0])
    cnt.links.new(csep_o.outputs["X"], cx2.inputs[1])
    cy2 = cnt.nodes.new("ShaderNodeMath")
    cy2.operation = "MULTIPLY"
    cnt.links.new(csep_o.outputs["Y"], cy2.inputs[0])
    cnt.links.new(csep_o.outputs["Y"], cy2.inputs[1])
    cr2 = cnt.nodes.new("ShaderNodeMath")
    cr2.operation = "ADD"
    cnt.links.new(cx2.outputs["Value"], cr2.inputs[0])
    cnt.links.new(cy2.outputs["Value"], cr2.inputs[1])
    crxy = cnt.nodes.new("ShaderNodeMath")
    crxy.operation = "SQRT"
    cnt.links.new(cr2.outputs["Value"], crxy.inputs[0])

    csep_n = cnt.nodes.new("ShaderNodeSeparateXYZ")
    cnt.links.new(ctc.outputs["Normal"], csep_n.inputs["Vector"])

    # Flat center face mask (Normal.Z > 0.90 and r_xy < 0.0107 m)
    nz_mr = cnt.nodes.new("ShaderNodeMapRange")
    nz_mr.inputs["From Min"].default_value = 0.88
    nz_mr.inputs["From Max"].default_value = 0.94
    nz_mr.inputs["To Min"].default_value = 0.0
    nz_mr.inputs["To Max"].default_value = 1.0
    nz_mr.clamp = True
    cnt.links.new(csep_n.outputs["Z"], nz_mr.inputs["Value"])

    r_mr = cnt.nodes.new("ShaderNodeMapRange")
    r_mr.inputs["From Min"].default_value = 0.0104
    r_mr.inputs["From Max"].default_value = 0.0110
    r_mr.inputs["To Min"].default_value = 1.0
    r_mr.inputs["To Max"].default_value = 0.0
    r_mr.clamp = True
    cnt.links.new(crxy.outputs["Value"], r_mr.inputs["Value"])

    edm_mask = cnt.nodes.new("ShaderNodeMath")
    edm_mask.operation = "MULTIPLY"
    cnt.links.new(nz_mr.outputs["Result"], edm_mask.inputs[0])
    cnt.links.new(r_mr.outputs["Result"], edm_mask.inputs[1])

    # Fine micro-EDM sandblast grain (Scale 1500) + broad molded rub variation
    c_edm_noise = cnt.nodes.new("ShaderNodeTexNoise")
    c_edm_noise.inputs["Scale"].default_value = 1500.0
    c_edm_noise.inputs["Detail"].default_value = 3.0
    cnt.links.new(ctc.outputs["Object"], c_edm_noise.inputs["Vector"])

    c_macro_noise = cnt.nodes.new("ShaderNodeTexNoise")
    c_macro_noise.inputs["Scale"].default_value = 180.0
    c_macro_noise.inputs["Detail"].default_value = 4.0
    cnt.links.new(ctc.outputs["Object"], c_macro_noise.inputs["Vector"])

    r_edm = cnt.nodes.new("ShaderNodeMapRange")
    r_edm.inputs["From Min"].default_value = 0.25
    r_edm.inputs["From Max"].default_value = 0.75
    r_edm.inputs["To Min"].default_value = 0.32
    r_edm.inputs["To Max"].default_value = 0.40
    r_edm.clamp = True
    cnt.links.new(c_edm_noise.outputs["Fac"], r_edm.inputs["Value"])

    r_gloss = cnt.nodes.new("ShaderNodeMapRange")
    r_gloss.inputs["From Min"].default_value = 0.25
    r_gloss.inputs["From Max"].default_value = 0.75
    r_gloss.inputs["To Min"].default_value = 0.15
    r_gloss.inputs["To Max"].default_value = 0.22
    r_gloss.clamp = True
    cnt.links.new(c_macro_noise.outputs["Fac"], r_gloss.inputs["Value"])

    cmix_r = cnt.nodes.new("ShaderNodeMix")
    cmix_r.data_type = "FLOAT"
    cnt.links.new(edm_mask.outputs["Value"], cmix_r.inputs["Factor"])
    cnt.links.new(r_gloss.outputs["Result"], cmix_r.inputs["A"])
    cnt.links.new(r_edm.outputs["Result"], cmix_r.inputs["B"])
    cnt.links.new(cmix_r.outputs["Result"], cbsdf.inputs["Roughness"])

    cbump_str = cnt.nodes.new("ShaderNodeMath")
    cbump_str.operation = "MULTIPLY"
    cbump_str.inputs[1].default_value = 0.018
    cnt.links.new(edm_mask.outputs["Value"], cbump_str.inputs[0])
    cbump = cnt.nodes.new("ShaderNodeBump")
    cbump.inputs["Distance"].default_value = 0.00005
    cnt.links.new(cbump_str.outputs["Value"], cbump.inputs["Strength"])
    cnt.links.new(c_edm_noise.outputs["Fac"], cbump.inputs["Height"])
    cnt.links.new(cbump.outputs["Normal"], cbsdf.inputs["Normal"])
    cnt.links.new(cbsdf.outputs["BSDF"], cout.inputs["Surface"])

    # --- 7. Dust_Lint (soft translucent grey-beige micro-lint, never white salt beads) ---
    mat_dust = bpy.data.materials.new("Dust_Lint")
    mat_dust.use_nodes = True
    dnt = mat_dust.node_tree
    dnt.nodes.clear()
    dout = dnt.nodes.new("ShaderNodeOutputMaterial")
    dbsdf = dnt.nodes.new("ShaderNodeBsdfPrincipled")
    dbsdf.inputs["Base Color"].default_value = (0.60, 0.58, 0.54, 1.0)
    dbsdf.inputs["Roughness"].default_value = 0.88
    dbsdf.inputs["Specular IOR Level"].default_value = 0.15
    d_transl = dnt.nodes.new("ShaderNodeBsdfTranslucent")
    d_transl.inputs["Color"].default_value = (0.66, 0.64, 0.59, 1.0)
    d_mx1 = dnt.nodes.new("ShaderNodeMixShader")
    d_mx1.inputs["Fac"].default_value = 0.35
    dnt.links.new(dbsdf.outputs["BSDF"], d_mx1.inputs[1])
    dnt.links.new(d_transl.outputs["BSDF"], d_mx1.inputs[2])
    d_transp = dnt.nodes.new("ShaderNodeBsdfTransparent")
    d_transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    d_mx2 = dnt.nodes.new("ShaderNodeMixShader")
    d_mx2.inputs["Fac"].default_value = 0.22
    dnt.links.new(d_mx1.outputs["Shader"], d_mx2.inputs[1])
    dnt.links.new(d_transp.outputs["BSDF"], d_mx2.inputs[2])
    dnt.links.new(d_mx2.outputs["Shader"], dout.inputs["Surface"])

    return mat_out, mat_in, mat_water, mat_bub, mat_lbl, mat_cap, mat_dust


def configure_world_and_cycles(scene, hdri_path=None, hdri_rot_z_deg=80.0, bg_strength=1.0):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    candidates = ("OPTIX", "CUDA") if sys.platform.startswith("linux") else ("METAL", "OPTIX", "CUDA")
    chosen = None
    enabled = []
    for backend in candidates:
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
        print("[Cycles] backend=CPU")
    else:
        scene.cycles.device = "GPU"
        print(f"[Cycles] backend={chosen} device=GPU gpus={enabled}")

    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.denoising_prefilter = "ACCURATE"
    if hasattr(scene.cycles, "denoising_use_gpu"):
        scene.cycles.denoising_use_gpu = True
    if hasattr(scene.cycles, "denoising_quality"):
        scene.cycles.denoising_quality = "HIGH"

    if chosen == "OPTIX":
        scene.cycles.max_bounces = 32
        scene.cycles.diffuse_bounces = 6
        scene.cycles.glossy_bounces = 16
        scene.cycles.transmission_bounces = 24
        scene.cycles.transparent_max_bounces = 24
        scene.cycles.volume_bounces = 0
        scene.cycles.caustics_reflective = False
        scene.cycles.caustics_refractive = False
        scene.cycles.blur_glossy = 0.0
        scene.cycles.sample_clamp_direct = 0.0
        scene.cycles.sample_clamp_indirect = 15.0
        if hasattr(scene.cycles, "use_light_tree"):
            scene.cycles.use_light_tree = False
    else:
        scene.cycles.max_bounces = 16
        scene.cycles.diffuse_bounces = 4
        scene.cycles.glossy_bounces = 8
        scene.cycles.transmission_bounces = 12
        scene.cycles.transparent_max_bounces = 12
        scene.cycles.volume_bounces = 0
        scene.cycles.caustics_reflective = False
        scene.cycles.caustics_refractive = False
        scene.cycles.blur_glossy = 0.0
        scene.cycles.sample_clamp_direct = 0.0
        scene.cycles.sample_clamp_indirect = 10.0

    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.005

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0

    use_hdri = os.path.realpath(hdri_path) if hdri_path else SHARED_HDRI
    if not os.path.exists(use_hdri):
        for candidate in FALLBACK_HDRIS:
            if os.path.exists(candidate):
                use_hdri = os.path.realpath(candidate)
                break
    assert os.path.exists(use_hdri), (
        f"Missing HDRI in assets/ ({use_hdri}). Run ./download_hdri.sh first."
    )
    print(f"[World] hdri={use_hdri} rot_z={hdri_rot_z_deg} strength={bg_strength}")
    world = bpy.data.worlds.new("Garden_HDRI_World")
    scene.world = world
    world.use_nodes = True
    wt = world.node_tree
    wt.nodes.clear()
    wout = wt.nodes.new("ShaderNodeOutputWorld")
    bg = wt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = bg_strength
    env = wt.nodes.new("ShaderNodeTexEnvironment")
    env.image = load_image_cached(use_hdri, "Linear Rec.709")
    mapping = wt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(hdri_rot_z_deg))
    tcoord = wt.nodes.new("ShaderNodeTexCoord")
    wt.links.new(tcoord.outputs["Generated"], mapping.inputs["Vector"])
    wt.links.new(mapping.outputs["Vector"], env.inputs["Vector"])
    wt.links.new(env.outputs["Color"], bg.inputs["Color"])
    wt.links.new(bg.outputs["Background"], wout.inputs["Surface"])
    return chosen


def make_camera(name, loc, target, lens_mm, fstop=None, focus_dist=None):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens_mm
    cd.sensor_width = 36.0
    cd.clip_start = 0.004
    cd.clip_end = 100.0
    if fstop is not None and focus_dist is not None:
        cd.dof.use_dof = True
        cd.dof.focus_distance = focus_dist
        cd.dof.aperture_fstop = fstop
    co = bpy.data.objects.new(name, cd)
    bpy.context.collection.objects.link(co)
    co.location = Vector(loc)
    co.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return co


def create_shadow_catcher():
    """Optional Ground_ShadowCatcher disc at world z=0.0, hidden by default for 360 orbit."""
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, radius=0.45, segments=64)
    mesh = bpy.data.meshes.new("Ground_ShadowCatcher_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("Ground_ShadowCatcher", mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = Vector((0.0, 0.0, 0.0))
    obj.is_shadow_catcher = True
    mat = bpy.data.materials.new("ShadowCatcher_Mat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.72, 0.72, 0.70, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.85
    obj.data.materials.append(mat)
    obj.hide_viewport = True
    obj.hide_render = True
    return obj


def setup_cameras(scene, parts):
    pivot = bpy.data.objects.new("Bottle_Pivot", None)
    bpy.context.collection.objects.link(pivot)
    pivot.location = Vector((0.0, 0.0, 0.1155))
    for obj in parts:
        obj.parent = pivot
        obj.location = Vector((0.0, 0.0, -0.1155))

    # Frame 1: Hero front 3/4 view (upright, smartphone deep DOF f/14)
    c1 = make_camera("Cam_01_Hero_Front", loc=(0.0, -0.375, 0.188), target=(0.0, 0.0, 0.1155), lens_mm=42.0, fstop=14.0, focus_dist=0.380)
    # Frame 2: 37° downward macro into shoulder, waterline, condensation drops, narrow waves, dark inkjet date code & bright white-backed label interior
    c2 = make_camera("Cam_02_Shoulder_Down_Macro", loc=(0.045, -0.105, 0.252), target=(0.002, 0.0, 0.165), lens_mm=52.0, fstop=11.0, focus_dist=0.118)
    # Frame 3: 72° top-down close-up on red PP cap & ultra-fine gutter dust
    c3 = make_camera("Cam_03_Cap_Top_Macro", loc=(0.0, -0.021, 0.295), target=(0.0, 0.0, 0.228), lens_mm=65.0, fstop=11.0, focus_dist=0.070)
    # Frame 4: Underside close-up of 5-petaloid base, center gate frost & contact pad scuffs
    c4 = make_camera("Cam_04_Base_Underside_Macro", loc=(0.014, -0.036, -0.102), target=(0.0, 0.0, 0.008), lens_mm=50.0, fstop=11.0, focus_dist=0.117)
    # Frame 5: Front label close-up of full authentic vector "农夫山泉 / NONGFU SPRING", 4x mountain logo & narrow waves above
    c5 = make_camera("Cam_05_Front_Label_Macro", loc=(0.0, -0.185, 0.105), target=(0.0, 0.0, 0.095), lens_mm=52.0, fstop=11.0, focus_dist=0.154)

    states = [
        (1, c1, (0.0, 0.0, 14.0), (0.0, 0.0, 0.1155), 1080, 1920, "01_hero_front.png"),
        (2, c2, (0.0, 0.0, -6.0), (0.0, 0.0, 0.1155), 1080, 1080, "02_shoulder_down_macro.png"),
        (3, c3, (0.0, 0.0, 0.0), (0.0, 0.0, 0.1155), 1080, 1080, "03_cap_top_macro.png"),
        (4, c4, (0.0, 0.0, 12.0), (0.0, 0.0, 0.1155), 1080, 1080, "04_base_underside_macro.png"),
        (5, c5, (0.0, 0.0, 0.0), (0.0, 0.0, 0.1155), 1080, 1080, "05_front_label_macro.png"),
    ]
    scene.frame_start = 1
    scene.frame_end = 5
    pivot.animation_data_create()
    for frame, cam, rot_deg, loc, _, _, _ in states:
        scene.frame_set(frame)
        pivot.location = Vector(loc)
        pivot.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
        pivot.keyframe_insert(data_path="location", frame=frame)
        pivot.keyframe_insert(data_path="rotation_euler", frame=frame)
        m = scene.timeline_markers.new(cam.name, frame=frame)
        m.camera = cam

    scene.frame_set(1)
    scene.camera = c1
    return pivot, states


def render_diagnostics(bottle, water, label, cap):
    ds = bpy.data.scenes.new("Diag_Nongfu")
    ds.render.engine = "CYCLES"
    ds.cycles.device = "GPU"
    ds.cycles.samples = 48
    ds.cycles.use_denoising = True
    ds.view_settings.view_transform = "AgX"

    w = bpy.data.worlds.new("Diag_World")
    ds.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.14, 0.15, 0.17, 1.0)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0

    def area(name, loc, tgt, energy, sz, col=(1, 1, 1)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = sz
        ld.color = col
        lo = bpy.data.objects.new(name, ld)
        ds.collection.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    area("Key", (0.5, -0.6, 0.45), (0, 0, 0.11), 16.0, 0.45, (1.0, 0.98, 0.95))
    area("Fill", (-0.5, -0.45, 0.2), (0, 0, 0.11), 8.0, 0.55, (0.85, 0.92, 1.0))
    area("Rim", (0.0, 0.5, 0.35), (0, 0, 0.11), 11.0, 0.45)

    def make_clay(name, front, back):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        o = nt.nodes.new("ShaderNodeOutputMaterial")
        b = nt.nodes.new("ShaderNodeBsdfPrincipled")
        b.inputs["Roughness"].default_value = 0.42
        g = nt.nodes.new("ShaderNodeNewGeometry")
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.inputs["A"].default_value = (*front, 1.0)
        mx.inputs["B"].default_value = (*back, 1.0)
        nt.links.new(g.outputs["Backfacing"], mx.inputs["Factor"])
        nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
        nt.links.new(b.outputs["BSDF"], o.inputs["Surface"])
        return m

    m_pet = make_clay("D_PET", (0.78, 0.79, 0.81), (0.14, 0.48, 0.86))
    m_wat = make_clay("D_Wat", (0.28, 0.72, 0.94), (0.12, 0.35, 0.55))
    m_cap = make_clay("D_Cap", (0.74, 0.14, 0.16), (0.45, 0.08, 0.10))
    m_lbl = make_clay("D_Lbl", (0.90, 0.88, 0.82), (0.55, 0.52, 0.48))

    temp_meshes = []

    def add_dup(src, mat, loc, rot_z=0.0):
        ms = src.data.copy()
        temp_meshes.append(ms)
        ms.materials.clear()
        ms.materials.append(mat)
        ob = bpy.data.objects.new(src.name + "_D", ms)
        ob.location = Vector(loc)
        ob.rotation_euler = Euler((0.0, 0.0, rot_z), "XYZ")
        ds.collection.objects.link(ob)

    def add_cut(src, mat, loc):
        cb = bmesh.new()
        cb.from_mesh(src.data)
        bmesh.ops.bisect_plane(
            cb,
            geom=cb.verts[:] + cb.edges[:] + cb.faces[:],
            plane_co=(0.0, 0.0, 0.0),
            plane_no=(0.0, -1.0, 0.0),
            clear_outer=True,
        )
        ms = bpy.data.meshes.new(src.name + "_Cut")
        temp_meshes.append(ms)
        cb.to_mesh(ms)
        cb.free()
        ms.polygons.foreach_set("use_smooth", [True] * len(ms.polygons))
        ms.materials.append(mat)
        ob = bpy.data.objects.new(src.name + "_C", ms)
        ob.location = Vector(loc)
        ds.collection.objects.link(ob)

    add_dup(bottle, m_pet, (-0.056, 0.0, 0.0), math.radians(14.0))
    add_dup(label, m_lbl, (-0.056, 0.0, 0.0), math.radians(14.0))
    add_dup(cap, m_cap, (-0.056, 0.0, 0.0), math.radians(14.0))

    add_cut(bottle, m_pet, (0.056, 0.0, 0.0))
    add_cut(water, m_wat, (0.056, 0.0, 0.0))
    add_cut(cap, m_cap, (0.056, 0.0, 0.0))

    cd = bpy.data.cameras.new("DCam")
    cd.lens = 50.0
    cd.sensor_width = 36.0
    co = bpy.data.objects.new("DCam", cd)
    ds.collection.objects.link(co)
    co.location = Vector((0.0, -0.45, 0.1155))
    co.rotation_euler = (Vector((0.0, 0.0, 0.1155)) - co.location).to_track_quat("-Z", "Y").to_euler()
    ds.camera = co

    ds.render.resolution_x = 1200
    ds.render.resolution_y = 900
    ds.render.filepath = os.path.join(RENDERS_DIR, "00_diagnostics_full.png")
    bpy.ops.render.render(write_still=True, scene=ds.name)

    # Zoomed cutaway on cap, neck flange, tall smooth shoulder & meniscus
    co.location = Vector((0.056, -0.155, 0.192))
    co.rotation_euler = (Vector((0.056, 0.0, 0.192)) - co.location).to_track_quat("-Z", "Y").to_euler()
    cd.lens = 60.0
    ds.render.resolution_x = 960
    ds.render.resolution_y = 640
    ds.render.filepath = os.path.join(RENDERS_DIR, "00_diagnostics_detail.png")
    bpy.ops.render.render(write_still=True, scene=ds.name)

    # Clean orthographic white-background front silhouette view for exact overlay vs yami_3.png
    wnt = w.node_tree
    bg_n = next(n for n in wnt.nodes if n.type == "BACKGROUND")
    lp_n = wnt.nodes.new("ShaderNodeLightPath")
    bg_cam = wnt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    bg_cam.inputs["Strength"].default_value = 3.0
    mx_w = wnt.nodes.new("ShaderNodeMixShader")
    wo_n = next(n for n in wnt.nodes if n.type == "OUTPUT_WORLD")
    wnt.links.new(lp_n.outputs["Is Camera Ray"], mx_w.inputs["Fac"])
    wnt.links.new(bg_n.outputs["Background"], mx_w.inputs[1])
    wnt.links.new(bg_cam.outputs["Background"], mx_w.inputs[2])
    wnt.links.new(mx_w.outputs["Shader"], wo_n.inputs["Surface"])

    # Hide cutaway objects so only full bottle silhouette centered at (-0.056, 0) renders
    for ob in list(ds.collection.objects):
        if ob.name.endswith("_C"):
            ob.hide_render = True
    cd.type = "ORTHO"
    cd.ortho_scale = 0.278
    co.location = Vector((-0.056, -0.50, 0.1155))
    co.rotation_euler = (Vector((-0.056, 0.0, 0.1155)) - co.location).to_track_quat("-Z", "Y").to_euler()
    ds.render.resolution_x = 757
    ds.render.resolution_y = 757
    ds.cycles.samples = 24
    ds.render.filepath = os.path.join(RENDERS_DIR, "00_ortho_front.png")
    bpy.ops.render.render(write_still=True, scene=ds.name)

    bpy.data.scenes.remove(ds, do_unlink=True)
    for m in temp_meshes:
        bpy.data.meshes.remove(m, do_unlink=True)
    for mt in (m_pet, m_wat, m_cap, m_lbl):
        bpy.data.materials.remove(mt, do_unlink=True)
    bpy.data.worlds.remove(w, do_unlink=True)


def configure_interactive_viewport(scene, focus_obj, backend=None):
    scene.cycles.use_preview_denoising = True
    scene.cycles.preview_denoiser = "OPENIMAGEDENOISE"
    scene.cycles.preview_denoising_start_sample = 1
    scene.cycles.preview_denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.preview_denoising_prefilter = "ACCURATE"
    if hasattr(scene.cycles, "preview_denoising_use_gpu"):
        scene.cycles.preview_denoising_use_gpu = True
    if hasattr(scene.cycles, "preview_denoising_quality"):
        scene.cycles.preview_denoising_quality = "HIGH"
    scene.cycles.use_preview_adaptive_sampling = True
    scene.render.preview_pixel_size = "AUTO"
    scene.cycles.preview_samples = 256 if backend == "OPTIX" else 128
    scene.cycles.preview_adaptive_threshold = 0.005 if backend == "OPTIX" else 0.01

    bpy.ops.object.select_all(action="DESELECT")
    focus_obj.select_set(True)
    bpy.context.view_layer.objects.active = focus_obj

    for ws in bpy.data.workspaces:
        for scr in ws.screens:
            for area in scr.areas:
                if area.type != "VIEW_3D":
                    continue
                sp = area.spaces.active
                sp.clip_start = 0.002
                sp.lens = 42.0
                if ws.name == "Layout":
                    sp.shading.type = "RENDERED"
                    sp.overlay.show_floor = False
                    sp.overlay.show_axis_x = False
                    sp.overlay.show_axis_y = False
                    if sp.region_3d is not None:
                        sp.region_3d.view_perspective = "PERSP"
                        sp.region_3d.view_location = Vector((0.0, 0.0, 0.1155))
                        sp.region_3d.view_distance = 0.41
                        sp.region_3d.view_rotation = Euler(
                            (math.radians(78.0), 0.0, math.radians(-14.0)), "XYZ"
                        ).to_quaternion()


def verify_all_image_paths():
    for img in bpy.data.images:
        if img.source != "FILE":
            continue
        fp = bpy.path.abspath(img.filepath)
        ok = os.path.exists(fp)
        print(f"[ImageCheck] {img.name} -> {fp} exists={ok}")
        assert ok, f"Missing image file: {fp}"


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1 :] if "--" in argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["save_only", "diag_only", "draft", "final", "all"], default="all")
    p.add_argument("--hdri", type=str, default=None)
    p.add_argument("--hdri-rot", type=float, default=80.0)
    p.add_argument("--bg-strength", type=float, default=1.0)
    p.add_argument("--exposure", type=float, default=0.0)
    return p.parse_args(argv)


def main():
    args = parse_args()
    os.makedirs(RENDERS_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    bottle, water, inner_grid, outer_grid, regions = create_pet_bottle_and_water()
    bubbles = create_air_bubbles(inner_grid, regions)
    drops = create_condensation_droplets()
    label = create_label_bopp()
    cap = create_red_cap()
    dust = create_dust_particles()
    create_shadow_catcher()

    mat_out, mat_in, mat_water, mat_bub, mat_lbl, mat_cap, mat_dust = build_materials()
    bottle.data.materials.append(mat_out)
    bottle.data.materials.append(mat_in)
    water.data.materials.append(mat_water)
    bubbles.data.materials.append(mat_bub)
    drops.data.materials.append(mat_water)
    label.data.materials.append(mat_lbl)
    cap.data.materials.append(mat_cap)
    dust.data.materials.append(mat_dust)

    backend = configure_world_and_cycles(
        scene, hdri_path=args.hdri, hdri_rot_z_deg=args.hdri_rot, bg_strength=args.bg_strength
    )
    scene.view_settings.exposure = args.exposure

    if args.mode in ("diag_only", "draft", "all"):
        render_diagnostics(bottle, water, label, cap)

    pivot, states = setup_cameras(scene, [bottle, water, bubbles, drops, label, cap, dust])
    configure_interactive_viewport(scene, bottle, backend=backend)
    verify_all_image_paths()

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH, relative_remap=True)
    print(f"[Saved] {BLEND_PATH}")

    if args.mode in ("save_only", "diag_only"):
        return

    samples = 96 if args.mode == "draft" else 256
    scale_pct = 67 if args.mode == "draft" else 100
    scene.cycles.samples = samples
    scene.render.resolution_percentage = scale_pct
    scene.render.image_settings.file_format = "PNG"

    for frame, cam, _, _, rx, ry, fname in states:
        scene.frame_set(frame)
        scene.camera = cam
        scene.render.resolution_x = rx
        scene.render.resolution_y = ry
        scene.render.filepath = os.path.join(RENDERS_DIR, fname)
        print(f"[Render] frame={frame} cam={cam.name} {rx}x{ry}@{scale_pct}% samples={samples} -> {fname}")
        bpy.ops.render.render(write_still=True)

    scene.frame_set(1)
    scene.camera = states[0][1]
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH, relative_remap=True)
    print("[Done]")


if __name__ == "__main__":
    main()
