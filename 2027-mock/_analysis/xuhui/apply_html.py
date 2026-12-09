#!/usr/bin/env python3
"""把考点/难度行、下载区、来源注记、题干校正写入 xuhui-first.html（幂等）。"""
import re
from pathlib import Path

PAGE = Path("/Users/thj/Documents/ChatGPT/学校试卷数据库项目/outputs/2026一模分类汇编-公开网站/2027-mock/xuhui-first.html")
s = PAGE.read_text(encoding="utf-8")

# 1) 下载区：补教师版链接（幂等）
if "xuhui-first-teacher.pdf" not in s:
    s = s.replace(
        '<a href="downloads/xuhui-first-student.pdf" download="2027届徐汇区高三一模数学-学生版.pdf">下载学生版 PDF</a>',
        '<a href="downloads/xuhui-first-student.pdf" download="2027届徐汇区高三一模数学-学生版.pdf">下载学生版 PDF</a>\n'
        '      <a href="downloads/xuhui-first-teacher.pdf" download="2027届徐汇区高三一模数学-教师讲评版·全卷详解.pdf">下载教师版 PDF</a>'
    )

# 2) 头部来源注记（幂等）
if "src-note" not in s:
    s = s.replace(
        '<h1>2027 届徐汇区高三数学一模</h1>',
        '<h1>2027 届徐汇区高三数学一模</h1>\n'
        '    <p class="src-note">参考答案及评分标准由公众号「轩轩不聊数学聊人生」提供，部分题目仅供参考。</p>'
    )
    # 样式
    s = s.replace(
        ".fig-img{display:block;max-width:420px;width:100%;height:auto;margin:0 auto}",
        ".fig-img{display:block;max-width:420px;width:100%;height:auto;margin:0 auto}\n"
        ".src-note{margin:.35em 0 0;font-size:.88em;color:#6E675C}\n"
        ".stem .knowledge{font-size:.92em;line-height:1.6;color:var(--muted);margin-bottom:.4em}"
    )

# 3) 每题考点 / 难度行
KN = {
 "1": ("等差数列的通项与中项", "★☆☆☆☆"),
 "2": ("同角三角关系与二倍角公式", "★☆☆☆☆"),
 "3": ("独立事件的概率乘法公式", "★☆☆☆☆"),
 "4": ("集合的补集、交集与分式不等式", "★☆☆☆☆"),
 "5": ("导数的实际意义（瞬时变化率）", "★☆☆☆☆"),
 "6": ("二项展开式的指定项系数", "★☆☆☆☆"),
 "7": ("三棱锥体积与等积变换", "★★☆☆☆"),
 "8": ("偶函数、分段函数零点与参数范围", "★★★☆☆"),
 "9": ("抛物线与等腰直角三角形的向量关系", "★★★☆☆"),
 "10": ("复数模的几何意义与恒成立问题", "★★★★☆"),
 "11": ("球面距离与解三角形的实际应用", "★★★☆☆"),
 "12": ("正多边形向量与组合计数", "★★★★☆"),
 "13": ("统计基本概念（总体、个体、样本、样本容量）", "★☆☆☆☆"),
 "14": ("等比数列与充分必要条件的判断", "★★☆☆☆"),
 "15": ("正方体外旋转变换的轨迹与圆心角", "★★★☆☆"),
 "16": ("点集上的正三角形与正方形双命题判断", "★★★★☆"),
 "17": ("茎叶图、百分位数、均值与方差", "★★☆☆☆"),
 "18": ("三角函数图像、交点个数与参数范围", "★★★☆☆"),
 "19": ("正三棱柱的面面垂直与线面角", "★★★☆☆"),
 "20": ("含绝对值曲线、向量条件与面积最值", "★★★★☆"),
 "21": ("新定义“单调对”与单调性证明", "★★★★★"),
}
for n, (kp, star) in KN.items():
    pat = re.compile(r'(<h3 id="qt' + n + r'">第' + n + r'题</h3>)')
    if "qt" + n + '"' in s and f'knowledge' not in s.split(f'id="qt{n}"')[1].split("</article>")[0]:
        s = pat.sub(
            r'\1\n<p class="knowledge"><strong>考点</strong>：' + kp +
            r' ｜ <strong>难度</strong>：' + star + r'</p>', s, count=1)

# 4) Q17 去重：删除重复的百分位数句子
dup = ('<p>因为 <span class="math inline">5\\times75\\%=3.75</span>，所以取甲的第 <span class="math inline">4</span> 个成绩，得第 <span class="math inline">75</span> 百分位数为 <span class="math inline">99</span>。</p>\n'
       '<p>因为 <span class="math inline">5\\times75\\%=3.75</span>，所以取甲的第 <span class="math inline">4</span> 个成绩，得第 <span class="math inline">75</span> 百分位数为 <span class="math inline">99</span>。</p>')
single = ('<p>因为 <span class="math inline">5\\times75\\%=3.75</span>，所以取甲的第 <span class="math inline">4</span> 个成绩，得第 <span class="math inline">75</span> 百分位数为 <span class="math inline">99</span>。</p>')
if dup in s:
    s = s.replace(dup, single)

# 5) Q18 题干补 (A>0, ω>0)
old18 = '其中 <span class="math inline">f(x)=A\\sin\\left(\\omega x+\\dfrac{\\pi}{6}\\right)</span>。'
new18 = ('其中 <span class="math inline">f(x)=A\\sin\\left(\\omega x+\\dfrac{\\pi}{6}\\right)</span>'
         '（<span class="math inline">A&gt;0</span>，<span class="math inline">\\omega&gt;0</span>）。')
if old18 in s:
    s = s.replace(old18, new18)

PAGE.write_text(s, encoding="utf-8")
print("html patched; knowledge lines:", s.count('class="knowledge"'))
