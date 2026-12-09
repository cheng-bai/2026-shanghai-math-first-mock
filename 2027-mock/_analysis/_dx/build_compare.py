#!/usr/bin/env python3
"""六区一模难度横向比较（cx 区块）

从六卷评分明细复算，渲染一块「一个刻度看六卷」的比较板，注入 2027-mock/index.html。
所有数字来自 _analysis/<卷>/评分明细.json（黄浦在 _analysis/huangpu/，普陀权威为 run2/），
星级只从各卷页面的题面标注解析；不手填任何数值。

用法：
  python3 build_compare.py facts                       # 打印六卷事实表，供人工核对
  python3 build_compare.py build --out /tmp/cx.html    # 只渲染片段
  python3 build_compare.py build --inject 2027-mock/index.html   # 渲染并幂等注入
"""
import argparse
import json
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))

PAPERS = [
    ("huangpu", "黄浦区", "2027-mock/_analysis/huangpu/评分明细.json"),
    ("chongming", "崇明区", "2027-mock/_analysis/chongming/run/评分明细.json"),
    ("jiading", "嘉定区", "2027-mock/_analysis/jiading/run/评分明细.json"),
    ("changning", "长宁区", "2027-mock/_analysis/changning/run/评分明细.json"),
    ("pudong", "浦东新区", "2027-mock/_analysis/pudong/run/评分明细.json"),
    ("putuo", "普陀区", "2027-mock/_analysis/putuo/run2/评分明细.json"),
]

DIMS = [("K", "知识识别"), ("R", "条件推理"), ("A", "运算负荷"),
        ("V", "表征转换"), ("P", "参数边界"), ("I", "知识交汇")]
BANDS = ["基础", "中档", "难题"]

BEGIN = "<!--cx:begin-->"
END = "<!--cx:end-->"


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def facts_one(key, name, rel):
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
        "key": key, "name": name,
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


STAR_RE = re.compile(r'难度</strong>：([★☆]+)')


def stars_of(key):
    page = os.path.join(ROOT, "2027-mock", f"{key}-first.html")
    html = open(page, encoding="utf-8").read()
    arts = re.findall(r'<article class="question" id="q\d+".*?</article>', html, re.S)
    levels = []
    for a in arts:
        m = STAR_RE.search(a)
        if not m:
            return None                      # 本卷无题面星级
        levels.append(len(m.group(1).replace("☆", "")))
    return [levels.count(k) for k in (1, 2, 3, 4, 5)] if levels else None


def load_all():
    ps = [facts_one(*p) for p in PAPERS]
    for p in ps:
        p["stars"] = stars_of(p["key"])
    return ps


def fmt1(v):
    return f"{v:.1f}"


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
.cx .mobax .mline b{position:absolute;left:68.75%;top:-7px;transform:translateX(-50%);font-weight:400;font-size:9px}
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


def block():
    ps = load_all()
    by_mean = sorted(ps, key=lambda p: -p["mean"])
    tot_units = sum(p["n"] for p in ps)
    tot_steps = sum(p["steps"] for p in ps)
    tot_hard = sum(p["band_n"]["难题"] for p in ps)
    top = by_mean[0]
    low = by_mean[-1]
    spread = top["mean"] - low["mean"]
    base_max = max(ps, key=lambda p: p["band_n"]["基础"] / p["n"])

    # ---- 01 lollipop ----
    W, H = 980, 486
    L, R = 150, 756
    DOM0, DOM1 = 24.0, 40.0
    x = lambda v: L + (v - DOM0) / (DOM1 - DOM0) * (R - L)

    hp0 = [p for p in ps if p["key"] == "huangpu"][0]
    cm0 = [p for p in ps if p["key"] == "chongming"][0]
    dw_hp = abs(round(hp0["mean"], 1) - round(cm0["mean"], 1))
    tag_tpl = {
        "putuo":     lambda d: f'难题 {d["band_n"]["难题"]} 问，尾部最重',
        "huangpu":   lambda d: f'{d["band_n"]["难题"]} 问压轴，排第二',
        "chongming": lambda d: f'难题 {d["band_n"]["难题"]} 问，差黄浦 {dw_hp}',
        "pudong":    lambda d: f'难题 {d["band_n"]["难题"]} 问，中档 {d["band_n"]["中档"]}',
        "changning": lambda d: f'难题 {d["band_n"]["难题"]} 问，基础 {d["band_n"]["基础"]}',
        "jiading":   lambda d: f'{d["band_n"]["基础"]} 问基础，零难题',
    }

    svg = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="六卷等权平均难度分点线图，右侧另标加权指数">']
    svg.append('<text x="8" y="66" class="vh">卷别</text>')
    svg.append('<text x="810" y="66" text-anchor="end" class="vh">等权 · 加权（另标）</text>')
    svg.append(f'<line x1="{L}" y1="74" x2="{L}" y2="446" stroke="#D9D2C4"/>')
    svg.append(f'<line x1="{L}" y1="446" x2="{R}" y2="446" stroke="#D9D2C4"/>')
    svg.append(f'<line x1="{x(35):.0f}" y1="78" x2="{x(35):.0f}" y2="446" stroke="#C9C2B4" stroke-dasharray="3 5"/>')
    svg.append(f'<text x="{x(35):.0f}" y="72" text-anchor="middle" class="note">中档 35 起</text>')
    for t in range(24, 41, 4):
        svg.append(f'<text x="{x(t):.0f}" y="464" text-anchor="middle" class="ax">{t}</text>')
    for i, p in enumerate(by_mean):
        y = 108 + i * 56
        hi = " val hi" if p is top else " val"
        svg.append(f'<text x="8" y="{y - 2}" class="nm">{p["name"]}</text>')
        svg.append(f'<text x="8" y="{y + 18}" class="tag">{tag_tpl[p["key"]](p)}</text>')
        svg.append(f'<line x1="{L}" y1="{y + 4}" x2="{x(p["mean"]):.1f}" y2="{y + 4}" stroke="#D9D2C4"/>')
        svg.append(f'<circle cx="{x(p["mean"]):.1f}" cy="{y + 4}" r="5" fill="{"#9E3B2E" if p is top else "#14120F"}"/>')
        svg.append(f'<text x="810" y="{y + 10}" text-anchor="end"><tspan class="pref">等权&#8201;</tspan>'
                   f'<tspan class="{hi}">{fmt1(p["mean"])}</tspan></text>')
        if p["weighted"]:
            svg.append(f'<text x="810" y="{y + 24}" text-anchor="end" class="srow">'
                       f'<tspan class="pref">加权&#8201;</tspan>{fmt1(p["weighted"])}</text>')
        else:
            svg.append(f'<text x="810" y="{y + 24}" text-anchor="end" class="srow">原卷未标分值，无加权值</text>')
    svg.append('</svg>')

    def pct(v):
        return (v - DOM0) / (DOM1 - DOM0) * 100

    mob = []
    for p in by_mean:
        sub = (f'<span class="pref">加权</span>{fmt1(p["weighted"])}' if p["weighted"]
               else '原卷未标分值，无加权值')
        cls = "mval acc" if p is top else "mval"
        dot = " acc" if p is top else ""
        mob.append(f'''<div class="mrow">
 <div class="mname"><b>{p["name"]}</b><small>{tag_tpl[p["key"]](p)}</small></div>
 <div class="mtrack"><i class="{dot.strip()}" style="left:{pct(p["mean"]):.1f}%"></i></div>
 <div class="{cls}"><span class="pref">等权</span>{fmt1(p["mean"])}<small>{sub}</small></div>
</div>''')
    mob.insert(0, '<div class="mobax"><span></span><div class="mline"><b>中档 35</b></div><span style="text-align:right">轴 24–40</span></div>')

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
                pct = k / n * 100
                lab = f'{pct:.0f}%' if pct >= 12 else ""
            else:
                s = p["band_s"][b]
                tot = p["total_points"] or 0
                pct = s / tot * 100 if tot else 0
                lab = f'{pct:.0f}%' if pct >= 12 else ""
            segs.append(f'<span style="width:{pct:.2f}%;background:{colors[b]}">{lab}</span>')
        cls = "track" if mode == "n" else "track thin"
        return f'<div class="{cls}">{"".join(segs)}</div>'

    rows = []
    for p in ps:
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
 <div class="bname"><b>{p["name"]}</b><small>{n} 单元 · 均值 {fmt1(p["mean"])}</small></div>
 <div class="tracks"><span class="tl">题数</span>{tracks(p, "n")}<span class="tl">分值</span>{value_track}</div>
 <div class="bnum">题数 {nums} 问<br>{snums}</div>
</div>''')

    # ---- 03 matrix ----
    dmax = {d: max(p["peaks"][d] for p in ps) for d, _ in DIMS}
    dmin = {d: min(p["peaks"][d] for p in ps) for d, _ in DIMS}
    head = ['<div class="h">卷别</div>']
    for d, cn in DIMS:
        head.append(f'<div class="h"><span>{d}</span>{cn}</div>')
    head.append('<div class="h">最强维</div>')
    mrows = []
    for p in ps:
        mrows.append(f'<div class="n">{p["name"]}</div>')
        for d, cn in DIMS:
            v = p["peaks"][d]
            span = dmax[d] - dmin[d] or 1
            a = 0.05 + 0.13 * (v - dmin[d]) / span
            cls = "v max" if abs(v - dmax[d]) < 1e-9 else "v"
            mrows.append(f'<div class="{cls}" style="background:rgba(20,18,15,{a:.3f})">{v:.2f}</div>')
        mrows.append(f'<div class="tp">{p["tops"]} {p["peaks"][p["tops"]]:.2f}</div>')
    avg = {d: sum(p["peaks"][d] for p in ps) / len(ps) for d, _ in DIMS}
    mrows.append('<div class="avg">六卷均值</div>')
    for d, cn in DIMS:
        mrows.append(f'<div class="avg v">{avg[d]:.2f}</div>')
    mrows.append('<div class="avg"></div>')

    # ---- 04 stars ----
    starred = [p for p in ps if p["stars"]]
    unstarry = [p for p in ps if not p["stars"]]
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
 <div class="bname"><b>{p["name"]}</b><small>{tot} 题 · 题面标注</small></div>
 <div><div class="track">{segs}</div></div>
 <div class="bnum">{nums}</div>
</div>''')

    # ---- 05 reads (所有数字取自上面事实) ----
    nscored = sum(1 for p in ps if p["weighted"])
    wmin = min((p["weighted"] for p in ps if p["weighted"]))
    wmax = max((p["weighted"] for p in ps if p["weighted"]))
    wgap = min((round(p["weighted"], 1) - round(p["mean"], 1) for p in ps if p["weighted"]))
    wgapmax = max((round(p["weighted"], 1) - round(p["mean"], 1) for p in ps if p["weighted"]))
    r_ranks = []
    for p in ps:
        order = sorted(DIMS, key=lambda d: -p["peaks"][d[0]])
        rank = [d[0] for d in order].index("R") + 1
        r_ranks.append(rank)
    unit_list = "/".join(str(p["n"]) for p in ps)

    hp = [p for p in ps if p["key"] == "huangpu"][0]
    cm = [p for p in ps if p["key"] == "chongming"][0]
    r_ok = sum(1 for r in r_ranks if r <= 2)
    v_min = sum(1 for p in ps if min(p["peaks"], key=p["peaks"].get) == "V")
    i_min = sum(1 for p in ps if min(p["peaks"], key=p["peaks"].get) == "I")
    reads = [
        f'高低：{top["name"]} {fmt1(top["mean"])} 最重，{low["name"]} {fmt1(low["mean"])} 最轻，六卷极差 {fmt1(spread)}。',
        f'形状：{low["name"]} {low["band_n"]["基础"]} 问基础、{low["band_n"]["难题"]} 问难题，六卷最平'
        + (f'，基础占比 {low["band_n"]["基础"] / low["n"] * 100:.1f}% 也是最高。' if base_max is low else
           f'；基础占比最高的是{base_max["name"]}（{base_max["band_n"]["基础"]} 问，'
           f'{base_max["band_n"]["基础"] / base_max["n"] * 100:.1f}%）。')
        + f'{top["name"]} {top["band_n"]["难题"]} 问难题，尾部最重。',
        f'均值相近不同难：{hp["name"]} {fmt1(hp["mean"])} 对 {cm["name"]} {fmt1(cm["mean"])} 只差 '
        f'{fmt1(abs(round(hp["mean"], 1) - round(cm["mean"], 1)))}，难题却是 {hp["band_n"]["难题"]} 问 '
        f'{hp["band_s"]["难题"]} 分对 {cm["band_n"]["难题"]} 问 {cm["band_s"]["难题"]} 分，单步峰值 {hp["hmax"]} 对 {cm["hmax"]}。',
        f'另一口径：{nscored} 卷分值加权 {fmt1(wmin)}–{fmt1(wmax)}，比各自等权平均高 {wgap:.1f}–{wgapmax:.1f} 分，'
        '分值压在填空尾段与解答后问上。',
        f'能力维度（点开 03）：R 条件推理有 {r_ok}/{len(ps)} 卷排第一或第二；最轻的一维全落在 V 表征或 I 交汇'
        f'（{v_min} 卷 V、{i_min} 卷 I）——难在翻译和链条，不在模块耦合。',
        '口径：权重与阈值未实测校准，难度分不是失分率；星级是命题方标注，与难度分不是一把尺；'
        f'六卷单元数 {unit_list} 不齐，占比已按各自单元数归一，跨卷只认比例。',
    ]
    reads_html = "<li>" + "</li><li>".join(reads) + "</li>"

    # ---- 开场结论与读法 ----
    mid4 = by_mean[1:-1]
    mid_hi, mid_lo = mid4[0], mid4[-1]
    mid_gap = mid_hi["mean"] - mid_lo["mean"]
    _scored = [p for p in ps if p["weighted"]]
    _wl = min(_scored, key=lambda p: p["weighted"])
    _wnote = (f'{fmt1(low["weighted"])}' if low["weighted"]
              else f'{fmt1(_wl["weighted"])}（{_wl["name"]}）')
    verdict = (f'{top["name"]}最难（<em>{fmt1(top["mean"])}</em>），{low["name"]}最浅（<em>{fmt1(low["mean"])}</em>），'
               f'六卷极差 {fmt1(spread)}；'
               f'{"、".join(p["name"] for p in mid4)}挤在 {fmt1(mid_lo["mean"])}–{fmt1(mid_hi["mean"])} 之间，'
               f'只差 {fmt1(mid_gap)} 分。换成分值加权，最低仍是{low["name"]}（{_wnote}），排序不变。')

    foot = (f'数据：六卷评分明细（HCT-rules-v1.1），{tot_units} 个给分单元 / {tot_steps} 步；'
            f'嘉定原卷未印逐小问分值，按上海一模标准赋分；普陀原卷未标分值，分值维度留空；'
            f'星级解析自各卷题面标注，'
            f'{ "、".join(p["name"] for p in unstarry) }无题面星级，不参加星级对比。')

    html = f'''{BEGIN}{CSS.replace(".cx", "#cmp")}
 <div class="mast">
  <div class="kicker">六区 · 2027 一模 · 横向比较</div>
  <h2 class="t">六份卷子，<em>一把尺</em></h2>
  <p class="verdict">{verdict}</p>
 </div>

 <div class="howto">
  <div class="h">怎么读</div>
  <ol>
   <li>横轴是<b>平均难度分</b>（0–100），<b>越靠右越难</b>；一行一卷。</li>
   <li>行的上下只是按分数从高到低排，<b>要比的是点的左右</b>；卷名下面一行是这卷的形状特征。</li>
   <li>灰虚线 35 是「中档」的分界；<b class="acc">朱砂</b>是全卷最高的一卷；每行右侧是「等权 xx.x」横轴坐标，下面一行小字「加权 xx.x」是另一把尺，只作旁注。</li>
  </ol>
 </div>

 <div class="kpi">
  <div><b>{tot_units}<small>单元</small></b><i>六卷合计 · {tot_steps} 步</i></div>
  <div><b>{tot_hard}<small>问</small></b><i>六卷难题合计（难度分 ≥65）</i></div>
  <div><b>{base_max["band_n"]["基础"] / base_max["n"] * 100:.1f}<small>%</small></b><i>基础占比最高：{base_max["name"]}（{base_max["band_n"]["基础"]} 问）</i></div>
 </div>

 <section>
  <div class="sh"><span class="no">01</span><h3>横轴＝等权平均难度分（每个小问算一票）</h3><span class="sub">0–100 · 加权指数另标，不参与横轴排序</span></div>
  <div class="lolli-desk">{"".join(svg)}</div>
  <div class="lolli-mob">{"".join(mob)}</div>
  <p class="cap">每个点旁边的「等权 xx.x」就是横轴坐标：每个可给分的小问算 1 票、按规则折算到 0–100 再取平均，
  原卷给多少分不参与，所以六卷都算得出（俗称等权规则均值）。下面一行的「加权 xx.x」是另一把尺：
  按每题分值加权，只作旁注、不参与横轴排序。普陀原卷未标分值，没有加权值；嘉定按上海一模标准赋分。</p>
 </section>

 <section>
  <div class="sh"><span class="no">02</span><h3>难易三档：每题落在哪一档</h3><span class="sub">上条＝题数占比 · 下条＝分值占比</span></div>
  {legend}
  {"".join(rows)}
  <p class="cap">把每个小问按难度分切成三档：≤34 基础、35–64 中档、≥65 难题。题数占比按各卷自己的单元数归一
  （{unit_list}，按上表顺序），只看比例不看题数；分值占比五卷能算（嘉定按上海一模标准赋分），普陀那条留空并注明，不推算。</p>
 </section>

 <details class="fold">
  <summary><span class="no">03</span><h3>六个能力维度</h3><span class="sub">K 知识识别 · R 条件推理 · A 运算负荷 · V 表征转换 · P 参数边界 · I 知识交汇</span><span class="op"></span></summary>
  <div class="body">
   <div class="matrix">{"".join(head)}{"".join(mrows)}</div>
   <p class="cap">数值越高，说明这一步越吃这种能力。每列六卷在同一刻度上；底色越深表示该维越重，
   朱砂数字为该列最高值。各卷给分单元数不同（{unit_list}，按左列自上而下），这一列是用来比较形状的，不换算成总分。</p>
  </div>
 </details>

 <details class="fold">
  <summary><span class="no">04</span><h3>命题方星级（仅四卷）</h3><span class="sub">按题数 · 崇明、嘉定无题面星级</span><span class="op"></span></summary>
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
    return html


def inject(path, html):
    s = open(path, encoding="utf-8").read()
    if BEGIN in s and END in s:
        seg = html.split(BEGIN, 1)[1].split(END)[0]
        s2 = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END), BEGIN + seg + END, s, flags=re.S)
    else:
        raise SystemExit(f"{path} 里找不到 cx 标记，请先放入 {BEGIN}{END} 占位")
    open(path, "w", encoding="utf-8").write(s2)
    print(f"ok: {path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["facts", "build"])
    ap.add_argument("--out")
    ap.add_argument("--inject")
    a = ap.parse_args()
    ps = load_all()
    if a.cmd == "facts":
        for p in ps:
            print(f'{p["name"]}\t{p["n"]}单元/{p["steps"]}步\t均值{fmt1(p["mean"])} 中位{p["median"]} '
                  f'sd{p["sd"]:.1f}\t加权{fmt1(p["weighted"]) if p["weighted"] else "—"}\t'
                  f'档位{p["band_n"]} 分值{p["band_s"]}\t峰值'
                  + " ".join(f'{d}{p["peaks"][d]:.2f}' for d, _ in DIMS)
                  + f'\t最强{p["tops"]}\tD最高{p["max"]["id"]}={p["max"]["D"]}\tB3{p["b3"]}\t星级{p["stars"]}')
        print("合计单元", sum(p["n"] for p in ps), "步", sum(p["steps"] for p in ps),
              "难题档", sum(p["band_n"]["难题"] for p in ps))
        return
    html = block()
    if a.out:
        open(a.out, "w", encoding="utf-8").write(html)
        print(f"ok: {a.out} ({len(html)} bytes)")
    if a.inject:
        inject(a.inject, html)
    if not a.out and not a.inject:
        print(html)


if __name__ == "__main__":
    main()
