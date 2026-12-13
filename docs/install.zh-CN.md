# 安装与检查

[English](install.md) · [回到主页](README.zh-CN.md) · [实测范围](validation.zh-CN.md)

同一个客户端安装**一种形式**即可。独立版和插件版的研究指令、参考资料与检查脚本一致。包内不含模型权重、密钥或后台服务。

| 文件 | 适合的用法 |
| --- | --- |
| [完整 Skill](https://github.com/hujizhou35-cmd/Cohort2Model/releases/download/v1.0.0/cohort2model-v1.0.0.skill) | 推荐。解压后只有一个 `cohort2model/` 文件夹，也可以由支持的工具直接导入。 |
| [插件 ZIP](https://github.com/hujizhou35-cmd/Cohort2Model/releases/download/v1.0.0/cohort2model-plugin-v1.0.0.zip) | 完整 Skill 加上客户端配置。Claude Code 可以在单次会话中直接加载。 |
| [SKILL.md](https://github.com/hujizhou35-cmd/Cohort2Model/releases/download/v1.0.0/SKILL.md) | 只读入口说明。单独下载后缺少配套程序与参考资料。 |

## Claude Code

用解压工具打开 `.skill`，必要时把副本的扩展名改为 `.zip`。将里面的整个文件夹放进项目，确认入口是 `.claude/skills/cohort2model/SKILL.md`，旁边有 `references/` 和 `scripts/`。也可安装到个人目录 `~/.claude/skills/cohort2model/`。新开会话，输入 `/cohort2model`。

如果只想在当前会话试用插件，在干净的研究目录运行下面的命令。请按下载位置调整文件路径。

```sh
claude --plugin-dir ./cohort2model-plugin-v1.0.0.zip
```

插件的调用名是 `/cohort2model:cohort2model`。单次加载不会永久安装。需要长期使用时，可在支持插件市场的 Claude Code 中使用仓库自带的市场配置，然后新开会话。

```text
/plugin marketplace add hujizhou35-cmd/Cohort2Model
/plugin install cohort2model@cohort2model
```

**需要跨会话继续研究时，建议用目录式 Skill 或长期安装的插件。** 一次实测中，Claude Code 恢复会话后沿用了上次临时解压的路径，原文件已经失效。遇到这种情况，请新开会话，从当前安装位置加载 Skill 或重新加载 ZIP。核对版本后接着原研究记录继续，保留原来的决定、产物和剩余额度。

相关说明见 [Claude Code 技能文档](https://code.claude.com/docs/en/skills)和[命令行参考](https://code.claude.com/docs/en/cli-reference)。

## Codex

可以把完整文件夹放到项目的 `.agents/skills/cohort2model/`，在新会话中输入 `$cohort2model`，让它先讨论问题与权限。支持插件的 Codex CLI 也可以使用下列方式。先把插件 ZIP 解压到空文件夹 `cohort2model-plugin`，安装后保留这个市场来源目录。

```sh
codex plugin marketplace add ./cohort2model-plugin
codex plugin add cohort2model@cohort2model
codex plugin list
```

实际入口随客户端版本变化。可查阅 [OpenAI 的 Skill 说明](https://learn.chatgpt.com/docs/build-skills)与[插件说明](https://learn.chatgpt.com/docs/plugins)。

## 其他客户端与环境

遵循 [Agent Skills 规范](https://agentskills.io/specification)的客户端可以使用其导入功能或规定目录。文件读取、运行代码、联网和委派都由客户端提供。安装后分别检查能否发现技能、读取相对路径和执行脚本。首版不含跨工具自动调度，未实测 DeepSeek Harness 和 Antigravity。

通用检查需要 **Python 3.10 及以上**。核心运行程序、CSV/TSV 与 JSON 检查只用标准库。按任务在获准的独立环境中安装其他依赖。

| 需要的能力 | 额外依赖 |
| --- | --- |
| 观察内存 | `psutil` 提供可用内存与运行时抽样 |
| 读取 XLSX | `openpyxl`，先确认表格里的数值，核实公式与错误单元格 |
| 读取 DICOM 像素 | `pydicom` 和 `numpy`，压缩格式可能还需要解码器 |
| R 建模 | `Rscript` 和本研究实际需要的包 |
| 运行全部模拟研究 | [单独的环境和命令](../examples/README.zh-CN.md) |

先进入解压得到的 Skill 文件夹，运行 `python scripts/c2m.py --version`。Windows 如果指向旧版 Python，请用 `py -3` 或完整解释器路径。预计显示 `Cohort2Model 1.0.0`。再让客户端读取 `references/verification.md`，在空目录复现其中四条虚构记录的核查。Brier 分数应为 **0.07625**。这个结果只用于核对安装。

直接运行脚本时，请使用允许读取同目录模块的 Python 环境。实测中，给命令加 `-I` 会使 `c2m.py` 找不到随包的 `capacity` 模块。需要避免写入字节码时，可使用 `python -B scripts/c2m.py --version`。请遵守实际环境的隔离要求。

研究目录和安装目录应当分开。升级时核对附件摘要，保留旧版本和研究记录，确认在研项目的授权仍适用。若出现两个同名入口，从客户端的发现路径里移除多余副本，再新开会话。
