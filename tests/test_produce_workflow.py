"""Unit tests for Phase C command parsing, locking, stage resume, and series scheduling."""
from __future__ import annotations

import json
import shutil
import sys
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools import produce_workflow, style_registry  # noqa: E402


class ProduceWorkflowTests(unittest.TestCase):
    def test_parse_four_modes_and_natural_language_flags(self) -> None:
        v = produce_workflow.parse_command_request(
            "video",
            "Why do planes leave trails? 45s, English, style lemo/flow-field, stop after voice",
        )
        self.assertEqual(v["style_id"], "lemo/flow-field")
        self.assertEqual(v["duration_s"], 45.0)
        self.assertEqual(v["language"], "English")
        self.assertEqual(v["review_stop"], "voice")
        self.assertTrue(v["voiced"])

        s = produce_workflow.parse_command_request(
            "series",
            "Three 30s stories about Indian crafts, mm/kalamkari",
        )
        self.assertEqual(s["style_id"], "mm/kalamkari")
        self.assertEqual(s["episode_count"], 3)
        self.assertEqual(s["duration_s"], 30.0)

        d3 = produce_workflow.parse_command_request(
            "3d",
            "Compare 12, 18 and 24 units in 3d/data-city, 15s, landscape",
        )
        self.assertEqual(d3["style_id"], "3d/data-city")
        self.assertEqual(d3["orientation"], "landscape")
        self.assertEqual([it["value"] for it in d3["preset_params"]["items"]], [12.0, 18.0, 24.0])

        ad = produce_workflow.parse_command_request(
            "ad",
            "20s launch spot for the supplied product brief, include clean video and SRT, unvoiced",
        )
        self.assertEqual(ad["duration_s"], 20.0)
        self.assertEqual(ad["extras"], ["clean_mp4", "srt"])
        self.assertFalse(ad["voiced"])

    def test_invalid_inputs_raise_explicit_errors(self) -> None:
        with self.assertRaises(ValueError):
            produce_workflow.parse_command_request("video", "")
        with self.assertRaises(style_registry.UnknownStyleError):
            produce_workflow.parse_command_request("video", "Topic, style mm/nonexistent-style")
        with self.assertRaises(ValueError):
            produce_workflow.parse_command_request("3d", "Compare -5 and 12 units in 3d/data-city")
        with self.assertRaises(ValueError):
            produce_workflow.parse_command_request("3d", "Scenic story, style mm/folk-scroll")

    def test_shell_metacharacters_are_preserved_as_data_without_execution(self) -> None:
        cfg = produce_workflow.parse_command_request(
            "video",
            "Test & echo PWNED | $(whoami) in mm/warli, 12s",
        )
        res = produce_workflow.run_workflow(cfg, dry_run=True)
        self.assertEqual(res["style_id"], "mm/warli")

    def test_writer_lock_blocks_concurrent_writers_and_reclaims_dead_pid(self) -> None:
        slug = "__test_writer_lock__"
        ep_dir = produce_workflow.PRODUCTIONS_DIR / slug
        lock_file = ep_dir.parent / f".{slug}.lock"
        if lock_file.exists():
            lock_file.unlink()
        try:
            with produce_workflow.ProductionWriterLock(ep_dir):
                self.assertTrue(lock_file.is_file())
                with self.assertRaises(produce_workflow.ConcurrentProductionError):
                    produce_workflow.ProductionWriterLock(ep_dir).acquire()
            self.assertFalse(lock_file.exists())

            # Dead PID stale lock recovery
            lock_file.write_text(json.dumps({"pid": 999999, "mode": "video"}), encoding="utf-8")
            with produce_workflow.ProductionWriterLock(ep_dir):
                data = json.loads(lock_file.read_text(encoding="utf-8"))
                self.assertNotEqual(data["pid"], 999999)
        finally:
            if lock_file.exists():
                lock_file.unlink()


if __name__ == "__main__":
    unittest.main()
