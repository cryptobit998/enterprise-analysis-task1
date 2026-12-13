"""第 3 小题：拼接财报、匹配企业编号、选定版本并连接补充信息。

build_panel(cutoff) 完整封装「按资料截止日重建企业年度表」的链路，
第 7 小题只需换 cutoff 即可重跑。
"""
from __future__ import annotations

from collections import defaultdict
from decimal import Decimal

import pandas as pd

AMT = ["revenue", "net_profit", "assets", "liabilities", "equity"]
FIN_KEYCOLS = ["source_code", "report_year", "version", "supersedes_report_id",
               "code_reference_date", "source_id", "published_date"]
TOL = Decimal("1e-8")


def isna(v):
    if v is None:
        return True
    try:
        r = pd.isna(v)
    except (TypeError, ValueError):
        return False
    return bool(r) if isinstance(r, bool) else False


# ------------------------------------------------------------ 可见性筛选
def visible(df, cutoff):
    pub = df["published_date"]
    unknown = int(pub.isna().sum())
    later = int((pub.notna() & (pub >= cutoff)).sum())
    keep = df[pub.notna() & (pub < cutoff)].copy()
    return keep, {"公布日期未知": unknown, "公布日期不早于截止日": later, "可见行数": len(keep)}


# ------------------------------------------------------------ 企业编号匹配
def build_crosswalk(cw_vis):
    """去重并排除不可用记录。返回 (去重后对照表, 可用于匹配的对照表, 诊断)。"""
    cols = [c for c in cw_vis.columns if c not in ("__source_file__", "__raw_row__", "valid_to_state")]
    dedup = cw_vis.drop_duplicates(subset=cols).reset_index(drop=True)
    # valid_to 非空但无法解析的记录暂不使用；valid_from 缺失的同样不可用
    bad = dedup[(dedup["valid_to_state"] != "missing") & dedup["valid_to"].isna()]
    usable = dedup[~((dedup["valid_to_state"] != "missing") & dedup["valid_to"].isna())]
    usable = usable[usable["valid_from"].notna()].reset_index(drop=True)
    diag = {"可见行数": len(cw_vis), "去重后": len(dedup),
            "valid_to无法解析暂不使用": len(bad), "可用于匹配": len(usable)}
    return dedup, usable, diag


def match_firm(df, usable):
    idx = defaultdict(list)
    for _, r in usable.iterrows():
        idx[r["source_code"]].append((r["valid_from"], r["valid_to"], r["firm_id"]))
    firms, status = [], []
    for i in df.index:
        sc = df.at[i, "source_code"]
        d = df.at[i, "code_reference_date"]
        if isna(sc) or isna(d):
            firms.append(None)
            status.append("零匹配")
            continue
        cands = [f for (vf, vt, f) in idx.get(sc, [])
                 if vf <= d and (isna(vt) or d < vt)]
        if len(cands) == 1:
            firms.append(cands[0])
            status.append("唯一匹配")
        elif len(cands) == 0:
            firms.append(None)
            status.append("零匹配")
        else:
            firms.append(None)
            status.append("多匹配")
    out = df.copy()
    out["firm_id"] = firms
    out["firm_match"] = status
    return out


def match_summary(df):
    s = df["firm_match"].value_counts()
    return {"唯一匹配": int(s.get("唯一匹配", 0)), "零匹配": int(s.get("零匹配", 0)),
            "多匹配": int(s.get("多匹配", 0))}


# ------------------------------------------------------------ 副本比较
def amt_equal(a, b, sa, sb):
    an, bn = isna(a), isna(b)
    if not an and not bn:
        return abs(Decimal(str(a)) - Decimal(str(b))) <= TOL
    if an and bn:
        return sa == sb          # 两个空值来源不同，不算一致副本
    return False


def fin_rows_equal(r1, r2):
    for c in FIN_KEYCOLS:
        a, b = r1[c], r2[c]
        if isna(a) and isna(b):
            continue
        if a != b:
            return False
    for c in AMT:
        if not amt_equal(r1[c], r2[c], r1[f"__st_{c}__"], r2[f"__st_{c}__"]):
            return False
    if not amt_equal(r1["employees"], r2["employees"], r1["__st_employees__"], r2["__st_employees__"]):
        return False
    return True


def dedup_financial(fin):
    """核查 report_id 同号副本。返回 (去重候选表, 冲突编号集合, 诊断)。"""
    no_id = int(fin["report_id"].isna().sum())
    no_id_rows = fin[fin["report_id"].isna()]
    work = fin[fin["report_id"].notna()]

    keep_idx, conflict_ids = [], set()
    equiv_groups = 0
    for rid, g in work.groupby("report_id", sort=False):
        if len(g) == 1:
            keep_idx.append(g.index[0])
            continue
        rows = g.to_dict("records")
        if all(fin_rows_equal(rows[0], r) for r in rows[1:]):
            equiv_groups += 1
            keep_idx.append(g.index[0])
        else:
            conflict_ids.add(rid)

    cand = fin.loc[sorted(keep_idx)].reset_index(drop=True)
    diag = {"缺report_id行数": no_id, "同号组数": equiv_groups + len(conflict_ids),
            "等价副本组": equiv_groups, "同号冲突编号数": len(conflict_ids),
            "去重后候选报告数": len(cand)}
    return cand, conflict_ids, no_id_rows, diag


# ------------------------------------------------------------ 版本选择
def select_versions(cand, conflict_ids, no_id_rows, cutoff):
    """按企业与年度选定唯一最终版本。返回 (入选表, 诊断)。"""
    diag = {"暂缓企业年度": 0}
    reasons = defaultdict(int)
    deferred = set()          # (firm_id, report_year)
    notes = []                # 单独注明选用的情况

    # 缺号与同号冲突涉及的可识别企业年度 → 暂缓
    for _, r in no_id_rows.iterrows():
        if not isna(r["firm_id"]) and not isna(r["report_year"]):
            deferred.add((r["firm_id"], int(r["report_year"])))
            reasons["缺号涉及企业年度"] += 1
    for rid in conflict_ids:
        sub = cand[cand["report_id"] == rid]
        for _, r in sub.iterrows():
            if not isna(r["firm_id"]) and not isna(r["report_year"]):
                deferred.add((r["firm_id"], int(r["report_year"])))
                reasons["同号冲突涉及企业年度"] += 1

    # 以企业年度分组，仅处理已唯一匹配企业编号的候选
    eligible = cand[cand["firm_id"].notna() & cand["report_year"].notna()].copy()
    selected = []
    for (fid, yr), g in eligible.groupby(["firm_id", "report_year"], sort=False):
        key = (fid, int(yr))
        if key in deferred:
            continue
        rows = g.to_dict("records")
        if len(rows) == 1:
            chosen = rows[0]
            chain_ok = True
        else:
            ids = {r["report_id"] for r in rows}
            sup = {r["report_id"]: r["supersedes_report_id"] for r in rows}
            # 自我引用
            if any(k == v for k, v in sup.items() if not isna(v)):
                deferred.add(key); reasons["自我引用"] += 1; continue
            # 循环引用
            cyc = False
            for k in ids:
                seen, cur = {k}, k
                while not isna(sup.get(cur)) and sup.get(cur) in ids:
                    cur = sup[cur]
                    if cur in seen:
                        cyc = True
                        break
                    seen.add(cur)
                if cyc:
                    break
            if cyc:
                deferred.add(key); reasons["循环引用"] += 1; continue
            # 被替代的前档集合
            replaced = {v for v in sup.values() if not isna(v) and v in ids}
            terminals = [r for r in rows if r["report_id"] not in replaced]
            if len(terminals) != 1:
                deferred.add(key)
                reasons["并列版本或无法连成单一替代链"] += 1
                continue
            chosen = terminals[0]
            # 链上所有节点都必须在候选集合内且唯一
            chain_ok = True

        # 修订稿引用的前档核验
        prior = chosen["supersedes_report_id"]
        if not isna(prior):
            prior_rows = cand[cand["report_id"] == prior]
            if prior in conflict_ids:
                deferred.add(key); reasons["前档存在同号冲突"] += 1; continue
            if len(prior_rows) == 0:
                if len(rows) == 1:
                    notes.append({"firm_id": fid, "report_year": int(yr),
                                  "report_id": chosen["report_id"],
                                  "说明": "前档当时不可见或无法确认，该企业年度仅一份有效候选，选用并注明"})
                else:
                    deferred.add(key); reasons["前档不可见且存在多份候选"] += 1; continue
            else:
                pr = prior_rows.iloc[0]
                # 前档是被本修订稿替代的旧版本，二者属于同一报告年度；
                # 若前档明确属于另一年度，即为冲突，须暂缓该企业年度。
                same_year = (not isna(pr["report_year"])) and int(pr["report_year"]) == int(yr)
                same_firm = (not isna(pr["firm_id"])) and pr["firm_id"] == fid
                if not isna(pr["report_year"]) and not same_year:
                    deferred.add(key); reasons["前档属于另一年度"] += 1; continue
                if not isna(pr["firm_id"]) and not same_firm:
                    deferred.add(key); reasons["前档属于另一企业"] += 1; continue
                if isna(pr["firm_id"]) or isna(pr["report_year"]):
                    if len(rows) == 1:
                        notes.append({"firm_id": fid, "report_year": int(yr),
                                      "report_id": chosen["report_id"],
                                      "说明": "前档身份无法确认，该企业年度仅一份有效候选，选用并注明"})
                    else:
                        deferred.add(key); reasons["前档身份无法确认且存在多份候选"] += 1; continue
        selected.append(chosen)

    diag["暂缓企业年度"] = len(deferred)
    diag["暂缓原因"] = dict(reasons)
    diag["单独注明选用"] = notes
    sel = pd.DataFrame(selected).reset_index(drop=True) if selected else cand.iloc[0:0].copy()
    return sel, diag


# ------------------------------------------------------------ 补充表去重与修订
def resolve_records(df, id_col, sup_col, biz_cols, has_supersedes=True):
    """核查副本并识别已被明确修订替代的旧记录。返回 (有效记录, 诊断)。

    has_supersedes=False 时只核查副本，不做替代剔除（例如财务指标表，
    其 roe_prior_report_id 是「计算 ROE 所引用的上年报告」而非替代关系）。
    """
    no_id = int(df[id_col].isna().sum())
    work = df[df[id_col].notna()]
    keep, conflict = [], set()
    for rid, g in work.groupby(id_col, sort=False):
        if len(g) == 1:
            keep.append(g.index[0])
            continue
        rows = g.to_dict("records")
        same = True
        for r in rows[1:]:
            for c in biz_cols:
                a, b = rows[0][c], r[c]
                if isna(a) and isna(b):
                    continue
                if a != b:
                    same = False
                    break
            if not same:
                break
        if same:
            keep.append(g.index[0])
        else:
            conflict.add(rid)
    dedup = df.loc[sorted(keep)].reset_index(drop=True)

    if has_supersedes:
        replaced = set(dedup[dedup[sup_col].notna()][sup_col].tolist())
        valid = dedup[~dedup[id_col].isin(replaced)].reset_index(drop=True)
    else:
        valid = dedup
    diag = {"可见行数": len(df), "缺编号": no_id, "同号冲突编号数": len(conflict),
            "去重后": len(dedup), "被替代旧记录": len(dedup) - len(valid), "有效记录": len(valid)}
    return valid, diag


# ------------------------------------------------------------ 连接补充信息
def connect_registry(sel, reg_valid):
    by_firm = defaultdict(list)
    for _, r in reg_valid.iterrows():
        by_firm[r["firm_id"]].append(r)
    names, est, ext, status = [], [], [], []
    for i in sel.index:
        fid = sel.at[i, "firm_id"]
        rs = by_firm.get(fid, [])
        if len(rs) == 1:
            r = rs[0]
            names.append(r["firm_name"]); est.append(r["established_date"]); ext.append(r["exit_date"])
            status.append("已匹配")
        elif len(rs) == 0:
            names.append(None); est.append(None); ext.append(None)
            status.append("未匹配")
        else:
            names.append(None); est.append(None); ext.append(None)
            status.append("无法唯一匹配")
    out = sel.copy()
    out["firm_name"] = names
    out["established_date"] = est
    out["exit_date"] = ext
    out["reg_status"] = status
    return out


def connect_profile(sel, pro_valid):
    by_firm = defaultdict(list)
    for _, r in pro_valid.iterrows():
        by_firm[r["firm_id"]].append(r)
    ind, dis, typ, status = [], [], [], []
    for i in sel.index:
        fid = sel.at[i, "firm_id"]
        yr = int(sel.at[i, "report_year"])
        ye = pd.Timestamp(year=yr, month=12, day=31)
        hits = []
        for r in by_firm.get(fid, []):
            vf, vt = r["valid_from"], r["valid_to"]
            if isna(vf) or vf > ye:
                continue
            if r["valid_to_state"] != "missing" and isna(vt):
                continue      # 非空但无法解析
            if not isna(vt) and ye >= vt:
                continue
            hits.append(r)
        if len(hits) == 1:
            r = hits[0]
            ind.append(r["industry"]); dis.append(r["district"]); typ.append(r["enterprise_type"])
            status.append("已匹配")
        elif len(hits) == 0:
            ind.append(None); dis.append(None); typ.append(None)
            status.append("未匹配")
        else:
            ind.append(None); dis.append(None); typ.append(None)
            status.append("无法唯一匹配")
    out = sel.copy()
    out["industry"] = ind
    out["district"] = dis
    out["enterprise_type"] = typ
    out["profile_status"] = status
    return out


def connect_key(sel, key_valid):
    by = defaultdict(list)
    for _, r in key_valid.iterrows():
        by[(r["firm_id"], r["list_year"])].append(r)
    iskey, rating, status = [], [], []
    for i in sel.index:
        fid = sel.at[i, "firm_id"]
        yr = int(sel.at[i, "report_year"])
        rs = by.get((fid, yr), [])
        if len(rs) == 1:
            iskey.append(rs[0]["is_key"]); rating.append(rs[0]["rating"]); status.append("已匹配")
        elif len(rs) == 0:
            iskey.append("未知"); rating.append(None); status.append("未匹配")
        else:
            iskey.append("未知"); rating.append(None); status.append("无法唯一匹配")
    out = sel.copy()
    out["is_key"] = iskey
    out["rating"] = rating
    out["key_status"] = status
    return out


def connect_indicators(sel, ind_valid):
    by = defaultdict(list)
    for _, r in ind_valid.iterrows():
        by[r["report_id"]].append(r)
    cols = ["asset_liability_ratio", "roe", "current_ratio", "quick_ratio"]
    vals = {c: [] for c in cols}
    prior, status, ind_pub = [], [], []
    for i in sel.index:
        rid = sel.at[i, "report_id"]
        rs = by.get(rid, [])
        if len(rs) == 1:
            r = rs[0]
            for c in cols:
                vals[c].append(r[c])
            prior.append(r["roe_prior_report_id"])
            ind_pub.append(r["published_date"])
            status.append("已匹配")
        elif len(rs) == 0:
            for c in cols:
                vals[c].append(None)
            prior.append(None); ind_pub.append(None); status.append("未匹配")
        else:
            for c in cols:
                vals[c].append(None)
            prior.append(None); ind_pub.append(None); status.append("无法唯一匹配")
    out = sel.copy()
    for c in cols:
        out[c] = vals[c]
    out["roe_prior_report_id"] = prior
    out["indicator_published_date"] = ind_pub
    out["ind_status"] = status
    return out
