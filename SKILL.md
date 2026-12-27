---
name: yt-vdo
description: "Download authorized YouTube videos locally in 720p, 1080p, 1440p, or 4K using yt-dlp and ffmpeg remuxing with disk-space and codec-safe guards."
---

# yt-vdo

Local, ad-free CLI skill that turns authorized YouTube links into crisp offline videos (up to 4K) by remuxing streams with `yt-dlp` and `ffmpeg` — zero CPU re-encoding.

## Route

| Need | Read |
|---|---|
| Quality, 4K VP9/AV1, and `mkv` vs `mp4` rules | `references/01-mental-model.md` |
| Commands, subtitles, and disk guards | `references/02-execution-runbook.md` |
| Rights, DRM, cookies, and failure handling | `references/03-security-and-edge.md` |

## Commands

```bash
python3 scripts/yt_vdo.py --check-deps
python3 scripts/yt_vdo.py "<URL_OR_ID>" --quality 1080 --dry-run
python3 scripts/yt_vdo.py "<URL_OR_ID>" --quality 1080 --container mp4
python3 scripts/yt_vdo.py "<URL_OR_ID>" --quality 4k --container mkv
python3 scripts/yt_vdo.py "<URL_OR_ID>" --list-formats
```

## Rules

1. Stop on DRM, paywalls, members-only, CAPTCHAs, age/region blocks, or low disk (`< 2 GB` free).
2. Prefer `mkv` for 4K VP9/AV1; use `mp4` for H.264/AAC compatibility.
3. Never collect, store, or print browser cookies or credentials.
4. Verify JSON `status` is `"pass"` and output file exists before reporting success.
5. Run `python3 scripts/validate.py --target . && python3 scripts/run_evals.py --target .` after edits.
