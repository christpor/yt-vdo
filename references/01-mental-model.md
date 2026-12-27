# yt-vdo Mental Model: 4K Quality & Containers

YouTube stores HD and 4K video and audio as separate adaptive streams. `yt-dlp` fetches both and `ffmpeg` remuxes them into one file without CPU re-encoding.

| Container | Best Codec Pair | Max Quality | Compatibility |
|---|---|---|---|
| `mkv` (default) | VP9 / AV1 + Opus | Up to 4K / HDR | VLC, mpv, modern Linux/Windows players |
| `mp4` | H.264 (`avc1`) + M4A (`aac`) | Usually 1080p (sometimes 4K) | iPhone, Android, QuickTime, video editors |

## Rules of thumb

- Prefer `1080p` by default to keep file sizes reasonable on small SSDs.
- Use `4k` + `mkv` when you want sharp archival quality without re-encoding.
- Use `1080` + `mp4` when sending to a phone or dropping into an editor.
