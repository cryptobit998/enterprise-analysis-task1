"""组装企业年度表：把第 2 小题清洗结果送入第 3 小题链路。"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd

import clean as C
import panel as P

META = {"export_batch_note", "__source_file__", "__raw_row__", ""}


def biz(df):
    return [c for c in df.columns if c not in META and not c.startswith("__st_")]


def load_cleaned():
    reg, d_reg = C.clean_registry()
    pro, d_pro = C.clean_profile()
    b1, d_b1, o1 = C.clean_financial(C.DATA / "financial_batch_1.csv", "gb18030", ";")
    b2, d_b2, o2 = C.clean_financial(C.DATA / "financial_batch_2.xlsx")
    cw, d_cw = C.clean_crosswalk()
    key, d_key = C.clean_key()
    ind, d_ind = C.clean_indicators()
    over = pd.concat([o1, o2], ignore_index=True)
    return {"reg": reg, "pro": pro, "b1": b1, "b2": b2, "cw": cw, "key": key,
            "ind": ind, "over": over,
            "diag": {"reg": d_reg, "pro": d_pro, "b1": d_b1, "b2": d_b2,
                     "cw": d_cw, "key": d_key, "ind": d_ind}}


def build(cutoff, T):
    """按资料截止日重建企业年度表。返回 (企业年度表, 历史报告, 诊断)。"""
    diag = {}
    cutoff = pd.Timestamp(cutoff)

    # ---- 第一步：可见性筛选
    vis = {}
    for k in ["reg", "pro", "b1", "b2", "cw", "key", "ind"]:
        vis[k], diag[f"可见_{k}"] = P.visible(T[k], cutoff)

    over_vis = T["over"][T["over"]["published_date"].notna() & (T["over"]["published_date"] < cutoff)]
    block = set(over_vis["report_id"].dropna().tolist())
    diag["超限拦截编号数"] = len(block)

    fin = pd.concat([vis["b1"], vis["b2"]], ignore_index=True)
    n_before = len(fin)
    fin = fin[~fin["report_id"].isin(block)].reset_index(drop=True)
    diag["拼接可见财报"] = n_before
    diag["跨批同号剔除"] = n_before - len(fin)
    diag["剔除后可见财报"] = len(fin)

    # ---- 第二步：匹配统一企业编号
    cw_dedup, cw_usable, d_cw = P.build_crosswalk(vis["cw"])
    diag["对照表"] = d_cw
    fin = P.match_firm(fin, cw_usable)
    diag["财报匹配"] = P.match_summary(fin)
    for k in ["reg", "pro", "key"]:
        vis[k] = P.match_firm(vis[k], cw_usable)
        diag[f"{k}匹配"] = P.match_summary(vis[k])

    # ---- 第三步：核查副本并选定版本
    cand, conflict_ids, no_id_rows, d_dedup = P.dedup_financial(fin)
    diag["副本核查"] = d_dedup
    sel, d_sel = P.select_versions(cand, conflict_ids, no_id_rows, cutoff)
    diag["版本选择"] = d_sel
    diag["入选报告数"] = len(sel)

    # ---- 第四至六步：连接补充信息
    reg_valid, d = P.resolve_records(vis["reg"], "registry_record_id", "supersedes_record_id", biz(vis["reg"]))
    diag["登记核查"] = d
    sel = P.connect_registry(sel, reg_valid)

    pro_valid, d = P.resolve_records(vis["pro"], "profile_record_id", "supersedes_record_id", biz(vis["pro"]))
    diag["属性核查"] = d
    sel = P.connect_profile(sel, pro_valid)

    key_valid, d = P.resolve_records(vis["key"], "list_record_id", "supersedes_record_id", biz(vis["key"]))
    diag["名录核查"] = d
    sel = P.connect_key(sel, key_valid)

    # ---- 第七步：连接原表指标
    # 指标表没有修订替代关系：roe_prior_report_id 是「计算 ROE 所引用的上年报告」，
    # 只核查 report_id 副本，不做替代剔除。
    ind_valid, d = P.resolve_records(vis["ind"], "report_id", "roe_prior_report_id",
                                     biz(vis["ind"]), has_supersedes=False)
    diag["指标核查"] = d
    sel = P.connect_indicators(sel, ind_valid)

    sel["employees"] = pd.array(sel["employees"].tolist(), dtype="Int64")
    sel["report_year"] = sel["report_year"].astype(int)

    # 历史报告：去重且无冲突的可见报告，供第 4 小题追溯前档
    history = cand.copy()
    return sel, history, diag, {"cand": cand, "conflict_ids": conflict_ids,
                                "fin_matched": fin,
                                "reg_valid": reg_valid, "pro_valid": pro_valid,
                                "key_valid": key_valid, "ind_valid": ind_valid}
