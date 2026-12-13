# Search, read and decide

The Skill stores a method for finding evidence. It contains no automatic news feed, fixed model leaderboard or guarantee of internet access.

## Run a fresh search where authorized

1. Translate the approved question into population, time zero, prediction horizon, target, modality, care setting, approximate scale if permitted, and validation setting. Remove institution-specific combinations, filenames and patient-level details. If external lookup is forbidden, ask for allowed sources and mark freshness unknown.
2. Look for close clinical studies in PubMed, a publisher, or another inspectable index. Search recent publications first, then broaden dates and synonyms if needed. Look for influential journals, external evaluations, negative results and established reference methods. Explain when there is no close match. Keep larger but less relevant work separate.
3. Search for **recent alternative models** and independent evidence in the data regime at hand. Check the model paper, official repository, actual package release, license, pretrained weight access, input limits, missing data, censoring support, device requirements and potential training-data overlap. Check the current API of a shortlisted implementation before coding. A paper, a package and an independently reproduced gain are separate observations.
4. Open sources. Verify title, date, persistent identifier and the actual method or result used. Check corrections and retractions when relevant. Search results alone are leads. If built-in search fails, try a permitted bibliographic API or official site with generic terms. Record failed attempts. With abstract-only access mark unreported preprocessing, split and tuning as unknown. Do not reconstruct an inaccessible methods section.
5. Record the retrieval date, source, exact non-sensitive query, filters, inclusion reason and unresolved gaps. Preserve the prior evidence set when refreshing an existing study. Before changing an approved method, explain the consequence and ask the researcher.

A search can proceed from a close clinical phrase to a methodological question such as `[predictor type] [horizon] [outcome] external validation calibration`, then `[modality] prediction [recent year] benchmark missing data`. Use the actual current date. Try a wider period for uncommon settings. If a journal impact factor is relevant, supply the year, source and verified value or mark it unverified. Avoid letting prestige substitute for an appropriate validation design.

## What to return

Maintain a local evidence table. Give the researcher a compact comparison and direct links, with fuller details available in the table.

| Record | Include |
| --- | --- |
| Identity | Retrieval date, authors, year, title, DOI/PMID or direct link, full text/abstract/documentation and relevant section |
| Match | Population, centers, people and events, units of analysis, prediction time, labels, follow-up and modality |
| Workflow | Missingness, cleaning, screening, fitting order, baselines, model family, calibration, internal/external evaluation |
| Credibility | Source-reported findings, uncertainty, potential leakage, bias, independent replication and transfer limitations |
| Implication | What fits this project, what conflicts, what is unknown and which choice the paper actually informs |

For new candidates, explain **what it can do better in principle**, why that matters here, what would falsify the advantage, and what extra cost or risk the comparison introduces. Verify implementation suitability. Do not assume the newest method wins. Include a sensible comparator even if the researcher ultimately approves a single model.

## Guide the choice in plain language

Make a decision table for each material step. Include every defensible family identified for these data. Combine minor variants where their consequences are equivalent. Give the recommended default and reason, alternatives and drawbacks, requirements, implementation language, compatibility and incremental cost. Explain why a popular choice might be invalid. Group compatible steps into practical routes, without running the entire Cartesian product. Retain the custom option.

Example for a small **fictional** cohort:

> 一项化验缺了 18%。先确认是没开检查、设备故障，还是结果出来得太晚。若预测时拿不到报告，就不能把晚到的真实值填回去。若是采集缺失，可以比较训练折中位数、允许缺失的模型、随机森林插补和多重插补。中位数容易复查，但会压缩差异。随机森林可能利用非线性关系，代价是每折都要再训练。只有少量事先确定的指标时，我建议先保留全部指标。Boruta 可以作为额外筛选试验，但小样本里选出的变量可能不稳定。你希望保留全部指标，还是把筛选也放进经批准的比较？

Do not infer approval from a suggested default. Record the chosen population, available features, handling of missingness, screening, model scope, validation, decision threshold, metrics and rejected routes. Ask immediately if any ambiguity would change who is included, how outcomes are defined, or what resources can be used.
