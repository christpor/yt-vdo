![yt-vdo banner](assets/banner.webp)

# yt-vdo

Paste a YouTube link. Get a crisp offline video — up to 4K — on your computer.

No ads. No slow re-encoding. No bloated web converters.

## Just ask your agent

Once `yt-vdo` is installed in your AI coding agent, just talk to it naturally:

- *"Download this video in 1080p mp4: `https://youtu.be/<VIDEO_ID>`"*
- *"Save this video in 4K mkv"*
- *"Show me what resolutions are available before downloading"*
- *"Grab this video with English subtitles"*

## What you get

- **Up to 4K, zero re-encoding:** Downloads video and audio separately and merges them cleanly with `ffmpeg` in seconds.
- **Smart containers:** Uses `mkv` for lossless 4K VP9/AV1, and `mp4` (H.264/AAC) when you need phone or editor compatibility.
- **Safe on your laptop:** Checks free disk space first (stops below 2 GB free) and caps file sizes by default.
- **100% local & private:** Runs directly on your computer with `yt-dlp` and `ffmpeg`.

## Setup

You only need `python3`, `yt-dlp`, and `ffmpeg` installed.

```bash
# Ubuntu / Debian
sudo apt install ffmpeg python3 && python3 -m pip install -U yt-dlp

# macOS
brew install ffmpeg yt-dlp python3
```

<details>
<summary>For developers (manual CLI and tests)</summary>

```bash
# Check local tools
python3 scripts/yt_vdo.py --check-deps

# Preview command + free disk check without downloading
python3 scripts/yt_vdo.py "https://youtu.be/<VIDEO_ID>" --quality 4k --dry-run

# List available resolutions/codecs
python3 scripts/yt_vdo.py "https://youtu.be/<VIDEO_ID>" --list-formats

# 1080p MP4 (phone / QuickTime / editor friendly)
python3 scripts/yt_vdo.py "https://youtu.be/<VIDEO_ID>" --quality 1080 --container mp4

# 4K MKV (lossless VP9/AV1 remux)
python3 scripts/yt_vdo.py "https://youtu.be/<VIDEO_ID>" --quality 4k --container mkv

# Embed English subtitles
python3 scripts/yt_vdo.py "https://youtu.be/<VIDEO_ID>" --quality 1080 --subtitles

# Run validator, evals, and unit tests
python3 scripts/validate.py --target .
python3 scripts/run_evals.py --target .
python3 -m unittest evals/test_functional.py -v
```

</details>

## Docs

- [SKILL.md](SKILL.md) — Compact agent router
- [references/01-mental-model.md](references/01-mental-model.md) — Why `mkv` beats `mp4` for 4K
- [references/02-execution-runbook.md](references/02-execution-runbook.md) — Step-by-step usage
- [references/03-security-and-edge.md](references/03-security-and-edge.md) — Safety limits and error handling

## Rights notice

Use `yt-vdo` only for content you own, Creative Commons videos, or links you have permission to save for offline personal viewing. It does not bypass DRM, paywalls, members-only streams, or anti-bot checks.

## License

[MIT](LICENSE)
