#!/usr/bin/env python3
"""Functional and adversarial unit tests for the yt-vdo skill."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = SKILL_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import yt_vdo  # noqa: E402


class TestYtVdoSkill(unittest.TestCase):
    def test_parse_video_target_shorts_vs_standard(self) -> None:
        vid, is_short = yt_vdo.parse_video_target("https://www.youtube.com/shorts/dQw4w9WgXcQ")
        self.assertEqual(vid, "dQw4w9WgXcQ")
        self.assertTrue(is_short)

        vid2, is_short2 = yt_vdo.parse_video_target("https://youtu.be/dQw4w9WgXcQ?si=xyz")
        self.assertEqual(vid2, "dQw4w9WgXcQ")
        self.assertFalse(is_short2)

    def test_extract_video_id_rejects_bad_inputs(self) -> None:
        for raw in (
            "",
            "--exec=id",
            "https://evil.example/watch?v=dQw4w9WgXcQ",
            "ftp://youtube.com/watch?v=dQw4w9WgXcQ",
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ\nrm -rf /",
        ):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    yt_vdo.extract_video_id(raw)

    def test_format_selector_preserves_vertical_shorts(self) -> None:
        short_1080 = yt_vdo.format_selector("1080", "mp4", is_short=True)
        self.assertIn("[width<=1080]", short_1080)
        self.assertNotIn("[height<=1080]", short_1080)

        mkv_4k = yt_vdo.format_selector("4k", "mkv", is_short=False)
        self.assertIn("[height<=2160]", mkv_4k)
        self.assertNotIn("avc1", mkv_4k)

    def test_resolve_output_dir_auto_sorts_shorts_and_videos(self) -> None:
        short_dir = yt_vdo.resolve_output_dir(None, is_short=True)
        vid_dir = yt_vdo.resolve_output_dir(None, is_short=False)
        self.assertEqual(short_dir.name, "shorts")
        self.assertEqual(vid_dir.name, "videos")

        custom = yt_vdo.resolve_output_dir(Path("/tmp/my_folder"), is_short=True)
        self.assertEqual(custom, Path("/tmp/my_folder").resolve())

    def test_build_command_caps_and_separator(self) -> None:
        cmd = yt_vdo.build_command(
            "dQw4w9WgXcQ",
            quality="4k",
            container="mkv",
            output_dir=Path("/tmp/videos"),
            max_duration_min=15,
            subtitles=True,
            is_short=False,
        )
        self.assertIn("--no-playlist", cmd)
        self.assertIn("--max-filesize", cmd)
        self.assertEqual(cmd[cmd.index("--max-filesize") + 1], "2G")
        self.assertEqual(cmd[cmd.index("--merge-output-format") + 1], "mkv")
        self.assertIn("--embed-subs", cmd)
        self.assertEqual(cmd[-2], "--")
        self.assertEqual(cmd[-1], "https://www.youtube.com/watch?v=dQw4w9WgXcQ")

    def test_telegram_50mb_guard_and_token_redaction(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fake_vdo = Path(tmp) / "big.mp4"
            fake_vdo.write_bytes(b"0")
            big_stat = mock.Mock(st_size=yt_vdo.TELEGRAM_MAX_BYTES + 1)
            with mock.patch.object(Path, "stat", return_value=big_stat):
                res = yt_vdo.send_telegram_video(fake_vdo, "SECRET_TOK_999", "123")
            self.assertEqual(res["status"], "fail")
            self.assertIn("50 MB", res["error"])
            self.assertNotIn("SECRET_TOK_999", res["error"])

        self.assertEqual(
            yt_vdo._redact("bad token SECRET_TOK_999", "SECRET_TOK_999"),
            "bad token [REDACTED]",
        )

    def test_low_disk_guard_blocks_download(self) -> None:
        with mock.patch("yt_vdo.check_free_disk", return_value=(False, 500 * 1024 * 1024)):
            with mock.patch("builtins.print") as mock_print:
                rc = yt_vdo.main(["dQw4w9WgXcQ", "--quality", "4k"])
        self.assertEqual(rc, 1)
        payload = json.loads(mock_print.call_args[0][0])
        self.assertEqual(payload["status"], "fail")
        self.assertIn("Low disk space", payload["error"])

    def test_dry_run_shorts_auto_folder(self) -> None:
        with mock.patch("builtins.print") as mock_print:
            rc = yt_vdo.main(
                ["https://www.youtube.com/shorts/dQw4w9WgXcQ", "--quality", "1080", "--dry-run"]
            )
        self.assertEqual(rc, 0)
        payload = json.loads(mock_print.call_args[0][0])
        self.assertEqual(payload["status"], "dry_run")
        self.assertTrue(payload["is_short"])
        self.assertEqual(Path(payload["output_dir"]).name, "shorts")

    def test_windows_utf8_and_curl_exe_fallback(self) -> None:
        import io

        buf = io.BytesIO()
        cp1252_stdout = io.TextIOWrapper(buf, encoding="cp1252")
        with mock.patch("sys.stdout", cp1252_stdout):
            yt_vdo._configure_utf8_stdio()
            rc = yt_vdo.emit_json({"title": "វីដេអូខ្មែរ • 動画"})
            cp1252_stdout.flush()
        self.assertEqual(rc, 0)
        parsed = json.loads(buf.getvalue().decode("utf-8"))
        self.assertEqual(parsed["title"], "វីដេអូខ្មែរ • 動画")

        with tempfile.TemporaryDirectory() as tmp:
            vdo = Path(tmp) / "clip.mp4"
            vdo.write_bytes(b"abc")
            fake_proc = mock.Mock(returncode=0, stdout='{"ok": true, "result": {"message_id": 9}}', stderr="")
            with mock.patch(
                "yt_vdo.shutil.which",
                side_effect=lambda name: "C:/Windows/System32/curl.exe" if name == "curl.exe" else None,
            ):
                with mock.patch("yt_vdo.subprocess.run", return_value=fake_proc) as mock_run:
                    res = yt_vdo.send_telegram_video(vdo, "TOK", "CHAT")
            self.assertEqual(res["status"], "pass")
            self.assertEqual(mock_run.call_args[0][0][0], "C:/Windows/System32/curl.exe")
            self.assertEqual(mock_run.call_args[1].get("encoding"), "utf-8")

    def test_check_deps_reports_json(self) -> None:
        with mock.patch("builtins.print") as mock_print:
            rc = yt_vdo.main(["--check-deps"])
        self.assertIn(rc, (0, 1))
        payload = json.loads(mock_print.call_args[0][0])
        self.assertIn("yt-dlp", payload["dependencies"])
        self.assertIn("ffmpeg", payload["dependencies"])


if __name__ == "__main__":
    unittest.main()
