# 六个模拟研究

[English](README.md) · [主页](../docs/README.zh-CN.md) · [可机读的结果](../docs/verification/programs.json)

请从**项目源代码仓库**运行。示例不打进 Skill 安装包。每个案例按固定随机种子创建 120 名虚构患者，写出独立原始文件，检查纳入条件和时间，实际拟合小型 CPU 模型，保存预测并复算指标。运行研究不需要外部数据、模型服务或 API。新项目不会继承这些示例的方案、参数或授权。

## 先跑一个

建议使用全新的 Python 3.12 环境。在仓库根目录执行以下命令。

```sh
python -m venv .venv
```

Windows 可以用 `py -3.12 -m venv .venv` 指定版本，PowerShell 下运行 `.venv\Scripts\Activate.ps1` 激活。macOS 或 Linux 使用 `source .venv/bin/activate`。然后执行以下命令。

```sh
python -m pip install -r examples/requirements.txt
python examples/run.py --case fusion --out work/first
```

每次使用新的输出目录，保留上一次结果。一次跑完六类案例可用 `python examples/run.py --case all --out work/all`。

| 案例 | 读取与拟合 | 故意加入的错误 |
| --- | --- | --- |
| `binary` | 入院信息，训练集内中位数插补和标准化，逻辑回归 | 化验报告在预测之后才出来 |
| `regression` | 以 mmHg 为单位的连续血压，岭回归，保留经确认的极端值 | 一条记录的单位变了 |
| `survival` | 根据事件和末次随访构造 365 天观察窗口，Cox 模型，Breslow 处理并列事件 | 事件编码与日期冲突 |
| `ppg` | 40 Hz 原始采样，每人两个互不重叠的 3 秒窗，提取简单特征做逻辑回归 | 错误采样率或同一人跨组 |
| `imaging` | 读取 32 × 32 模拟 DICOM 像素，提取灰度特征，纳入表格比较 | 影像太晚、患者重复、像素数据损坏 |
| `fusion` | 临床表格与原始 PPG，比较三种输入方式 | 就诊号不符，或整份波形属于其他患者 |

正常示例只执行正例。错误由下方的测试命令逐个加入。模型刻意保持简单，用来检查数据处理和结果能否复算。

## 看懂配对比较

打开 `work/first/fusion/` 中的 `results/qc.json` 和 `results/summary.json`。120 人都有临床表格，96 人有波形。全部表格的分析使用 84 人训练、36 人评估。三种配对模型都使用同一批 68 人训练、同一批 28 人评估。完整表格和融合模型的 AUROC 四舍五入后恰巧相同，比较时仍须核对两者的评估人群。

| 想核对什么 | 每个案例下的文件 |
| --- | --- |
| 原始行、分组和种子 | `raw/cohort.csv`、`raw/groups.json`、`raw/origin.json` |
| 原始文件摘要和质量检查 | `results/inputs.json` 与 `results/qc.json` |
| 计划分组与实际拟合、评估记录 | `results/<方法>/fold.json` 与同目录的 `trace.json` |
| 单独复算 | `results/<方法>/predictions.json` |

```sh
python skills/cohort2model/scripts/c2m.py audit work/first/fusion/results/combined/fold.json work/first/fusion/results/combined/trace.json
python skills/cohort2model/scripts/c2m.py metrics work/first/fusion/results/combined/predictions.json --task binary
```

安装 R 和 `survival` 包后，可用 `Rscript --vanilla examples/check_survival.R work/all/survival/results/table/cox_design.csv` 独立拟合。输出依次为两个系数、Harrell C、训练人数和评估人数。输入矩阵已按训练集参数做过标准化。

## 重新生成验收证据

```sh
python -m pytest -q --junitxml=work/tests.xml
python tools/evidence.py --runs work/all --tests work/tests.xml --out work/verification.json
python tools/package.py
python tools/package.py --verify-only
```

测试还涵盖超时清理、授权变化、封存数据隔离、插补和筛选泄漏、原始内容变化、评价指标及打包一致性。缺少 Rscript 时会跳过三项 R 测试。导出验收报告要求整套测试通过且无跳过，输出文件名必须尚未使用。导出程序重新核对原始文件摘要、拟合和评估分组、预测值与指标，生成不含本机路径的汇总。依赖版本可能影响文件摘要或末位小数，请先核对人数和环境。

[验收细节](../docs/validation.zh-CN.md) · [数据生成](fixtures.py) · [研究代码](study.py) · [异常测试](../tests/test_examples.py)
