#!/usr/bin/env python3
"""Deterministic local YouTube-to-video CLI for the yt-vdo skill.

Uses local yt-dlp and ffmpeg stream remuxing (zero shell=True, zero CPU
re-encoding, disk-space and codec-safe container guards, structured JSON).
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
ALLOWED_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "youtu.be",
}
DEFAULT_OUTPUT_DIR = Path.home() / "Videos" / "yt-vdo"
QUALITY_HEIGHTS = {
    "720": 720,
    "1080": 1080,
    "1440": 1440,
    "4k": 2160,
    "best": None,
}
DEFAULT_MAX_FILESIZE = {
    "720": "400M",
    "1080": "800M",
    "1440": "1500M",
    "4k": "2G",
    "best": "2G",
}
MIN_FREE_DISK_BYTES = 2 * 1024 * 1024 * 1024  # 2 GB safety floor
VALID_CONTAINERS = ("mkv", "mp4")


def extract_video_id(raw: str) -> str:
    """Validate and extract a canonical 11-character YouTube video ID."""
    value = raw.strip()
    if not value:
        raise ValueError("Empty YouTube URL or video ID.")
    if any(ch in value for ch in ("\n", "\r", "\x00")):
        raise ValueError("Input contains illegal control characters.")
    if value.startswith("-"):
        raise ValueError("Input must not start with '-'.")

    if VIDEO_ID_RE.fullmatch(value):
        return value

    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"Unsupported URL scheme: {parsed.scheme or 'none'}")

    host = (parsed.hostname or "").lower()
    if host not in ALLOWED_HOSTS:
        raise ValueError(f"Unsupported host: {host}. Only YouTube URLs are allowed.")

    candidate = ""
    if host == "youtu.be":
        candidate = parsed.path.lstrip("/").split("/", 1)[0]
    elif parsed.path == "/watch":
        candidate = parse_qs(parsed.query).get("v", [""])[0]
    elif parsed.path.startswith("/shorts/") or parsed.path.startswith("/embed/"):
        parts = [p for p in parsed.path.split("/") if p]
        if len(parts) >= 2:
            candidate = parts[1]

    if not VIDEO_ID_RE.fullmatch(candidate):
        raise ValueError("Could not extract a valid 11-character YouTube video ID.")
    return candidate


def canonical_url(video_id: str) -> str:
    return f"https://www.youtube.com/watch?v={video_id}"


def format_selector(quality: str, container: str) -> str:
    """Build a codec-safe yt-dlp format selector."""
    if quality not in QUALITY_HEIGHTS:
        raise ValueError(f"Unsupported quality '{quality}'. Choose from {tuple(QUALITY_HEIGHTS)}.")
    if container not in VALID_CONTAINERS:
        raise ValueError(f"Unsupported container '{container}'. Choose from {VALID_CONTAINERS}.")

    height = QUALITY_HEIGHTS[quality]
    h_filter = f"[height<={height}]" if height is not None else ""

    if container == "mp4":
        # Prefer H.264 + M4A for broad phone/QuickTime/editor compatibility.
        return (
            f"bestvideo[vcodec^=avc1]{h_filter}+bestaudio[ext=m4a]/"
            f"bestvideo{h_filter}+bestaudio[ext=m4a]/"
            f"best[ext=mp4]{h_filter}/best{h_filter}"
        )
    # MKV safely holds VP9/AV1 4K + Opus with zero re-encoding.
    return f"bestvideo{h_filter}+bestaudio/best{h_filter}"


def check_free_disk(target_dir: Path, min_bytes: int = MIN_FREE_DISK_BYTES) -> tuple[bool, int]:
    """Return (ok, free_bytes) checking the nearest existing ancestor directory."""
    probe = target_dir
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    usage = shutil.disk_usage(probe)
    return usage.free >= min_bytes, usage.free


def check_dependencies() -> dict[str, Any]:
    """Inspect local yt-dlp and ffmpeg availability and versions."""
    deps: dict[str, Any] = {}
    for binary in ("yt-dlp", "ffmpeg", "ffprobe"):
        path = shutil.which(binary)
        if not path:
            deps[binary] = {"available": False, "path": None, "version": None}
            continue
        version_flag = "--version" if binary == "yt-dlp" else "-version"
        try:
            proc = subprocess.run(
                [path, version_flag],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            first_line = (proc.stdout or proc.stderr).splitlines()[0].strip()
        except Exception as exc:  # pragma: no cover - defensive
            first_line = f"error: {exc}"
        deps[binary] = {"available": True, "path": path, "version": first_line}

    all_ok = deps["yt-dlp"]["available"] and deps["ffmpeg"]["available"]
    return {
        "status": "pass" if all_ok else "fail",
        "dependencies": deps,
    }


def build_command(
    video_id: str,
    quality: str,
    container: str,
    output_dir: Path,
    max_duration_min: int = 20,
    max_filesize: str | None = None,
    subtitles: bool = False,
    ytdlp_bin: str = "yt-dlp",
) -> list[str]:
    """Build a safe, deterministic yt-dlp argument list."""
    if max_duration_min <= 0:
        raise ValueError("max_duration_min must be a positive integer.")

    selector = format_selector(quality, container)
    size_cap = max_filesize or DEFAULT_MAX_FILESIZE[quality]
    output_template = str(output_dir / "%(title)s [%(id)s].%(ext)s")

    cmd = [
        ytdlp_bin,
        "--no-playlist",
        "--restrict-filenames",
        "--no-progress",
        "--match-filter",
        f"duration <= {max_duration_min * 60}",
        "--max-filesize",
        size_cap,
        "-f",
        selector,
        "--merge-output-format",
        container,
        "--embed-metadata",
        "--print",
        "after_move:filepath",
        "-o",
        output_template,
    ]
    if subtitles:
        cmd.extend(["--write-subs", "--write-auto-subs", "--sub-langs", "en.*", "--embed-subs"])

    cmd.extend(["--", canonical_url(video_id)])
    return cmd


def probe_video(video_path: Path) -> dict[str, Any]:
    """Inspect output video stream metadata via ffprobe when available."""
    ffprobe_bin = shutil.which("ffprobe")
    if not ffprobe_bin:
        return {}
    proc = subprocess.run(
        [
            ffprobe_bin,
            "-v",
            "error",
            "-show_entries",
            "stream=codec_type,codec_name,width,height:format=duration",
            "-of",
            "json",
            str(video_path),
        ],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    try:
        data = json.loads(proc.stdout or "{}")
    except json.JSONDecodeError:
        return {}
    streams = data.get("streams", [])
    v_stream = next((s for s in streams if s.get("codec_type") == "video"), {})
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), {})
    return {
        "width": v_stream.get("width"),
        "height": v_stream.get("height"),
        "video_codec": v_stream.get("codec_name"),
        "audio_codec": a_stream.get("codec_name"),
        "duration_sec": int(float(data.get("format", {}).get("duration", 0) or 0)),
    }


def emit_json(payload: dict[str, Any], exit_code: int = 0) -> int:
    print(json.dumps(payload, ensure_ascii=False))
    return exit_code


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="yt_vdo.py",
        description="Download authorized YouTube videos locally (up to 4K) via remuxing.",
    )
    parser.add_argument(
        "url_or_id",
        nargs="?",
        help="YouTube URL or 11-character video ID.",
    )
    parser.add_argument(
        "--quality",
        choices=tuple(QUALITY_HEIGHTS),
        default="1080",
        help="Max video height: 720, 1080 (default), 1440, 4k (2160), or best.",
    )
    parser.add_argument(
        "--container",
        choices=VALID_CONTAINERS,
        default="mkv",
        help="Output container: mkv (default, best for 4K VP9/AV1) or mp4 (H.264/AAC).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Destination folder (default: ~/Videos/yt-vdo).",
    )
    parser.add_argument(
        "--max-duration-min",
        type=int,
        default=20,
        help="Skip videos longer than this many minutes (default: 20).",
    )
    parser.add_argument(
        "--max-filesize",
        default=None,
        help="Optional yt-dlp filesize cap (default scales with quality, 2G max for 4k).",
    )
    parser.add_argument(
        "--subtitles",
        action="store_true",
        help="Embed English subtitles when available.",
    )
    parser.add_argument(
        "--timeout-sec",
        type=int,
        default=300,
        help="Subprocess timeout in seconds (default: 300).",
    )
    parser.add_argument(
        "--list-formats",
        action="store_true",
        help="List available YouTube formats without downloading.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the validated command as JSON without downloading.",
    )
    parser.add_argument(
        "--check-deps",
        action="store_true",
        help="Verify local yt-dlp, ffmpeg, and ffprobe availability and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    if args.check_deps:
        report = check_dependencies()
        return emit_json(report, exit_code=0 if report["status"] == "pass" else 1)

    if not args.url_or_id:
        return emit_json(
            {"status": "fail", "error": "Missing required url_or_id argument."},
            exit_code=2,
        )

    try:
        video_id = extract_video_id(args.url_or_id)
        output_dir = args.output_dir.expanduser().resolve()
        cmd = build_command(
            video_id=video_id,
            quality=args.quality,
            container=args.container,
            output_dir=output_dir,
            max_duration_min=args.max_duration_min,
            max_filesize=args.max_filesize,
            subtitles=args.subtitles,
        )
    except ValueError as exc:
        return emit_json({"status": "fail", "error": str(exc)}, exit_code=2)

    if args.list_formats:
        ytdlp_path = shutil.which("yt-dlp")
        if not ytdlp_path:
            return emit_json({"status": "fail", "error": "yt-dlp not found."}, exit_code=1)
        proc = subprocess.run(
            [ytdlp_path, "--no-playlist", "-F", "--", canonical_url(video_id)],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        return emit_json(
            {
                "status": "pass" if proc.returncode == 0 else "fail",
                "video_id": video_id,
                "formats": (proc.stdout or proc.stderr).strip(),
            },
            exit_code=0 if proc.returncode == 0 else 1,
        )

    disk_ok, free_bytes = check_free_disk(output_dir)
    if args.dry_run:
        return emit_json(
            {
                "status": "dry_run",
                "video_id": video_id,
                "url": canonical_url(video_id),
                "quality": args.quality,
                "container": args.container,
                "output_dir": str(output_dir),
                "free_disk_bytes": free_bytes,
                "disk_guard_ok": disk_ok,
                "command": cmd,
            },
            exit_code=0,
        )

    if not disk_ok:
        return emit_json(
            {
                "status": "fail",
                "video_id": video_id,
                "error": (
                    f"Low disk space ({free_bytes // (1024 * 1024)} MB free). "
                    "Need at least 2048 MB free before downloading video."
                ),
            },
            exit_code=1,
        )

    ytdlp_path = shutil.which("yt-dlp")
    ffmpeg_path = shutil.which("ffmpeg")
    if not ytdlp_path or not ffmpeg_path:
        missing = [
            name
            for name, path in (("yt-dlp", ytdlp_path), ("ffmpeg", ffmpeg_path))
            if not path
        ]
        return emit_json(
            {
                "status": "fail",
                "video_id": video_id,
                "error": f"Missing required local binaries: {', '.join(missing)}.",
            },
            exit_code=1,
        )

    cmd[0] = ytdlp_path
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=args.timeout_sec,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return emit_json(
            {
                "status": "fail",
                "video_id": video_id,
                "error": f"yt-dlp timed out after {args.timeout_sec}s.",
            },
            exit_code=1,
        )

    if proc.returncode != 0:
        err_tail = (proc.stderr or proc.stdout).strip()[-500:]
        return emit_json(
            {
                "status": "fail",
                "video_id": video_id,
                "exit_code": proc.returncode,
                "error": err_tail or "yt-dlp exited with non-zero status.",
            },
            exit_code=1,
        )

    reported = [Path(line.strip()) for line in proc.stdout.splitlines() if line.strip()]
    output_file = reported[-1] if reported else None
    if not output_file or not output_file.exists() or output_file.stat().st_size == 0:
        return emit_json(
            {
                "status": "fail",
                "video_id": video_id,
                "error": (
                    "No output file was created (video may have exceeded "
                    f"--max-duration-min {args.max_duration_min} or --max-filesize)."
                ),
            },
            exit_code=1,
        )

    return emit_json(
        {
            "status": "pass",
            "video_id": video_id,
            "quality": args.quality,
            "container": args.container,
            "output_file": str(output_file),
            "size_bytes": output_file.stat().st_size,
            "media": probe_video(output_file),
        },
        exit_code=0,
    )


if __name__ == "__main__":
    sys.exit(main())
