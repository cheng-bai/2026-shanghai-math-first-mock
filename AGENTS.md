# Agent rules

| Rule | Enforced by |
| --- | --- |
| 学生版不得带答案展开脚本、`details.answer-disclosure`、或 `source-answer` / `matched-answer` | `python3 check-student-editions.py`（`npm run check` / CI `verify`） |
| 首页目录与 Glisse 打包产物必须与源同步 | `npm run check:home` |
| 专题汇编快照回链、题图与入口完整 | `python3 import-collections.py --check` |
| 改完后先跑检查再开 PR；不要混用学生版与教师版内容 | 同上 CI；合并前看 `npm run check` |

不要把教师版答案机复制进学生版。学生版只留题目；答案与「全部展开答案与解析」只留在教师版。
