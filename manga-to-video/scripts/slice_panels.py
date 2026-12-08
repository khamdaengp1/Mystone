#!/usr/bin/env python3
"""Stitch webtoon/manga strip images and cut them into panels at blank gutters.

Usage:
  slice_panels.py INPUT [INPUT ...] -o WORKDIR [--min-gap 24] [--std 6] [--min-panel 140]

INPUT can be image files or folders (natural-sorted). Writes:
  WORKDIR/panels/panel_001.png ...
  WORKDIR/storyboard.json   (edit this: durations, motion, sfx)
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None

EXT = {".png", ".jpg", ".jpeg", ".webp"}
MOTIONS = ["zoom_in", "pan_down", "zoom_out", "pan_up", "zoom_in", "pan_right", "zoom_out", "pan_left"]


def natural_key(p):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", p.name)]


def collect(inputs):
    files = []
    for p in map(Path, inputs):
        if p.is_dir():
            files += sorted((q for q in p.iterdir() if q.suffix.lower() in EXT), key=natural_key)
        elif p.suffix.lower() in EXT:
            files.append(p)
    if not files:
        sys.exit("No images found in the given inputs.")
    return files


def stitch(files):
    imgs, width = [], None
    for f in files:
        im = Image.open(f).convert("RGB")
        width = width or im.width
        if im.width != width:
            im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
        imgs.append(im)
    canvas = Image.new("RGB", (width, sum(i.height for i in imgs)), "white")
    y = 0
    for im in imgs:
        canvas.paste(im, (0, y))
        y += im.height
    return canvas


def find_panels(img, std_thr, min_gap, min_panel):
    gray_img = img.convert("L")
    H, W = gray_img.height, gray_img.width
    chunk_size = 8000
    means, stds = [], []
    for y0 in range(0, H, chunk_size):
        y1 = min(H, y0 + chunk_size)
        crop_chunk = gray_img.crop((0, y0, W, y1))
        arr = np.asarray(crop_chunk, dtype=np.float32)
        means.append(arr.mean(axis=1))
        stds.append(arr.std(axis=1))
    mean = np.concatenate(means)
    std = np.concatenate(stds)
    blank = (std < std_thr) & ((mean > 235) | (mean < 20))
    spans, start, i, n = [], None, 0, len(blank)
    # content spans = runs of non-blank rows separated by blank runs >= min_gap
    while i < n:
        if not blank[i]:
            if start is None:
                start = i
            j = i
            while j < n and not blank[j]:
                j += 1
            # look ahead: blank run length
            k = j
            while k < n and blank[k]:
                k += 1
            if k - j >= min_gap or k >= n:
                spans.append([start, j])
                start = None
            i = k
        else:
            i += 1
    if start is not None:
        spans.append([start, n])
    merged = []
    for s, e in spans:
        if merged and (e - s) < min_panel:
            merged[-1][1] = e  # too small: glue to previous panel
        else:
            merged.append([s, e])
    if len(merged) > 1 and (merged[0][1] - merged[0][0]) < min_panel:
        merged[1][0] = merged[0][0]
        merged.pop(0)
    return merged


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--min-gap", type=int, default=24, help="min blank rows that count as a gutter")
    ap.add_argument("--std", type=float, default=6.0, help="row std-dev below this = blank")
    ap.add_argument("--min-panel", type=int, default=140, help="panels shorter than this are merged")
    ap.add_argument("--pad", type=int, default=6, help="blank rows kept around each panel")
    a = ap.parse_args()

    out = Path(a.out)
    (out / "panels").mkdir(parents=True, exist_ok=True)
    strip = stitch(collect(a.inputs))
    spans = find_panels(strip, a.std, a.min_gap, a.min_panel)
    if not spans:  # nothing detected: treat the whole strip as one panel
        spans = [[0, strip.height]]

    board = {"size": [1080, 1920], "fps": 30, "bgm": None, "bgm_gain": 0.088, "panels": []}
    for idx, (s, e) in enumerate(spans, 1):
        s, e = max(0, s - a.pad), min(strip.height, e + a.pad)
        name = f"panel_{idx:03d}.png"
        strip.crop((0, s, strip.width, e)).save(out / "panels" / name)
        board["panels"].append({
            "file": f"panels/{name}",
            "note": "",                      # fill in: what happens in this panel
            "motion": MOTIONS[(idx - 1) % len(MOTIONS)],
            "sfx": [],                       # e.g. [{"name": "boom", "at": 0.0, "gain": 0.8}]
        })
    (out / "storyboard.json").write_text(json.dumps(board, indent=2))
    print(f"{len(spans)} panels -> {out/'panels'}  |  storyboard: {out/'storyboard.json'}")


if __name__ == "__main__":
    main()
