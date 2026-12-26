"""Simulate two disconnected workers and an append-only GitHub comment history."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).with_name("handoff.py").resolve()


class Recovery(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inbox = root / "comments"
            record = root / "record"
            inbox.write_text("[]")
            first = root / "first"
            second = root / "second"
            subprocess.run(["git", "init", "-q", first], check=True)
            subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=t@example.org",
                            "commit", "-qm", "base", "--allow-empty"], cwd=first, check=True)
            subprocess.run(["git", "clone", "-q", first, second], check=True)

            def run(where, *extra, env="py311", ok=True):
                result = subprocess.run([sys.executable, str(TOOL), "7", "--base", "HEAD",
                                         "--environment", env, "--comments", str(inbox), *extra],
                                        cwd=where, env=dict(os.environ, HOME=str(where.parent / (where.name + "-home"))),
                                        text=True, capture_output=True)
                self.assertEqual(result.returncode == 0, ok, result.stderr)
                return result.stdout

            data = dict(goal="restore", owner="worker", criteria="restore one row", remaining="check",
                        dependencies="", next="verify", lesson="", failure="no row", checks="",
                        review="", minutes=4, phase="active", environment="py311")
            record.write_text(json.dumps(data))
            write = ["--record", str(record), "--parent"]
            body = run(first, *write, "0").strip()
            comment = dict(user=dict(login="PintjesB"), id=11, body=body, created_at="a", updated_at="a")
            inbox.write_text(json.dumps([comment, dict(comment, id=12, user=dict(login="other"))]))
            result = json.loads(run(second))
            self.assertEqual(result["dead_ends"], ["no row"])
            self.assertEqual(result["minutes"], 4)
            self.assertFalse(result["stale"])
            self.assertTrue(json.loads(run(second, env="py312"))["stale"])
            self.assertIn("Already recorded", run(second, *write, "0"))
            data.update(minutes=5)
            record.write_text(json.dumps(data))
            run(second, *write, "0", ok=False)
            again = run(second, *write, "11").strip()
            inbox.write_text(json.dumps([comment, dict(comment, id=13, body=again)]))
            self.assertTrue(json.loads(run(second))["pause"])
            self.assertIn("Already recorded", run(second, *write, "13"))
            data.update(phase="done", remaining="", next="", failure="")
            record.write_text(json.dumps(data))
            run(second, *write, "13", ok=False)
            inbox.write_text(json.dumps([comment, dict(comment, id=14)]))
            run(second, ok=False)
            inbox.write_text(json.dumps([comment]))
            data.update(checks="PASS: restore regression", review="PASS: independent reviewer")
            record.write_text(json.dumps(data))
            run(second, *write, "11")
            data.update(lesson="token=example")
            record.write_text(json.dumps(data))
            run(second, *write, "11", ok=False)
            (second / "untracked").touch()
            run(second, ok=False)


if __name__ == "__main__":
    unittest.main()
