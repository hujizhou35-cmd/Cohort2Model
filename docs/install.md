# Installation

[简体中文](install.zh-CN.md) · [Home](../README.md) · [Verified environments](validation.md)

Use **one** copy in a client. The standalone package and plugin contain identical research instructions, references and checks. Neither includes model weights, an API key or a background service.

| File | Use |
| --- | --- |
| [Full Skill](https://github.com/hujizhou35-cmd/Cohort2Model/releases/download/v1.0.0/cohort2model-v1.0.0.skill) | Recommended for a project or a compatible Skill importer. Contains one `cohort2model/` folder. |
| [Plugin ZIP](https://github.com/hujizhou35-cmd/Cohort2Model/releases/download/v1.0.0/cohort2model-plugin-v1.0.0.zip) | Full Skill plus client manifests. Claude Code can load this archive directly for a session. |
| [SKILL.md](https://github.com/hujizhou35-cmd/Cohort2Model/releases/download/v1.0.0/SKILL.md) | Read the entry instructions. It lacks the supporting references and programs. |

## Claude Code

For a project install, open the `.skill` file as ZIP. Rename a copy to `.zip` if the archive utility needs that extension. Extract so the project has `.claude/skills/cohort2model/SKILL.md` and the adjacent `references/` and `scripts/`. A personal installation can use `~/.claude/skills/cohort2model/`. Start a new session and invoke `/cohort2model`.

For one session with the downloaded plugin, run from a clean study directory, adjusting the file location.

```sh
claude --plugin-dir ./cohort2model-plugin-v1.0.0.zip
```

Use `/cohort2model:cohort2model` for the plugin. For a persistent plugin installation, the repository includes a Claude marketplace manifest. In a supported Claude Code session use the following two commands, then start a new session.

```text
/plugin marketplace add hujizhou35-cmd/Cohort2Model
/plugin install cohort2model@cohort2model
```

**For work across sessions, use a persistent installation.** In one test a resumed Claude Code session reused an expired temporary ZIP path. If a reference disappears, start a new session with the installed Skill or reload the ZIP. Resolve files from the current installation and verify the version before resuming the original study. Keep its decisions, output files and remaining budget intact.

See the [Claude Code skills guide](https://code.claude.com/docs/en/skills) and [CLI reference](https://code.claude.com/docs/en/cli-reference).

## Codex

For a project, place the extracted folder at `.agents/skills/cohort2model/`. In a new session ask `$cohort2model` to discuss your question and access boundaries. On a Codex CLI with plugins, you can instead extract the Plugin ZIP to an empty folder and register that folder. Keep it available as the marketplace source.

```sh
codex plugin marketplace add ./cohort2model-plugin
codex plugin add cohort2model@cohort2model
codex plugin list
```

For exact client behavior check [OpenAI's Skill guide](https://learn.chatgpt.com/docs/build-skills) and [plugin guide](https://learn.chatgpt.com/docs/plugins). Some clients expose a picker instead of slash commands.

## Other hosts and prerequisites

Use a compatible [Agent Skills](https://agentskills.io/specification) importer or its documented directory. The host supplies file access, code execution, web search and any delegation. Verify discovery, relative file access and execution separately. No dedicated cross-client runner is included. DeepSeek Harness and Antigravity are untested.

Use **Python 3.10+** for the generic local checks. The standard library is enough for the core runner, CSV/TSV and JSON checks. Install only approved extras in an isolated environment when needed.

| Need | Additional tools |
| --- | --- |
| Memory observations | `psutil` for RAM and sampled process memory |
| XLSX | `openpyxl` for verified value-only sheets |
| DICOM pixels | `pydicom` and `numpy` plus a decoder when the transfer syntax requires it |
| R studies | `Rscript` and approved packages for that design |
| Six repository examples | [Separate setup and commands](../examples/README.md) |

Verify the selected interpreter and actual Skill copy. From the extracted Skill folder run `python scripts/c2m.py --version`. On Windows, use `py -3` or the complete interpreter path if `python` points to an older installation. The expected output is `Cohort2Model 1.0.0`. Then ask the client to read `references/verification.md` and audit its four fictional records in an empty directory. Expected Brier score **0.07625**. This confirms a local check, not real-world performance.

Direct invocation requires a Python environment that can import files next to the script. In our test, adding `-I` hid the bundled `capacity` module. To avoid writing bytecode, use `python -B scripts/c2m.py --version` in an approved environment. Keep any required isolation rules in place.

Keep studies outside the installation folder. When updating, compare release hashes, retain the prior version and decision history, and check any in-progress approvals against changed code. If the wrong command appears, remove the extra copy from the client's search path and start a fresh session.
