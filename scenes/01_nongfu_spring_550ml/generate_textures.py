#!/usr/bin/env python3
"""
Procedural 4K BOPP label & photorealistic outer PET wear-map generator for
Scene 01: Classic Chinese 550ml Nongfu Spring (农夫山泉 饮用天然水) bottle.

Outputs into scenes/01_nongfu_spring_550ml/assets/:
  - nongfu_label_4k.png          (4096 x 1920, sRGB)
  - label_wear_roughness_4k.png  (2048 x 1024, grayscale)
  - pet_wear_roughness_4k.png    (4096 x 2048, grayscale)
  - pet_wear_bump_4k.png         (4096 x 2048, grayscale, 128 neutral)
  - pet_wear_scuff_mask_4k.png   (4096 x 2048, grayscale)
  - pet_datecode_mask_4k.png     (4096 x 2048, grayscale)
"""

import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(SCRIPT_DIR, "assets")
os.makedirs(ASSETS_DIR, exist_ok=True)

# Verified macOS system fonts
FONT_LOGO_ZH = "/System/Library/Fonts/Hiragino Sans GB.ttc"          # idx=2 W6
FONT_PINGFANG = "/System/Library/AssetsV2/com_apple_MobileAsset_Font8/86ba2c91f017a3749571a82f2c6d890ac7ffb2fb.asset/AssetData/PingFang.ttc"  # 3=Reg, 7=Med, 11=Semi
FONT_HELV_NEUE = "/System/Library/Fonts/HelveticaNeue.ttc"          # 1=Bold, 4=CondBold

# Brand colors measured directly from official p1_550ml.png & p7_5L.png
COL_WHITE = (245, 246, 244)
COL_GREEN_BORDER = (12, 74, 42)
COL_GREEN_DARK = (6, 56, 28)
COL_GREEN_MID = (22, 134, 74)
COL_TEAL_LIGHT = (88, 178, 162)
COL_TEAL_DARK = (46, 134, 116)
COL_RED = (216, 28, 38)
COL_RED_TEXT = (176, 20, 32)
WORDMARK_MASK_PATH = os.path.join(ASSETS_DIR, "nongfu_wordmark_mask.png")
EMBLEM_PATH = os.path.join(ASSETS_DIR, "nongfu_mountain_emblem.png")


def load_font(path, size, index=0):
    return ImageFont.truetype(path, size=int(round(size)), index=index)


# ---------------------------------------------------------------------------
# EAN-13 barcode helper (verified valid check digit for 6921168509256)
# ---------------------------------------------------------------------------
EAN_L = {
    "0": "0001101", "1": "0011001", "2": "0010011", "3": "0111101", "4": "0100011",
    "5": "0110001", "6": "0101111", "7": "0111011", "8": "0110111", "9": "0001011",
}
EAN_G = {
    "0": "0100111", "1": "0110011", "2": "0011011", "3": "0100001", "4": "0011101",
    "5": "0111001", "6": "0000101", "7": "0010001", "8": "0001001", "9": "0010111",
}
EAN_R = {k: "".join("1" if c == "0" else "0" for c in v) for k, v in EAN_L.items()}
EAN_PARITY = {
    "0": "LLLLLL", "1": "LLGLGG", "2": "LLGGLG", "3": "LLGGGL", "4": "LGLLGG",
    "5": "LGGLLG", "6": "LGGGLL", "7": "LGLGLG", "8": "LGLGGL", "9": "LGGLGL",
}


def encode_ean13(code13):
    assert len(code13) == 13 and code13.isdigit()
    total = sum(int(d) * (1 if i % 2 == 0 else 3) for i, d in enumerate(code13[:12]))
    assert (10 - total % 10) % 10 == int(code13[12]), f"Bad EAN-13 check digit: {code13}"
    pat = EAN_PARITY[code13[0]]
    bits = "101"
    for d, p in zip(code13[1:7], pat):
        bits += EAN_L[d] if p == "L" else EAN_G[d]
    bits += "01010"
    for d in code13[7:]:
        bits += EAN_R[d]
    bits += "101"
    return bits


def draw_vertical_barcode(base_img, cx, cy, code_w, code_h, code13="6921168509256"):
    """Draws crisp EAN-13 rotated 90° CCW (reads bottom->top, matching ref/5.jpg)."""
    bits = encode_ean13(code13)
    mod_w = 4
    bar_h = 220
    guard_ext = 26
    pad_l = 48
    pad_r = 24
    pad_t = 12
    pad_b = 58
    cw = pad_l + len(bits) * mod_w + pad_r
    ch = pad_t + bar_h + pad_b

    bc = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(bc)
    f_num = load_font(FONT_HELV_NEUE, 42, index=4)
    dark = COL_GREEN_DARK

    x0 = pad_l
    for i, b in enumerate(bits):
        if b == "1":
            is_guard = (i < 3) or (45 <= i < 50) or (i >= 92)
            bh = bar_h + (guard_ext if is_guard else 0)
            d.rectangle([x0 + i * mod_w, pad_t, x0 + (i + 1) * mod_w - 1, pad_t + bh], fill=dark)

    d.text((pad_l - 34, pad_t + bar_h - 2), code13[0], fill=dark, font=f_num)
    # Left 6 digits
    left_grp = code13[1:7]
    for k, ch_d in enumerate(left_grp):
        gx = x0 + (3 + k * 7 + 1) * mod_w
        d.text((gx, pad_t + bar_h + 2), ch_d, fill=dark, font=f_num)
    # Right 6 digits
    right_grp = code13[7:]
    for k, ch_d in enumerate(right_grp):
        gx = x0 + (50 + k * 7 + 1) * mod_w
        d.text((gx, pad_t + bar_h + 2), ch_d, fill=dark, font=f_num)

    # Rotate 90° CCW so human-readable digits run vertically along the right edge
    rot = bc.rotate(90, expand=True, resample=Image.Resampling.BICUBIC)
    rot = rot.resize((code_w, code_h), Image.Resampling.LANCZOS)
    base_img.alpha_composite(rot, (int(cx - code_w / 2), int(cy - code_h / 2)))


# ---------------------------------------------------------------------------
# Mountain + water-drop reflection graphic (4x supersampled smooth splines)
# ---------------------------------------------------------------------------
def _catmull_rom_chain(pts, samples_per_seg=14):
    """Smooth Catmull-Rom curve interpolation through control points."""
    if len(pts) < 3:
        return list(pts)
    ext = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for s in range(samples_per_seg):
            t = s / float(samples_per_seg)
            t2 = t * t
            t3 = t2 * t
            x = 0.5 * (
                (2.0 * p1[0])
                + (-p0[0] + p2[0]) * t
                + (2.0 * p0[0] - 5.0 * p1[0] + 4.0 * p2[0] - p3[0]) * t2
                + (-p0[0] + 3.0 * p1[0] - 3.0 * p2[0] + p3[0]) * t3
            )
            y = 0.5 * (
                (2.0 * p1[1])
                + (-p0[1] + p2[1]) * t
                + (2.0 * p0[1] - 5.0 * p1[1] + 4.0 * p2[1] - p3[1]) * t2
                + (-p0[1] + 3.0 * p1[1] - 3.0 * p2[1] + p3[1]) * t3
            )
            out.append((x, y))
    out.append(pts[-1])
    return out


def draw_mountain_logo(base_img, cx, cy, size_px):
    """Draws the iconic organic 3-peak mountain + birds + smooth water-drop reflection (4x supersample)."""
    S = int(size_px * 4)  # 4x supersample eliminates all macro aliasing
    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    horizon_y = int(S * 0.505)

    def p(nx, ny):
        return (S * (0.5 + nx * 0.44), horizon_y - ny * S * 0.36)

    def smooth_poly(ctrl_pts, fill, samples=14):
        pts = _catmull_rom_chain([p(x, y) for x, y in ctrl_pts], samples_per_seg=samples)
        d.polygon(pts, fill=fill)

    # Left teal flanking peak (smooth organic foothills & softly rounded crest)
    smooth_poly([
        (-0.95, 0.00), (-0.82, 0.22), (-0.67, 0.48), (-0.54, 0.67),
        (-0.46, 0.72), (-0.37, 0.64), (-0.25, 0.44), (-0.12, 0.19), (-0.06, 0.00),
    ], fill=COL_TEAL_LIGHT)
    # Soft diagonal snow/sunlit ridge on left peak
    smooth_poly([
        (-0.84, 0.04), (-0.70, 0.28), (-0.56, 0.54), (-0.47, 0.68),
        (-0.43, 0.56), (-0.52, 0.35), (-0.62, 0.14), (-0.68, 0.02),
    ], fill=(230, 241, 237))
    smooth_poly([
        (-0.46, 0.71), (-0.38, 0.58), (-0.29, 0.38), (-0.18, 0.18),
        (-0.27, 0.25), (-0.36, 0.40), (-0.43, 0.55),
    ], fill=COL_TEAL_DARK)

    # Right teal flanking peak (smooth undulating slopes)
    smooth_poly([
        (0.08, 0.00), (0.20, 0.24), (0.33, 0.49), (0.43, 0.66),
        (0.49, 0.70), (0.57, 0.62), (0.69, 0.41), (0.83, 0.18), (0.95, 0.00),
    ], fill=COL_TEAL_LIGHT)
    smooth_poly([
        (0.47, 0.68), (0.55, 0.58), (0.65, 0.38), (0.76, 0.16),
        (0.64, 0.22), (0.54, 0.36), (0.48, 0.52),
    ], fill=(230, 241, 237))
    smooth_poly([
        (0.20, 0.14), (0.32, 0.36), (0.42, 0.58), (0.47, 0.68),
        (0.43, 0.50), (0.38, 0.30), (0.46, 0.14), (0.56, 0.03), (0.34, 0.02),
    ], fill=COL_TEAL_DARK)

    # Central dark forest-green peak with gently rounded organic summit matching ref/6.jpg
    smooth_poly([
        (-0.47, 0.00), (-0.39, 0.20), (-0.28, 0.43), (-0.17, 0.66),
        (-0.07, 0.86), (-0.015, 0.945), (0.018, 0.952), (0.065, 0.89),
        (0.15, 0.70), (0.27, 0.46), (0.39, 0.21), (0.48, 0.00),
    ], fill=COL_GREEN_DARK)

    # Organic sunlit medium-green ridge spine & secondary forest facets
    smooth_poly([
        (0.01, 0.94), (-0.06, 0.78), (-0.13, 0.60), (-0.18, 0.44),
        (-0.10, 0.40), (-0.05, 0.54), (-0.01, 0.72),
    ], fill=COL_GREEN_MID)
    smooth_poly([
        (-0.20, 0.46), (-0.30, 0.26), (-0.36, 0.11), (-0.28, 0.06),
        (-0.19, 0.18), (-0.11, 0.32), (-0.11, 0.44),
    ], fill=(38, 118, 66))
    smooth_poly([
        (0.07, 0.70), (0.16, 0.52), (0.24, 0.32), (0.28, 0.18),
        (0.19, 0.20), (0.11, 0.36), (0.05, 0.54),
    ], fill=(22, 74, 44))
    smooth_poly([
        (-0.06, 0.24), (0.02, 0.36), (0.10, 0.24), (0.08, 0.10), (-0.02, 0.08),
    ], fill=COL_GREEN_MID)

    # Two smaller, sleeker flying teal birds upper-right of main summit
    def draw_bird(bx, by, sc):
        px, py = p(bx, by)
        r = S * sc
        top_wing = _catmull_rom_chain([
            (px - r * 1.00, py - r * 0.06),
            (px - r * 0.48, py - r * 0.48),
            (px - r * 0.04, py + r * 0.04),
            (px + r * 0.34, py - r * 0.62),
            (px + r * 0.96, py - r * 0.24),
        ], samples_per_seg=8)
        bot_wing = _catmull_rom_chain([
            (px + r * 0.96, py - r * 0.24),
            (px + r * 0.38, py - r * 0.20),
            (px - r * 0.01, py + r * 0.24),
            (px - r * 0.42, py - r * 0.14),
            (px - r * 1.00, py - r * 0.06),
        ], samples_per_seg=8)
        d.polygon(top_wing + bot_wing, fill=COL_TEAL_LIGHT)

    draw_bird(0.24, 0.80, 0.038)
    draw_bird(0.45, 0.85, 0.050)

    # Clean straight horizon clip right above first water ripple bar
    shore_y = horizon_y - S * 0.002
    mask_lower = Image.new("L", (S, S), 255)
    md = ImageDraw.Draw(mask_lower)
    md.rectangle([0, shore_y, S, S], fill=0)
    _, _, _, a_ch = canvas.split()
    a_np = np.array(a_ch, dtype=np.float32) * (np.array(mask_lower, dtype=np.float32) / 255.0)
    canvas.putalpha(Image.fromarray(a_np.astype(np.uint8)))

    # 12 organically tapered, subtly undulating central water-ripple reflection bars
    d = ImageDraw.Draw(canvas)

    def draw_ripple_bar(x0_s, x1_s, y_s, thick_s, color, wave_amp=0.0, phase=0.0):
        n_steps = 18
        top_edge = []
        bot_edge = []
        for k in range(n_steps + 1):
            u_t = k / float(n_steps)
            xx = x0_s + (x1_s - x0_s) * u_t
            taper = math.sin(u_t * math.pi) ** 0.38
            yy_c = y_s + wave_amp * math.sin(u_t * math.pi * 2.0 + phase)
            ht = 0.5 * thick_s * taper
            top_edge.append((xx, yy_c - ht))
            bot_edge.append((xx, yy_c + ht))
        d.polygon(top_edge + list(reversed(bot_edge)), fill=color)

    mid_bars = [
        (0.024, 0.390, 0.017,  0.000,  0.0012, 0.2),
        (0.054, 0.372, 0.016, -0.012, -0.0014, 0.9),
        (0.084, 0.358, 0.016,  0.008,  0.0016, 1.7),
        (0.114, 0.338, 0.015, -0.010, -0.0013, 2.5),
        (0.144, 0.308, 0.015,  0.010,  0.0015, 0.6),
        (0.174, 0.278, 0.014, -0.008, -0.0012, 1.4),
        (0.204, 0.242, 0.014,  0.006,  0.0011, 2.1),
        (0.233, 0.205, 0.013, -0.006, -0.0010, 0.4),
        (0.262, 0.168, 0.013,  0.004,  0.0009, 1.8),
        (0.290, 0.130, 0.012, -0.003, -0.0008, 2.7),
        (0.316, 0.094, 0.011,  0.002,  0.0006, 0.9),
        (0.340, 0.056, 0.010, -0.001,  0.0005, 1.3),
    ]
    for dy_frac, hw_frac, th_frac, shift, wamp, ph in mid_bars:
        draw_ripple_bar(
            S * (0.5 + shift - hw_frac * 0.56),
            S * (0.5 + shift + hw_frac * 0.56),
            horizon_y + dy_frac * S,
            th_frac * S,
            COL_GREEN_DARK,
            wave_amp=wamp * S,
            phase=ph,
        )

    # Delicate flanking teal water ripple bars (left & right lakes)
    flank_bars = [
        (-0.80, -0.44, 0.022, 0.012), (-0.86, -0.48, 0.050, 0.012), (-0.78, -0.42, 0.080, 0.012),
        (-0.88, -0.50, 0.110, 0.011), (-0.74, -0.46, 0.142, 0.011), (-0.66, -0.40, 0.174, 0.010),
        (-0.56, -0.34, 0.204, 0.009),
        (0.42, 0.80, 0.022, 0.012), (0.46, 0.86, 0.050, 0.012), (0.40, 0.78, 0.080, 0.012),
        (0.50, 0.88, 0.110, 0.011), (0.44, 0.74, 0.142, 0.011), (0.38, 0.66, 0.174, 0.010),
        (0.32, 0.56, 0.204, 0.009),
    ]
    for x0n, x1n, dy_frac, th_frac in flank_bars:
        draw_ripple_bar(
            S * (0.5 + x0n * 0.44),
            S * (0.5 + x1n * 0.44),
            horizon_y + dy_frac * S,
            th_frac * S,
            COL_TEAL_LIGHT,
            wave_amp=0.0008 * S,
            phase=dy_frac * 18.0,
        )

    # Subtle water-shimmer breaks inside dark reflection bars
    for dy_frac, nx_c, nw in [
        (0.054, 0.085, 0.036), (0.084, -0.105, 0.032), (0.114, 0.055, 0.028),
        (0.144, -0.052, 0.026), (0.174, 0.036, 0.022), (0.204, -0.028, 0.018),
    ]:
        yy = horizon_y + dy_frac * S
        d.ellipse([S * (0.5 + nx_c - nw), yy - S * 0.007, S * (0.5 + nx_c + nw), yy + S * 0.007], fill=(0, 0, 0, 0))

    final = canvas.resize((int(size_px), int(size_px)), Image.Resampling.LANCZOS)
    base_img.alpha_composite(final, (int(cx - size_px / 2), int(cy - size_px / 2)))


# ---------------------------------------------------------------------------
# Crisp vector-style small packaging icons
# ---------------------------------------------------------------------------
def draw_tidy_man_icon(base_img, cx, cy, size_px, color=COL_GREEN_DARK):
    S = int(size_px * 2)
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Person silhouette on right
    d.ellipse([S * 0.63, S * 0.10, S * 0.77, S * 0.24], fill=color)
    d.polygon([(S * 0.64, S * 0.28), (S * 0.78, S * 0.28), (S * 0.82, S * 0.56),
               (S * 0.76, S * 0.56), (S * 0.75, S * 0.90), (S * 0.66, S * 0.90),
               (S * 0.63, S * 0.60), (S * 0.59, S * 0.90), (S * 0.50, S * 0.90),
               (S * 0.56, S * 0.44), (S * 0.44, S * 0.38), (S * 0.46, S * 0.31),
               (S * 0.62, S * 0.33)], fill=color)
    # Trash bin on left
    d.polygon([(S * 0.16, S * 0.48), (S * 0.42, S * 0.48), (S * 0.38, S * 0.90), (S * 0.20, S * 0.90)],
              outline=color, width=max(4, S // 26))
    for lx in (0.24, 0.29, 0.34):
        d.line([(S * lx, S * 0.52), (S * lx, S * 0.86)], fill=color, width=max(3, S // 34))
    # Dropped wrapper dot
    d.polygon([(S * 0.28, S * 0.37), (S * 0.35, S * 0.34), (S * 0.37, S * 0.42), (S * 0.29, S * 0.44)], fill=color)
    out = im.resize((int(size_px), int(size_px)), Image.Resampling.LANCZOS)
    base_img.alpha_composite(out, (int(cx - size_px / 2), int(cy - size_px / 2)))


def draw_pine_wave_icon(d, cx, cy, sz, color=COL_WHITE):
    # Layered pine tree over wavy lines
    for top_y, bot_y, hw in [(-0.46, -0.14, 0.18), (-0.28, 0.04, 0.26), (-0.10, 0.24, 0.34)]:
        d.polygon([(cx, cy + top_y * sz), (cx - hw * sz, cy + bot_y * sz), (cx + hw * sz, cy + bot_y * sz)], fill=color)
    d.rectangle([cx - 0.05 * sz, cy + 0.20 * sz, cx + 0.05 * sz, cy + 0.34 * sz], fill=color)
    for wy in (0.34, 0.44):
        pts = [(cx + (-0.42 + 0.84 * k / 16.0) * sz, cy + (wy + 0.04 * math.sin(k * 1.15)) * sz) for k in range(17)]
        d.line(pts, fill=color, width=max(3, int(sz * 0.055)))


def draw_drop_scale_icon(d, cx, cy, sz, color=COL_WHITE):
    # Clean teardrop over horizontal balance bar & triangle fulcrum
    pts = []
    for a in range(36):
        t = 2.0 * math.pi * a / 36.0
        # Classic smooth teardrop parametrization
        x = 0.26 * math.sin(t) * (0.5 - 0.5 * math.cos(t)) ** 0.45 * 1.15
        y = -0.44 * math.cos(t) - 0.06
        pts.append((cx + x * sz, cy + y * sz))
    d.polygon(pts, fill=color)
    d.ellipse([cx - 0.11 * sz, cy - 0.04 * sz, cx + 0.11 * sz, cy + 0.15 * sz], fill=COL_RED)
    d.line([(cx - 0.40 * sz, cy + 0.30 * sz), (cx + 0.40 * sz, cy + 0.30 * sz)], fill=color, width=max(4, int(sz * 0.06)))
    d.polygon([(cx, cy + 0.29 * sz), (cx - 0.11 * sz, cy + 0.46 * sz), (cx + 0.11 * sz, cy + 0.46 * sz)], fill=color)


def draw_bottle_tree_icon(d, cx, cy, sz, color=COL_WHITE):
    # Bottle silhouette with pine cutout
    d.rectangle([cx - 0.11 * sz, cy - 0.46 * sz, cx + 0.11 * sz, cy - 0.33 * sz], fill=color)
    d.polygon([
        (cx - 0.12 * sz, cy - 0.33 * sz), (cx + 0.12 * sz, cy - 0.33 * sz),
        (cx + 0.22 * sz, cy - 0.12 * sz), (cx + 0.22 * sz, cy + 0.44 * sz),
        (cx - 0.22 * sz, cy + 0.44 * sz), (cx - 0.22 * sz, cy - 0.12 * sz),
    ], fill=color)
    # Pine cutout inside bottle
    for top_y, bot_y, hw in [(-0.14, 0.08, 0.09), (0.00, 0.22, 0.13), (0.12, 0.32, 0.16)]:
        d.polygon([(cx, cy + top_y * sz), (cx - hw * sz, cy + bot_y * sz), (cx + hw * sz, cy + bot_y * sz)], fill=COL_RED)


def draw_phone_icon(d, cx, cy, sz, color=COL_WHITE):
    d.arc([cx - 0.38 * sz, cy - 0.42 * sz, cx + 0.38 * sz, cy + 0.42 * sz], 115, 250, fill=color, width=max(5, int(sz * 0.18)))
    d.rounded_rectangle([cx - 0.08 * sz, cy - 0.45 * sz, cx + 0.14 * sz, cy - 0.20 * sz], radius=4, fill=color)
    d.rounded_rectangle([cx - 0.04 * sz, cy + 0.18 * sz, cx + 0.18 * sz, cy + 0.43 * sz], radius=4, fill=color)


# ---------------------------------------------------------------------------
# 1. Main 4K Label Texture (4096 x 1920)
# ---------------------------------------------------------------------------
def build_nongfu_label():
    W, H = 4096, 1920
    img = Image.new("RGBA", (W, H), (*COL_WHITE, 255))

    # Vectorized red lower wave field & forest green borders
    u = np.linspace(0.0, 1.0, W, endpoint=False)[None, :]
    y = np.arange(H, dtype=np.float32)[:, None]

    # Slim top/bottom green borders & gentle wave measured from official p1_550ml.png
    # Front/Back center dips to 0.452*H (868 px); Side panels rise to 0.408*H (783 px)
    y_wave = 0.430 * H + 0.022 * H * np.cos(4.0 * math.pi * (u - 0.375))
    border_h = 0.0255 * H

    arr = np.zeros((H, W, 4), dtype=np.uint8)
    arr[:, :, :3] = COL_WHITE
    arr[:, :, 3] = 255

    # Antialiased wave transition (1.5 px feather)
    alpha_red = np.clip((y - y_wave + 0.75) / 1.5, 0.0, 1.0)[:, :, None]
    red_rgb = np.array(COL_RED, dtype=np.float32)[None, None, :]
    arr[:, :, :3] = np.round(arr[:, :, :3] * (1.0 - alpha_red) + red_rgb * alpha_red).astype(np.uint8)

    # Top and bottom dark forest green borders
    border_mask = (y < border_h) | (y >= H - border_h)
    arr[:, :, :3] = np.where(border_mask[:, :, None], np.array(COL_GREEN_BORDER, dtype=np.uint8), arr[:, :, :3])
    img = Image.fromarray(arr, mode="RGBA")
    d = ImageDraw.Draw(img)

    # ---- Helper for centered text ----
    def draw_centered(cx, cy, text, font, fill=COL_WHITE, stroke_width=0):
        bb = d.textbbox((0, 0), text, font=font, stroke_width=stroke_width)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        d.text((cx - tw / 2 - bb[0], cy - th / 2 - bb[1]), text, fill=fill, font=font,
               stroke_width=stroke_width, stroke_fill=fill)
        return tw, th

    # ---- Helper for left-aligned text lines ----
    def draw_lines(x0, y0, lines, font, fill=COL_WHITE, line_gap=1.22):
        cy = y0
        for ln in lines:
            d.text((x0, cy), ln, fill=fill, font=font)
            bb = d.textbbox((0, 0), "测Ag", font=font)
            cy += (bb[3] - bb[1]) * line_gap
        return cy

    # ------------------------------------------------------------------
    # Front (u=0.375) & Back (u=0.875) Main Logo Panels (authentic emblem + SVG wordmark)
    # ------------------------------------------------------------------
    assert os.path.exists(EMBLEM_PATH), f"Missing authentic mountain emblem: {EMBLEM_PATH}"
    emb_raw = Image.open(EMBLEM_PATH).convert("RGBA")
    # Gently match official p7_5L.png/p1_550ml.png plump rounded bowl & bold front presence
    emb_w = 980
    emb_h = 596
    emb_rs = emb_raw.resize((emb_w, emb_h), Image.Resampling.LANCZOS)
    emb_top_y = int(H * 0.114)  # 219..815 px (clean cradle gap above 868 px wave & wrap seam)

    assert os.path.exists(WORDMARK_MASK_PATH), f"Missing authentic wordmark mask: {WORDMARK_MASK_PATH}"
    wm_mask_raw = Image.open(WORDMARK_MASK_PATH).convert("L")
    wm_w = 900
    wm_h = int(round(wm_w * wm_mask_raw.height / wm_mask_raw.width))  # ~373 px
    wm_mask = wm_mask_raw.resize((wm_w, wm_h), Image.Resampling.LANCZOS)
    wm_rgba = Image.new("RGBA", (wm_w, wm_h), (*COL_WHITE, 0))
    wm_rgba.putalpha(wm_mask)
    wm_top_y = int(H * 0.548)  # 1052..1450 px (matches official 550ml tight vertical lockup)

    f_reg = load_font(FONT_HELV_NEUE, 48, index=1)
    f_sub = load_font(FONT_PINGFANG, 68, index=11)
    f_ml = load_font(FONT_HELV_NEUE, 94, index=4)

    for u_center in (0.375, 0.875):
        cx = u_center * W
        # Authentic unwarped 3-spot-ink mountain + plump rounded water-drop reflection
        ex0 = int(round(cx - emb_w / 2))
        img.alpha_composite(emb_rs, (ex0, emb_top_y))

        # Authentic Wikimedia vector wordmark "农夫山泉 / NONGFU SPRING"
        wx0 = int(round(cx - wm_w / 2))
        img.alpha_composite(wm_rgba, (wx0, wm_top_y))
        d = ImageDraw.Draw(img)

        # Crisp ® superscript right beside upper-right corner of 泉 (stays well inside u=1.0 seam)
        d.text((wx0 + wm_w + 4, wm_top_y - 4), "®", fill=COL_WHITE, font=f_reg)

        # "饮用天然水  净含量 550ml" tucked cleanly right under "NONGFU SPRING"
        t1 = "饮用天然水  净含量 "
        t2 = "550ml"
        b1 = d.textbbox((0, 0), t1, font=f_sub)
        b2 = d.textbbox((0, 0), t2, font=f_ml)
        w1 = b1[2] - b1[0]
        w2 = b2[2] - b2[0]
        total_w = w1 + w2
        sx = cx - total_w / 2
        base_y = H * 0.835
        d.text((sx, base_y - b1[3]), t1, fill=COL_WHITE, font=f_sub)
        d.text((sx + w1, base_y - b2[3] + 3), t2, fill=COL_WHITE, font=f_ml)

    # ------------------------------------------------------------------
    # Side Panel A (u=0.625): Retail price tag, Mineral table, Brand story
    # ------------------------------------------------------------------
    cx_a = 0.625 * W
    px0_a = cx_a - 365
    # Dark green rounded-bottom hanging price tag attached to slim top border (49 px)
    tag_w, tag_h = 540, 114
    d.rounded_rectangle([cx_a - tag_w / 2, border_h - 14, cx_a + tag_w / 2, border_h + tag_h],
                        radius=24, fill=COL_GREEN_BORDER)
    f_pt_zh = load_font(FONT_PINGFANG, 52, index=11)
    f_pt_num = load_font(FONT_HELV_NEUE, 88, index=4)
    p_a, p_b, p_c = "建议零售价", "2.00", "元"
    ba = d.textbbox((0, 0), p_a, font=f_pt_zh)
    bb_n = d.textbbox((0, 0), p_b, font=f_pt_num)
    bc = d.textbbox((0, 0), p_c, font=f_pt_zh)
    tw_tag = (ba[2] - ba[0]) + 10 + (bb_n[2] - bb_n[0]) + 6 + (bc[2] - bc[0])
    tx = cx_a - tw_tag / 2
    ty_base = border_h + 88
    d.text((tx, ty_base - ba[3]), p_a, fill=COL_WHITE, font=f_pt_zh)
    tx += (ba[2] - ba[0]) + 10
    d.text((tx, ty_base - bb_n[3] + 4), p_b, fill=COL_WHITE, font=f_pt_num)
    tx += (bb_n[2] - bb_n[0]) + 6
    d.text((tx, ty_base - bc[3]), p_c, fill=COL_WHITE, font=f_pt_zh)

    # Mineral table tightened cleanly above y_wave_side=783 px
    f_tbl_h = load_font(FONT_PINGFANG, 46, index=11)
    f_tbl_s = load_font(FONT_PINGFANG, 40, index=7)
    f_tbl_r = load_font(FONT_PINGFANG, 38, index=7)
    f_tbl_v = load_font(FONT_HELV_NEUE, 40, index=4)
    lx, rx = cx_a - 275, cx_a + 275
    draw_centered(cx_a, 226, "饮用天然水特征性指标", f_tbl_h, fill=COL_RED_TEXT)
    d.rectangle([lx, 264, rx, 271], fill=COL_RED_TEXT)
    draw_centered(cx_a, 304, "每100ml含量 (μg/100ml)", f_tbl_s, fill=COL_RED_TEXT)
    d.rectangle([lx, 338, rx, 344], fill=COL_RED_TEXT)

    rows = [("钙", "≥400"), ("镁", "≥50"), ("钾", "≥35"), ("钠", "≥80"), ("偏硅酸", "≥180")]
    ry = 358
    for name, val in rows:
        d.text((lx + 14, ry), name, fill=COL_RED_TEXT, font=f_tbl_r)
        bg = d.textbbox((0, 0), "≥", font=f_tbl_r)
        bn = d.textbbox((0, 0), val[1:], font=f_tbl_v)
        d.text((rx - 14 - (bn[2] - bn[0]) - (bg[2] - bg[0]) - 2, ry), "≥", fill=COL_RED_TEXT, font=f_tbl_r)
        d.text((rx - 14 - (bn[2] - bn[0]), ry + 4), val[1:], fill=COL_RED_TEXT, font=f_tbl_v)
        ry += 54
    d.rectangle([lx, ry + 6, rx, ry + 13], fill=COL_RED_TEXT)
    draw_centered(cx_a, ry + 50, "pH值(25°C) 7.3±0.5", f_tbl_h, fill=COL_RED_TEXT)

    # Lower red half: philosophy + 3 white icons & story copy (starts cleanly at y=855 px)
    f_sh = load_font(FONT_PINGFANG, 44, index=11)
    f_sb = load_font(FONT_PINGFANG, 36, index=7)
    f_sm = load_font(FONT_PINGFANG, 28, index=3)

    d.text((px0_a + 140, 865), "基于我们的理念，", fill=COL_WHITE, font=f_sh)
    d.text((px0_a + 140, 924), "农夫山泉", fill=COL_WHITE, font=f_sh)
    draw_lines(px0_a + 140, 988, [
        "从不在水中添加人工矿物质",
        "从不添加任何添加剂",
        "从不使用城市自来水",
    ], f_sb, fill=COL_WHITE, line_gap=1.22)

    d.text((px0_a + 140, 1168), "每一滴农夫山泉", fill=COL_WHITE, font=f_sh)

    # Icon 1 + text (matches Side Panel B 长白山 source consistently!)
    draw_pine_wave_icon(d, px0_a + 64, 1316, 108)
    draw_lines(px0_a + 140, 1254, [
        "源自天然 取自长白山优质天然",
        "水源，经冻土层、岩层天然过滤",
        "与矿化，清澈纯净，味道甘冽。",
    ], f_sm, fill=COL_WHITE, line_gap=1.36)

    # Icon 2 + text
    draw_drop_scale_icon(d, px0_a + 64, 1488, 102)
    draw_lines(px0_a + 140, 1428, [
        "呈天然弱碱性 存在钾、钙、钠、",
        "镁、偏硅酸等多种人体所需的天",
        "然矿物元素，适合长期饮用。",
    ], f_sm, fill=COL_WHITE, line_gap=1.36)

    # Icon 3 + text
    draw_bottle_tree_icon(d, px0_a + 64, 1660, 102)
    draw_lines(px0_a + 140, 1602, [
        "坚持水源地生产 农夫山泉始终",
        "坚持水源地建厂的理念，以确",
        "保每一瓶天然品质。",
    ], f_sm, fill=COL_WHITE, line_gap=1.36)

    # ------------------------------------------------------------------
    # Side Panel B (u=0.125): Tidy-man icon, EAN-13 barcode, Legal specs
    # ------------------------------------------------------------------
    cx_b = 0.125 * W
    px0_b = cx_b - 335
    draw_tidy_man_icon(img, cx_b - 220, 405, 212)
    draw_vertical_barcode(img, cx_b + 125, 405, code_w=365, code_h=560, code13="6921168509256")
    d = ImageDraw.Draw(img)

    f_lg = load_font(FONT_PINGFANG, 31, index=7)
    f_lg_b = load_font(FONT_PINGFANG, 33, index=11)
    f_hot = load_font(FONT_HELV_NEUE, 46, index=4)
    f_url = load_font(FONT_HELV_NEUE, 38, index=1)

    ly = draw_lines(px0_b, 875, [
        "配料表：天然水   保质期：二年",
        "生产日期：见瓶体  贮存条件：",
        "避免日光直接照射及高温",
        "水源类别：自涌泉",
        "水源地址：吉林长白山天然矿泉水",
        "临江饮用水水源保护区",
        "产品标准号：Q/NFS 0001S",
        "委托商：农夫山泉股份有限公司",
        "地址：浙江省杭州市西湖区葛衙庄181号",
        "生产商：农夫山泉临江长白山饮用水",
        "有限公司  地址：临江市大湖街道临城",
        "产地：吉林省白山市临江市",
        "生产许可证编号：SC10622068142504",
    ], f_lg, fill=COL_WHITE, line_gap=1.30)

    draw_phone_icon(d, px0_b + 24, ly + 44, 62)
    d.text((px0_b + 62, ly + 10), "全国服务热线：", fill=COL_WHITE, font=f_lg_b)
    d.text((px0_b + 300, ly + 6), "95077", fill=COL_WHITE, font=f_hot)
    d.text((px0_b + 62, ly + 64), "www.nongfuspring.com", fill=COL_WHITE, font=f_url)

    # Subtle BOPP shelf-wear micro-scuffs on print ink (very light, realistic)
    rng = np.random.default_rng(42)
    wear = Image.new("L", (W, H), 0)
    wd = ImageDraw.Draw(wear)
    for _ in range(95):
        sx = rng.uniform(0, W)
        sy = rng.uniform(border_h + 40, H - border_h - 40)
        ln = rng.uniform(35, 220)
        ang = rng.normal(0.0, 0.08)
        wd.line([(sx, sy), (sx + math.cos(ang) * ln, sy + math.sin(ang) * ln)],
                fill=int(rng.uniform(10, 26)), width=int(rng.integers(1, 3)))
    # Slightly stronger edge abrasion near top/bottom borders
    for _ in range(55):
        sx = rng.uniform(0, W)
        sy = rng.uniform(0.03 * H, 0.07 * H) if rng.random() < 0.5 else rng.uniform(0.93 * H, 0.97 * H)
        ln = rng.uniform(25, 140)
        wd.line([(sx, sy), (sx + ln, sy + rng.uniform(-3, 3))], fill=int(rng.uniform(14, 34)), width=2)
    wear_np = (np.array(wear, dtype=np.float32) / 255.0)[:, :, None]
    out_rgb = np.array(img.convert("RGB"), dtype=np.float32)
    out_rgb = out_rgb * (1.0 - wear_np * 0.45) + 235.0 * (wear_np * 0.45)
    out_path = os.path.join(ASSETS_DIR, "nongfu_label_4k.png")
    Image.fromarray(np.clip(out_rgb, 0, 255).astype(np.uint8)).save(out_path, optimize=False)
    print(f"[Saved] {out_path} ({W}x{H})")


# ---------------------------------------------------------------------------
# 2. Label Wear Roughness Map (2048 x 1024)
# ---------------------------------------------------------------------------
def build_label_roughness():
    W, H = 2048, 1024
    rng = np.random.default_rng(102)
    u = np.linspace(0, 1, W, endpoint=False)[None, :]
    y = np.arange(H, dtype=np.float32)[:, None]
    y_wave = 0.430 * H + 0.022 * H * np.cos(4.0 * math.pi * (u - 0.375))
    is_red = np.clip((y - y_wave) / 3.0, 0.0, 1.0)
    # White BOPP satin base (0.195) vs glossy rotogravure red ink (0.115) & green borders (0.125)
    r = 0.195 * (1.0 - is_red) + 0.115 * is_red
    border_h = 0.0255 * H
    is_border = ((y < border_h) | (y >= H - border_h)).astype(np.float32)
    r = r * (1.0 - is_border) + 0.125 * is_border
    # Subtle vertical lap-seam glue sheen near u=0.0 / u=1.0
    seam_dist = np.minimum(u, 1.0 - u)
    seam_sheen = -0.022 * np.exp(-((seam_dist / 0.008) ** 2))
    r = np.clip(r + seam_sheen, 0.07, 0.55)
    # Subtle vertical coating micro-variation
    col_noise = rng.normal(0.0, 0.010, size=(1, W)).astype(np.float32)
    col_img = Image.fromarray(np.clip((col_noise + 0.5) * 255, 0, 255).astype(np.uint8))
    col_img = col_img.filter(ImageFilter.GaussianBlur(radius=3))
    r += (np.array(col_img, dtype=np.float32) / 255.0 - 0.5) * 0.5

    # Soft finger-oil smudge patches (subtle, realistic)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    for cx, cy, sx, sy, amp in [
        (0.32 * W, 0.58 * H, 140, 110, 0.032),
        (0.68 * W, 0.42 * H, 160, 100, 0.028),
        (0.18 * W, 0.64 * H, 120, 95, 0.026),
    ]:
        r += amp * np.exp(-(((xx - cx) / sx) ** 2 + ((yy - cy) / sy) ** 2))

    # ~55 fine horizontal transport scuff strokes
    sc = Image.new("L", (W, H), 0)
    sd = ImageDraw.Draw(sc)
    for _ in range(55):
        x0 = rng.uniform(0, W)
        y0 = rng.uniform(20, H - 20)
        ln = rng.uniform(30, 175)
        ang = rng.normal(0.0, 0.06)
        sd.line([(x0, y0), (x0 + math.cos(ang) * ln, y0 + math.sin(ang) * ln)],
                fill=int(rng.uniform(38, 92)), width=int(rng.integers(1, 2)))
    sc = sc.filter(ImageFilter.GaussianBlur(radius=0.6))
    r += (np.array(sc, dtype=np.float32) / 255.0) * 0.16

    out_path = os.path.join(ASSETS_DIR, "label_wear_roughness_4k.png")
    Image.fromarray(np.clip(r * 255.0, 0, 255).astype(np.uint8)).save(out_path)
    print(f"[Saved] {out_path} ({W}x{H})")


# ---------------------------------------------------------------------------
# 3. Outer PET Wear Maps (4096 x 2048): roughness, neutral bump, scuff mask, laser datecode
#    Mapping: v = z / 0.212 (v=0 base at bottom of PNG, v=1 lip top at top of PNG)
# ---------------------------------------------------------------------------
def build_pet_wear_maps():
    W, H = 4096, 2048
    rng = np.random.default_rng(202612)

    def v_to_y(v):
        return (1.0 - v) * (H - 1)

    # Base crystal-clear PET roughness ~ 0.004 (keep 90%+ clean!)
    rough = np.full((H, W), 0.004, dtype=np.float32)
    scuff_mask = np.zeros((H, W), dtype=np.float32)
    bump = np.full((H, W), 0.5, dtype=np.float32)

    # --- A. Two realistic conveyor / case-pack horizontal bumper scuff rings (v = z / 0.226) ---
    # Lower bumper: z = 20..34 mm -> v = 0.088..0.150
    # Upper bumper ridge (above label): z = 131..145 mm -> v = 0.580..0.642
    ring_img_r = Image.new("L", (W, H), 0)
    ring_img_m = Image.new("L", (W, H), 0)
    ring_img_b = Image.new("L", (W, H), 128)
    dr = ImageDraw.Draw(ring_img_r)
    dm = ImageDraw.Draw(ring_img_m)
    db = ImageDraw.Draw(ring_img_b)

    for (v_lo, v_hi, n_strokes, amp_r, amp_m) in [
        (0.088, 0.150, 420, 0.88, 0.62),
        (0.580, 0.642, 380, 0.78, 0.56),
    ]:
        for _ in range(n_strokes):
            vm = rng.uniform(v_lo, v_hi)
            # Stronger density near center of contact ring
            vc = 0.5 * (v_lo + v_hi)
            falloff = math.exp(-(((vm - vc) / (0.36 * (v_hi - v_lo))) ** 2))
            if rng.random() > 0.25 + 0.75 * falloff:
                continue
            y0 = v_to_y(vm)
            x0 = rng.uniform(0, W)
            ln = rng.uniform(35, 175)
            dy = rng.normal(0.0, 2.0)
            w = int(rng.choice([1, 1, 1, 2]))
            val_r = int(rng.uniform(38, 138) * (0.45 + 0.55 * falloff) * amp_r)
            val_m = int(rng.uniform(16, 62) * (0.45 + 0.55 * falloff) * amp_m)
            b_val = 128 - int(rng.uniform(6, 20) * falloff)
            for dx_wrap in (0, -W, W):
                if x0 + dx_wrap + ln < -10 or x0 + dx_wrap > W + 10:
                    continue
                pts = [(x0 + dx_wrap, y0), (x0 + dx_wrap + ln, y0 + dy)]
                dr.line(pts, fill=min(255, val_r), width=w)
                dm.line(pts, fill=min(255, val_m), width=w)
                db.line(pts, fill=max(0, b_val), width=max(1, w))

    # --- B. ~240 short, softly curved hairline scratches (72% around shipping contact rings) ---
    for _ in range(240):
        zone = rng.choice(["shoulder", "upper_ring", "lower_ring", "label_edge"], p=[0.18, 0.36, 0.36, 0.10])
        if zone == "shoulder":
            v0 = rng.uniform(0.68, 0.90)
        elif zone == "upper_ring":
            v0 = rng.uniform(0.575, 0.655)
        elif zone == "lower_ring":
            v0 = rng.uniform(0.082, 0.158)
        else:
            v0 = rng.uniform(0.15, 0.18) if rng.random() < 0.5 else rng.uniform(0.55, 0.58)
        x0 = rng.uniform(0, W)
        y0 = v_to_y(v0)
        ln = rng.uniform(30, 135)  # ~1.5..6.5 mm organic scratches (no giant straight needles)
        ang = rng.uniform(-math.pi, math.pi)
        if rng.random() < 0.65:
            ang = rng.normal(0.0, 0.35)
        curve = rng.normal(0.0, 0.28)
        pts = []
        for s in range(7):
            t = s / 6.0
            a = ang + curve * (t - 0.5)
            pts.append((x0 + math.cos(a) * ln * t, y0 + math.sin(a) * ln * t))
        w = 1
        vr = int(rng.uniform(62, 165))
        vm = int(rng.uniform(18, 56))
        vb = 128 - int(rng.uniform(10, 28))
        for dx_wrap in (0, -W, W):
            wpts = [(px + dx_wrap, py) for px, py in pts]
            if max(px for px, _ in wpts) < -5 or min(px for px, _ in wpts) > W + 5:
                continue
            dr.line(wpts, fill=vr, width=w)
            dm.line(wpts, fill=vm, width=w)
            db.line(wpts, fill=vb, width=w)

    ring_img_r = ring_img_r.filter(ImageFilter.GaussianBlur(radius=0.5))
    ring_img_m = ring_img_m.filter(ImageFilter.GaussianBlur(radius=0.45))
    ring_img_b = ring_img_b.filter(ImageFilter.GaussianBlur(radius=0.4))

    rough = np.maximum(rough, (np.array(ring_img_r, dtype=np.float32) / 255.0) * 0.38)
    scuff_mask = np.maximum(scuff_mask, (np.array(ring_img_m, dtype=np.float32) / 255.0) * 0.65)
    bump = np.array(ring_img_b, dtype=np.float32) / 255.0

    # --- C. 3 faint hand-oil / fingerprint smudges with warped organic ridges (not bullseyes) ---
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    for (uc, vc, sx, sy, amp, rot) in [
        (0.34, 0.805, 195, 96, 0.072, 0.35),  # front-left upper egg-shoulder pinch
        (0.46, 0.695, 180, 92, 0.060, -0.28), # front-right wave band touch
        (0.64, 0.825, 185, 94, 0.056, 0.22),  # right egg-shoulder
    ]:
        cx = uc * W
        cy = v_to_y(vc)
        dx = (xx - cx + W / 2) % W - W / 2
        dy = yy - cy
        ca, sa = math.cos(rot), math.sin(rot)
        rx = dx * ca + dy * sa
        ry = -dx * sa + dy * ca
        env = np.exp(-((rx / sx) ** 2 + (ry / sy) ** 2))
        warp = 0.09 * sx * np.sin(ry * 0.025) + 0.06 * sy * np.cos(rx * 0.02)
        rad = np.sqrt(((rx + warp) * 0.78) ** 2 + (ry * 1.25) ** 2)
        ridges = 0.68 + 0.32 * np.sin(rad * 0.52 + 0.018 * rx)
        smudge = env * ridges * amp
        rough = np.clip(rough + smudge, 0.0, 0.42)
        scuff_mask = np.clip(scuff_mask + env * ridges * 0.055, 0.0, 1.0)

    # --- D. Very subtle upward-facing shoulder dust micro-haze (avoid snowy white dots) ---
    v_grid = 1.0 - yy / (H - 1)
    dust_zone = np.clip((v_grid - 0.73) / 0.14, 0.0, 1.0) * np.clip((0.925 - v_grid) / 0.025, 0.0, 1.0)
    low_noise = rng.random((H // 16, W // 16)).astype(np.float32)
    low_img = Image.fromarray((low_noise * 255).astype(np.uint8)).resize((W, H), Image.Resampling.BICUBIC)
    low_img = low_img.filter(ImageFilter.GaussianBlur(radius=18))
    cloud = np.array(low_img, dtype=np.float32) / 255.0
    rough = np.clip(rough + dust_zone * (0.008 + 0.018 * cloud), 0.0, 0.44)
    scuff_mask = np.clip(scuff_mask + dust_zone * (0.008 + 0.020 * cloud), 0.0, 1.0)

    # Ultra-fine settled dust specks (0.5..1.2 px, subtle opacity)
    sp_r = Image.new("L", (W, H), 0)
    sp_m = Image.new("L", (W, H), 0)
    dsr = ImageDraw.Draw(sp_r)
    dsm = ImageDraw.Draw(sp_m)
    for _ in range(950):
        vs = rng.uniform(0.73, 0.915) if rng.random() < 0.78 else rng.uniform(0.05, 0.72)
        xs = rng.uniform(0, W)
        ys = v_to_y(vs)
        rad = rng.uniform(0.5, 1.2)
        dsr.ellipse([xs - rad, ys - rad, xs + rad, ys + rad], fill=int(rng.uniform(75, 155)))
        dsm.ellipse([xs - rad, ys - rad, xs + rad, ys + rad], fill=int(rng.uniform(60, 145)))
    rough = np.maximum(rough, (np.array(sp_r, dtype=np.float32) / 255.0) * 0.36)
    scuff_mask = np.maximum(scuff_mask, (np.array(sp_m, dtype=np.float32) / 255.0) * 0.32)

    for name, arr in [
        ("pet_wear_roughness_4k.png", rough),
        ("pet_wear_bump_4k.png", bump),
        ("pet_wear_scuff_mask_4k.png", scuff_mask),
    ]:
        out_path = os.path.join(ASSETS_DIR, name)
        Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8)).save(out_path)
        print(f"[Saved] {out_path} ({W}x{H}) min={arr.min():.3f} p50={np.median(arr):.3f} p99={np.percentile(arr, 99):.3f} max={arr.max():.3f}")

    # --- E. Crisp 5x7 dot-matrix laser production code on upper-front-right shoulder ---
    GLYPHS = {
        "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
        "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
        "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
        "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
        "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
        "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
        "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
        "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
        "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
        ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
        " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
    }
    dc = Image.new("L", (W, H), 0)
    dcd = ImageDraw.Draw(dc)
    code_str = "20261218 09:42 B3"
    # Positioned on smooth upper-front-right egg-shoulder: u = 0.405..0.515, v = 0.802..0.828 (z ~ 181..187 mm)
    x_start = int(0.405 * W)
    y_start = int(v_to_y(0.828))
    pitch_x = 4.5
    pitch_y = 6.0
    dot_r = 2.15
    for ci, ch in enumerate(code_str):
        grid = GLYPHS[ch]
        for gy, row in enumerate(grid):
            for gx, bit in enumerate(row):
                if bit == "1":
                    px = x_start + ci * (6.1 * pitch_x) + gx * pitch_x + rng.normal(0.0, 0.22)
                    py = y_start + gy * pitch_y + rng.normal(0.0, 0.22)
                    val = int(rng.uniform(210, 255))
                    dcd.ellipse([px - dot_r, py - dot_r, px + dot_r, py + dot_r], fill=val)
    dc = dc.filter(ImageFilter.GaussianBlur(radius=0.35))
    out_dc = os.path.join(ASSETS_DIR, "pet_datecode_mask_4k.png")
    dc.save(out_dc)
    print(f"[Saved] {out_dc} ({W}x{H}) nonzero={np.count_nonzero(np.array(dc))}")


def main():
    if os.environ.get("WEAR_ONLY") != "1":
        build_nongfu_label()
        build_label_roughness()
    build_pet_wear_maps()
    print("[Done] Case 02 Nongfu Spring textures generated.")


if __name__ == "__main__":
    main()
