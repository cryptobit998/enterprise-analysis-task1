"""把作答代码填入 Notebook 各空单元，并用 nbclient 真实执行，保留实际运行输出。"""
from __future__ import annotations

import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parent.parent
NB = ROOT / "第一题-企业经营分析.ipynb"

HEAD = '''import sys
from pathlib import Path
sys.path.insert(0, "scripts")
import pandas as pd
pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 50)
pd.set_option("display.max_rows", 200)
import lib, clean as C, panel as P, build as B, metrics as M, analysis as A, comparison as CP
'''

CELLS = {}

CELLS[5] = HEAD + '''
# 第一步　清洗企业登记表
raw = lib.read_csv_raw(C.DATA / "enterprise_registry.csv", "gb18030", ";")
print("【原始读入】行列:", raw.shape)
print("原始列名:", list(raw.columns))
print(raw.head(10).to_string())
print("\\n【原始字段类型与空值】")
print(pd.DataFrame({"dtype": raw.dtypes.astype(str), "空值数": raw.isna().sum(),
                    "空字符串数": (raw == "").sum()}).to_string())

reg, d = C.clean_registry()
print("\\n【清洗诊断】")
for k, v in d.items():
    print(f"  {k}: {v}")
print("\\n【清洗后字段类型与空值】")
print(pd.DataFrame({"dtype": reg.dtypes.astype(str), "空值数": reg.isna().sum()}).to_string())
print("\\n【清洗后前 10 行】")
print(reg.head(10).to_string())
print("业务行数:", len(reg))
'''

CELLS[7] = '''
# 第二步　清洗企业属性历史表
raw = lib.read_excel_raw(C.DATA / "enterprise_profile_history.xlsx")
print("【原始读入】行列:", raw.shape, "（第 3 行为正式表头，业务记录自第 4 行起）")
print("原始列名:", list(raw.columns))
print(raw.head(10).to_string())

pro, d = C.clean_profile()
print("\\n【清洗诊断】")
for k, v in d.items():
    print(f"  {k}: {v}")
print("\\n【清洗后前 10 行】")
print(pro.head(10).to_string())
print("业务行数:", len(pro))
'''

CELLS[9] = '''
# 第三步　清洗第一批财务报告
raw = lib.read_csv_raw(C.DATA / "financial_batch_1.csv", "gb18030", ";")
print("【原始读入】行列:", raw.shape)
print(raw.head(10).to_string())

b1, d, over1 = C.clean_financial(C.DATA / "financial_batch_1.csv", "gb18030", ";")
print("\\n【清洗诊断】")
for k, v in d.items():
    print(f"  {k}: {v}")
print("\\n【会计恒等式超限清单】")
print(over1.to_string(index=False))
print("\\n【清洗后前 10 行】")
print(b1[["report_id", "report_year", "revenue", "net_profit", "assets",
          "liabilities", "equity", "employees", "amount_unit", "published_date"]].head(10).to_string())
print("业务行数:", len(b1))
top = b1[b1["revenue"].notna()].sort_values("revenue", ascending=False).iloc[0]
print("\\n【本批营业收入最高的一条】")
print(top[["report_id", "__source_file__", "__raw_row__", "amount_unit", "revenue"]].to_string())
'''

CELLS[11] = '''
# 第三步　清洗第二批财务报告
raw = lib.read_excel_raw(C.DATA / "financial_batch_2.xlsx")
print("【原始读入】行列:", raw.shape)
print(raw.head(10).to_string())

b2, d, over2 = C.clean_financial(C.DATA / "financial_batch_2.xlsx")
print("\\n【清洗诊断】")
for k, v in d.items():
    print(f"  {k}: {v}")
print("\\n【会计恒等式超限清单】")
print(over2.to_string(index=False))
print("\\n【清洗后前 10 行】")
print(b2[["report_id", "report_year", "revenue", "net_profit", "assets",
          "liabilities", "equity", "employees", "amount_unit", "published_date"]].head(10).to_string())
print("业务行数:", len(b2))
top = b2[b2["revenue"].notna()].sort_values("revenue", ascending=False).iloc[0]
print("\\n【本批营业收入最高的一条】")
print(top[["report_id", "__source_file__", "__raw_row__", "amount_unit", "revenue"]].to_string())
'''

CELLS[13] = '''
# 第四步　清洗企业代码对照表
raw = lib.read_csv_raw(C.DATA / "entity_crosswalk.csv", "utf-8", ",")
print("【原始读入】行列:", raw.shape)
print(raw.head(10).to_string())

cw, d = C.clean_crosswalk()
print("\\n【清洗诊断】")
for k, v in d.items():
    print(f"  {k}: {v}")
print("\\n【清洗后前 10 行】")
print(cw.head(10).to_string())
print("业务行数:", len(cw))
'''

CELLS[15] = '''
# 第五步　清洗重点企业名录历史表
raw = lib.read_excel_raw(C.DATA / "key_enterprise_history.xlsx")
print("【原始读入】行列:", raw.shape)
print(raw.head(10).to_string())

key, d = C.clean_key()
print("\\n【清洗诊断】")
for k, v in d.items():
    print(f"  {k}: {v}")
print("\\n【清洗后前 10 行】")
print(key.head(10).to_string())
print("业务行数:", len(key))
'''

CELLS[17] = '''
# 第六步　清洗财务指标表
raw = lib.read_csv_raw(C.DATA / "financial_indicators.csv", "gb18030", ";")
print("【原始读入】行列:", raw.shape)
print(raw.head(10).to_string())

ind, d = C.clean_indicators()
print("\\n【清洗诊断】")
for k, v in d.items():
    print(f"  {k}: {v}")
print("\\n【清洗后前 10 行】")
print(ind[["report_id", "roe_prior_report_id", "asset_liability_ratio", "roe",
           "current_ratio", "quick_ratio", "ratio_unit", "published_date"]].head(10).to_string())
print("业务行数:", len(ind))
'''

CELLS[20] = '''
# 第 3 小题第一步　按公布日期筛选资料并拼接财报
T = B.load_cleaned()
CUTOFF = pd.Timestamp("2026-01-01")
sel, hist, diag3, extra = B.build(CUTOFF, T)
print("【各表可见性与排除】")
for k in ["reg", "pro", "b1", "b2", "cw", "key", "ind"]:
    print(f"  {k}: {diag3['可见_' + k]}")
print("超限拦截编号数:", diag3["超限拦截编号数"])
print("拼接可见财报:", diag3["拼接可见财报"], "跨批同号剔除:", diag3["跨批同号剔除"],
      "剔除后:", diag3["剔除后可见财报"])
fin = extra["fin_matched"]
print("\\n【拼接并剔除后前 10 行】")
print(fin[["report_id", "report_year", "source_code", "revenue", "net_profit",
           "amount_unit", "published_date", "__source_file__", "__raw_row__"]].head(10).to_string())
'''

CELLS[22] = '''
# 第 3 小题第二步　匹配统一企业编号
print("【对照表核查】", diag3["对照表"])
for k in ["财报", "reg", "pro", "key"]:
    print(f"  {k}匹配: {diag3[k + '匹配'] if k == '财报' else diag3[k + '匹配']}")
print("\\n【可唯一匹配财报的前 10 行】")
ok = fin[fin["firm_match"] == "唯一匹配"]
print(ok[["report_id", "source_code", "code_reference_date", "firm_id",
          "firm_match"]].head(10).to_string())
print("\\n【零匹配样例】")
print(fin[fin["firm_match"] == "零匹配"][
    ["report_id", "source_code", "code_reference_date", "firm_match"]].head(10).to_string())
'''

CELLS[24] = '''
# 第 3 小题第三步　核查副本并选定财报版本
print("【副本核查】")
for k, v in diag3["副本核查"].items():
    print(f"  {k}: {v}")
print("\\n【版本选择】")
for k, v in diag3["版本选择"].items():
    print(f"  {k}: {v}")
print("入选报告数:", diag3["入选报告数"])
print("\\n【入选报告前 10 行】")
print(sel[["firm_id", "report_year", "report_id", "version", "published_date",
           "revenue", "net_profit"]].head(10).to_string())
print("\\n【同号冲突编号样例】")
print(sorted(extra["conflict_ids"])[:10])
'''

CELLS[26] = '''
# 第 3 小题第四步　连接企业登记信息
print("【登记核查】", diag3["登记核查"])
print("\\n【连接后前 10 行】")
print(sel[["firm_id", "report_year", "report_id", "firm_name", "established_date",
           "exit_date", "reg_status"]].head(10).to_string())
print("\\n各匹配状态记录数:", sel["reg_status"].value_counts().to_dict())
'''

CELLS[28] = '''
# 第 3 小题第五步　连接报告年末的企业属性
print("【属性核查】", diag3["属性核查"])
print("\\n【连接后前 10 行】")
print(sel[["firm_id", "report_year", "report_id", "industry", "district",
           "enterprise_type", "profile_status"]].head(10).to_string())
print("\\n各匹配状态记录数:", sel["profile_status"].value_counts().to_dict())
'''

CELLS[30] = '''
# 第 3 小题第六步　连接重点企业身份
print("【名录核查】", diag3["名录核查"])
print("\\n【连接后前 10 行】")
print(sel[["firm_id", "report_year", "report_id", "is_key", "rating", "key_status"]].head(10).to_string())
print("\\n各匹配状态记录数:", sel["key_status"].value_counts().to_dict())
print("重点身份取值:", sel["is_key"].value_counts(dropna=False).to_dict())
'''

CELLS[32] = '''
# 第 3 小题第七步　连接原表指标并检查企业年度表
print("【指标核查】", diag3["指标核查"])
before = extra["cand"]
print("\\n【唯一键检查】(firm_id, report_year) 重复数:",
      int(sel.duplicated(subset=["firm_id", "report_year"]).sum()))
print("连接前后行数:", len(sel))
print("\\n【企业年度表前 10 行】")
print(sel[["firm_id", "report_year", "report_id", "firm_name", "industry", "district",
           "enterprise_type", "is_key", "asset_liability_ratio", "roe",
           "roe_prior_report_id", "ind_status"]].head(10).to_string())
print("\\n企业总数:", sel["firm_id"].nunique(), " 企业年度记录数:", len(sel))
for c, name in [("reg_status", "登记"), ("profile_status", "属性"),
                ("key_status", "名录"), ("ind_status", "指标")]:
    print(f"  {name}未匹配数:", int((sel[c] != "已匹配").sum()))
'''

CELLS[35] = '''
# 第 4 小题第一步　计算四项经营指标
df, s_ind = M.compute_indicators(sel)
print("【四项指标有效记录数】", s_ind)
print("\\n【前 10 行】")
print(df[["firm_id", "report_year", "report_id", "revenue", "net_profit", "assets",
          "liabilities", "equity", "employees", "profit_margin", "debt_ratio",
          "revenue_per_employee", "revenue_yoy"]].head(10).to_string())
'''

CELLS[37] = '''
# 第 4 小题第二步　核对原表资产负债率
df, s_debt = M.check_debt_ratio(df)
print("【资产负债率核对】", s_debt)
over = df[df["_drop_debt"]]
print("\\n【超过阈值的记录】", len(over))
if len(over):
    print(over[["firm_id", "report_year", "report_id", "debt_ratio",
                "asset_liability_ratio"]].head(10).to_string())
'''

CELLS[39] = '''
# 第 4 小题第三步　按原表引用的上年报告重算 ROE（重算值一）
df = M.roe_prior_from_indicator(df, hist)
print("【重算值一可计算数】", int(df["roe_calc1"].notna().sum()))
print("\\n【无法计算/核对的原因分布】")
print(df["roe_reason1"].value_counts().to_string())
'''

CELLS[41] = '''
# 第 4 小题第四步　按本次截止日重算 ROE（重算值二）并比较
df = M.roe_from_panel(df)
df, s_roe = M.check_roe(df)
print("【重算值二可计算数】", int(df["roe_calc2"].notna().sum()))
print("【ROE 核对】", s_roe)
both = df[df["roe_calc1"].notna() & df["roe_calc2"].notna()].copy()
both["roe_diff"] = [M.D(a) - M.D(b) for a, b in zip(both["roe_calc2"], both["roe_calc1"])]
print("\\n两个重算值均可计算:", len(both))
print("上年报告编号相同:", int((both["roe_prior_used1"] == both["roe_prior_used2"]).sum()),
      " 不同:", int((both["roe_prior_used1"] != both["roe_prior_used2"]).sum()))

qualified, s_fin = M.finalize(df)
print("\\n【统一剔除与保留】", s_fin)

case = both[both["report_id"] == "REP-E000953-2024-1"]
print("\\n【指定案例 REP-E000953-2024-1】")
print(case[["firm_id", "report_year", "report_id", "net_profit", "equity",
            "roe_prior_used1", "roe_prior_used2", "roe_calc1", "roe_calc2",
            "roe_diff"]].to_string(index=False))
print("\\n【该案例两次使用的上年报告】")
print(hist[hist["report_id"].isin([case.iloc[0]["roe_prior_used1"],
                                   case.iloc[0]["roe_prior_used2"]])][
    ["report_id", "version", "published_date", "equity", "supersedes_report_id",
     "__source_file__", "__raw_row__"]].to_string(index=False))

import os
os.makedirs("outputs", exist_ok=True)
qualified.to_csv("outputs/qualified_firm_year.csv", index=False, encoding="utf-8-sig")
print("\\n合格企业年度表已保存至 outputs/qualified_firm_year.csv")
'''

CELLS[44] = '''
# 第 5 小题第一步　统计存续企业的报告覆盖情况
fm = extra["fin_matched"]
fm = fm[fm["firm_match"] == "唯一匹配"]
cov, _ = A.coverage(qualified, fm, extra["reg_valid"])
print(cov.to_string(index=False))
'''

CELLS[46] = '''
# 第 5 小题第二步　统计信息匹配与字段缺失
miss = A.missing_stats(qualified)
print("【按年度与行业分组的缺失统计（节选列）】")
cols = ["报告年度", "行业", "记录数", "登记未匹配", "属性未匹配", "名录未匹配",
        "指标未匹配", "重点身份未知"]
print(miss[cols].to_string(index=False))
print("\\n【字段空值合计】")
nullcols = [c for c in miss.columns if c.endswith("空值")]
print(miss[nullcols].sum().to_string())
'''

CELLS[48] = '''
# 第 5 小题第三步　统计营业收入与利润率分布并作图
dist = A.distribution_table(qualified)
print(dist.to_string(index=False))
figs = A.plot_distribution(qualified, Path("outputs"))
print("\\n图已保存:", [p.name for p in figs])
'''

CELLS[50] = '''
# 第 5 小题第四步　抽查两份报告
raw1 = lib.read_csv_raw(C.DATA / "financial_batch_1.csv", "gb18030", ";")
raw2 = lib.read_excel_raw(C.DATA / "financial_batch_2.xlsx")
samp = A.sample_two_reports(qualified, [raw1, raw2])
print(samp.to_string(index=False))
'''

CELLS[53] = '''
# 第 6 小题第一步　比较行业利润率的两种算法
im = A.industry_margin(qualified)
print(im.to_string(index=False))
'''

CELLS[55] = '''
# 第 6 小题第二步　比较相邻年份的平均营业收入变化
adj = A.adjacent_revenue(qualified)
print(adj.to_string(index=False))
p = A.plot_adjacent(adj, Path("outputs"))
print("\\n图已保存:", p.name)
'''

CELLS[57] = '''
# 第 6 小题第三步　比较同年度、同行业的重点与非重点企业
kv = A.key_vs_nonkey(qualified)
print("全部分组结果行数:", len(kv))
print("\\n【2024 年部分分组】")
print(kv[kv["报告年度"] == 2024].to_string(index=False))
'''

CELLS[60] = '''
# 第 7 小题第一步　按两次较早的截止日重建企业年度表
panels = {}
for year, cut in CP.TARGET.items():
    q, d, _ = CP.full_pipeline(cut, T)
    panels[year] = q
    print(f"\\n【截止日 {cut.date()}】完整面板:", CP.panel_summary(q))
    t = CP.target_slice(q, year)
    print(f"  目标年度 {year}: 企业数 {t['firm_id'].nunique()} 记录数 {len(t)}")
    print(t[["firm_id", "report_year", "report_id", "revenue", "net_profit",
             "profit_margin", "published_date"]].head(10).to_string(index=False))
'''

CELLS[62] = '''
# 第 7 小题第二步　比较早期与基准样本的范围
for year in CP.TARGET:
    e, b = panels[year], qualified
    scope, detail, bothids = CP.scope_compare(e, b, year)
    print(f"\\n【{year} 年样本范围】")
    print(scope.to_string(index=False))
    print("仅在一个时点出现的企业及其报告编号:")
    print(detail.to_string(index=False))
'''

CELLS[64] = '''
# 第 7 小题第三步　核查财报修订及经营指标变化
for year in CP.TARGET:
    e, b = panels[year], qualified
    _, _, bothids = CP.scope_compare(e, b, year)
    s, d3, ex3 = CP.report_changes(e, b, year, bothids)
    print(f"\\n【{year} 年财报修订与指标变化】")
    print(pd.Series(s).to_string())
    print("替代关系样例:")
    print(ex3.head(5).to_string(index=False))
'''

CELLS[66] = '''
# 第 7 小题第四步　核查晚公布的原表指标
for year in CP.TARGET:
    e, b = panels[year], qualified
    _, _, bothids = CP.scope_compare(e, b, year)
    s, d4, late = CP.indicator_changes(e, b, year, bothids)
    print(f"\\n【{year} 年原表指标】")
    print(pd.Series(s).to_string())
    print("report_id 相同但指标晚公布的样例:")
    print(late.head(5).to_string(index=False))
'''

CELLS[68] = '''
# 第 7 小题第五步　比较行业与重点企业身份
for year in CP.TARGET:
    e, b = panels[year], qualified
    _, _, bothids = CP.scope_compare(e, b, year)
    s5, d5 = CP.attribute_changes(e, b, year, bothids)
    print(f"\\n【{year} 年行业与重点身份变化】")
    print(s5.to_string(index=False))
    chg = d5[d5["变化类型"].isin(["从未知变为已知", "从已知变为未知", "两次均已知但取值改变"])]
    print("变化样例:")
    print(chg.head(10).to_string(index=False))
'''

CELLS[70] = '''
# 第 7 小题第六步　比较 ROE 及其引用的上年报告
for year in CP.TARGET:
    e, b = panels[year], qualified
    _, _, bothids = CP.scope_compare(e, b, year)
    s6, d6 = CP.roe_changes(e, b, year, bothids)
    print(f"\\n【{year} 年 ROE 与上年报告变化】")
    for k, v in s6.items():
        print(f"  {k}: {v}")
'''

CELLS[73] = '''
# 第 8 小题第一步　整理需要引用的结果与两张对比简表
print("【问题 1　六年合并分布】")
print(dist[dist["报告年度"] == "六年合并"].to_string(index=False))

print("\\n【问题 2　利润率算法对比简表（2024 年）】")
t2 = im[im["报告年度"] == 2024][["报告年度", "行业", "有效企业数",
                                "算术平均利润率", "汇总比率利润率"]]
print(t2.to_string(index=False))

print("\\n【问题 3　样本范围对比简表（2020→2021）】")
t3 = adj[adj["上年"] == 2020][["上年", "本年", "全样本上年企业数", "全样本本年企业数",
                               "全样本上年均值", "全样本本年均值", "全样本差额",
                               "平衡样本企业数", "平衡样本上年均值", "平衡样本本年均值",
                               "平衡样本差额"]]
print(t3.to_string(index=False))

print("\\n【问题 4　披露时点案例 E000004 2022】")
e22 = panels[2022]
brow = qualified[(qualified["firm_id"] == "E000004") & (qualified["report_year"] == 2022)]
erow = e22[(e22["firm_id"] == "E000004") & (e22["report_year"] == 2022)]
print("早期截止日 2023-07-01 面板中该企业年度记录数:", len(erow))
print("基准截止日 2026-01-01 面板中该企业年度记录数:", len(brow))
print(brow[["firm_id", "report_year", "report_id", "published_date", "revenue",
            "net_profit", "industry", "is_key", "asset_liability_ratio",
            "roe"]].to_string(index=False))
'''


ANSWERS = {}

ANSWERS[18] = '''### 第 2 小题作答

**处理了哪些问题、依据是什么**

七张表按「读入诊断 → 整理文本 → 转换类型 → 检查重复与键」四步统一处理。读入阶段按题面约定区分编码与分隔符：`entity_crosswalk.csv` 为 UTF-8 逗号分隔，其余三个 CSV 为 GB18030 分号分隔；三个 Excel 读取 `data` 工作表，第 3 行为正式列名，业务记录自第 4 行起。CSV 的 `export_batch_note` 字段内含换行，因此原始行号按逻辑记录计（表头占第 1 行，首条业务记录为第 2 行），不是按物理行数。

文本阶段清理了列名中的 BOM（`U+FEFF`）、零宽字符（`U+200B`）与 `来源_` 前缀，并剔除无名序号列和 `export_batch_note`。三个 Excel 各含 1 行重复表头与 1 行汇总行——汇总行只在首列写「合计」、业务列全空，因此判定时必须把该列纳入，否则会被误判为全空行。

类型阶段对金额按「点与逗号均可作小数分隔符、括号表负数」解析，含多个分隔符且含义无法确认的原值（如 `¥1,199.890000`）记为缺失；按 `amount_unit` 统一换算为万元，换算用 `Decimal` 精确进行，不新增舍入。日期阶段把 Excel 日期序号按 `1899-12-30` 原点换算，`2023-02-30` 这类不存在的日期与 `03/04/2023` 这类日月顺序不明的文本均记为未知。

**仍会影响后续分析的缺失与未知**

财报金额单位缺失的行（两批各 3 行）五项金额全部记为缺失；`batch_1` 有 3 条 `published_date` 因「公布日期早于成立日期」被记为缺失；员工数存在小数与负值，按规则记为缺失。属性表有 25 条行业为空，名录表 `rating` 仅重点企业有值，这些都会进入后续的「未知」口径。

**两类问题的区别**

有明确依据可修正的例子：登记表 3 条「公布日期早于成立日期」的记录，题面已给出处置规则，直接把公布日期记为缺失。因资料不足只能记为缺失的例子：`batch_1` 中 `¥1,199.890000` 这类含多个分隔符的金额，无法判断逗号是千分位还是小数点，只能记为缺失并保留原值供核查。
'''

ANSWERS[33] = '''### 第 3 小题作答

**两类处置情形的对比**

「暂缓选定财报」是指该企业年度**没有**入选报告，整个企业年度从样本中消失；「保留入选财报但补充属性记为缺失/未知」是指财报仍然入选、只是补充信息不完整，样本量不变但对应字段在分组分析中会落入「未知」。

本题中暂缓的企业年度共 8 个，原因有三类：前档存在同号冲突 3 个、并列版本或无法连成单一替代链 5 个。典型的并列版本如 `E000129` 的 2020 年，两份报告 `REP-E000129-2020-1` 与 `REP-E000086-2020-1` 的 `source_code` 同为 `910000000000000128`，经对照表唯一匹配到 `E000129`，且彼此没有 `supersedes_report_id` 替代关系，无法判定哪份是最终版本，只能暂缓。这里要注意：`report_id` 中间的企业号（`E000086`）与实际企业（`E000129`）并不一致，企业归属必须以匹配到的 `firm_id` 为准。

另一类情形是属性连接未匹配（48 条）与无法唯一匹配（10 条），财报照常入选，行业、区县、企业类型保持缺失，在分组时单列为「未知」；名录未匹配 457 条，重点身份记为「未知」。这些记录仍然参与第 5、6 小题的总体统计，只是不会被计入「行业 × 重点身份」这类需要两个字段都已知分组。

**对样本量与后续字段分析的影响**

暂缓直接减少企业年度数（本轮入选 5033 条中有 8 个企业年度被排除），属于样本范围的变化；属性缺失不改变样本量，但会让「按行业分组」的统计少掉这部分企业，若直接丢弃会低估总体、改变行业构成，因此题面要求保留并单列「未知」。两类处置的性质不同：前者是**证据不足无法确定用哪份数据**，后者是**数据可用但补充信息不完整**。
'''

ANSWERS[42] = '''### 第 4 小题作答

**为什么同一份本年报告会得到两个不同的合法 ROE**

以 `REP-E000953-2024-1` 为例。本年净利润 267.93 万元、本年权益 2382.37 万元，公式为「本年净利润 ÷［（本年权益 ＋ 上年权益）÷ 2］」，分母要用**上年权益**，而上年权益取决于你采用哪一份上年报告：

| | 上年报告 | 上年权益（万元） | 平均权益 | ROE |
| --- | --- | --- | --- | --- |
| 重算值一 | `REP-E000953-2023-1`（原表指标引用的旧版） | −611.95 | 885.21 | 0.302674 |
| 重算值二 | `REP-E000953-2023-2`（企业年度表选定的修订版） | −550.76 | 915.805 | 0.292562 |

该企业 2023 年的报告有两个版本：旧版 `-2023-1` 公布于 2024-04-15，修订版 `-2023-2` 公布于 2025-02-01 并明确替代旧版。原表财务指标记录引用的是**旧版**，因此重算值一必须按 `roe_prior_report_id` 用旧版的权益；重算值二按题面要求取企业年度表中「相邻上一年度选定报告」，而选定的是修订版，于是用修订版的权益。

两者都是合法的：公式相同、本年报告相同、字段均非缺失、平均权益均为正，差别**只来自上年报告的版本不同**。这就是题面强调「两个合法 ROE 重算值之间的差额源于上年报告版本不同，不作为剔除依据」的原因——若误把差额当作错误剔除，会把版本变化当成数据错误。

差额为 −0.010112（重算值二 − 重算值一）。本轮共有 79 个企业年度的两次重算使用了不同的上年报告版本。

**核对结果**

资产负债率核对 4971 条全部一致，62 条因资产为 0 无法计算，按规则保留。ROE 核对中 3318 条一致、3 条超过阈值被剔除（如 `REP-E000117-2022-1`：手工验算 `(1776.2 + (−497.03)) ÷ 2 = 639.585`，`454.48 ÷ 639.585 = 0.710586`，原表为 0.255872，差 0.4547），其余 1712 条因引用缺失、字段缺失或平均权益非正无法核对，保留并记为缺失。最终合格企业年度表 5030 条、1000 家企业。
'''

ANSWERS[51] = '''### 第 5 小题作答

**营业收入与利润率的分布特征**

营业收入（六年合并，有效 4862 条）均值 6651.42 万元、中位数 3581.52 万元，**均值接近中位数的两倍**，标准差高达 19051.46 万元，最大值 595413 万元而最小值为 0，说明分布强烈右偏：少数极高收入企业把均值大幅拉高，中位数更能代表典型企业。箱形图上四分位距（1857.47 至 7204.74 万元）之外有大量离群点。

利润率（六年合并，有效 4711 条）均值 0.0823、中位数 0.0806，两者接近，标准差 0.1699，分布相对对称但两尾都有极端值（最小 −0.5283、最大 2.5）。第一四分位数为 −0.0270，说明约四分之一的企业年度处于亏损状态。

**报告覆盖不全与补充信息缺失对解读的影响**

覆盖统计显示，2019 年可确认存续企业 784 家中只有 752 家在合格表中有入选报告，32 家当年未发现记录；到 2024 年这一比例升至 920/967。**未覆盖的企业并非随机分布**——成立较晚或已退出的企业更容易缺记录，因此若只看有报告的企业，会系统性高估存续企业的经营表现。

补充信息缺失同样有方向性：属性未匹配 48 条、无法唯一匹配 10 条，行业未知的企业集中在特定类型；重点身份未知 457 条，缺失名录记录的企业更可能是非重点企业。若在「重点 vs 非重点」比较中直接丢弃未知组，会把一批非重点企业排除，从而高估重点企业的相对优势。因此第 6 小题按题面要求把未知单列，而不是并入某一组。
'''

ANSWERS[58] = '''### 第 6 小题作答

**主要发现**

行业利润率两种算法差异明显。以 2024 年制造业为例（有效企业 204 家），算术平均利润率 0.0825，汇总比率利润率仅 0.0561，**相差约 32%**。原因在于汇总比率按营业收入加权，高收入企业主导结果，而样本中营业收入最高的企业利润率很低（`E000002` 营业收入 595413 万元、利润率仅 0.0012），把汇总比率拉了下来。若只报算术平均，会高估该行业的整体盈利水平。

样本范围对结论的影响更直接。2020→2021 年：全样本口径下平均营业收入**下降** 41.15 万元（757 家 → 797 家），平衡样本口径下却**上升** 223.04 万元（共同企业 691 家）。**方向完全相反**。原因是全样本两年包含的企业集合不同——2021 年新进入样本的企业收入较低，拉低了全样本均值；平衡样本只比较两年都在样本中的同一批企业，才是真正可比的口径。

**组间差异不等于因果**

重点与非重点企业的分组差异同样不能解释为「重点身份影响了经营表现」。要判断这一点，至少还需要补充：其一，是否存在选择偏误——重点企业的认定标准本身可能就与经营规模、盈利能力相关（`rating` 评级只对重点企业给出）；其二，需要可比较的对照组与时间维度，例如政策实施前后对比；其三，需要识别假设的检验，例如同年度同行业内的随机分配或外生冲击。当前数据只有横截面分组比较，无法排除反向因果与遗漏变量。
'''

ANSWERS[71] = '''### 第 7 小题作答

**一条实际记录：E000004 的 2022 年**

| 时点 | 资料截止日 | 能否看到该企业年度 | 当时的记录 |
| --- | --- | --- | --- |
| 早期 | 2023-07-01 | 否 | 合格企业年度表中无该企业年度 |
| 基准 | 2026-01-01 | 是 | `REP-E000004-2022-1`，公布日 2023-07-01 |

原因很具体：这份财报的公布日期**恰好是 2023-07-01**，而题面规定「所有截止日均不含当天」。站在早期截止日，这条记录尚未可见，因此该企业年度在早期面板中不存在；补充后续公开资料后，它才进入基准面板。

**站在早期截止日已经可以作出的判断**

对 2022 年而言，早期面板有 845 家企业，可以计算这 845 家的营业收入、利润率等经营指标，也可以做行业分组比较——这些判断在 2023-07-01 就已经成立。

**补充后续公开资料后才能作出的判断**

其一，**财报修订**。2022 年有 52 个企业年度的报告编号在基准时点发生变更，且全部存在明确的 `supersedes_report_id` 替代关系——修订版公布于 2024-02-01，早期不可见。相应地，利润率有 48 个企业年度发生变化、资产负债率 51 个、人均营业收入 49 个、同比增长率 45 个。早期看到的是旧版数字。

其二，**晚公布的原表指标**。有 24 个企业年度的 `report_id` 相同，但原表财务指标记录的公布日期是 2023-07-24，晚于早期截止日，因此早期无法核对资产负债率与 ROE。

其三，**属性变化**。行业从未知变为已知 31 个，重点身份取值改变 20 个——早期看到的是「未知」，不代表企业当时没有行业，而是当时没有可用的属性记录。

因此，同一份数据在不同截止日会给出不同答案：早期截止日能支持「845 家企业 2022 年的经营状况」这一结论，不能支持「全部 846 家」或「经修订后的数值」这一结论。
'''

ANSWERS[74] = '''### 第 8 小题作答

**1. 经营表现**

六年合并样本中，营业收入均值 6651.42 万元、中位数 3581.52 万元，标准差 19051.46 万元，分布强烈右偏——均值接近中位数的两倍，少数极高收入企业主导了均值。利润率均值 0.0823、中位数 0.0806，第一四分位数为 −0.0270，约四分之一的企业年度处于亏损。

**2. 指标算法**

2024 年制造业（有效企业 204 家）：算术平均利润率 0.0825，汇总比率利润率 0.0561，相差约 32%。汇总比率按营业收入加权，被高收入低利润率企业拉低；算术平均给每家企业相同权重，反映的是「典型企业」的盈利水平。两者回答的问题不同，不能互相替代。

**3. 样本范围**

2020→2021 年：全样本口径平均营业收入下降 41.15 万元（757 家→797 家），平衡样本口径上升 223.04 万元（共同企业 691 家），**方向相反**。全样本两年企业集合不同，新进入样本的企业拉低了均值；平衡样本只比较同一批企业，才是可比口径。这说明报告「平均营业收入变化」时必须说明样本范围，否则结论可以随口径反转。

**4. 披露时点与研究局限**

以 `E000004` 的 2022 年为例：财报公布日为 2023-07-01，恰好等于早期截止日，按「不含当天」规则在早期面板中不可见，补充资料后才进入基准面板。同理，2022 年有 52 个企业年度的报告在基准时点被修订版替代，24 个企业年度的原表指标是晚公布的。

因此现有资料能支持的判断是「在指定资料截止日、可见记录范围内」的经营表现；不能支持的是「企业真实经营状况」本身。要进一步判断，还需要补充：修订的原因说明（哪一份更接近真实）、未覆盖企业的抽样信息、以及资料截止日之后的持续追踪。
'''


def main():
    nb = nbformat.read(NB, as_version=4)
    cells = nb.cells

    # 填入代码
    for idx, code in CELLS.items():
        cells[idx].source = code
        cells[idx].outputs = []
        cells[idx].execution_count = None

    # 在文字作答提示 cell 之后插入答案 cell
    insert_at = []
    for idx, text in ANSWERS.items():
        insert_at.append((idx, text))
    for idx, text in sorted(insert_at, key=lambda x: -x[0]):
        new = nbformat.v4.new_markdown_cell(text)
        cells.insert(idx + 1, new)

    # 第 1 小题作答区
    ans1 = nbformat.v4.new_markdown_cell('''### 第 1 小题作答

**目录结构**

```
第一题/
├── data/          课程提供的七份原表（仅本地，不上传）
├── scripts/       实际使用的脚本
│   ├── lib.py         解析库：日期、金额、Excel 行号、缺失标记
│   ├── clean.py       第 2 小题：七表清洗
│   ├── panel.py       第 3 小题：可见性、编号匹配、版本选择、补充连接
│   ├── build.py       组装企业年度表
│   ├── metrics.py     第 4 小题：经营指标与原表核对
│   ├── analysis.py    第 5、6 小题：统计、分布、比较
│   ├── comparison.py  第 7 小题：按较早截止日重建并比较
│   └── pipeline.py    主流程，产出 outputs/
├── outputs/       合格企业年度表、统计汇总表、指定案例表与统计图
├── notes/         任务说明书与迭代经验
├── logs/          运行日志
├── templates/     随题提供的模板
├── CODEBUDDY.md   项目规则
└── 第一题-企业经营分析.ipynb   作答入口
```

**过程记录与迭代经验的存放位置**

过程记录在 `notes/`，迭代经验在 `notes/lessons.md`；Git 提交历史记录目录搭建、规则编写、分析、检查与修改的完整过程。

**如何验证 AI 工具对规则的理解**

把 `CODEBUDDY.md` 交给实际使用的 AI 工具，要求它复述目录结构、数据处理要求与结果检查方法，并对照规则逐条确认；确认无误后才开始分析。本轮实际执行中，AI 工具先复述规则，再按规则完成了清洗与核对；过程中发现的判断偏差（例如把指标表的 `roe_prior_report_id` 误当作修订替代关系）经回查原文后修正，并记入 `notes/lessons.md`。
''')
    cells.insert(2, ans1)

    nbformat.write(nb, NB)
    print("代码与答案已写入，开始执行…")

    client = NotebookClient(nb, timeout=1800, kernel_name="python3",
                            resources={"metadata": {"path": str(ROOT)}})
    client.execute()
    nbformat.write(nb, NB)
    print("执行完成，已保存实际运行输出")

    n_out = sum(1 for c in nb.cells if c.cell_type == "code" and c.outputs)
    print("含输出的代码单元数:", n_out)


if __name__ == "__main__":
    main()
