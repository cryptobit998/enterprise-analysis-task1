"""第一题共用解析库。

职责：只负责「把脏文本变成可信的值」，不做任何业务判断。
所有函数都返回 (值, 状态)，状态用于按原因汇总异常数量。
"""
from __future__ import annotations

import csv
import re
import unicodedata
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

import pandas as pd

MISSING_TOKENS = {"", "NA", "N/A", "null", "--"}
EXCEL_EPOCH = date(1899, 12, 30)
UNIT_FACTOR = {"元": Decimal("0.0001"), "万元": Decimal("1"), "百万元": Decimal("100")}


# ---------------------------------------------------------------- 文本规范化
def norm_text(v):
    """NFKC 规范化、去 BOM 与零宽字符、去首尾空白。空值返回 None。"""
    if v is None:
        return None
    if isinstance(v, float) and pd.isna(v):
        return None
    s = unicodedata.normalize("NFKC", str(v))
    s = s.replace("\ufeff", "").replace("\u200b", "")
    s = s.strip()
    return s


def is_missing(v):
    s = norm_text(v)
    return s is None or s in MISSING_TOKENS


def norm_col(c):
    """列名规范化：去 BOM/零宽、去首尾空白、去掉 '来源_' 前缀。"""
    s = norm_text(c)
    if s is None:
        return ""
    if s.startswith("来源_"):
        s = s[3:]
    return s


# ---------------------------------------------------------------- 日期解析
_RE_DASH = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
_RE_SLASH = re.compile(r"(\d{4})/(\d{2})/(\d{2})")
_RE_DMY = re.compile(r"(\d{2})/(\d{2})/(\d{4})")
_RE_SERIAL = re.compile(r"\d+(\.\d+)?")


def parse_date(v):
    """返回 (pd.Timestamp | None, 状态)。

    状态取值：missing / iso_dash / iso_slash / excel_serial /
    ambiguous_dmy（日月顺序不明，记未知）/ invalid_* / unparseable
    """
    s = norm_text(v)
    if s is None or s in MISSING_TOKENS:
        return None, "missing"

    m = _RE_DASH.fullmatch(s)
    if m:
        try:
            return pd.Timestamp(int(m[1]), int(m[2]), int(m[3])), "iso_dash"
        except ValueError:
            return None, "invalid_dash"

    m = _RE_SLASH.fullmatch(s)
    if m:
        try:
            return pd.Timestamp(int(m[1]), int(m[2]), int(m[3])), "iso_slash"
        except ValueError:
            return None, "invalid_slash"

    if _RE_DMY.fullmatch(s):
        return None, "ambiguous_dmy"

    if _RE_SERIAL.fullmatch(s):
        try:
            d = EXCEL_EPOCH + timedelta(days=int(Decimal(s)))
            return pd.Timestamp(d), "excel_serial"
        except (InvalidOperation, OverflowError, ValueError):
            return None, "invalid_serial"

    return None, "unparseable"


# ---------------------------------------------------------------- 数值解析
_RE_NUM = re.compile(r"[+-]?\d+(\.\d+)?([eE][+-]?\d+)?")


def parse_amount(v):
    """解析金额原值，返回 (Decimal | None, 状态)。

    点和逗号都可作小数分隔符；括号表示负数；多个分隔符且含义无法确认记为缺失。
    状态：missing / ok / paren_neg / multi_sep / unparseable
    """
    s = norm_text(v)
    if s is None or s in MISSING_TOKENS:
        return None, "missing"

    neg = False
    if s.startswith("(") and s.endswith(")"):
        neg = True
        s = s[1:-1].strip()

    dots, commas = s.count("."), s.count(",")
    if dots + commas > 1:
        return None, "multi_sep"
    if commas == 1:
        s = s.replace(",", ".")

    if not _RE_NUM.fullmatch(s):
        return None, "unparseable"
    try:
        d = Decimal(s)
    except InvalidOperation:
        return None, "unparseable"
    if neg:
        d = -d
    return d, ("paren_neg" if neg else "ok")


def parse_ratio(v):
    """解析比率类原值，返回 (Decimal | None, 状态)。带百分号时只换算一次。"""
    s = norm_text(v)
    if s is None or s in MISSING_TOKENS:
        return None, "missing"

    pct = s.endswith("%")
    if pct:
        s = s[:-1].strip()

    dots, commas = s.count("."), s.count(",")
    if dots + commas > 1:
        return None, "multi_sep"
    if commas == 1:
        s = s.replace(",", ".")

    if not _RE_NUM.fullmatch(s):
        return None, "unparseable"
    try:
        d = Decimal(s)
    except InvalidOperation:
        return None, "unparseable"
    if pct:
        d = d / Decimal(100)
    return d, ("percent" if pct else "ok")


def parse_int(v):
    """解析整数（年份、员工数、版本号），返回 (int | None, 状态)。"""
    s = norm_text(v)
    if s is None or s in MISSING_TOKENS:
        return None, "missing"
    if re.fullmatch(r"[+-]?\d+", s):
        return int(s), "ok"
    return None, "unparseable"


# ---------------------------------------------------------------- 原表读入
def read_csv_raw(path: Path, encoding: str, sep: str):
    """按文本读入 CSV，返回 (DataFrame, 原始行号列表)。

    原始行号按 CSV 逻辑记录计：表头占第 1 行，第一条业务记录为第 2 行。
    字段内含换行时，一条记录可能跨多个物理行，这里记录该记录的起始物理行号。
    """
    rows, starts = [], []
    with open(path, "r", encoding=encoding, newline="") as f:
        rd = csv.reader(f, delimiter=sep)
        header = next(rd)
        prev_end = 1
        for rec in rd:
            rows.append(rec)
            starts.append(prev_end + 1)
            prev_end = rd.line_num
    cols = [norm_col(c) for c in header]
    df = pd.DataFrame(rows, columns=cols)
    df["__source_file__"] = path.name
    df["__raw_row__"] = starts
    return df


def read_excel_raw(path: Path):
    """读入 Excel 的 data 工作表。

    第 3 行为正式列名，业务记录从第 4 行起；首列为无名序号列（清洗时剔除）。
    __raw_row__ 为该记录在 Excel 中的实际行号。
    """
    raw = pd.read_excel(path, sheet_name="data", header=None, dtype=object, engine="openpyxl")
    header = [norm_col(x) for x in raw.iloc[2].tolist()]
    body = raw.iloc[3:].copy()
    body.columns = header
    body = body.reset_index(drop=True)
    body["__source_file__"] = path.name
    body["__raw_row__"] = [i + 4 for i in range(len(body))]
    return body


def drop_nonbusiness(df, header_cols, all_cols=None):
    """剔除重复表头行、汇总行与全空行。返回 (保留表, 计数)。

    header_cols：业务列名，用于识别重复表头行。
    all_cols：参与「汇总行 / 全空行」判定的列。Excel 的汇总行只在首列
    无名序号列写『合计』，业务列全空，因此必须把该列纳入判定。
    """
    if all_cols is None:
        all_cols = header_cols
    reasons = {"重复表头行": 0, "汇总行": 0, "全空行": 0}
    keep = []
    for i, row in df.iterrows():
        biz = [norm_text(row[c]) for c in header_cols]
        every = [norm_text(row[c]) for c in all_cols]
        if biz == list(header_cols):
            reasons["重复表头行"] += 1
        elif any(v == "合计" for v in every):
            reasons["汇总行"] += 1
        elif all(v is None or v == "" for v in every):
            reasons["全空行"] += 1
        else:
            keep.append(i)
    return df.loc[keep].reset_index(drop=True), reasons
