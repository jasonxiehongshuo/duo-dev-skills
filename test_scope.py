import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "skills/duo-dev/scripts/check_scope.py"


class ScopeTest(unittest.TestCase):
    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init", "-b", "main")
        self.git("config", "user.email", "test@example.org")
        self.git("config", "user.name", "Test")
        (self.root / "shared").write_text("old")
        self.git("add", ".")
        self.git("commit", "-m", "base")
        self.git("switch", "-c", "task")
        (self.root / "src").mkdir()

    def check(self, code, *extra, base="main"):
        result = subprocess.run([sys.executable, SCRIPT, "--base", base,
                                 "--allow", "src/", *extra], cwd=self.root,
                                capture_output=True)
        self.assertEqual(result.returncode, code, result)
        return result.stdout

    def test_allowed(self):
        (self.root / "src/ok").write_text("ok")
        self.assertIn(b"Checked 1", self.check(0))

    def test_untracked_sibling(self):
        (self.root / "src-other").write_text("x")
        self.check(1)
        self.check(0, "--committed")

    def test_staged_and_unstaged(self):
        (self.root / "shared").write_text("new")
        self.check(1)
        self.git("add", ".")
        self.check(1)
        self.check(0, "shared")

    def test_rename_into_scope(self):
        self.git("mv", "shared", "src/new")
        self.git("commit", "-m", "move")
        self.assertIn(b"shared", self.check(1, "--committed"))

    def test_upstream_only(self):
        self.git("switch", "main")
        (self.root / "shared").write_text("new")
        self.git("commit", "-am", "upstream")
        self.git("switch", "task")
        self.check(0)

    def test_invalid(self):
        self.check(2, base="missing")
        self.check(2, "../")


if __name__ == "__main__":
    unittest.main()
