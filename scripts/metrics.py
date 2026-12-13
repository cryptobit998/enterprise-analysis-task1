"""第 4 小题：计算经营指标、核对原表比率、重算两种 ROE 并产出合格企业年度表。"""
from __future__ import annotations

from decimal import Decimal, getcontext

import pandas as pd

getcontext().prec = 34
TOL = Decimal("1e-8")


def isnan(v):
    if v is None:
        return True
    try:
        r = pd.isna(v)
    except (TypeError, ValueError):
        return False
    return bool(r) if isinstance(r, bool) else False


def D(v):
    """把值转成 Decimal；缺失返回 None。"""
    if isnan(v):
        return None
    if isinstance(v, Decimal):
        return v
    return Decimal(str(v))


# ------------------------------------------------------------ 四项经营指标
def compute_indicators(sel):
    """按企业年度表计算四项指标。返回 (新表, 有效记录数汇总)。"""
    out = sel.copy()
    out = out.sort_values(["firm_id", "report_year"]).reset_index(drop=True)

    profit_margin, debt_ratio, rev_per_emp, yoy = [], [], [], []
    for i in out.index:
        np_, rev = D(out.at[i, "net_profit"]), D(out.at[i, "revenue"])
        liab, assets = D(out.at[i, "liabilities"]), D(out.at[i, "assets"])
        emp = out.at[i, "employees"]

        # 利润率：营业收入 > 0
        profit_margin.append(np_ / rev if (np_ is not None and rev is not None and rev > 0) else None)
        # 资产负债率：资产 > 0
        debt_ratio.append(liab / assets if (liab is not None and assets is not None and assets > 0) else None)
        # 人均营业收入：员工数 > 0
        if not isnan(emp) and int(emp) > 0 and rev is not None:
            rev_per_emp.append(rev / Decimal(int(emp)))
        else:
            rev_per_emp.append(None)
        yoy.append(None)   # 下面按相邻年度填充

    out["profit_margin"] = profit_margin
    out["debt_ratio"] = debt_ratio
    out["revenue_per_employee"] = rev_per_emp

    # 同比增长率：必须使用同一企业相邻上一年度「选定报告」的营业收入
    idx = {(out.at[i, "firm_id"], int(out.at[i, "report_year"])): i for i in out.index}
    yoy = [None] * len(out)
    for i in out.index:
        fid = out.at[i, "firm_id"]
        yr = int(out.at[i, "report_year"])
        prev = idx.get((fid, yr - 1))
        if prev is None:
            continue
        cur_rev = D(out.at[i, "revenue"])
        prev_rev = D(out.at[prev, "revenue"])
        if cur_rev is not None and prev_rev is not None and prev_rev > 0:
            yoy[i] = cur_rev / prev_rev - Decimal(1)
    out["revenue_yoy"] = yoy

    summary = {c: int(out[c].notna().sum()) for c in
               ["profit_margin", "debt_ratio", "revenue_per_employee", "revenue_yoy"]}
    return out, summary


# ------------------------------------------------------------ 核对原表资产负债率
def check_debt_ratio(df):
    """用原表 asset_liability_ratio 核对重算值。返回 (表, 统计)。"""
    out = df.copy()
    status, drop = [], []
    for i in out.index:
        calc = D(out.at[i, "debt_ratio"])
        raw = D(out.at[i, "asset_liability_ratio"])
        if calc is None:
            status.append("无法计算")
            drop.append(False)
        elif raw is None:
            status.append("无法核对")
            drop.append(False)
        else:
            diff = abs(calc - raw)
            if diff > TOL:
                status.append("超过阈值")
                drop.append(True)
            else:
                status.append("核对一致")
                drop.append(False)
    out["debt_check"] = status
    out["_drop_debt"] = drop
    stats = {s: status.count(s) for s in ["核对一致", "超过阈值", "无法核对", "无法计算"]}
    return out, stats


# ------------------------------------------------------------ ROE 重算
def roe_value(net_profit, equity_cur, equity_prev):
    if net_profit is None or equity_cur is None or equity_prev is None:
        return None
    avg = (equity_cur + equity_prev) / Decimal(2)
    if avg <= 0:
        return None
    return net_profit / avg


def roe_prior_from_indicator(df, history):
    """重算值一：按原表 roe_prior_report_id 追溯上年报告。"""
    out = df.copy()
    hist = {}
    for _, r in history.iterrows():
        hist.setdefault(r["report_id"], []).append(r)

    v1, prior_used, reason = [], [], []
    for i in out.index:
        prior_id = out.at[i, "roe_prior_report_id"]
        ind_pub = out.at[i, "indicator_published_date"]
        cur_pub = out.at[i, "published_date"]
        if isnan(prior_id):
            v1.append(None); prior_used.append(None); reason.append("引用缺失"); continue
        rows = hist.get(prior_id, [])
        if len(rows) == 0:
            v1.append(None); prior_used.append(None); reason.append("前档不可见"); continue
        if len(rows) > 1:
            v1.append(None); prior_used.append(None); reason.append("前档存在多份"); continue
        pr = rows[0]

        # 同一企业、报告年度恰好相差一年
        pfid, pyear = pr["firm_id"], pr["report_year"]
        if isnan(pfid) or isnan(pyear):
            v1.append(None); prior_used.append(prior_id); reason.append("前档身份无法确认"); continue
        if pfid != out.at[i, "firm_id"]:
            v1.append(None); prior_used.append(prior_id); reason.append("前档属于另一企业"); continue
        if int(pyear) != int(out.at[i, "report_year"]) - 1:
            v1.append(None); prior_used.append(prior_id); reason.append("前档年度不符"); continue

        # 两份财报的公布日期均不晚于该条原表指标记录的公布日期
        if isnan(ind_pub):
            v1.append(None); prior_used.append(prior_id); reason.append("指标公布日期未知"); continue
        if not isnan(cur_pub) and cur_pub > ind_pub:
            v1.append(None); prior_used.append(prior_id); reason.append("本年财报晚于指标公布"); continue
        if not isnan(pr["published_date"]) and pr["published_date"] > ind_pub:
            v1.append(None); prior_used.append(prior_id); reason.append("前档晚于指标公布"); continue

        val = roe_value(D(out.at[i, "net_profit"]), D(out.at[i, "equity"]), D(pr["equity"]))
        if val is None:
            v1.append(None); prior_used.append(prior_id); reason.append("字段缺失或平均权益非正"); continue
        v1.append(val); prior_used.append(prior_id); reason.append("可计算")

    out["roe_calc1"] = v1
    out["roe_prior_used1"] = prior_used
    out["roe_reason1"] = reason
    return out


def roe_from_panel(df):
    """重算值二：取企业年度表中同一企业相邻上一年度「选定报告」。"""
    out = df.copy()
    idx = {(out.at[i, "firm_id"], int(out.at[i, "report_year"])): i for i in out.index}
    v2, prior_used, reason = [], [], []
    for i in out.index:
        fid = out.at[i, "firm_id"]
        yr = int(out.at[i, "report_year"])
        prev = idx.get((fid, yr - 1))
        if prev is None:
            v2.append(None); prior_used.append(None); reason.append("无相邻上一年度选定报告"); continue
        val = roe_value(D(out.at[i, "net_profit"]), D(out.at[i, "equity"]), D(out.at[prev, "equity"]))
        prior_used.append(out.at[prev, "report_id"])
        if val is None:
            v2.append(None); reason.append("字段缺失或平均权益非正"); continue
        v2.append(val); reason.append("可计算")
    out["roe_calc2"] = v2
    out["roe_prior_used2"] = prior_used
    out["roe_reason2"] = reason
    return out


def check_roe(df):
    """用原表 roe 核对重算值一。返回 (表, 统计)。"""
    out = df.copy()
    status, drop = [], []
    for i in out.index:
        calc = D(out.at[i, "roe_calc1"])
        raw = D(out.at[i, "roe"])
        if calc is None:
            status.append("无法核对")
            drop.append(False)
        elif raw is None:
            status.append("原表值缺失")
            drop.append(False)
        else:
            if abs(calc - raw) > TOL:
                status.append("超过阈值")
                drop.append(True)
            else:
                status.append("核对一致")
                drop.append(False)
    out["roe_check"] = status
    out["_drop_roe"] = drop
    stats = {s: status.count(s) for s in ["核对一致", "超过阈值", "原表值缺失", "无法核对"]}
    stats["无法核对原因"] = out.loc[out["roe_check"] == "无法核对", "roe_reason1"].value_counts().to_dict()
    return out, stats


def finalize(df):
    """统一剔除超限记录，返回 (合格企业年度表, 统计)。"""
    out = df.copy()
    drop = out["_drop_debt"] | out["_drop_roe"]
    n_drop = int(drop.sum())
    qualified = out[~drop].reset_index(drop=True)
    stats = {
        "资产负债率超限剔除": int(out["_drop_debt"].sum()),
        "ROE超限剔除": int(out["_drop_roe"].sum()),
        "合计剔除企业年度": n_drop,
        "保留企业数": int(qualified["firm_id"].nunique()),
        "保留企业年度数": len(qualified),
    }
    return qualified, stats
