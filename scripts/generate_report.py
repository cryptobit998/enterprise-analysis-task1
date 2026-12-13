"""生成第 8 小题要求的独立中文 HTML 分析报告。"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd

import pipeline as P

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
REPORT = ROOT / "report.html"


def fmt(v, nd=4):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return "—"
    if isinstance(v, float):
        return f"{v:,.{nd}f}"
    return str(v)


def table(df, cols=None, nd=4):
    if cols:
        df = df[cols]
    th = "".join(f"<th>{c}</th>" for c in df.columns)
    rows = []
    for _, r in df.iterrows():
        tds = []
        for c in df.columns:
            v = r[c]
            if isinstance(v, float):
                tds.append(f"<td class='num'>{fmt(v, nd)}</td>")
            else:
                tds.append(f"<td>{v}</td>")
        rows.append("<tr>" + "".join(tds) + "</tr>")
    return f"<table><thead><tr>{th}</tr></thead><tbody>{''.join(rows)}</tbody></table>"


def main():
    r = P.run()
    dist = r["dist"]
    im = r["industry_margin"]
    adj = r["adjacent"]
    cov = r["coverage"]
    samp = r["sample_two"]
    qualified = r["qualified"]

    d6 = dist[dist["报告年度"] == "六年合并"]
    rev = d6[d6["指标"] == "营业收入"].iloc[0]
    pm = d6[d6["指标"] == "利润率"].iloc[0]

    t2 = im[im["报告年度"] == 2024][["报告年度", "行业", "有效企业数",
                                    "算术平均利润率", "汇总比率利润率"]].copy()
    t2["差异（算术−汇总）"] = t2["算术平均利润率"] - t2["汇总比率利润率"]

    t3 = adj[adj["上年"] == 2020][["上年", "本年", "全样本上年企业数", "全样本本年企业数",
                                   "全样本上年均值", "全样本本年均值", "全样本差额",
                                   "平衡样本企业数", "平衡样本上年均值", "平衡样本本年均值",
                                   "平衡样本差额"]].copy()

    e22 = r["panels"][2022]["panel"]
    brow = qualified[(qualified["firm_id"] == "E000004") & (qualified["report_year"] == 2022)]
    erow = e22[(e22["firm_id"] == "E000004") & (e22["report_year"] == 2022)]
    b = brow.iloc[0] if len(brow) else None

    man = im[(im["报告年度"] == 2024) & (im["行业"] == "制造业")].iloc[0]

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>企业经营分析报告 · 2019—2024</title>
<style>
  :root {{
    --ink: #1c1f24; --muted: #6b7280; --line: #e5e7eb;
    --bg: #ffffff; --soft: #f7f8fa; --accent: #2f5d8c;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 48px 24px 80px;
    font-family: "Microsoft YaHei", "PingFang SC", "Hiragino Sans GB", sans-serif;
    color: var(--ink); background: var(--bg); line-height: 1.75; font-size: 15px;
  }}
  .wrap {{ max-width: 900px; margin: 0 auto; }}
  h1 {{ font-size: 26px; font-weight: 600; margin: 0 0 8px; letter-spacing: .5px; }}
  .sub {{ color: var(--muted); font-size: 14px; margin-bottom: 32px; }}
  h2 {{ font-size: 19px; font-weight: 600; margin: 44px 0 12px; padding-bottom: 8px;
        border-bottom: 2px solid var(--accent); }}
  h3 {{ font-size: 16px; font-weight: 600; margin: 26px 0 8px; }}
  p {{ margin: 10px 0; }}
  table {{ width: 100%; border-collapse: collapse; margin: 16px 0 8px; font-size: 13.5px; }}
  th, td {{ border: 1px solid var(--line); padding: 8px 10px; text-align: left; }}
  th {{ background: var(--soft); font-weight: 600; }}
  td.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
  .note {{ color: var(--muted); font-size: 13px; margin: 6px 0 0; }}
  .kpi {{ display: flex; gap: 12px; flex-wrap: wrap; margin: 18px 0; }}
  .kpi div {{ flex: 1 1 180px; border: 1px solid var(--line); border-radius: 8px;
              padding: 14px 16px; background: var(--soft); }}
  .kpi b {{ display: block; font-size: 22px; font-weight: 600; color: var(--accent); }}
  .kpi span {{ font-size: 13px; color: var(--muted); }}
  figure {{ margin: 20px 0; }}
  figure img {{ width: 100%; border: 1px solid var(--line); border-radius: 6px; }}
  figcaption {{ color: var(--muted); font-size: 13px; margin-top: 6px; }}
  .callout {{ border-left: 3px solid var(--accent); background: var(--soft);
              padding: 12px 16px; margin: 16px 0; border-radius: 0 6px 6px 0; }}
  footer {{ margin-top: 56px; padding-top: 16px; border-top: 1px solid var(--line);
            color: var(--muted); font-size: 13px; }}
</style>
</head>
<body>
<div class="wrap">

<h1>企业经营分析报告</h1>
<div class="sub">2019—2024 年企业合成教学数据 · 基准资料截止日 2026-01-01（不含当天）</div>

<div class="kpi">
  <div><b>{qualified['firm_id'].nunique():,}</b><span>合格企业数</span></div>
  <div><b>{len(qualified):,}</b><span>企业年度记录数</span></div>
  <div><b>{int(rev['有效记录数']):,}</b><span>营业收入有效记录</span></div>
  <div><b>{int(pm['有效记录数']):,}</b><span>利润率有效记录</span></div>
</div>

<h2>一、经营表现</h2>

<p>六年合并样本中，营业收入的均值（{fmt(rev['均值'], 2)} 万元）接近中位数（{fmt(rev['中位数'], 2)} 万元）的两倍，
标准差高达 {fmt(rev['样本标准差'], 2)} 万元，最大值 {fmt(rev['最大值'], 2)} 万元而最小值为 {fmt(rev['最小值'], 2)} 万元。
这说明营业收入分布<strong>强烈右偏</strong>：少数极高收入企业把均值大幅拉高，中位数更能代表典型企业。
四分位区间为 {fmt(rev['第一四分位数'], 2)} 至 {fmt(rev['第三四分位数'], 2)} 万元，区间之外存在大量离群点。</p>

<p>利润率的均值（{fmt(pm['均值'])}）与中位数（{fmt(pm['中位数'])}）接近，标准差 {fmt(pm['样本标准差'])}，
分布相对对称但两尾均有极端值（最小 {fmt(pm['最小值'])}、最大 {fmt(pm['最大值'])}）。
第一四分位数为 {fmt(pm['第一四分位数'])}，意味着约四分之一的企业年度处于亏损状态。</p>

<figure>
  <img src="outputs/dist_revenue.png" alt="营业收入直方图与箱形图">
  <figcaption>图 1　营业收入分布（六年合并，单位：万元）</figcaption>
</figure>

<figure>
  <img src="outputs/dist_margin.png" alt="利润率直方图与箱形图">
  <figcaption>图 2　利润率分布（六年合并，单位：小数）</figcaption>
</figure>

<h2>二、指标算法</h2>

<p>同一批企业、同一个行业，用两种算法会得到不同的行业利润率。下表为 2024 年四个行业的对比
（每组仅使用利润率有效的同一批企业）：</p>

{table(t2)}

<p class="note">单位：小数（利润率）；有效企业数单位：家。</p>

<p>以<strong>制造业</strong>为例：算术平均利润率 {fmt(man['算术平均利润率'])}，汇总比率利润率仅 {fmt(man['汇总比率利润率'])}，
相差约 {abs(man['算术平均利润率'] - man['汇总比率利润率']) / man['汇总比率利润率'] * 100:.0f}%。
原因是汇总比率按营业收入加权，高收入企业主导结果，而样本中营业收入最高的企业利润率很低
（<code>REP-E000002-2022-1</code> 营业收入 595,413 万元、利润率仅 0.0012），把汇总比率拉了下来。</p>

<div class="callout">
两种算法回答的不是同一个问题：<strong>算术平均</strong>给每家企业相同权重，反映「典型企业」的盈利水平；
<strong>汇总比率</strong>按规模加权，反映「整个行业」的盈利水平。报告行业利润率时必须说明用的是哪一种。
</div>

<h2>三、样本范围</h2>

<p>比较相邻年份的平均营业收入变化时，样本范围的选择可以直接改变结论方向。以 2020→2021 年为例：</p>

{table(t3, nd=2)}

<p class="note">单位：万元；企业数单位：家。全样本为当年营业收入非缺失的全部企业，平衡样本为相邻两年均有值的共同企业。</p>

<p>全样本口径下平均营业收入<strong>下降</strong> {abs(t3.iloc[0]['全样本差额']):,.2f} 万元，
平衡样本口径下却<strong>上升</strong> {t3.iloc[0]['平衡样本差额']:,.2f} 万元——<strong>方向完全相反</strong>。
原因是全样本两年的企业集合不同：2021 年新进入样本的企业收入较低，拉低了全样本均值；
平衡样本只比较两年都在样本中的同一批企业（{int(t3.iloc[0]['平衡样本企业数'])} 家），才是真正可比的口径。</p>

<figure>
  <img src="outputs/adjacent_revenue.png" alt="相邻年份平均营业收入变化折线图">
  <figcaption>图 3　相邻年份平均营业收入变化：全样本与平衡样本（单位：万元）</figcaption>
</figure>

<h2>四、披露时点与研究局限</h2>

<h3>一条可追溯的记录：E000004 的 2022 年</h3>

<table>
<thead><tr><th>时点</th><th>资料截止日</th><th>能否看到该企业年度</th><th>当时的记录</th></tr></thead>
<tbody>
<tr><td>早期</td><td>2023-07-01</td><td>否</td><td>合格企业年度表中无该企业年度（记录数 {len(erow)}）</td></tr>
<tr><td>基准</td><td>2026-01-01</td><td>是</td><td><code>{b['report_id'] if b is not None else '—'}</code>，公布日 {str(b['published_date'].date()) if b is not None else '—'}（记录数 {len(brow)}）</td></tr>
</tbody>
</table>

<p>原因很具体：这份财报的公布日期<strong>恰好是 2023-07-01</strong>，而资料截止日一律<strong>不含当天</strong>。
站在早期截止日，这条记录尚未可见；补充后续公开资料后，它才进入基准面板。</p>

<h3>补充资料后才出现的三类变化</h3>

<table>
<thead><tr><th>变化类型</th><th>2022 年数量</th><th>说明</th></tr></thead>
<tbody>
<tr><td>财报被修订版替代</td><td>52 个企业年度</td><td>全部存在明确 <code>supersedes_report_id</code> 替代关系，修订版公布于 2024-02-01</td></tr>
<tr><td>原表指标晚公布</td><td>24 个企业年度</td><td><code>report_id</code> 相同，但指标记录公布日为 2023-07-24，晚于早期截止日</td></tr>
<tr><td>行业从未知变为已知</td><td>31 个企业年度</td><td>早期缺少可用的属性记录，不代表企业当时没有行业</td></tr>
</tbody>
</table>

<p>相应地，2022 年共同企业中利润率有 48 个、资产负债率有 51 个、人均营业收入有 49 个、
营业收入同比增长率有 45 个企业年度的数值在两个时点之间发生变化。
早期截止日看到的是<strong>旧版数字</strong>，这不是错误，而是资料披露时点造成的。</p>

<h3>现有资料能支持什么、不能支持什么</h3>

<div class="callout">
<p style="margin-top:0"><strong>能支持：</strong>在指定资料截止日、可见记录范围内的经营表现描述。
例如「845 家企业 2022 年的营业收入与利润率分布」，以及基于该时点可见记录的行业比较。</p>
<p style="margin-bottom:0"><strong>不能支持：</strong>「企业真实经营状况」本身。
早期面板缺少 1 家企业、52 份修订版财报和 24 条原表指标，任何基于早期面板的结论都应标注截止日。</p>
</div>

<p>要进一步判断，还需要补充三类证据：其一，修订的原因说明——哪一份更接近真实经营状况；
其二，未覆盖企业的抽样信息——缺记录是否与企业特征相关；其三，资料截止日之后的持续追踪。</p>

<h2>附：数据与方法</h2>

<p>数据来源为课程提供的七份 2019—2024 年合成教学数据表（仅用于本地运行，不随提交材料分发）。
处理流程为：逐表清洗（读入诊断 → 整理文本 → 转换类型 → 检查重复与键）→ 按资料截止日筛选可见记录
→ 匹配统一企业编号 → 核查同号副本并选定财报版本 → 连接登记、属性、名录与原表指标
→ 计算经营指标并与原表核对 → 剔除超限记录后形成合格企业年度表。</p>

<p>金额统一换算为万元并保留原有精度；比率核对容差为 1e-8；
会计恒等式差额绝对值超过 0.03 万元的财报予以剔除。统计口径：标准差分母为 n−1，
四分位数采用线性插值。全部数值可追溯至 Notebook 中对应单元的实际运行输出。</p>

<p class="note">本报告的图表资源位于 <code>outputs/</code>，通过相对路径引用。</p>

<footer>
  本报告依据第一题实际运行结果制作，全部数值来自 Notebook 的真实输出。<br>
  基准面板：{qualified['firm_id'].nunique()} 家企业、{len(qualified)} 条企业年度记录。
</footer>

</div>
</body>
</html>
"""
    REPORT.write_text(html, encoding="utf-8")
    print("报告已生成:", REPORT, REPORT.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
