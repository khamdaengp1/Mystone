#!/usr/bin/env python3
"""Render storyboard.json into an MP4 with Ken-Burns motion and mixed sound effects.

  build_video.py WORKDIR [-o out.mp4] [--sfx-dir my_sounds/]

storyboard.json:
{
  "size": [1080, 1920], "fps": 30,
  "bgm": null | "path/to/music.mp3", "bgm_gain": 0.10,
  "panels": [
    {"file": "panels/panel_001.png", "duration": 3.0,      # duration optional (auto)
     "motion": "zoom_in|zoom_out|pan_down|pan_up|pan_left|pan_right|shake|static|scroll",
     "sfx": [{"name": "whoosh", "at": 0.0, "gain": 0.8}]}  # name = built-in or file in --sfx-dir
  ]
}
Tall panels (taller than the canvas when fitted to width) auto-switch to "scroll".
"""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

Image.MAX_IMAGE_PIXELS = None

sys.path.insert(0, str(Path(__file__).parent))
import sfx_lib  # noqa: E402

import os
import shutil

if not shutil.which("ffmpeg"):
    # Refresh PATH from Windows environment
    try:
        import winreg
        paths = []
        for hive, subkey in [(winreg.HKEY_CURRENT_USER, r"Environment"),
                             (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment")]:
            with winreg.OpenKey(hive, subkey) as key:
                val, _ = winreg.QueryValueEx(key, "Path")
                paths.append(val)
        os.environ["PATH"] = ";".join(paths) + ";" + os.environ.get("PATH", "")
    except Exception:
        pass
    if not shutil.which("ffmpeg"):
        local_app_data = os.environ.get("LOCALAPPDATA", "")
        if local_app_data:
            for p in Path(local_app_data).glob("Microsoft/WinGet/Packages/**/bin"):
                if (p / "ffmpeg.exe").is_file():
                    os.environ["PATH"] = str(p) + os.pathsep + os.environ.get("PATH", "")
                    break

FADE = 0.12

_DETECTED_ENCODER = None


def get_video_encoder(fps, force_cpu=False, explicit_encoder=None, use_gpu=False):
    """Return pristine Direct Master CRF 14 CPU encoder by default, or hardware GPU encoder if explicitly requested."""
    global _DETECTED_ENCODER
    if _DETECTED_ENCODER is not None and not explicit_encoder:
        label, flags = _DETECTED_ENCODER
        return [*flags, "-r", str(fps)]

    if explicit_encoder:
        if explicit_encoder == "libx264":
            return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", "-g", "60", "-keyint_min", "60", "-sc_threshold", "0", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-r", str(fps)]
        return ["-c:v", explicit_encoder, "-pix_fmt", "yuv420p", "-r", str(fps)]

    if use_gpu:
        # GPU candidates tested in order of performance and availability
        candidates = [
            ("NVIDIA NVENC (GPU)", ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "16", "-pix_fmt", "yuv420p", "-g", "60"]),
            ("Intel QuickSync QSV (GPU)", ["-c:v", "h264_qsv", "-global_quality", "16", "-pix_fmt", "nv12"]),
            ("AMD AMF (GPU)", ["-c:v", "h264_amf", "-quality", "speed", "-rc", "cqp", "-qp_i", "16", "-qp_p", "16", "-pix_fmt", "yuv420p"]),
            ("Apple VideoToolbox (GPU)", ["-c:v", "h264_videotoolbox", "-q:v", "75", "-pix_fmt", "yuv420p"]),
            ("Windows MediaFoundation (GPU)", ["-c:v", "h264_mf", "-quality", "quality", "-pix_fmt", "yuv420p"]),
        ]
        for label, flags in candidates:
            try:
                cmd = ["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=black:s=64x64:d=0.04",
                       *flags, "-f", "null", "-"]
                res = subprocess.run(cmd, capture_output=True, text=True)
                if res.returncode == 0:
                    print(f"[GPU Acceleration] Active encoder: {label}", flush=True)
                    _DETECTED_ENCODER = (label, flags)
                    return [*flags, "-r", str(fps)]
            except Exception:
                pass

    # Default: Direct Master CRF 14 CPU encoder (pristine uncompressed quality, zero noise)
    master_flags = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", "-g", "60", "-keyint_min", "60", "-sc_threshold", "0", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
    _DETECTED_ENCODER = ("libx264 (Direct Master CRF 14)", master_flags)
    return [*master_flags, "-r", str(fps)]


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        # Automatic fallback to CPU libx264 if hardware encoder runs out of VRAM/memory
        for hw in ["h264_qsv", "h264_nvenc", "h264_amf", "h264_mf", "h264_videotoolbox"]:
            if hw in cmd:
                fb_cmd = []
                i = 0
                while i < len(cmd):
                    if cmd[i] == "-c:v" and i + 1 < len(cmd) and cmd[i+1] == hw:
                        fb_cmd.extend(["-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-crf", "19", "-g", "60", "-keyint_min", "60", "-sc_threshold", "0"])
                        i += 2
                    elif cmd[i] in ["-global_quality", "-cq", "-qp_i", "-qp_p", "-quality"]:
                        i += 2
                    elif cmd[i] == "-pix_fmt" and i + 1 < len(cmd) and cmd[i+1] == "nv12":
                        fb_cmd.extend(["-pix_fmt", "yuv420p"])
                        i += 2
                    else:
                        fb_cmd.append(cmd[i])
                        i += 1
                r_fb = subprocess.run(fb_cmd, capture_output=True, text=True)
                if r_fb.returncode == 0:
                    return
                break
        sys.exit(f"ffmpeg failed:\n{' '.join(map(str, cmd))}\n{r.stderr[-1500:]}")


def ffmpeg(*args):
    run(["ffmpeg", "-y", "-loglevel", "error", *map(str, args)])


def compose_still(path, W, H, scale=1.2):
    """Panel fitted inside the canvas over a blurred, darkened copy of itself."""
    im = Image.open(path).convert("RGB")
    CW, CH = int(W * scale), int(H * scale)
    bg = im.copy()
    k = max(CW / bg.width, CH / bg.height)
    bg = bg.resize((round(bg.width * k), round(bg.height * k)), Image.LANCZOS)
    l, t = (bg.width - CW) // 2, (bg.height - CH) // 2
    bg = bg.crop((l, t, l + CW, t + CH)).filter(ImageFilter.GaussianBlur(int(24 * scale)))
    bg = Image.eval(bg, lambda v: int(v * 0.45))
    k = min(CW / im.width, CH / im.height, 2.0 * scale)
    fg = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    bg.paste(fg, ((CW - fg.width) // 2, (CH - fg.height) // 2))
    return bg


def motion_expr(motion, N):
    cx, cy = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    p = f"on/{N}"
    ease = f"(3*pow({p},2)-2*pow({p},3))"
    return {
        "zoom_in":   (f"1+0.14*{ease}", cx, cy),
        "zoom_out":  (f"1.14-0.14*{ease}", cx, cy),
        "pan_down":  ("1.12", cx, f"(ih-ih/zoom)*{ease}"),
        "pan_up":    ("1.12", cx, f"(ih-ih/zoom)*(1-{ease})"),
        "pan_right": ("1.12", f"(iw-iw/zoom)*{ease}", cy),
        "pan_left":  ("1.12", f"(iw-iw/zoom)*(1-{ease})", cy),
        "shake":     ("1.07", f"{cx}+14*sin(on*1.9)*(1-{p})", f"{cy}+14*cos(on*2.3)*(1-{p})"),
        "static":    ("1", cx, cy),
    }[motion]


def render_clip(panel, W, H, fps, tmp, idx, enc=None):
    src = panel["file"]
    w, h = Image.open(src).size
    is_landscape = W > H
    if is_landscape:
        fitted_h = h * (W * 0.52) / w
        motion = panel.get("motion", "zoom_in")
        if (h / w) > 2.0 and motion not in ("scroll",):
            motion = "scroll"
    else:
        fitted_h = h * W / w
        motion = panel.get("motion", "zoom_in")
        if fitted_h > H * 1.08 and motion not in ("scroll",):
            motion = "scroll"
    D = panel.get("duration")
    if D is None:
        D = 2.8 if motion != "scroll" else min(12.0, 3.0 + (fitted_h - H) / H * 3.0)
    N = max(2, round(D * fps))
    out = tmp / f"clip_{idx:05d}_{D:.1f}s.mp4"
    if out.is_file() and out.stat().st_size > 0:
        return out, D, motion
    fade = f"fade=t=in:st=0:d={FADE},fade=t=out:st={max(0, D - FADE):.3f}:d={FADE}"
    if enc is None:
        enc = get_video_encoder(fps)

    if motion == "scroll":
        im = Image.open(src).convert("RGB")
        if is_landscape:
            max_strip_h = round(H * 3.2)
            raw_fg_h = round(round(W * 0.52) * h / w)
            if raw_fg_h > max_strip_h:
                fg_h = max_strip_h
                fg_w = max(10, round(fg_h * w / h))
            else:
                fg_w = round(W * 0.52)
                fg_h = max(H + 10, raw_fg_h)
            bg = im.copy()
            k = max(W / bg.width, fg_h / bg.height)
            bg = bg.resize((round(bg.width * k), round(bg.height * k)), Image.LANCZOS)
            bg = bg.crop((0, 0, W, fg_h)).filter(ImageFilter.GaussianBlur(35))
            bg = Image.eval(bg, lambda v: int(v * 0.45))
            fg = im.resize((fg_w, fg_h), Image.LANCZOS)
            bg.paste(fg, ((W - fg_w) // 2, 0))
            strip = bg
        else:
            strip_h = min(round(H * 3.2), max(H, round(fitted_h)))
            strip = im.resize((W, strip_h), Image.LANCZOS)
        sp = tmp / f"strip_{idx:05d}.png"
        strip.save(sp)
        y = f"(ih-{H})*(t/{D:.3f})*(t/{D:.3f})*(3-2*t/{D:.3f})"
        vf = f"crop={W}:{H}:0:{y},{fade}"
        ffmpeg("-loop", 1, "-framerate", fps, "-i", sp, "-vf", vf, "-t", f"{D:.3f}", *enc, out)
    else:
        sp = tmp / f"still_{idx:05d}.png"
        compose_still(src, W, H).save(sp)
        z, x, y = motion_expr(motion, N)
        vf = f"zoompan=z='{z}':x='{x}':y='{y}':d={N}:s={W}x{H}:fps={fps},{fade}"
        ffmpeg("-i", sp, "-vf", vf, "-frames:v", N, *enc, out)
    return out, D, motion


def load_sound(name, sfx_dir, wd=None):
    if name in ("whoosh", "rumble"):
        return np.zeros(1, dtype=np.float32)
    cands = [Path(name)]
    if wd:
        cands.append(Path(wd) / name)
    if sfx_dir:
        cands += [Path(sfx_dir) / name, Path(sfx_dir) / f"{name}.wav", Path(sfx_dir) / f"{name}.mp3"]
    for c in cands:
        if c.is_file():
            r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(c), "-f", "f32le",
                                "-ac", "1", "-ar", str(sfx_lib.SR), "-"], capture_output=True)
            return np.frombuffer(r.stdout, dtype=np.float32)
    if name in sfx_lib.LIBRARY:
        return sfx_lib.render(name)
    print(f"Warning: sound '{name}' not found, skipping.", flush=True)
    return np.zeros(1, dtype=np.float32)


SKILL_BGM_DIR = Path(__file__).resolve().parent.parent / "bgm"


def resolve_bgm_file(bgm, wd=None):
    """Find BGM audio file, looking in absolute paths, workdir, or the skill bgm library."""
    if not bgm:
        return None
    p = Path(bgm)
    if p.is_file():
        return p
    if wd and (Path(wd) / bgm).is_file():
        return Path(wd) / bgm
    if SKILL_BGM_DIR.is_dir():
        clean = str(bgm).replace("builtin:", "").replace("bgm:", "")
        candidates = [
            SKILL_BGM_DIR / clean,
            SKILL_BGM_DIR / f"{clean}.mp3",
            SKILL_BGM_DIR / f"bgm_{clean}.mp3",
            SKILL_BGM_DIR / f"bgm_{clean.replace('bgm_', '')}.mp3",
        ]
        for c in candidates:
            if c.is_file():
                return c
    return None


def mix_audio(events, total, bgm, bgm_gain, sfx_dir, path, wd=None):
    SR = sfx_lib.SR
    track = np.zeros(int(SR * (total + 1.5)), dtype=np.float32)
    if bgm:
        bgm_key = str(bgm).replace("builtin:", "")
        if bgm_key in sfx_lib.MUSIC_LIBRARY:
            m = sfx_lib.render_music(bgm_key, total + 1.5) * bgm_gain
            n = min(SR, len(m) // 2)
            m[:n] *= np.linspace(0, 1, n)
            m[-n:] *= np.linspace(1, 0, n)
            track[:min(len(track), len(m))] += m[:min(len(track), len(m))]
        else:
            bgm_path = resolve_bgm_file(bgm, wd) or (Path(wd) / bgm if wd and (Path(wd) / bgm).is_file() else bgm)
            r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(bgm_path), "-f", "f32le", "-ac", "1",
                                "-ar", str(SR), "-"], capture_output=True)
            m = np.frombuffer(r.stdout, dtype=np.float32)
            if len(m):
                m_gain = m * bgm_gain
                bgm_len = len(m_gain)
                for offset in range(0, len(track), bgm_len):
                    chunk_len = min(bgm_len, len(track) - offset)
                    track[offset:offset + chunk_len] += m_gain[:chunk_len]
                del m_gain
                del m
                n = min(SR, len(track) // 2)
                track[:n] *= np.linspace(0, 1, n)
                track[-n:] *= np.linspace(1, 0, n)
    for t0, name, gain in events:
        s = load_sound(name, sfx_dir, wd) * gain
        i = int(t0 * SR)
        j = min(len(track), i + len(s))
        track[i:j] += s[:j - i]
    peak = float(np.max(np.abs(track)))
    if peak > 0.95:
        track *= 0.95 / peak
    sfx_lib.write_wav(path, track)



def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("workdir")
    ap.add_argument("-o", "--out", default=None)
    ap.add_argument("--sfx-dir", default=None, help="folder with your own .wav/.mp3 effects")
    ap.add_argument("--workers", type=int, default=3, help="number of parallel encoding workers")
    ap.add_argument("--cpu", action="store_true", default=False, help="force CPU software encoding (libx264)")
    ap.add_argument("--gpu", action="store_true", default=False, help="enable GPU hardware encoding (default is Direct Master CPU libx264 CRF 14)")
    ap.add_argument("--encoder", default=None, help="force specific FFmpeg encoder (e.g. h264_nvenc, h264_qsv, h264_amf, libx264)")
    ap.add_argument("--thumbnail", action="store_true", default=True, help="generate YouTube thumbnail after building video (default: True)")
    ap.add_argument("--no-thumbnail", dest="thumbnail", action="store_false", help="skip thumbnail generation")
    ap.add_argument("--thumb-title", default=None, help="title text on generated thumbnail")
    ap.add_argument("--thumb-badge", default=None, help="badge text on thumbnail (e.g. 'EP 1', 'FULL RECAP')")
    a = ap.parse_args()

    wd = Path(a.workdir).resolve()
    board = json.loads((wd / "storyboard.json").read_text())
    W, H = board.get("size", [1080, 1920])
    fps = int(board.get("fps", 30))
    out = Path(a.out) if a.out else wd / "episode.mp4"

    enc = get_video_encoder(fps, force_cpu=a.cpu, explicit_encoder=a.encoder, use_gpu=a.gpu)

    clips_dir = wd / f".clips_{W}x{H}"
    clips_dir.mkdir(parents=True, exist_ok=True)

    tmp = wd / f".tmp_{W}x{H}"
    tmp.mkdir(parents=True, exist_ok=True)
    try:
        clips, events, t = [], [], 0.0

        from concurrent.futures import ThreadPoolExecutor

        def do_panel(item):
            idx, p_data = item
            p_dict = dict(p_data)
            p_dict["file"] = str((wd / p_dict["file"]).resolve())
            c_path, dur, mot = render_clip(p_dict, W, H, fps, clips_dir, idx, enc=enc)
            print(f"panel {idx:05d}: {dur:.1f}s {mot}", flush=True)
            return idx, c_path, dur, mot, p_dict.get("sfx", [])

        panel_items = list(enumerate(board["panels"], 1))
        with ThreadPoolExecutor(max_workers=a.workers) as pool:
            results = list(pool.map(do_panel, panel_items))

        results.sort(key=lambda x: x[0])
        for idx, clip, D, motion, sfx_list in results:
            clips.append(clip)
            for e in sfx_list:
                events.append((t + float(e.get("at", 0.0)), e["name"], float(e.get("gain", 0.8))))
            t += D

        lst = tmp / "list.txt"
        lst.write_text("".join(f"file '{c.as_posix()}'\n" for c in clips), encoding="utf-8")
        silent = tmp / "silent.mp4"
        ffmpeg("-f", "concat", "-safe", 0, "-i", lst, "-c", "copy", silent)

        wav = tmp / "mix.wav"
        mix_audio(events, t, board.get("bgm"), float(board.get("bgm_gain", 0.088)), a.sfx_dir, wav, wd)
        ffmpeg("-i", silent, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
               "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-t", f"{t:.3f}", "-movflags", "+faststart", out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"done: {out}  ({t:.1f}s, {len(events)} sound effects)")

    if a.thumbnail:
        try:
            import make_thumbnail
            thumb_out = out.parent / f"{out.stem}_thumbnail.jpg"
            make_thumbnail.create_thumbnail(wd, out_path=thumb_out, title=a.thumb_title, badge=a.thumb_badge)
        except Exception as e:
            print(f"Thumbnail notice: could not generate thumbnail automatically ({e})", flush=True)


if __name__ == "__main__":
    main()
