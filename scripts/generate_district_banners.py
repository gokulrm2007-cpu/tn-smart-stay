# -*- coding: utf-8 -*-
"""
Generates 38 unique, high-resolution local district cover banners under
app/static/images/districts/<slug>.jpg using Pillow + regional base photos,
distinct color harmonies, subtle geometric architectural accents, and clean
typography. Guarantees zero broken external links across all 38 districts.
"""

import os
import sys
import hashlib
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, BASE_DIR)

from app.services.helpers import slugify
from app.services.tn_data import TN_DISTRICTS

PG_IMG_DIR = os.path.join(BASE_DIR, "app", "static", "images", "pg")
OUT_DIR = os.path.join(BASE_DIR, "app", "static", "images", "districts")
os.makedirs(OUT_DIR, exist_ok=True)

PALETTES = {
    "Northern Tamil Nadu": [((13, 43, 82), (14, 116, 144)), ((15, 39, 68), (13, 148, 136)), ((23, 52, 92), (16, 128, 112))],
    "Western Tamil Nadu": [((15, 76, 92), (16, 185, 129)), ((12, 65, 84), (20, 140, 120)), ((20, 68, 92), (13, 148, 136))],
    "Central Tamil Nadu": [((19, 78, 94), (15, 118, 110)), ((16, 56, 86), (16, 148, 122)), ((13, 62, 82), (20, 134, 128))],
    "Southern Tamil Nadu": [((14, 52, 90), (13, 148, 136)), ((18, 66, 92), (16, 160, 122)), ((11, 46, 82), (14, 132, 138))],
}

BASE_PHOTOS = [
    os.path.join(BASE_DIR, "app", "static", "images", "hero-tn-stay.jpg"),
    os.path.join(PG_IMG_DIR, "ext-coliving.jpg"),
    os.path.join(PG_IMG_DIR, "ext-mens.jpg"),
    os.path.join(PG_IMG_DIR, "ext-womens.jpg"),
]


def _load_font(size: int, bold: bool = True):
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\calibrib.ttf" if bold else r"C:\Windows\Fonts\calibri.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _create_banner(district: dict, idx: int) -> str:
    slug = slugify(district["name"])
    out_path = os.path.join(OUT_DIR, f"{slug}.jpg")
    w, h = 960, 600

    # Pick unique photo crop & gradient tint per district
    available_bases = [p for p in BASE_PHOTOS if os.path.exists(p)]
    digest = int(hashlib.md5(district["name"].encode("utf-8")).hexdigest(), 16)
    base_file = available_bases[(idx + digest) % len(available_bases)]

    with Image.open(base_file) as raw:
        raw = raw.convert("RGB")
        # Vary crop window slightly so neighboring cards look distinct
        rw, rh = raw.size
        target_ratio = w / h
        if rw / rh > target_ratio:
            new_w = int(rh * target_ratio)
            max_offset = max(0, rw - new_w)
            offset_x = int(max_offset * ((idx * 37) % 100) / 100.0)
            crop = raw.crop((offset_x, 0, offset_x + new_w, rh))
        else:
            new_h = int(rw / target_ratio)
            max_offset = max(0, rh - new_h)
            offset_y = int(max_offset * ((idx * 29) % 100) / 100.0)
            crop = raw.crop((0, offset_y, rw, offset_y + new_h))
        if idx % 2 == 1:
            crop = crop.transpose(Image.FLIP_LEFT_RIGHT)
        base_img = crop.resize((w, h), Image.Resampling.LANCZOS)
        base_img = ImageEnhance.Color(base_img).enhance(1.08)
        base_img = ImageEnhance.Brightness(base_img).enhance(0.88)

    # Apply stylish diagonal gradient tint overlay
    c1, c2 = PALETTES[district["region"]][idx % 3]
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw_o = ImageDraw.Draw(overlay)
    for y in range(h):
        t = y / float(h - 1)
        r = int(c1[0] * (1 - t) + c2[0] * t)
        g = int(c1[1] * (1 - t) + c2[1] * t)
        b = int(c1[2] * (1 - t) + c2[2] * t)
        alpha = int(75 + 150 * (t ** 1.15))
        draw_o.line([(0, y), (w, y)], fill=(r, g, b, alpha))

    # Subtle architectural circle accents unique to each district
    cx = int(w * (0.76 + ((digest % 17) - 8) * 0.015))
    cy = int(h * (0.22 + ((digest % 13) - 6) * 0.015))
    draw_o.ellipse((cx - 190, cy - 190, cx + 190, cy + 190), outline=(255, 255, 255, 36), width=3)
    draw_o.ellipse((cx - 130, cy - 130, cx + 130, cy + 130), outline=(16, 185, 129, 55), width=2)

    combined = Image.alpha_composite(base_img.convert("RGBA"), overlay)
    draw = ImageDraw.Draw(combined)

    # Top-left region pill
    font_pill = _load_font(22, bold=True)
    font_title = _load_font(62, bold=True)
    font_sub = _load_font(24, bold=False)

    region_label = district["region"].upper().replace(" TAMIL NADU", " TN")
    bbox = draw.textbbox((0, 0), region_label, font=font_pill)
    pw, ph = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.rounded_rectangle((46, 40, 46 + pw + 34, 40 + ph + 20), radius=24, fill=(13, 43, 82, 185), outline=(255, 255, 255, 110), width=2)
    draw.text((63, 48), region_label, font=font_pill, fill=(235, 250, 255, 255))

    # Bottom typography: subtle accent bar + district name + tagline
    draw.rounded_rectangle((48, h - 184, 126, h - 176), radius=4, fill=(52, 211, 153, 255))
    draw.text((48, h - 166), district["name"], font=font_title, fill=(255, 255, 255, 255))

    tagline = district["tagline"]
    if len(tagline) > 54:
        tagline = tagline[:51].rsplit(" ", 1)[0] + "..."
    draw.text((50, h - 88), tagline, font=font_sub, fill=(224, 242, 241, 245))

    # District badge number (top-right)
    num_text = f"{idx + 1:02d}/38"
    draw.text((w - 118, 46), num_text, font=font_pill, fill=(255, 255, 255, 210))

    final = combined.convert("RGB")
    final.save(out_path, format="JPEG", quality=86, optimize=True)
    return f"/static/images/districts/{slug}.jpg"


def main():
    print(f"Generating unique district banners for {len(TN_DISTRICTS)} Tamil Nadu districts...")
    for idx, dist in enumerate(TN_DISTRICTS):
        rel = _create_banner(dist, idx)
        if idx < 5 or idx == len(TN_DISTRICTS) - 1:
            print(f"  [{idx + 1:02d}] {dist['name']} -> {rel}")
    print("All 38 district banners generated successfully!")


if __name__ == "__main__":
    main()
