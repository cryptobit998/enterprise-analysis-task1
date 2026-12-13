# 第一题　企业经营分析

用 2019—2024 年企业合成教学数据完成数据清洗、多表连接、指标计算与经营分析，
并比较不同资料截止日对样本范围与分析结论的影响。全部数据为教学合成数据，结果不代表真实企业经营状况。

## 作答入口

- **Notebook**：`第一题-企业经营分析.ipynb`（含全部作答代码与实际运行输出）
- **独立 HTML 报告**：`report.html`（第 8 小题，引用 `outputs/` 下的图表）
- **项目规则**：`CODEBUDDY.md`
- **任务说明书**：`notes/task-brief.md`（第 2 小题五栏）
- **迭代经验**：`notes/lessons.md`

## 数据来源

课程提供的七份原表，位于 `data/`：

| 文件 | 内容 |
| --- | --- |
| `financial_batch_1.csv` | 财报来源副本，报告年度 2019—2022 |
| `financial_batch_2.xlsx` | 财报来源副本，报告年度 2021—2024 |
| `entity_crosswalk.csv` | 原企业代码与统一企业编号的对照关系（带有效期） |
| `enterprise_registry.csv` | 企业登记记录（含修订版本） |
| `enterprise_profile_history.xlsx` | 企业属性记录（行业、区县、企业类型，带有效期） |
| `key_enterprise_history.xlsx` | 重点企业名录记录 |
| `financial_indicators.csv` | 已公布财务指标记录 |

**七份原表仅用于本地运行，不上传 GitHub，也不放入提交材料。** 仓库中的 `.gitignore` 已排除 `data/`。

## 运行环境

| 组件 | 版本 |
| --- | --- |
| Python | 3.12.10 |
| pandas | 3.1.2 |
| openpyxl | 3.1.5 |
| matplotlib | 3.11.2 |
| nbformat | 5.11.1 |
| nbclient | 0.11.0 |

数据处理使用 `pandas`，Excel 读取使用 `openpyxl`，绘图使用 `matplotlib.pyplot`。
金额解析与换算使用标准库 `decimal`，以保留原有精度。

## 复现步骤

教师解压提交材料后，按以下步骤复现：

1. **放回原表。** 把课程提供的同一套七份原表复制到本目录的 `data/` 下，文件名保持不变：
   `financial_batch_1.csv`、`financial_batch_2.xlsx`、`entity_crosswalk.csv`、
   `enterprise_registry.csv`、`enterprise_profile_history.xlsx`、
   `key_enterprise_history.xlsx`、`financial_indicators.csv`。

2. **安装依赖。**
   ```
   pip install pandas openpyxl matplotlib nbformat nbclient ipykernel
   ```

3. **启动 Jupyter。** 在本目录（Notebook 所在目录）启动，使用相对路径读取 `data/`：
   ```
   jupyter notebook 第一题-企业经营分析.ipynb
   ```

4. **顺序运行。** 重启内核后自上而下顺序运行全部单元，核对输出。

5. **核对关键结果。** 运行结束后应得到：
   - 合格企业年度表 `outputs/qualified_firm_year.csv`：1000 家企业、5030 条企业年度记录；
   - 第 4 小题剔除 3 条 ROE 超限记录，资产负债率核对无超限；
   - 第 7 小题 2022 年共同企业 845 家、报告编号变更 52 个、晚公布原表指标 24 个。

## 目录结构

```
第一题/
├── data/            课程原表（本地，不提交）
├── scripts/         实际使用的脚本
│   ├── lib.py           解析库：日期、金额、Excel 行号、缺失标记
│   ├── clean.py         第 2 小题：七表清洗
│   ├── panel.py         第 3 小题：可见性、编号匹配、版本选择、补充连接
│   ├── build.py         组装企业年度表
│   ├── metrics.py       第 4 小题：经营指标与原表核对
│   ├── analysis.py      第 5、6 小题：统计、分布、比较
│   ├── comparison.py    第 7 小题：按较早截止日重建并比较
│   ├── pipeline.py      主流程，产出 outputs/
│   ├── build_notebook.py  向 Notebook 写入作答代码并真实执行
│   └── generate_report.py 生成独立 HTML 报告
├── outputs/         合格企业年度表、统计汇总表、指定案例表与统计图
├── notes/           任务说明书、计划与迭代经验
├── logs/            运行日志
├── templates/       随题提供的模板
├── CODEBUDDY.md     项目规则
├── report.html      独立中文 HTML 分析报告
└── 第一题-企业经营分析.ipynb
```

## `outputs/` 内容

| 文件 | 内容 |
| --- | --- |
| `qualified_firm_year.csv` | 合格企业年度表（完成全部指标核对后） |
| `summary_coverage.csv` | 存续企业报告覆盖统计 |
| `summary_missing.csv` | 信息匹配与字段缺失统计 |
| `summary_distribution.csv` | 营业收入与利润率分布统计 |
| `summary_industry_margin.csv` | 行业利润率两种算法对比 |
| `summary_adjacent_revenue.csv` | 相邻年份平均营业收入（全样本与平衡样本） |
| `summary_key_vs_nonkey.csv` | 重点与非重点企业分组比较 |
| `case_roe_two_versions.csv` | 指定案例 `REP-E000953-2024-1` 的两个 ROE 重算值 |
| `case_sample_two_reports.csv` | 第 5 小题抽查的两份报告 |
| `dist_revenue.png`、`dist_margin.png`、`adjacent_revenue.png` | 统计图 |

## 本人的主要工作

- 设计目录结构与项目规则，按模板编写 `CODEBUDDY.md` 并交由实际使用的 AI 工具复述确认。
- 编写第 2 小题五栏任务说明书 `notes/task-brief.md`。
- 逐表完成清洗、拼接连接、指标计算与原表核对，按题面规则处理副本、版本与有效期。
- 对关键结果作手工验算（如 ROE 超限记录、金额单位换算、覆盖统计三类合计）。
- 回查原表核对抽查的两份报告与 `E000004` 2022 年的披露时点。
- 撰写各小题的文字作答与第 8 小题的独立 HTML 报告。
- 整理迭代经验 `notes/lessons.md`，记录判断偏差的修正与复验证据。

AI 协助编程、检索与整理，关键结果及依据由本人审阅。
