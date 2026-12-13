"""第 5、6 小题：覆盖统计、缺失统计、分布与作图、算法与样本范围比较。"""
from __future__ import annotations

from decimal import Decimal

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

YEARS = [2019, 2020, 2021, 2022, 2023, 2024]


def f(v):
    """Decimal / 缺失 → float / None，供统计使用。"""
    if v is None:
        return None
    try:
        if pd.isna(v):
            return None
    except (TypeError, ValueError):
        pass
    return float(v)


def to_float_col(df, col):
    return pd.Series([f(v) for v in df[col].tolist()], index=df.index, dtype="float64")


# ------------------------------------------------------------ 第 5 小题第一步
def coverage(qualified, fin_matched, reg_valid):
    """存续企业报告覆盖情况。fin_matched 为已唯一匹配企业编号的可见财报。"""
    firms = reg_valid.drop_duplicates(subset=["firm_id"]).set_index("firm_id")
    q_keys = set(zip(qualified["firm_id"], qualified["report_year"].astype(int)))
    fin_keys = set(zip(fin_matched["firm_id"], fin_matched["report_year"].astype(int)))

    rows, unknown_counts = [], {}
    for yr in YEARS:
        year_end = pd.Timestamp(year=yr, month=12, day=31)
        year_start = pd.Timestamp(year=yr, month=1, day=1)
        alive_firms, unknown = [], 0
        for fid, r in firms.iterrows():
            est, ext = r["established_date"], r["exit_date"]
            if pd.isna(est):
                unknown += 1
                continue
            if est > year_end:
                continue
            if not pd.isna(ext) and ext < year_start:
                continue
            alive_firms.append(fid)
        unknown_counts[yr] = unknown
        alive = len(alive_firms)

        # 三类仅在「当年可确认存续企业」范围内统计，且互斥
        c1 = sum(1 for fid in alive_firms if (fid, yr) in q_keys)
        c2 = sum(1 for fid in alive_firms if (fid, yr) in fin_keys and (fid, yr) not in q_keys)
        c3 = sum(1 for fid in alive_firms if (fid, yr) not in fin_keys)
        rows.append({"报告年度": yr, "可确认存续企业数": alive,
                     "合格表中有入选报告": c1, "有记录但未入选": c2, "未发现当年记录": c3,
                     "三类合计": c1 + c2 + c3, "核对一致": (c1 + c2 + c3) == alive,
                     "成立或退出日期无法确认": unknown})
    return pd.DataFrame(rows), unknown_counts


# ------------------------------------------------------------ 第 5 小题第二步
def missing_stats(qualified):
    q = qualified.copy()
    q["industry_label"] = q["industry"].fillna("未知")
    rows = []
    for (yr, ind), g in q.groupby(["report_year", "industry_label"], sort=True):
        row = {"报告年度": int(yr), "行业": ind, "记录数": len(g)}
        for c, name in [("reg_status", "登记未匹配"), ("profile_status", "属性未匹配"),
                        ("key_status", "名录未匹配"), ("ind_status", "指标未匹配")]:
            row[name] = int((g[c] != "已匹配").sum())
        row["重点身份未知"] = int((g["is_key"] == "未知").sum())
        for c in ["firm_name", "established_date", "exit_date", "revenue", "net_profit",
                  "assets", "liabilities", "equity", "employees", "district",
                  "enterprise_type", "asset_liability_ratio", "roe", "current_ratio", "quick_ratio"]:
            row[f"{c}空值"] = int(g[c].isna().sum())
        rows.append(row)
    return pd.DataFrame(rows)


# ------------------------------------------------------------ 第 5 小题第三步
def describe_series(s):
    v = s.dropna().astype(float)
    n = len(v)
    if n == 0:
        return {"有效记录数": 0, "均值": None, "中位数": None, "样本标准差": None,
                "第一四分位数": None, "第三四分位数": None, "最小值": None, "最大值": None}
    return {"有效记录数": n, "均值": v.mean(), "中位数": v.median(),
            "样本标准差": v.std(ddof=1) if n >= 2 else None,
            "第一四分位数": v.quantile(0.25, interpolation="linear"),
            "第三四分位数": v.quantile(0.75, interpolation="linear"),
            "最小值": v.min(), "最大值": v.max()}


def distribution_table(qualified):
    q = qualified.copy()
    q["rev_f"] = to_float_col(q, "revenue")
    q["pm_f"] = to_float_col(q, "profit_margin")
    rows = []
    for yr in YEARS:
        g = q[q["report_year"] == yr]
        for name, col in [("营业收入", "rev_f"), ("利润率", "pm_f")]:
            d = describe_series(g[col])
            rows.append({"报告年度": yr, "指标": name, **d})
    for name, col in [("营业收入", "rev_f"), ("利润率", "pm_f")]:
        d = describe_series(q[col])
        rows.append({"报告年度": "六年合并", "指标": name, **d})
    return pd.DataFrame(rows)


def plot_distribution(qualified, outdir):
    q = qualified.copy()
    q["rev_f"] = to_float_col(q, "revenue")
    q["pm_f"] = to_float_col(q, "profit_margin")
    paths = []
    for name, col, unit in [("营业收入", "rev_f", "万元"), ("利润率", "pm_f", "小数")]:
        v = q[col].dropna().astype(float)
        fig, axes = plt.subplots(1, 2, figsize=(11, 4))
        axes[0].hist(v, bins=40, color="#4C78A8", edgecolor="white")
        axes[0].set_title(f"{name}直方图（六年合并）")
        axes[0].set_xlabel(f"{name}（{unit}）")
        axes[0].set_ylabel("企业年度数")
        axes[1].boxplot(v, vert=True)
        axes[1].set_title(f"{name}箱形图（六年合并）")
        axes[1].set_ylabel(f"{name}（{unit}）")
        fig.tight_layout()
        p = outdir / f"dist_{'revenue' if col == 'rev_f' else 'margin'}.png"
        fig.savefig(p, dpi=150)
        plt.close(fig)
        paths.append(p)
    return paths


# ------------------------------------------------------------ 第 5 小题第四步
def sample_two_reports(qualified, raw_batches):
    q = qualified.copy()
    q["rev_f"] = to_float_col(q, "revenue")
    q["np_f"] = to_float_col(q, "net_profit")
    loss = q[q["np_f"].notna() & (q["np_f"] < 0)].sort_values("np_f").iloc[0]
    high = q[q["rev_f"].notna()].sort_values("rev_f", ascending=False).iloc[0]

    out = []
    for tag, r in [("亏损报告", loss), ("营业收入最高", high)]:
        rid = r["report_id"]
        raw = None
        for b in raw_batches:
            sub = b[b["report_id"] == rid]
            if len(sub):
                raw = sub.iloc[0]
                break
        rec = {"类别": tag, "report_id": rid, "firm_id": r["firm_id"],
               "报告年度": int(r["report_year"]),
               "来源文件名": r["__source_file__"], "原始行号": int(r["__raw_row__"]),
               "清洗后营业收入(万元)": r["rev_f"], "清洗后净利润(万元)": r["np_f"]}
        if raw is not None:
            rec["原值营业收入"] = raw["revenue"]
            rec["原值净利润"] = raw["net_profit"]
            rec["金额单位"] = raw["amount_unit"]
        a, l, e = r["assets"], r["liabilities"], r["equity"]
        if a is not None and l is not None and e is not None:
            rec["会计恒等式差额(万元)"] = float(a - l - e)
        out.append(rec)
    return pd.DataFrame(out)


# ------------------------------------------------------------ 第 6 小题第一步
def industry_margin(qualified):
    q = qualified.copy()
    q = q[q["industry"].notna()]
    q["pm_f"] = to_float_col(q, "profit_margin")
    q["rev_f"] = to_float_col(q, "revenue")
    q["np_f"] = to_float_col(q, "net_profit")
    rows = []
    for (yr, ind), g in q.groupby(["report_year", "industry"], sort=True):
        g2 = g[g["pm_f"].notna()]
        if len(g2) == 0:
            continue
        rows.append({"报告年度": int(yr), "行业": ind, "有效企业数": len(g2),
                     "算术平均利润率": g2["pm_f"].mean(),
                     "汇总比率利润率": g2["np_f"].sum() / g2["rev_f"].sum()})
    return pd.DataFrame(rows)


# ------------------------------------------------------------ 第 6 小题第二步
def adjacent_revenue(qualified):
    q = qualified.copy()
    q["rev_f"] = to_float_col(q, "revenue")
    rows = []
    for a, b in zip(YEARS[:-1], YEARS[1:]):
        ga = q[(q["report_year"] == a) & q["rev_f"].notna()]
        gb = q[(q["report_year"] == b) & q["rev_f"].notna()]
        # 全样本
        full_a, full_b = ga["rev_f"].mean(), gb["rev_f"].mean()
        # 平衡样本
        fa = set(ga["firm_id"]); fb = set(gb["firm_id"])
        common = fa & fb
        bal_a = ga[ga["firm_id"].isin(common)]["rev_f"].mean()
        bal_b = gb[gb["firm_id"].isin(common)]["rev_f"].mean()
        rows.append({"上年": a, "本年": b,
                     "全样本上年企业数": len(ga), "全样本本年企业数": len(gb),
                     "全样本上年均值": full_a, "全样本本年均值": full_b,
                     "全样本差额": full_b - full_a,
                     "平衡样本企业数": len(common),
                     "平衡样本上年均值": bal_a, "平衡样本本年均值": bal_b,
                     "平衡样本差额": bal_b - bal_a})
    return pd.DataFrame(rows)


def plot_adjacent(adj, outdir):
    fig, ax = plt.subplots(figsize=(9, 4.5))
    x = [f"{a}→{b}" for a, b in zip(adj["上年"], adj["本年"])]
    ax.plot(x, adj["全样本差额"], marker="o", label="全样本差额", color="#4C78A8")
    ax.plot(x, adj["平衡样本差额"], marker="s", label="平衡样本差额", color="#E45756")
    ax.axhline(0, color="#888888", linewidth=0.8)
    ax.set_title("相邻年份平均营业收入变化：全样本与平衡样本")
    ax.set_xlabel("相邻年份")
    ax.set_ylabel("本年平均营业收入 − 上年平均营业收入（万元）")
    ax.legend()
    fig.tight_layout()
    p = outdir / "adjacent_revenue.png"
    fig.savefig(p, dpi=150)
    plt.close(fig)
    return p


# ------------------------------------------------------------ 第 6 小题第三步
def key_vs_nonkey(qualified):
    q = qualified.copy()
    q = q[q["industry"].notna() & (q["is_key"] != "未知")].copy()
    for c, name in [("revenue", "rev_f"), ("profit_margin", "pm_f"),
                    ("debt_ratio", "dr_f"), ("revenue_per_employee", "rpe_f")]:
        q[name] = to_float_col(q, c)

    # 信息完整样本：五项金额、员工数、行业、区县、企业类型均非缺失
    complete_mask = q[["revenue", "net_profit", "assets", "liabilities", "equity",
                       "employees", "industry", "district", "enterprise_type"]].notna().all(axis=1)
    q["complete"] = complete_mask

    metrics = [("营业收入", "rev_f"), ("利润率", "pm_f"),
               ("资产负债率", "dr_f"), ("人均营业收入", "rpe_f")]
    rows = []
    for (yr, ind, key), g in q.groupby(["report_year", "industry", "is_key"], sort=True):
        for scope, sub in [("逐项有效样本", g), ("信息完整样本", g[g["complete"]])]:
            rec = {"报告年度": int(yr), "行业": ind, "重点身份": key, "样本范围": scope,
                   "分组企业数": len(sub)}
            for label, col in metrics:
                v = sub[col].dropna()
                rec[f"{label}有效企业数"] = len(v)
                rec[f"{label}均值"] = v.mean() if len(v) else None
            rows.append(rec)
    return pd.DataFrame(rows)
