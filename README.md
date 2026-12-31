# Duo Dev 2.0 · 两个人、两台电脑、一个任务列表

在同一个 GitHub 项目里，两位开发者各自使用 Codex。A 领取 `src/search/` 后，B 再申请 `src/search/query.py` 会看到占用人和任务号。B 仍可并行开发 `src/answer/`。两边通过 GitHub 同步已发布的进度，无需额外服务器。

[安装与升级](#安装与升级) · [第一次合作](#第一次合作) · [命令表](#命令表) · [预约细则与恢复](skills/duo-dev/references/github.md)

## 安装与升级

两台电脑各安装一次。需要 Python 3.9+、Git，以及支持 `gh api --paginate --slurp` 的 GitHub CLI。两人使用各自的 GitHub 账号，拥有同一项目的写权限。Git 推送账号和本机 gh 登录账号应一致。

**在 Codex 中发送**

~~~text
请用 $skill-installer 安装 https://github.com/jasonxiehongshuo/duo-dev-skills/tree/v2.0.0/skills/duo-dev
若已有 v1，请先把旧目录备份到技能发现路径之外，保留本地改动，再安装并验证新版。
~~~

重新打开 Codex 会话。也可以从 [v2.0.0 源码](https://github.com/jasonxiehongshuo/duo-dev-skills/archive/refs/tags/v2.0.0.zip) 解压，将整个 `skills/duo-dev` 目录复制到 `$CODEX_HOME/skills/`，默认是 `~/.codex/skills/`。不能只复制 SKILL.md。

**进入你们实际开发的项目根目录**，两边分别检查以下命令。没有登录时先运行 `gh auth login`。

~~~powershell
gh auth status
gh api user --jq .login
git remote -v
$D = "$HOME/.codex/skills/duo-dev/scripts/duo.py"
python $D --help
~~~

示例使用 Windows PowerShell 的默认安装路径。macOS / Linux 可先设 `D="$HOME/.codex/skills/duo-dev/scripts/duo.py"` 再运行 `python3 "$D" sync`。自定义了 CODEX_HOME 时相应替换。

## 第一次合作

### 1 · 一个人初始化

使用已有提交、启用 Issues 的 GitHub.com 仓库。两人各自克隆同一仓库，origin 的拉取和推送地址一致。先确认没有其他用途的 duo-state 分支。

~~~text
$duo-dev init 在当前项目初始化双人预约，启用 PR 范围检查和自动标签，生成文件后列出差异。
~~~

对应命令为 `python $D init --board`。按需要选择一种模式。

| 模式 | 对项目的影响 |
|---|---|
| `init` | 只在远端创建独立的 duo-state 分支。两台电脑已可同步和预约 |
| `init --ci` | 额外在本地生成 Issue 模板、检查器和 PR 范围检查工作流 |
| `init --board` | 包含 --ci，额外生成同步 Issue 状态标签的工作流，需允许 Actions 写 Issues |

选择后两种时，先审查生成的 `.github/duo/duo.py`、`.github/ISSUE_TEMPLATE/duo-task.md` 和 `.github/workflows/duo-*.yml`，按项目流程合入默认分支。另一人再同步默认分支。初始化不会自动提交这些文件或配置分支保护。首次安装 PR 的目标分支还没有检查器时会显示跳过提示。

**适用范围**　PR 工作流要求所有接受校验的 PR 来自同仓库的 `duo/<Issue编号>` 分支，作者为预约人。若项目还接受外部贡献、机器人或其他分支命名，先用基础模式，按项目约定调整工作流。

### 2 · 把任务发布到项目 Issues

在 Codex 中先执行 `$duo-dev plan` 和 `$duo-dev contract` 确定接口和分工。使用 [任务模板](skills/duo-dev/assets/duo-task.md) 创建两张 Issue。每张正文里只放一个完整的 duo 代码块。以下编号为示例，实际以 GitHub 返回为准。

**#5 实现检索**，A 负责用真实文档返回带来源的结果。

```duo
{"paths":["src/search/","tests/search/"],"blocked_by":[]}
```

**#6 实现回答生成**，B 负责基于已确认的契约和模拟检索输出引用。

```duo
{"paths":["src/answer/","tests/answer/"],"blocked_by":[]}
```

目录以 / 结尾，文件用完整相对路径，不接受通配符。公共接口由单独任务负责。若 #6 依赖 #5 结束，将其改为 `"blocked_by":[5]`。依赖须完成关闭且已释放预约。

### 3 · 两人各自在项目里领取

| 时机 | A 的 Codex | B 的 Codex |
|---|---|---|
| 开始 | `$duo-dev sync` | `$duo-dev sync` |
| 领取并建分支 | `$duo-dev claim 5` | `$duo-dev claim 6` |
| 实施 | `$duo-dev work 5` | `$duo-dev work 6` |
| 进度 | `$duo-dev progress 5 检索通过，待联调` | `$duo-dev progress 6 已接入模拟结果` |
| 交付前 | `$duo-dev check 5` | `$duo-dev check 6` |
| 交叉审查 | `$duo-dev review 审查 B 的 PR` | `$duo-dev review 审查 A 的 PR` |
| 验收后 | `$duo-dev release 5` | `$duo-dev release 6` |

表格里的是发给 Codex 的消息。领取并建分支等价于 `python $D claim 5 --start`。需要干净工作树，会从最新默认分支创建本地 `duo/5`。已有分支或使用其他基线时只执行 `python $D claim 5`，核实后自行切换。不会自动推送业务代码。

### 4 · 观察进度并确认冲突检查生效

A 发布进度后，B 执行 `$duo-dev sync` 应看到 A 的用户名、任务号、预约路径和进度。持续观察可在单独终端运行以下命令，按 Ctrl+C 停止。

~~~powershell
python $D watch --seconds 120
~~~

如果后续任务请求 `src/search/query.py`，快照会显示 `conflicts: ["5"]`。领取会被拒绝，直到 A 完成或移交并释放。检查只覆盖可见的 Git 路径，不能发现所有接口语义冲突。

按原有流程提交、推送任务分支并创建 PR。另一人核对契约和真实入口。先合入一个 PR 后，另一个 PR 要基于最新目标重新验证。通过联合验收后再关闭 Issue 并释放预约。

## 命令表

在目标项目根目录使用。以下 N 为同仓库 Issue 编号。

| PowerShell | 作用 |
|---|---|
| `python $D sync` 或 `status` | 读取开放任务、预约、依赖、冲突、已推送的分支和 PR，输出 JSON |
| `python $D watch --seconds 120` | 至少间隔 30 秒轮询，只在变化时打印新快照 |
| `python $D claim N --start` | 预约，尝试同步负责人，创建并切换本地分支 |
| `python $D progress N "当前结果和下一步"` | 由负责人发布进度，最多 500 字符，写入共享 Git 历史 |
| `python $D check N` | 检查负责人、分支、依赖、范围、已提交和未提交改动。默认使用远端最新默认分支 |
| `python $D board` | 立即将当前状态映射为 GitHub Issue 标签 |
| `python $D release N` | 释放自己的预约，尝试撤回领取时新增的指派，保留原先预分配 |

### 同步是怎样工作的

- **实时读取**　sync 每次从 GitHub 读取状态。Skill 在开工、交接和集成前刷新。watch 输出到终端，不会自动唤醒另一个 Codex 会话。未提交的本地文件和未发布的聊天内容不会共享。
- **预约并发**　duo-state 是独立的 Git 分支，不合入业务分支。两人从同一版本提交时，仅一个不同的子提交能先快进写入。另一人重读并复核，互不重叠的任务可以继续。不要手改、强推或删除此分支。
- **状态可见性**　Issue assignee 是辅助信息。若写入失败，以预约记录为准。开启 Duo board 后，PR 范围检查完成时、定时（每小时两次）或手动触发标签更新，GitHub 调度可能延迟。标签包含 ready、assigned、claimed、working、blocked、review、integrated 和 attention。
- **边界**　范围预约面向互信团队，不能物理锁住编辑器。需要强制门禁时，管理员应配置分支保护，将 Duo path reservation 设为必需检查，并要求对方审批。检查只针对当次版本，变更后重新运行。不要在进度或 Issue 中写入密钥、隐私数据或未授权内容。

## 测试与参考

运行 `python -B -m unittest -v`（测试需 Python 3.11+）。测试使用两个独立克隆与临时 Git 远端，模拟 GitHub Issue 和 PR 响应，不会创建真实任务。

- [技能指令](skills/duo-dev/SKILL.md) · [GitHub 详细规则](skills/duo-dev/references/github.md) · [契约和交接示例](skills/duo-dev/references/cards.md)
- [协调脚本](skills/duo-dev/scripts/duo.py) · [离线范围检查](skills/duo-dev/scripts/check_scope.py) · [工作流模板](skills/duo-dev/assets/)
- 本项目借鉴 [Matt Pocock Skills](https://github.com/mattpocock/skills) 的规格、任务拆分和测试反馈方法，可独立安装。
