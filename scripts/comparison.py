"""第 7 小题：按较早资料截止日重建面板，并与基准结果逐项比较。"""
from __future__ import annotations

import pandas as pd

import build as B
import metrics as M

TARGET = {2022: pd.Timestamp("2023-07-01"), 2023: pd.Timestamp("2024-07-01")}
BASE = pd.Timestamp("2026-01-01")


def full_pipeline(cutoff, T):
    """完整执行第 3、4 小题链路，返回 (合格企业年度表, 诊断)。"""
    sel, hist, diag, extra = B.build(cutoff, T)
    df, s1 = M.compute_indicators(sel)
    df, s2 = M.check_debt_ratio(df)
    df = M.roe_prior_from_indicator(df, hist)
    df = M.roe_from_panel(df)
    df, s3 = M.check_roe(df)
    q, s4 = M.finalize(df)
    diag = dict(diag)
    diag["四项指标有效数"] = s1
    diag["资产负债率核对"] = s2
    diag["ROE核对"] = s3
    diag["剔除与保留"] = s4
    return q, diag, extra


def panel_summary(q):
    return {"企业数": int(q["firm_id"].nunique()), "企业年度记录数": len(q)}


def target_slice(q, year):
    return q[q["report_year"] == year].reset_index(drop=True)


# ------------------------------------------------------------ 第二步 样本范围
def scope_compare(early, base, year):
    e = target_slice(early, year)
    b = target_slice(base, year)
    ek = set(e["firm_id"]); bk = set(b["firm_id"])
    both = sorted(ek & bk)
    only_e = sorted(ek - bk)
    only_b = sorted(bk - ek)
    rows = [{"报告年度": year, "两个时点均出现": len(both),
             "仅早期出现": len(only_e), "仅基准出现": len(only_b)}]
    detail = []
    for fid in only_e:
        r = e[e["firm_id"] == fid].iloc[0]
        detail.append({"报告年度": year, "firm_id": fid, "出现时点": "仅早期",
                       "report_id": r["report_id"], "published_date": r["published_date"]})
    for fid in only_b:
        r = b[b["firm_id"] == fid].iloc[0]
        detail.append({"报告年度": year, "firm_id": fid, "出现时点": "仅基准",
                       "report_id": r["report_id"], "published_date": r["published_date"]})
    return pd.DataFrame(rows), pd.DataFrame(detail), both


# ------------------------------------------------------------ 第三步 财报修订与指标
IND_COLS = ["profit_margin", "debt_ratio", "revenue_per_employee", "revenue_yoy"]


def _val(v):
    if v is None:
        return None
    try:
        if pd.isna(v):
            return None
    except (TypeError, ValueError):
        pass
    return v


def report_changes(early, base, year, both):
    e = target_slice(early, year).set_index("firm_id")
    b = target_slice(base, year).set_index("firm_id")
    rows, changed_id, sup_rel = [], 0, 0
    examples = []
    for fid in both:
        if fid not in e.index or fid not in b.index:
            continue
        re_, rb = e.loc[fid], b.loc[fid]
        same_id = re_["report_id"] == rb["report_id"]
        if not same_id:
            changed_id += 1
            sup = rb["supersedes_report_id"]
            if _val(sup) is not None and sup == re_["report_id"]:
                sup_rel += 1
                examples.append({"firm_id": fid, "早期report_id": re_["report_id"],
                                 "基准report_id": rb["report_id"],
                                 "早期营业收入": re_["revenue"], "基准营业收入": rb["revenue"],
                                 "替代关系": f"{rb['report_id']} 替代 {re_['report_id']}",
                                 "早期公布日期": re_["published_date"],
                                 "基准公布日期": rb["published_date"]})
        rec = {"firm_id": fid, "report_id是否变更": not same_id}
        for c in IND_COLS:
            a, bb = _val(re_[c]), _val(rb[c])
            if a is None and bb is None:
                rec[c] = "两边均缺失"
            elif a is None or bb is None:
                rec[c] = "单边缺失"
            elif a == bb:
                rec[c] = "相同"
            else:
                rec[c] = "变化"
        rows.append(rec)
    df = pd.DataFrame(rows)
    summary = {"报告年度": year, "共同企业数": len(both),
               "报告编号变更": changed_id, "其中存在明确替代关系": sup_rel}
    for c in IND_COLS:
        if len(df):
            vc = df[c].value_counts().to_dict()
            summary[f"{c}_变化"] = vc.get("变化", 0)
            summary[f"{c}_单边缺失"] = vc.get("单边缺失", 0)
    return summary, df, pd.DataFrame(examples)


# ------------------------------------------------------------ 第四步 晚公布的原表指标
RAW_RATIOS = ["asset_liability_ratio", "roe", "current_ratio", "quick_ratio"]


def indicator_changes(early, base, year, both):
    e = target_slice(early, year).set_index("firm_id")
    b = target_slice(base, year).set_index("firm_id")
    rows, late = [], []
    for fid in both:
        if fid not in e.index or fid not in b.index:
            continue
        re_, rb = e.loc[fid], b.loc[fid]
        rec = {"firm_id": fid, "report_id相同": re_["report_id"] == rb["report_id"]}
        for c in RAW_RATIOS:
            a, bb = _val(re_[c]), _val(rb[c])
            if a is None and bb is None:
                rec[c] = "两边均缺失"
            elif a is None or bb is None:
                rec[c] = "单边缺失"
            elif a == bb:
                rec[c] = "相同"
            else:
                rec[c] = "变化"
        rows.append(rec)
        # report_id 相同，但早期指标不可见、基准可见
        if re_["report_id"] == rb["report_id"] and re_["ind_status"] != "已匹配" and rb["ind_status"] == "已匹配":
            late.append({"firm_id": fid, "report_id": rb["report_id"],
                         "指标记录公布日期": rb["indicator_published_date"],
                         "早期截止日": TARGET[year], "基准截止日": BASE,
                         "资产负债率": rb["asset_liability_ratio"],
                         "roe": rb["roe"]})
    df = pd.DataFrame(rows)
    summary = {"报告年度": year, "共同企业数": len(both),
               "report_id相同但指标晚公布": len(late)}
    for c in RAW_RATIOS:
        if len(df):
            vc = df[c].value_counts().to_dict()
            summary[f"{c}_变化"] = vc.get("变化", 0)
            summary[f"{c}_单边缺失"] = vc.get("单边缺失", 0)
    return summary, df, pd.DataFrame(late)


# ------------------------------------------------------------ 第五步 行业与重点身份
def attribute_changes(early, base, year, both):
    e = target_slice(early, year).set_index("firm_id")
    b = target_slice(base, year).set_index("firm_id")
    rows = []
    for fid in both:
        if fid not in e.index or fid not in b.index:
            continue
        re_, rb = e.loc[fid], b.loc[fid]
        for col, label in [("industry", "行业"), ("is_key", "重点身份")]:
            a, bb = _val(re_[col]), _val(rb[col])
            a_unk = a is None or (label == "重点身份" and a == "未知")
            b_unk = bb is None or (label == "重点身份" and bb == "未知")
            if a_unk and not b_unk:
                kind = "从未知变为已知"
            elif not a_unk and b_unk:
                kind = "从已知变为未知"
            elif a_unk and b_unk:
                kind = "两次均未知"
            elif a == bb:
                kind = "两次均已知且相同"
            else:
                kind = "两次均已知但取值改变"
            rows.append({"firm_id": fid, "属性": label, "早期取值": a, "基准取值": bb, "变化类型": kind})
    df = pd.DataFrame(rows)
    summary = df.groupby(["属性", "变化类型"]).size().reset_index(name="数量") if len(df) else pd.DataFrame()
    return summary, df


# ------------------------------------------------------------ 第六步 ROE 与上年报告
def roe_changes(early, base, year, both):
    e = target_slice(early, year).set_index("firm_id")
    b = target_slice(base, year).set_index("firm_id")
    rows = []
    for fid in both:
        if fid not in e.index or fid not in b.index:
            continue
        re_, rb = e.loc[fid], b.loc[fid]
        rec = {"firm_id": fid}
        for c, label in [("roe_calc1", "重算值一"), ("roe_calc2", "重算值二")]:
            a, bb = _val(re_[c]), _val(rb[c])
            if a is None and bb is None:
                rec[f"{label}变化"] = "两边均缺失"
            elif a is None or bb is None:
                rec[f"{label}变化"] = "单边缺失"
            elif a == bb:
                rec[f"{label}变化"] = "相同"
            else:
                rec[f"{label}变化"] = "变化"
        for c, label in [("roe_prior_used1", "重算值一上年报告"),
                         ("roe_prior_used2", "重算值二上年报告")]:
            a, bb = _val(re_[c]), _val(rb[c])
            rec[f"{label}变化"] = "相同" if a == bb else ("单边缺失" if (a is None or bb is None) else "变化")
        rows.append(rec)
    df = pd.DataFrame(rows)
    summary = {}
    if len(df):
        for c in df.columns:
            if c == "firm_id":
                continue
            summary[c] = df[c].value_counts().to_dict()
    return summary, df
