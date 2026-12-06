"""Regression tests for the local Studio entry point; no publish or network."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("local_jobs", ROOT / "scripts" / "pc" / "local_jobs.py")
jobs = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(jobs)

def result(args, rc=0, out="", err=""):
    return subprocess.CompletedProcess(args, rc, out, err)

PASS = json.dumps({"ok": True, "failed": 0, "checks": [{"status": "PASS"}, {"status": "WARN"}]})

class FinalQaTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.mp4 = Path(self.temp.name) / "Финал.mp4"
        self.mp4.write_bytes(b"fixture video bytes")
        self.qa = jobs.qa_directory(self.mp4)
        self.calls = []

    def fixture(self, cmd, **kwargs):
        self.calls.append(cmd)
        if str(cmd[1]).endswith("/check.py"):
            return result(cmd, out=PASS)
        if cmd[0] == "ffmpeg":
            return result(cmd)
        if str(cmd[1]).endswith("/look.py"):
            Path(cmd[-1]).write_bytes(b"fixture PNG")
            return result(cmd)
        self.fail(f"unexpected subprocess: {cmd!r}")

    def state(self):
        return json.loads((self.qa / "final_technical.json").read_text(encoding="utf-8"))

    def test_short_checks_content_exact_aspect_full_decode_and_safe_sheet(self):
        with patch.object(jobs.subprocess, "run", side_effect=self.fixture):
            self.assertEqual(jobs.final_qa(self.mp4, "shorts"), self.qa)
        self.assertIn("--content", self.calls[0])
        self.assertEqual(self.calls[0][self.calls[0].index("--aspect")+1], "9:16")
        self.assertIn("-xerror", self.calls[1])
        self.assertIn("0:a:0", self.calls[1])
        self.assertIn("--safe", self.calls[3])
        self.assertTrue((self.qa / "look_safe.png").is_file())
        state = self.state()
        self.assertEqual(state["status"], "technical_pass")
        self.assertEqual(state["scope"], "technical_only")
        self.assertEqual(state["artistic_review"], "pending")
        self.assertEqual(state["warnings"], 1)
        self.assertEqual(state["sha256"], jobs.sha256_file(self.mp4))

    def test_long_uses_landscape_and_does_not_emit_short_safe_overlay(self):
        with patch.object(jobs.subprocess, "run", side_effect=self.fixture):
            jobs.final_qa(self.mp4, "youtube")
        self.assertEqual(self.calls[0][self.calls[0].index("--aspect")+1], "16:9")
        self.assertEqual(len(self.calls), 3)
        self.assertFalse((self.qa / "look_safe.png").exists())

    def test_nonzero_content_check_blocks_even_if_old_json_said_pass(self):
        with patch.object(jobs.subprocess, "run", side_effect=self.fixture):
            jobs.final_qa(self.mp4, "shorts")
        with patch.object(jobs.subprocess, "run", return_value=result([], 2, PASS)) as mock:
            with self.assertRaisesRegex(SystemExit, "check.py exit"):
                jobs.final_qa(self.mp4, "shorts")
        mock.assert_called_once()
        self.assertEqual(self.state()["status"], "failed")
        with self.assertRaisesRegex(SystemExit, "запусти qa"):
            jobs.final_qa(self.mp4, "shorts", verify_only=True)

    def test_zero_exit_with_fail_row_is_not_a_pass(self):
        inconsistent = json.dumps({"ok": True, "failed": 0, "checks": [{"status": "FAIL"}]})
        with patch.object(jobs.subprocess, "run", return_value=result([], out=inconsistent)) as mock:
            with self.assertRaisesRegex(SystemExit, "подтверждённый PASS"):
                jobs.final_qa(self.mp4, "shorts")
        mock.assert_called_once()
        self.assertEqual(self.state()["status"], "failed")

    def test_decode_failure_stops_before_contact_sheet(self):
        with patch.object(jobs.subprocess, "run", side_effect=[result([], out=PASS), result([], 1, err="broken")]) as mock:
            with self.assertRaisesRegex(SystemExit, "полный decode не прошёл"):
                jobs.final_qa(self.mp4, "shorts")
        self.assertEqual(mock.call_count, 2)
        self.assertEqual(self.state()["status"], "failed")

    def test_missing_new_sheet_cannot_inherit_prior_sheet(self):
        self.qa.mkdir()
        (self.qa / "look_sheet.png").write_bytes(b"stale")
        with patch.object(jobs.subprocess, "run", side_effect=[result([], out=PASS), result([]), result([])]):
            with self.assertRaisesRegex(SystemExit, "контакт-лист"):
                jobs.final_qa(self.mp4, "youtube")
        self.assertEqual(self.state()["status"], "failed")

    def test_verify_only_is_local_and_rejects_replaced_export(self):
        with patch.object(jobs.subprocess, "run", side_effect=self.fixture):
            jobs.final_qa(self.mp4, "shorts")
        with patch.object(jobs.subprocess, "run") as mock:
            self.assertEqual(jobs.final_qa(self.mp4, "shorts", verify_only=True), self.qa)
            self.mp4.write_bytes(b"new export same name")
            with self.assertRaisesRegex(SystemExit, "версия"):
                jobs.final_qa(self.mp4, "shorts", verify_only=True)
        mock.assert_not_called()

    def test_finish_never_prints_ok_after_technical_qa_error(self):
        out = io.StringIO()
        a = SimpleNamespace(body="body.mp4", out=str(self.mp4), vertical=True)
        with patch.object(jobs, "local_outro", return_value=True), patch.object(jobs, "run"), \
             patch.object(jobs, "final_qa", side_effect=SystemExit("QA FAIL")) as verify, contextlib.redirect_stdout(out):
            with self.assertRaisesRegex(SystemExit, "QA FAIL"):
                jobs.finish(a)
        verify.assert_called_once_with(str(self.mp4), "shorts")
        self.assertNotIn("FINISH_OK", out.getvalue())

if __name__ == "__main__":
    unittest.main()
