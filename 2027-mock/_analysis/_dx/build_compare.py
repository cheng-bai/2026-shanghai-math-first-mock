#!/usr/bin/env python3
"""2027 届上海各区一模难度横向比较（cx 区块，自动同步全部已发布区卷）

从 2027-mock/*-first.html 自动发现全部已发布区卷：
  1. 优先读取权威 2027-mock/_analysis/<卷>/run2|run/评分明细.json（由 export_report.py 产出）；
  2. 若某卷尚未提交 _analysis/<卷>/评分明细.json，但页面已含 #tx（HCT-rules-v1.1），
     则从页面内嵌的 const Q / 表格分值 / 六维雷达精确解析，缺失维度（如六维峰值）诚实留空、绝不臆造。

用法：
  python3 build_compare.py facts                                 # 打印全部已入库区卷事实表
  python3 build_compare.py build --out /tmp/cx.html              # 只渲染片段
  python3 build_compare.py build --inject 2027-mock/index.html   # 渲染并幂等注入横评板 + 同步难度透视列表
"""
import argparse
import json
import math
import os
import re
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
MOCK_DIR = os.path.join(ROOT, "2027-mock")

DIMS = [("K", "知识识别"), ("R", "条件推理"), ("A", "运算负荷"),
        ("V", "表征转换"), ("P", "参数边界"), ("I", "知识交汇")]
BANDS = ["基础", "中档", "难题"]

BEGIN = "<!--cx:begin-->"
END = "<!--cx:end-->"

CN_NUM = {
    1: "一", 2: "二", 3: "三", 4: "四", 5: "五", 6: "六", 7: "七", 8: "八",
    9: "九", 10: "十", 11: "十一", 12: "十二", 13: "十三", 14: "十四", 15: "十五", 16: "十六",
}


def cn_count(n):
    return CN_NUM.get(n, str(n))


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def fmt1(v):
    return f"{v:.1f}"


def discover_papers():
    """按 2027-mock/index.html 试卷列表顺序自动发现所有 *-first.html 区卷。"""
    index_path = os.path.join(MOCK_DIR, "index.html")
    index_html = open(index_path, encoding="utf-8").read()
    # Extract (slug, display_name) from the first-mock paper directory list
    found = []
    seen = set()
    for m in re.finditer(r'<li><a href="([a-z0-9_-]+)-first\.html"><span><strong>([^<]+)</strong>', index_html):
        slug, name = m.group(1), m.group(2).strip()
        if slug not in seen and os.path.isfile(os.path.join(MOCK_DIR, f"{slug}-first.html")):
            seen.add(slug)
            found.append((slug, name))
    # Also pick up any *-first.html on disk not yet listed
    for fname in sorted(os.listdir(MOCK_DIR)):
        if fname.endswith("-first.html"):
            slug = fname[:-len("-first.html")]
            if slug not in seen:
                html = open(os.path.join(MOCK_DIR, fname), encoding="utf-8").read()
                m_t = re.search(r'<title>[^·]*?([\u4e00-\u9fff]+区|浦东新区)', html)
                name = m_t.group(1) if m_t else slug
                seen.add(slug)
                found.append((slug, name))
    return found


def find_detail_json(slug):
    candidates = [
        f"2027-mock/_analysis/{slug}/run2/评分明细.json",
        f"2027-mock/_analysis/{slug}/run/评分明细.json",
        f"2027-mock/_analysis/{slug}/评分明细.json",
    ]
    for rel in candidates:
        if os.path.isfile(os.path.join(ROOT, rel)):
            return rel
    return None


def facts_from_json(key, name, rel):
    d = json.load(open(os.path.join(ROOT, rel), encoding="utf-8"))
    qs = d["questions"]
    cp = [q["computed"] for q in qs]
    st = d["statistics"]
    scores = [c["score"] for c in cp]
    scored = all(s is not None for s in scores)
    band_n = {b: sum(1 for c in cp if c["band"] == b) for b in BANDS}
    band_s = {b: (sum(c["score"] for c in cp if c["band"] == b) if scored else None)
              for b in BANDS}
    band_ids = {b: [c["id"] for c in cp if c["band"] == b] for b in BANDS}
    steps = sum(len(q["evidence"]["steps"]) for q in qs)
    peaks = dict(st["peak_profile"])
    top = max(cp, key=lambda c: c["D"])
    return {
        "key": key, "name": name, "source_kind": "json",
        "n": len(cp), "steps": steps, "total_points": st.get("known_points"),
        "mean": sum(c["D"] for c in cp) / len(cp),
        "median": statistics.median([c["D"] for c in cp]),
        "sd": statistics.pstdev([c["D"] for c in cp]),
        "weighted": st.get("whole_paper_weighted_mean") if scored else None,
        "scored": scored,
        "band_n": band_n, "band_s": band_s, "band_ids": band_ids,
        "peaks": peaks, "tops": max(peaks, key=peaks.get),
        "max": top, "hmax": max(c["H"] for c in cp),
        "b3": [c["id"] for c in cp if c["B"] == 3],
    }


def facts_from_html_tx(key, name):
    """回退：从页面内嵌 #tx（HCT-rules-v1.1）精确解析事实数据，不臆造缺失字段。"""
    page = os.path.join(MOCK_DIR, f"{key}-first.html")
    html = open(page, encoding="utf-8").read()
    idx = html.find('id="tx"')
    if idx < 0:
        raise ValueError(f"{key}-first.html 既无 _analysis 评分明细 JSON，也无 #tx 区块")
    dx = html[idx:]
    m_q = re.search(r'const Q=(\[.*?\]);', dx, re.S)
    if not m_q:
        raise ValueError(f"{key}-first.html #tx 中找不到 const Q 数据")
    qs = json.loads(m_q.group(1))
    if "score" not in qs[0]:
        row_scores = [int(m.group(1)) for m in re.finditer(r'<tr class="row"[^>]*>.*?<td class="num">(\d+)</td>', dx, re.S)]
        if len(row_scores) == len(qs):
            for q, sc in zip(qs, row_scores):
                q["score"] = sc
    scores = [q.get("score") for q in qs]
    scored = all(s is not None for s in scores)
    total_points = sum(scores) if scored else None
    mean = sum(q["D"] for q in qs) / len(qs)
    weighted = (sum(q["D"] * q["score"] for q in qs) / total_points) if (scored and total_points) else None
    band_n = {b: sum(1 for q in qs if q["band"] == b) for b in BANDS}
    band_s = {b: (sum(q["score"] for q in qs if q["band"] == b) if scored else None) for b in BANDS}
    band_ids = {b: [q["id"] for q in qs if q["band"] == b] for b in BANDS}
    steps = sum(len(q.get("steps", [])) for q in qs) if "steps" in qs[0] else None

    # Parse 6-dim peak profile if rendered in radar SVG/text (e.g. "R 1.30")
    peaks = {}
    for d, _ in DIMS:
        m_d = re.search(rf'\b{d}\s+([0-9]+\.[0-9]{{2}})\b', dx)
        if m_d:
            val = float(m_d.group(1))
            if 0.0 <= val <= 2.0:
                peaks[d] = val
    if len(peaks) != 6:
        peaks = None

    top = max(qs, key=lambda c: c["D"])
    return {
        "key": key, "name": name, "source_kind": "html",
        "n": len(qs), "steps": steps, "total_points": total_points,
        "mean": mean,
        "median": statistics.median([q["D"] for q in qs]),
        "sd": statistics.pstdev([q["D"] for q in qs]),
        "weighted": weighted,
        "scored": scored,
        "band_n": band_n, "band_s": band_s, "band_ids": band_ids,
        "peaks": peaks, "tops": (max(peaks, key=peaks.get) if peaks else None),
        "max": top, "hmax": max(q["H"] for q in qs),
        "b3": [q["id"] for q in qs if q["B"] == 3],
    }


STAR_RE = re.compile(r'难度</strong>：([★☆]+)')


def stars_of(key):
    page = os.path.join(MOCK_DIR, f"{key}-first.html")
    html = open(page, encoding="utf-8").read()
    arts = re.findall(r'<article class="question" id="q\d+".*?</article>', html, re.S)
    levels = []
    for a in arts:
        m = STAR_RE.search(a)
        if not m:
            return None
        levels.append(len(m.group(1).replace("☆", "")))
    return [levels.count(k) for k in (1, 2, 3, 4, 5)] if levels else None


def load_all():
    ps = []
    for slug, name in discover_papers():
        rel = find_detail_json(slug)
        item = facts_from_json(slug, name, rel) if rel else facts_from_html_tx(slug, name)
        item["stars"] = stars_of(slug)
        ps.append(item)
    return ps


# ---------------- 渲染 ----------------

CSS = """<style>.cx{--ink:#14120F;--mut:#6E675C;--rule:#D9D2C4;--paper:#FBF9F5;--acc:#9E3B2E}
.cx *{box-sizing:border-box}
.cx{background:var(--paper);border:1px solid var(--rule);color:var(--ink);
 font-family:"Songti SC","Source Han Serif SC","Noto Serif CJK SC",serif;
 font-size:16px;line-height:1.85;text-align:justify;padding:52px 48px 64px;margin-top:28px}
.cx .mast{border-bottom:1px solid var(--ink);padding-bottom:22px;margin-bottom:8px}
.cx .kicker{font-size:12px;letter-spacing:.22em;color:var(--mut);text-transform:uppercase}
.cx h2.t{font-size:33px;line-height:1.26;margin:12px 0 8px;font-weight:600;letter-spacing:.02em}
.cx h2.t em{font-style:normal;color:var(--acc)}
.cx .verdict{font-size:19px;line-height:1.9;margin:16px 0 0;max-width:820px}
.cx .verdict em{font-style:normal;color:var(--acc);font-weight:600}
.cx .howto{border:1px solid var(--rule);background:#F6F1E7;padding:16px 22px 18px;margin-top:26px}
.cx .howto .h{font-size:11.5px;letter-spacing:.2em;color:var(--mut);margin-bottom:8px}
.cx .howto ol{margin:0;padding-left:18px}
.cx .howto li{font-size:13.5px;line-height:1.8;color:var(--ink);margin:2px 0}
.cx .howto b{font-weight:600;border-bottom:1px solid var(--rule)}
.cx .howto li b.acc{color:var(--acc);border-bottom:0}
.cx .lead-in{font-size:13px;color:var(--mut);margin:22px 0 -6px}
.cx .kpi{display:grid;grid-template-columns:repeat(3,1fr);border-top:1px solid var(--rule);border-bottom:1px solid var(--rule);margin-top:30px}
.cx .kpi div{padding:20px 18px 18px;border-left:1px solid var(--rule)}
.cx .kpi div:first-child{border-left:0;padding-left:0}
.cx .kpi b{display:block;font-family:"Iowan Old Style",Georgia,"Times New Roman",serif;font-size:32px;line-height:1.12;letter-spacing:-.01em}
.cx .kpi i{font-style:normal;font-size:12.5px;color:var(--mut);display:block;margin-top:6px}
.cx .kpi b small{font-size:13.5px;color:var(--mut);margin-left:3px}
.cx section{margin-top:52px}
.cx .sh{display:grid;grid-template-columns:auto auto 1fr;align-items:baseline;gap:14px;border-bottom:1px solid var(--rule);padding-bottom:9px;margin-bottom:22px}
.cx .sh h3{font-size:18px;margin:0;letter-spacing:.06em;font-weight:600}
.cx .sh .no{font-family:Georgia,serif;font-size:12px;color:var(--acc);letter-spacing:.1em}
.cx .sh .sub{font-size:12px;color:var(--mut);justify-self:end;text-align:right;letter-spacing:.03em}
.cx .fold{margin-top:52px}
.cx .fold>summary{list-style:none;cursor:pointer;display:grid;grid-template-columns:auto auto 1fr auto;
 gap:14px;align-items:baseline;border-bottom:1px solid var(--rule);padding-bottom:9px}
.cx .fold>summary::-webkit-details-marker{display:none}
.cx .fold>summary h3{font-size:18px;margin:0;letter-spacing:.06em;font-weight:600}
.cx .fold>summary .no{font-family:Georgia,serif;font-size:12px;color:var(--acc);letter-spacing:.1em}
.cx .fold>summary .sub{font-size:12px;color:var(--mut);justify-self:end;letter-spacing:.03em}
.cx .fold>summary .op{font-size:11.5px;color:var(--acc);letter-spacing:.12em;white-space:nowrap}
.cx .fold .op:before{content:"＋ 展开"}
.cx .fold[open] .op:before{content:"－ 收起"}
.cx .fold .body{padding-top:22px}
.cx .cap{font-size:12.5px;color:var(--mut);margin-top:10px;line-height:1.75}
.cx svg{display:block;width:100%;height:auto}
.cx svg .nm{font-size:14.5px;fill:var(--ink)}
.cx svg .nms{font-size:10.5px;fill:#9A9184;letter-spacing:.04em}
.cx svg .tag{font-size:9.8px;fill:#5C5549;letter-spacing:.03em}
.cx svg .pref{font-size:9.5px;fill:#8C8375;letter-spacing:.06em}
.cx svg .srow{font-size:11.5px;fill:#6E675C}
.cx svg .srow .pref{font-size:8px}
.cx .mval .pref{font-size:8.5px;color:#8C8375;letter-spacing:.06em;margin-right:3px}
.cx svg .vh{fill:var(--mut);font-size:11px;letter-spacing:.08em}
.cx svg .ax{font-family:Georgia,serif;font-size:10.5px;fill:#9A9184}
.cx svg .val{font-family:"Iowan Old Style",Georgia,serif;font-size:21px;fill:var(--ink)}
.cx svg .val.hi{fill:var(--acc)}
.cx svg .note{font-size:10.5px;fill:var(--mut);letter-spacing:.02em}
.cx .legend{display:flex;flex-wrap:wrap;gap:16px;align-items:center;font-size:12px;color:var(--mut);margin:-4px 0 18px}
.cx .legend i{display:inline-block;width:22px;height:9px;margin-right:6px;vertical-align:middle}
.cx .brow{display:grid;grid-template-columns:112px 1fr 178px;gap:16px;align-items:center;padding:9px 0;border-bottom:1px solid #EFEAE0}
.cx .brow:last-of-type{border-bottom:0}
.cx .bname b{font-weight:600;font-size:15px;display:block;line-height:1.5}
.cx .bname small{display:block;color:var(--mut);font-size:11px;letter-spacing:.04em}
.cx .tracks{display:grid;grid-template-columns:28px 1fr;gap:4px 8px;align-items:center}
.cx .tl{font-size:10px;color:#9A9184;letter-spacing:.05em;text-align:right}
.cx .track{display:flex;height:15px;background:#F1EDE4}
.cx .track.thin{height:9px;margin-top:5px;background:transparent}
.cx .track.empty{position:relative;height:12px;margin-top:4px;border:1px dashed #CFC7B7;background:transparent}
.cx .track.empty span{font-size:9.5px;color:#8C8375;letter-spacing:.05em;line-height:12px;padding-left:6px}
.cx .lolli-mob{display:none}
.cx .mrow{display:grid;grid-template-columns:110px 1fr 72px;gap:10px;align-items:center;padding:9px 0;border-bottom:1px solid #EFEAE0}
.cx .mrow:last-of-type{border-bottom:0}
.cx .mname b{display:block;font-size:13.5px;font-weight:600;line-height:1.45}
.cx .mname small{display:block;font-size:9px;color:#9A9184;letter-spacing:0;line-height:1.45}
.cx .mtrack{position:relative;height:1px;background:#D9D2C4}
.cx .mtrack i{position:absolute;top:-4px;width:9px;height:9px;border-radius:50%;background:var(--ink);transform:translateX(-4.5px)}
.cx .mtrack i.acc{background:var(--acc)}
.cx .mval{font-family:"Iowan Old Style",Georgia,serif;font-size:16px;text-align:right}
.cx .mval.acc{color:var(--acc)}
.cx .mval small{display:block;white-space:normal;font-family:"Songti SC",serif;font-size:9px;color:#9A9184;letter-spacing:.02em;line-height:1.5}
.cx .mobax{display:grid;grid-template-columns:110px 1fr 72px;gap:10px;align-items:center;font-size:9px;color:#9A9184;padding-bottom:5px}
.cx .mobax .mline{position:relative;height:1px;background:#EFEAE0}
.cx .mobax .mline b{position:absolute;top:-7px;transform:translateX(-50%);font-weight:400;font-size:9px}
.cx .track span{display:block;font-size:10px;color:#4A443A;line-height:15px;padding-left:6px;overflow:hidden;white-space:nowrap}
.cx .track.thin span{line-height:9px;font-size:9px;color:#8C8375}
.cx .bnum{font-size:11px;color:var(--mut);line-height:1.7;letter-spacing:.02em}
.cx .bnum i{font-style:normal;color:var(--ink)}
.cx .bnum em{font-style:normal;color:var(--acc)}
.cx .matrix{display:grid;grid-template-columns:120px repeat(6,1fr) 92px;border-top:1px solid var(--rule)}
.cx .matrix>div{padding:10px 6px;text-align:center;border-bottom:1px solid #EFEAE0}
.cx .matrix>div.h{font-size:11px;color:var(--mut);letter-spacing:.06em;padding:8px 4px;border-bottom:1px solid var(--rule)}
.cx .matrix>div.h span{display:block;font-family:Georgia,serif;font-size:12px;color:var(--ink);letter-spacing:0}
.cx .matrix>div.n{text-align:left;font-size:14px;font-weight:600;padding-left:0}
.cx .matrix>div.v{font-family:"Iowan Old Style",Georgia,serif;font-size:15px;letter-spacing:-.01em}
.cx .matrix>div.v.max{color:var(--acc);font-weight:600}
.cx .matrix>div.v.na{color:#9A9184;font-family:"Songti SC",serif;font-size:12px}
.cx .matrix>div.avg{border-bottom:0;border-top:1px solid var(--rule);color:var(--mut);font-size:12px;text-align:left}
.cx .matrix>div.avg.v{text-align:center;font-size:13px}
.cx .matrix>div.tp{font-size:11px;color:var(--mut);border-bottom:1px solid #EFEAE0}
.cx .reads{margin:0;padding:0;list-style:none}
.cx .reads li{padding:10px 0 10px 18px;border-bottom:1px solid #EFEAE0;position:relative;font-size:14.5px;line-height:1.8}
.cx .reads li:before{content:"";position:absolute;left:0;top:19px;width:6px;height:6px;background:var(--acc)}
.cx .reads li:last-child{border-bottom:0}
.cx .foot{font-size:11.5px;color:var(--mut);line-height:1.8;margin-top:34px;border-top:1px solid var(--rule);padding-top:14px}
@media (max-width:1000px){
 .cx .fold>summary .sub{display:none}
}
@media (max-width:760px){
 .cx{padding:32px 20px 40px;margin-top:20px}
 .cx h2.t{font-size:25px}
 .cx .kpi{grid-template-columns:1fr 1fr}
 .cx .kpi div{border-left:0;padding:14px 0 12px;border-bottom:1px solid var(--rule)}
 .cx .kpi div:nth-child(3){grid-column:1/-1;border-bottom:0}
 .cx .sh{grid-template-columns:auto 1fr;row-gap:2px}
 .cx .sh h3{line-height:1.5}
 .cx .sh .sub{grid-column:1/-1;justify-self:start;text-align:left;white-space:normal}
 .cx .verdict{font-size:15.5px;line-height:1.85}
 .cx .howto{padding:14px 16px 16px}
 .cx .howto li{font-size:12.5px}
 .cx .fold>summary{grid-template-columns:auto 1fr auto;gap:10px}
 .cx .fold>summary .sub{display:none}
 .cx .brow{grid-template-columns:64px 1fr;row-gap:4px}
 .cx .tracks{grid-template-columns:22px 1fr;gap:3px 6px}
 .cx .tl{font-size:9px}
 .cx .brow .bnum{grid-column:2;font-size:10.5px}
 .cx .bname b{font-size:13.5px}
 .cx .lolli-desk{display:none}
 .cx .lolli-mob{display:block}
 .cx .matrix{grid-template-columns:64px repeat(6,1fr) 56px;font-size:12px}
 .cx .matrix>div.n{font-size:12px}
 .cx .matrix>div.v{font-size:12.5px}
 .cx .matrix>div.h span{font-size:10.5px}
 .cx .reads li{font-size:13.5px}
}</style>"""


def shape_tag(p, is_top, is_low):
    h, m, b = p["band_n"]["难题"], p["band_n"]["中档"], p["band_n"]["基础"]
    if is_top:
        return f"难题 {h} 问，尾部最重"
    if h == 0:
        return f"{b} 问基础，零难题"
    if is_low:
        return f"基础 {b} 问，整体最轻"
    return f"难题 {h} 问，中档 {m} / 基础 {b}"


def block():
    ps = load_all()
    N = len(ps)
    cnN = cn_count(N)
    by_mean = sorted(ps, key=lambda p: -p["mean"])
    tot_units = sum(p["n"] for p in ps)
    json_steps = [p["steps"] for p in ps if p["steps"] is not None]
    tot_steps_note = (f"{sum(json_steps)} 步" if len(json_steps) == N
                      else f"其中 {len(json_steps)} 卷合计 {sum(json_steps)} 步")
    tot_hard = sum(p["band_n"]["难题"] for p in ps)
    top = by_mean[0]
    low = by_mean[-1]
    spread = top["mean"] - low["mean"]
    base_max = max(ps, key=lambda p: p["band_n"]["基础"] / p["n"])

    # ---- 01 lollipop ----
    W = 980
    ROW_H = 56
    Y0 = 108
    Y_AXIS = Y0 + (N - 1) * ROW_H + 58
    H = Y_AXIS + 40
    L, R = 150, 756
    DOM0 = float(min(24, math.floor(low["mean"] / 4) * 4))
    DOM1 = float(max(40, math.ceil(top["mean"] / 4) * 4))
    x = lambda v: L + (v - DOM0) / (DOM1 - DOM0) * (R - L)

    svg = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{cnN}卷等权平均难度分点线图，右侧另标加权指数">']
    svg.append('<text x="8" y="66" class="vh">卷别</text>')
    svg.append('<text x="810" y="66" text-anchor="end" class="vh">等权 · 加权（另标）</text>')
    svg.append(f'<line x1="{L}" y1="74" x2="{L}" y2="{Y_AXIS}" stroke="#D9D2C4"/>')
    svg.append(f'<line x1="{L}" y1="{Y_AXIS}" x2="{R}" y2="{Y_AXIS}" stroke="#D9D2C4"/>')
    svg.append(f'<line x1="{x(35):.0f}" y1="78" x2="{x(35):.0f}" y2="{Y_AXIS}" stroke="#C9C2B4" stroke-dasharray="3 5"/>')
    svg.append(f'<text x="{x(35):.0f}" y="72" text-anchor="middle" class="note">中档 35 起</text>')
    for t in range(int(DOM0), int(DOM1) + 1, 4):
        svg.append(f'<text x="{x(t):.0f}" y="{Y_AXIS + 18}" text-anchor="middle" class="ax">{t}</text>')
    for i, p in enumerate(by_mean):
        y = Y0 + i * ROW_H
        hi = " val hi" if p is top else " val"
        tag = shape_tag(p, p is top, p is low)
        svg.append(f'<text x="8" y="{y - 2}" class="nm">{esc(p["name"])}</text>')
        svg.append(f'<text x="8" y="{y + 18}" class="tag">{esc(tag)}</text>')
        svg.append(f'<line x1="{L}" y1="{y + 4}" x2="{x(p["mean"]):.1f}" y2="{y + 4}" stroke="#D9D2C4"/>')
        svg.append(f'<circle cx="{x(p["mean"]):.1f}" cy="{y + 4}" r="5" fill="{"#9E3B2E" if p is top else "#14120F"}"/>')
        svg.append(f'<text x="810" y="{y + 10}" text-anchor="end"><tspan class="pref">等权&#8201;</tspan>'
                   f'<tspan class="{hi}">{fmt1(p["mean"])}</tspan></text>')
        if p["weighted"] is not None:
            svg.append(f'<text x="810" y="{y + 24}" text-anchor="end" class="srow">'
                       f'<tspan class="pref">加权&#8201;</tspan>{fmt1(p["weighted"])}</text>')
        else:
            svg.append(f'<text x="810" y="{y + 24}" text-anchor="end" class="srow">原卷未标分值，无加权值</text>')
    svg.append('</svg>')

    def pct(v):
        return (v - DOM0) / (DOM1 - DOM0) * 100

    mob = []
    for p in by_mean:
        sub = (f'<span class="pref">加权</span>{fmt1(p["weighted"])}' if p["weighted"] is not None
               else '原卷未标分值，无加权值')
        cls = "mval acc" if p is top else "mval"
        dot = " acc" if p is top else ""
        tag = shape_tag(p, p is top, p is low)
        mob.append(f'''<div class="mrow">
 <div class="mname"><b>{esc(p["name"])}</b><small>{esc(tag)}</small></div>
 <div class="mtrack"><i class="{dot.strip()}" style="left:{pct(p["mean"]):.1f}%"></i></div>
 <div class="{cls}"><span class="pref">等权</span>{fmt1(p["mean"])}<small>{sub}</small></div>
</div>''')
    mob.insert(0, f'<div class="mobax"><span></span><div class="mline"><b style="left:{pct(35):.2f}%">中档 35</b></div><span style="text-align:right">轴 {int(DOM0)}–{int(DOM1)}</span></div>')

    # ---- 02 bands ----
    colors = {"基础": "#DAD3C4", "中档": "#9A9184", "难题": "#9E3B2E"}
    legend = ('<div class="legend"><span><i style="background:#DAD3C4"></i>基础 · 难度分 ≤34</span>'
              '<span><i style="background:#9A9184"></i>中档 · 35–64</span>'
              '<span><i style="background:#9E3B2E"></i>难题 · ≥65</span>'
              '</div>')

    def tracks(p, mode):
        n = p["n"]
        segs = []
        for b in BANDS:
            if mode == "n":
                k = p["band_n"][b]
                pv = k / n * 100
                lab = f'{pv:.0f}%' if pv >= 12 else ""
            else:
                s = p["band_s"][b]
                tot = p["total_points"] or 0
                pv = s / tot * 100 if tot else 0
                lab = f'{pv:.0f}%' if pv >= 12 else ""
            segs.append(f'<span style="width:{pv:.2f}%;background:{colors[b]}">{lab}</span>')
        cls = "track" if mode == "n" else "track thin"
        return f'<div class="{cls}">{"".join(segs)}</div>'

    rows = []
    for p in by_mean:
        n = p["n"]
        nums = f'<i>{p["band_n"]["基础"]}</i> / {p["band_n"]["中档"]} / <em>{p["band_n"]["难题"]}</em>'
        if p["scored"]:
            snums = (f'分值 <i>{p["band_s"]["基础"]}</i> / {p["band_s"]["中档"]} / '
                     f'<em>{p["band_s"]["难题"]}</em> 分')
            value_track = tracks(p, "s")
        else:
            snums = '分值 —（未标逐题分值）'
            value_track = '<div class="track empty"><span>未标逐题分值</span></div>'
        rows.append(f'''<div class="brow">
 <div class="bname"><b>{esc(p["name"])}</b><small>{n} 单元 · 均值 {fmt1(p["mean"])}</small></div>
 <div class="tracks"><span class="tl">题数</span>{tracks(p, "n")}<span class="tl">分值</span>{value_track}</div>
 <div class="bnum">题数 {nums} 问<br>{snums}</div>
</div>''')

    # ---- 03 matrix ----
    with_peaks = [p for p in by_mean if p["peaks"]]
    no_peaks = [p for p in by_mean if not p["peaks"]]
    dmax = {d: max(p["peaks"][d] for p in with_peaks) for d, _ in DIMS}
    dmin = {d: min(p["peaks"][d] for p in with_peaks) for d, _ in DIMS}
    head = ['<div class="h">卷别</div>']
    for d, cn in DIMS:
        head.append(f'<div class="h"><span>{d}</span>{cn}</div>')
    head.append('<div class="h">最强维</div>')
    mrows = []
    for p in by_mean:
        mrows.append(f'<div class="n">{esc(p["name"])}</div>')
        if p["peaks"]:
            for d, cn in DIMS:
                v = p["peaks"][d]
                span = dmax[d] - dmin[d] or 1
                a = 0.05 + 0.13 * (v - dmin[d]) / span
                cls = "v max" if abs(v - dmax[d]) < 1e-9 else "v"
                mrows.append(f'<div class="{cls}" style="background:rgba(20,18,15,{a:.3f})">{v:.2f}</div>')
            mrows.append(f'<div class="tp">{p["tops"]} {p["peaks"][p["tops"]]:.2f}</div>')
        else:
            for _ in DIMS:
                mrows.append('<div class="v na">—</div>')
            mrows.append('<div class="tp">待补六维</div>')
    avg = {d: sum(p["peaks"][d] for p in with_peaks) / len(with_peaks) for d, _ in DIMS}
    avg_label = f'{cn_count(len(with_peaks))}卷均值'
    mrows.append(f'<div class="avg">{avg_label}</div>')
    for d, cn in DIMS:
        mrows.append(f'<div class="avg v">{avg[d]:.2f}</div>')
    mrows.append('<div class="avg"></div>')

    # ---- 04 stars ----
    starred = [p for p in by_mean if p["stars"]]
    unstarry = [p for p in by_mean if not p["stars"]]
    ramp = {1: "#E4DED0", 2: "#C6BDA9", 3: "#9A9184", 4: "#5C5549", 5: "#9E3B2E"}
    star_legend = '<div class="legend">' + "".join(
        f'<span><i style="background:{ramp[k]}"></i>★{k}</span>' for k in range(1, 6)) + \
        '<span style="color:#9A9184">按题数，各卷 21 题</span></div>'
    srows = []
    for p in starred:
        tot = sum(p["stars"])
        segs = "".join(
            f'<span style="width:{c / tot * 100:.2f}%;background:{ramp[k]}"></span>'
            for k, c in enumerate(p["stars"], 1))
        nums = " · ".join(f"{k}★{c}" for k, c in enumerate(p["stars"], 1))
        srows.append(f'''<div class="brow">
 <div class="bname"><b>{esc(p["name"])}</b><small>{tot} 题 · 题面标注</small></div>
 <div><div class="track">{segs}</div></div>
 <div class="bnum">{nums}</div>
</div>''')

    # ---- 05 reads ----
    scored_ps = [p for p in by_mean if p["weighted"] is not None]
    unscored_ps = [p for p in by_mean if p["weighted"] is None]
    wmin = min(p["weighted"] for p in scored_ps)
    wmax = max(p["weighted"] for p in scored_ps)
    wgap = min(round(p["weighted"], 1) - round(p["mean"], 1) for p in scored_ps)
    wgapmax = max(round(p["weighted"], 1) - round(p["mean"], 1) for p in scored_ps)
    r_ok = sum(1 for p in with_peaks if [d[0] for d in sorted(DIMS, key=lambda x: -p["peaks"][x[0]])].index("R") < 2)
    v_min = sum(1 for p in with_peaks if min(p["peaks"], key=p["peaks"].get) == "V")
    i_min = sum(1 for p in with_peaks if min(p["peaks"], key=p["peaks"].get) == "I")
    unit_list = "/".join(str(p["n"]) for p in by_mean)

    # Find closest middle pair with different hard counts
    closest_pair = min(
        ((by_mean[i], by_mean[i + 1]) for i in range(len(by_mean) - 1)
         if by_mean[i]["scored"] and by_mean[i + 1]["scored"]),
        key=lambda ab: abs(ab[0]["mean"] - ab[1]["mean"]),
    )
    pa, pb = closest_pair
    reads = [
        f'高低：{top["name"]} {fmt1(top["mean"])} 最重，{low["name"]} {fmt1(low["mean"])} 最轻，{cnN}卷极差 {fmt1(spread)}。',
        f'形状：{low["name"]} {low["band_n"]["基础"]} 问基础、{low["band_n"]["难题"]} 问难题，{cnN}卷最平'
        + (f'，基础占比 {low["band_n"]["基础"] / low["n"] * 100:.1f}% 也是最高。' if base_max is low else
           f'；基础占比最高的是{base_max["name"]}（{base_max["band_n"]["基础"]} 问，'
           f'{base_max["band_n"]["基础"] / base_max["n"] * 100:.1f}%）。')
        + f'{top["name"]} {top["band_n"]["难题"]} 问难题，尾部最重。',
        f'均值相近不同难：{pa["name"]} {fmt1(pa["mean"])} 对 {pb["name"]} {fmt1(pb["mean"])} 只差 '
        f'{fmt1(abs(round(pa["mean"], 1) - round(pb["mean"], 1)))}，难题却是 {pa["band_n"]["难题"]} 问 '
        f'{pa["band_s"]["难题"]} 分对 {pb["band_n"]["难题"]} 问 {pb["band_s"]["难题"]} 分，单步峰值 {pa["hmax"]} 对 {pb["hmax"]}。',
        f'另一口径：{len(scored_ps)} 卷分值加权 {fmt1(wmin)}–{fmt1(wmax)}，比各自等权平均高 {wgap:.1f}–{wgapmax:.1f} 分，'
        '分值压在填空尾段与解答后问上。',
        f'能力维度（点开 03）：有六维明细的 {len(with_peaks)} 卷中，R 条件推理有 {r_ok}/{len(with_peaks)} 卷排第一或第二；'
        f'最轻的一维多落在 V 表征或 I 交汇（{v_min} 卷 V、{i_min} 卷 I）——难在翻译和链条，不在模块耦合。',
        '口径：权重与阈值未实测校准，难度分不是失分率；星级是命题方标注，与难度分不是一把尺；'
        f'{cnN}卷单元数 {unit_list} 不齐，占比已按各自单元数归一，跨卷只认比例。',
    ]
    reads_html = "<li>" + "</li><li>".join(reads) + "</li>"

    # ---- 开场结论 ----
    mid = by_mean[1:-1]
    mid_hi, mid_lo = mid[0], mid[-1]
    mid_gap = mid_hi["mean"] - mid_lo["mean"]
    wl = min(scored_ps, key=lambda p: p["weighted"])
    wnote = f'{fmt1(low["weighted"])}' if low["weighted"] is not None else f'{fmt1(wl["weighted"])}（{wl["name"]}）'
    verdict = (f'{top["name"]}最难（<em>{fmt1(top["mean"])}</em>），{low["name"]}最浅（<em>{fmt1(low["mean"])}</em>），'
               f'{cnN}卷极差 {fmt1(spread)}；中间 {len(mid)} 卷（{"、".join(p["name"] for p in mid)}）'
               f'落在 {fmt1(mid_lo["mean"])}–{fmt1(mid_hi["mean"])} 之间，相差 {fmt1(mid_gap)} 分。'
               f'换成分值加权，最低仍是{wl["name"]}（{wnote}）。')

    notes = [f'数据：{cnN}卷难度透视（HCT-rules-v1.1），共 {tot_units} 个给分单元（{tot_steps_note}）']
    if unscored_ps:
        notes.append(f'{"、".join(p["name"] for p in unscored_ps)}原卷未标分值，分值维度留空')
    if no_peaks:
        notes.append(f'{"、".join(p["name"] for p in no_peaks)}尚未补充六维步骤明细，03 维度矩阵对应行留空不推算')
    if unstarry:
        notes.append(f'星级解析自各卷题面标注，{"、".join(p["name"] for p in unstarry)}无题面星级，不参加 04 对比')
    foot = "；".join(notes) + "。"

    matrix_note = (f'；{"、".join(p["name"] for p in no_peaks)}待补六维步骤明细，对应行留空不推算' if no_peaks else '')

    html = f'''{BEGIN}{CSS.replace(".cx", "#cmp")}
 <div class="mast">
  <div class="kicker">{cnN}区 · 2027 一模 · 横向比较</div>
  <h2 class="t">{cnN}份卷子，<em>一把尺</em></h2>
  <p class="verdict">{verdict}</p>
 </div>

 <div class="howto">
  <div class="h">怎么读</div>
  <ol>
   <li>横轴是<b>平均难度分</b>（0–100），<b>越靠右越难</b>；一行一卷，按当前已入库的全部 {N} 卷实时重算。</li>
   <li>行的上下只是按分数从高到低排，<b>要比的是点的左右</b>；卷名下面一行是这卷的形状特征。</li>
   <li>灰虚线 35 是「中档」的分界；<b class="acc">朱砂</b>是全卷最高的一卷；每行右侧是「等权 xx.x」横轴坐标，下面一行小字「加权 xx.x」是另一把尺，只作旁注。</li>
  </ol>
 </div>

 <div class="kpi">
  <div><b>{tot_units}<small>单元</small></b><i>{cnN}卷合计 · {tot_steps_note}</i></div>
  <div><b>{tot_hard}<small>问</small></b><i>{cnN}卷难题合计（难度分 ≥65）</i></div>
  <div><b>{base_max["band_n"]["基础"] / base_max["n"] * 100:.1f}<small>%</small></b><i>基础占比最高：{base_max["name"]}（{base_max["band_n"]["基础"]} 问）</i></div>
 </div>

 <section>
  <div class="sh"><span class="no">01</span><h3>横轴＝等权平均难度分（每个小问算一票）</h3><span class="sub">0–100 · 加权指数另标，不参与横轴排序</span></div>
  <div class="lolli-desk">{"".join(svg)}</div>
  <div class="lolli-mob">{"".join(mob)}</div>
  <p class="cap">每个点旁边的「等权 xx.x」就是横轴坐标：每个可给分的小问算 1 票、按规则折算到 0–100 再取平均，
  原卷给多少分不参与，所以{cnN}卷都算得出（俗称等权规则均值）。下面一行的「加权 xx.x」是另一把尺：
  按每题分值加权，只作旁注、不参与横轴排序。{"、".join(p["name"] for p in unscored_ps) + "原卷未标分值，没有加权值。" if unscored_ps else ""}</p>
 </section>

 <section>
  <div class="sh"><span class="no">02</span><h3>难易三档：每题落在哪一档</h3><span class="sub">上条＝题数占比 · 下条＝分值占比（按等权均值降序）</span></div>
  {legend}
  {"".join(rows)}
  <p class="cap">把每个小问按难度分切成三档：≤34 基础、35–64 中档、≥65 难题。题数占比按各卷自己的单元数归一
  （{unit_list}，按上表顺序），只看比例不看题数；分值占比 {len(scored_ps)} 卷能算{("，" + "、".join(p["name"] for p in unscored_ps) + "留空并注明，不推算") if unscored_ps else ""}。</p>
 </section>

 <details class="fold">
  <summary><span class="no">03</span><h3>六个能力维度</h3><span class="sub">K 知识识别 · R 条件推理 · A 运算负荷 · V 表征转换 · P 参数边界 · I 知识交汇</span><span class="op"></span></summary>
  <div class="body">
   <div class="matrix">{"".join(head)}{"".join(mrows)}</div>
   <p class="cap">数值越高，说明这一步越吃这种能力。每列在相同刻度上；底色越深表示该维越重，
   朱砂数字为该列最高值。各卷给分单元数不同（{unit_list}，按左列自上而下），这一列是用来比较形状的，不换算成总分{matrix_note}。</p>
  </div>
 </details>

 <details class="fold">
  <summary><span class="no">04</span><h3>命题方星级（仅{cn_count(len(starred))}卷）</h3><span class="sub">按题数 · {"、".join(p["name"] for p in unstarry)}无题面星级</span><span class="op"></span></summary>
  <div class="body">
   {star_legend}
   {"".join(srows)}
   <p class="cap">{"、".join(p["name"] for p in unstarry)}原卷题面没标星级，不参加本节。星级是命题方自己的标注，
   与 01 的难度分不是同一把尺，只能看分布形状。</p>
  </div>
 </details>

 <section>
  <div class="sh"><span class="no">05</span><h3>读法</h3><span class="sub">从上面几张图直接读出的差异</span></div>
  <ul class="reads">{reads_html}</ul>
  <p class="foot">{foot}</p>
 </section>
{END}'''
    return html, ps


def sync_difficulty_list(html_text, ps):
    """同步 2027-mock/index.html 里 <h2 id="difficulty"> 下的区卷入口列表。"""
    items = "\n".join(
        f'      <li><a href="{p["key"]}-first.html#tx"><span><strong>{esc(p["name"])}</strong>'
        f'<small>附于原卷 · {p["n"]} 个给分单元 · 六维规则分</small></span>'
        f'<span>跳到难度透视 <span aria-hidden="true">›</span></span></a></li>'
        for p in ps
    )
    pattern = re.compile(
        r'(<h2 id="difficulty">难度透视</h2>\s*<ul class="paper-list">)(.*?)(</ul>)',
        re.S,
    )
    if not pattern.search(html_text):
        raise SystemExit("找不到 <h2 id=\"difficulty\"> 下的 paper-list")
    return pattern.sub(rf'\1\n{items}\n    \3', html_text, count=1)


def inject(path, html, ps):
    s = open(path, encoding="utf-8").read()
    s = sync_difficulty_list(s, ps)
    if BEGIN in s and END in s:
        seg = html.split(BEGIN, 1)[1].split(END)[0]
        s2 = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END), BEGIN + seg + END, s, flags=re.S)
    else:
        raise SystemExit(f"{path} 里找不到 cx 标记，请先放入 {BEGIN}{END} 占位")
    open(path, "w", encoding="utf-8").write(s2)
    print(f"ok: {path} (synced {len(ps)} districts)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["facts", "build"])
    ap.add_argument("--out")
    ap.add_argument("--inject")
    a = ap.parse_args()
    ps = load_all()
    if a.cmd == "facts":
        for p in ps:
            pk = " ".join(f'{d}{p["peaks"][d]:.2f}' for d, _ in DIMS) if p["peaks"] else "(无六维)"
            print(f'{p["name"]}({p["source_kind"]})\t{p["n"]}单元/{p["steps"] or "—"}步\t'
                  f'均值{fmt1(p["mean"])} 中位{p["median"]} sd{p["sd"]:.1f}\t'
                  f'加权{fmt1(p["weighted"]) if p["weighted"] is not None else "—"}\t'
                  f'档位{p["band_n"]} 分值{p["band_s"]}\t峰值{pk}\t星级{p["stars"]}')
        print(f'合计 {len(ps)} 卷 / {sum(p["n"] for p in ps)} 单元 / 难题 {sum(p["band_n"]["难题"] for p in ps)} 问')
        return
    html, ps = block()
    if a.out:
        open(a.out, "w", encoding="utf-8").write(html)
        print(f"ok: {a.out} ({len(html)} bytes)")
    if a.inject:
        inject(a.inject, html, ps)
    if not a.out and not a.inject:
        print(html)


if __name__ == "__main__":
    main()
