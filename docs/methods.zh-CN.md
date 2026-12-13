# 设计依据与维护

[English](methods.md) · [主页](README.zh-CN.md) · [验收报告](validation.zh-CN.md)

一项研究能不能复核，取决于研究者能否追清楚几件事。哪些人进入了分析？做预测时已经知道什么？插补和筛选用了谁的数据？哪一步消耗了多少算力？最后又在哪些人身上比较？

Cohort2Model 将通用核查写成小程序，把需要专业判断的研究选择留给研究者。每个项目按实际方案生成代码。六个模拟研究单独存放，新项目不会继承它们的参数或授权。

## 每次查什么，哪些需要更新

| 安装包提供 | 开始研究时重新决定或核实 |
| --- | --- |
| 访问范围、研究决定、输入文件摘要和试跑用时记录 | 允许看哪些数据，可以在哪里运行，允许向搜索工具发送什么 |
| 患者和时间检查、拟合与评估名单对照 | 预测时点、结局、缺失机制、清洗、筛选、模型、验证与阈值 |
| 常用指标复算、打包一致性检查 | 最新相似研究、新模型、独立比较、可用实现、硬件需求与费用 |

[证据查找指南](../skills/cohort2model/references/evidence.md)要求在得到授权后，用当前工具实时检索，并记录日期、链接、版本、实际读到的部分和没有查到的内容。论文只看到摘要时，不能据此补写作者没交代的插补方法。影响因子也要能核实年份和来源。重启旧项目时保留原分析，换方法前先说明影响。

查新不会改变已经安装的文件。客户端改变加载规则、依赖发生变化、检查程序漏掉错误或方法学建议被推翻时，才涉及相应的软件维护。发现一个新问题，应把它做成可复跑的反例，并重新验证受影响的研究。出现一个新模型，通常只需要在相关研究中核实和比较。

## 科研依据

- 用 [TRIPOD+AI](https://www.tripod-statement.org/) 核对研究报告是否透明，用 [PROBAST+AI](https://pubmed.ncbi.nlm.nih.gov/40127903/) 评估质量、偏倚风险和适用性。引用指南本身无法证明研究已经符合要求。
- [临床交叉验证教程](https://ai.jmir.org/2023/1/e49023/)和 [scikit-learn 的数据泄漏示例](https://scikit-learn.org/stable/common_pitfalls.html)解释了为何要检验完整流程。示例会记录进入插补、标准化和模型拟合的实际人员。
- 评价概率预测时，同时关注排序和[校准](https://scikit-learn.org/stable/modules/calibration.html)。用[生存一致性指数](https://scikit-survival.readthedocs.io/en/stable/api/generated/sksurv.metrics.concordance_index_censored.html)时，核对风险方向、可比较的患者对和并列情况。某个时点的校准需要单独检查。遇到[竞争风险](https://www.bmj.com/content/377/bmj-2021-069249)还要先明确预测目标。
- [pydicom 像素说明](https://pydicom.github.io/pydicom/stable/guides/user/working_with_pixel_data.html)有助于区分原始存储值和校正后的物理量。其他格式的波形可参考 [WFDB](https://wfdb.readthedocs.io/en/latest/io.html)。本项目公开案例实测的是数字采样 CSV 和模拟 DICOM。

## 与现有项目的关系

以下项目提供了有用的思路。安装包没有打入它们的代码或权重，也不要求使用其中任何一项。

| 项目 | 可以借鉴什么 |
| --- | --- |
| [OHDSI PatientLevelPrediction](https://github.com/OHDSI/PatientLevelPrediction) | 明确目标队列、结局、风险时间窗和验证集。使用 OMOP 数据时可考虑它的 R 工作流。 |
| [PyHealth](https://github.com/sunlabuiuc/PyHealth) | 看怎样连接临床记录、信号和影像的输入格式、任务与模型。 |
| [MONAI](https://github.com/Project-MONAI/MONAI) | 针对医学影像选择合适的变换、几何检查和训练方式。 |
| [pycox](https://github.com/havakv/pycox) | 在结局、样本量和验证设计适合时，比较神经网络生存模型。 |
| [AutoGluon](https://github.com/autogluon/autogluon) | 固定划分、指标和预算后探索搜索或集成，同时核查内部预处理和选模过程。 |

研究者可以拒绝筛选、选择简单基线，或重新定义结局。主 Agent 负责核对最终代码和实际运行有没有遵守这些选择，区分自己检查过的部分和另一位 Agent 独立检查过的部分。
