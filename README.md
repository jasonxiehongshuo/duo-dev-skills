# Duo Dev · 双人 AI 协作开发

两个开发者，各自使用 AI，在一个项目里交付两项核心成果。用一个 `$duo-dev` 入口明确谁改哪里、两个模块如何对接、谁负责验收。

适合从零开始分工，也适合把独立开发的模块接入老师或团队的已有系统。借鉴 [Matt Pocock Skills](https://github.com/mattpocock/skills) 的需求讨论、规格、垂直切片和测试反馈方法。可独立使用，无需安装上游技能。

## 在 Codex 中安装

两人分别在自己的 Codex 中发送下面这句话，安装完成后重启 Codex。若已安装，直接使用。更新时指定新版本，并保留自己的本地修改。

~~~text
请用 $skill-installer 安装 https://github.com/jasonxiehongshuo/duo-dev-skills/tree/v1.0.0/skills/duo-dev
~~~

也可以在用户目录手动安装。以下 PowerShell 命令适用于默认目录，首次安装时运行。已有同名目录会停止。

~~~powershell
$dest = Join-Path $HOME '.codex/skills/duo-dev'
if (Test-Path $dest) { throw '已安装，请先核对版本' }
$tmp = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
git clone --depth 1 --branch v1.0.0 https://github.com/jasonxiehongshuo/duo-dev-skills.git $tmp
if ($LASTEXITCODE -ne 0) { throw '下载失败' }
New-Item -ItemType Directory -Force -Path (Split-Path $dest) | Out-Null
Copy-Item -Recurse -LiteralPath (Join-Path $tmp 'skills/duo-dev') -Destination $dest
~~~

## 第一次合作

在**你们要开发的项目**中打开 Codex。下面是可直接发送给 Codex 的消息，英文阶段名只是提示词的一部分。将 A、B、任务号和分支名替换为实际值。

**1 · 两人共同规划。** 一人主持，另一人核对。在同一个会话里生成一份方案。

~~~text
$duo-dev plan 我们要把知识库问答接入老师的应用。A 负责检索，B 负责回答和引用。先只读检查原入口和现有测试，给出共同基线、两人的验收样例、任务依赖和第一次真实联调计划。列出不能并行写入的文件。
~~~

**2 · 确认契约并共享。** 双方确认后，将规格、接口和任务卡放到双方都能读取的仓库或任务系统。确保另一台电脑能看到同一版本。

~~~text
$duo-dev contract 根据刚才的计划，把已确认的检索接口、空结果与超时行为、模拟和真实实现共用的测试样例写入项目文档，并生成独立任务卡。标记未决问题，不改业务代码。
~~~

**3 · 各自开工。** 例如 01 契约已合并，02 模拟接入与 03 真实检索没有写入交集。各自在自己的工作目录和任务分支发送一条消息。

~~~text
$duo-dev work 我是 A，只实现任务 03。先检查基线和任务授权范围，完成后执行测试和越界检查，给 B 写交接记录。
~~~

~~~text
$duo-dev work 我是 B，只实现任务 02。用模拟检索打通原入口。不要改 A 的模块或双方已确认的字段。
~~~

**4 · 交换审查。** A 审 B，B 审 A。给出真实分支或 PR 链接。

~~~text
$duo-dev review 我是 B，请只读审查 A 的 feat/03-retrieval 相对 origin/main 的变化。重点检查空结果、排序方向和超时，给出可复现的阻塞问题。
~~~

**5 · 在最新组合版本上验收。** 每轮轮换负责人。

~~~text
$duo-dev integrate 任务 02 已合入，请核对任务 03 与最新目标分支组合后的原入口、真实检索和失败场景。列出审批证据、未验证项和回退方式，先不要合并。
~~~

## 只读 Git 范围检查

在目标仓库根目录执行。需要 Python 3.9+ 和 Git，脚本只使用标准库。目录加尾部斜杠，单个文件写完整相对路径。用已确认的目标分支替换 origin/main。

~~~powershell
python "$HOME/.codex/skills/duo-dev/scripts/check_scope.py" --base origin/main --allow src/search/ tests/search/ docs/search.md
~~~

默认检查从共同祖先到 HEAD 的差异，以及暂存、未暂存和未被忽略的新文件。加 `--committed` 只看已提交差异。跨目录重命名会同时核对旧路径和新路径。不会自动拉取远端，检查前核实目标引用是否最新。

| 退出码 | 含义 |
|---|---|
| 0 | 在检查范围内未发现越界 |
| 1 | 存在范围外路径，逐项核对 |
| 2 | 参数或 Git 检查失败，不能视为通过 |

脚本不判断业务语义、不检查子模块内部，也不会阻止推送。两人的会话不会自动同步，仍需通过 Git 和任务记录交接。需要强制审批时在目标仓库单独配置分支保护。

## 仓库内容

- [技能指令](skills/duo-dev/SKILL.md)
- [任务卡、契约和交接示例](skills/duo-dev/references/cards.md)
- [范围检查脚本](skills/duo-dev/scripts/check_scope.py)
- 在本仓库运行 `python test_scope.py`，测试使用独立的临时 Git 仓库。

