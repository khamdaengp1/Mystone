#!/usr/bin/env python3
"""
Detect individual dialog chat bubbles in sliced manga/manhwa panels.
Splits multi-bubble panels into separate top-to-bottom chat boxes using
Windows Native OCR bounding-box clustering and OpenCV visual box classification.
"""
import argparse
import asyncio
import json
import re
import time
from pathlib import Path

import cv2
import numpy as np
import winsdk.windows.graphics.imaging as imaging
import winsdk.windows.media.ocr as ocr
import winsdk.windows.storage as storage

WATERMARK_PATTERNS = [
    r"can read the chapter", r"can aeao the chapter", r"can the chapter",
    r"thunderscans", r"thunder\s*scans", r"en-thunderscans", r"ugoonscans", r"ugoohscans",
    r"asura", r"flame\s*comics", r"discord", r"\.com", r"\.cow", r"\.cch",
    r"scanlation", r"read\s*at", r"translated\s*by", r"all\s*rights\s*reserved",
    r"next level studio", r"directed by", r"@nls_webtoon",
]


def clean_comic_ocr(text: str) -> str:
    t = text.strip()
    low = t.lower()
    for pat in WATERMARK_PATTERNS:
        if re.search(pat, low):
            t = re.sub(pat + r"[^\s]*", "", t, flags=re.IGNORECASE).strip()
    if not t:
        return ""
    reps = [
        (r"\bANP\b", "AND"), (r"\bDAP\b", "DAD"), (r"\bPAP\b", "DAD"),
        (r"\bFOZ\b", "FOR"), (r"\bOLPER\b", "OLDER"), (r"\bCOTTEN\b", "GOTTEN"),
        (r"\bMACCOT\b", "MAGGOT"), (r"\bAPMIN\b", "ADMIN"), (r"\bPOES\b", "DOES"),
        (r"\bPON'T\b", "DON'T"), (r"\bPIPN'T\b", "DIDN'T"), (r"\bWOULPN'T\b", "WOULDN'T"),
        (r"\bCOULP\b", "COULD"), (r"\bSHOULP\b", "SHOULD"), (r"\bCOOP\b", "GOOD"),
        (r"\bWORLP\b", "WORLD"), (r"\bSAIP\b", "SAID"), (r"\bTOLP\b", "TOLD"),
        (r"\bHOLP\b", "HOLD"), (r"\bFINP\b", "FIND"), (r"\bMINP\b", "MIND"),
        (r"\bKINP\b", "KIND"), (r"\bBASTARP\b", "BASTARD"), (r"\bPIRECTOR\b", "DIRECTOR"),
        (r"\bLEAPER\b", "LEADER"), (r"&", "g"),
    ]
    for pat, rep in reps:
        t = re.sub(pat, rep, t, flags=re.IGNORECASE)
    t = re.sub(r"\s+", " ", t).strip()
    if sum(1 for c in t if c.isalpha()) < 3:
        return ""
    return t


def classify_box_visual(img, bbox):
    """Inspect pixels around OCR bbox to distinguish system/narration boxes from speech bubbles."""
    if img is None:
        return "speech"
    h, w = img.shape[:2]
    x0, y0, x1, y1 = bbox
    pad = 15
    crop = img[max(0, y0 - pad):min(h, y1 + pad), max(0, x0 - pad):min(w, x1 + pad)]
    if crop.size == 0:
        return "speech"
    b, g, r = crop.mean(axis=(0, 1))
    if b > r + 25 and b > 80 and r < 120:
        return "system_box"
    if r < 60 and g < 60 and b < 60:
        return "dark_box"
    return "speech"


def cluster_lines_into_bubbles(ocr_lines):
    """Group OCR lines into distinct chat bubbles using spatial proximity."""
    items = []
    for line in ocr_lines:
        words = line.words
        if not words:
            continue
        x0 = min(w.bounding_rect.x for w in words)
        y0 = min(w.bounding_rect.y for w in words)
        x1 = max(w.bounding_rect.x + w.bounding_rect.width for w in words)
        y1 = max(w.bounding_rect.y + w.bounding_rect.height for w in words)
        items.append({"x0": int(x0), "y0": int(y0), "x1": int(x1), "y1": int(y1), "text": line.text})

    if not items:
        return []
    items.sort(key=lambda it: (it["y0"], it["x0"]))

    bubbles = []
    for it in items:
        lh = max(16, it["y1"] - it["y0"])
        placed = False
        for b in reversed(bubbles):
            v_gap = it["y0"] - b["y1"]
            h_overlap = min(it["x1"], b["x1"]) - max(it["x0"], b["x0"])
            if v_gap <= max(45, lh * 1.6) and h_overlap > -80:
                b["lines"].append(it["text"])
                b["x0"] = min(b["x0"], it["x0"])
                b["y0"] = min(b["y0"], it["y0"])
                b["x1"] = max(b["x1"], it["x1"])
                b["y1"] = max(b["y1"], it["y1"])
                placed = True
                break
        if not placed:
            bubbles.append({
                "x0": it["x0"], "y0": it["y0"], "x1": it["x1"], "y1": it["y1"],
                "lines": [it["text"]],
            })
    return bubbles


async def run_detection(panels_dir: Path, out_json: Path):
    engine = ocr.OcrEngine.try_create_from_user_profile_languages()
    panel_files = sorted(list(panels_dir.glob("*.png")) + list(panels_dir.glob("*.jpg")))
    print(f"Scanning {len(panel_files)} panels for individual chat bubbles...", flush=True)
    t0 = time.time()
    all_bubbles = []

    for p_idx, p_file in enumerate(panel_files, start=1):
        try:
            file = await storage.StorageFile.get_file_from_path_async(str(p_file.resolve()))
            stream = await file.open_async(storage.FileAccessMode.READ)
            decoder = await imaging.BitmapDecoder.create_async(stream)
            bitmap = await decoder.get_software_bitmap_async()
            result = await engine.recognize_async(bitmap)

            raw_bubbles = cluster_lines_into_bubbles(result.lines)
            if not raw_bubbles:
                continue

            img = cv2.imdecode(np.fromfile(str(p_file), dtype=np.uint8), cv2.IMREAD_COLOR)
            for b_idx, b in enumerate(raw_bubbles, start=1):
                cleaned = clean_comic_ocr(" ".join(b["lines"]))
                if not cleaned:
                    continue
                box_type = classify_box_visual(img, (b["x0"], b["y0"], b["x1"], b["y1"]))
                all_bubbles.append({
                    "panel_idx": p_idx,
                    "panel_file": p_file.name,
                    "bubble_idx": b_idx,
                    "bbox": [b["x0"], b["y0"], b["x1"], b["y1"]],
                    "box_type": box_type,
                    "text": cleaned,
                })
        except Exception:
            pass

        if p_idx % 400 == 0 or p_idx == len(panel_files):
            print(f"  Processed {p_idx}/{len(panel_files)} panels ({len(all_bubbles)} bubbles) in {time.time()-t0:.1f}s", flush=True)

    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(all_bubbles, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {len(all_bubbles)} chat bubbles to {out_json}", flush=True)


def main():
    ap = argparse.ArgumentParser(description="Detect individual dialog chat bubbles per panel.")
    ap.add_argument("panels_dir", help="Directory containing sliced panel images")
    ap.add_argument("-o", "--out", default="detected_bubbles.json", help="Output JSON path")
    args = ap.parse_args()
    asyncio.run(run_detection(Path(args.panels_dir), Path(args.out)))


if __name__ == "__main__":
    main()
