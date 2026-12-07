#!/usr/bin/env python3
"""Fail when teacher/student PDF downloads would alias the same local file.

Mirrors PDF导出/阅读导出.js editionTwinPath. Scope:
- Teacher reading pages wired to the PDF exporter.
- Skip FY27 analysis/historical pages (JS removes the student download).
- If a local teacher PDF exists under PDF导出/文件 or FY27 整卷/PDF,
  the twin student PDF must be a different path and must also exist.
- Always fail when twin paths are identical (the bare-stem alias bug).
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent
PDF_ROOT = ROOT / "PDF导出" / "文件"
FY27_PDF = ROOT / "FY27分类汇编" / "整卷" / "PDF"
READ_PAGE = re.compile(
    r'class="(?:card|read|stem)"|<h3 id="q\d+"|<article id="q\d+"|<details class="answer"'
)
SCRIPTS = re.compile(r"阅读导出\.js|阅读模板/(?:阅读|多年度阅读)\.js|assets/app\.js")
FY27_PAPER = re.compile(r"^FY27分类汇编/整卷/(\d{2})-(?:教师|学生)版\.html$")
ANALYSIS = re.compile(
    r"^FY27分类汇编/(?:FY27[^/]+/\d{2}(?:-[^/]+)?/整卷解析\.html|"
    r"FY27整卷解析-首批/首批解析\.html|虹口25一模解析页/整卷解析\.html)$"
)


def twin_stem(stem: str, to_student: bool) -> str:
    latin = re.match(r"^(.*)-student$", stem, re.I)
    zh_dash = re.match(r"^(.*)-学生版$", stem)
    prefixed_teacher = re.match(r"^教师版(-.*)$", stem)
    prefixed_student = re.match(r"^学生版(-.*)$", stem)
    if to_student:
        if latin or zh_dash or prefixed_student or stem == "学生版" or (
            stem.endswith("学生版") and "教师版" not in stem
        ):
            return stem
        if prefixed_teacher:
            return "学生版" + prefixed_teacher.group(1)
        if stem.endswith("教师版"):
            return stem[: -len("教师版")] + "学生版"
        if re.fullmatch(r"[A-Za-z0-9._-]+", stem):
            return f"{stem}-student"
        return f"{stem}-学生版"
    if stem.endswith("教师版") or prefixed_teacher:
        return stem
    if latin:
        return latin.group(1)
    if zh_dash:
        return zh_dash.group(1)
    if prefixed_student:
        return "教师版" + prefixed_student.group(1)
    if stem == "学生版":
        return "教师版"
    if stem.endswith("学生版"):
        return stem[: -len("学生版")] + "教师版"
    return stem


def twin_path(file_path: str, to_student: bool) -> str:
    match = re.match(r"^(.*/)?([^/]+?)(\.(?:html|pdf))$", file_path)
    if not match:
        return file_path
    prefix, stem, ext = match.groups()
    return f"{prefix or ''}{twin_stem(stem, to_student)}{ext}"


def discover_teacher_pages():
    for path in ROOT.rglob("*.html"):
        if "node_modules" in path.parts or path.name == "index.html":
            continue
        rel = path.relative_to(ROOT).as_posix()
        if re.search(r"学生|student", path.name, re.I):
            continue
        if ANALYSIS.match(rel):
            continue
        html = path.read_text(encoding="utf-8", errors="replace")
        if not READ_PAGE.search(html):
            continue
        scripts = "\n".join(re.findall(r"<script[^>]*src=[^>]*>", html, flags=re.I))
        if not SCRIPTS.search(unquote(scripts)):
            continue
        yield rel


def fy27_names(number: str) -> tuple[str, str]:
    proc = subprocess.run(
        [
            "node",
            "-e",
            "const n=require('./FY27分类汇编/整卷/PDF命名.js');"
            f"console.log(n('{number}-教师版'));console.log(n('{number}-学生版'));",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or "FY27 naming failed")
    teacher_name, student_name = proc.stdout.strip().splitlines()[:2]
    return teacher_name, student_name


def main() -> int:
    failures = []
    checked = 0
    skipped_missing_teacher = 0
    for rel in discover_teacher_pages():
        paper = FY27_PAPER.match(rel)
        if paper:
            try:
                teacher_name, student_name = fy27_names(paper.group(1))
            except RuntimeError as exc:
                failures.append(f"{rel}: {exc}")
                continue
            teacher_pdf = FY27_PDF / teacher_name
            student_pdf = FY27_PDF / student_name
        else:
            teacher_rel = twin_path(rel.replace(".html", ".pdf"), False)
            student_rel = twin_path(rel.replace(".html", ".pdf"), True)
            teacher_pdf = PDF_ROOT / teacher_rel
            student_pdf = PDF_ROOT / student_rel

        if teacher_pdf.resolve() == student_pdf.resolve():
            rel_teacher = (
                teacher_pdf.relative_to(ROOT)
                if ROOT in teacher_pdf.resolve().parents or teacher_pdf.resolve() == ROOT
                else teacher_pdf
            )
            try:
                rel_teacher = teacher_pdf.relative_to(ROOT)
            except ValueError:
                rel_teacher = teacher_pdf
            failures.append(f"{rel}: 教师/学生 PDF 路径相同 → {rel_teacher}")
            continue

        if not teacher_pdf.is_file():
            skipped_missing_teacher += 1
            continue

        checked += 1
        if not student_pdf.is_file():
            try:
                shown = student_pdf.relative_to(ROOT)
            except ValueError:
                shown = student_pdf
            failures.append(f"{rel}: 缺少学生版 PDF {shown}")

    if failures:
        print("教师页 PDF 双下载未分成独立文件：", file=sys.stderr)
        for line in failures:
            print(f"  {line}", file=sys.stderr)
        return 1
    print(
        f"已核对 {checked} 个有本地教师 PDF 的阅读页：学生版路径不同且文件存在"
        f"（另跳过 {skipped_missing_teacher} 个本地无教师 PDF 的页）。"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
