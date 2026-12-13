**English** · [简体中文](docs/README.zh-CN.md)

<picture>
  <source media="(max-width: 600px)" srcset="docs/assets/hero-small.svg">
  <img src="docs/assets/hero.svg" alt="Cohort2Model — a research skill for clinical prediction">
</picture>

**Which patients count, what was known at prediction time, and which model is worth trying?**

Cohort2Model helps you answer those questions before training. It inspects permitted data, looks up recent studies, explains reasonable alternatives and turns your choices into reproducible Python or R code.

[**Download the full Skill**](https://github.com/hujizhou35-cmd/Cohort2Model/releases/download/v1.0.0/cohort2model-v1.0.0.skill) · [Plugin ZIP](https://github.com/hujizhou35-cmd/Cohort2Model/releases/download/v1.0.0/cohort2model-plugin-v1.0.0.zip) · [Preview SKILL.md](https://github.com/hujizhou35-cmd/Cohort2Model/releases/download/v1.0.0/SKILL.md) · [Release notes](https://github.com/hujizhou35-cmd/Cohort2Model/releases/tag/v1.0.0)

## Start with a question

Install **one** full package. The `.skill` file is a ZIP containing the `cohort2model/` folder. For Claude Code, extract it into `.claude/skills/` inside a project, start a fresh session and try the prompt below. The plugin also bundles the full Skill. The single `SKILL.md` download is for reading only.

> /cohort2model I have a cohort table and raw pulse signals. Does adding the waveform help predict my outcome? Ask what you may access first. Show me the alternatives and wait for my choices before writing the pipeline.

[Installation and other clients](docs/install.md) · [Working with sensitive data](docs/use.md) · [Six runnable studies](examples/README.md)

## Who decides what?

<picture>
  <source media="(max-width: 600px)" srcset="docs/assets/workflow-small.svg">
  <img src="docs/assets/workflow.svg" alt="You set access and goals, choose the design and approve training. The Skill inspects the data and literature, checks code and compares results.">
</picture>

- **You** define the research question, permissible data, training location and cumulative pilot budget. You choose the design and approve formal runs, including any multi-model comparison.
- **The Skill** checks patient and time boundaries, searches current sources when allowed, explains tradeoffs, writes code, tests it and repairs technical problems. It records which observations reached each learned step.
- **The lead agent** manages execution. It can delegate research, coding, tests and independent review within the same client. If review is unavailable it discloses that limitation and continues with self-checks.

## A comparison that almost looks like a tie

In a **synthetic** example, 120 people have clinical records and 96 also have a pulse signal. The table-only model and the combined model both appear to score **0.816**. Look at who was evaluated.

| Evaluation | n | AUROC |
| --- | ---: | ---: |
| Table · all | 36 | 0.816 |
| Table · paired | 28 | 0.776 |
| PPG · paired | 28 | 0.709 |
| Both · paired | 28 | 0.816 |

To ask whether the waveform adds information, compare the last three rows on the **same people**. The combined model scored higher on this small split. For a tool meant to cover everyone, keep a table-only option and check how it performs in people without signals. [Reproduce the comparison](examples/README.md#paired-comparison)

## What has been checked?

The six simulated studies cover classification, regression, right-censored survival, raw PPG, DICOM pixels and multimodal fusion. The image study also compares image-only, table-only and combined inputs. [Read the verification report](docs/validation.md) for actual client runs, adverse cases and limits.

A local file can enter a hosted model's context. Agree access before sharing anything. The checks require Python 3.10+ and do not provide a security sandbox. These examples test software behavior and provide no evidence of clinical validity.

[Methods and sources](docs/methods.md) · [MIT license](LICENSE) · [Report an issue](https://github.com/hujizhou35-cmd/Cohort2Model/issues)
