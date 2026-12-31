"""Two real clones and a bare origin. No network, tokens or user Git identity."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout, chdir
from io import StringIO
import json
from types import SimpleNamespace
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent / "skills/duo-dev/scripts"))
import duo


def block(paths, deps=()):
    return '\x60\x60\x60duo\r\n' + json.dumps(dict(paths=paths, blocked_by=deps)) + '\r\n\x60\x60\x60'


def ticket(n, paths, deps=()):
    return dict(number=n, body=block(paths, deps), title="Task", state="open",
                updated_at="now", assignees=[], labels=[])


class Rules(unittest.TestCase):
    def test_ci_failure_and_pending(self):
        for result, expected in (("failure","ci-failed"), (None,"checking"), ("success","review")):
            def endpoint(url):
                if "/check-runs?" in url:
                    return {"total_count": 1, "check_runs": [{"conclusion": result}]}
                return {"total_count": 0}
            with patch.object(duo, "api", side_effect=endpoint):
                status = duo.ci_status("org/repo", "head")
                self.assertEqual(duo.phase({"reservation": {"owner":"a"}, "prs":[{"draft":False, "ci":status}]}), expected)

    def test_ci_unknown(self):
        with patch.object(duo, "api", side_effect=duo.Stop("offline")):
            self.assertEqual(duo.ci_status("org/r", "head"), "unknown")

    def test_label_dispatch(self):
        with patch.object(Path, "is_file", return_value=True), patch.object(duo, "run") as call:
            duo.notify_board("org/r")
            call.assert_called_once_with("gh", "workflow", "run", "duo-board.yml", "--repo", "org/r")

    def test_paths(self):
        self.assertTrue(duo.overlap(["src/"], ["SRC/a.py"]))
        self.assertTrue(duo.overlap(["src/a.py"], ["src/"]))
        self.assertTrue(duo.overlap(["doc/é"], ["doc/e\u0301"]))
        self.assertFalse(duo.overlap(["src/"], ["src2/test.py"]))
        self.assertFalse(duo.overlap(["x/foo"], ["x/foobar"]))

    def test_fail_closed(self):
        for path in (".", "../other", ".git/", "", "/", "\\a", "a//b", "*", "-a", "./foo", "C:/"):
            with self.subTest(path=path), self.assertRaises(duo.Stop):
                duo.task(block([path]))
        for body in ("", block([]), block(["a"], ["1"]), block(["a"]) + "\n" + block(["b"])):
            with self.assertRaises(duo.Stop):
                duo.task(body)
        with self.assertRaises(duo.Stop):
            duo.validate({"version": 1})

    def test_eligibility(self):
        obj = ticket(2, ["a"], [1])
        dep = ticket(1, ["b"])
        with patch.object(duo, "issue", side_effect=lambda _, n: [None, dep, obj][int(n)]):
            with self.assertRaises(duo.Stop):
                duo.eligible("org/r", 2, "alice")
            dep.update(state="closed", state_reason="not_planned")
            with self.assertRaises(duo.Stop):
                duo.eligible("org/r", 2, "alice")
            dep["state_reason"] = "completed"
            self.assertEqual(duo.eligible("org/r", 2, "alice"), (["a"], [1], True))
            obj["assignees"] = [{"login": "bob"}]
            with self.assertRaises(duo.Stop):
                duo.eligible("org/r", 2, "alice")

    def test_labels_preserve_other_tags(self):
        view = {"repo": "org/r", "tasks": {"2": {"labels": ["bug", "duo:claimed"], "status": "review"}}}
        with patch.object(duo, "api", return_value=[]) as api, patch.object(duo, "run") as run:
            duo.mirror(view)
            self.assertEqual(api.call_args.kwargs["payload"], {"labels": ["duo:review"]})
            self.assertEqual(run.call_count, 1)
            self.assertTrue(run.call_args.args[-1].endswith("/duo:claimed"))


class TwoClones(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.remote = str(self.root / "remote.git")
        duo.run("git", "init", "--bare", "-b", "main", self.remote)
        self.a, self.b = [duo.Ledger(self.root / name) for name in ("a", "b")]
        for user in [self.a, self.b]:
            duo.run("git", "clone", self.remote, user.cwd)
            user.git("config", "user.name", "Test")
            user.git("config", "user.email", "test@example.org")
        self.a.update("alice", "init", lambda _: None, initial=True)

    def race(self, left, right):
        # Both writers must have read the SAME revision before either can push.
        barrier = threading.Barrier(2)

        def worker(conn, actor, spec):
            first = True

            def change(active):
                nonlocal first
                if first:
                    first = False
                    barrier.wait(timeout=15)
                duo.reserve(active, spec[0], actor, [spec[1]])
            try:
                conn.update(actor, "claim", change)
                return "ok"
            except duo.Stop as err:
                return str(err)

        with ThreadPoolExecutor(max_workers=2) as pool:
            aa = pool.submit(worker, self.a, "alice", left)
            bb = pool.submit(worker, self.b, "bob", right)
            return [aa.result(), bb.result()]

    def test_same_issue(self):
        results = self.race(("1", "src/"), ("1", "src/"))
        self.assertEqual(results.count("ok"), 1, results)
        self.assertIn("already claimed", str(results))
        self.assertEqual(len(self.a.read()[1]["active"]), 1)

    def test_same_scope(self):
        results = self.race(("1", "src/"), ("2", "src/file.py"))
        self.assertEqual(results.count("ok"), 1, results)
        self.assertIn("Blocked by", str(results))

    def test_disjoint_retry_preserves_both(self):
        results = self.race(("1", "src/"), ("2", "docs/"))
        self.assertEqual(results, ["ok", "ok"])
        self.assertEqual(set(self.b.read()[1]["active"]), {"1", "2"})
        self.assertEqual(self.a.read(), self.b.read())

    def test_bootstrap_and_branch(self):
        with chdir(self.a.cwd):
            duo.install_ci(board=True)
            duo.install_ci(board=True)
            workflow = Path(".github/workflows/duo-board.yml")
            self.assertTrue(workflow.exists())
            template = Path(".github/ISSUE_TEMPLATE/duo-task.md").read_text(encoding="utf8")
            self.assertEqual(duo.task(template)[0], ["src/search/", "tests/search/"])
            workflow.write_text("custom")
            with self.assertRaises(duo.Stop):
                duo.install_ci(board=True, upgrade=True)
            self.assertEqual(workflow.read_text(), "custom")
            self.a.git("add", ".github")
            self.a.git("commit", "-m", "base")
            self.a.git("push", "origin", "main")
            obj = ticket(7, ["search/"])
            obj["assignees"] = [{"login": "alice"}]
            endpoints = {"user": {"login": "alice"}, "repos/org/r": {"default_branch": "main"},
                         "repos/org/r/issues/7": obj}
            with patch.object(duo, "notify_board"), patch.object(duo, "api", side_effect=endpoints.__getitem__), \
                    patch.object(duo, "repo_name", return_value="org/r"), \
                    patch.object(sys, "argv", ["duo", "claim", "7", "--start"]):
                self.assertEqual(duo.main(), 0)
                self.assertEqual(self.a.git("branch", "--show-current"), "duo/7")
                self.assertEqual(self.a.git("rev-parse", "HEAD"), self.a.git("rev-parse", "main"))
                with self.assertRaises(duo.Stop):
                    duo.main()

    def test_live_view(self):
        self.a.update("alice", "claim", lambda a: duo.reserve(a, "1", "alice", ["src/"]))
        items = [ticket(1, ["src/"]), ticket(2, ["src/x"]), ticket(3, ["b/"], [1])]
        pr = dict(number=4, draft=False, updated_at="today",
                  head=dict(ref="duo/1", sha="abcd", repo={"full_name": "org/r"}))
        def respond(url, *args):
            return items if "issues?" in url else [pr]

        with patch.object(duo, "api", side_effect=respond), patch.object(duo, "ci_status", return_value="passed"):
            rows = duo.snapshot("org/r", self.b)["tasks"]
            self.assertEqual(rows["1"]["status"], "review")
            self.assertEqual(rows["2"]["conflicts"], ["1"])
            self.assertEqual(rows["3"]["waiting_for"], [1])
        def merged(url, *args):
            if "issues?" in url:
                return items
            return [dict(pr, merged_at="9999")] if "closed" in url else []

        with patch.object(duo, "api", side_effect=merged):
            self.assertEqual(duo.snapshot("org/r", self.b)["tasks"]["1"]["status"], "integrated")

    def test_recover(self):
        sha = self.a.update("alice","claim",lambda a:duo.reserve(a,"7","alice",["foo/"]))
        with patch.object(duo, "api", return_value={"permissions":{"admin":False}}):
            with self.assertRaises(duo.Stop):
                duo.recover("org/r",self.b,"7","bob","alice",sha)
        with patch.object(duo, "api", return_value={"permissions":{"admin":True}}):
            for owner, rev in [("alice","stale"),("wrong",sha)]:
                with self.assertRaises(duo.Stop):
                    duo.recover("org/r",self.b,"7","bob",owner,rev)
            duo.recover("org/r",self.b,"7","bob","alice",sha)
            self.assertFalse(self.a.read()[1]["active"])

    def test_hook_preserves_custom_hook(self):
        with chdir(self.a.cwd):
            duo.hook(self.a,False)
            duo.hook(self.a,True)
            path = Path(".git/hooks/pre-commit")
            path.write_text("custom")
            with self.assertRaises(duo.Stop):
                duo.hook(self.a,False)
            with self.assertRaises(duo.Stop):
                duo.hook(self.a,True)
            self.assertEqual(path.read_text(),"custom")

    def test_progress_and_release(self):
        obj = ticket(1, ["src/"])
        user = "alice"

        def endpoint(url, pages=False, payload=None, method="POST"):
            if url == "user":
                return {"login": user}
            if url.endswith("/assignees"):
                obj["assignees"] = [] if method == "DELETE" else [{"login": user}]
                return obj
            if pages:
                return [obj] if "issues?" in url else []
            if "/pulls?" in url:
                return []
            return obj

        def command(where, *args):
            out = StringIO()
            with chdir(where.cwd), patch.object(duo, "api", side_effect=endpoint), \
                    patch.object(duo, "repo_name", return_value="org/r"), \
                    patch.object(sys, "argv", ["duo", *args]), redirect_stdout(out):
                self.assertEqual(duo.main(), 0)
            return out.getvalue()

        command(self.a, "claim", "1")
        self.assertEqual(obj["assignees"], [{"login": "alice"}])
        command(self.a, "progress", "1", "联调中")
        user = "bob"
        row = json.loads(command(self.b, "sync"))["tasks"]["1"]
        self.assertEqual(row["reservation"]["progress"], "联调中")
        self.assertEqual(row["status"], "working")
        with self.assertRaises(duo.Stop):
            command(self.b, "release", "1")
        with self.assertRaises(duo.Stop):
            command(self.b, "progress", "1", "wrong actor")
        user = "alice"
        command(self.a, "release", "1")
        self.assertEqual(obj["assignees"], [])
        user = "bob"
        command(self.b, "claim", "1")
        self.assertEqual(self.a.read()[1]["active"]["1"]["owner"], "bob")

    def test_ci_and_local_scope(self):
        git = self.a.git
        git("commit", "--allow-empty", "-m", "initial")
        base = git("rev-parse", "HEAD")
        git("push", "origin", "main")
        git("switch", "-c", "duo/1")
        self.a.update("alice", "claim", lambda active: duo.reserve(active, "1", "alice", ["a.txt"]))
        obj = ticket(1, ["a.txt"])
        event_path = self.root / "event.json"
        pr = {"number": 2, "base": {"sha": base},
              "head": {"ref": "duo/1", "repo": {"full_name": "org/r"}}}

        def push_pr(name):
            (self.a.cwd / name).write_text("ok")
            git("add", name)
            git("commit", "-m", "changes")
            git("push", "origin", "HEAD:refs/pull/2/head")
            pr["head"]["sha"] = git("rev-parse", "HEAD")
            event_path.write_text(json.dumps({"pull_request": pr}))

        with chdir(self.a.cwd), patch.object(duo, "issue", return_value=obj), \
                patch.object(duo, "os", SimpleNamespace(environ={"GITHUB_EVENT_PATH": str(event_path)})):
            check = lambda ci: duo.check("org/r", self.a, "1", "alice", base, ci)
            push_pr("a.txt")
            self.assertEqual(check(True), 0)
            self.assertEqual(check(False), 0)
            obj["body"] = block(["new/"])
            with self.assertRaisesRegex(duo.Stop, "scope changed"):
                check(True)
            obj["body"] = block(["a.txt"])
            push_pr("outside")
            self.assertEqual(check(False), 1)
            with self.assertRaisesRegex(duo.Stop, "Out of scope"):
                check(True)


if __name__ == "__main__":
    unittest.main()
