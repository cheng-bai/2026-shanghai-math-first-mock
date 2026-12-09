# 六维透视（dx 区块）制作说明

目标：给 `2027-mock/<卷>-first.html` 底部的 `<section class="wrap directory appendix" id="appendix">` 追加一个
`<div class="dx" id="tx">` 区块（口径 HCT-rules-v1.1），与已上线的 `2027-mock/huangpu-first.html` 同版式、同信息量。

## 0. 已定型的工具链（不要改写）

| 用途 | 路径 |
| --- | --- |
| 评分规则全文 | `/Users/thj/.config/magpie/library/skills/question-difficulty-analysis/references/完整工作规则.md` |
| 交付数据约定 | `.../references/交付数据约定.md` |
| B 判定 | `.../references/B判定与使用.md` |
| 正式导出（校验 + 三件套） | `/Users/thj/.config/magpie/library/skills/question-difficulty-analysis/scripts/export_report.py` |
| 版式渲染 + 注入 | `2027-mock/_analysis/_dx/build_dx.py` |
| 版式 CSS（勿改） | `2027-mock/_analysis/_dx/dx.css` |
| 基准成品 | `2027-mock/huangpu-first.html` 中 `<div class="dx" id="tx">` |
| 基准输入样例 | `2027-mock/_analysis/huangpu/input.json` |
| 基准数值表 | `python3 2027-mock/_analysis/_dx/build_dx.py facts --detail 2027-mock/_analysis/huangpu/评分明细.json` |

`build_dx.py` 只做「评分结果 → 版式」的确定性渲染；**数学判断、步骤划分、六维证据、卡点与讲评文字由你写**。

## 1. 流程

```sh
cd /Users/thj/.gemini/antigravity/scratch/2026-shanghai-math-first-mock

# ① 建 2027-mock/_analysis/<卷>/input.json（字段见 §2）
python3 /Users/thj/.config/magpie/library/skills/question-difficulty-analysis/scripts/export_report.py \
  2027-mock/_analysis/<卷>/input.json --out 2027-mock/_analysis/<卷>/run
#   ↑ --out 必须是新目录（已存在会拒绝）；输出 评分明细.json / 逐小问评分.csv / 步骤类型词典.json

# ② 读事实表，据此写 narrative.json
python3 2027-mock/_analysis/_dx/build_dx.py facts --detail 2027-mock/_analysis/<卷>/run/评分明细.json

# ③ 渲染并注入原卷页
python3 2027-mock/_analysis/_dx/build_dx.py build \
  --detail 2027-mock/_analysis/<卷>/run/评分明细.json \
  --narrative 2027-mock/_analysis/<卷>/narrative.json \
  --out 2027-mock/_analysis/<卷>/dx.html --inject 2027-mock/<卷>-first.html
```

注入是幂等的：片段包在 `<!--dx:begin-->` / `<!--dx:end-->` 之间，重复执行会原位替换，不会重复追加。
如果页面里还没有区块，插入点就是 appendix 小节闭合的 `</section>` 之前。

## 2. input.json（scope=paper）

顶层：`analysis_id`（如 `PUTUO-2027-MOCK1-HCT-01`）、`paper_id`、`scope:"paper"`、`source`（原卷名 + 解析对照物，**不要写站内署名行**）、
`algorithm:"HCT-rules-v1.1"`、`parameter_version:"default-v1.1"`、`dictionary_version`（如 `pt-temp-2026-12-09`）、
`parameters`（照抄基准文件，引擎是固定规则，改参数会被拒绝）、`questions`、`step_types`、`expected_question_ids`、`inventory_source`。

每问（除 pending）必须：

- `id`：`1`…`21`，解答题按小问拆成 `17.1`、`17.2`…（与基准一致，**29/30/28 个单元**，逐卷见 §5）
- `score`：原卷标注的该小问分值；原卷未标 → `null`（不得臆造、不得均分伪造）
- `question`：一句话概括该小问要算什么（会进 tooltip 与明细表）
- `answer`：答案（简短，可带 LaTeX 原文）
- `module`：唯一主模块（三角／函数／数列／立体几何／空间向量／解析几何／概率／统计／计数／集合／不等式／复数…）
- `steps`：每个以「得到一个有意义的中间结论」为单位，1—4 步。每步含 `id`（S1…）、`input`、`action`（写清数学动作）、
  `output`、`type_id`（引用 `step_types`）、`dependencies`（前置步骤 id，可为空）、`phase_id`、
  `dimensions`（K/R/A/V/P/I 各 0–2）、`dimension_evidence`（**六个键都必须有非空、可指认的数学依据**）、`source_ref`（如「第16题解析第2步」）
- `t`：五项 0/1/2 与 `T_evidence`：五项分别对「正确入口隐蔽程度／多个看似合理但无效入口／错误多久后暴露／回退范围／端点与退化遗漏」，
  每条写「可能的错误动作 → 何时发现 → 要回退或补查什么」。证据不足记未知，不要凑 0。
- `B`（0–3）与 `B_evidence`：题面信号 + 必须跨越的那一步 + 步骤定位；已对照解析写的入口分析要点明「回顾性」。
- `branches`：主解法必须全部完成的终端情形数，无分类填 0。
- `goal_phases`：覆盖该问全部步骤，每个 step 的 `phase_id` 与成员关系一致（导出程序会校验）。
- `source_ref`、`verification_status:"已核验"`、`solution_basis`（主解法依据）。

`step_types` 每条含 `id`、`name`、`definition`、`include`、`exclude`、`aliases`、`status`（本次可写「本次临时词典」）。

## 3. narrative.json（讲评文字，唯一需要你写的版式输入）

| 字段 | 说明 |
| --- | --- |
| `hero_p` | 首屏判断段（HTML 可用 `<b>`；末尾附 `<br><span class="hintx">点任意题号或柱子，可直接跳到本页对应一题。</span>`） |
| `s01_insight` | 接在自动生成的占比句之后，讲难度重心落在哪、哪几问是分水岭。**不要重复数字**，数字由程序生成 |
| `s02_title` / `s02_sub` | 可省略，默认「难度曲线」「按原卷顺序 · 纵轴为规则指数 D」 |
| `s02_cap` | 按题序读曲线：几处高点、几段平台、哪些位置突增/回落。**数字必须与事实表一致** |
| `s02_notes` | 图上标注：`[{"i": 序号0起, "text": "三到六字"}]`，2–5 条，指向真正的高点或陷阱 |
| `s03_scatter_cap` | 读「H 高但 C 短＝单点突破，H 与 C 都高＝既要巧又要走远」，必须点名题号 |
| `s03_labels` | 散点标注：`[{"i": 序号, "text": "16 · 21(3)"}]`，3–6 个 |
| `s03_radar_cap` | 六维峰值画像：哪两维是支柱、哪维最轻，由此说这套卷「吃翻译还是吃算力」 |
| `s04_sub` | 可省略 |
| `s04_cap` | 模块热度解读：小样本模块虚高要点明，不要把小问数当权重 |
| `s05_cap` | B 与 D 的关系：B=3 的问属于哪一类门槛 |
| `foot` | 附加数据说明（无星级、无逐题分值时写在这里） |
| `qmeta` | `"17.1": {"type":"解答","mod":"立体几何","hint":"…","prio_tag":"①…","prio_risk":"…"}`。`hint` 进明细表「关键卡点」，`prio_tag`/`prio_risk` 进讲评优先级前六条 |

写作要求：每段必须落到具体题号与具体步骤；禁止「体现…思想」「夯实基础」「综合性强」这类空话；
禁止出现答案/解析的来源署名行；不要写「本文」「笔者」。

## 4. 程序会做的自动核对

- `build` 前会 lint 叙述稿里的 `D/H/C/T/B 数字`：任何不在本卷取值集合里的数字直接报错退出。
- 版式里的 KPI、占比、曲线、散点、雷达、模块条、明细表、foot 数据全部由评分结果生成，不需要手写数字。

## 5. 各卷数据前提（先确认再动手）

| 卷 | 单元 | 逐小问分值 | 题面星级 |
| --- | --- | --- | --- |
| 崇明 chongming | 29（17(2) 18(2) 19(3) 20(3) 21(3)） | 有 | **无**（不要写星级对比，可说明规则分与星级无关） |
| 嘉定 jiading | 28（17(2) 18(2) 19(2) 20(3) 21(3)） | **无**（score=null，全卷只报等权） | **无** |
| 长宁 changning | 30（17(3) 18(2) 19(2) 20(3) 21(3)） | 有 | 有 |
| 普陀 putuo | 29（17(2) 18(2) 19(3) 20(3) 21(3)） | **无**（score=null，等权） | 有 |
| 浦东 pudong | 29（17(2) 18(2) 19(3) 20(3) 21(3)） | 有 | 有 |

分值未标的卷：`kicker` 会自动写「原卷未标逐题分值」，`hero` 自动改「等权规则指数 · 各小问 1 票」，
此时 `foot` 要补一句「原卷未标逐小问分值，故不做分值加权；如需分值加权需先补官方配分」。

## 6. 不要做的事

- 不改 `2027-mock/*.html` 里 appendix 之外的内容；不新建独立页/外链页。
- 不改 `2027-mock/huangpu-first.html` 与 `_dx/` 下的工具（有 bug 就在回报里说明，不要自行改版式）。
- 不动 `git`（不 commit、不 push），由主控统一提交。
- 不覆盖已存在的 `run/` 目录。

## 6. 六区横向比较（index.html 的 cx 区块）

`2027-mock/index.html` 的「难度透视」板块里另有一块 `#cmp`（标记 `<!--cx:begin-->` / `<!--cx:end-->`），
由 `build_compare.py` 从六卷评分明细复算后注入，幂等：

```sh
python3 2027-mock/_analysis/_dx/build_compare.py facts                      # 六卷事实表
python3 2027-mock/_analysis/_dx/build_compare.py build --inject 2027-mock/index.html
```

口径：主轴只用六卷齐全的等权规则均值；分值加权仅四卷有，只作右侧旁注，不与主轴同刻度；
嘉定、普陀未标逐题分值，档位分值维度留空并注明；星级只从四卷题面解析，崇明、嘉定排除并说明。
数据源固定为 `_analysis/huangpu/评分明细.json` 与 `_analysis/<卷>/run/`（普陀 `run2/`），**不要手填数字**。
改文案的位置（全部在 `block()` 里）：
- 开头结论 `verdict`、读图三步 `howto`、结尾 `reads` 都写成 f-string，数字从 `facts` 取，不手填；
- 各区在主轴旁的形状标签在 `tag_tpl` 里按 key 取字段拼（≤12 字），换卷名或改说法只动这里；
- 03 六个能力维度、04 命题方星级都是 `<details>`，默认收起，靠 CSS 的 `.fold .op:before` 出「＋ 展开 / － 收起」，不加 JS。
嘉定配分：原卷未印逐小问分值，由 `2027-mock/_analysis/jiading/assign_points.py` 按上海一模标准
（填空 4/5、选择 4/5、解答 14 与 18，按实有小问数取 6+8 或 4+6+8）补齐并断言总分 150，写回
`run/评分明细.json` 与 `input.json`；写完再 `build_dx.py --inject jiading-first.html`，
`build_compare.py build --inject 2027-mock/index.html`。普陀仍无分值，不推算。
