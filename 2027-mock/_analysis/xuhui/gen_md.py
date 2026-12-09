#!/usr/bin/env python3
"""从站点 xuhui-first.html 生成双版成品 MD（教师版含答案解析，学生版不含）。"""
import re, html
from pathlib import Path

SITE = Path("/Users/thj/Documents/ChatGPT/学校试卷数据库项目/outputs/2026一模分类汇编-公开网站/2027-mock/xuhui-first.html")
OUT = Path("/Users/thj/Documents/数学/ai 处理的成品/2026-12-09-徐汇2027高三一模数学-图文精解双版")

src = SITE.read_text(encoding="utf-8")

def conv_inline(frag: str) -> str:
    frag = re.sub(r'<h4[^>]*>(.*?)</h4>', r'\n**\1**\n', frag, flags=re.S)
    frag = re.sub(r'<strong>(.*?)</strong>', r'**\1**', frag, flags=re.S)
    frag = re.sub(r'<br\s*/?>', '\n', frag)
    frag = re.sub(r'<p[^>]*>', '\n', frag)
    frag = re.sub(r'</p>', '\n', frag)
    frag = re.sub(r'<li>(.*?)</li>', r'\n- \1', frag, flags=re.S)
    frag = re.sub(r'<[^>]+>', '', frag)
    frag = html.unescape(frag)
    frag = re.sub(r'[ \t]+', ' ', frag)
    frag = re.sub(r'\n{3,}', '\n\n', frag)
    return frag.strip()

def md_table(tbl: str) -> str:
    rows = re.findall(r'<tr>(.*?)</tr>', tbl, flags=re.S)
    out = []
    for r in rows:
        cells = re.findall(r'<t[hd][^>]*>(.*?)</t[hd]>', r, flags=re.S)
        cells = [conv_inline(c) for c in cells]
        out.append("| " + " | ".join(cells) + " |")
    if out:
        ncol = out[0].count("|") - 1
        out.insert(1, "|" + "---|" * ncol)
    return "\n".join(out)

def conv_frag(frag: str) -> str:
    # 数据表 → Markdown 表
    frag = re.sub(r'<figure class="tbl-wrap"><table class="score-table">(.*?)</table></figure>',
                  lambda m: "\n" + md_table(m.group(1)) + "\n", frag, flags=re.S)
    # 茎叶图表格 → 图注
    frag = re.sub(r'<figure class="fig"><table class="stem-leaf".*?<figcaption>(.*?)</figcaption></figure>',
                  lambda m: f'\n（{m.group(1)}）\n', frag, flags=re.S)
    frag = re.sub(r'<span class="math display">(.*?)</span>', r'\n$$\1$$\n', frag, flags=re.S)
    frag = re.sub(r'<span class="math inline">(.*?)</span>', lambda m: '$' + m.group(1) + '$', frag, flags=re.S)
    frag = re.sub(r'<figure[^>]*>\s*<img[^>]*src="([^"]+)"[^>]*>\s*(<figcaption>(.*?)</figcaption>)?\s*</figure>',
                  lambda m: f'\n![{m.group(3) or "配图"}](assets/{Path(m.group(1)).name})\n', frag, flags=re.S)
    opts = re.findall(r'<li>(.*?)</li>', frag, flags=re.S)
    if opts:
        frag = re.sub(r'<div class="options".*?</div>', '', frag, flags=re.S)
        opt_lines = "\n".join("- " + conv_inline(o).strip() for o in opts)
        frag = frag + "\n" + opt_lines + "\n"
    return conv_inline(frag)

arts = re.findall(r'<article class="question" id="q(\d+)"(.*?)</article>', src, flags=re.S)
items = []
for n, body in arts:
    n = int(n)
    kn = re.search(r'<p class="knowledge"><strong>考点</strong>：(.*?) ｜ <strong>难度</strong>：(.*?)</p>', body)
    kp, star = (kn.group(1).strip(), kn.group(2).strip()) if kn else ("", "")
    stem = re.search(r'<div class="stem">(.*?)</div>\s*<div class="answer">', body, flags=re.S).group(1)
    # 去掉题干里的题号标题与考点行
    stem = re.sub(r'<h3[^>]*>.*?</h3>', '', stem, flags=re.S)
    stem = re.sub(r'<p class="knowledge">.*?</p>', '', stem, flags=re.S)
    ans = re.search(r'<div class="answer">(.*?)</div>\s*<div class="solution">', body, flags=re.S)
    sol = re.search(r'<div class="solution">(.*?)</div>\s*$', body.strip(), flags=re.S)
    ans_txt = conv_frag(ans.group(1)) if ans else ""
    sol_txt = conv_frag(sol.group(1)) if sol else ""
    ans_txt = re.sub(r'^\*\*答案\*\*\s*', '', ans_txt).strip()
    sol_txt = re.sub(r'^\*\*解析\*\*\s*', '', sol_txt).strip()
    items.append(dict(n=n, kp=kp, star=star, stem=conv_frag(stem), ans=ans_txt, sol=sol_txt))

items.sort(key=lambda x: x["n"])

SECTIONS = [
    ("一、填空题（本大题共有 12 题，满分 54 分，第 1–6 题每题 4 分，第 7–12 题每题 5 分）", range(1, 13)),
    ("二、选择题（本大题共有 4 题，满分 18 分，第 13–14 题每题 4 分，第 15–16 题每题 5 分）", range(13, 17)),
    ("三、解答题（本大题共有 5 题，满分 78 分）", range(17, 22)),
]

def render(teacher: bool) -> str:
    L = ["# 2027 届徐汇区高三数学一模" + (" · 教师讲评版" if teacher else " · 学生版"),
         "",
         "> **来源**：参考答案及评分标准由公众号「轩轩不聊数学聊人生」提供，部分题目仅供参考；解析与配图为本站整理。",
         "", "---"]
    for title, rng in SECTIONS:
        L += ["", f"## {title}"]
        for it in items:
            if it["n"] not in rng:
                continue
            L += ["", f"### {it['n']}.",
                  f"**考点**：{it['kp']} ｜ **难度**：{it['star']}", "", it["stem"]]
            if teacher:
                L += ["", "<!-- teacher:start -->",
                      f"**【答案】** {it['ans']}", "", "**【解析】**", it["sol"],
                      "<!-- teacher:end -->"]
    L.append("")
    return "\n".join(L)

(OUT / "徐汇2027一模数学-教师版.md").write_text(render(True), encoding="utf-8")
(OUT / "徐汇2027一模数学-学生版.md").write_text(render(False), encoding="utf-8")
print("items:", len(items))
for it in items:
    print(it["n"], "| ans:", it["ans"][:28], "| sol len:", len(it["sol"]))
