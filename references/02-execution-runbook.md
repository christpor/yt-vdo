# yt-vdo Execution Runbook

## Preconditions

- `yt-dlp` and `ffmpeg` installed locally (`python3 scripts/yt_vdo.py --check-deps`).
- At least `2 GB` free disk space on the target drive.
- Authorized YouTube link or 11-character video ID.

## Procedure

1. **Preview** (verifies URL, selector, and free disk space):
   ```bash
   python3 scripts/yt_vdo.py "<URL_OR_ID>" --quality 1080 --dry-run
   ```
2. **Download**:
   ```bash
   python3 scripts/yt_vdo.py "<URL_OR_ID>" --quality 1080 --container mp4
   python3 scripts/yt_vdo.py "<URL_OR_ID>" --quality 4k --container mkv
   ```
3. **Verify JSON output**: expect `"status": "pass"`, non-zero `size_bytes`, and `media.width` / `media.height` from `ffprobe`.

## Defaults

- `--quality 1080` (`--max-filesize 800M`)
- `--quality 4k` (`--max-filesize 2G`)
- `--max-duration-min 20`
- `--output-dir ~/Videos/yt-vdo`
