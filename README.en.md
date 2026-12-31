# Duo Dev

[简体中文](README.md) · **English** · [MIT](LICENSE) · [Contributing](CONTRIBUTING.md)

[![Tests](https://github.com/jasonxiehongshuo/duo-dev-skills/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/jasonxiehongshuo/duo-dev-skills/actions/workflows/tests.yml)
[![Release](https://img.shields.io/github/v/release/jasonxiehongshuo/duo-dev-skills)](https://github.com/jasonxiehongshuo/duo-dev-skills/releases/latest)
[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB)](#install)

**Two developers, two Codex sessions, one shared task list.**

Alice is building search. Bob is adding citations. Both agents want to edit `search/index.py`. With Duo Dev, Alice can reserve `search/` before writing code. Bob sees the conflict when he claims an overlapping task, while work under `answer/` can proceed independently.

~~~console
$ python duo.py claim 3
Duo stopped: Blocked by #1 @alice ['search/']
~~~

Duo Dev uses GitHub Issues for task definitions, a dedicated Git branch for reservations and optional Actions workflows for PR checks and labels. It runs without a separate server. It is designed for trusted teammates working in the same GitHub.com repository.

[Install](#install) · [Initialize](#initialize) · [Upgrade from 2.0](#upgrade-from-20) · [Walkthrough](#walkthrough) · [Reference](#reference) · [Troubleshooting](#troubleshooting)

## Install

Each developer needs their own GitHub account with write access, Git, Python 3.9+, Codex and a recent GitHub CLI supporting `gh api --paginate --slurp`. The CLI uses only the Python standard library. Both teammates should sign in to Git and gh with the same identity on their respective computers.

Send this message to Codex on **each computer**.

~~~text
Use $skill-installer to install https://github.com/jasonxiehongshuo/duo-dev-skills/tree/v2.1.0/skills/duo-dev
If an older version exists, back it up outside the skills search path first. Preserve local edits.
~~~

Open a fresh Codex session. For a manual install, extract the [release archive](https://github.com/jasonxiehongshuo/duo-dev-skills/archive/refs/tags/v2.1.0.zip) and copy the entire `skills/duo-dev` directory into `$CODEX_HOME/skills/` (default `~/.codex/skills/`).

In a terminal, set the script path once per session. Examples below use Bash.

~~~bash
D="${CODEX_HOME:-$HOME/.codex}/skills/duo-dev/scripts/duo.py"
python3 "$D" --help
gh auth status
gh api user --jq .login
~~~

PowerShell users can set the path as follows and replace `python3 "$D"` with `python $D`.

~~~powershell
$CodexDir = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$D = Join-Path $CodexDir 'skills/duo-dev/scripts/duo.py'
python $D --help
~~~

If needed, run `gh auth login`. Clone **your application repository** on both machines. From its root, check `git remote -v` and `gh repo view --json nameWithOwner,defaultBranchRef,viewerPermission`. Both clones must point to the same repository. Each clone must have matching fetch and push URLs for origin.

## Initialize

One person runs setup once in the application repository. Enable Issues and ensure the default branch has at least one commit. Reserve the name `duo-state` for Duo Dev.

| Choose one command | Effect |
|---|---|
| `python3 "$D" init` | Create a separate remote branch for reservations. No project files change. |
| `python3 "$D" init --ci` | Also generate an Issue template, the checker and the PR workflow locally. |
| `python3 "$D" init --board` | Include CI and add automatic Issue labels. This workflow needs permission to write Issues and read checks and statuses. |

The supplied PR check expects same-repository branches named `duo/N`, where N is the Issue number and the PR author owns its reservation. If you also accept forks, bots or other branch conventions, use basic setup first and adapt the workflow before enabling it.

For the full setup, start with a clean checkout. Substitute the actual default branch for main.

~~~bash
git switch main
git pull --ff-only origin main
git switch -c setup/duo-dev
python3 "$D" init --board
git add -- .github/duo/duo.py .github/ISSUE_TEMPLATE/duo-task.md .github/workflows/duo-scope.yml .github/workflows/duo-board.yml
git diff --cached
~~~

After inspecting the staged files, submit the setup PR.

~~~bash
git commit -m "Configure Duo Dev"
git push -u origin setup/duo-dev
gh pr create --base main --head setup/duo-dev --title "Configure Duo Dev" --body "Review scope rules and label permissions."
~~~

The other developer reviews the setup. On the first PR, the base branch has no checker, so validation reports a bootstrap skip. After merging, both developers switch to main, pull, and run `python3 "$D" sync`. An empty `tasks` object is normal in a new project.

Run `python3 "$D" doctor` to see the branch protection flag and rules link. To require enforcement, configure **Duo path reservation** as a required check and require an independent approval in GitHub. Verify both settings yourself. A protected branch may have unrelated rules.

## Upgrade from 2.0

1. Update both local skill installations. Existing reservation records are compatible.
2. If using generated files, have one maintainer run `python3 "$D" init --board --upgrade` on a clean configuration branch. Use `--ci` instead of `--board` for CI-only projects.
3. Inspect `git diff -- .github`. The updater recognizes stock v2.0 templates and stops on customized files. Merge customizations manually. If the scope check is enforced, first create and claim a configuration task covering the generated files.
4. Merge the configuration PR and refresh both clones. Reinstall the optional hook if its Python or skill path changed.

## Walkthrough

### 1. Agree on the interface

Use Codex prompts such as `$duo-dev plan` and `$duo-dev contract` to identify the application entry point, agree on field names and error handling, and define a test both implementations must pass. Assign shared types and configuration to one prerequisite task with one author and one reviewer.

### 2. Create the Issues

Create one Issue per outcome using the [template](skills/duo-dev/assets/duo-task.md). Include exactly one fenced duo block in each body. Copy the fences too. Suppose the shared contract is complete and released as #4.

**#5 · Search.** Return the source for a known query and distinguish a timeout from an empty result.

~~~~markdown
```duo
{"paths":["src/search/","tests/search/"],"blocked_by":[4]}
```
~~~~

**#6 · Answers.** Render citations from the agreed fixture. Display a helpful message when no documents match.

~~~~markdown
```duo
{"paths":["src/answer/","tests/answer/"],"blocked_by":[4]}
```
~~~~

Use actual Issue numbers. For tasks without prerequisites use `"blocked_by":[]`. Paths are repository-relative. Directories end in a slash. Files use exact names. Wildcards, absolute paths and parent traversal are rejected. Keep read-only dependencies outside the paths list.

### 3. Work in parallel

Each cell below is a message for Codex. Use the CLI equivalents in the reference only if you prefer the terminal. Run each write once.

| Stage | Alice | Bob |
|---|---|---|
| Refresh | `$duo-dev sync` | `$duo-dev sync` |
| Reserve and branch | `$duo-dev claim 5` | `$duo-dev claim 6` |
| Implement | `$duo-dev work 5` | `$duo-dev work 6` |
| Publish a note | `$duo-dev progress 5 Search tests passed` | `$duo-dev progress 6 Fixture ready` |
| Verify | `$duo-dev check 5` | `$duo-dev check 6` |
| Prepare the handoff | `$duo-dev handoff 5` | `$duo-dev handoff 6` |

Check the branch name, reservation owner and paths before editing. Use `sync` to verify that Bob can see Alice’s update. Only pushed commits and published progress are visible remotely. On the next day, resume with sync and work. Do not claim the same task again.

### 4. Cross-review and merge

Ask Codex explicitly to commit only the verified task changes, push the branch and open a PR. Include `Refs #5` or `Refs #6`, the test commands, results and outstanding risks. Keep the Issue open through acceptance.

Exchange PR links. Each reviewer can send the following message.

~~~text
$duo-dev review Inspect <PR URL> without changing it. Reproduce the normal,
empty-result and timeout paths. Report scope violations and untested behavior.
Do not approve or merge on my behalf.
~~~

After Alice's PR passes review and merges, Bob updates his clean task branch.

~~~bash
git switch duo/6
git fetch origin
git merge origin/main
python3 "$D" check 6
~~~

Stop if Git reports conflicts. Resolve them against the shared contract and recheck. Use `$duo-dev integrate` to exercise the combined version through the real application entry point. Push the verified changes and review the latest revision before merging.

### 5. Close and release

After task acceptance, its owner closes the Issue and releases the paths. Alice runs the following for #5. Bob repeats for #6.

~~~bash
gh issue close 5 --reason completed
python3 "$D" release 5
python3 "$D" sync
~~~

Closing an Issue does not release its paths. Releasing does not close the Issue or delete the branch. A follow-up integration task depending on [5, 6] becomes eligible after both are completed and released.

## Reference

Run these from the application root. N denotes the Issue number.

| Command after `python3 "$D"` | Behavior |
|---|---|
| `sync` or `status` | Refresh task, dependency, reservation, branch and PR data. Prints JSON. |
| `watch --seconds 120 --bell` | Poll at least 30 seconds apart. Print changes and optionally signal a terminal bell. Does not wake Codex. |
| `claim N --start` | Reserve, attempt assignment and create a local duo/N branch from the remote default branch. Omit --start for reservation only. |
| `progress N "note"` | Save up to 500 characters in shared Git history. Never include secrets. |
| `check N` | Verify owner, paths and changes including untracked non-ignored files. For a different target, fetch it first and pass --base origin/develop. |
| `hook` or `hook --remove` | Install or remove the optional local pre-commit guard. It checks the whole working tree on duo/N branches, needs network access and preserves existing hooks. |
| `board` | Write current Duo labels to GitHub Issues immediately. |
| `doctor` | Print the default branch protection flag and a link to repository rules. |
| `release N` | Release your reservation and attempt to remove the assignment added on claim. |
| `recover N --owner alice --revision SHA` | Admin-only recovery. Confirm the owner and use the full revision from sync. A stale revision aborts recovery. Recheck assignees and open PRs afterward. |

Planning, contracts, work, review, handoff and integration are Codex instructions, not Python subcommands.

## Troubleshooting

- **Two developers claim at once.** Writes must fast-forward the shared duo-state branch. A competing writer rereads reservations and retries up to four times. Never merge this branch into main, force-push it or edit it by hand.
- **A claim times out.** Run sync first. A reservation may already exist even if assignment or branch creation failed. GitHub assignees and labels do not override the reservation.
- **Scope needs to change.** Agree on the change first. Editing the Issue does not expand an active reservation. Coordinate release and re-claim, or create a separate shared-file task.
- **Labels lag behind.** Check sync. With Duo board enabled, state changes request a refresh. Issue events, closed PRs, scope workflow completion and scheduled runs also refresh labels. Dispatch requires workflow permissions. Closed and released tasks can retain their last label.
- **A PR is red.** The latest head is checked through GitHub Checks and commit statuses. Look for checking, ci-failed or attention. A review label is not an approval. Check the actual PR before merging.
- **Someone leaves.** Preserve their work and confirm a handoff first. Use admin recovery only if the owner cannot release. The replacement developer should claim without --start when reusing an existing branch. A different PR author may need to open a new PR.

## Verification and limits

The v2.1 rehearsal used two clones, one GitHub identity and real Issues, PRs and Actions. The local guard rejected an out-of-scope commit. A separate deliberately invalid PR produced a failed scope check and a ci-failed label. An independent second-account approval remains unverified.

A reservation cannot lock an editor. Ignored files, submodule internals and interface semantics need separate checks. Use this workflow with trusted collaborators. The board considers recent closed PRs and should not serve as an audit log.

To run the offline tests in the skill source repository, use Git and Python 3.11+ with `python -B -m unittest -v`. The suite uses isolated Git repositories and simulated GitHub responses.

Inspired by [Matt Pocock’s skills](https://github.com/mattpocock/skills). Duo Dev works independently. See the [contribution guide](CONTRIBUTING.md) and [MIT license](LICENSE).
