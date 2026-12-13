"""第 2 小题：七张原表逐表清洗。

每张表按「读入诊断 → 整理文本 → 转换类型 → 检查重复与键」四步处理，
清洗后的表留在内存中衔接后续步骤，不落盘。
"""
from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pandas as pd

from lib import (MISSING_TOKENS, UNIT_FACTOR, drop_nonbusiness, is_missing,
                 norm_text, parse_amount, parse_date, parse_int, parse_ratio,
                 read_csv_raw, read_excel_raw)

DATA = Path(__file__).resolve().parent.parent / "data"

META_COLS = {"export_batch_note", "__source_file__", "__raw_row__", ""}
AMOUNT_COLS = ["revenue", "net_profit", "assets", "liabilities", "equity"]


def biz_cols(df):
    return [c for c in df.columns if c not in META_COLS]


def all_cols(df):
    """参与非业务行判定的全部原始列（含无名序号列与来源导出附列）。"""
    return [c for c in df.columns if c not in ("__source_file__", "__raw_row__")]


def text_pass(df, cols):
    """整理文本：规范化、去缺失标记。返回 (新表, 缺失标记计数)。"""
    out = df.copy()
    miss = {}
    for c in cols:
        n = 0
        vals = []
        for v in out[c].tolist():
            s = norm_text(v)
            if s is None or s in MISSING_TOKENS:
                vals.append(None)
                n += 1
            else:
                vals.append(s)
        out[c] = vals
        miss[c] = n
    return out, miss


def dup_report(df, cols):
    """全部业务字段完全一致的重复记录数。"""
    sub = df[cols].astype(object).where(df[cols].notna(), other=None)
    return int(sub.duplicated().sum())


def date_col(df, col):
    """转换日期列，返回 (值列表, 状态计数)。"""
    vals, cnt = [], {}
    for v in df[col].tolist():
        ts, st = parse_date(v)
        vals.append(ts)
        cnt[st] = cnt.get(st, 0) + 1
    return vals, cnt


def date_states(df, col):
    """逐行返回日期解析状态，供有效期判定区分『原本为空』与『无法解析』。"""
    return [parse_date(v)[1] for v in df[col].tolist()]


# ------------------------------------------------------------------ 登记表
def clean_registry():
    df = read_csv_raw(DATA / "enterprise_registry.csv", "gb18030", ";")
    cols = biz_cols(df)
    diag = {"原始行列": df.shape, "原始列名": list(df.columns)}
    df, reasons = drop_nonbusiness(df, cols, all_cols(df))
    diag["非业务行"] = reasons
    df, miss = text_pass(df, cols)
    diag["缺失标记"] = miss

    dates = {}
    for c in ["published_date", "established_date", "exit_date", "code_reference_date"]:
        df[c], dates[c] = date_col(df, c)
    diag["日期状态"] = dates

    df["version"] = [parse_int(v)[0] for v in df["version"]]

    # 公布日期早于成立日期 → 公布日期记为缺失
    bad = []
    for i in df.index:
        p, e = df.at[i, "published_date"], df.at[i, "established_date"]
        if p is not None and e is not None and p < e:
            bad.append(i)
    diag["公布早于成立"] = len(bad)
    df.loc[bad, "published_date"] = None

    for c in ["source_code", "registry_record_id", "supersedes_record_id"]:
        df[c] = df[c].astype(object)

    diag["完整重复"] = dup_report(df, cols)
    diag["登记编号缺失"] = int(df["registry_record_id"].isna().sum())
    diag["登记编号重复"] = int(df["registry_record_id"].duplicated().sum())
    diag["修订引用数"] = int(df["supersedes_record_id"].notna().sum())
    diag["业务行数"] = len(df)
    return df.drop(columns=[c for c in ["export_batch_note", ""] if c in df.columns]), diag


# ------------------------------------------------------------------ 属性历史表
def clean_profile():
    df = read_excel_raw(DATA / "enterprise_profile_history.xlsx")
    cols = biz_cols(df)
    diag = {"原始行列": df.shape, "原始列名": list(df.columns)}
    df, reasons = drop_nonbusiness(df, cols, all_cols(df))
    diag["非业务行"] = reasons
    df, miss = text_pass(df, cols)
    diag["缺失标记"] = miss

    dates = {}
    vt_state = date_states(df, "valid_to")
    for c in ["published_date", "code_reference_date", "valid_from", "valid_to"]:
        df[c], dates[c] = date_col(df, c)
    df["valid_to_state"] = vt_state
    diag["日期状态"] = dates
    diag["valid_to原本为空"] = sum(1 for s in vt_state if s == "missing")
    diag["valid_to非空无法解析"] = sum(1 for s in vt_state if s not in ("missing",) and not s.startswith("iso") and s != "excel_serial")

    df["version"] = [parse_int(v)[0] for v in df["version"]]
    for c in ["source_code", "profile_record_id", "supersedes_record_id"]:
        df[c] = df[c].astype(object)

    diag["完整重复"] = dup_report(df, cols)
    diag["属性编号缺失"] = int(df["profile_record_id"].isna().sum())
    diag["属性编号重复"] = int(df["profile_record_id"].duplicated().sum())
    diag["修订引用数"] = int(df["supersedes_record_id"].notna().sum())
    diag["业务行数"] = len(df)
    return df.drop(columns=[c for c in ["export_batch_note", ""] if c in df.columns]), diag


# ------------------------------------------------------------------ 财报
def clean_financial(path, encoding=None, sep=None):
    if path.suffix == ".csv":
        df = read_csv_raw(path, encoding, sep)
    else:
        df = read_excel_raw(path)
    cols = biz_cols(df)
    diag = {"原始行列": df.shape, "原始列名": list(df.columns)}
    df, reasons = drop_nonbusiness(df, cols, all_cols(df))
    diag["非业务行"] = reasons
    df, miss = text_pass(df, cols)
    diag["缺失标记"] = miss

    dates = {}
    for c in ["published_date", "code_reference_date"]:
        df[c], dates[c] = date_col(df, c)
    diag["日期状态"] = dates

    df["report_year"] = [parse_int(v)[0] for v in df["report_year"]]
    df["version"] = [parse_int(v)[0] for v in df["version"]]
    for c in ["source_code", "report_id", "supersedes_report_id"]:
        df[c] = df[c].astype(object)

    # 金额解析与单位换算
    amt_status, unit_status = {}, {}
    parsed = {c: [] for c in AMOUNT_COLS}
    status_rows = {c: [] for c in AMOUNT_COLS}
    for i in df.index:
        unit = df.at[i, "amount_unit"]
        factor = UNIT_FACTOR.get(unit) if unit is not None else None
        us = "ok" if factor is not None else ("missing" if unit is None else "unknown_unit")
        unit_status[us] = unit_status.get(us, 0) + 1
        for c in AMOUNT_COLS:
            d, st = parse_amount(df.at[i, c])
            if d is not None and factor is not None:
                d = d * factor
            elif factor is None:
                d = None
                st = "unit_missing" if st == "ok" else st
            amt_status.setdefault(c, {})
            amt_status[c][st] = amt_status[c].get(st, 0) + 1
            parsed[c].append(d)
            status_rows[c].append(st)
    diag["金额单位状态"] = unit_status
    diag["金额解析状态"] = amt_status

    for c in AMOUNT_COLS:
        df[c] = parsed[c]
        df[f"__st_{c}__"] = status_rows[c]

    # 负值规则：营业收入、资产、负债不得为负
    neg_cnt = {}
    for c in ["revenue", "assets", "liabilities"]:
        bad = [i for i in df.index if df.at[i, c] is not None and df.at[i, c] < 0]
        neg_cnt[c] = len(bad)
        df.loc[bad, c] = None
    diag["负值记缺失"] = neg_cnt

    # 员工数须为非负整数
    emp_vals, emp_status, emp_states = [], {}, []
    for v in df["employees"].tolist():
        n, st = parse_int(v)
        if n is not None and n < 0:
            n, st = None, "negative"
        emp_status[st] = emp_status.get(st, 0) + 1
        emp_vals.append(n)
        emp_states.append(st)
    df["employees"] = pd.array(emp_vals, dtype="Int64")
    df["__st_employees__"] = emp_states
    diag["员工数状态"] = emp_status

    # 会计恒等式
    unbalanced = []
    for i in df.index:
        a, l, e = df.at[i, "assets"], df.at[i, "liabilities"], df.at[i, "equity"]
        if a is not None and l is not None and e is not None:
            if abs(a - l - e) > Decimal("0.03"):
                unbalanced.append(i)
    diag["恒等式超限"] = len(unbalanced)
    diag["亏损记录数"] = int(sum(1 for i in df.index if df.at[i, "net_profit"] is not None and df.at[i, "net_profit"] < 0))
    diag["负权益记录数"] = int(sum(1 for i in df.index if df.at[i, "equity"] is not None and df.at[i, "equity"] < 0))

    # 记录超限清单（供第 3 小题跨批拦截），随后剔除
    over_list = df.loc[unbalanced, ["report_id", "published_date", "__source_file__", "__raw_row__"]].copy()
    df = df.drop(index=unbalanced).reset_index(drop=True)

    diag["完整重复"] = dup_report(df, cols)
    diag["报告编号缺失"] = int(df["report_id"].isna().sum())
    diag["报告编号重复"] = int(df["report_id"].duplicated().sum())
    diag["修订引用数"] = int(df["supersedes_report_id"].notna().sum())
    diag["业务行数"] = len(df)
    return df.drop(columns=[c for c in ["export_batch_note", ""] if c in df.columns]), diag, over_list


# ------------------------------------------------------------------ 代码对照表
def clean_crosswalk():
    df = read_csv_raw(DATA / "entity_crosswalk.csv", "utf-8", ",")
    cols = biz_cols(df)
    diag = {"原始行列": df.shape, "原始列名": list(df.columns)}
    df, reasons = drop_nonbusiness(df, cols, all_cols(df))
    diag["非业务行"] = reasons
    df, miss = text_pass(df, cols)
    diag["缺失标记"] = miss

    dates = {}
    vt_state = date_states(df, "valid_to")
    for c in ["published_date", "valid_from", "valid_to"]:
        df[c], dates[c] = date_col(df, c)
    df["valid_to_state"] = vt_state
    diag["日期状态"] = dates
    diag["valid_to原本为空"] = sum(1 for s in vt_state if s == "missing")
    diag["valid_to非空无法解析"] = sum(1 for s in vt_state if s not in ("missing",) and not s.startswith("iso") and s != "excel_serial")

    for c in ["source_code", "firm_id"]:
        df[c] = df[c].astype(object)
    diag["完整重复"] = dup_report(df, cols)
    diag["业务行数"] = len(df)
    return df.drop(columns=[c for c in ["export_batch_note", ""] if c in df.columns]), diag


# ------------------------------------------------------------------ 重点企业名录
def clean_key():
    df = read_excel_raw(DATA / "key_enterprise_history.xlsx")
    cols = biz_cols(df)
    diag = {"原始行列": df.shape, "原始列名": list(df.columns)}
    df, reasons = drop_nonbusiness(df, cols, all_cols(df))
    diag["非业务行"] = reasons
    df, miss = text_pass(df, cols)
    diag["缺失标记"] = miss

    dates = {}
    for c in ["published_date", "code_reference_date"]:
        df[c], dates[c] = date_col(df, c)
    diag["日期状态"] = dates

    ly_status = {}
    ly_vals = []
    for v in df["list_year"].tolist():
        n, st = parse_int(v)
        ly_status[st] = ly_status.get(st, 0) + 1
        ly_vals.append(n)
    df["list_year"] = ly_vals
    diag["名录年度状态"] = ly_status
    df["version"] = [parse_int(v)[0] for v in df["version"]]
    for c in ["source_code", "list_record_id", "supersedes_record_id"]:
        df[c] = df[c].astype(object)

    diag["is_key取值"] = df["is_key"].value_counts(dropna=False).to_dict()
    diag["rating取值"] = df["rating"].value_counts(dropna=False).to_dict()
    diag["完整重复"] = dup_report(df, cols)
    diag["名录编号缺失"] = int(df["list_record_id"].isna().sum())
    diag["名录编号重复"] = int(df["list_record_id"].duplicated().sum())
    diag["修订引用数"] = int(df["supersedes_record_id"].notna().sum())
    diag["业务行数"] = len(df)
    return df.drop(columns=[c for c in ["export_batch_note", ""] if c in df.columns]), diag


# ------------------------------------------------------------------ 财务指标表
def clean_indicators():
    df = read_csv_raw(DATA / "financial_indicators.csv", "gb18030", ";")
    cols = biz_cols(df)
    diag = {"原始行列": df.shape, "原始列名": list(df.columns)}
    df, reasons = drop_nonbusiness(df, cols, all_cols(df))
    diag["非业务行"] = reasons
    df, miss = text_pass(df, cols)
    diag["缺失标记"] = miss

    df["published_date"], dates = date_col(df, "published_date")
    diag["日期状态"] = {"published_date": dates}
    for c in ["report_id", "roe_prior_report_id"]:
        df[c] = df[c].astype(object)

    ratio_cols = ["asset_liability_ratio", "roe", "current_ratio", "quick_ratio"]
    st = {}
    for c in ratio_cols:
        vals = []
        st[c] = {}
        for v in df[c].tolist():
            d, s = parse_ratio(v)
            vals.append(d)
            st[c][s] = st[c].get(s, 0) + 1
        df[c] = vals
    diag["指标解析状态"] = st
    diag["ratio_unit取值"] = df["ratio_unit"].value_counts(dropna=False).to_dict()
    diag["总资产周转率非空数"] = int(df["total_asset_turnover"].notna().sum())

    diag["完整重复"] = dup_report(df, cols)
    diag["报告编号缺失"] = int(df["report_id"].isna().sum())
    diag["报告编号重复"] = int(df["report_id"].duplicated().sum())
    diag["上年引用数"] = int(df["roe_prior_report_id"].notna().sum())
    diag["业务行数"] = len(df)
    return df.drop(columns=[c for c in ["export_batch_note", ""] if c in df.columns]), diag
