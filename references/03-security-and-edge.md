# yt-vdo Security, Rights, and Edge Handling

## Hard boundaries

- **No DRM / paywall / access bypass:** Stop and report if a video is DRM-protected, members-only, paid, age-gated, region-blocked, or gated by a CAPTCHA/anti-bot check.
- **No cookies or account secrets:** Never read, request, store, or upload browser cookies or credentials.
- **Disk safety:** Refuse downloads when free disk space is below `2 GB`; enforce `--max-filesize` scaled to selected quality.
- **No shell injection:** Explicit YouTube host allowlist, reject control characters and leading `-`, `--` before the URL, `shell=False`.

## Common failures

| Error | Fix |
|---|---|
| Low disk space (`< 2048 MB`) | Free space or pass `--output-dir` on a larger drive. |
| `HTTP 403` / bot check | Update local `yt-dlp` (`yt-dlp -U`). Do not bypass CAPTCHAs. |
| No output file created | Video exceeded `--max-duration-min` or `--max-filesize`. |
