[English](../README.md) · **简体中文**

<picture>
  <source media="(max-width: 600px)" srcset="assets/hero-small.svg">
  <img src="assets/hero.svg" alt="Cohort2Model 临床预测建模助手">
</picture>

**哪些患者应该纳入？预测时能拿到哪些信息？哪些模型值得花时间试？**

Cohort2Model 会先帮你把这些问题讲清楚。它检查你允许查看的数据，检索近期相似研究，解释各条路线的取舍。你选好方案后，它再用 Python 或 R 写出能复跑的研究代码。

[**下载完整 Skill**](https://github.com/hujizhou35-cmd/Cohort2Model/releases/download/v1.0.0/cohort2model-v1.0.0.skill) · [插件 ZIP](https://github.com/hujizhou35-cmd/Cohort2Model/releases/download/v1.0.0/cohort2model-plugin-v1.0.0.zip) · [预览 SKILL.md](https://github.com/hujizhou35-cmd/Cohort2Model/releases/download/v1.0.0/SKILL.md) · [首版说明](https://github.com/hujizhou35-cmd/Cohort2Model/releases/tag/v1.0.0)

## 从一个研究问题开始

完整 Skill 和插件**任选一种**。`.skill` 是压缩包。使用 Claude Code 时，将里面的 `cohort2model/` 文件夹放进项目的 `.claude/skills/`，新开会话后可以直接这样问。单独的 `SKILL.md` 仅供阅读，缺少检查程序和参考资料。

> /cohort2model 我有一份临床表格和原始脉搏波，想知道加入波形能否改善预测。先问清楚你可以看什么，再把可行方案和取舍讲给我听。等我选好后再写研究代码。

[安装与其他客户端](install.zh-CN.md) · [数据权限和实际使用](use.zh-CN.md) · [六个可复跑的模拟研究](../examples/README.zh-CN.md)

## 谁负责哪一步？

<picture>
  <source media="(max-width: 600px)" srcset="assets/workflow-small.zh-CN.svg">
  <img src="assets/workflow.zh-CN.svg" alt="研究者约定权限和目标、选择研究方案、确认训练和预算。助手核查数据和文献，写代码、做检查、比较结果。">
</picture>

- **你决定**研究问题、数据范围、训练地点和试跑的累计上限。研究路线由你选，正式训练和多个模型的比较都要经过你确认。
- **助手负责**核对患者和时间，获准后实时检索，解释清洗、插补、筛选和建模的取舍。它会写代码、测试、修复，并核对每一步实际使用了哪些人。
- **主 Agent 统一管理运行**，可以在同一工具中委派文献调查、代码编写、测试和独立审查。无法委派时，它会明确告知并切换为单 Agent 自查。

## 两个 0.816，真的是平手吗？

在这个**模拟研究**中，120 人有临床表格，其中 96 人也有脉搏波。只用表格和加入波形的模型，AUROC 看起来都是 **0.816**。先看它们各自在谁身上做了评估。

| 内部评估 | n | AUROC |
| --- | ---: | ---: |
| 全体 · 表格 | 36 | 0.816 |
| 配对 · 表格 | 28 | 0.776 |
| 配对 · 波形 | 28 | 0.709 |
| 配对 · 融合 | 28 | 0.816 |

想知道波形有没有帮助，建议只比较后三行，因为评估的是**同一批人**。这次小样本里融合模型得分较高。如果希望覆盖全部患者，还应保留表格方案，并单独检验它在缺少波形的人群中表现如何。[复跑这个比较](../examples/README.zh-CN.md)

## 已经检查了哪些能力？

六个模拟研究覆盖临床分类、连续变量回归、右删失生存分析、原始 PPG、DICOM 影像和多模态融合。影像案例还比较了单用影像、单用表格与两者融合。客户端实测、错误输入和局限见[验收报告](validation.zh-CN.md)。

本地文件的内容可能进入远程模型的上下文。请先约定权限。检查工具需要 Python 3.10 及以上版本，数据隔离仍需依靠实际运行环境。模拟测试只能说明软件在相应条件下的表现，不能证明模型有临床效用。

[方法和来源](methods.zh-CN.md) · [MIT 许可证](../LICENSE) · [反馈问题](https://github.com/hujizhou35-cmd/Cohort2Model/issues)
