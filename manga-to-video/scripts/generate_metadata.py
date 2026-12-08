#!/usr/bin/env python3
"""Generate YouTube and YouTube Shorts metadata with Google Trends Mining & 450-Character Tag Maximizer.

Schema:
[
  {
    "title": "...",
    "description": "...",
    "tags": ["tag1", "tag2", ...],
    "tags_string": "tag1, tag2, ...",
    "tags_char_count": 497,
    "google_trends_detected": 25
  }
]

Usage:
  # Master compilation metadata with live Google Trends extraction
  python generate_metadata.py --series "Hero Killer" --mode master -o youtube_metadata.json

  # YouTube Shorts metadata with live Google Trends extraction
  python generate_metadata.py --series "Hero Killer" --mode shorts --count 20 -o youtube_shorts_metadata.json

  # Disable online trends if running offline
  python generate_metadata.py --series "Hero Killer" --no-trends -o youtube_metadata.json
"""
import argparse
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path


def format_timestamp(seconds: float) -> str:
    secs = int(seconds)
    hours = secs // 3600
    mins = (secs % 3600) // 60
    rem_secs = secs % 60
    if hours > 0:
        return f"{hours:02d}:{mins:02d}:{rem_secs:02d}"
    return f"{mins:02d}:{rem_secs:02d}"


def fetch_google_trends(series_name, max_results=35):
    """
    Mine real-time trending search queries from Google Trends (Top & Rising queries via pytrends)
    and Google Search Autocomplete specifically for this manga / webtoon title.
    """
    trend_tags = []

    # 1. Official Google Trends (Pytrends) - Top & Rising Queries
    try:
        from pytrends.request import TrendReq
        pt = TrendReq(hl="en-US", tz=360, timeout=(5, 10))
        pt.build_payload([series_name], timeframe="today 12-m")
        rq = pt.related_queries().get(series_name, {})
        for q_type in ["rising", "top"]:
            df = rq.get(q_type)
            if df is not None and not df.empty:
                for q in df["query"].tolist():
                    clean_q = str(q).strip()
                    if 2 < len(clean_q) <= 40:
                        trend_tags.append(clean_q.title())
    except Exception:
        pass

    # 2. Live Google Search & YouTube Suggestions
    seeds = [
        series_name,
        f"{series_name} manhwa",
        f"{series_name} recap",
        f"{series_name} webtoon",
        f"{series_name} edit"
    ]
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    for seed in seeds:
        url = "https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&q=" + urllib.parse.quote(seed)
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=4) as r:
                data = json.loads(r.read().decode("utf-8"))
                if len(data) > 1 and isinstance(data[1], list):
                    for item in data[1]:
                        cleaned = str(item).strip()
                        if 3 < len(cleaned) <= 40:
                            trend_tags.append(cleaned.title())
        except Exception:
            pass

    seen = set()
    unique_trends = []
    for t in trend_tags:
        clean = t.strip()
        if clean and clean.lower() not in seen and clean.lower() != series_name.lower():
            seen.add(clean.lower())
            unique_trends.append(clean)
            if len(unique_trends) >= max_results:
                break

    return unique_trends


def build_optimized_tags(series_name, episode_num=None, mode="master", extra_tags=None,
                         max_char_limit=450, use_google_trends=True):
    """
    Generate and pack SEO tags prioritizing live Google Trends queries for this manga,
    saturating up to the 450-character limit (averaging 430-450 characters).
    """
    candidates = []

    # 1. Exact Series Name & Episode Anchor Tags
    candidates.append(series_name)
    if episode_num is not None:
        candidates.append(f"{series_name} Episode {episode_num}")
        candidates.append(f"{series_name} Ep {episode_num}")
    candidates.append(f"{series_name} Full Recap")
    candidates.append(f"{series_name} Recap")
    candidates.append(f"{series_name} Manhwa")
    candidates.append(f"{series_name} Webtoon")

    # 2. Google Trends Top & Rising Queries
    google_trends = []
    if use_google_trends:
        try:
            google_trends = fetch_google_trends(series_name)
            for trend in google_trends:
                if trend not in candidates:
                    candidates.append(trend)
        except Exception as e:
            print(f"[Notice] Google Trends lookups skipped: {e}", file=sys.stderr)

    # 3. Format & Mode Specific Keywords
    if mode == "shorts":
        candidates.extend([
            "Shorts",
            "#Shorts",
            "YouTube Shorts",
            "Manhwa Shorts",
            "Webtoon Shorts",
            "Anime Shorts",
            "Shorts Feed",
            "Viral Shorts",
            "Manhwa Edit",
            "Anime Edit",
            "Epic Moments"
        ])
    else:
        candidates.extend([
            "Full Manhwa Recap",
            "Manga Full Movie",
            "Webtoon Full Story",
            "Season Recap",
            "Full Comic Recap"
        ])

    # 4. User Supplied Extra Tags
    if extra_tags:
        for t in extra_tags:
            if t not in candidates:
                candidates.insert(len(candidates) // 2, t)

    # 5. High-Traffic Evergreen Discovery Keywords
    high_traffic_keywords = [
        "Manhwa Recap",
        "Webtoon Recap",
        "Manga Recap",
        "Anime Recap",
        "Action Manhwa",
        "Motion Comic",
        "Manhwa Full Video",
        "English Voice Comic",
        "Best Action Manhwa",
        "Overpowered MC",
        "Badass MC",
        "Fantasy Manhwa",
        "Top Webtoon",
        "Manhwa Recommendation",
        "Webtoon Animation",
        "Comics Explained",
        "Comic Recap",
        "Manhwa Summary",
        "Webtoon Dub",
        "Manhwa Dub",
        "English Dubbed Manhwa",
        "Animated Manhwa",
        "Epic Manhwa Fights",
        "Manhwa to Read",
        "Dark Fantasy Manhwa",
        "Superhero Webtoon",
        "Revenge Manhwa"
    ]
    candidates.extend(high_traffic_keywords)

    # Deduplicate preserving Google Trends priority order
    seen = set()
    unique_candidates = []
    for c in candidates:
        clean = c.strip()
        if clean and clean.lower() not in seen:
            seen.add(clean.lower())
            unique_candidates.append(clean)

    # Pack tags up to max_char_limit (character count of comma-separated string)
    selected_tags = []
    current_length = 0

    for tag in unique_candidates:
        needed = len(tag) + (2 if selected_tags else 0)
        if current_length + needed <= max_char_limit:
            selected_tags.append(tag)
            current_length += needed

    return selected_tags, google_trends


def build_default_master_entry(series_name, timestamps=None, webtoon_url=None, cast_info=None,
                               custom_title=None, custom_desc=None, extra_tags=None, tag_limit=450,
                               use_google_trends=True):
    if not custom_title:
        title = f"{series_name} [Full Season Recap] | English Manga Voice Comic"
    else:
        title = custom_title

    desc_lines = []
    if custom_desc:
        desc_lines.append(custom_desc)
    else:
        desc_lines.append(f"Watch the complete voiced story of {series_name} in this full English motion comic compilation!")

    if timestamps:
        desc_lines.append("\nTimestamps:")
        for ts in timestamps:
            desc_lines.append(ts)

    if webtoon_url:
        desc_lines.append(f"\nOriginal Webtoon:\n- Webtoon: {webtoon_url}")

    if cast_info:
        desc_lines.append("\nVoice Acting Cast:")
        if isinstance(cast_info, list):
            for c in cast_info:
                desc_lines.append(f"- {c}")
        elif isinstance(cast_info, dict):
            for role, actor in cast_info.items():
                desc_lines.append(f"- {role}: {actor}")
        else:
            desc_lines.append(str(cast_info))

    desc_lines.append("\nDon't forget to like, comment, and subscribe for future chapters and episodes!")
    description = "\n".join(desc_lines)

    tags, google_trends = build_optimized_tags(
        series_name,
        mode="master",
        extra_tags=extra_tags,
        max_char_limit=tag_limit,
        use_google_trends=use_google_trends
    )
    tags_string = ", ".join(tags)

    return {
        "title": title,
        "description": description,
        "tags": tags,
        "tags_string": tags_string,
        "tags_char_count": len(tags_string),
        "google_trends_detected": len(google_trends)
    }


def build_shorts_metadata(series_name, count=20, hooks=None, webtoon_url=None, extra_tags=None,
                          tag_limit=450, use_google_trends=True):
    default_hooks = [
        ("When Heroes Become The Real Monsters! 💀", "Heroes murdered innocent hostages for fun... so she became their Grim Reaper!"),
        ("She Confronts a Corrupt Hero! ⚡", "Ihwa corners the corrupt hero. No begging, no mercy, and no second chances!"),
        ("Training With the One-Eyed Master! ⚔️", "Brutal training pushes her past all human limits to forge an unstoppable weapon."),
        ("The Hero Clan Discovers the Body! 🚨", "An entire city district is paralyzed in shock as the news breaks of the assassination!"),
        ("Ambushed in the Dark Alley! 🩸", "Corrupt enforcers thought she was just an easy target. They learned the truth too late!"),
        ("She Shreds Through Clan Enforcers! 💥", "Zero hesitation, pure lethal sword technique deleting an entire squad in seconds!"),
        ("Cold Steel and Blinding Speed! ⚔️", "Reflexes and combat instincts push past the realm of mortals in this high-octane duel!"),
        ("When the Hunter Becomes the Hunted! 😱", "The pursuers realized too late... she was leading them straight into an execution zone!"),
        ("Enter the Villain Association! 🕶️", "The underworld syndicates begin taking notice as her name spreads through the shadows."),
        ("Infiltrating Behind Enemy Lines! 🏰", "Ghosting past perimeter turrets and heavy sensors—stealth infiltration at its finest!"),
        ("Special Clan Enforcer Unleashed! 🔥", "A terrifying high-tier hero capable of leveling city blocks is dispatched!"),
        ("Zero Mercy for Fake Heroes! 💀", "Faced with overwhelming raw power, she strikes where it hurts most without blinking!"),
        ("Pushed to the Brink, Still Standing! 🩸", "Her blade is chipped and body battered, but her vengeance burns hotter than ever!"),
        ("Targeting the Clan's Elite! 🎯", "The untouchable high-rankers just found out their names are next on the hit list!"),
        ("The Dirty Truth Behind Hero Society! 📜", "Classified files reveal the horrifying truth behind the entire superhero world!"),
        ("City-Wide Martial Law Declared! 🚨", "Sirens echoing through the skyscrapers as the entire military police mobilizes!"),
        ("Epic Showdown in the Rain! 🌧️⚔️", "Rain pouring down over neon-lit asphalt as lethal blades clash in a dance of death!"),
        ("Surpassing All Mortal Limits! ⚡", "The ancient secret sword style awakens in full force, carving through superhuman armor!"),
        ("The Climax of Pure Vengeance! 💥", "One singular strike to settle a blood debt that started it all. No surrender!"),
        ("The Legend of the Hero Killer Begins! 👑", "From a lone survivor in the shadows to the supreme predator heroes fear most!")
    ]

    results = []

    for i in range(count):
        idx = i % len(default_hooks)
        hook_title, hook_desc = default_hooks[idx]
        if hooks and i < len(hooks):
            hook_title, hook_desc = hooks[i]

        title = f"{hook_title} #Shorts"
        desc_lines = [
            f"{hook_desc}\n",
            "🎬 Watch the full episode compilation on our channel!",
            f"Series: {series_name}"
        ]
        if webtoon_url:
            desc_lines.append(f"Webtoon: {webtoon_url}")
        desc_lines.append("\n#Shorts #ManhwaRecap #MangaRecap #Webtoon #AnimeRecap #ActionManhwa")
        description = "\n".join(desc_lines)

        tags, google_trends = build_optimized_tags(
            series_name,
            episode_num=i+1,
            mode="shorts",
            extra_tags=extra_tags,
            max_char_limit=tag_limit,
            use_google_trends=use_google_trends
        )
        tags_string = ", ".join(tags)

        results.append({
            "short_index": i + 1,
            "episode": i + 1,
            "title": title,
            "description": description,
            "tags": tags,
            "tags_string": tags_string,
            "tags_char_count": len(tags_string),
            "google_trends_detected": len(google_trends)
        })

    return results


def main():
    ap = argparse.ArgumentParser(description="Generate YouTube metadata with Google Trends Mining & 450-char tag optimization.")
    ap.add_argument("--series", required=True, help="Series / Webtoon title (e.g. 'Hero Killer')")
    ap.add_argument("--mode", choices=["master", "shorts", "episodes", "full"], default="full", help="Metadata mode to produce")
    ap.add_argument("-o", "--out", default="youtube_metadata.json", help="Output JSON file path")
    ap.add_argument("--count", type=int, default=20, help="Number of shorts if mode=shorts (default: 20)")
    ap.add_argument("--webtoon-url", default=None, help="Link to official webtoon or source")
    ap.add_argument("--title", default=None, help="Custom master video title")
    ap.add_argument("--desc", default=None, help="Custom master description synopsis")
    ap.add_argument("--tags", nargs="*", default=None, help="Extra tags to include")
    ap.add_argument("--tag-limit", type=int, default=450, help="Max character limit for YouTube tags (default: 450)")
    ap.add_argument("--no-trends", dest="trends", action="store_false", default=True, help="Disable Google Trends mining")
    ap.add_argument("--timestamps-file", default=None, help="Path to text file containing timestamps (one per line)")
    ap.add_argument("--episodes-json", default=None, help="Path to episodes JSON data for per-episode metadata")
    args = ap.parse_args()

    timestamps = []
    if args.timestamps_file and os.path.exists(args.timestamps_file):
        with open(args.timestamps_file, "r", encoding="utf-8") as f:
            timestamps = [line.strip() for line in f if line.strip()]

    output_data = []

    if args.mode in ("master", "full"):
        master_obj = build_default_master_entry(
            series_name=args.series,
            timestamps=timestamps,
            webtoon_url=args.webtoon_url,
            custom_title=args.title,
            custom_desc=args.desc,
            extra_tags=args.tags,
            tag_limit=args.tag_limit,
            use_google_trends=args.trends
        )
        output_data.append(master_obj)

    if args.mode in ("episodes", "full") and args.episodes_json and os.path.exists(args.episodes_json):
        with open(args.episodes_json, "r", encoding="utf-8") as f:
            ep_list = json.load(f)
            for ep in ep_list:
                ep_num = ep.get("ep", 1)
                ep_name = ep.get("name", f"Episode {ep_num}")
                ep_synopsis = ep.get("synopsis", "")
                
                ep_tags, _ = build_optimized_tags(
                    args.series,
                    episode_num=ep_num,
                    mode="episode",
                    extra_tags=args.tags,
                    max_char_limit=args.tag_limit,
                    use_google_trends=args.trends
                )
                ep_tags_str = ", ".join(ep_tags)

                ep_title = f"Episode {ep_num}: {ep_name} | {args.series} (English Voice Comic)"
                ep_desc = f"{ep_synopsis}\n\nSeries: {args.series}\n"
                if args.webtoon_url:
                    ep_desc += f"Read on WEBTOON: {args.webtoon_url}\n"
                ep_desc += "\nSubscribe and click the bell for the next episode!"

                output_data.append({
                    "title": ep_title,
                    "description": ep_desc,
                    "tags": ep_tags,
                    "tags_string": ep_tags_str,
                    "tags_char_count": len(ep_tags_str)
                })

    if args.mode == "shorts":
        output_data = build_shorts_metadata(
            series_name=args.series,
            count=args.count,
            webtoon_url=args.webtoon_url,
            extra_tags=args.tags,
            tag_limit=args.tag_limit,
            use_google_trends=args.trends
        )

    out_file = Path(args.out)
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)

    print(f"[OK] Generated {len(output_data)} metadata entries into {out_file.resolve()} (Tags max: {args.tag_limit} chars, Google Trends: {args.trends})")


if __name__ == "__main__":
    main()
