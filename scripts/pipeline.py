"""主流程：从原表到全部产物，按顺序执行并保存 outputs/。"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd

import analysis as A
import build as B
import comparison as C
import metrics as M
from lib import read_csv_raw, read_excel_raw

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"


def run():
    OUT.mkdir(exist_ok=True)
    res = {}

    T = B.load_cleaned()
    res["clean_diag"] = T["diag"]

    # 第 3 小题
    sel, hist, diag3, extra = B.build(C.BASE, T)
    res["diag3"] = diag3
    res["extra"] = extra

    # 第 4 小题
    df, s_ind = M.compute_indicators(sel)
    df, s_debt = M.check_debt_ratio(df)
    df = M.roe_prior_from_indicator(df, hist)
    df = M.roe_from_panel(df)
    df, s_roe = M.check_roe(df)
    qualified, s_fin = M.finalize(df)
    res["ind_valid"] = s_ind
    res["debt_check"] = s_debt
    res["roe_check"] = s_roe
    res["finalize"] = s_fin
    res["full"] = df
    res["qualified"] = qualified

    # 两个重算值的差额
    both = df[df["roe_calc1"].notna() & df["roe_calc2"].notna()].copy()
    both["roe_diff"] = [M.D(a) - M.D(b) for a, b in zip(both["roe_calc2"], both["roe_calc1"])]
    res["roe_both"] = both

    # 第 5 小题
    fm = extra["fin_matched"]
    fm = fm[fm["firm_match"] == "唯一匹配"]
    cov, _ = A.coverage(qualified, fm, extra["reg_valid"])
    res["coverage"] = cov
    res["missing"] = A.missing_stats(qualified)
    res["dist"] = A.distribution_table(qualified)
    res["figs"] = A.plot_distribution(qualified, OUT)

    raw1 = read_csv_raw(B.C.DATA / "financial_batch_1.csv", "gb18030", ";")
    raw2 = read_excel_raw(B.C.DATA / "financial_batch_2.xlsx")
    res["sample_two"] = A.sample_two_reports(qualified, [raw1, raw2])

    # 第 6 小题
    res["industry_margin"] = A.industry_margin(qualified)
    res["adjacent"] = A.adjacent_revenue(qualified)
    res["adj_fig"] = A.plot_adjacent(res["adjacent"], OUT)
    res["key_vs"] = A.key_vs_nonkey(qualified)

    # 第 7 小题
    res["panels"] = {}
    for year, cut in C.TARGET.items():
        q, d, _ = C.full_pipeline(cut, T)
        res["panels"][year] = {"panel": q, "diag": d, "cutoff": cut}
    res["base_panel"] = qualified

    # 保存 outputs
    qualified.to_csv(OUT / "qualified_firm_year.csv", index=False, encoding="utf-8-sig")
    res["dist"].to_csv(OUT / "summary_distribution.csv", index=False, encoding="utf-8-sig")
    res["missing"].to_csv(OUT / "summary_missing.csv", index=False, encoding="utf-8-sig")
    res["coverage"].to_csv(OUT / "summary_coverage.csv", index=False, encoding="utf-8-sig")
    res["industry_margin"].to_csv(OUT / "summary_industry_margin.csv", index=False, encoding="utf-8-sig")
    res["adjacent"].to_csv(OUT / "summary_adjacent_revenue.csv", index=False, encoding="utf-8-sig")
    res["key_vs"].to_csv(OUT / "summary_key_vs_nonkey.csv", index=False, encoding="utf-8-sig")

    # 指定案例表
    case = both[both["report_id"] == "REP-E000953-2024-1"]
    res["roe_case"] = case
    if len(case):
        fid = case.iloc[0]["firm_id"]
        yr = int(case.iloc[0]["report_year"])
        rows = []
        r = case.iloc[0]
        p1 = hist[hist["report_id"] == r["roe_prior_used1"]]
        p2 = hist[hist["report_id"] == r["roe_prior_used2"]]
        rows.append({"项目": "本年报告编号", "取值": r["report_id"]})
        rows.append({"项目": "本年净利润（万元）", "取值": str(r["net_profit"])})
        rows.append({"项目": "本年权益（万元）", "取值": str(r["equity"])})
        if len(p1):
            rows.append({"项目": "重算值一使用的上年报告", "取值": r["roe_prior_used1"]})
            rows.append({"项目": "重算值一上年权益（万元）", "取值": str(p1.iloc[0]["equity"])})
        rows.append({"项目": "重算值一", "取值": str(r["roe_calc1"])})
        if len(p2):
            rows.append({"项目": "重算值二使用的上年报告", "取值": r["roe_prior_used2"]})
            rows.append({"项目": "重算值二上年权益（万元）", "取值": str(p2.iloc[0]["equity"])})
        rows.append({"项目": "重算值二", "取值": str(r["roe_calc2"])})
        rows.append({"项目": "差额（重算值二 − 重算值一）", "取值": str(r["roe_diff"])})
        pd.DataFrame(rows).to_csv(OUT / "case_roe_two_versions.csv", index=False, encoding="utf-8-sig")
        res["roe_case_table"] = pd.DataFrame(rows)

    res["sample_two"].to_csv(OUT / "case_sample_two_reports.csv", index=False, encoding="utf-8-sig")

    return res


if __name__ == "__main__":
    r = run()
    print("outputs 已保存:")
    for p in sorted(OUT.glob("*")):
        print("  ", p.name, p.stat().st_size)
