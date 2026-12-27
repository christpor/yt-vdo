---
name: yt-vdo
description: "Download authorized YouTube Shorts and videos locally (720p to 4K) with smart user prompts, auto-sorted folders, and optional Telegram delivery."
---

# yt-vdo

Local, ad-free CLI skill for YouTube Shorts and standard/long videos (up to 4K), using `yt-dlp` + `ffmpeg` remuxing with zero CPU re-encoding.

## Smart intake (agent UX)

- **Only a link given:** call `ask_question` (1 tap per choice) for:
  1. Quality (`1080p` default, `720p`, `4K`) + container (`mp4` phone/Telegram, `mkv` 4K lossless).
  2. Folder (`~/Videos/yt-vdo/shorts/` or `videos/` auto-sort, or custom path).
  3. Send to Telegram (`yes` / `no`, 50 MB Bot API limit)?
- **Preferences already given:** skip questions and run directly.

## Route

| Need | Read |
|---|---|
| Quality, vertical Shorts, and `mkv` vs `mp4` | `references/01-mental-model.md` |
| Commands, subtitles, Telegram, and disk guards | `references/02-execution-runbook.md` |
| Rights, DRM, cookies, and failure handling | `references/03-security-and-edge.md` |

## Commands

```bash
python3 scripts/yt_vdo.py --check-deps
python3 scripts/yt_vdo.py "<URL_OR_ID>" --quality 1080 --dry-run
python3 scripts/yt_vdo.py "<SHORTS_URL>" --quality 1080 --container mp4
python3 scripts/yt_vdo.py "<URL_OR_ID>" --quality 4k --container mkv
python3 scripts/yt_vdo.py "<URL_OR_ID>" --quality 720 --container mp4 --telegram --env-file .env
```

## Rules

1. Stop on DRM, paywalls, members-only, CAPTCHAs, age/region blocks, or low disk (`< 2 GB` free).
2. Never collect, store, or print browser cookies or Telegram tokens.
3. Verify JSON `status` is `"pass"` and output file exists before reporting success.
4. Run `python3 scripts/validate.py --target . && python3 scripts/run_evals.py --target .` after edits.
