# 上海数学 · 分类汇编

阅读站：<https://cheng-bai.github.io/2026-shanghai-math-first-mock/>

首页列出各区试卷、FY27 来源卷和各届专题。网页阅读统一进入教师版（答案／解析可展开折叠）；学生版不再作为站内阅读入口，需要练习卷时在教师页选择「下载学生版 PDF」（含作答区、无解析）。各分组默认收起，展开后直达正文；搜索自动展开命中分组。阅读目录更新后运行 `python3 build-home-catalog.py` 同步静态首页，提交前用 `npm run check`。关闭 JavaScript 后仍可展开目录、使用直链，只有搜索需要 JavaScript。

「按区查卷」把同一区的各届一模、二模放在一起，用同一套试卷目录生成；可分享具体区的首页链接（如 `#district-普陀区`），无需 JavaScript。

「一模答题自查表」提供 [网页预览](answer-check/index.html) 和 [A4 横向打印 PDF](answer-check/上海高三一模数学-答题自查表.pdf)。2025、2026 届各一页，一卷一行，按上海高考题型排列第 1–21 题，供学生在纸上标记对错。站内保留静态成品，不依赖构建脚本或原始试卷。

首页搜索框和定位工具栏使用 Glisse。修改 `catalog-tools.jsx` 后运行 `npm ci`、`npm run build:home`，并提交生成的 `assets/catalog-tools.js`；`npm run check:home` 检查脚本与静态目录。GitHub Pages 直接提供成品，无须运行 Node.js，也不从 CDN 拉取首页依赖。

## 专题汇编

[高考真题分类汇编](collections/gaokao/index.html)保留章节、搜题、题图和迁移变式；[区模第 21 题专题汇编](collections/district-q21/index.html)的来源链接可跳至站内整卷的第 21 题。两者的阅读子页均可返回总首页的「专题汇编」。高考汇编的 Markdown 原件不随站点发布，来源以文字保留。

`python3 import-collections.py "$gaokao_reader" "$district_reader_html"` 从两个阅读成品更新站内快照。提交前用 `python3 import-collections.py --check` 检查子页回链、题图、字体及站内锚点。

[上海高考数学真题试卷库](collections/gaokao-papers/index.html)收录 2017—2026 年春考、秋考各 10 套，共 420 题，保留按年份、考次筛选及做题／讲评切换。[上海高考数学·压轴十年](collections/finale/index.html)收录同期 60 道压轴题，使用[独立 Vercel 公开版](https://sh-gaokao-math-finale.vercel.app/)快照，和本地 KaTeX 全量图解审阅版分开。两项均可返回总首页的「专题汇编」。

运行 `python3 import-collections.py --papers "$paper_library_site" --finale "$public_finale_html"` 更新新增模块。整卷库只导入 21 张阅读页及其引用的资源，本地来源保留为文字，不发布源稿和含本机路径的清单。此次压轴公开源的 SHA-256 为 `a87b7ba4f67fa2c9816dbeb334d8b96cbb4f7e9f292919c27638303e1cb573f4`。

## 2024 届一模、二模

一模、二模各 16 区，首页只链到教师版阅读页（标注「OCR 待校」）。教师版保留原稿的随题解析或卷末答案，可折叠展开；学生练习改从教师页下载学生版 PDF。嘉定二模第 12 题已据原卷补录，浦东二模的独立解析归入同卷。此批未经完整数学审校，不作为正式下发稿。

使用 Python 3、Pandoc、Node.js 和站内 KaTeX 重新生成。`source_root` 是包含 `2024届一模`、`2024届二模` 的源稿根目录；`review_data` 是包含 `patches.json` 和 15 区答案锚点的校订目录。源稿与校订输入未随站点提交，浏览成品不需要这些文件。

```sh
python3 import-2024-papers.py "$source_root" --review-data "$review_data"
python3 build-home-catalog.py
python3 import-2024-papers.py "$source_root" --review-data "$review_data" --check
python3 build-home-catalog.py --check
```

`2024届模卷/sources.json` 锁定源文件指纹与切分行号；`2024届模卷/review.json` 记录识别和渲染待核项。重建不写入源稿，也不生成新的 PDF 或专题分类。

题目和解析的阅读页仍在本仓库。136 个 PDF（约 160 MB）改由 GitHub Release [`source-pdfs-v1`](https://github.com/cheng-bai/2026-shanghai-math-first-mock/releases/tag/source-pdfs-v1) 提供，页面上的下载入口集中在 [PDF 下载目录](source-pdfs/index.html)。

GitHub 会去掉附件名里的中文，所以保存到电脑时的文件名是英文。原来的中文文件名、原路径和校验值记在 [source-pdfs/manifest.json](source-pdfs/manifest.json)，Release 里每个附件的 label 也是原路径。

这次只从当前快照移走 PDF，没有重写历史。完整克隆仍会下载旧提交里的 PDF；只拉取当前提交的浅克隆不会带上这些文件。

课堂阅读用的教师版 HTML 留在仓库里。学生版 HTML 仍可能作为 PDF 构建输入保留，但站点导航不再指向它们。
