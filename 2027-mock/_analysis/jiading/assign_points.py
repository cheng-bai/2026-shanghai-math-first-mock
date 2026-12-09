#!/usr/bin/env python3
"""嘉定 2027 一模：按上海一模标准给逐小问赋分，并回写评分明细与输入。

原卷未印逐小问分值，但全卷总分 150。赋分口径（2027 上海一模标准，先按本卷实有
小问数取同型拆法）：
  填空 1–6 各 4 分、7–12 各 5 分         → 54
  选择 13–14 各 4 分、15–16 各 5 分      → 18
  解答 17、18、19 各 14 分、20、21 各 18 分 → 78
拆分：两问的 14 分按 6+8；三问的 14 分按 4+4+6；三问的 18 分按 4+6+8。
本卷第 19 题只有两小问，故按 6+8，不套三问。

用法：
  python3 assign_points.py --dry     # 只打印赋分表与加权结果，不写文件
  python3 assign_points.py           # 回写 run/评分明细.json 与 input.json

所有数字由计算得出，不手填；总分必须为 150，脚本内断言。
"""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DETAIL = HERE / "run" / "评分明细.json"
INPUT = HERE / "input.json"

FILL = {**{str(i): 4 for i in range(1, 7)}, **{str(i): 5 for i in range(7, 13)}}
CHOICE = {"13": 4, "14": 4, "15": 5, "16": 5}
SOLVE_TOTAL = {"17": 14, "18": 14, "19": 14, "20": 18, "21": 18}
SPLIT = {(14, 2): (6, 8), (14, 3): (4, 4, 6), (18, 3): (4, 6, 8)}

TOTAL_EXPECT = 150


def units_of(ids):
    """按题号归组：'17.1'、'17.2' 归到第 17 题。"""
    groups = {}
    for i in ids:
        base = i.split(".")[0]
        groups.setdefault(base, []).append(i)
    for b in groups:
        groups[b].sort(key=lambda x: int(x.split(".")[1]) if "." in x else 0)
    return groups


def build_scores(ids):
    groups = units_of(ids)
    out, notes = {}, []
    for base, parts in groups.items():
        n = len(parts)
        if base in FILL:
            assert n == 1, f"第 {base} 题应为 1 个小问，实为 {n}"
            out[parts[0]] = FILL[base]
        elif base in CHOICE:
            assert n == 1, f"第 {base} 题应为 1 个小问，实为 {n}"
            out[parts[0]] = CHOICE[base]
        else:
            total = SOLVE_TOTAL[base]
            split = SPLIT[(total, n)]
            assert sum(split) == total, f"第 {base} 题 {total} 分拆成 {split} 不等于总分"
            for pid, s in zip(parts, split):
                out[pid] = s
            notes.append((base, total, n, split))
    assert set(out) == set(ids), f"赋分覆盖不齐：缺 {set(ids) - set(out)}，多 {set(out) - set(ids)}"
    assert sum(out.values()) == TOTAL_EXPECT, f"总分 {sum(out.values())} ≠ {TOTAL_EXPECT}"
    return out, notes


def weighted_mean(qs, scores):
    num = sum(q["computed"]["D"] * scores[q["computed"]["id"]] for q in qs)
    den = sum(scores[q["computed"]["id"]] for q in qs)
    return num / den


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()

    detail = json.loads(DETAIL.read_text(encoding="utf-8"))
    qs = detail["questions"]
    ids = [q["computed"]["id"] for q in qs]
    scores, notes = build_scores(ids)
    w = weighted_mean(qs, scores)
    band_pts = {}
    for q in qs:
        b = q["computed"]["band"]
        band_pts[b] = band_pts.get(b, 0) + scores[q["computed"]["id"]]

    print(f"单元 {len(ids)} 个，赋分合计 {sum(scores.values())}（断言 {TOTAL_EXPECT} 通过）")
    for base, total, n, split in notes:
        print(f"  第 {base} 题 {total} 分 / {n} 问 → {'+'.join(map(str, split))}")
    print(f"分值加权均值 {w:.6f}（等权均值 {detail['statistics']['mean']:.6f}）")
    print("档位分值：", {k: band_pts.get(k, 0) for k in ("基础", "中档", "难题")})

    if a.dry:
        print("dry run，未写文件")
        return

    for q in qs:
        q["computed"]["score"] = scores[q["computed"]["id"]]
    st = detail["statistics"]
    st["known_points"] = TOTAL_EXPECT
    st["valid_known_points"] = TOTAL_EXPECT
    st["known_points_coverage"] = 1.0
    st["known_points_weighted_mean"] = w
    st["whole_paper_weighted_mean"] = w
    st["weighted_scope"] = "原卷未印逐小问分值，按上海一模标准赋分（全卷 150 分）"
    DETAIL.write_text(json.dumps(detail, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    lab = json.loads(INPUT.read_text(encoding="utf-8"))
    for q in lab["questions"]:
        if q["id"] in scores:
            q["score"] = scores[q["id"]]
    INPUT.write_text(json.dumps(lab, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"已写 {DETAIL}\n已写 {INPUT}")


if __name__ == "__main__":
    main()
