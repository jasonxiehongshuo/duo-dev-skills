"""Duo Dev 2.0. GitHub Issues + a fast-forward-only coordination branch."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import unicodedata

REF = "refs/heads/duo-state"
HERE = Path(__file__).resolve().parent


class Stop(Exception):
    pass


def run(*args, data=None, cwd=None):
    p = subprocess.run(args, input=data, cwd=cwd, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, timeout=90)
    if p.returncode:
        raise Stop(p.stderr.decode("utf8", "replace").strip() or "Command failed")
    return p.stdout


def scope(paths):
    if not isinstance(paths, list) or not paths:
        raise Stop("Expected nonempty paths array")
    for p in paths:
        if (not isinstance(p, str) or not p or p.startswith("-") or p != p.strip()
                or any(c in p for c in "\\*?[]:") or "//" in p
                or any(ord(c) < 32 for c in p)
                or any(x in ("", ".", "..") or x.lower() == ".git"
                       or x.endswith((" ", ".")) for x in p.removesuffix("/").split("/"))):
            raise Stop("Invalid path: " + repr(p))
    return paths


def overlap(left, right):
    def key(s):
        return unicodedata.normalize("NFC", s.rstrip("/")).casefold() + "/"
    return any(key(a).startswith(key(b)) or key(b).startswith(key(a))
               for a in left for b in right)


def task(body):
    blocks = re.findall(r"(?ms)^```duo[ \t]*\r?\n(.*?)^```[ \t]*\r?$", body or "")
    if len(blocks) != 1:
        raise Stop("Expected one fenced duo block")
    try:
        obj = json.loads(blocks[0])
    except ValueError as e:
        raise Stop(str(e)) from e
    if not isinstance(obj, dict) or set(obj) - {"paths", "blocked_by"}:
        raise Stop("Expected paths and optional blocked_by")
    deps = obj.get("blocked_by", [])
    if not isinstance(deps, list) or any(type(n) is not int or n < 1 for n in deps):
        raise Stop("Invalid blocked_by")
    return scope(obj.get("paths")), deps


def validate(state):
    if not isinstance(state, dict) or state.get("version") != 2 or not isinstance(state.get("active"), dict):
        raise Stop("Invalid duo-state branch")
    for n, item in state["active"].items():
        if not n.isdigit() or not isinstance(item, dict) or not item.get("owner"):
            raise Stop("Malformed reservation")
        if (item.get("branch") != "duo/" + n or not isinstance(item["owner"], str)
                or not isinstance(item.get("deps"), list) or not item.get("started")
                or "assign" not in item or "progress" not in item):
            raise Stop("Malformed reservation")
        scope(item.get("paths"))
    return state


class Ledger:
    def __init__(self, cwd="."):
        self.cwd = cwd

    def git(self, *args, data=None):
        return run("git", *args, cwd=self.cwd, data=data).decode().strip()

    def read(self, initial=False):
        line = self.git("ls-remote", "--refs", "origin", REF)
        if not line:
            if initial:
                return "", {"version": 2, "active": {}}
            raise Stop("No duo-state branch. Run init once before claiming.")
        sha = line.split()[0]
        try:
            self.git("cat-file", "-e", sha + "^{commit}")
        except Stop:
            self.git("fetch", "--no-tags", "--no-write-fetch-head", "origin", sha)
        return sha, validate(json.loads(self.git("show", sha + ":state.json")))

    def save(self, old, state, actor, message):
        raw = (json.dumps(validate(state), ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
        blob = self.git("hash-object", "-w", "--stdin", data=raw)
        tree = self.git("mktree", data=f"100644 blob {blob}\tstate.json\n".encode())
        parent = ["-p", old] if old else []
        sha = self.git("-c", "user.name=" + actor, "-c", "user.email=" + actor +
                       "@users.noreply.github.com", "commit-tree", tree, *parent, "-m", message)
        # No force push. A competing sibling commit cannot fast-forward the winner.
        self.git("push", "origin", sha + ":" + REF)
        return sha

    def update(self, actor, message, change, initial=False):
        for _ in range(4):
            old, state = self.read(initial)
            if initial and old:
                return old
            change(state["active"])
            try:
                return self.save(old, state, actor, message)
            except Stop:
                if self.read(initial)[0] == old:
                    raise
        raise Stop("Busy ledger. Sync and retry.")


def reserve(active, n, actor, paths, deps=(), assign=False):
    if n in active:
        raise Stop(f"#{n} already claimed by {active[n]['owner']}")
    scope(paths)
    for other, item in active.items():
        if int(other) in deps or overlap(item["paths"], paths):
            raise Stop(f"Blocked by #{other} @{item['owner']} {item['paths']}")
    active[n] = dict(owner=actor, paths=paths, branch="duo/" + n,
                     started=now(), deps=list(deps), assign=assign, progress="claimed", updated=now())


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def owned(active, n, actor):
    item = active.get(n)
    if not item or item["owner"].lower() != actor.lower():
        raise Stop("No matching reservation for this owner")
    return item


def api(endpoint, pages=False, payload=None, method="POST"):
    args = ["gh", "api", "--hostname", "github.com", endpoint]
    if pages:
        args += ["--paginate", "--slurp"]
    if payload is not None:
        args += ["--method", method, "--input", "-"]
    result = json.loads(run(*args, data=json.dumps(payload).encode() if payload is not None else None))
    return [v for page in result for v in page] if pages else result


def repo_name():
    url = run("git", "remote", "get-url", "origin").decode().strip()
    match = re.fullmatch(r"(?:https://github\.com/|(?:ssh://)?git@github\.com[:/])([\w.-]+/[\w.-]+)", url)
    if not match or run("git", "remote", "get-url", "--push", "origin").decode().strip() != url:
        raise Stop("Use a matching fetch/push origin on github.com")
    return match[1].removesuffix(".git")


def issue(repo, n):
    obj = api(f"repos/{repo}/issues/{n}")
    if "pull_request" in obj:
        raise Stop("Expected Issue, got PR")
    return obj


def eligible(repo, n, actor):
    obj = issue(repo, n)
    if obj["state"] != "open" or any(a["login"].lower() != actor.lower() for a in obj["assignees"]):
        raise Stop("Issue closed or assigned to another developer")
    paths, deps = task(obj["body"])
    for dep in deps:
        pre = issue(repo, dep)
        if pre["state"] != "closed" or pre.get("state_reason") == "not_planned":
            raise Stop(f"Unfinished dependency #{dep}")
    return paths, deps, not obj["assignees"]


def heads(ledger):
    refs = ledger.git("ls-remote", "--heads", "origin", "refs/heads/duo/*")
    return {ref.removeprefix("refs/heads/"): sha
            for sha, ref in (line.split() for line in refs.splitlines())}


def phase(row):
    item = row.get("reservation")
    if "warning" in row:
        return "attention"
    if not item:
        if row["waiting_for"] or row["conflicts"]:
            return "blocked"
        return "assigned" if row["assignees"] else "ready"
    if row["prs"]:
        return "working" if row["prs"][0]["draft"] else "review"
    if row.get("merged_pr"):
        return "integrated"
    if row.get("closed"):
        return "attention"
    return "working" if row.get("branch_head") or item["progress"] != "claimed" else "claimed"


def snapshot(repo, ledger):
    sha, state = ledger.read()
    items = state["active"]
    issues = {str(i["number"]): i for i in api(f"repos/{repo}/issues?state=open&per_page=100", True)
              if "pull_request" not in i}
    prs = api(f"repos/{repo}/pulls?state=open&per_page=100", True)
    branches = heads(ledger)
    rows = {}
    deps_cache = {}
    for n in sorted(set(issues) | set(items), key=int):
        obj = issues.get(n)
        item = items.get(n)
        if not item and "```duo" not in (obj["body"] or ""):
            continue
        if not obj:
            obj = issue(repo, n)
        row = dict(title=obj["title"], closed=obj["state"] == "closed")
        row["assignees"] = [a["login"] for a in obj["assignees"]]
        row["labels"] = [label["name"] for label in obj["labels"]]
        row["issue_updated"] = obj["updated_at"]
        try:
            paths, deps = task(obj["body"])
            row["paths"], row["blocked_by"] = paths, deps
            row["conflicts"] = [k for k, v in items.items() if k != n and overlap(paths, v["paths"])]
            for d in deps:
                if d not in deps_cache:
                    pre = issues.get(str(d)) or issue(repo, d)
                    deps_cache[d] = pre["state"] != "closed" or pre.get("state_reason") == "not_planned" or str(d) in items
            row["waiting_for"] = [d for d in deps if deps_cache[d]]
            if item and (item["paths"] != paths or item["deps"] != deps or row["waiting_for"]):
                row["warning"] = "Scope or dependency changed. Recheck before work."
        except Stop as e:
            row["warning"] = str(e)
        if item:
            row["reservation"] = item
            row["branch_head"] = branches.get(item["branch"])
            if any(a.lower() != item["owner"].lower() for a in row.get("assignees", [])):
                row["warning"] = "Assignee differs from reservation."
            row["prs"] = [dict(number=p["number"], draft=p["draft"], head=p["head"]["sha"],
                               updated=p["updated_at"]) for p in prs
                          if p["head"]["ref"] == item["branch"] and p["head"]["repo"]
                          and p["head"]["repo"]["full_name"].lower() == repo.lower()]
            if not row["prs"]:
                owner = repo.split("/")[0]
                closed = api(f"repos/{repo}/pulls?head={owner}:duo%2F{n}&state=closed&per_page=5")
                for pr in closed:
                    if pr.get("merged_at") and pr["merged_at"] >= item["started"]:
                        row["merged_pr"] = pr["number"]
                        break
        row["status"] = phase(row)
        rows[n] = row
    return {"repo": repo, "revision": sha, "tasks": rows}


def check(repo, ledger, n, actor, base, ci=False):
    sha, state = ledger.read()
    item = owned(state["active"], n, actor)
    paths, deps, _ = eligible(repo, n, actor)
    if paths != item["paths"] or deps != item["deps"] or any(str(d) in state["active"] for d in deps):
        raise Stop("Issue scope changed or dependency still reserved")
    if ci:
        event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf8"))
        pr = event["pull_request"]
        if pr["head"]["repo"]["full_name"] != repo or pr["head"]["ref"] != item["branch"]:
            raise Stop("Expected same-repository PR from the reserved branch")
        head = pr["head"]["sha"]
        base = pr["base"]["sha"]
        ledger.git("fetch", "--no-tags", "origin", f"refs/pull/{pr['number']}/head")
        if ledger.git("rev-parse", "FETCH_HEAD") != head:
            raise Stop("PR changed. Retry on the new revision.")
        # Compare actual Git objects without checking out or executing PR content.
        files = run("git", "diff", "--no-renames", "--name-only", "-z", base + "..." + head)
        for raw in files.split(b"\0"):
            if raw and not any(raw.startswith(p.encode()) if p.endswith("/") else raw == p.encode()
                               for p in paths):
                raise Stop("Out of scope: " + repr(raw))
    else:
        if ledger.git("branch", "--show-current") != item["branch"]:
            raise Stop("Switch to " + item["branch"] + " first")
        if not base:
            default = api("repos/" + repo)["default_branch"]
            ledger.git("fetch", "--no-tags", "origin", "refs/heads/" + default)
            base = ledger.git("rev-parse", "FETCH_HEAD")
        result = subprocess.run([sys.executable, HERE / "check_scope.py", "--base", base, "--allow", *paths])
        if result.returncode:
            return result.returncode
    if ledger.read()[0] != sha:
        raise Stop("Reservations changed during verification. Recheck.")
    print("Scope OK", n, actor, sha)
    return 0


PHASES = {"ready", "assigned", "blocked", "working", "claimed", "review", "integrated", "attention"}


def mirror(view):
    """Only touch Duo labels. Never replace the whole label list."""
    repo = view["repo"]
    existing = {label["name"] for label in api(f"repos/{repo}/labels?per_page=100", True)}
    for n, row in view["tasks"].items():
        label = "duo:" + row["status"]
        if label not in existing:
            api(f"repos/{repo}/labels", payload={"name": label, "color": "40638a"})
            existing.add(label)
        endpoint = f"repos/{repo}/issues/{n}/labels"
        if label not in row["labels"]:
            api(endpoint, payload={"labels": [label]})
        for old in row["labels"]:
            if old.startswith("duo:") and old[4:] in PHASES and old != label:
                run("gh", "api", "--hostname", "github.com", "--method", "DELETE",
                    endpoint + "/" + old)


def install_ci(board=False):
    files = {HERE / "duo.py": ".github/duo/duo.py",
             HERE.parent / "assets/duo-task.md": ".github/ISSUE_TEMPLATE/duo-task.md",
             HERE.parent / "assets/duo-scope.yml": ".github/workflows/duo-scope.yml"}
    if board:
        files[HERE.parent / "assets/duo-board.yml"] = ".github/workflows/duo-board.yml"
    for src, dst in files.items():
        path = Path(dst)
        if path.is_symlink() or any(parent.is_symlink() for parent in path.parents):
            raise Stop("Refusing to install through a symlink: " + dst)
        if path.exists() and path.read_text(encoding="utf8") != src.read_text(encoding="utf8"):
            raise Stop("Won't overwrite " + dst)
    for src, dst in files.items():
        path = Path(dst)
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            with path.open("xb") as f:
                f.write(src.read_bytes())
    print("Review the generated files under .github/ and commit them to your default branch")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    init = sub.add_parser("init")
    init.add_argument("--ci", action="store_true")
    init.add_argument("--board", action="store_true")
    sub.add_parser("board", help="Mirror status labels to Issues (writes to GitHub)")
    sub.add_parser("sync", aliases=["status"])
    sub.add_parser("watch").add_argument("--seconds", type=int, default=120)
    sub.add_parser("ci")
    for name in ["claim", "progress", "release", "check"]:
        cmd = sub.add_parser(name)
        cmd.add_argument("issue", type=int)
        if name == "claim":
            cmd.add_argument("--start", action="store_true", help="Create duo/N from the default branch")
        if name == "progress":
            cmd.add_argument("note")
        if name == "check":
            cmd.add_argument("--base")
    args = p.parse_args()
    ledger = Ledger()
    if ledger.git("rev-parse", "--show-prefix"):
        raise Stop("Run at the repository root")
    repo = repo_name()
    if args.cmd == "ci":
        event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf8"))
        pr = event["pull_request"]
        branch = re.fullmatch(r"duo/([1-9][0-9]*)", pr["head"]["ref"])
        if not branch:
            raise Stop("Expected duo/<issue> branch")
        return check(repo, ledger, branch[1], pr["user"]["login"], None, True)
    if args.cmd == "board":
        mirror(snapshot(repo, ledger))
        return 0
    if args.cmd in ("sync", "status", "watch"):
        previous = None
        while True:
            try:
                view = snapshot(repo, ledger)
            except (Stop, subprocess.TimeoutExpired) as e:
                if args.cmd != "watch":
                    raise
                print("Watch offline. Do not rely on old data:", e, file=sys.stderr, flush=True)
                previous = None
                time.sleep(max(30, args.seconds))
                continue
            if previous != view:
                print(json.dumps(view, ensure_ascii=False, indent=2), flush=True)
                previous = view
            if args.cmd != "watch":
                return 0
            time.sleep(max(30, args.seconds))
    actor = api("user")["login"]
    if args.cmd == "init":
        print(repo, ledger.update(actor, "Initialize Duo Dev", lambda _: None, initial=True))
        if args.ci or args.board:
            install_ci(args.board)
        return 0
    if args.issue < 1:
        raise Stop("Use a positive issue number")
    n = str(args.issue)
    if args.cmd == "check":
        return check(repo, ledger, n, actor, args.base)

    if args.cmd == "claim" and args.start:
        branch = "duo/" + n
        if ledger.git("status", "--porcelain"):
            raise Stop("Dirty working tree. Use a clean clone or worktree.")
        if ledger.git("branch", "--list", branch) or branch in heads(ledger):
            raise Stop("Branch exists. Verify handoff before reusing it.")
        default = api("repos/" + repo)["default_branch"]
        ledger.git("fetch", "--no-tags", "origin", "refs/heads/" + default)
        start = ledger.git("rev-parse", "FETCH_HEAD")

    assign = False

    def change(active):
        nonlocal assign
        if args.cmd == "claim":
            paths, deps, assign = eligible(repo, n, actor)
            reserve(active, n, actor, paths, deps, assign)
        else:
            item = owned(active, n, actor)
            if args.cmd == "release":
                assign = item["assign"]
                del active[n]
            else:
                if not 1 <= len(args.note.strip()) <= 500:
                    raise Stop("Provide 1 to 500 characters")
                item.update(progress=args.note.strip(), updated=now())

    sha = ledger.update(actor, f"Duo {args.cmd} task {n}", change)
    print(repo, args.cmd, n, actor, sha)
    if assign:
        # The ledger is authoritative. Updating the Issue is a separate projection.
        try:
            method = "POST" if args.cmd == "claim" else "DELETE"
            obj = api(f"repos/{repo}/issues/{n}/assignees",
                      payload={"assignees": [actor]}, method=method)
            if (actor in [a["login"] for a in obj["assignees"]]) != (method == "POST"):
                raise Stop("Check Issue assignment permissions")
        except (Stop, subprocess.TimeoutExpired, ValueError, KeyError) as e:
            print("Ledger saved. Issue assignee sync failed. Check manually:", e, file=sys.stderr)
    if args.cmd == "claim":
        print("Reserved. Use branch duo/" + n)
        if args.start:
            ledger.git("switch", "-c", branch, start)
            print("Switched to", branch, "from", start)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
    except (Stop, OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as e:
        print("Duo stopped:", e, file=sys.stderr)
        sys.exit(2)
