"""Read-only ownership check. Run from a Git working tree root."""
import argparse
import os
import subprocess
import sys


def git(*args):
    return subprocess.check_output(["git", *args])


def paths(*args):
    return {os.fsdecode(p) for p in git(*args).split(b"\0") if p}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True)
    parser.add_argument("--allow", nargs="+", required=True)
    parser.add_argument("--committed", action="store_true")
    args = parser.parse_args()
    for rule in args.allow:
        if (set(rule.rstrip("/").split("/")) & {"", ".", ".."}
                or any(c in rule for c in "\\*?[]:") or "//" in rule):
            parser.error("Use relative files or directories ending in /")
    if git("rev-parse", "--show-prefix").strip():
        parser.error("Run from the repository root")
    base = git("rev-parse", "--verify", "--end-of-options",
               args.base + "^{commit}").strip().decode()
    start = git("merge-base", base, "HEAD").strip().decode()
    diff = ["diff", "--name-only", "--no-renames", "-z"]
    changed = paths(*diff, start, "HEAD", "--")
    if not args.committed:
        changed |= paths(*diff, "--cached", "HEAD", "--")
        changed |= paths(*diff, "--")
        changed |= paths("ls-files", "--others", "--exclude-standard", "-z")
    outside = [p for p in sorted(changed) if not any(
        p.startswith(rule) if rule.endswith("/") else p == rule
        for rule in args.allow)]
    print(f"Checked {len(changed)} paths, {len(outside)} outside scope")
    for path in outside:
        print("OUT", ascii(path))
    return int(bool(outside))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, subprocess.CalledProcessError) as error:
        print(error, file=sys.stderr)
        sys.exit(2)
