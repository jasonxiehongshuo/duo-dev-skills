# 参与 Duo Dev

欢迎改进双人协作体验，尤其是任务交接、并发领取、跨平台路径和 GitHub 工作流。

## 报告问题

请在 [Issues](https://github.com/jasonxiehongshuo/duo-dev-skills/issues) 提供最小复现。复制下面的清单，删去无关项。

- Duo Dev 版本、操作系统、Python、Git 和 gh 版本
- 两端使用同一账号还是不同账号
- 脱敏后的 Issue 范围与依赖
- A 和 B 的操作顺序，包括并发操作
- 预期结果、实际退出码、最短错误摘要
- 若涉及 PR，说明是本地检查、范围检查还是标签同步出现问题

不要上传访问令牌、完整环境变量、私有仓库地址或未经允许的代码。权限或凭据相关问题请优先使用 GitHub 私密漏洞报告渠道（若已开启），不要在公开 Issue 中展示可利用细节。

## 提交更改

1. 从最新 main 创建分支。一个 PR 解决一个可验证的问题。
2. 维护者测试需 Python 3.11+ 和 Git。在仓库根目录运行 `python -B -m unittest -v`。测试使用临时远端与模拟的 GitHub 数据，不需要把个人凭据写进夹具。
3. 修复并发问题时，加入两个克隆读到同一版本后竞争写入的用例。修改路径检查时，同时覆盖允许和拒绝两种结果。
4. 变更命令时，同步检查 README、[技能指令](skills/duo-dev/SKILL.md) 和 [协作说明](skills/duo-dev/references/github.md)。工作流模板位于 [assets](skills/duo-dev/assets/)。
5. 说明影响、复现步骤、测试结果和未验证项。工作流联调使用独立测试仓库，避免向真实项目发布测试任务。

提交贡献即表示你有权按本项目的 [MIT 许可证](LICENSE) 提供这些变更。
