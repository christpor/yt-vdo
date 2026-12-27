#!/usr/bin/env python3
"""Functional and adversarial unit tests for the yt-vdo skill."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from unittest import mock

SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = SKILL_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import yt_vdo  # noqa: E402


class TestYtVdoSkill(unittest.TestCase):
    def test_extract_video_id_supported_forms(self) -> None:
        expected = "dQw4w9WgXcQ"
        for raw in (
            expected,
            f"https://www.youtube.com/watch?v={expected}",
            f"https://youtu.be/{expected}?si=xyz",
            f"https://youtube.com/shorts/{expected}",
            f"https://www.youtube.com/embed/{expected}",
        ):
            with self.subTest(raw=raw):
                self.assertEqual(yt_vdo.extract_video_id(raw), expected)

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

    def test_format_selector_mkv_vs_mp4(self) -> None:
        mkv_4k = yt_vdo.format_selector("4k", "mkv")
        self.assertIn("[height<=2160]", mkv_4k)
        self.assertNotIn("avc1", mkv_4k)

        mp4_1080 = yt_vdo.format_selector("1080", "mp4")
        self.assertIn("avc1", mp4_1080)
        self.assertIn("[height<=1080]", mp4_1080)
        self.assertIn("m4a", mp4_1080)

    def test_build_command_caps_and_separator(self) -> None:
        cmd = yt_vdo.build_command(
            "dQw4w9WgXcQ",
            quality="4k",
            container="mkv",
            output_dir=Path("/tmp/videos"),
            max_duration_min=15,
            subtitles=True,
        )
        self.assertIn("--no-playlist", cmd)
        self.assertIn("--max-filesize", cmd)
        self.assertEqual(cmd[cmd.index("--max-filesize") + 1], "2G")
        self.assertEqual(cmd[cmd.index("--merge-output-format") + 1], "mkv")
        self.assertIn("--embed-subs", cmd)
        self.assertEqual(cmd[-2], "--")
        self.assertEqual(cmd[-1], "https://www.youtube.com/watch?v=dQw4w9WgXcQ")

    def test_low_disk_guard_blocks_download(self) -> None:
        with mock.patch("yt_vdo.check_free_disk", return_value=(False, 500 * 1024 * 1024)):
            with mock.patch("builtins.print") as mock_print:
                rc = yt_vdo.main(["dQw4w9WgXcQ", "--quality", "4k"])
        self.assertEqual(rc, 1)
        payload = json.loads(mock_print.call_args[0][0])
        self.assertEqual(payload["status"], "fail")
        self.assertIn("Low disk space", payload["error"])

    def test_dry_run_includes_disk_guard(self) -> None:
        with mock.patch("builtins.print") as mock_print:
            rc = yt_vdo.main(["https://youtu.be/dQw4w9WgXcQ", "--quality", "4k", "--dry-run"])
        self.assertEqual(rc, 0)
        payload = json.loads(mock_print.call_args[0][0])
        self.assertEqual(payload["status"], "dry_run")
        self.assertEqual(payload["quality"], "4k")
        self.assertIn("free_disk_bytes", payload)
        self.assertIn("disk_guard_ok", payload)

    def test_check_deps_reports_json(self) -> None:
        with mock.patch("builtins.print") as mock_print:
            rc = yt_vdo.main(["--check-deps"])
        self.assertIn(rc, (0, 1))
        payload = json.loads(mock_print.call_args[0][0])
        self.assertIn("yt-dlp", payload["dependencies"])
        self.assertIn("ffmpeg", payload["dependencies"])


if __name__ == "__main__":
    unittest.main()
