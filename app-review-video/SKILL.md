---
name: app-review-video
description: Turn a website, mobile app, desktop app, browser extension, game or CLI into a narrated review video (MP4) with captions, UI highlights and a score card. Use when the user supplies a URL, screenshots or a screen recording and wants an app/product review video, demo review, or "review this app as a video", in Short (9:16), Medium or Long (16:9) form.
---

# App Review Video

Pipeline: **Input → Capture → Analyze → Script → Voice → Compose → Export**

Runs locally with Python, Playwright (web capture), FFmpeg, and edge-tts (free neural voices).

---

## 0. Ground Rules

- Review only what was actually captured. Never invent features, prices, speeds or behavior. If something was not shown, leave it out or mark it "not tested".
- Blur emails, tokens, API keys, names, and any personal data in frames before rendering.
- Show the test date and app version (or URL) on screen at least once.
- Offer an optional "sponsored / affiliate" disclosure line. If the user says it is sponsored, include it.
- Use only footage, screenshots and music the user owns or that is royalty-free. Do not scrape paid or login-gated content the user has no rights to.
- Be fair: every review needs at least one pro and one con.

---

## 1. Ask First

Before starting, confirm (ask in one short message, skip what the user already said):

1. **What is being reviewed** (URL, app name, files provided).
2. **Length mode** (see section 2), or a custom duration in seconds.
3. **Language** (e.g. Thai or English) and **narrator style** (single host, or host + commentator).
4. **Audience** (beginners, developers, business owners).

---

## 2. Length Modes

| Mode | Length | Format | Structure |
|---|---|---|---|
| **Short** | 15-60 s | 9:16 (1080×1920) | Hook, 3 key points, verdict score |
| **Medium** | 2-4 min | 16:9 (1920×1080) | Intro, demo, pros/cons, pricing, verdict |
| **Long** | 8-15 min | 16:9 (1920×1080) | Chapters: first impression, setup, each feature, performance, design, comparison, verdict |

Custom duration: user gives seconds; pick 9:16 if ≤ 60 s, otherwise 16:9 unless they say otherwise.

**Word budget:** `words = duration_seconds × 2.3` at a relaxed pace (TTS rate −10% to −15%). Trim or expand the script to fit; never speed the voice up to cram text in.

---

## 3. Capture

Save everything under `work/<project>/captures/`.

| Target | How |
|---|---|
| **Web** | Playwright script visits key pages, saves full-page and viewport screenshots, optionally records video (`record_video_dir`). |
| **Mobile** | Use the user's screen recording or screenshots; or adb / emulator capture if they run it. |
| **Desktop** | Use the user's screen recording or screenshots. |
| **CLI / extension / game** | Recording or screenshots plus the user's notes. |

Notes:
- In this environment Claude cannot drive a live browser or the user's computer. For web, write the Playwright script and have the user run it locally, or work from files they upload.
- Name captures in tour order: `01_home.png`, `02_signup.png`, …
- Capture a minimum set: first screen, core feature (2-4 shots), settings/pricing, an error or edge case if present.

Minimal Playwright capture:

```python
from playwright.sync_api import sync_playwright
import sys

urls = sys.argv[1:]
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1440, "height": 900})
    for i, u in enumerate(urls, 1):
        pg.goto(u, wait_until="networkidle")
        pg.screenshot(path=f"captures/{i:02d}.png")
    b.close()
```

---

## 4. Analyze

Look at every frame (Read the images) and fill `analysis.json`:

```json
{
  "app": "Name", "version": "x.y", "tested_on": "YYYY-MM-DD",
  "frames": [
    {"file": "01_home.png", "shows": "landing page with pricing toggle",
     "notes": ["clear CTA", "no dark mode visible"], "highlight": [x, y, w, h]}
  ],
  "scores": {
    "first_impression": 0, "ease_of_use": 0, "features": 0,
    "speed_stability": 0, "design": 0, "price_value": 0
  },
  "pros": [], "cons": [], "best_for": "", "not_for": ""
}
```

### Review rubric (score 1-10 each; omit a category if it could not be assessed)

1. First impression
2. Ease of use
3. Features
4. Speed and stability
5. Design
6. Price and value
7. Who it's for (text, not scored)

Final score = average of scored categories, rounded to one decimal. Every score must be backed by something visible in a frame or stated by the user.

---

## 5. Script

Write `script.json` with one entry per shot:

```json
[
  {"shot": 1, "frame": "01_home.png", "motion": "zoom_in",
   "highlight": [120, 80, 600, 200],
   "text": "Narration for this shot.", "caption": "Short on-screen caption"}
]
```

By mode:
- **Short:** hook line in the first 2 seconds, exactly 3 points, then the score. No intro fluff.
- **Medium:** intro (10 s), demo, pros/cons, pricing, verdict.
- **Long:** chapter per section; emit `chapters.txt` with timestamps.

Keep sentences short and spoken-style. Total words must match the budget in section 2.

---

## 6. Voice (edge-tts)

```bash
pip install edge-tts
```

```python
import asyncio, edge_tts

async def tts(text, out, voice="en-US-AndrewNeural", rate="-10%"):
    await edge_tts.Communicate(text, voice, rate=rate).save(out)

asyncio.run(tts("Hello", "voices/shot_01.mp3"))
```

- Rate: **−10% to −15%** for natural, clear pacing.
- Suggested voices: English `en-US-AndrewNeural` (host), `en-US-AriaNeural` (commentator); Thai `th-TH-NiwatNeural` (male), `th-TH-PremwadeeNeural` (female). Check `edge-tts --list-voices` for current names.
- Two-voice mode: host narrates, commentator adds short reactions (max one line per shot).
- edge-tts needs network access to Microsoft's service. If it is blocked, tell the user and offer to output `script.json` plus an SRT so they can run TTS locally or record their own voice.
- Measure each clip with ffprobe and set shot duration = `max(2.5, voice_duration + 0.5)`.

---

## 7. Compose (FFmpeg)

Per shot:
- Scale/pad the frame to the target size (blurred ambient background instead of black bars).
- Camera motion with `zoompan` (`zoom_in`, `zoom_out`, `pan_*`, `static`).
- Highlight box (`drawbox`) over the UI area from `highlight`, fading in after ~0.5 s.
- Caption text bar (`drawtext` or burned-in SRT), safe margins for 9:16 (keep text out of the bottom 15%).

Whole video:
- Concatenate shots, mix voice track.
- Background music: royalty-free only, volume ~ −22 dB, **ducked** under voice:
  `sidechaincompress=threshold=0.05:ratio=8:attack=20:release=300`
- Final **score card** (3-5 s): app name, per-category scores, overall score, one-line verdict, test date and version.
- Optional intro/outro bumper from `style.json`.

---

## 8. Export

```bash
ffmpeg -i composed.mp4 -c:v libx264 -preset veryfast -crf 20 -pix_fmt yuv420p \
       -c:a aac -b:a 192k -movflags +faststart review.mp4
```

Verify with ffprobe:
- Resolution 1920×1080 (or 1080×1920), 30 fps.
- Audio AAC stereo, peaks below 0 dB, average around −15 to −25 dB.
- Duration within ±10% of the requested length.

**Smoke test first:** render only the first 10 seconds (`-t 10`) and check framing, caption legibility and audio before the full build.

---

## 9. Optional Extras (only if asked)

- **Comparison mode:** App A vs App B, shared rubric, side-by-side score card.
- **YouTube pack:** title options, description with chapters, hashtags, thumbnail text idea (`youtube_upload_details.md`).
- **Workflow doc:** `step.md` describing how the video was produced.
- **`style.json`:** narrator voice, brand colors, font, language, intro/outro.

```json
{"language": "en", "voice": "en-US-AndrewNeural", "rate": "-10%",
 "accent": "#4F46E5", "font": "Inter", "music": "music/loop.mp3"}
```

---

## 10. Failure Handling

| Problem | Action |
|---|---|
| No captures provided | Ask for screenshots/recording, or give the Playwright script to run |
| Frame contains personal data | Blur it, or ask for a clean capture |
| edge-tts blocked | Deliver script + SRT, suggest local TTS |
| Score can't be justified | Drop that category rather than guess |
| Narration too long for mode | Cut points, don't speed up the voice |

---

## 11. Deliverables

- `review.mp4`
- `script.json`, `analysis.json`, captions `.srt`
- `chapters.txt` (Long mode)
- Optional: `youtube_upload_details.md`, `step.md`
