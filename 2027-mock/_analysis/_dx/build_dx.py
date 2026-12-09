#!/usr/bin/env python3
"""由 HCT 评分明细 + 叙述稿生成站内「六维透视」区块（<div class="dx" id="tx">），
并可注入原卷页的 appendix。版式对齐 2027-mock/huangpu-first.html 基准。

用法：
  python3 build_dx.py facts --detail 2027-mock/_analysis/putuo/评分明细.json
  python3 build_dx.py build --detail 2027-mock/_analysis/putuo/评分明细.json \
      --narrative 2027-mock/_analysis/putuo/narrative.json \
      --out 2027-mock/_analysis/putuo/dx.html --inject 2027-mock/putuo-first.html

只做规则数据 → 版式的确定性渲染；数学判断、卡点与讲评文字由叙述稿提供。
"""
import argparse
import html as _html
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CSS = (HERE / "dx.css").read_text(encoding="utf-8").rstrip("\n")

# 叙述稿里允许保留的内联标记；其余 '<' 一律转义，避免数学不等号打断 HTML 结构
ALLOWED_TAG = re.compile(r'^(?:</?(?:b|i|em|br)>|</?span(?: class="hintx")?>)')
HTML_FIELDS = ("hero_p", "s01_insight", "s02_cap", "s03_scatter_cap", "s03_radar_cap",
               "s04_cap", "s05_cap", "foot", "appendix_lead")


def esc(t):
    return _html.escape(str(t), quote=False)


def keep_tags(t):
    out, i = [], 0
    while True:
        j = t.find("<", i)
        if j < 0:
            out.append(t[i:])
            return "".join(out)
        out.append(t[i:j])
        m = ALLOWED_TAG.match(t[j:])
        if m:
            out.append(m.group(0))
            i = j + len(m.group(0))
        else:
            out.append("&lt;")
            i = j + 1

DIMS = ("K", "R", "A", "V", "P", "I")
DIM_NAME = {"K": "知识识别", "R": "条件推理", "A": "运算负荷",
            "V": "表征转换", "P": "参数边界", "I": "知识交汇"}
BAND_CLS = {"基础": "b0", "中档": "b1", "难题": "b2"}
BAND_SPAN = {"基础": "基础", "中档": "中档", "难题": "难题"}
LEAD = "以下逐小问给出六维规则分、难度曲线与讲评优先级；题号和柱子都可点，点了回到本页对应一题。"

# 柱状图几何（与黄浦基准一致）
W, LEFT, RIGHT, BASE, PPU = 980, 46, 962, 246, 2.59


def y_of(d):
    return BASE - PPU * d


def load(detail_path, narrative_path=None):
    detail = json.loads(Path(detail_path).read_text(encoding="utf-8-sig"))
    if detail.get("scope") != "paper":
        sys.exit("评分明细 scope 必须是 paper")
    rows = []
    for item in detail["questions"]:
        ev, cp = item["evidence"], item["computed"]
        if cp.get("pending"):
            sys.exit(f"{cp['id']} 仍为待复核，不能发布确定分")
        rows.append({"ev": ev, "cp": cp})
    nar = {}
    if narrative_path:
        nar = json.loads(Path(narrative_path).read_text(encoding="utf-8-sig"))
        for k in HTML_FIELDS:
            if isinstance(nar.get(k), str):
                nar[k] = keep_tags(nar[k])
    return detail, rows, nar


def fmt1(x):
    return f"{x:.1f}"


def disp(qid):
    return re.sub(r"\.(\d+)$", r"(\1)", qid)


def typ_of(i, meta, n1=12, n2=4):
    m = meta.get("type")
    if m:
        return m
    return "填空" if i < n1 else "选择" if i < n1 + n2 else "解答"


def build_groups(rows, meta):
    groups, seq = [], []
    for i, r in enumerate(rows):
        t = typ_of(i, meta.get(r["cp"]["id"], {}))
        if not seq or seq[-1][0] != t:
            seq.append([t, i, i])
        else:
            seq[-1][2] = i
    for t, a, b in seq:
        pts = sum(r["cp"]["score"] or 0 for r in rows[a:b + 1])
        groups.append((t, a, b, pts))
    return groups


# ---------------- 01 统计 ----------------


def stats_block(detail, rows, nar):
    st = detail["statistics"]
    n = len(rows)
    bands = {"基础": [], "中档": [], "难题": []}
    for r in rows:
        bands[r["cp"]["band"]].append(r)
    known = [r for r in rows if r["cp"]["score"]]
    pts = int(sum(r["cp"]["score"] for r in known)) if known else 0
    hard_pts = int(sum(r["cp"]["score"] or 0 for r in bands["难题"]))
    hp = [r for r in rows if r["cp"]["H"] == max(x["cp"]["H"] for x in rows)]
    hp.sort(key=lambda r: rows.index(r))

    def share(k):
        v = bands[k]
        s = f"{len(v)} 问占 {len(v) / n * 100:.1f}% 的小问"
        if known:
            s += f"、{sum(r['cp']['score'] or 0 for r in v) / pts * 100:.0f}% 的分值（{int(sum(r['cp']['score'] or 0 for r in v))} 分）"
        return s

    sub = (f"等权均值 {fmt1(st['mean'])} · 中位数 {st['median']:g} · "
           f"标准差 {fmt1(st['population_sd'])}")
    kpi = [
        (f"{len(bands['基础'])}<small>/ {n}</small>", "小问落在基础档（≤34 分）"),
        (f"{len(bands['中档'])}<small>/ {n}</small>", "小问落在中档（35–64 分）"),
        (f"{len(bands['难题'])}<small>小问</small>",
         "难题档：" + "、".join(disp(r["cp"]["id"]) for r in bands["难题"])
         + (f"，共 {hard_pts} 分" if known else "，分值未标")
         if bands["难题"] else "难题档：无"),
        (f"{hp[0]['cp']['H']}<small>H</small>",
         "最高单步负荷：" + "、".join(disp(r["cp"]["id"]) for r in hp[:3]) + (" 并肩" if len(hp) > 1 else "")),
    ]
    html = ['<section>',
            f' <div class="sh"><span class="no">01</span><h2>四个数看清这套卷</h2>'
            f'<span class="sub">{sub}</span></div>',
            ' <div class="kpi">']
    for big, note in kpi:
        html.append(f'  <div><b>{big}</b><i>{note}</i></div>')
    html.append(' </div>')
    cap = "占比：" + "；".join(
        share(k) if bands[k] else f"{k} 0 问" for k in ("基础", "中档", "难题")) + "。" + nar.get("s01_insight", "")
    html.append(f' <p class="cap">{cap}</p>')
    html.append('</section>')
    return "\n".join(html)


# ---------------- 02 难度曲线 ----------------


def curve_block(detail, rows, nar, groups):
    n = len(rows)
    slot = (RIGHT - LEFT) / n
    barw = slot - 6
    zone = []
    for lo, hi, fill, lab in ((0, 35, "#F7F3EA", None), (35, 65, "#EFE8DA", "中档 35–64"),
                              (65, 100, "#F4E6E1", "难题 65–100")):
        top = y_of(hi)
        h = y_of(lo) - y_of(hi)
        zone.append(f'<rect x="{LEFT}" y="{top:.1f}" width="{RIGHT - LEFT}" height="{h:.1f}" fill="{fill}"/>')
    grid = []
    for v, lab in ((35, "35"), (65, "65")):
        grid.append(f'<line x1="{LEFT}" x2="{RIGHT}" y1="{y_of(v):.1f}" y2="{y_of(v):.1f}" stroke="#D9D2C4" stroke-dasharray="2 4"/>')
        grid.append(f'<text x="{LEFT - 8}" y="{y_of(v) + 3.6:.0f}" text-anchor="end" class="ax">{lab}</text>')
    zlab = [f'<text x="{RIGHT}" y="{y_of(100) + 1.8:.0f}" text-anchor="end" class="axdim">难题 65–100</text>',
            f'<text x="{RIGHT}" y="{y_of(65) - 6.2:.0f}" text-anchor="end" class="axdim">中档 35–64</text>',
            f'<text x="{LEFT + 6}" y="{y_of(0) - 8:.0f}" class="axdim">基础 0–34</text>']

    lines, labels = [], []
    for t, a, b, pts in groups:
        x0 = LEFT + a * slot + 1.5
        x1 = LEFT + (b + 1) * slot - 1.5
        lines.append(f'<line x1="{x0:.1f}" x2="{x1:.1f}" y1="276" y2="276" stroke="#14120F" stroke-width=".7"/>')
        lines.append(f'<line x1="{x0:.1f}" y1="276" x2="{x0:.1f}" y2="281" stroke="#14120F" stroke-width=".7"/>')
        lines.append(f'<line x1="{x1:.1f}" y1="276" x2="{x1:.1f}" y2="281" stroke="#14120F" stroke-width=".7"/>')
        lines.append(f'<text x="{(x0 + x1) / 2:.1f}" y="291" text-anchor="middle" class="grouplab">'
                     f'{t}{f" {pts} 分" if pts else ""}</text>')

    bars, xls = [], []
    for i, r in enumerate(rows):
        d = r["cp"]["D"]
        cx = LEFT + i * slot + slot / 2
        h = max(y_of(0) - y_of(d), 1.0)
        fill = "#9E3B2E" if d >= 65 else "#3B342B" if d >= 35 else "#B3A996"
        bars.append(f'<g class="bar" data-i="{i}"><rect x="{cx - barw / 2:.1f}" y="{y_of(d):.1f}" '
                    f'width="{barw:.1f}" height="{h:.1f}" fill="{fill}"/></g>')
        show = (i % 3 == 0) if typ_of(i, {}) == "填空" else True
        if show:
            xls.append(f'<text x="{cx:.1f}" y="259" text-anchor="middle" class="xl">{disp(r["cp"]["id"])}</text>')

    notes, placed = [], []
    for note in nar.get("s02_notes", []):
        i = note["i"]
        r = rows[i]
        cx = LEFT + i * slot + slot / 2
        bt = y_of(r["cp"]["D"])
        y = min(max(bt - 10, 18), 240)
        for px, py in placed:
            while abs(px - cx) < 80 and abs(py - y) < 15:
                y = max(y - 15, 14)
        placed.append((cx, y))
        tx = min(max(cx, 60), 930)
        notes.append(f'<line x1="{cx:.1f}" y1="{bt - 2:.1f}" x2="{cx:.1f}" y2="{y + 3:.1f}" stroke="#9E3B2E" stroke-width=".7"/>')
        notes.append(f'<text x="{tx:.1f}" y="{y:.1f}" class="note" text-anchor="middle">{esc(note["text"])}</text>')

    svg = [f'<svg viewBox="0 0 {W} 312" class="chart" role="img" aria-label="逐小问规则难度 D">']
    svg += zone + grid + zlab + lines
    svg += bars + xls + notes
    svg.append('</svg>')
    html = ['<section>',
            f' <div class="sh"><span class="no">02</span><h2>{nar.get("s02_title", "难度曲线")}</h2>'
            f'<span class="sub">{nar.get("s02_sub", "按原卷顺序 · 纵轴为规则指数 D")}</span></div>',
            "\n".join(svg),
            f' <p class="cap">{nar.get("s02_cap", "")}</p>',
            '</section>']
    return "\n".join(html)


# ---------------- 03 散点 + 雷达 ----------------


def scatter_svg(rows, nar):
    X0, X1, Y0, Y1 = 42, 454, 284, 18
    x = lambda c: X0 + c * (X1 - X0) / 100
    y = lambda h: Y0 - h * (Y0 - Y1) / 100
    out = [f'<rect x="{X0}" y="{Y1}" width="{X1 - X0}" height="{Y0 - Y1}" fill="#FCFAF5"/>']
    for v in (25, 50, 75, 100):
        out.append(f'<line x1="{X0}" x2="{X1}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="#D9D2C4" stroke-dasharray="1 4"/>')
        out.append(f'<line x1="{x(v):.1f}" x2="{x(v):.1f}" y1="{Y1}" y2="{Y0}" stroke="#D9D2C4" stroke-dasharray="1 4"/>')
        out.append(f'<text x="{X0 - 7}" y="{y(v) + 4:.0f}" text-anchor="end" class="ax">{v}</text>')
        out.append(f'<text x="{x(v):.1f}" y="{Y0 + 14}" text-anchor="middle" class="ax">{v}</text>')
    out.append(f'<text x="{(X0 + X1) / 2:.1f}" y="{Y0 + 38}" text-anchor="middle" class="axlab">连续负担 C →</text>')
    out.append(f'<text transform="translate(14,{(Y0 + Y1) / 2:.1f}) rotate(-90)" text-anchor="middle" class="axlab">单步峰值 H →</text>')
    dots = []
    for i, r in enumerate(rows):
        c, h, d = r["cp"]["C"], r["cp"]["H"], r["cp"]["D"]
        rad = 4.4 + 0.42 * (r["cp"]["score"] or 6)
        fill = "#9E3B2E" if d >= 65 else "#3B342B" if d >= 35 else "#B3A996"
        dots.append(f'<g class="dot" data-i="{i}"><circle cx="{x(c):.1f}" cy="{y(h):.1f}" r="{rad:.1f}" '
                    f'fill="{fill}" fill-opacity=".82" stroke="#14120F" stroke-width=".5"/></g>')
    labs = []
    for it in nar.get("s03_labels", []):
        i = it["i"]
        cx, cy = x(rows[i]["cp"]["C"]), y(rows[i]["cp"]["H"])
        if cx > 340:
            labs.append(f'<text x="{cx - 12:.1f}" y="{cy - 4:.1f}" text-anchor="end" class="dotlab">{esc(it["text"])}</text>')
        else:
            labs.append(f'<text x="{cx + 12:.1f}" y="{cy - 4:.1f}" class="dotlab">{esc(it["text"])}</text>')
    return ('<svg viewBox="0 0 470 330" class="chart" role="img" aria-label="单步峰值 H 与连续负担 C 的关系">'
            + "\n".join(out + dots + labs) + '</svg>')


def radar_svg(detail, nar):
    prof = detail["statistics"]["peak_profile"]
    cx, cy, unit = 150.0, 152.0, 52.0
    pt = lambda k, v: (cx + math.sin(math.radians(k * 60)) * unit * v,
                       cy - math.cos(math.radians(k * 60)) * unit * v)
    out = []
    for g in (0.5, 1, 1.5, 2):
        pts = " ".join(f"{pt(k, g)[0]:.1f},{pt(k, g)[1]:.1f}" for k in range(6))
        out.append(f'<polygon points="{pts}" fill="none" stroke="#D9D2C4" stroke-width=".5"/>')
    for k in range(6):
        e = pt(k, 2)
        out.append(f'<line x1="{cx:g}" y1="{cy:g}" x2="{e[0]:.1f}" y2="{e[1]:.1f}" stroke="#D9D2C4" stroke-width=".5"/>')
    poly = " ".join(f"{pt(k, prof[DIMS[k]])[0]:.1f},{pt(k, prof[DIMS[k]])[1]:.1f}" for k in range(6))
    out.append(f'<polygon points="{poly}" fill="#9E3B2E" fill-opacity=".16" stroke="#9E3B2E" stroke-width="1.1"/>')
    for k in range(6):
        px, py = pt(k, prof[DIMS[k]])
        lp = pt(k, 2.42)
        anchor = "middle"
        if k in (1, 2):
            lp = (lp[0] + 6, lp[1])
        if k in (4, 5):
            lp = (lp[0] - 6, lp[1])
        out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.2" fill="#9E3B2E"/>')
        out.append(f'<text x="{lp[0]:.1f}" y="{lp[1]:.1f}" text-anchor="{anchor}" class="rl">{DIM_NAME[DIMS[k]]}</text>')
        out.append(f'<text x="{lp[0]:.1f}" y="{lp[1] + 11:.1f}" text-anchor="{anchor}" class="rv">{prof[DIMS[k]]:.2f}</text>')
    return ('<svg viewBox="0 0 300 300" class="chart" role="img" aria-label="六维峰值画像">'
            + "\n".join(out) + '</svg>')


def relation_block(detail, rows, nar):
    html = ['<section>',
            ' <div class="sh"><span class="no">03</span><h2>难在第一步，还是难在走远</h2>'
            '<span class="sub">横轴连续负担 C · 纵轴单步峰值 H · 面积示分值</span></div>',
            ' <div class="two">',
            '  <div>' + scatter_svg(rows, nar),
            f'<p class="cap">{nar.get("s03_scatter_cap", "")}</p></div>',
            '  <div>' + radar_svg(detail, nar),
            f'<p class="cap">{nar.get("s03_radar_cap", "")}</p></div>',
            ' </div>', '</section>']
    return "\n".join(html)


# ---------------- 04 模块热度 ----------------


def module_block(rows, nar, meta):
    mods = {}
    for i, r in enumerate(rows):
        m = r["ev"].get("module") or meta.get(r["cp"]["id"], {}).get("mod") or "其他"
        d = mods.setdefault(m, {"n": 0, "p": 0, "s": 0, "ds": 0})
        d["n"] += 1
        d["p"] += r["cp"]["score"] or 0
        d["ds"] += r["cp"]["D"]
    order = sorted(mods.items(), key=lambda kv: -kv[1]["ds"] / kv[1]["n"])
    n = len(order)
    h = 30 * n + 18
    out = [f'<svg viewBox="0 0 560 {h}" class="chart" role="img" aria-label="模块平均难度">']
    for i, (m, d) in enumerate(order):
        yy = 10 + 30 * i
        wpx = 240 * (d["ds"] / d["n"]) / 100
        fill = "#14120F" if d["ds"] / d["n"] >= 35 else "#B3A996"
        out.append(f'<text x="0" y="{yy + 8}" class="ml">{esc(m)}</text>')
        out.append(f'<rect x="136" y="{yy}" width="240" height="5" fill="#EFE9DC"/>')
        out.append(f'<rect x="136" y="{yy}" width="{wpx:.1f}" height="5" fill="{fill}"/>')
        out.append(f'<text x="388" y="{yy + 8}" class="mv" text-anchor="start">{fmt1(d["ds"] / d["n"])}</text>')
        meta = f'{d["n"]} 问' + (f' · {int(d["p"])} 分' if d["p"] else '')
        out.append(f'<text x="540" y="{yy + 8}" text-anchor="end" class="md">{meta}</text>')
    out.append('</svg>')
    html = ['<section>',
            f' <div class="sh"><span class="no">04</span><h2>模块热度</h2>'
            f'<span class="sub">{nar.get("s04_sub", "平均规则指数 · 按难度降序")}</span></div>',
            "\n".join(out),
            f' <p class="cap">{nar.get("s04_cap", "")}</p>',
            '</section>']
    return "\n".join(html)


# ---------------- 05 讲评优先级 ----------------


def prio_block(rows, nar, meta):
    cand = sorted(rows, key=lambda r: (-r["cp"]["D"], rows.index(r)))[:6]
    items = []
    for k, r in enumerate(cand, 1):
        cp = r["cp"]
        m = meta.get(cp["id"], {})
        tag = m.get("prio_tag") or r["ev"].get("B_evidence", "")
        risk = m.get("prio_risk") or ""
        q = f'#q{cp["id"].split(".")[0]}'
        items.append(f'<li><span class="idx">{k:02d}</span><div><div class="pt"><b><a href="{q}">'
                     f'{disp(cp["id"])}</a></b>　D {cp["D"]} · B {cp["B"]} · {cp["band"]}'
                     f'{" · %g 分" % cp["score"] if cp["score"] else ""}</div>'
                     f'<div class="pd">{esc(tag)}</div><div class="pj">{esc(risk)}</div></div></li>')
    html = ['<section>',
            ' <div class="sh"><span class="no">05</span><h2>讲评优先级</h2>'
            f'<span class="sub">{nar.get("s05_sub", "按 D 降序取前六 · 附 B 与返工风险")}</span></div>',
            ' <ol class="prio">', "\n".join(items), '</ol>',
            f' <p class="cap">{nar.get("s05_cap", "")}</p>',
            '</section>']
    return "\n".join(html)


# ---------------- 06 逐小问明细 ----------------


def table_block(rows, nar, meta):
    bands = {"基础": 0, "中档": 0, "难题": 0}
    hi = 0
    for r in rows:
        bands[r["cp"]["band"]] += 1
        hi += r["cp"]["B"] >= 2
    filt = (f'<div class="filters"><button class="on" data-f="all">全部 {len(rows)}</button>'
            f'<button data-f="b0">基础 {bands["基础"]}</button>'
            f'<button data-f="b1">中档 {bands["中档"]}</button>'
            f'<button data-f="b2">难题 {bands["难题"]}</button>'
            f'<button data-f="hi">B≥2</button></div>')
    head = ('<thead><tr><th>题</th><th>型</th><th>分</th><th>D</th><th>档</th><th>B</th>'
            '<th>H</th><th>C</th><th>T</th><th>主模块</th><th>关键卡点</th></tr></thead>')
    trs = []
    for i, r in enumerate(rows):
        cp, ev = r["cp"], r["ev"]
        m = meta.get(cp["id"], {})
        t = typ_of(i, m)
        mod = ev.get("module") or m.get("mod") or "—"
        hint = m.get("hint") or ev.get("B_evidence", "")
        sc = cp["score"]
        trs.append(
            f'<tr class="row" data-i="{i}"><td class="qid"><a class="qlink" href="#q{cp["id"].split(".")[0]}">'
            f'{disp(cp["id"])}</a></td><td>{esc(t)}</td><td class="num">{"%g" % sc if sc else "—"}</td>'
            f'<td class="num d"><span class="dval">{cp["D"]}</span></td>'
            f'<td><span class="band {BAND_CLS[cp["band"]]}">{cp["band"]}</span></td>'
            f'<td class="num">{cp["B"]}</td><td class="num">{cp["H"]}</td><td class="num">{cp["C"]}</td>'
            f'<td class="num">{cp["T"]}</td><td class="mod">{esc(mod)}</td><td class="hint">{esc(hint)}</td></tr>')
        s_by_id = {s["id"]: s["s"] for s in cp["step_scores"]}
        steps = []
        for s in ev["steps"]:
            dims = " ".join(f"{k}{s['dimensions'][k]}" for k in DIMS if s["dimensions"][k])
            steps.append(f'<tr><td class="s1">{s["id"]}</td><td class="s2">{esc(s["action"])}</td>'
                         f'<td class="num">{s_by_id[s["id"]]:.2f}</td><td class="dim">{dims}</td></tr>')
        trs.append(
            f'<tr class="detail" data-i="{i}"><td colspan="11"><div class="dwrap">'
            f'<div class="dhead">{esc(ev.get("question", ""))}　答案：{esc(ev.get("answer", ""))}</div>'
            '<table class="steps"><thead><tr><th>步</th><th>数学动作</th><th>s</th>'
            '<th>六维（非零项）</th></tr></thead><tbody>' + "".join(steps) + '</tbody></table></div></td></tr>')
    html = ['<section>',
            ' <div class="sh"><span class="no">06</span><h2>逐小问明细</h2>'
            f'<span class="sub">{nar.get("s06_sub", "题号可跳本页对应一题 · 点击行展开步骤与六维")}</span></div>',
            ' ' + filt,
            ' <div class="tbox"><table id="t">' + head,
            ' <tbody>' + "\n".join(trs) + '</tbody></table></div>',
            '</section>']
    return "\n".join(html)


# ---------------- foot + script ----------------


def foot_block(detail, rows, nar):
    st = detail["statistics"]
    nstep = sum(len(r["ev"]["steps"]) for r in rows)
    note = nar.get("points_note")
    if all(r["cp"]["score"] for r in rows):
        data = (f"数据：评分明细 {len(rows)} 单元 / {nstep} 步 / {int(st['known_points'])} 分，"
                f"覆盖率 {st['coverage'] * 100:.0f}%。")
        if note:
            data = (f"数据：评分明细 {len(rows)} 单元 / {nstep} 步 / {int(st['known_points'])} 分；{note}。")
    else:
        data = (f"数据：评分明细 {len(rows)} 单元 / {nstep} 步；原卷未标逐小问分值，"
                "故只报等权统计，不做分值加权。")
    txt = ("口径说明：D=round(0.45H+0.35C+0.20T)，H=round(100·max s)，C=round[100(1−e^(−Σe/3))]，"
           "T=10Σt；六维各 0–2，s 按 0.20K/0.25R/0.15A/0.15V/0.15P/0.10I 加权。权重与阈值未经实测校准，"
           "D=70 不代表 70% 学生做错。B 为小问层独立结构判断，不并入 D。" + data)
    extra = nar.get("foot", "")
    return f'<div class="foot">{txt}{extra}</div><div class="tip" id="tip"></div>'


SCRIPT_JS = """
<script>(function(){
const Q=__Q__;
const tip=document.getElementById('tip');
function show(e,i){const q=Q[i];tip.innerHTML='<b>'+q.id+'</b>　D '+q.D+' · '+q.band+'<br>'+q.question+'<br>B '+q.B+' · H '+q.H+' · C '+q.C+' · T '+q.T;
tip.style.opacity=1;tip.style.left=Math.min(e.clientX+14,innerWidth-280)+'px';tip.style.top=(e.clientY+16)+'px';}
function hide(){tip.style.opacity=0;}
document.querySelectorAll('.bar,.dot').forEach(g=>{g.addEventListener('mouseenter',e=>show(e,+g.dataset.i));g.addEventListener('mousemove',e=>show(e,+g.dataset.i));g.addEventListener('mouseleave',hide);});
const rows=[...document.querySelectorAll('tr.row')],det=[...document.querySelectorAll('tr.detail')];
const dOf=i=>det.find(x=>x.dataset.i===i);
rows.forEach(r=>r.addEventListener('click',()=>{dOf(r.dataset.i).classList.toggle('open');}));
const btns=[...document.querySelectorAll('.filters button')];
btns.forEach(b=>b.addEventListener('click',()=>{btns.forEach(x=>x.classList.remove('on'));b.classList.add('on');
 const f=b.dataset.f;
 rows.forEach(r=>{const q=Q[+r.dataset.i];let ok=f==='all'||(f==='hi'?q.B>=2:q.band===(f==='b0'?'基础':f==='b1'?'中档':'难题'));
 r.style.display=ok?'':'none';dOf(r.dataset.i).classList.toggle('open',false);
 if(!ok)dOf(r.dataset.i).style.display='none';else dOf(r.dataset.i).style.display='';});}));
document.querySelectorAll('.bar,.dot').forEach(g=>{g.style.cursor='pointer';g.addEventListener('click',()=>{const q=Q[+g.dataset.i];location.href='#q'+q.id.split('.')[0];});});
})();</script>
"""


def script_block(rows):
    q = [{"id": r["cp"]["id"], "D": r["cp"]["D"], "band": r["cp"]["band"], "B": r["cp"]["B"],
          "H": r["cp"]["H"], "C": r["cp"]["C"], "T": r["cp"]["T"],
          "question": r["ev"].get("question", "")} for r in rows]
    return SCRIPT_JS.replace("__Q__", json.dumps(q, ensure_ascii=False))


def build(detail, rows, nar):
    meta = {k: v for k, v in nar.get("qmeta", {}).items()}
    groups = build_groups(rows, meta)
    kp = int(detail["statistics"]["known_points"])
    kicker = nar.get("kicker") or (f"{len(rows)} 个可独立给分单元 · {kp} 分 · HCT-rules-v1.1" if kp
                                   else f"{len(rows)} 个可独立给分单元 · 原卷未标逐题分值 · HCT-rules-v1.1")
    big = detail["statistics"]["whole_paper_weighted_mean"]
    if big is None:
        big = detail["statistics"]["mean"]
        label = nar.get("hero_label", "等权规则指数 · 各小问 1 票")
    else:
        label = nar.get("hero_label", "分值加权规则指数 · 全卷 150 分")
    parts = [f'<p>{nar.get("appendix_lead", LEAD)}</p>',
             CSS,
             '<div class="dx" id="tx">',
             f'<div class="kicker">{kicker}</div>',
             f'<div class="hero"><div class="big">{fmt1(big)}<span>{label}</span></div>',
             f' <p>{nar.get("hero_p", "")}</p></div>',
             stats_block(detail, rows, nar),
             curve_block(detail, rows, nar, groups),
             relation_block(detail, rows, nar),
             module_block(rows, nar, meta),
             prio_block(rows, nar, meta),
             table_block(rows, nar, meta),
             foot_block(detail, rows, nar),
             script_block(rows),
             '</div>']
    return "\n".join(parts)


# ---------------- 注入 ----------------


def inject(fragment, page_path):
    page = Path(page_path)
    s = page.read_text(encoding="utf-8")
    a = s.find('<h2 id="appendix">')
    if a < 0:
        sys.exit(f"{page} 没有 appendix 小节")
    if "<!--dx:begin-->" in s:
        b = s.index("<!--dx:begin-->")
        e = s.index("<!--dx:end-->") + len("<!--dx:end-->")
        s = s[:b] + fragment + s[e:]
    else:
        e = s.find("\n</section>", a)
        if e < 0:
            sys.exit(f"{page} appendix 未闭合")
        s = s[:e + 1] + fragment + "\n" + s[e + 1:]
    page.write_text(s, encoding="utf-8")


# ---------------- 事实表 / 数字核对 ----------------


def facts(detail, rows):
    st = detail["statistics"]
    out = [f"# {detail['paper_id']}  ·  {len(rows)} 单元 · 等权均值 {fmt1(st['mean'])} · "
           f"中位数 {st['median']:g} · 标准差 {fmt1(st['population_sd'])} · "
           f"分值加权 {st['whole_paper_weighted_mean'] and fmt1(st['whole_paper_weighted_mean']) or '不适用'}"]
    out.append("id\t分\t型\t模块\tH\tC\tT\tD\t档\tB\t关键卡点\t题目")
    for i, r in enumerate(rows):
        cp, ev = r["cp"], r["ev"]
        out.append("\t".join(str(x) for x in (cp["id"], cp["score"], typ_of(i, {}), ev.get("module", ""),
                                              cp["H"], cp["C"], cp["T"], cp["D"], cp["band"], cp["B"],
                                              ev.get("B_evidence", ""), ev.get("question", ""))))
    peaks = st["peak_profile"]
    out.append("六维峰值：" + " · ".join(f"{DIM_NAME[k]} {peaks[k]:.2f}" for k in DIMS))
    out.append("区间：" + "、".join(f"{b} {st['bands'][b]}" for b in ("基础", "中档", "难题")))
    print("\n".join(out))


def lint(rows, nar):
    allowed = {k: {r["cp"][k] for r in rows} for k in ("D", "H", "C", "T", "B")}
    bad = []
    for field in ("hero_p", "s01_insight", "s02_cap", "s03_scatter_cap", "s03_radar_cap", "s04_cap", "s05_cap"):
        for m in re.finditer(r"\b([DHCTB])\s*(\d{1,3})\b", nar.get(field, "")):
            if int(m.group(2)) not in allowed[m.group(1)]:
                bad.append(f"{field}: {m.group(0)} 不在本卷取值集合内")
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("facts", "build"))
    ap.add_argument("--detail", required=True)
    ap.add_argument("--narrative")
    ap.add_argument("--out")
    ap.add_argument("--inject")
    args = ap.parse_args()
    detail, rows, nar = load(args.detail, args.narrative)
    if args.cmd == "facts":
        facts(detail, rows)
        return
    if not args.narrative or not args.out:
        sys.exit("build 需要 --narrative 与 --out")
    bad = lint(rows, nar)
    if bad:
        sys.exit("叙述稿数字与本卷评分不一致：\n" + "\n".join(bad))
    frag = build(detail, rows, nar)
    Path(args.out).write_text("<!--dx:begin-->\n" + frag + "\n<!--dx:end-->", encoding="utf-8")
    if args.inject:
        inject(Path(args.out).read_text(encoding="utf-8"), args.inject)
    print(f"ok: {args.out}" + (f" -> {args.inject}" if args.inject else ""))


if __name__ == "__main__":
    main()
