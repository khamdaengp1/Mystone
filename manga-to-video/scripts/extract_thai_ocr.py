#!/usr/bin/env python3
"""Thai Text OCR for Manga/Webtoon panels using iapp/OpenThai2.1-OCR-Text-20261118.

Extracts Thai dialogue from comic panels and outputs structured script.json
ready for generate_tts.py.

Usage:
  python extract_thai_ocr.py WORKDIR [-o script.json] [--min-conf 0.60] [--default-char hero]
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

MODEL_REPO_ID = "iapp/OpenThai2.1-OCR-Text-20261118"
DEFAULT_CACHE_DIR = Path.home() / ".cache" / "openthai_ocr"


def ensure_model(target_dir=DEFAULT_CACHE_DIR):
    """Ensure OpenThai2.1-OCR-Text model files are downloaded locally."""
    target_dir = Path(target_dir).resolve()
    engine_file = target_dir / "runtime" / "line_engine.py"
    rec_model = target_dir / "rec.onnx"
    det_model = target_dir / "det.onnx"

    if engine_file.is_file() and rec_model.is_file() and det_model.is_file():
        return target_dir

    print(f"Downloading OpenThai2.1 OCR model from Hugging Face ({MODEL_REPO_ID})...", flush=True)
    try:
        from huggingface_hub import snapshot_download
        download_path = snapshot_download(
            repo_id=MODEL_REPO_ID,
            local_dir=str(target_dir),
            local_dir_use_symlinks=False
        )
        print("Model downloaded successfully.", flush=True)
        return Path(download_path)
    except Exception as e:
        sys.exit(f"Failed to download {MODEL_REPO_ID} from Hugging Face: {e}")


def load_ocr_engine(model_dir=DEFAULT_CACHE_DIR, threads=2):
    model_path = ensure_model(model_dir)
    sys.path.insert(0, str(model_path))
    try:
        from runtime.line_engine import LineOCR
        return LineOCR(model_path, threads=threads)
    except Exception as e:
        sys.exit(f"Failed to initialize OpenThai LineOCR engine: {e}")


def natural_key(p):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", p.name)]


def extract_panel_dialogue(ocr, img_path, min_conf=0.60, default_char="hero"):
    """Extract Thai text lines from a panel image and return structured dialogue."""
    try:
        res = ocr.read(str(img_path))
    except Exception as e:
        print(f"Warning: OCR failed on {img_path.name}: {e}", flush=True)
        return []

    lines = res.get("lines", [])
    valid_lines = []

    for line in lines:
        text = line.get("text", "").strip()
        conf = float(line.get("confidence", 0.0))

        # Filter out low-confidence lines, empty strings, or single-character noise
        if not text or conf < min_conf:
            continue
        # Skip pure numeric watermark digits or copyright artifacts
        if text.isdigit() and len(text) < 4:
            continue

        valid_lines.append({
            "text": text,
            "char": default_char,
            "emotion": "normal",
            "confidence": round(conf, 3),
            "box": line.get("box", [])
        })

    return valid_lines


def main():
    ap = argparse.ArgumentParser(description="Extract Thai text from manga/webtoon panels using OpenThai2.1 OCR.")
    ap.add_argument("workdir", help="Project work directory containing panels/ and storyboard.json")
    ap.add_argument("-o", "--out", default=None, help="Output script.json path (default: WORKDIR/script.json)")
    ap.add_argument("--min-conf", type=float, default=0.60, help="Minimum confidence threshold (default: 0.60)")
    ap.add_argument("--default-char", default="hero", help="Default character archetype (default: hero)")
    ap.add_argument("--threads", type=int, default=2, help="Number of CPU threads for OCR inference (default: 2)")
    ap.add_argument("--model-dir", default=str(DEFAULT_CACHE_DIR), help="Custom model cache directory")
    args = ap.parse_args()

    wd = Path(args.workdir).resolve()
    board_path = wd / "storyboard.json"
    panels_dir = wd / "panels"

    # Identify panels to process
    panel_items = []
    if board_path.is_file():
        board = json.loads(board_path.read_text(encoding="utf-8"))
        for idx, p in enumerate(board.get("panels", []), start=1):
            file_path = wd / p.get("file", "")
            if file_path.is_file():
                panel_items.append((idx, file_path))
    elif panels_dir.is_dir():
        imgs = sorted(list(panels_dir.glob("*.png")) + list(panels_dir.glob("*.jpg")), key=natural_key)
        for idx, f in enumerate(imgs, start=1):
            panel_items.append((idx, f))
    else:
        sys.exit(f"Error: Could not find storyboard.json or panels/ in {wd}")

    if not panel_items:
        sys.exit(f"Error: No panel images found in {wd}")

    print(f"=== OpenThai 2.1 OCR: Processing {len(panel_items)} panels ===")
    ocr = load_ocr_engine(args.model_dir, threads=args.threads)

    script_output = {}
    total_lines = 0

    for idx, img_path in panel_items:
        lines = extract_panel_dialogue(ocr, img_path, min_conf=args.min_conf, default_char=args.default_char)
        if lines:
            # Clean output for script.json (strip internal confidence/box)
            clean_lines = [{"char": l["char"], "emotion": l["emotion"], "text": l["text"]} for l in lines]
            script_output[str(idx)] = clean_lines
            total_lines += len(clean_lines)

            preview = " | ".join(l["text"] for l in clean_lines)
            print(f"Panel {idx:03d} ({len(clean_lines)} lines): {preview}", flush=True)
        else:
            print(f"Panel {idx:03d}: [no dialogue detected]", flush=True)

    out_file = Path(args.out) if args.out else wd / "script.json"
    out_file.write_text(json.dumps(script_output, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\n[SUCCESS] Extracted {total_lines} dialogue lines across {len(script_output)} panels.")
    print(f"Saved to: {out_file}")
    print("Next step: Review character roles ('char') and emotions ('emotion'), then run generate_tts.py!")


if __name__ == "__main__":
    main()
