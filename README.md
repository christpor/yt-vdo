<p align="center">
  <img src="assets/banner.webp" width="760" alt="yt-vdo banner">
</p>

# yt-vdo

Paste a YouTube video or Short link. Get a crisp offline video — up to 4K — saved neatly on your computer.

When you drop only a link, your AI agent gives you tap-to-pick options for quality (`720p` / `1080p` / `4K`), folder, and Telegram. If you already tell it what you want, it skips the questions and runs right away.

## Setup (30 seconds)

<details>
<summary>Add to your AI agent (Linux / macOS / Windows)</summary>

```bash
# Linux / macOS
git clone https://github.com/christpor/yt-vdo.git ~/.agents/skills/yt-vdo

# Windows (PowerShell)
git clone https://github.com/christpor/yt-vdo.git "$env:USERPROFILE\.agents\skills\yt-vdo"
```

</details>

<details>
<summary>Install local requirements (Linux / macOS / Windows)</summary>

```bash
# Ubuntu / Debian
sudo apt install ffmpeg python3 && python3 -m pip install -U yt-dlp

# macOS
brew install ffmpeg yt-dlp python3

# Windows (PowerShell) — reopen terminal after install so PATH updates
winget install --id Python.Python.3.12 -e
winget install --id yt-dlp.yt-dlp -e; winget install --id Gyan.FFmpeg -e
```

</details>

<details>
<summary>Optional: Telegram delivery (.env)</summary>

```bash
cp .env.example .env
# Add TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID (never commit .env)
```

</details>

**Run:** Paste a YouTube or Shorts link to your agent, or ask *"Download this Short in 1080p mp4 and send to my Telegram"*.

## Why This Exists

1. **Vertical Shorts get downgraded** -> `scripts/yt_vdo.py` detects `/shorts/` links and filters by `width<=H`, keeping `1080x1920` Shorts sharp.
2. **4K breaks in MP4 or re-encodes slowly** -> Defaults to `mkv` for lossless VP9/AV1 remuxing via `ffmpeg`, and uses `avc1` + `m4a` when `--container mp4` is requested.
3. **Downloads scatter everywhere or fill disk** -> Auto-sorts into `~/Videos/yt-vdo/shorts/` and `~/Videos/yt-vdo/videos/`, refuses to run under 2 GB free disk, and caps file sizes by quality.
4. **Too many flags to remember** -> `SKILL.md` guides agents to ask simple tap-to-pick questions only when preferences are missing.

## Reference

- [SKILL.md](./SKILL.md) — Compact agent router and smart prompt flow
- [scripts/yt_vdo.py](./scripts/yt_vdo.py) — Local downloader (`--quality`, `--container`, `--output-dir`, `--telegram`, `--subtitles`, `--list-formats`, `--dry-run`, `--check-deps`)
- [references/01-mental-model.md](./references/01-mental-model.md) — Shorts, 4K, and `mkv` vs `mp4`
- [references/02-execution-runbook.md](./references/02-execution-runbook.md) — Step-by-step usage and defaults
- [references/03-security-and-edge.md](./references/03-security-and-edge.md) — Rights, disk guard, and failure handling
- [evals/test_functional.py](./evals/test_functional.py) — Offline unit test suite

<details>
<summary>For developers (manual CLI and checks)</summary>

On Windows, use `python` (or `py -3`) instead of `python3`.

```bash
python3 scripts/yt_vdo.py --check-deps
python3 scripts/yt_vdo.py "https://www.youtube.com/shorts/<ID>" --quality 1080 --dry-run
python3 scripts/yt_vdo.py "https://youtu.be/<VIDEO_ID>" --quality 4k --container mkv
python3 scripts/yt_vdo.py "https://youtu.be/<VIDEO_ID>" --quality 720 --container mp4 --telegram --env-file .env
python3 scripts/validate.py --target . && python3 scripts/run_evals.py --target .
python3 -m unittest evals/test_functional.py -v
```

</details>

## Rights notice

Use `yt-vdo` only for content you own, Creative Commons videos, or links you have permission to save for offline personal viewing. It does not bypass DRM, paywalls, members-only streams, or anti-bot checks.

## License

[MIT](./LICENSE)
