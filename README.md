# Duo Dev

**简体中文** · [English](README.en.md) · [v2.1 更新与迁移](#从旧版升级)

**两个人，各用一个 Codex，共享一份 GitHub 任务进度。**

[![Tests](https://github.com/jasonxiehongshuo/duo-dev-skills/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/jasonxiehongshuo/duo-dev-skills/actions/workflows/tests.yml)
[![Release](https://img.shields.io/github/v/release/jasonxiehongshuo/duo-dev-skills?label=release)](https://github.com/jasonxiehongshuo/duo-dev-skills/releases/latest)
[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB)](#安装与升级)
[![License: MIT](https://img.shields.io/badge/license-MIT-238636)](LICENSE)

A 负责检索，B 负责回答。两个人的 AI 都想改 `search/index.py`。谁先动手，另一人怎么知道？

Duo Dev 将 Issue 里的路径变成一份两台电脑都能检查的预约记录。领取时发现重叠，开发时检查本地改动，提 PR 时由 GitHub Actions 再检查一次。适合在同一仓库协作、愿意互相审查的两位开发者。无需额外部署服务。

[安装](#安装与升级) · [项目初始化](#初始化) · [完整实战](#第一次合作) · [实测与限制](#实测与限制) · [贡献](CONTRIBUTING.md) · [MIT 许可证](LICENSE)

## 先看一次冲突

在已初始化的项目中，A 领取 #1 的 `search/`，B 同时领取 #2 的 `answer/`。两个任务都能开始。B 再尝试领取 #3 的 `search/index.py`，终端会显示类似结果：

~~~console
$ python duo.py claim 3
Duo stopped: Blocked by #1 @alice ['search/']
~~~

B 可以继续做 #2，或者与 A 商量如何拆分 #1。双方都不需要把整段聊天发给对方。

| 操作 | 由谁完成 | 对方会看到什么 |
|---|---|---|
| 领取 | 开发者通过 Codex 或 CLI 申请 | 预约人、分支名、可写路径和冲突 |
| 开发 | 开发者主动发布进度并推送代码 | 最新进度与远端提交，未推送内容仍留在本机 |
| 交付 | 另一人复核 PR，Actions 校验范围 | PR 状态、检查结果和可复现的测试证据 |
| 结案 | 验收后关闭 Issue 并释放 | 依赖任务解除阻塞，目录可再次领取 |

## 快速开始

1. **两人各安装一次**，把下面的消息发给 Codex。已安装过旧版请先看[升级说明](#安装与升级)。

   ~~~text
   请用 $skill-installer 安装 https://github.com/jasonxiehongshuo/duo-dev-skills/tree/v2.1.0/skills/duo-dev
   ~~~

2. **一人初始化一次**，在你们自己的项目根目录发出 `$duo-dev init 只创建共享预约分支`。如需 PR 检查或自动标签，请按[初始化](#初始化)选择对应模式。
3. **创建一个 Issue**，把下方完整内容复制到正文，替换路径。保存后两人各发一次 `$duo-dev sync`，确认看见同一任务。

   ~~~~markdown
   ```duo
   {"paths":["src/search/","tests/search/"],"blocked_by":[]}
   ```
   ~~~~

4. **由一人领取**，例如 `$duo-dev claim 5`。另一人再次 `$duo-dev sync`，核对预约人和范围。数字换成实际 Issue 编号。

## 使用手册

**第一次使用**　[安装与升级](#安装与升级) → [准备项目](#准备项目) → [初始化](#初始化) → [第一次合作](#第一次合作) → [交叉审查与合并](#交叉审查与合并) → [验收与释放](#验收与释放)

**已经装好**　[每日操作](#每日操作) · [命令表](#命令表) · [常见问题](#常见问题) · [v2.1.0 下载](https://github.com/jasonxiehongshuo/duo-dev-skills/releases/tag/v2.1.0)

> **先分清两个仓库。** 从本仓库安装技能。初始化、建 Issue、领任务、推代码都在你们共同开发的项目里完成。业务代码和进度只需提交到自己的项目。

## 每日操作

表格中以 `$duo-dev` 开头的内容分别发给各自的 Codex。示例中的 5 和 6 是任务的 Issue 编号，请换成你们项目中的实际编号。

| 时机 | A 的电脑 | B 的电脑 |
|---|---|---|
| 开工 | `$duo-dev sync` | `$duo-dev sync` |
| 首次领取 | `$duo-dev claim 5` | `$duo-dev claim 6` |
| 开发或续做 | `$duo-dev work 5` | `$duo-dev work 6` |
| 发布进展 | `$duo-dev progress 5 已完成检索，待联调` | `$duo-dev progress 6 模拟数据已通过，待接真实检索` |
| 提交前自查 | `$duo-dev check 5` | `$duo-dev check 6` |
| 交接 | `$duo-dev handoff 5 整理测试证据和未验证项` | `$duo-dev handoff 6 整理测试证据和未验证项` |
| 双方已提交 PR | `$duo-dev review 只读审查 B 的 PR` | `$duo-dev review 只读审查 A 的 PR` |
| 联调 | `$duo-dev integrate 验证组合版本，暂不合并` | 复现原入口，检查输出和异常路径 |
| 验收并关闭 Issue 后 | `$duo-dev release 5` | `$duo-dev release 6` |

已经领取的任务，第二天从 `sync` 和 `work` 继续。**无需每天重新领取或释放**。提交、推送、发起合并请求（PR）和合并需要单独授权，具体示例见下文。

## 安装与升级

### 两人分别安装

每台电脑准备 Python 3.9 或更高版本、Git、支持 `gh api --paginate --slurp` 的 GitHub CLI（`gh`）和 Codex。无需安装 Matt Pocock Skills。

复制到各自的 **Codex 对话框**：

~~~text
请用 $skill-installer 安装 https://github.com/jasonxiehongshuo/duo-dev-skills/tree/v2.1.0/skills/duo-dev
如果已有旧版，请先把旧目录备份到技能搜索路径之外，保留本地修改，再安装。安装后检查 SKILL.md 和 scripts/duo.py 是否可用。
~~~

重新打开 Codex 会话。若手动安装，下载 [v2.1.0 源码](https://github.com/jasonxiehongshuo/duo-dev-skills/archive/refs/tags/v2.1.0.zip)，把完整的 `skills/duo-dev` 文件夹放入 `$CODEX_HOME/skills/`，默认位置为 `~/.codex/skills/duo-dev/`。脚本、参考文档和工作流模板需要一起保留。

### 两人分别验证

下文标为 **PowerShell** 的代码在终端运行，和发给 Codex 的消息是两种操作方式。**同一个写入动作只执行一次。**

~~~powershell
python --version
git --version
gh --version
$CodexDir = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$D = Join-Path $CodexDir 'skills/duo-dev/scripts/duo.py'
python $D --help
~~~

看到 `init`、`sync`、`claim`、`check`、`release` 等子命令即可。**每个新开的 PowerShell 窗口都要重新设置上面的 `$CodexDir` 和 `$D`。** macOS / Linux 终端可以这样设置：

~~~bash
D="${CODEX_HOME:-$HOME/.codex}/skills/duo-dev/scripts/duo.py"
python3 "$D" --help
~~~

下文的 `python $D` 在 macOS / Linux 上相应换为 `python3 "$D"`。

## 从旧版升级

先让两台电脑都安装 v2.1.0。工作流模板随技能分发，已有项目里的副本需要一位维护者单独更新。若只使用基础预约模式，原 `duo-state` 无需迁移。

在干净的项目配置分支执行下列命令。已有 PR 校验但未使用自动标签的项目，将 `--board` 换成 `--ci`。

~~~powershell
python $D init --board --upgrade
git diff -- .github
python $D doctor
~~~

升级只自动替换与原始 v2.0 模板匹配的文件。遇到自行修改的文件会停止，请比较后手动合并。通过现有项目的审批流程合入默认分支；若已强制要求 `duo/N`，先为这次配置变更创建任务并预约生成文件。其他开发者再同步默认分支。

**v2.1 新增的操作**

| 命令 | 适用场景 |
|---|---|
| `python $D hook` | 在当前克隆安装可选的 pre-commit 钩子，在 duo/N 分支执行联网范围检查。会检查整个工作树，包括未暂存文件。保留现有钩子和自定义 hooksPath |
| `python $D hook --remove` | 移除 Duo 安装的钩子。移动 Python 或技能目录前先移除，之后重新安装 |
| `python $D doctor` | 查看默认分支保护标记和仓库规则入口。仍需人工核对必需检查与审批人数 |
| `python $D watch --bell` | 监控数据变化，在支持的终端发出提示音。不会向另一个 AI 会话发送指令 |
| `python $D recover 5 --owner alice --revision 完整版本号` | 仅仓库管理员在交接确认后回收遗留预约。替换为 `sync` 返回的完整 revision 和实际 owner。版本变化则停止，重新核对。回收后检查 Issue 原负责人与在途 PR |

## 准备项目

**A 负责建仓，B 接受邀请。** 已有老师或团队的项目时，先确认双方获准写入的仓库和目标分支。没有上游写权限时，两人可以在获准使用的同一个团队仓库协作，再按上游要求提交成果。

1. A 在 GitHub.com 创建或选定一个已有提交的项目，启用 Issues，邀请 B 并授予写权限。新仓库可以先添加一个 README。
2. 两人用各自账号登录。若 `gh auth status` 提示未登录，运行 `gh auth login`。确认 Git 推送身份与 `gh` 身份一致。
3. 两人分别克隆**同一个仓库**。已有本地副本时跳过克隆，直接进入根目录。

~~~powershell
# 示例，先替换 OWNER 和 REPO
git clone https://github.com/OWNER/REPO.git
Set-Location REPO
gh auth status
gh api user --jq .login
gh repo view --json nameWithOwner,defaultBranchRef,viewerPermission
git remote -v
git status -sb
~~~

**核对结果**　两边用户名不同，项目名相同，均有写权限。`origin` 使用 GitHub.com 的 HTTPS 或 SSH 地址，同一台电脑上拉取和推送地址一致。下文假定默认分支为 `main`，如果不同请替换。

## 初始化

**只由 A 在项目根目录执行一次。** 先确认 `duo-state` 没有被其他工具占用。已初始化的项目直接运行 `sync`。

| 选择 | PowerShell 命令 | 项目变化 |
|---|---|---|
| 只同步和预约 | `python $D init` | 在 GitHub 创建独立的 `duo-state` 分支 |
| 加入 PR 检查 | `python $D init --ci` | 另在本地生成 Issue 模板、检查脚本和 PR 工作流 |
| 再加入自动标签 | `python $D init --board` | 包含以上功能，另生成写入 Issue 状态标签的工作流 |

**选择建议**　两人专用、所有 PR 都按 `duo/<Issue编号>` 命名的项目可用 `--board`。若老师的项目还接受其他分支、机器人或外部贡献，先用基础模式。默认 PR 检查要求来源为同一仓库、分支名符合约定且 PR 作者是预约人。自动标签需要允许 Actions 写入 Issues。

### A 生成并提交配置，B 审查

下面用完整模式演示。可以把整段发给 Codex：

~~~text
$duo-dev init 请核对当前仓库和默认分支，在独立的 setup/duo-dev 分支上初始化双人协作。
启用 PR 范围检查和自动标签。只提交本次生成的四个文件，推送配置分支并创建 PR，交给另一人审查，暂不合并。
~~~

<details>
<summary>也可以采用 PowerShell 手动完成初始化与提 PR</summary>

确认工作树干净后开始。每条命令成功后再继续。

~~~powershell
git switch main
git pull --ff-only origin main
git switch -c setup/duo-dev
python $D init --board
git status --short
git add -- .github/duo/duo.py .github/ISSUE_TEMPLATE/duo-task.md .github/workflows/duo-scope.yml .github/workflows/duo-board.yml
git diff --cached
~~~

核对差异只包含预期配置，再运行以下命令。

~~~powershell
git commit -m "Configure Duo Dev collaboration"
git push -u origin setup/duo-dev
gh pr create --base main --head setup/duo-dev --title "启用 Duo Dev 双人协作" --body "请核对任务模板、PR 检查与 Issue 标签写入权限。"
~~~

</details>

B 检查以下四个文件。基础模式没有这些文件，`--ci` 模式没有最后一项。

| 文件 | 审查重点 |
|---|---|
| `.github/ISSUE_TEMPLATE/duo-task.md` | 任务范围和依赖的填写方式 |
| `.github/duo/duo.py` | 仓库内运行的检查脚本 |
| `.github/workflows/duo-scope.yml` | PR 范围检查，使用目标分支的脚本 |
| `.github/workflows/duo-board.yml` | 更新 Issue 标签，需要写入 Issues 的权限 |

首次配置 PR 的目标分支还没有检查脚本，工作流会提示跳过。B 审查后由有权限的人合并。后续业务 PR 应实际执行 `Duo path reservation`。若要阻止检查失败的 PR 合入主分支，由管理员将该检查设为必需，并配置另一人审批。

### 双方确认初始化成功

两边都在干净工作树里运行：

~~~powershell
git switch main
git pull --ff-only origin main
python $D sync
~~~

两边都能看到同一 `repo` 和预约记录的 `revision`。没有新预约写入时两边的版本应一致。新项目显示 `"tasks": {}` 属于正常现象。**不要把 `duo-state` 合入 `main`，也不要手改、强推或删除它。**

## 第一次合作

下面用“把知识库问答接入老师现有的应用”走一遍。A 负责检索，B 负责回答与引用。两人各自拥有可独立验收的功能，轮流负责联调。

### 第一步　一起确定入口、契约和分工

由一人主持，同一份方案交给另一人核对。先发给 Codex：

~~~text
$duo-dev plan 请读现有项目，找出真实调用入口、旧系统回归测试和最小接入点。
A 负责真实检索，B 负责回答与引用。列出双方各自能演示的结果、可写目录、共享文件和任务依赖。
安排第一次真实联调。先给方案，不改代码。
~~~

双方确认后继续：

~~~text
$duo-dev contract 约定检索结果的字段、排序规则、来源、空结果和超时行为。
设计一组模拟检索与真实检索共用的测试。将公共接口、适配器和原入口接入放进单独的前置任务。
请先给出任务草案，标明每项由谁实现、谁验收。
~~~

建议的任务顺序如下。编号只是示例，**以 GitHub 实际分配的 Issue 编号为准**。PR 和 Issue 各有自己的编号。

| Issue | 交付结果 | 作者 → 审查人 | 前置任务 |
|---|---|---|---|
| #4 | 原入口调用模拟检索，固定接口和测试样例 | A → B | 无 |
| #5 | 真实检索返回带来源的片段 | A → B | #4 |
| #6 | 生成回答并引用来源，能处理空结果 | B → A | #4 |
| #7 | 原入口连接两边的真实实现，验证失败路径与回退 | B → A | #5、#6 |

### 第二步　创建 GitHub Issues

可在项目的 Issues 中选择 [Duo Dev 任务模板](skills/duo-dev/assets/duo-task.md)，或让 Codex 创建：

~~~text
$duo-dev plan 请把已确认的四项任务按依赖顺序创建为当前 GitHub 项目的 Issues。
每项写明验收样例、负责人、审查人和只读依赖。正文只放一个 duo 代码块，以 GitHub 实际返回的编号填写 blocked_by。
创建后列出链接和可并行任务，不要代替双方领取。
~~~

手动填写时，**把下面的内容连同首尾的三个反引号一起复制到对应的 Issue 正文**，每张任务只放一个。#4 的可写路径取自项目实际入口；下面假设 #4 已建立了公共契约。

**#5 检索**　输入“开放时间”，预期命中 `guide.md`；服务超时能与零命中区分。

~~~~markdown
```duo
{"paths":["src/search/","tests/search/"],"blocked_by":[4]}
```
~~~~

**#6 回答**　使用同一套样例，命中时展示来源，无匹配时提示缺少依据。

~~~~markdown
```duo
{"paths":["src/answer/","tests/answer/"],"blocked_by":[4]}
```
~~~~

- `paths` 使用仓库相对路径。目录以 `/` 结尾，单个文件写完整路径。禁止绝对路径、`..` 和通配符。只读依赖写在正文里。
- `blocked_by` 是同仓库 Issue 编号的数字数组。没有依赖填 `[]`。前置任务需要完成关闭并释放预约。
- 已经在 GitHub 指派给 A 的任务仍需由 A 领取。**指派表达分工，领取才会预约路径。**

### 第三步　先完成前置任务，再并行开发

A 对 #4 走一遍下方的领取、开发、提 PR、审查和验收流程。B 验证原入口能收到模拟结果。关闭并释放 #4 后，#5 和 #6 才可同时开工。

两人在各自的电脑上分别发送：

| 顺序 | A 的 Codex | B 的 Codex |
|---|---|---|
| 1 | `$duo-dev sync 列出我可以领取的任务` | `$duo-dev sync 查看依赖和已预约目录` |
| 2 | `$duo-dev claim 5` | `$duo-dev claim 6` |
| 3 | `$duo-dev work 5 实现真实检索并跑契约测试` | `$duo-dev work 6 用模拟检索实现引用和无结果提示` |

Codex 的 `claim 5` 默认执行 `python $D claim 5 --start`，从最新默认分支创建并切换到本地 `duo/5`。B 会在 `duo/6` 上工作。**开工前核对** `git branch --show-current` 和 `sync` 返回的 `reservation.owner`、`reservation.paths`。已有分支时见[常见问题](#常见问题)。

### 第四步　用一次进度更新验证两台电脑能互相看见

A 完成相关测试后，在自己的 Codex 中发布真实进展：

~~~text
$duo-dev progress 5 检索的命中和空结果测试已通过，超时测试还没跑，等待 B 联调。
~~~

B 在另一台电脑上发送：

~~~text
$duo-dev sync 请告诉我 #5 的负责人、最新进度、预约范围，以及我能否修改 src/search/query.py。
~~~

B 应看到 A 刚发布的文字和 `src/search/`。如果新任务申请 `src/search/query.py`，其 `conflicts` 会包含 `"5"`，领取时会被拒绝。两人同时抢同一任务时，后写入的一方会重新检查远端状态。不同任务范围互不重叠时可以并行。

需要持续观察时，在单独的 PowerShell 窗口设置好 `$D`，进入项目根目录并运行：

~~~powershell
python $D watch --seconds 120
~~~

`watch` 首次显示快照，之后只在变化时输出，按 Ctrl+C 停止。**它不会主动唤醒另一台电脑的 Codex。** GitHub 能同步已发布的进度、已推送的分支和 PR。对方看不到本地未推送的代码或私有聊天。不要在进度中写入密钥或隐私信息。

## 交叉审查与合并

### 1. 作者自查并创建 PR

A 在自己的任务分支发给 Codex：

~~~text
$duo-dev handoff 5 先同步并检查预约和实际改动，运行检索相关测试。
列出改动路径、测试命令与结果、未验证项和回退方式。若检查通过，只提交本任务改动，
推送 duo/5 并向 main 创建 PR。正文写 Refs #5，保留 Issue 到验收后关闭。把 PR 链接发给我，先不要合并。
~~~

B 将任务号和分支换成 6 与 `duo/6`，测试换成回答与引用。两人都应使用自己的 GitHub 账号创建本人任务的 PR。

<details>
<summary>PowerShell 示例：A 手动自查、提交和创建 PR</summary>

先按项目要求运行测试，再执行范围检查。检查失败时先处理冲突。

~~~powershell
git branch --show-current
git status --short
python $D check 5
git add -- src/search/ tests/search/
git diff --cached
~~~

确认暂存内容只属于本任务后继续。在 `gh pr create` 的交互提示中填写说明，写入 `Refs #5`、复现步骤、测试结果和未验证项。

~~~powershell
git commit -m "实现带来源的知识检索"
git push -u origin duo/5
gh pr create --base main --head duo/5 --title "实现带来源的知识检索"
~~~

</details>

### 2. 交换 PR 链接，另一人验收

B 打开 A 发来的 PR，向 Codex 发送下文。A 以同样方式审查 B 的 PR。替换实际链接，**不要把任务编号当成 PR 编号**。

~~~text
$duo-dev review 请只读审查这个 PR：<粘贴 PR 链接>。
从调用方复现成功、空结果和超时三条路径。核对字段含义、修改范围和测试是否覆盖旧入口。
按严重程度列出阻塞问题、文件位置和复现方式。不要改代码、批准或合并。
~~~

审查人亲自核对结果，在 GitHub 提出修改意见或批准。作者修复后重新推送，审查人复核最新提交。范围检查只能验证路径，无法发现同名字段含义不同等业务问题。

### 3. 串行合并，在第二个 PR 上重测

假设 A 的 PR 先通过。B 完成审批，由有权限的人合入 `main`。B 在自己的 `duo/6` 分支上，确认工作区干净后更新：

~~~powershell
git switch duo/6
git fetch origin
git merge origin/main
~~~

若有冲突，先暂停推送。双方按接口契约逐段确认，必要时增加回归测试。若冲突处理需要修改预约外的文件，按[常见问题](#常见问题)处理。合并成功后发给 Codex：

~~~text
$duo-dev integrate 请用包含 A 最新改动的组合版本验证检索、回答和原入口。
区分模拟实现与真实实现的测试结果，列出仍需 #7 完成的接入工作。先不要合并。
~~~

检查与相关测试通过后，B 执行 `python $D check 6` 和 `git push origin duo/6`。A 重新审查最新差异，确认检查通过再合并。若目标分支再次变化，重新验证受影响的路径。

## 验收与释放

**每张任务按自己的验收标准结案。** #5 和 #6 先分别通过各自的行为与契约测试；#7 负责最后的真实系统联调。把所有验收都推迟到 #7 会导致它一直等待前置任务。

以 A 的 #5 为例，确认成果已合入并通过验收后，在 PowerShell 运行：

~~~powershell
gh issue close 5 --reason completed
python $D release 5
python $D sync
~~~

若 Issue 已关闭，跳过第一行。B 对 #6 执行相同操作。关闭 Issue 不会自动释放路径，`release` 也不会关闭 Issue、删除分支或移交代码。

现在 B 同步并领取 #7，连接真实模块；A 从干净环境按交接说明复现。验收后按同样流程提交、交叉审查、合并、关闭和释放。

- [ ] 原入口接受真实输入，结果包含正确来源。
- [ ] 无匹配和超时行为可区分，旧功能回归通过。
- [ ] 双方能定位最终提交、PR、测试证据和回退步骤。
- [ ] 两台电脑执行 `sync` 后，已完成任务不再占用目录。

## 命令表

`$duo-dev …` 发给 Codex，`python $D …` 在 PowerShell 运行。`plan`、`contract`、`work`、`handoff`、`review`、`integrate` 由 Codex 按技能指令执行，没有同名 Python 子命令。

| PowerShell | 用途 |
|---|---|
| `python $D init` | 创建预约分支。可选 `--ci` 或 `--board` 生成配置 |
| `python $D sync` 或 `python $D status` | 只读查询开放任务、未释放预约、依赖、冲突、已推送分支和 PR，输出 JSON |
| `python $D watch --seconds 120` | 持续观察，最短间隔 30 秒，网络错误时提示并重试 |
| `python $D claim 5 --start` | 领取、尝试同步 Issue 负责人并创建本地分支。不加 `--start` 只领取 |
| `python $D progress 5 "当前结果和下一步"` | 负责人发布最多 500 个字符，写入共享 Git 历史 |
| `python $D check 5` | 核查预约、负责人、依赖、分支和实际改动。默认对比最新远端默认分支 |
| `python $D check 5 --base origin/develop` | 针对其他目标分支检查。先用 `git fetch origin` 刷新该引用 |
| `python $D board` | 立即写入 GitHub Issue 状态标签 |
| `python $D release 5` | 释放自己的预约，尝试撤回领取时新增的指派，保留领取前已有的指派 |

**三种状态各看哪里**

| 想知道什么 | 查看位置 |
|---|---|
| 能否开始写、谁占用路径 | `sync` 的 `reservation`、`waiting_for`、`conflicts` 和 `warning`。以远端 `duo-state` 的预约为准 |
| 已实现了什么、需要谁配合 | `reservation.progress`、`branch_head`、`prs` 和 PR 测试记录 |
| 是否已经结案 | Issue 的关闭状态和剩余预约。已关闭且已释放的任务不再出现在快照中 |

启用 Duo board 后，领取、进度、释放和回收会尝试主动触发标签刷新。Issue 事件、PR 关闭、范围检查完成和每小时两次的计划任务也会触发同步。需要工作流的 Checks 和 Commit statuses 读取权限、Issues 写入权限，以及发起工作流运行的权限。调度存在延迟，命令若报告刷新失败，请先查看 `sync`，再运行 `board`。标签使用 `duo:` 前缀。

| 状态 | 如何处理 |
|---|---|
| ready / assigned / blocked | 可领取、已预分配或存在冲突与依赖 |
| claimed / working | 已预约或正在开发 |
| checking / ci-failed | 当前 PR 提交还没有可用结论，或已有检查失败。不要合并 |
| review / integrated | 可审查或已合并。仍需人工验收 |
| attention | 检查结果不可读、范围变化或其他需要核对的异常 |

## 实测与限制

在一个独立的 GitHub 私有仓库中，用同一账号的两个独立克隆跑过 v2.1.0。测试使用真实的 Git 推送、Issues、PR 和 Actions。以下是这次运行的结果，**没有验证两个不同账号之间的审批权限**。

| 测试 | 结果 |
|---|---|
| 两个克隆并发申请不同目录 | 两份预约都保留，B 从 `sync` 读到了 A 发布的进度 |
| B 申请 A 已预约目录中的单个文件 | 领取被拒绝，提示冲突任务和预约人 |
| 前置 Issue 尚未完成时领取联调任务 | 被拒绝。前置任务完成关闭并释放后可领取 |
| B 在本地新建越界文件，再故意提交一次越界修改 | 本地检查和 PR 检查分别报告了具体路径。撤销越界提交并更新基线后检查通过 |
| 两边互相检出对方提交，先合入检索、再合入回答 | 最新组合版本通过来源引用和空结果两条用例 |

**排查时按这个顺序判断**

1. **看预约，再看标签。** 实测前置任务释放后，联调任务的标签由 `blocked` 更新为 `ready`。标签是异步副本，已关闭且已释放的任务可能保留上一次的标签。
2. **核对 PR 当前提交。** 测试中，故意越界的 PR 在 `sync` 和 GitHub 上都显示 `ci-failed`。检查状态来自当前提交的 Checks 和 Commit Status API，不能替代 GitHub 的合并规则。请把 Duo path reservation 配为必需检查。
3. **看实际验收证据。** 预约检查只能比对路径。两个实现即使都没越界，也可能对返回字段或错误处理有不同理解。至少从对方的干净工作目录跑一次真实组合测试。

[预约协议与异常恢复](skills/duo-dev/references/github.md) · [公开仓库的自动化测试记录](https://github.com/jasonxiehongshuo/duo-dev-skills/actions/workflows/tests.yml)

## 常见问题

| 现象 | 处理方式 |
|---|---|
| Codex 找不到技能，或终端提示找不到脚本 | 检查是否安装了完整目录、是否设置了自定义 CODEX_HOME。重新打开会话，在当前终端重新定义 `$D` |
| 提示 `No duo-state branch` | 先核对 `git remote -v`。确认是同一项目后，由一人运行 `init` |
| 已建 Issue，但同步列表没有它 | 查看是否为开放的同仓库 Issue，正文中是否有唯一的 `duo` 围栏和合法 JSON。普通 Issue 不会自动变成任务 |
| 领取时显示 `Blocked by` | 查对应任务的依赖与路径。父目录包含子文件，不能同时预约。等待验收释放，或让双方重新拆分互不重叠的任务 |
| 领取超时、指派失败或切分支失败 | 先 `sync` 核对是否已预约。已预约时修复指派或切换分支，不重复领取。标签和手改负责人都不能转移预约 |
| 需要修改公共接口或扩大可写范围 | 暂停有冲突的部分。双方先确认影响与迁移方式，优先拆成独立前置任务。修改现有 Issue 的路径不会改变旧预约，需要协调后释放并重新领取 |
| 想把未完成的任务交给对方 | 原作者推送安全的交接提交、发布进度，保留开放 Issue 并释放。核对预分配后，接手人使用不带 `--start` 的 `claim`，再切到已确认的任务分支。已有 PR 的作者若与新预约人不符，需由接手人重新提 PR |
| GitHub PR 范围检查失败 | 检查 PR 作者、同仓库分支 `duo/编号`、Issue 是否仍开放、预约和实际差异。改名会核对旧路径和新路径。修复后重新运行检查 |
| 预约成功后另一人仍能编辑文件 | 预约约束协作流程，无法锁住对方编辑器。配合必需检查和人工审查保护主分支。忽略文件、子模块内部和业务语义需另查 |

## 测试与参考

- [完整的 GitHub 协作细则](skills/duo-dev/references/github.md) · [契约和交接示例](skills/duo-dev/references/cards.md) · [任务模板](skills/duo-dev/assets/duo-task.md)
- [技能指令](skills/duo-dev/SKILL.md) · [协调脚本](skills/duo-dev/scripts/duo.py) · [离线范围检查](skills/duo-dev/scripts/check_scope.py) · [工作流模板](skills/duo-dev/assets/)
- 维护者可在**技能源码仓库**根目录使用 Python 3.11+ 运行 `python -B -m unittest -v`。测试使用两个独立克隆和临时 Git 远端，模拟 Issue 与 PR 响应，不创建真实任务。
- 本项目借鉴 [Matt Pocock Skills](https://github.com/mattpocock/skills) 的需求讨论、任务拆分和测试反馈方法，可独立使用。

## 参与项目

遇到误判时，欢迎提交[可复现的 Issue](https://github.com/jasonxiehongshuo/duo-dev-skills/issues/new)。请先移除令牌、私有地址和业务数据。想改进命令、文档或测试，请阅读[贡献指南](CONTRIBUTING.md)。

## 许可证

本项目采用 [MIT License](LICENSE)。允许使用、修改、商用及再分发。分发软件副本或实质性部分时请保留版权和许可声明。完整条款以 LICENSE 为准。
