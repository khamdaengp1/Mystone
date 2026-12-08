#!/usr/bin/env python3
"""Compile multiple manga/webtoon episodes (Ep 1 to Ep N) into a single master video.

Direct Single-Pass Render:
  Slices each episode's strips safely, compiles panels and storyboard data
  into ONE master storyboard.json, and renders directly into ONE final MP4 video.
  No intermediate per-episode video files are generated.

Usage:
  python compile_episodes.py EPISODE_DIR [EPISODE_DIR ...] -o WORKDIR [--out-video full_season.mp4]
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

SKILL_SCRIPTS = Path(__file__).resolve().parent


def natural_key(p):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", p.name)]


def main():
    ap = argparse.ArgumentParser(description="Directly compile Ep 1 to Ep N into one final video.")
    ap.add_argument("episodes", nargs="+", help="Folders containing episode raw images (e.g. ep01 ep02 ep03)")
    ap.add_argument("-o", "--workdir", required=True, help="Master workspace folder (e.g. work/season_1)")
    ap.add_argument("--out-video", default=None, help="Path for the single final output MP4")
    ap.add_argument("--width", type=int, default=1920, help="Video width (default: 1920)")
    ap.add_argument("--height", type=int, default=1080, help="Video height (default: 1080)")
    ap.add_argument("--fps", type=int, default=30, help="Frames per second (default: 30)")
    ap.add_argument("--bgm", default=None, help="Background music audio file")
    ap.add_argument("--bgm-gain", type=float, default=0.088, help="BGM gain volume (default: 0.088)")
    ap.add_argument("--sfx-dir", default=None, help="Directory with extra sound effects or voiceovers")
    ap.add_argument("--title-cards", action="store_true", help="Generate title card bumpers between episodes")
    ap.add_argument("--cpu", action="store_true", default=False, help="Force CPU software encoding (libx264)")
    ap.add_argument("--gpu", action="store_true", default=False, help="Enable GPU hardware encoding")
    ap.add_argument("--workers", type=int, default=4, help="Number of parallel encoding workers")
    ap.add_argument("--encoder", default=None, help="Force specific FFmpeg encoder (e.g. h264_nvenc, h264_qsv, h264_amf, libx264)")
    ap.add_argument("--thumbnail", action="store_true", default=True, help="Generate YouTube thumbnail after building video (default: True)")
    ap.add_argument("--no-thumbnail", dest="thumbnail", action="store_false", help="Skip thumbnail generation")
    ap.add_argument("--thumb-title", default=None, help="Title text on generated thumbnail")
    ap.add_argument("--thumb-badge", default="FULL RECAP", help="Badge text on thumbnail (default: 'FULL RECAP')")
    args = ap.parse_args()

    workdir = Path(args.workdir).resolve()
    workdir.mkdir(parents=True, exist_ok=True)
    master_panels_dir = workdir / "panels"
    master_panels_dir.mkdir(exist_ok=True)

    # Collect and sort episode directories
    ep_dirs = []
    for entry in args.episodes:
        p = Path(entry)
        if p.is_dir():
            ep_dirs.append(p)
    ep_dirs = sorted(ep_dirs, key=natural_key)

    if not ep_dirs:
        sys.exit("Error: No episode directories provided.")

    print(f"=== Compiling {len(ep_dirs)} episodes directly into single-pass video ===")

    all_panels_entries = []
    slice_script = SKILL_SCRIPTS / "slice_panels.py"

    for idx, ep_path in enumerate(ep_dirs, start=1):
        ep_name = ep_path.name
        temp_slice_dir = workdir / f"_temp_{ep_name}"
        temp_slice_dir.mkdir(exist_ok=True)

        print(f"[{idx}/{len(ep_dirs)}] Slicing episode: {ep_name}...")
        subprocess.run([
            sys.executable, str(slice_script),
            str(ep_path), "-o", str(temp_slice_dir)
        ], check=True)

        ep_board_path = temp_slice_dir / "storyboard.json"
        if not ep_board_path.is_file():
            print(f"Warning: No storyboard generated for {ep_name}, skipping.")
            shutil.rmtree(temp_slice_dir, ignore_errors=True)
            continue

        ep_board = json.loads(ep_board_path.read_text(encoding="utf-8"))

        for p_idx, p_entry in enumerate(ep_board.get("panels", []), start=1):
            src_file = temp_slice_dir / p_entry["file"]
            dest_filename = f"{ep_name}_{src_file.name}"
            dest_file = master_panels_dir / dest_filename
            shutil.move(src_file, dest_file)

            p_entry["file"] = f"panels/{dest_filename}"
            all_panels_entries.append(p_entry)

        # Clean up temporary slicing workspace
        shutil.rmtree(temp_slice_dir, ignore_errors=True)

    # Build Master storyboard.json
    master_board = {
        "size": [args.width, args.height],
        "fps": args.fps,
        "bgm": args.bgm,
        "bgm_gain": args.bgm_gain,
        "panels": all_panels_entries
    }

    master_board_path = workdir / "storyboard.json"
    master_board_path.write_text(json.dumps(master_board, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nMaster storyboard ready: {len(all_panels_entries)} total panels.")

    # Render directly to single output MP4
    out_video = Path(args.out_video) if args.out_video else workdir / "full_season.mp4"
    build_script = SKILL_SCRIPTS / "build_video.py"

    build_cmd = [sys.executable, str(build_script), str(workdir), "-o", str(out_video), "--workers", str(args.workers)]
    if args.sfx_dir:
        build_cmd.extend(["--sfx-dir", str(args.sfx_dir)])
    if args.cpu:
        build_cmd.append("--cpu")
    if args.gpu:
        build_cmd.append("--gpu")
    if args.encoder:
        build_cmd.extend(["--encoder", str(args.encoder)])
    if not args.thumbnail:
        build_cmd.append("--no-thumbnail")
    if args.thumb_title:
        build_cmd.extend(["--thumb-title", str(args.thumb_title)])
    if args.thumb_badge:
        build_cmd.extend(["--thumb-badge", str(args.thumb_badge)])

    print(f"Rendering directly to final single video: {out_video} (No intermediate video files)")
    subprocess.run(build_cmd, check=True)
    print(f"\n[SUCCESS] Single-pass compilation complete: {out_video}")


if __name__ == "__main__":
    main()
