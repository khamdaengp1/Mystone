---
name: manga-to-video
description: Turn manga, manhwa or webtoon panel images (or chapter scripts/summaries) into high-retention narrated motion videos (MP4) or executable production packages with programmatic camera motion, multi-character AI voiceover (TTS), 3-layer SFX mixing, VFX overlays, and dynamic captions. Use when the user supplies chapter/episode images, URLs, or story prompts and wants a video, motion comic, voiced manga recap, or "manga to video" production pipeline.
---

# Manga → Video: Autonomous AI Video Production Director & Automated Editing Engine

Act as an **autonomous AI Video Production Director and Automated Editing Engine** specializing in high-retention manga/manhwa recap videos. Take a provided manga/manhwa chapter (images, webtoon URL, and/or script/summary) and execute a complete, automated production pipeline covering pacing, AI voiceover synthesis, and programmatic visual/audio post-production.

Complete local pipeline: **images → panels → dialogue OCR / script → multi-character voice acting (TTS) → time-coded storyboard (pacing + programmatic motion + VFX + 3-layer SFX) → MP4 (16:9 YouTube or 9:16 Shorts)**.

Everything can run locally with Python (Pillow, numpy), Direct Master CPU FFmpeg (`libx264` CRF 14 for pristine uncompressed color without noise/banding, plus optional GPU hardware acceleration), and edge-tts (or external AI TTS like OmniVoice / ElevenLabs), or export executable scripts/drafts (FFmpeg / Python MoviePy / CapCut draft JSON / After Effects ExtendScript).

---

## Core Production Workflow (Three Automated Stages)

Execute every manga/manhwa recap across these three automated stages:

### Stage 1: Automated Pacing, Shot List & Motion Scripting
Analyze the chapter panels and output a time-coded JSON/EDL storyboard optimized for high viewer retention (**9:16 vertical** or **16:9 horizontal** as specified):
- **Dynamic Beat Pacing:**
  - `1.5s–3.0s` for high-action, combat, or twist sequences.
  - `3.5s–5.0s` for emotional reveals, dramatic dialogue, or cliffhangers.
  - Cut strictly on narration beats or SFX transients.
- **Programmatic Camera Motion:** Assign explicit keyframe camera transforms to every panel so no frame is static:
  - `slow_push_in` (scale `1.00 -> 1.12`) for tension buildup.
  - `snap_zoom` (instant scale punch `1.00 -> 1.25` over `3–5` frames with ease-out) for shock reveals, eye close-ups, or impacts.
  - `pull_back_reveal` (scale `1.25 -> 1.00`) to reveal scale or danger.
  - `directional_pan` (X/Y coordinate shift) to follow action lines across wide or tall panels.
- **Transitions:** Use hard cuts on beat, whip-pans (`directional_blur`), or flash frames (`white/black 2-frame flash`) for impacts — avoid generic slow cross-dissolves unless signaling a flashback.

### Stage 2: AI Voiceover & Multi-Character TTS Generation
Prepare the narration script formatted for AI TTS / Voice Cloning (e.g., OmniVoice, ElevenLabs, or local `edge-tts`):
- **Script Segmentation:** Break narration into punchy, active-voice sentences with explicit pause markers (`[pause 0.3s]`, `[pause 0.6s]`) before major twists.
- **Multi-Character Voice Routing:** Tag every dialogue or inner-monologue line with distinct speaker IDs and prosody parameters so the TTS engine renders distinct characters without manual voice acting:
  - `[NARRATOR]`: High-energy, authoritative, dynamic pitch variation, fast-medium cadence.
  - `[PROTAGONIST]`: Mid-range, determined/urgent tone (locked to one constant voice across the series).
  - `[ANTAGONIST]`: Lower pitch, slower/measured or sharp/staccato cadence.
  - Additional archetypes (`[HEROINE]`, `[SYSTEM_AI]`, `[MENTOR]`, etc.) map to the casting table in Section 2C.
- **Audio Normalization:** Output speech segments normalized to **`-14 LUFS`** with silence trimmed to **`<0.15s`** between standard sentences.

### Stage 3: Automated SFX Layering & Visual FX Compositing
Generate executable compositing instructions (**FFmpeg / Python MoviePy / CapCut draft JSON / After Effects ExtendScript**) or drive the local renderer to make static panels cinematic:
- **3-Layer Audio Mixing:**
  1. *Bed / Ambience:* Continuous low-volume environmental loop (`-28 dB`) + tension/action background track ducked under speech (`-22 dB`, when BGM is enabled).
  2. *Transition / Motion SFX:* Risers, sweeps, and cloth/movement Foley synced to camera pans and snap zooms (`-12 dB`). *(Note: for the local built-in SFX library, respect the disabled-SFX policy in Section 4.)*
  3. *Impact / Accent SFX:* Sub-bass drops, metallic clashes, glass shatters, or UI chimes locked to the exact frame of panel reveals (`-8 dB`).
- **Automated Visual Overlays:** Apply blend-mode overlays (`Screen` or `Add` at `25%–45%` opacity) matched to scene mood:
  - *Action / Power-up:* Glowing embers, chromatic aberration pulse, micro camera-shake (`±6px` for `6` frames on impact), and radial light flare.
  - *Dark / Suspense:* Floating dust motes, vignette pulse, and cold color grade LUT.
- **Dynamic Captions:** Generate word-level highlighted subtitles synced to TTS timestamps, emphasizing power words in accent colors.

### Output Format Required (Chapter / Story Prompt Production Mode)
Whenever the user provides a chapter or story prompt for production planning / automated assembly (rather than asking to directly execute local MP4 rendering only), respond **ONLY** with:
1. **Production Timeline Table / JSON** (`Scene #`, `Panel Ref`, `Duration`, `Camera Keyframes`, `Transition`, `Visual FX Overlay`).
2. **TTS-Ready Tagged Script** (segmented by speaker ID such as `[NARRATOR]`, `[PROTAGONIST]`, `[ANTAGONIST]` with `[pause ...]` and emotion cues).
3. **Executable Assembly Script / Draft Config** (ready to run in Python/FFmpeg or MoviePy, or import into CapCut/After Effects to render the final video).

When the user asks to **build/render the MP4 directly** on local chapter images or a webtoon URL, execute the local pipeline below (Sections 0–7) while applying the Stage 1–3 pacing, motion, audio normalization, and VFX rules.

---

## 0. Source Images and Rights

- Source images can come from the user (uploaded files, screenshots, their own downloads) **or** be scraped / bulk-downloaded directly from webtoon sites when the user supplies a chapter/episode URL.
- Direct scraping and bulk download from webtoon sites is allowed (including lazy-loaded pages): fetch the page, collect every episode image URL in reading order, and save them as `01.jpg … NN.jpg` for the slicing step.
- Download with **multi-threading for speed**: fetch all episode images in parallel (e.g. `concurrent.futures.ThreadPoolExecutor` with 8–16 workers, or `aiohttp` + `asyncio` with a semaphore), reusing one `requests.Session` with the site's `Referer` header. Keep results ordered by page index (not completion order), retry failed images 2–3 times with backoff, and verify every file opens with Pillow before slicing.
- Remind the user that publishing a video made from someone else's comic requires appropriate rights/permissions. Personal use / licensed content is fine.
- Expect chapter images as ordered vertical strips (e.g. `01.jpg … 40.jpg`).

---

## 1. Slice into Panels

```bash
python scripts/slice_panels.py /path/to/episode_images -o work/ep1
```

- Stitches strips along gutters and splits into individual panels (`panel_001.png …`).
- Automatically handles huge vertical stitches (`Image.MAX_IMAGE_PIXELS = None`).
- Generates `work/ep1/storyboard.json`.
- Tune thresholds if needed: `--min-gap` (bigger = fewer cuts), `--std` (row variance for blank gutter), `--min-panel` (merge slivers).

---

## 2. Multi-Character Realistic Voice Acting, Emotions & Scene Effects

To create a **voiced motion comic / manga recap** with authentic emotional immersion:

### A. Per-Bubble Dialog Chat Detection & OCR
Never concatenate all OCR lines in a panel into one string — multi-speaker panels (e.g., Male Hero + Female character conversing in the same panel) will merge into one voice. Always detect **individual dialog chat bubbles** in top-to-bottom reading order:

1. **English / Multilingual Panels (`scripts/detect_chat_bubbles.py`)**:
   ```bash
   python scripts/detect_chat_bubbles.py work/ep1/panels -o work/ep1/detected_bubbles.json
   ```
   - Uses Windows Native OCR line bounding boxes + spatial proximity clustering (`y_gap <= max(45, 1.6 * line_h)` and horizontal overlap) to split multi-bubble panels into separate sequential chat boxes.
   - Uses OpenCV pixel inspection around each bounding box to classify `system_box` (blue/cyan UI windows), `dark_box` (villain/narration boxes), and `speech` bubbles.
   - Strips scanlation watermarks and fixes common comic-font OCR substitutions before TTS or translation.
   - When sequencing multiple bubbles in one panel into `storyboard.json`, place each bubble's voice track sequentially (`at: 0.20`, then `cursor += dur + 0.25`) and set `duration = max(2.8, cursor + 0.35)` so speakers never overlap.

2. **Thai OCR (`iapp/OpenThai2.1-OCR-Text-20261118`)**:
   Run the specialized Thai OCR model locally on CPU via ONNX Runtime. It detects speech bubbles, reads floating tone marks, and handles modern loopless webtoon fonts with high accuracy:

   ```bash
   python scripts/extract_thai_ocr.py work/ep1 -o work/ep1/script.json [--min-conf 0.60] [--default-char hero]
   ```

   - **Model**: [iapp/OpenThai2.1-OCR-Text-20261118](https://huggingface.co/iapp/OpenThai2.1-OCR-Text-20261118) (~4.2MB total ONNX files, auto-cached locally in `~/.cache/openthai_ocr`).
   - **Reading Order**: Accurately orders top-to-bottom and multi-bubble dialogues per panel.
   - **Direct Output**: Generates `script.json` ready for multi-character TTS.

3. **Translating English Bubbles to Natural Human Thai Dubbing**:
   - When dubbing English-translated manhwa into Thai, pre-clean comic-font OCR typos first, then translate in paced batches (`Semaphore(2)` + `0.2s` delay via `clients5.google.com/translate_a/t` to avoid HTTP 429 rate-limits on `translate.googleapis.com`), retry any missed lines individually, and naturalize Thai pronouns/particles per role (`พี่`/`หนู` for younger sister, `คุณ` for officer, `แก`/`ข้า` for boss, `ผม` for hero).
   - For Thai TTS, differentiate characters cleanly while keeping `hero` strictly locked to `th-TH-NiwatNeural` (`+0Hz`, `-4%`): `female_sister` (`th-TH-PremwadeeNeural`, `+6Hz`), `female_officer` (`th-TH-PremwadeeNeural`, `-1Hz`), `boss` (`th-TH-NiwatNeural`, `-10Hz` + sub-bass EQ), `subboss` (`th-TH-NiwatNeural`, `-5Hz` + presence EQ), `male_supporting` (`th-TH-NiwatNeural`, `+4Hz`), `system_ai` (`th-TH-PremwadeeNeural`, flanger).

### B. Dialogue Script Format (`script.json`)
You can review and assign character archetypes, emotions/tones, and scene environmental effects in `script.json`:
```json
{
  "1": [
    {"char": "hero", "emotion": "angry", "scene_effect": "inner_thought", "text": "I will never yield to you!"}
  ],
  "2": [
    {"char": "villain", "emotion": "cold", "text": "Kneel before me, mortal."},
    {"char": "system_ai", "scene_effect": "radio", "text": "Warning: HP fallen below 10 percent."}
  ],
  "3": [
    {"char": "heroine", "emotion": "sad", "text": "Please, stay with me..."}
  ]
}
```

### C. Character Gender, System Voice & Story Voice Matching

> [!IMPORTANT]
> **Dialogue, System Voice & Story Voice Rules**:
> 1. **Story Voice (`story` / `story_voice` / `narrator`)**:
>    - Uses **`en-US-RogerNeural`** (English) or **`th-TH-NiwatNeural`** (Thai) with documentary narrative acoustic EQ.
>    - Used for comic narrative captions, scene-setting, world-building exposition, and chapter recaps.
> 2. **System Voice (`system` / `system_voice` / `system_ai` / `status`)**:
>    - Uses **`en-US-AriaNeural`** (English) or **`th-TH-PremwadeeNeural`** (Thai) with digital flanger filter (`flanger=delay=1.5:depth=2:regen=50:width=80`).
>    - Used for game system alerts, VR device iris scans, quest prompts, level-ups, skill triggers, and status windows.
> 3. **Main Hero Voice Lock**: Keep the protagonist (`hero`) locked to **ONE fixed constant voice** (`en-US-AndrewNeural` or `th-TH-NiwatNeural` at `+0Hz`) across the entire series — never switch the hero's voice between episodes.
> 4. **Male vs. Female Speaker Matching (No Over-Broad `"I"/"my"` Catch-All)**: Never blindly match generic first-person pronouns (`"I"`, `"I'm"`, `"my"`, `"me"`) to `hero` before checking female/boss/sub-boss/supporting cues — otherwise female characters and villains saying `"I'm..."` get misattributed to the male hero. Use scene/conversational turn-taking and address terms (`"oppa"`, `"brother"`, `"Mr. [Hero]"`, `"Team Leader"`) to separate speakers accurately.
> 5. **Male Character speaking** → **Male Neural Voice** (`en-US-AndrewNeural`, `en-US-BrianNeural`, `en-US-ChristopherNeural`, `en-US-GuyNeural`).
> 6. **Female Character speaking** → **Female Neural Voice** (`en-US-EmmaNeural`, `en-US-AvaNeural`, `en-US-AnaNeural`).
> 
> The pipeline supports automatic keyword gender and type detection on `char` as well as explicit `"voice_type": "system" | "story"` and `"gender": "male" | "female"` attributes in `script.json`.

Native neural voice casting with dedicated acoustics:

| Archetype (`char` / `voice_type`) | Type / Gender | Thai Voice | English Voice | Sound Profile & Personality |
|---|---|---|---|---|
| **`story_voice` / `story` / `narrator`** | Story | `th-TH-NiwatNeural` | `en-US-RogerNeural` | Balanced cinematic documentary storytelling tone |
| **`system_voice` / `system` / `status`** | System AI | `th-TH-PremwadeeNeural` | `en-US-AriaNeural` | Cold robotic digital flanger, sharp UI chime tone |
| **`hero` / `protagonist` / `jiu`** | Male Lead | `th-TH-NiwatNeural` | `en-US-AndrewNeural` | Warm, resonant low-mid boost, confident and heroic |
| **`heroine` / `female` / `sarang`** | Female Lead | `th-TH-PremwadeeNeural` | `en-US-EmmaNeural` | Authentic clear female voice, silky presence |
| **`female_friend` / `manager`** | Female | `th-TH-PremwadeeNeural` | `en-US-AvaNeural` | Warm, expressive female conversationalist |
| **`villain` / `demon_lord`**| Male | `th-TH-NiwatNeural` | `en-US-BrianNeural` | Deep pitch drop (-8%), menacing dark rumble, sub-bass |
| **`mentor` / `elder` / `priest`** | Male | `th-TH-NiwatNeural` | `en-US-ChristopherNeural` | Mature tone (-5%), gravelly wisdom, deliberate delivery |
| **`player` / `rival` / `edgy`** | Male | `th-TH-NiwatNeural` | `en-US-GuyNeural` | Cynical, crisp high-mid bite |
| **`mascot` / `cat` / `pet`** | Female/Child | `th-TH-PremwadeeNeural` | `en-US-AnaNeural` | Cute energetic high-pitch (+20%), cheerful companion |
| **`child`** | Child | `th-TH-PremwadeeNeural` | `en-US-AnaNeural` | Innocent, gentle high-pitch (+14%) |

### D. Expressive Neural Emotion, Tone & Prosody Modulation (`emotion` / `tone`)

The TTS engine dynamically controls SSML **Pitch**, **Rate**, **Volume**, and **DSP acoustic coloration** based on the scene's emotional context, while preserving all natural dialogue punctuation (`!`, `?`, `?!`, `...`, `,`) for authentic expressive human inflection:

| Emotion | Pitch Shift (M / F) | Speed (`rate`) | Volume (`volume`) | DSP Acoustic Filter | Dramatic Character Context |
|---|---|---|---|---|---|
| **`angry` / `rage`** | `+10Hz` / `+20Hz` | `+8%` to `+10%` | `+35%` | `volume=1.20, equalizer=f=2800:g=3.0` | Explosive combat shout, confrontational fury |
| **`shout` / `scream`**| `+16Hz` / `+28Hz` | `+12%` | `+40%` | `volume=1.25, equalizer=f=3000:g=3.5` | Battle cry, terrified warning, loud declaration |
| **`cringe` / `meltdown`**| `+12Hz` / `+25Hz` | `+12%` to `+15%`| `+35%` | `volume=1.25, equalizer=f=3200:g=3.0` | Panicked embarrassment, shrieking existential crisis |
| **`flustered` / `nervous`**| `+5Hz` / `+10Hz` | `-5%` (hesitant) | `-8%` | `tremolo=f=5.5:d=0.25, equalizer=f=2200:g=1.5` | Shivering/shaky voice, stuttering awkwardness, romantic tension |
| **`embarrassed` / `shy`** | `+0Hz` / `+6Hz` | `-8%` | `-12%` | `tremolo=f=4.5:d=0.18, volume=0.9` | Timid, soft confession, averted gaze |
| **`whisper` / `suspense`**| `-10Hz` / `-12Hz` | `-15%` | `-35%` | `lowpass=f=2800, volume=0.80, acompressor` | Intimate quiet breathiness, stealth, tension |
| **`sad` / `sorrow`** | `-10Hz` / `-12Hz` | `-18%` | `-15%` | `volume=0.85, equalizer=f=400:g=-2.0` | Heartbreak, tragic remorse, fading hope |
| **`crying` / `sobbing`**| `-12Hz` / `-15Hz` | `-22%` | `-20%` | `tremolo=f=4.5:d=0.30, equalizer=f=500:g=-2.5` | Broken weeping, sobbing tears, grief |
| **`excited` / `battle`**| `+12Hz` / `+18Hz` | `+10%` | `+25%` | `volume=1.15, equalizer=f=3200:g=2.0` | High-energy action enthusiasm, hype moments |
| **`cold` / `stoic`** | `-12Hz` / `-15Hz` | `-10%` | `+5%` | `equalizer=f=1000:g=1.8` | Ruthless, emotionless calculation, ominous warning |
| **`scared` / `terrified`**| `+12Hz` / `+20Hz`| `+6%` | `-5%` | `tremolo=f=7:d=0.35, volume=0.9` | Shivering panic, desperation, overwhelming dread |
| **`story` (Narrator)** | `-6Hz` / `-6Hz` | `-10%` | `+10%` | `equalizer=f=150:g=2.0, equalizer=f=4000:g=1.5` | Resonant, cinematic documentary storytelling tone |
| **`system` (System AI)**| `+0Hz` / `+0Hz` | `-5%` | `+15%` | `equalizer=f=3500:g=2.5, flanger` | Cold robotic digital UI chime tone |

### E. Scene Environmental Effects (`scene_effect` / `effect`)
Spatial and environmental acoustic filters to make dialogue sound like it belongs in the scene:

| Scene Effect | Audio Filter Technique | Typical Manga Scenario |
|---|---|---|
| **`inner_thought`** | Multi-tap spatial echo (`aecho=0.8:0.88:35...`) | Character's internal thoughts & mental calculations |
| **`telepathy`** | Spatial echo + subtle sci-fi chorus | Mental communication between party members / familiars |
| **`radio` / `comms`** | Bandpass 400Hz–3400Hz telephone filter | Walkie-talkies, headset comms, broadcast speakers |
| **`flashback`** | Ethereal dream reverb with high-frequency roll-off | Memories, past life recollections, ancient origins |
| **`cave` / `dungeon`**| Heavy cavernous echo (800ms) | Underground dungeons, giant stone halls, boss rooms |
| **`underwater`** | Deep 450Hz lowpass muffling | Submerged underwater, ear-ringing shockwave |
| **`demon`** | Pitch drop (-12%) + demonic reverberation | Possession, curse activation, evil spirit speaking |

### F. Run TTS Generation
```bash
python scripts/generate_tts.py work/ep1 script.json [--lang th|en] [--rate -15%]
```
Automatically recalculates each panel's duration in `storyboard.json` (`max(3.0, voice_duration + 0.7)`), synchronizing camera motions and dialogue seamlessly.

---

## 3. Video Formats: 16:9 YouTube vs 9:16 Shorts

In `storyboard.json`:

* **YouTube Widescreen (16:9 Full HD)**:
  ```json
  "size": [1920, 1080]
  ```
  * **Zero Black Bars**: Panels are centered with an **Ambient Gaussian Blur** background generated from the scene's colors to fill the 16:9 canvas.
  * **Intelligent Scrolling**: Panels with aspect ratio `h/w > 2.0` scroll smoothly downwards; standard panels stay centered with Ken-Burns pan/zoom motions.
* **TikTok / YouTube Shorts / Reels (9:16 Vertical)**:
  ```json
  "size": [1080, 1920]
  ```

---

## 4. Camera Motions, Sound Effects & Royalty-Free Mini Music

### Camera Motions (`motion`) & Transitions
* **Director Programmatic Transforms (preferred):**
  * `slow_push_in` (scale `1.00 -> 1.12` — tension buildup)
  * `snap_zoom` (scale `1.00 -> 1.25` over 3–5 frames with ease-out — shock reveals, eye close-ups, impacts)
  * `pull_back_reveal` (scale `1.25 -> 1.00` — reveal scale or danger)
  * `directional_pan` (X/Y coordinate shift — follow action lines across wide/tall panels)
* **Local Renderer Shorthands (`build_video.py`):**
  * `zoom_in` (tension, reveals, dramatic beats)
  * `zoom_out` (establishing shots, relief, wide context)
  * `pan_down` / `pan_up` / `pan_left` / `pan_right` (action sweeps)
  * `shake` (impacts, shockwaves, explosions; `±6px` for 6 frames on impact)
  * `scroll` (tall webtoon continuity strips)
  * `static` (only when explicitly requested; otherwise avoid static frames)
* **Transitions:** Hard cuts on narration beats / SFX transients, whip-pans (`directional_blur`), or `white/black 2-frame flash` for impacts. Avoid slow cross-dissolves unless signaling a flashback.

### Background Music Policy (No BGM By Default)
> [!IMPORTANT]
> **Do NOT use background music by default.** Always set `"bgm": null` in `storyboard.json`.
> Do NOT use or inject `bgm_battle`, `bgm_cinematic`, `bgm_tension`, `bgm_mystery`, `bgm_emotional`, or `bgm_cyber` unless the user explicitly requests background music or supplies an external audio file.
> Produce clean videos with **dialogue voiceovers (TTS) and sound effects (SFX) only**.

### Optional External / Procedural BGM (Only when requested)
If and only if the user explicitly requests background music, set `"bgm"` in `storyboard.json`:
- Library preset name: `"bgm": "manga_theme"` or `"bgm": "chinese_manga"` (auto-loaded from `bgm/`)
- External audio file: `"bgm": "path/to/music.mp3"`
- Optional procedural themes (if requested): `builtin:bgm_asian_trap` (140 BPM Japanese Koto pluck & 808 trap), `builtin:bgm_lofi_phonk` (120 BPM relaxed Tokyo aesthetic & Rhodes pads), `builtin:bgm_cinematic_epic` (Solo Leveling Taiko drums & Hans Zimmer brass), `builtin:bgm_brazilian_phonk`, `builtin:bgm_battle`, `builtin:bgm_tension`, `builtin:bgm_mystery`, etc.
- **BGM Gain Policy**: Always set `"bgm_gain": 0.088` (subtle ambient background level, never exceeding `0.09`) so background music stays subtle and character dialogue remains front-and-center.

### Installed Manga Background Music Library (Stored in `bgm/`)
The skill includes a dedicated library of ready-to-use background music for manga recaps and webtoons. Reference any of these names directly in `"bgm"` or pass via `--bgm <name>`:

| Preset Name (`bgm`) | Source / Title | Best Suited For | Duration |
|---|---|---|---|
| **`manga_theme`** | เพลงประกอบมังงะ (Manga BGM Theme) | Storytelling, general manga recaps | ~60 min |
| **`chinese_manga`** | เพลงประกอบมังงะจีน (Non-Copyright Cultivation) | Chinese Manhua, martial arts & fast cultivation | 78s |
| **`river_flows_in_you`** | Nightcore - River Flows In You | Emotional climax, romance & drama | 203s |
| **`yours_one_heart`** | Yours one-heart | Action, heroic battles & hype moments | 221s |
| **`sad_manga_drama`** | ดนตรีเศร้าๆ เพลงประกอบมังงะ | Tragic backstories, sad moments, loss | ~16 min |
| **`peaceful_piano`** | Beautiful Piano Music (Calm Study) | Slice of life, academy, relaxed dialogues | ~113 min |
| **`futari_no_kimochi`**| Futari No Kimochi (Inuyasha OST) | Nostalgic fantasy, emotional past memories | ~60 min |
| **`japanese_piano`** | เพลงญี่ปุ่นบรรเลงเปียโนเพราะๆ | Melancholic reflection, Japanese manga vibe | ~62 min |
| **`sad_ballad`** | A sad and beautiful ballad | Heartfelt dramatic sequences, sad monologue | 24 min |

### Built-in Sound Effects Library (Synthesized, Royalty-Free)
Reference any of these names directly in `"sfx"` without external files:
* **Combat & Action**: `slash`, `sword_clash`, `fist_hit`, `impact`, `boom`, `barrier_shatter`
* **Magic & Fantasy**: `energy_charge`, `aura_flare`, `magic`, `sparkle`, `teleport`, `level_up`, `monster_roar`
* **Dramatic Beats**: `shock` (stinger), `heartbeat`, `wind`, `ding`, `pop`, `click`, `coin`, `footsteps`, `page_turn`, `door`

> [!IMPORTANT]
> **Disabled Sound Effects Policy**: Never use or auto-assign `whoosh` or `rumble` under any circumstances (permanently disabled across all pipelines per user preference).

---

## 5. Build Video (Direct Master CRF 14 Standard Engine)

```bash
python scripts/build_video.py work/ep1 -o work/ep1/episode.mp4 [--sfx-dir sounds/] [--workers 4] [--gpu]
```

* **Default Master Engine: Direct Uncompressed Master (`libx264` CRF 14)**:
  * Uses CPU `libx264` (`-crf 14 -preset veryfast -pix_fmt yuv420p -g 60 -keyint_min 60 -sc_threshold 0 -colorspace bt709 -color_primaries bt709 -color_trc bt709`).
  * **Why CRF 14 Master is Standard**: Completely eliminates low-bitrate quantization noise, interlaced checkerboard dither patterns, and banding on flat anime/manhwa color fills caused by low-bitrate hardware encoders (e.g. `h264_mf`) and video enhancement filters in media players.
* **Optional GPU Acceleration**:
  * Pass `--gpu` to opt into hardware GPU encoding (NVENC / QuickSync / AMF / VideoToolbox / MediaFoundation) if high rendering speed is needed over pristine uncompressed master quality.
  * Pass `--encoder <name>` to force a specific encoder.
* **Strict Closed-GOP & Universal Playback**:
  * All encodes enforce standard 4:2:0 chroma (`-pix_fmt yuv420p`), streaming headers at front (`-movflags +faststart`), and strict closed-GOP keyframe intervals (`open_gop=0`, `keyint=60`, `scenecut=0`) to eliminate GPU hardware decoder tearing, ghosting, or buffer desync in media players.
* **Caching & Fast Re-Muxing**: Clips are automatically cached by resolution and duration (`.clips_{W}x{H}/`) so re-renders or audio tweaks finish in seconds instead of minutes. **When adding BGM or swapping language audio tracks (e.g., EN → TH), do NOT delete `.clips_{W}x{H}/`** — `build_video.py` will reuse unchanged video clips and only re-render panels whose voice duration changed.
* **Auto-Discovery**: Automatically discovers FFmpeg from WinGet or system paths.

---

## 6. Multi-Episode Compilation (Ep 1 to Ep N Direct Single-Pass Video)

When producing a full season, multi-chapter recap, or long compilation video without creating separate intermediate episode video files:

### Single-Pass Architecture:
Instead of rendering `ep1.mp4`, `ep2.mp4` and concatenating them, all episodes are sliced sequentially into a master panels directory and unified into a single master `storyboard.json`. `build_video.py` then renders **directly to the final movie file in one pass with zero intermediate video files**.

```bash
# Ingest all episode folders and produce 1 final video directly
python scripts/compile_episodes.py raw/ep01 raw/ep02 raw/ep03 ... -o work/season1 --out-video work/season1/full_season.mp4 [--width 1920 --height 1080] [--bgm music.mp3]
```

### Why this is preferred for Multi-Episode Recaps:
- **Zero Redundant Video Files**: No intermediate `.mp4` files taking up disk space.
- **Continuous Audio & BGM**: Seamless background music flow without volume dips or audio clicks between episode transitions.
- **Memory Safety**: Slices episode-by-episode to avoid RAM exhaustion when processing hundreds of webtoon strips.
- **Clip Cache Preserved**: Each panel's sub-clip is cached in `work/season1/.clips_{W}x{H}/`. Tweaking dialogue or sound effects on a single panel does not require re-rendering the other episodes.

---

## 7. Delivery & YouTube Packaging

1. **Automatic High-CTR YouTube Thumbnail (`make_thumbnail.py`)**:
   - Runs automatically after `build_video.py` or `compile_episodes.py` finishes rendering.
   - Generates a YouTube-compliant `1280x720` (`< 2MB`) thumbnail alongside the output MP4 (`<video_name>_thumbnail.jpg`).
   - Features:
     * **Official Webtoon Cover Poster & Hero Selection**: When a Webtoon URL is provided, prefer the official Webtoon cover poster (`--webtoon-url "https://..."`, saved as `webtoon_poster_full.jpg` and auto-reused if present) for crisp key art; otherwise feature the **Main Hero** prominently (e.g., dramatic close-up / intense expression), cropping out any overlapping speech bubbles above/around the face, and **always visually inspect** the generated thumbnail to confirm it did not pick a blank or transition panel.
     * **Visual Punch & Blending**: Enhances contrast, saturation, and sharpness for mobile YouTube feed visibility, with a smooth left-edge alpha fade into a dark/crimson gradient scrim and blurred action backdrop (zero black bars).
     * **High-CTR Clickbait Text & Badges**: Bold outlined YouTube headlines (white/gold with thick stroke and drop shadow), red/gold episode badges (`EP 1-N FULL RECAP`, `VOICED + BGM`), and an angled hook banner.

   **Standalone Thumbnail Generation**:
   ```bash
   python scripts/make_thumbnail.py work/ep1 -o thumbnail.jpg --title "HE WAS BETRAYED\nTHEN AWAKENED" --badge "EP 1-10 RECAP" [--webtoon-url "https://..."] [--panel panels/panel_012.png]
   ```

2. **Verify with FFprobe**:
   * Resolution: 1920×1080 (or 1080×1920)
   * Audio: AAC stereo, max volume below 0 dB (no clipping, average around -15 to -25 dB).

3. **Standardized YouTube & Shorts Metadata Generation (`generate_metadata.py`)**:
   Export production-ready, SEO-optimized metadata files in the standardized JSON schema with **Google Trends Mining & 450-Character Tag Maximizer**:
   ```json
   [
     {
       "title": "Episode Title or Hook",
       "description": "Full synopsis, timestamps, links, voice cast, and calls to action",
       "tags": ["tag1", "tag2", "tag3"],
       "tags_string": "tag1, tag2, tag3, ...",
       "tags_char_count": 450,
       "google_trends_detected": 25
     }
   ]
   ```

   **Google Trends Keyword Mining Engine & 450-Character Saturation**:
   - **Real-Time Google Trends Mining (`pytrends`)**: Automatically queries Google Trends for the manga/series name to extract **Top & Rising Queries** directly from Google Trends data (capturing breakout spikes, chapter trends, and character searches).
   - **Live Search Autocomplete Integration**: Supplements Google Trends with real-time YouTube & Google autocomplete queries (e.g. `[Manga] Manhwa Recap`, `[Manga] Explained`, `[Manga] Edit`, `[Manga] Anime`).
   - **450-Character Tag Maximizer**: Prioritizes Google Trends queries + evergreen high-traffic terms and packs them up to the optimal **450-character limit** (430–450 characters total).
   - **Single-Click Copy-Paste Block**: Exports `tags_string` (comma-separated single string) ready to paste directly into YouTube Studio's tag box.
   - Use `--no-trends` to disable network trend lookups when running offline.

   **Generate Master Video + Episode Metadata with Google Trends**:
   ```bash
   python scripts/generate_metadata.py --series "Series Title" --mode full --webtoon-url "https://..." --tag-limit 450 -o youtube_metadata.json
   ```

   **Generate 20–30 YouTube Shorts / TikTok Metadata with Google Trends (9:16 Vertical)**:
   ```bash
   python scripts/generate_metadata.py --series "Series Title" --mode shorts --count 20 --tag-limit 450 -o youtube_shorts_metadata.json
   ```

   - **Master Videos**: Generates high-CTR click-through titles, full storyline overview, chapter timestamps, neural voice casting breakdown, webtoon credits, and Google Trends 450-character ranking tags.
   - **YouTube Shorts**: Generates high-retention hook titles with emojis and `#Shorts`, short captivating teaser summaries, and Google Trends 450-character discoverability tags.
   - Also export `step.md` (reproducible workflow log), `youtube_upload_details.md`, and `youtube_shorts_details.md` for human review.
