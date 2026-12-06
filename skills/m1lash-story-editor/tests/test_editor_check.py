from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "editor_check.py"

class EditorCheckTests(unittest.TestCase):
    def invoke(self, revised, *args, old=None):
        with tempfile.TemporaryDirectory() as td:
            work = Path(td)
            src = work / "script.md"
            src.write_text(revised, encoding="utf-8")
            cmd = [sys.executable, str(SCRIPT), str(src), *args]
            if old is not None:
                before = work / "draft.md"
                before.write_text(old, encoding="utf-8")
                cmd += ["--before", str(before)]
            result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", check=False)
            self.assertEqual(src.read_text(encoding="utf-8"), revised, "checker modified its input")
            return result

    def test_counts_only_spoken_words_and_confirms_timeline(self):
        r = self.invoke("## S01 | 00:00–00:20\nКАДР: Дверь закрылась.\nVO [Герой]: Я сейчас вернусь.\n", "--target-seconds", "20")
        self.assertEqual(r.returncode, 0)
        self.assertIn("VO: 3 words", r.stdout)
        self.assertIn("Timeline: 20s", r.stdout)

    def test_detects_gap_overlap_duplicate_and_target_mismatch(self):
        r = self.invoke("## S01 | 00:00–00:20\nVO [A]: Привет.\n## S01 | 00:19–00:25\nVO [B]: Ухожу.\n## S03 | 00:27–00:35\nVO [A]: Стою.\n", "--target-seconds", "30")
        self.assertEqual(r.returncode, 2)
        for marker in ("repeated scene", "gap or overlap (-1s)", "gap or overlap (+2s)", "target is 30s"):
            self.assertIn(marker, r.stderr)

    def test_note_is_not_a_full_script(self):
        r = self.invoke("## S01 | 00:00–00:05\nКАДР: План короткого эпизода.\n")
        self.assertEqual(r.returncode, 2)
        self.assertIn("not a full voice script", r.stderr)

    def test_cues_are_warnings_and_text_is_not_edited(self):
        r = self.invoke("VO [Рассказчик]: Таким образом, дверь оказалась закрыта.\n")
        self.assertEqual(r.returncode, 0)
        self.assertIn("CHECK: 1: обобщение", r.stdout)

    def test_flags_number_and_role_changes(self):
        r = self.invoke("VO [Аня]: Мы пришли в 1912 году.\n", old="VO [Маша]: Мы пришли в 1911 году.\n")
        self.assertEqual(r.returncode, 0)
        self.assertIn("1911", r.stdout)
        self.assertIn("1912", r.stdout)
        self.assertIn("speaker set changed", r.stdout)

    def test_ignores_fenced_example_and_flags_timing_overflow(self):
        fenced = chr(96)*3
        r = self.invoke(f"{fenced}\nVO [Пример]: Не считать эту строку.\n{fenced}\n## S01 | 00:00–00:01\nVO [Герой]: Ключ остался по ту сторону двери.\n", "--tempo", "120")
        self.assertEqual(r.returncode, 0)
        self.assertIn("VO: 6 words", r.stdout)
        self.assertIn("estimated VO 3.0s > scene 1s", r.stdout)
        self.assertNotIn("Пример", r.stdout)

if __name__ == "__main__":
    unittest.main()
