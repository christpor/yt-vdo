![yt-vdo banner](assets/banner.webp)

# yt-vdo

Paste a YouTube video or Short link. Get a crisp offline video — up to 4K — organized cleanly on your computer.

No ads. No slow re-encoding. No bloated web converters.

## Just ask your agent

- **Paste just a link:** your agent gives you simple tap-to-pick options for **quality** (`720p` / `1080p` / `4K`), **folder**, and **Telegram**.
- **Tell it what you want upfront:** it skips the questions and runs right away.
  - *"Download this Short in 1080p mp4 and send to my Telegram"*
  - *"Save this video in 4K mkv"*
  - *"Put this in my Movies folder with English subtitles"*

## What you get

- **Shorts & long videos:** Keeps vertical Shorts (`1080x1920`) sharp instead of downgrading them.
- **Up to 4K, zero re-encoding:** Merges video + audio with `ffmpeg` in seconds.
- **Auto-organized folders:** Saves into `~/Videos/yt-vdo/shorts/` and `~/Videos/yt-vdo/videos/` (or any folder you pick).
- **Optional Telegram delivery:** Sends playable video (`supports_streaming=true`) within Telegram's 50 MB Bot API limit.
- **Safe on your laptop:** Checks free disk space first (`>= 2 GB` free) and caps file sizes by default.

## Setup

You only need `python3`, `yt-dlp`, and `ffmpeg` installed.

```bash
# Ubuntu / Debian
sudo apt install ffmpeg python3 && python3 -m pip install -U yt-dlp

# macOS
brew install ffmpeg yt-dlp python3
```

<details>
<summary>For developers (manual CLI, Telegram .env, and tests)</summary>

```bash
# Check local tools
python3 scripts/yt_vdo.py --check-deps

# Preview command + auto folder + free disk check
python3 scripts/yt_vdo.py "https://www.youtube.com/shorts/<ID>" --quality 1080 --dry-run

# List available resolutions/codecs
python3 scripts/yt_vdo.py "https://youtu.be/<VIDEO_ID>" --list-formats

# 1080p MP4 (phone / QuickTime / editor / Telegram friendly)
python3 scripts/yt_vdo.py "https://youtu.be/<VIDEO_ID>" --quality 1080 --container mp4

# 4K MKV (lossless VP9/AV1 remux)
python3 scripts/yt_vdo.py "https://youtu.be/<VIDEO_ID>" --quality 4k --container mkv

# Optional Telegram delivery (copy .env.example to .env first; 50 MB limit)
cp .env.example .env
python3 scripts/yt_vdo.py "https://www.youtube.com/shorts/<ID>" --quality 720 --container mp4 --telegram --env-file .env

# Run validator, evals, and unit tests
python3 scripts/validate.py --target .
python3 scripts/run_evals.py --target .
python3 -m unittest evals/test_functional.py -v
```

</details>

## Docs

- [SKILL.md](SKILL.md) — Compact agent router + smart `ask_question` flow
- [references/01-mental-model.md](references/01-mental-model.md) — Shorts, 4K, and `mkv` vs `mp4`
- [references/02-execution-runbook.md](references/02-execution-runbook.md) — Step-by-step usage
- [references/03-security-and-edge.md](references/03-security-and-edge.md) — Safety limits and error handling

## Rights notice

Use `yt-vdo` only for content you own, Creative Commons videos, or links you have permission to save for offline personal viewing. It does not bypass DRM, paywalls, members-only streams, or anti-bot checks.

## License

[MIT](LICENSE)
