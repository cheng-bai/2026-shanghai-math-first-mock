# Agent rules

| Rule | Enforced by |
| --- | --- |
| 网页阅读只保留教师版；首页、多年度入口／原卷与专题目录、教师页不得链到学生 HTML，也不得出现「切换学生版／切换至学生版」 | `python3 check-student-editions.py` |
| 学生版 HTML（若仍作 PDF 源）不得带答案展开脚本、`details.answer-disclosure`、或 `source-answer` / `matched-answer` | 同上 |
| 教师版须可折叠／展开答案解析；下载 PDF 提供教师版与学生版选项；学生版 PDF 无解析、难题留作答区 | 阅读模板 + `PDF导出/阅读导出.js`（构建核验见 `PDF导出/构建.cjs`） |
| 教师页若提供学生版 PDF 下载，路径不得与教师版相同，且本地教师 PDF 存在时学生 PDF 也必须存在 | `python3 check-distinct-pdf-editions.py`（`npm run check` / CI） |
| 首页目录与 Glisse 打包产物必须与源同步 | `npm run check:home` |
| 专题汇编快照回链、题图与入口完整 | `python3 import-collections.py --check` |
| 改完后先跑检查再开 PR；不要把教师答案机拷进学生 HTML | 同上 CI；合并前看 `npm run check` |

学生版不再作为站内阅读入口。需要练习卷时，在教师页用「下载学生版 PDF」。学生版 PDF 的作答区规则：解答题分组、原卷题号 ≥ 17、或题干含（2）（3）等小问 → 4 行；其余题 1 行（仓库无独立难度标签时的保守推断）。
