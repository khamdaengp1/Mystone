#!/usr/bin/env python3
"""Generate a high-CTR YouTube thumbnail (1280x720) for manga/manhwa recap videos.

Usage:
  python make_thumbnail.py WORKDIR [-o thumbnail.jpg] [--title "EPISODE 1-10"] [--badge "FULL RECAP"] [--panel path/to/panel.png]
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlparse, parse_qs

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

# YouTube standard thumbnail resolution
THUMB_W = 1280
THUMB_H = 720


def get_font(size=72):
    font_candidates = [
        r"C:\Windows\Fonts\impact.ttf",
        r"C:\Windows\Fonts\ariblk.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/System/Library/Fonts/Impact.ttf",
    ]
    for p in font_candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def pick_best_panel(panels_dir, board=None):
    """Pick the panel with the most visual contrast and detail, preferring climax scenes."""
    candidate_paths = []
    if board and "panels" in board:
        base = panels_dir.parent if panels_dir.name == "panels" else panels_dir
        for p in board["panels"]:
            f = base / p.get("file", "")
            if f.is_file():
                candidate_paths.append(f)
    if not candidate_paths:
        candidate_paths = sorted(list(panels_dir.glob("*.png")) + list(panels_dir.glob("*.jpg")))

    if not candidate_paths:
        return None

    # Score panels by color variance and contrast, slightly biasing toward middle/climax panels
    best_file, best_score = candidate_paths[0], -1.0
    total = len(candidate_paths)

    for idx, path in enumerate(candidate_paths):
        try:
            with Image.open(path) as im:
                # Skip tiny slivers
                if im.width < 200 or im.height < 200:
                    continue
                im_small = im.resize((150, 150)).convert("L")
                arr = np.asarray(im_small, dtype=np.float32)
                contrast = float(arr.std())

                # Climax weight: panels between 40% and 85% into the video often contain peaks
                pos_weight = 1.25 if (0.4 * total <= idx <= 0.85 * total) else 1.0
                score = contrast * pos_weight

                if score > best_score:
                    best_score = score
                    best_file = path
        except Exception:
            continue

    return best_file


def fetch_webtoon_poster(webtoon_url, out_dir):
    """Fetch the official full-resolution Webtoon cover poster from a series or episode URL."""
    try:
        import requests
    except ImportError:
        return None

    try:
        s = requests.Session()
        s.headers.update({"User-Agent": "Mozilla/5.0", "Referer": "https://www.webtoons.com/"})

        # If given an episode viewer URL with title_no, also check the series list page for Thumb_Poster
        target_url = webtoon_url
        parsed = urlparse(webtoon_url)
        qs = parse_qs(parsed.query)
        if "/viewer" in parsed.path and "title_no" in qs:
            series_path = parsed.path.rsplit("/", 2)[0] + "/list"
            target_url = f"{parsed.scheme}://{parsed.netloc}{series_path}?title_no={qs['title_no'][0]}"

        r = s.get(target_url, timeout=20)
        if not r.ok and target_url != webtoon_url:
            r = s.get(webtoon_url, timeout=20)
        r.raise_for_status()

        ogs = re.findall(r'property=["\']og:image["\']\s+content=["\']([^"\']+)["\']', r.text)
        if not ogs:
            return None

        img_url = ogs[0].split("?")[0]  # strip ?type=crop540_540 for full resolution
        resp = s.get(img_url, timeout=20)
        if resp.ok and len(resp.content) > 2000:
            poster_path = Path(out_dir) / "webtoon_poster_full.jpg"
            poster_path.write_bytes(resp.content)
            return poster_path
    except Exception as e:
        print(f"Warning: Could not fetch Webtoon cover poster: {e}")
    return None


def create_thumbnail(workdir, out_path=None, title=None, badge=None, panel_file=None, webtoon_url=None):
    wd = Path(workdir).resolve()
    board_path = wd / "storyboard.json"
    board = json.loads(board_path.read_text(encoding="utf-8")) if board_path.is_file() else None

    # 1. Resolve hero panel (prefer explicit --panel, then --webtoon-url / cached poster, then best panel)
    hero_panel = None
    if panel_file:
        p = Path(panel_file)
        if p.is_file():
            hero_panel = p
        elif (wd / panel_file).is_file():
            hero_panel = wd / panel_file
    if not hero_panel and webtoon_url:
        hero_panel = fetch_webtoon_poster(webtoon_url, wd)
    if not hero_panel and (wd / "webtoon_poster_full.jpg").is_file():
        hero_panel = wd / "webtoon_poster_full.jpg"
    if not hero_panel:
        panels_dir = wd / "panels" if (wd / "panels").is_dir() else wd
        hero_panel = pick_best_panel(panels_dir, board)

    if not hero_panel or not hero_panel.is_file():
        sys.exit(f"Error: No valid panel image found in {wd}")

    print(f"Hero panel selected: {hero_panel.name}")

    # 2. Open & enhance hero panel (punchy contrast and colors for YouTube)
    hero = Image.open(hero_panel).convert("RGB")
    hero = ImageEnhance.Color(hero).enhance(1.28)
    hero = ImageEnhance.Contrast(hero).enhance(1.18)
    hero = ImageEnhance.Sharpness(hero).enhance(1.35)

    # 3. Create Ambient Blurred Background Canvas (Zero black bars)
    bg = hero.copy()
    bg_ratio = max(THUMB_W / bg.width, THUMB_H / bg.height)
    bg = bg.resize((round(bg.width * bg_ratio), round(bg.height * bg_ratio)), Image.LANCZOS)
    crop_x = (bg.width - THUMB_W) // 2
    crop_y = (bg.height - THUMB_H) // 2
    bg = bg.crop((crop_x, crop_y, crop_x + THUMB_W, crop_y + THUMB_H))
    bg = bg.filter(ImageFilter.GaussianBlur(32))
    # Darken background slightly to make foreground pop
    bg = Image.eval(bg, lambda px: int(px * 0.42))

    # Add dark vignette border
    vignette = Image.new("RGBA", (THUMB_W, THUMB_H), (0, 0, 0, 0))
    v_draw = ImageDraw.Draw(vignette)
    for i in range(120):
        alpha = int(180 * (1.0 - (i / 120.0)))
        v_draw.rectangle([i, i, THUMB_W - i, THUMB_H - i], outline=(0, 0, 0, alpha))
    bg.paste(Image.alpha_composite(bg.convert("RGBA"), vignette).convert("RGB"), (0, 0))

    # 4. Compose Foreground Hero Art
    target_h = int(THUMB_H * 0.94)
    scale = target_h / hero.height
    target_w = round(hero.width * scale)

    # If hero is wider than 65% of thumbnail, fit inside nicely
    if target_w > int(THUMB_W * 0.65):
        target_w = int(THUMB_W * 0.65)
        scale = target_w / hero.width
        target_h = round(hero.height * scale)

    hero_resized = hero.resize((target_w, target_h), Image.LANCZOS)

    # Position hero on the right or center
    hero_x = THUMB_W - target_w - 35 if title else (THUMB_W - target_w) // 2
    hero_y = (THUMB_H - target_h) // 2

    # Add subtle white/glow frame behind hero
    frame_pad = 6
    glow_box = Image.new("RGBA", (target_w + frame_pad * 2, target_h + frame_pad * 2), (255, 255, 255, 200))
    bg.paste(glow_box, (hero_x - frame_pad, hero_y - frame_pad))
    bg.paste(hero_resized, (hero_x, hero_y))

    # 5. Draw Badges and Text (Punchy YouTube Style)
    draw = ImageDraw.Draw(bg)

    # Episode Badge (e.g. "FULL RECAP" / "EP 1-10")
    if badge:
        badge_font = get_font(32)
        badge_text = badge.upper()
        bbox = draw.textbbox((0, 0), badge_text, font=badge_font)
        bw, bh = bbox[2] - bbox[0], bbox[3] - bbox[1]
        bx, by = 60, 55
        pad_x, pad_y = 16, 8
        draw.rectangle([bx - pad_x, by - pad_y, bx + bw + pad_x, by + bh + pad_y], fill=(220, 20, 60))  # Crimson Red
        draw.text((bx, by - 2), badge_text, fill=(255, 255, 255), font=badge_font)

    # Catchy Title / Hook Text
    if title:
        title_font = get_font(68)
        lines = [line.strip().upper() for line in title.split(r"\n") if line.strip()]
        ty = 135 if badge else 80

        for line in lines:
            bbox = draw.textbbox((0, 0), line, font=title_font)
            lw, lh = bbox[2] - bbox[0], bbox[3] - bbox[1]
            tx = 60

            # Thick black outline for high readability on phones
            stroke_w = 6
            for ox in range(-stroke_w, stroke_w + 1):
                for oy in range(-stroke_w, stroke_w + 1):
                    if ox != 0 or oy != 0:
                        draw.text((tx + ox, ty + oy), line, fill=(0, 0, 0), font=title_font)

            # Drop shadow
            draw.text((tx + 4, ty + 6), line, fill=(0, 0, 0), font=title_font)

            # Bright yellow or crisp white fill
            fill_color = (255, 230, 0)  # Bright YouTube Yellow
            draw.text((tx, ty), line, fill=fill_color, font=title_font)

            ty += lh + 26

    # 6. Save final thumbnail (1280x720, < 2MB for YouTube)
    out = Path(out_path) if out_path else wd / "thumbnail.jpg"
    bg.save(out, "JPEG", quality=92, optimize=True)
    print(f"[SUCCESS] YouTube thumbnail generated: {out} ({THUMB_W}x{THUMB_H})")
    return out


def main():
    ap = argparse.ArgumentParser(description="Generate YouTube thumbnail from manga/webtoon panels.")
    ap.add_argument("workdir", help="Project work directory containing panels or storyboard.json")
    ap.add_argument("-o", "--out", default=None, help="Output thumbnail path (default: WORKDIR/thumbnail.jpg)")
    ap.add_argument("--title", default=None, help="Text overlay for thumbnail (use \\n for line breaks)")
    ap.add_argument("--badge", default=None, help="Top badge text (e.g. 'EP 1-10' or 'FULL RECAP')")
    ap.add_argument("--panel", default=None, help="Specific panel image file to feature as hero art")
    ap.add_argument("--webtoon-url", default=None, help="Webtoon series/episode URL to fetch the official cover poster")
    args = ap.parse_args()

    create_thumbnail(
        args.workdir,
        out_path=args.out,
        title=args.title,
        badge=args.badge,
        panel_file=args.panel,
        webtoon_url=args.webtoon_url
    )


if __name__ == "__main__":
    main()
