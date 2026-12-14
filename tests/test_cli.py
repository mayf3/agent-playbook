"""Exercise the public command line from outside the checkout."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "samples"
CASES = (
    ("conflict", "blocked"),
    ("stale", "blocked"),
    ("review", "review"),
    ("approval", "approval"),
    ("ready", "ready"),
)


class PlaybookCliTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.cwd = Path(directory.name)

    def run_cli(self, *args, expected=0):
        result = subprocess.run(
            [sys.executable, ROOT / "playbook.py", *args],
            cwd=self.cwd,
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(
            result.returncode, expected,
            f"{result.args!r}\nstdout: {result.stdout}\nstderr: {result.stderr}",
        )
        return result

    def test_demo_walks_through_all_five_decisions(self):
        lines = self.run_cli("demo").stdout.splitlines()
        self.assertEqual(
            [line.split()[:2] for line in lines if line.strip()],
            [[f"{name}.json", status] for name, status in CASES],
        )

    def test_stale_check_names_both_revisions(self):
        output = self.run_cli("check", SAMPLES / "stale.json", expected=1).stdout
        for detail in ("body-unchanged", "note-v6", "note-v7", "Rerun"):
            self.assertIn(detail, output)

    def test_plan_json_includes_the_shared_prerequisite_once(self):
        plan = json.loads(self.run_cli("plan", "edit-title", "--json").stdout)
        self.assertEqual(plan["task"], "edit-title")
        self.assertRegex(plan["plan"], r"^[0-9a-f]{64}$")
        topics = [topic["id"] for topic in plan["topics"]]
        self.assertCountEqual(topics, ["scope", "editor", "save"])
        self.assertEqual(topics[0], "scope")
        self.assertEqual(plan["conflicts"], [])

    def test_conflicting_plan_explains_both_rules(self):
        result = self.run_cli("plan", "edit-title-before", expected=1)
        message = result.stdout + result.stderr
        for detail in ("title-edit.body", "keep", "reset"):
            self.assertIn(detail, message)

    def test_only_the_ready_sample_exits_successfully(self):
        for name, status in CASES:
            with self.subTest(sample=name):
                result = self.run_cli(
                    "check", SAMPLES / f"{name}.json", "--json",
                    expected=0 if status == "ready" else 1,
                )
                self.assertEqual(json.loads(result.stdout)["status"], status)

    def test_check_accepts_an_explicit_guide_task_and_artifact(self):
        result = self.run_cli(
            "check", SAMPLES / "ready.json",
            "--guide", ROOT / "guide.json",
            "--expect-task", "edit-title",
            "--expect-artifact", "note-v7",
            "--json",
        )
        self.assertEqual(json.loads(result.stdout)["status"], "ready")

    def test_ready_sample_cannot_approve_another_artifact(self):
        result = self.run_cli(
            "check", SAMPLES / "ready.json", "--expect-artifact", "note-v8",
            "--json", expected=1,
        )
        self.assertEqual(json.loads(result.stdout)["status"], "blocked")

    def test_input_errors_have_a_distinct_exit_code(self):
        (self.cwd / "broken.json").write_text("{", encoding="utf-8")
        for filename in ("missing.json", "broken.json"):
            with self.subTest(filename=filename):
                result = self.run_cli("check", filename, expected=2)
                message = result.stdout + result.stderr
                self.assertTrue(message.strip())
                self.assertNotIn("Traceback", message)


if __name__ == "__main__":
    unittest.main()
