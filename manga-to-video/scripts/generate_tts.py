#!/usr/bin/env python3
"""Multi-character, emotional Neural TTS generator with realistic tones & scene effects for manga-to-video.

Usage:
  python generate_tts.py WORKDIR SCRIPT.json [--lang th|en] [--rate -15%]

Script Format (supports characters, emotions, and scene effects):
{
  "1": [
    {"char": "hero", "emotion": "angry", "scene_effect": "inner_thought", "text": "I will never yield!"}
  ],
  "2": [
    {"char": "villain", "emotion": "cold", "text": "Kneel before me."},
    {"char": "system_ai", "scene_effect": "radio", "text": "Warning: Mana depleted."}
  ]
}
"""
import argparse
import asyncio
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
import edge_tts

if not shutil.which("ffmpeg"):
    local_app_data = os.environ.get("LOCALAPPDATA", "")
    if local_app_data:
        for p in Path(local_app_data).glob("Microsoft/WinGet/Packages/**/bin"):
            if (p / "ffmpeg.exe").is_file():
                os.environ["PATH"] = str(p) + os.pathsep + os.environ.get("PATH", "")
                break

# Dedicated Neural Voice mapping by Language and Character Archetype
# STRICT ENFORCEMENT:
# 1. Male characters use Male voices
# 2. Female characters use Female voices
# 3. System announcements use dedicated System AI voice
# 4. Story narration / exposition uses dedicated Storyteller voice
FEMALE_VOICES_EN = {"en-US-EmmaNeural", "en-US-AvaNeural", "en-US-JennyNeural", "en-US-AnaNeural", "en-US-AriaNeural"}
MALE_VOICES_EN = {"en-US-AndrewNeural", "en-US-BrianNeural", "en-US-ChristopherNeural", "en-US-GuyNeural", "en-US-RogerNeural", "en-US-EricNeural"}

CHAR_VOICES = {
    "th": {
        "female_default": "th-TH-PremwadeeNeural",
        "male_default": "th-TH-NiwatNeural",
        "system_default": "th-TH-PremwadeeNeural",
        "story_default": "th-TH-NiwatNeural",
        "system": "th-TH-PremwadeeNeural",
        "system_ai": "th-TH-PremwadeeNeural",
        "system_voice": "th-TH-PremwadeeNeural",
        "status": "th-TH-PremwadeeNeural",
        "story": "th-TH-NiwatNeural",
        "story_voice": "th-TH-NiwatNeural",
        "narrator": "th-TH-NiwatNeural",
        "narration": "th-TH-NiwatNeural",
        "storyteller": "th-TH-NiwatNeural",
        "hero": "th-TH-NiwatNeural",
        "jiu": "th-TH-NiwatNeural",
        "undies": "th-TH-NiwatNeural",
        "sejun": "th-TH-NiwatNeural",
        "protagonist": "th-TH-NiwatNeural",
        "male": "th-TH-NiwatNeural",
        "male_lead": "th-TH-NiwatNeural",
        "male_friend": "th-TH-NiwatNeural",
        "player": "th-TH-NiwatNeural",
        "priest": "th-TH-NiwatNeural",
        "heroine": "th-TH-PremwadeeNeural",
        "sarang": "th-TH-PremwadeeNeural",
        "luna": "th-TH-PremwadeeNeural",
        "captain_luv": "th-TH-PremwadeeNeural",
        "female": "th-TH-PremwadeeNeural",
        "female_lead": "th-TH-PremwadeeNeural",
        "female_friend": "th-TH-PremwadeeNeural",
        "manager": "th-TH-PremwadeeNeural",
        "mint_chocolate": "th-TH-PremwadeeNeural",
        "girl": "th-TH-PremwadeeNeural",
        "woman": "th-TH-PremwadeeNeural",
        "villain": "th-TH-NiwatNeural",
        "demon_lord": "th-TH-NiwatNeural",
        "mentor": "th-TH-NiwatNeural",
        "elder": "th-TH-NiwatNeural",
        "rival": "th-TH-NiwatNeural",
        "edgy": "th-TH-NiwatNeural",
        "mascot": "th-TH-PremwadeeNeural",
        "cat": "th-TH-PremwadeeNeural",
        "pet": "th-TH-PremwadeeNeural",
        "child": "th-TH-PremwadeeNeural",
        "sidekick": "th-TH-NiwatNeural",
        "default": "th-TH-NiwatNeural",
    },
    "en": {
        "female_default": "en-US-EmmaNeural",
        "male_default": "en-US-AndrewNeural",
        "system_default": "en-US-AriaNeural",
        "story_default": "en-US-RogerNeural",
        "system": "en-US-AriaNeural",
        "system_ai": "en-US-AriaNeural",
        "system_voice": "en-US-AriaNeural",
        "status": "en-US-AriaNeural",
        "story": "en-US-RogerNeural",
        "story_voice": "en-US-RogerNeural",
        "narrator": "en-US-RogerNeural",
        "narration": "en-US-RogerNeural",
        "storyteller": "en-US-RogerNeural",
        "hero": "en-US-AndrewNeural",
        "jiu": "en-US-AndrewNeural",
        "undies": "en-US-AndrewNeural",
        "sejun": "en-US-AndrewNeural",
        "protagonist": "en-US-AndrewNeural",
        "male": "en-US-AndrewNeural",
        "male_lead": "en-US-AndrewNeural",
        "male_friend": "en-US-GuyNeural",
        "player": "en-US-GuyNeural",
        "priest": "en-US-ChristopherNeural",
        "physical_therapy": "en-US-ChristopherNeural",
        "heroine": "en-US-EmmaNeural",
        "sarang": "en-US-EmmaNeural",
        "luna": "en-US-EmmaNeural",
        "captain_luv": "en-US-EmmaNeural",
        "female": "en-US-EmmaNeural",
        "female_lead": "en-US-EmmaNeural",
        "female_friend": "en-US-AvaNeural",
        "manager": "en-US-AvaNeural",
        "mint_chocolate": "en-US-AvaNeural",
        "girl": "en-US-EmmaNeural",
        "woman": "en-US-EmmaNeural",
        "villain": "en-US-BrianNeural",
        "demon_lord": "en-US-BrianNeural",
        "mentor": "en-US-ChristopherNeural",
        "elder": "en-US-ChristopherNeural",
        "rival": "en-US-GuyNeural",
        "edgy": "en-US-GuyNeural",
        "mascot": "en-US-AnaNeural",
        "cat": "en-US-AnaNeural",
        "pet": "en-US-AnaNeural",
        "child": "en-US-AnaNeural",
        "sidekick": "en-US-GuyNeural",
        "default": "en-US-AndrewNeural",
    }
}


def resolve_voice_type(char_str, explicit_type=None):
    """Determine voice type ('system', 'story', or 'character')."""
    if explicit_type:
        t = str(explicit_type).lower().strip()
        if t in ("system", "system_voice", "system_ai", "status", "game_system", "ui"):
            return "system"
        if t in ("story", "story_voice", "narrator", "narration", "storyteller", "exposition"):
            return "story"
        if t in ("character", "char"):
            return "character"

    c = str(char_str).lower().strip()
    system_keywords = ["system", "status", "window", "notification", "iris_scan", "system_ai", "system_voice", "game_system"]
    for kw in system_keywords:
        if kw in c:
            return "system"

    story_keywords = ["story", "narrat", "exposition", "storyteller", "story_voice", "caption", "scene_setting"]
    for kw in story_keywords:
        if kw in c:
            return "story"

    return "character"


def resolve_gender(char_str, explicit_gender=None):
    """Determine character gender ('male' or 'female') from explicit field or character name."""
    if explicit_gender:
        g = str(explicit_gender).lower().strip()
        if g in ("female", "f", "woman", "girl"):
            return "female"
        if g in ("male", "m", "man", "boy"):
            return "male"

    c = str(char_str).lower().strip()
    if c in ("system", "system_voice", "system_ai", "status", "game_system"):
        return "female"  # Edge-TTS AriaNeural is standard female digital AI assistant

    female_keywords = [
        "female", "girl", "woman", "lady", "queen", "princess", "sister",
        "mother", "mom", "maid", "witch", "heroine", "sarang", "luna",
        "captain_luv", "manager", "goddess", "priestess", "daughter", "aunt",
        "niece", "mrs", "ms", "miss", "actress", "mint_chocolate"
    ]
    for kw in female_keywords:
        if kw in c:
            return "female"

    male_keywords = [
        "male", "boy", "man", "guy", "king", "prince", "brother", "father",
        "dad", "lord", "priest", "hero", "protagonist", "villain", "demon_lord",
        "mentor", "elder", "rival", "edgy", "player", "jiu", "sejun", "undies",
        "mr", "sir", "uncle", "nephew", "son", "actor", "sidekick", "narrator"
    ]
    for kw in male_keywords:
        if kw in c:
            return "male"

    return "male"


def get_voice_for_line(char, gender=None, lang="en", voice_type=None):
    """Match voice: System Voice for system/UI, Story Voice for narration, Male for male characters, Female for female characters."""
    lang_voices = CHAR_VOICES.get(lang, CHAR_VOICES["en"])
    char_key = str(char).lower().strip()
    vtype = resolve_voice_type(char_key, voice_type)

    # 1. Dedicated System Voice
    if vtype == "system":
        return lang_voices.get("system_default", "en-US-AriaNeural" if lang == "en" else "th-TH-PremwadeeNeural")

    # 2. Dedicated Story Voice
    if vtype == "story":
        return lang_voices.get("story_default", "en-US-RogerNeural" if lang == "en" else "th-TH-NiwatNeural")

    # 3. Direct character archetype mapping
    resolved_g = resolve_gender(char_key, gender)
    if char_key in lang_voices:
        voice = lang_voices[char_key]
        # Validate gender conformity
        if lang == "en":
            if resolved_g == "female" and voice in MALE_VOICES_EN:
                voice = lang_voices.get("female_default", "en-US-EmmaNeural")
            elif resolved_g == "male" and voice in FEMALE_VOICES_EN and char_key not in ("system_ai", "system", "system_voice", "mascot", "child"):
                voice = lang_voices.get("male_default", "en-US-AndrewNeural")
        return voice

    # 4. Gender-based default fallback
    if resolved_g == "female":
        return lang_voices.get("female_default", "en-US-EmmaNeural" if lang == "en" else "th-TH-PremwadeeNeural")
    else:
        return lang_voices.get("male_default", "en-US-AndrewNeural" if lang == "en" else "th-TH-NiwatNeural")


# Character Archetype Audio Shaping Filters
CHAR_FILTERS = {
    "hero": "equalizer=f=180:t=q:w=1:g=3.2,equalizer=f=3000:t=q:w=1:g=1.5",
    "jiu": "equalizer=f=180:t=q:w=1:g=3.2,equalizer=f=3000:t=q:w=1:g=1.5",
    "undies": "equalizer=f=180:t=q:w=1:g=3.2,equalizer=f=3000:t=q:w=1:g=1.5",
    "sejun": "equalizer=f=180:t=q:w=1:g=3.2,equalizer=f=3000:t=q:w=1:g=1.5",
    "protagonist": "equalizer=f=180:t=q:w=1:g=3.2,equalizer=f=3000:t=q:w=1:g=1.5",
    "heroine": "equalizer=f=3500:t=q:w=1:g=2.0",
    "sarang": "equalizer=f=3500:t=q:w=1:g=2.0",
    "luna": "equalizer=f=3500:t=q:w=1:g=2.0",
    "captain_luv": "equalizer=f=3500:t=q:w=1:g=2.0",
    "female": "equalizer=f=3500:t=q:w=1:g=2.0",
    "female_lead": "equalizer=f=3500:t=q:w=1:g=2.0",
    "female_friend": "equalizer=f=3200:t=q:w=1:g=1.8",
    "manager": "equalizer=f=3200:t=q:w=1:g=1.8",
    "mint_chocolate": "equalizer=f=3200:t=q:w=1:g=1.8",
    "villain": "asetrate=24000*0.92,aresample=24000,atempo=1.087,equalizer=f=120:t=q:w=1:g=4.0",
    "demon_lord": "asetrate=24000*0.90,aresample=24000,atempo=1.111,equalizer=f=100:t=q:w=1:g=5.0",
    "mentor": "asetrate=24000*0.95,aresample=24000,atempo=1.053,equalizer=f=250:t=q:w=1:g=2.5",
    "elder": "asetrate=24000*0.94,aresample=24000,atempo=1.064,equalizer=f=240:t=q:w=1:g=3.0",
    "priest": "asetrate=24000*0.96,aresample=24000,atempo=1.042,equalizer=f=220:t=q:w=1:g=2.2",
    "rival": "equalizer=f=2200:t=q:w=1:g=2.5",
    "edgy": "equalizer=f=2200:t=q:w=1:g=2.5",
    "player": "equalizer=f=2200:t=q:w=1:g=1.5",
    "mascot": "asetrate=24000*1.20,aresample=24000,atempo=0.833,equalizer=f=4000:t=q:w=1:g=2.5",
    "cat": "asetrate=24000*1.20,aresample=24000,atempo=0.833,equalizer=f=4000:t=q:w=1:g=2.5",
    "pet": "asetrate=24000*1.20,aresample=24000,atempo=0.833,equalizer=f=4000:t=q:w=1:g=2.5",
    "child": "asetrate=24000*1.14,aresample=24000,atempo=0.877",
    "system_ai": "equalizer=f=3500:t=q:w=1:g=2.5,flanger=delay=1.5:depth=2:regen=50:width=80",
    "system": "equalizer=f=3500:t=q:w=1:g=2.5,flanger=delay=1.5:depth=2:regen=50:width=80",
    "system_voice": "equalizer=f=3500:t=q:w=1:g=2.5,flanger=delay=1.5:depth=2:regen=50:width=80",
    "status": "equalizer=f=3500:t=q:w=1:g=2.5,flanger=delay=1.5:depth=2:regen=50:width=80",
    "game_system": "equalizer=f=3500:t=q:w=1:g=2.5,flanger=delay=1.5:depth=2:regen=50:width=80",
    "narrator": "equalizer=f=150:t=q:w=1:g=2.0,equalizer=f=4000:t=q:w=1:g=1.5",
    "narration": "equalizer=f=150:t=q:w=1:g=2.0,equalizer=f=4000:t=q:w=1:g=1.5",
    "story": "equalizer=f=150:t=q:w=1:g=2.0,equalizer=f=4000:t=q:w=1:g=1.5",
    "story_voice": "equalizer=f=150:t=q:w=1:g=2.0,equalizer=f=4000:t=q:w=1:g=1.5",
    "storyteller": "equalizer=f=150:t=q:w=1:g=2.0,equalizer=f=4000:t=q:w=1:g=1.5",
    "sidekick": "asetrate=24000*1.05,aresample=24000,atempo=0.952,equalizer=f=2500:t=q:w=1:g=2.0",
}

# Emotion / Tone Audio Shaping
EMOTION_FILTERS = {
    "angry": "volume=1.20,equalizer=f=2800:t=q:w=1:g=3.0",
    "rage": "volume=1.25,equalizer=f=2800:t=q:w=1:g=4.0",
    "shout": "volume=1.25,equalizer=f=3000:t=q:w=1:g=3.5",
    "scream": "volume=1.30,equalizer=f=3200:t=q:w=1:g=4.0",
    "cringe": "volume=1.25,equalizer=f=3200:t=q:w=1:g=3.0",
    "meltdown": "volume=1.30,equalizer=f=3200:t=q:w=1:g=3.5",
    "flustered": "tremolo=f=6:d=0.22,equalizer=f=2400:t=q:w=1:g=1.5",
    "nervous": "tremolo=f=5.5:d=0.25,equalizer=f=2200:t=q:w=1:g=1.5",
    "embarrassed": "tremolo=f=5:d=0.20",
    "shy": "tremolo=f=4.5:d=0.18,volume=0.9",
    "whisper": "lowpass=f=2800,volume=0.80,acompressor=threshold=-18dB:ratio=4",
    "suspense": "lowpass=f=3000,volume=0.85",
    "sad": "volume=0.85,equalizer=f=400:t=q:w=1:g=-2.0,lowpass=f=3400",
    "crying": "tremolo=f=4.5:d=0.30,volume=0.80,equalizer=f=500:t=q:w=1:g=-2.5",
    "excited": "volume=1.15,equalizer=f=3200:t=q:w=1:g=2.0",
    "battle": "volume=1.20,equalizer=f=3000:t=q:w=1:g=2.5",
    "cold": "equalizer=f=1000:t=q:w=1:g=1.8",
    "stoic": "equalizer=f=1200:t=q:w=1:g=1.5",
    "scared": "tremolo=f=7:d=0.35,volume=0.9",
}

# Dynamic Neural TTS Emotion Prosody Configuration (Rate, Pitch, Volume)
EMOTION_PROSODY = {
    "angry": {"rate_delta": 8, "pitch_m": "+10Hz", "pitch_f": "+20Hz", "volume": "+35%"},
    "rage": {"rate_delta": 10, "pitch_m": "+12Hz", "pitch_f": "+24Hz", "volume": "+40%"},
    "furious": {"rate_delta": 10, "pitch_m": "+12Hz", "pitch_f": "+24Hz", "volume": "+40%"},
    "shout": {"rate_delta": 12, "pitch_m": "+16Hz", "pitch_f": "+28Hz", "volume": "+40%"},
    "scream": {"rate_delta": 15, "pitch_m": "+20Hz", "pitch_f": "+32Hz", "volume": "+45%"},
    "panic": {"rate_delta": 14, "pitch_m": "+15Hz", "pitch_f": "+26Hz", "volume": "+30%"},
    "cringe": {"rate_delta": 12, "pitch_m": "+12Hz", "pitch_f": "+25Hz", "volume": "+35%"},
    "meltdown": {"rate_delta": 15, "pitch_m": "+18Hz", "pitch_f": "+30Hz", "volume": "+40%"},
    "flustered": {"rate_delta": -4, "pitch_m": "+6Hz", "pitch_f": "+12Hz", "volume": "-5%"},
    "nervous": {"rate_delta": -5, "pitch_m": "+5Hz", "pitch_f": "+10Hz", "volume": "-8%"},
    "embarrassed": {"rate_delta": -6, "pitch_m": "+4Hz", "pitch_f": "+10Hz", "volume": "-10%"},
    "shy": {"rate_delta": -8, "pitch_m": "+0Hz", "pitch_f": "+6Hz", "volume": "-15%"},
    "sad": {"rate_delta": -18, "pitch_m": "-10Hz", "pitch_f": "-12Hz", "volume": "-15%"},
    "crying": {"rate_delta": -22, "pitch_m": "-12Hz", "pitch_f": "-15Hz", "volume": "-20%"},
    "whisper": {"rate_delta": -15, "pitch_m": "-10Hz", "pitch_f": "-12Hz", "volume": "-35%"},
    "suspense": {"rate_delta": -12, "pitch_m": "-8Hz", "pitch_f": "-10Hz", "volume": "-25%"},
    "excited": {"rate_delta": 10, "pitch_m": "+12Hz", "pitch_f": "+18Hz", "volume": "+25%"},
    "battle": {"rate_delta": 8, "pitch_m": "+8Hz", "pitch_f": "+16Hz", "volume": "+30%"},
    "cold": {"rate_delta": -10, "pitch_m": "-12Hz", "pitch_f": "-15Hz", "volume": "+5%"},
    "stoic": {"rate_delta": -10, "pitch_m": "-10Hz", "pitch_f": "-12Hz", "volume": "+0%"},
    "scared": {"rate_delta": 6, "pitch_m": "+12Hz", "pitch_f": "+20Hz", "volume": "-5%"},
    "story": {"rate_delta": -10, "pitch_m": "-6Hz", "pitch_f": "-6Hz", "volume": "+10%"},
    "system": {"rate_delta": -5, "pitch_m": "+0Hz", "pitch_f": "+0Hz", "volume": "+15%"},
    "normal": {"rate_delta": 0, "pitch_m": "+0Hz", "pitch_f": "+0Hz", "volume": "+0%"},
}


def clean_speech_text(text: str) -> str:
    """Format dialogue text with proper prosody punctuation so neural models convey authentic emotion."""
    import re
    t = text.strip()
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r"!+", "!", t)
    t = re.sub(r"\?+", "?", t)
    t = t.replace("?!", "?!").replace("!?", "?!")
    t = re.sub(r"\.{3,}", "... ", t)
    t = re.sub(r"\s+", " ", t)
    return t.strip()


def compute_prosody(base_rate, emotion, gender="male", voice_type="character"):
    """Compute rate, pitch, and volume based on emotion, character gender, and voice type."""
    e = str(emotion).lower().strip()
    vtype = str(voice_type).lower().strip()
    if vtype == "story":
        cfg = EMOTION_PROSODY.get(e, EMOTION_PROSODY["story"])
    elif vtype == "system":
        cfg = EMOTION_PROSODY.get(e, EMOTION_PROSODY["system"])
    else:
        cfg = EMOTION_PROSODY.get(e, EMOTION_PROSODY.get("normal", {}))

    try:
        pct = int(str(base_rate).replace("%", ""))
    except Exception:
        pct = -10

    pct += cfg.get("rate_delta", 0)
    sign = "+" if pct >= 0 else ""
    rate_str = f"{sign}{pct}%"

    is_fem = (gender == "female")
    pitch_str = cfg.get("pitch_f" if is_fem else "pitch_m", "+0Hz")
    volume_str = cfg.get("volume", "+0%")

    return rate_str, pitch_str, volume_str

# Scene Environmental Effects
SCENE_EFFECT_FILTERS = {
    "inner_thought": "aecho=0.8:0.88:35:0.35,aecho=0.8:0.88:60:0.25",  # Spatial internal monologue
    "telepathy": "aecho=0.8:0.88:35:0.35,chorus=0.7:0.9:55:0.4:0.25:2",
    "radio": "highpass=f=400,lowpass=f=3400,volume=1.15",  # Comms / walkie-talkie
    "broadcast": "highpass=f=400,lowpass=f=3400,volume=1.15",
    "comms": "highpass=f=400,lowpass=f=3400,volume=1.15",
    "flashback": "aecho=0.8:0.7:120:0.4,lowpass=f=2800",  # Ethereal memory
    "memory": "aecho=0.8:0.7:120:0.4,lowpass=f=2800",
    "underwater": "lowpass=f=450",  # Submerged
    "muffled": "lowpass=f=600",
    "cave": "aecho=0.8:0.9:800:0.3",  # Cavernous dungeon echo
    "dungeon": "aecho=0.8:0.9:700:0.3",
    "demon": "asetrate=24000*0.88,aresample=24000,atempo=1.136,aecho=0.8:0.8:40:0.4",
}


def get_duration(path, ffprobe="ffprobe"):
    r = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except Exception:
        return 2.5


async def synth_line(line_data, out_path, lang="th", default_rate="-15%", overwrite=False, provider="edge", gemini_client=None, gemini_model="gemini-3.8-flash-tts"):
    if not overwrite and out_path.is_file() and out_path.stat().st_size > 500:
        return

    # Handle both plain string and dict line formats
    if isinstance(line_data, str):
        text = line_data
        char = "story"
        voice_type = "story"
        gender = "male"
        emotion = "normal"
        scene_effect = None
        custom_rate = None
        custom_pitch = None
        custom_vol = None
    else:
        text = line_data.get("text", "")
        char = line_data.get("char", "hero").lower()
        voice_type = line_data.get("voice_type", None)
        gender = line_data.get("gender", None)
        emotion = line_data.get("emotion", line_data.get("tone", "normal")).lower()
        scene_effect = line_data.get("scene_effect", line_data.get("effect", None))
        custom_rate = line_data.get("rate", None)
        custom_pitch = line_data.get("pitch", None)
        custom_vol = line_data.get("volume", None)

    # Resolve Voice with strict system voice, story voice, and character gender matching
    voice = get_voice_for_line(char, gender, lang, voice_type=voice_type)

    # Compute expressive emotional prosody (rate, pitch, volume)
    res_g = resolve_gender(char, gender)
    vtype = resolve_voice_type(char, voice_type)
    calc_rate, calc_pitch, calc_vol = compute_prosody(default_rate, emotion, res_g, vtype)

    final_rate = custom_rate or calc_rate
    final_pitch = custom_pitch or calc_pitch
    final_vol = custom_vol or calc_vol

    clean_text = clean_speech_text(text)

    if provider == "gemini" and gemini_client is not None:
        import wave
        from google.genai import types

        GEMINI_VOICES = {
            "hero": "Orus", "protagonist": "Orus", "male": "Orus", "male_lead": "Orus",
            "sidekick": "Puck", "male_friend": "Puck", "soldier": "Puck", "player": "Fenrir",
            "rival": "Fenrir", "edgy": "Fenrir",
            "mentor": "Charon", "elder": "Charon", "priest": "Charon",
            "villain": "Algenib", "demon_lord": "Algenib",
            "narrator": "Iapetus", "story": "Iapetus", "story_voice": "Iapetus", "narration": "Iapetus",
            "heroine": "Kore", "female": "Kore", "female_lead": "Kore",
            "female_friend": "Aoede", "manager": "Aoede",
            "system": "Zephyr", "system_ai": "Zephyr", "system_voice": "Zephyr", "status": "Zephyr",
            "mascot": "Leda", "child": "Leda",
        }
        if vtype == "system":
            g_voice = "Zephyr"
        elif vtype == "story":
            g_voice = "Iapetus"
        elif char in GEMINI_VOICES:
            g_voice = GEMINI_VOICES[char]
        else:
            g_voice = "Kore" if res_g == "female" else "Orus"

        EMOTION_DIRS = {
            "angry": "Speak in an angry, sharp tone",
            "rage": "Shout with intense fury",
            "shout": "Shout loudly and urgently",
            "scream": "Scream in panic",
            "flustered": "Speak in a flustered, startled, hesitant tone",
            "nervous": "Speak nervously and shakily",
            "scared": "Speak in a terrified, trembling voice",
            "sad": "Speak in a sorrowful, heavy tone",
            "whisper": "Whisper quietly and tensely",
            "excited": "Speak with high energy and excitement",
            "cold": "Speak in a cold, calm, stoic tone",
            "stoic": "Speak in a composed, stoic tone",
            "story": "Narrate in a clear, cinematic documentary tone",
            "system": "Speak in a crisp, robotic system announcement tone",
        }
        direction = EMOTION_DIRS.get(emotion, "Speak naturally with clear emotion")
        if scene_effect == "inner_thought":
            direction += " as an internal monologue"
        prompt_text = f"{direction}: {clean_text}"

        raw_tmp = out_path.parent / f"raw_{out_path.stem}.wav"

        def _call_gemini():
            resp = gemini_client.models.generate_content(
                model=gemini_model,
                contents=prompt_text,
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(
                        voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=g_voice)
                        )
                    ),
                ),
            )
            pcm_bytes = resp.candidates[0].content.parts[0].inline_data.data
            with wave.open(str(raw_tmp), "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(24000)
                wf.writeframes(pcm_bytes)

        for attempt in range(5):
            try:
                if raw_tmp.is_file():
                    raw_tmp.unlink()
                await asyncio.to_thread(_call_gemini)
                if raw_tmp.is_file() and raw_tmp.stat().st_size > 500:
                    break
            except Exception as e:
                err_s = str(e)
                if "PerDay" in err_s or "FreeTier" in err_s:
                    print(f"  [Quota] Daily free-tier limit hit on {gemini_model}: {err_s[:160]}", flush=True)
                    break
                wait_s = 2.0 * (attempt + 1)
                if "429" in err_s or "RESOURCE_EXHAUSTED" in err_s:
                    wait_s = 5.0 * (attempt + 1)
                await asyncio.sleep(wait_s)
    else:
        raw_tmp = out_path.parent / f"raw_{out_path.name}"

        for attempt in range(4):
            try:
                if raw_tmp.is_file():
                    raw_tmp.unlink()
                comm = edge_tts.Communicate(clean_text, voice, rate=final_rate, pitch=final_pitch, volume=final_vol)
                await comm.save(str(raw_tmp))
                if raw_tmp.is_file() and raw_tmp.stat().st_size > 500:
                    break
            except Exception:
                await asyncio.sleep(0.5)

    if not (raw_tmp.is_file() and raw_tmp.stat().st_size > 500):
        return

    # Construct combined audio filter chain: Character/Type + Emotion + Scene Effect
    filter_chain = []
    if char in CHAR_FILTERS:
        filter_chain.append(CHAR_FILTERS[char])
    elif vtype == "system" and "system" in CHAR_FILTERS:
        filter_chain.append(CHAR_FILTERS["system"])
    elif vtype == "story" and "story" in CHAR_FILTERS:
        filter_chain.append(CHAR_FILTERS["story"])

    if provider != "gemini" and emotion in EMOTION_FILTERS:
        filter_chain.append(EMOTION_FILTERS[emotion])
    if scene_effect and scene_effect.lower() in SCENE_EFFECT_FILTERS:
        filter_chain.append(SCENE_EFFECT_FILTERS[scene_effect.lower()])

    if filter_chain:
        af = ",".join(filter_chain)
        await asyncio.to_thread(subprocess.run, ["ffmpeg", "-y", "-i", str(raw_tmp), "-af", af, str(out_path)], capture_output=True)
    else:
        await asyncio.to_thread(subprocess.run, ["ffmpeg", "-y", "-i", str(raw_tmp), str(out_path)], capture_output=True)

    if raw_tmp.is_file():
        try:
            raw_tmp.unlink()
        except Exception:
            pass


async def main():
    ap = argparse.ArgumentParser(description="Multi-character, emotional Neural TTS generator.")
    ap.add_argument("workdir", help="Path to workdir containing storyboard.json")
    ap.add_argument("script", help="Path to JSON file with dialogue script")
    ap.add_argument("--lang", default="th", choices=["th", "en"], help="Voice language (th or en)")
    ap.add_argument("--rate", default="-15%", help="Base pacing rate (default: -15%%)")
    ap.add_argument("--voices-dir", default=None, help="Custom output directory for voice files (default: WORKDIR/voices_{lang})")
    ap.add_argument("--overwrite", action="store_true", default=False, help="Overwrite existing voice files")
    ap.add_argument("--provider", default="edge", choices=["edge", "gemini"], help="TTS provider: edge (default) or gemini (Google AI Studio)")
    ap.add_argument("--gemini-model", default="gemini-3.8-flash-tts", help="Gemini TTS model name")
    a = ap.parse_args()

    gemini_client = None
    if a.provider == "gemini":
        from google import genai
        api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        if not api_key:
            sys.exit("Error: GEMINI_API_KEY environment variable is required for --provider gemini")
        gemini_client = genai.Client(api_key=api_key, http_options={"api_version": "v1beta"})

    wd = Path(a.workdir).resolve()
    script = json.loads(Path(a.script).read_text(encoding="utf-8"))
    voices_dir = Path(a.voices_dir).resolve() if a.voices_dir else (wd / f"voices_{a.lang}")
    voices_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir = wd / f".tmp_{a.lang}"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    results = {}
    sem = asyncio.Semaphore(4 if a.provider == "gemini" else 10)

    async def do_panel_voice(panel_idx, lines):
        async with sem:
            idx = int(panel_idx)
            final_out = voices_dir / f"voice_{idx:03d}.mp3"
            if isinstance(lines, str):
                lines = [{"text": lines, "char": "hero"}]
            elif isinstance(lines, dict):
                lines = [lines]

            if len(lines) == 1:
                await synth_line(lines[0], final_out, a.lang, a.rate, overwrite=a.overwrite, provider=a.provider, gemini_client=gemini_client, gemini_model=a.gemini_model)
            else:
                part_files = []
                for j, line in enumerate(lines):
                    p_out = tmp_dir / f"part_{idx:03d}_{j}.mp3"
                    await synth_line(line, p_out, a.lang, a.rate, overwrite=a.overwrite, provider=a.provider, gemini_client=gemini_client, gemini_model=a.gemini_model)
                    if p_out.is_file() and p_out.stat().st_size > 500:
                        part_files.append(p_out)
                if part_files:
                    filter_inputs = "".join(f"[{i}:a]" for i in range(len(part_files)))
                    fc = f"{filter_inputs}concat=n={len(part_files)}:v=0:a=1[outa]"
                    cmd = ["ffmpeg", "-y"]
                    for p in part_files:
                        cmd.extend(["-i", str(p)])
                    cmd.extend(["-filter_complex", fc, "-map", "[outa]", str(final_out)])
                    subprocess.run(cmd, capture_output=True)

            dur = get_duration(final_out)
            return idx, final_out, dur

    tasks = [do_panel_voice(p_idx, lines) for p_idx, lines in sorted(script.items(), key=lambda x: int(x[0]))]
    voice_results = await asyncio.gather(*tasks)
    for idx, final_out, dur in voice_results:
        results[idx] = (final_out, dur)
        print(f"Panel {idx:03d}: {dur:.2f}s generated")

    # Update storyboard.json
    sb_path = wd / "storyboard.json"
    if sb_path.is_file():
        board = json.loads(sb_path.read_text(encoding="utf-8"))
        try:
            rel_prefix = voices_dir.relative_to(wd).as_posix()
        except ValueError:
            rel_prefix = voices_dir.name

        for p in board.get("panels", []):
            num = int("".join(filter(str.isdigit, p["file"])))
            if num in results:
                v_file, dur = results[num]
                p["duration"] = max(3.0, round(dur + 0.7, 1))
                rel = f"{rel_prefix}/{v_file.name}"
                p["sfx"] = [e for e in p.get("sfx", []) if not ("voice" in e.get("name", ""))]
                p["sfx"].append({"name": rel, "at": 0.25, "gain": 1.0})
        sb_path.write_text(json.dumps(board, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Updated storyboard.json with {len(results)} emotional voice tracks!")


if __name__ == "__main__":
    asyncio.run(main())
