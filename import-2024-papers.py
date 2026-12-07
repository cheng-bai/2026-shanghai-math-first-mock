import argparse
from dataclasses import dataclass, field
import hashlib
from html import escape, unescape
import json
import os
from pathlib import Path
from sync_answer_toolbar import wire
import re
import subprocess
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / '2024届模卷'
DEFAULT_REVIEW_DATA = ROOT.parent / '2026一模分类汇编-公开网站-review-20261202'
DISTRICTS = '黄浦 徐汇 长宁 静安 普陀 虹口 杨浦 闵行 宝山 嘉定 浦东 金山 松江 青浦 奉贤 崇明'.split()
ROUNDS = ('一模', '二模')
SECTIONS = ((1, 12, '填空题'), (13, 16, '选择题'), (17, 21, '解答题'))
FIRST_HEAD = re.compile(r'^(?:#{1,6}\s*)?(?:([12]?\s*\d)\s*)?(?:填空题|单选题|选择题|解答题|其他)(?:\s*[（(][^）)]*[）)])?(.*)$')
SECOND_HEAD = re.compile(r'^(?:#{1,6}\s*)?(\d{1,2})\s*[.．、]\s*(.+)$')
SECTION_HEAD = re.compile(r'^(?:#{1,6}\s*)?([一二三])\s*[、.．]\s*(?:填空题|单选题|选择题|解答题)')
SOLUTION = re.compile(r'^(?:#{1,6}\s*)?解析\s*$')
ANSWER = re.compile(r'^\s*【答案】\s*')
STATS = re.compile(r'^(?:\d*\s*次作答\s*)?(?:正确率\s*[\d.]+\s*%)?\s*$')
EXPLICIT_ANSWER = re.compile(r'【(?:答案|解析|详解)】|(?:故答案为|故选)[：:]|^\s*(?:#{1,6}\s*)?(?:参考答案|答案与解析|解析)\s*$', re.M)
SCORE_PART_LABEL = (
    r'(?:'
    r'第\s*(?:[（(]\d+[）)]|\d+|[一二三四])?\s*小题'
    r'(?:\s*[（(][i]+[）)])?'
    r'|第\s*[（(]\d+[）)](?:\s*[（(][i]+[）)])?'
    r'|[（(][i]+[）)]'
    r')'
)
SCORE_SUMMARY = (
    r'(?:本题\s*)?(?:共|共有)\s*\d+\s*个?小题'
    r'|' + SCORE_PART_LABEL
)
SCORE_EACH = (
    r'(?:本题\s*)?(?:共|共有)\s*\d+\s*个?小题'
    r'[ \t,，、;；:：]*'
    r'(?:每个|各个)小题(?:均|都)?(?:是|为)?\s*满分\s*\d+\s*分'
)
SCORE_PART = (
    r'(?:'
    r'(?:' + SCORE_SUMMARY + r')'
    r'[ \t,，、;；:：]*(?:' + SCORE_PART_LABEL + r'[ \t,，、;；:：]*)*'
    r'(?:满分\s*)?\d+\s*分'
    r'|' + SCORE_EACH + r')'
)
SCORE_NOTICE = re.compile(
    r'^(?P<prefix>[ \t]*(?:#{1,6}[ \t]*)?(?:\d{1,2}[ \t]*[.．、][ \t]*)?)'
    r'(?P<body>[（(](?:[^（）()]|[（(][^）)]*[）)])*满分\s*为?\s*\d+\s*分'
    r'(?:[^（）()]|[（(][^）)]*[）)])*[）)])'
    r'(?P<detail>[ \t,，、;；:：.]*(?:' + SCORE_PART + r'[ \t,，、;；:：.]*)*'
    + SCORE_PART + r'[ \t,，、;；:：.]*)?'
    r'[ \t]*[.．]?'
    r'(?P<stop>\n|$|(?=解\s*(?:[（(]|:|：))'
    r'|(?=[^\s，,、;；:：.．（）()])(?<=[分）).．\s]))',
    re.M,
)
ORPHAN_SCORE_PART = r'第\s*\d+\s*小题\s*满分\s*(?:为\s*)?\d+\s*分'
ORPHAN_SCORE_NOTICE = re.compile(
    r'\A[ \t]*(?:#{1,6}[ \t]*)?'
    r'(?:' + ORPHAN_SCORE_PART + r')'
    r'(?:[ \t,，、;；:：]*(?:' + ORPHAN_SCORE_PART + r'))*'
    r'[ \t,，、;；:：]*[）)]?[ \t]*[.．]?[ \t]*(?:\n|$)'
)
SUBQ_SCORE_AFTER_ENUM = re.compile(
    r'([（(]\d{1,2}[）)][ \t]*)[（(]\d{1,2}分[）)][ \t]*'
)
SUBQ_SCORE_AT_LINE_START = re.compile(
    r'(?m)^([ \t]*(?:(?:[-*+])[ \t]+|\d{1,2}[.、][ \t]+)?)[（(]\d{1,2}分[）)][ \t]*'
)
SUBQ_SCORE_IN_SUP = re.compile(r'<sup>\s*[（(]\d{1,2}分[）)]\s*</sup>[ \t]*')
SUBQ_SCORE_IN_SUP_UNCLOSED = re.compile(r'<sup>\s*[（(]\d{1,2}分[）)][ \t]*')
FIRST_HEAD_FIXES = {
    '嘉定': {3: (33, True)}, '普陀': {1: (9, True)}, '宝山': {14: (325, False)},
    '金山': {2: (19, False), 20: (475, False), 21: (537, True)},
    '长宁': {6: (79, False), 7: (95, False), 20: (457, False)},
}
SECOND_ANSWERS = dict(zip(
    '奉贤 宝山 崇明 徐汇 普陀 杨浦 松江 浦东 虹口 金山 长宁 闵行 青浦 静安 黄浦'.split(),
    (120, 134, 128, 113, 97, 113, 111, 112, 126, 117, 107, 113, 118, 117, 104),
))
SECOND_HEAD_FIXES = {'青浦': {4: 23}, '浦东': {4: 17}}


@dataclass
class Question:
    number: int
    line: int
    prompt: str
    answer: str = ''
    issues: list = field(default_factory=list)
    answer_unassigned: bool = False


@dataclass
class Paper:
    round_name: str
    district: str
    path: Path
    questions: list
    appendix: str = ''
    appendix_line: int | None = None
    supplement: Path | None = None
    student: bool = True
    images: dict = field(default_factory=dict)
    matched_appendix_answers: dict = field(default_factory=dict)

    @property
    def title(self):
        district_name = self.district + ('新区' if self.district == '浦东' else '区')
        return f'2024届{district_name}{self.round_name}'


def clean(lines):
    return '\n'.join(line for line in lines if not (
        SECTION_HEAD.match(line) or STATS.fullmatch(line.strip()) and line.strip()
        or re.match(r'^(?:#{1,6}\s*)?选项分布', line)
        or line.lstrip().startswith('<table') and '作答次数' in line and '正确率' in line
    )).strip()


OPTION_LETTERS = 'ABCD'
OPTION_BRACKET = re.compile(r'[（(]\s*([ABCD])\s*[）)]')
OPTION_PLAIN = re.compile(r'(?<![A-Za-z\\])([ABCD])\s*(?:[.．、]|(?=\$))')
MATH_DOLLAR_DISPLAY = re.compile(r'(?<!\\)\$\$(.+?)(?<!\\)\$\$', re.S)
MATH_DOLLAR_INLINE = re.compile(r'(?<!\\)\$(?!\$)([^$\n]*?)(?<!\\)\$')


def mask_options(text):
    def blank_math(match):
        raw = match[0]
        if len(raw) < 2:
            return raw
        return raw[0] + ' ' * (len(raw) - 2) + raw[-1]

    masked = re.sub(r'\$\$.*?\$\$', blank_math, text, flags=re.S)
    masked = re.sub(r'(?<!\\)\$(?:\\.|[^$\\])*\$', blank_math, masked, flags=re.S)
    masked = re.sub(r'!\[[^\]]*\]\([^)]*\)', lambda match: ' ' * len(match[0]), masked)
    masked = re.sub(r'<table\b.*?</table>', lambda match: ' ' * len(match[0]), masked, flags=re.S | re.I)
    masked = re.sub(r'<[^>]+>', lambda match: ' ' * len(match[0]), masked)
    return masked


def option_candidates(text):
    masked = mask_options(text)
    found = {letter: [] for letter in OPTION_LETTERS}
    for match in OPTION_BRACKET.finditer(masked):
        letter = match[1]
        found[letter].append((match.start(), match.end(), 'bracket'))
    for match in OPTION_PLAIN.finditer(masked):
        letter = match[1]
        found[letter].append((match.start(), match.end(), 'plain'))
    for letter, items in found.items():
        unique = {}
        for item in sorted(items):
            unique.setdefault(item[0], item)
        found[letter] = list(unique.values())
    return found


def split_options(text):
    """把 A/B/C/D 选项拆成独立段落；只在四段都可靠时改写。"""
    found = option_candidates(text)
    best = None
    for a in found['A']:
        for b in found['B']:
            if b[0] <= a[1]:
                continue
            for c in found['C']:
                if c[0] <= b[1]:
                    continue
                for d in found['D']:
                    if d[0] <= c[1]:
                        continue
                    markers = (a, b, c, d)
                    segments = []
                    for index, (_, end, _) in enumerate(markers):
                        stop = markers[index + 1][0] if index < 3 else len(text)
                        segment = text[end:stop].strip(' \t\r\n.．、:：;；,，')
                        if not segment:
                            break
                        segments.append(segment)
                    else:
                        stem = text[:a[0]].strip()
                        if not stem:
                            continue
                        if len(stem) > 2 and stem[-1] in '（(':
                            stem += ' ）' if stem[-1] == '（' else ')'
                        style = sum(3 if item[2] == 'bracket' else 0 for item in markers)
                        if len(segments[0]) > 180:
                            style -= min(40, (len(segments[0]) - 180) // 10)
                        candidate = (a[0], style, stem, segments, markers)
                        if best is None or candidate[:2] > best[:2]:
                            best = candidate
    if best is None:
        return text.strip()
    _, _, stem, segments, _ = best
    options = '\n\n'.join(f'{letter}. {segment}' for letter, segment in zip(OPTION_LETTERS, segments))
    return f'{stem}\n\n{options}'


def options_layout(text):
    """按选项原始长度决定版式：短选项四列，长选项逐项分行。"""
    found = re.findall(r'(?m)^([ABCD])\. (.*)$', text)
    if [letter for letter, _ in found] != list(OPTION_LETTERS):
        return ''

    def weight(segment):
        plain = re.sub(r'\\[A-Za-z]+', '', segment)
        plain = re.sub(r'[{}$\\]', '', plain)
        plain = re.sub(r'\s+', '', plain)
        return sum(2 if ord(char) > 0x2E80 else 1 for char in plain)

    return 'short' if max(weight(segment) for _, segment in found) <= 24 else 'long'


def finalize_options(paper):
    for question in paper.questions[12:16]:
        question.prompt = split_options(question.prompt)
        question.options_layout = options_layout(question.prompt)
        options = set(re.findall(r'(?m)^([ABCD])\. ', question.prompt))
        if options != set('ABCD') and not any('四个独立选项' in item for item in question.issues):
            question.issues.append('OCR 稿未能确认四个独立选项，请对照原卷。')


APPENDIX_NUMBER = re.compile(
    r'(?<![A-Za-z0-9])(?:'
    r'(?:\d{1,2}|[一二三四五六七八九十]+|[（(]\d{1,2}[）)])\s*[.．、,，:：]'
    r'|(?:第\s*)?\d{1,2}\s*题'
    r')'
)


def mask_appendix(text):
    masked = re.sub(r'\$\$.*?\$\$', lambda match: ' ' * len(match[0]), text, flags=re.S)
    masked = re.sub(r'(?<!\\)\$(?:\\.|[^$\\])*\$', lambda match: ' ' * len(match[0]), masked, flags=re.S)
    masked = re.sub(r'!\[[^\]]*\]\([^)]*\)|<[^>]+>', lambda match: ' ' * len(match[0]), masked)
    return masked


def appendix_candidates(text):
    masked = mask_appendix(text)
    candidates = {}
    for match in APPENDIX_NUMBER.finditer(masked):
        token = match[0]
        number_match = re.search(r'\d{1,2}|[一二三四五六七八九十]+', token)
        if not number_match:
            continue
        raw = number_match[0]
        if raw in '一二三四五六七八九十':
            number = '一二三四五六七八九十'.index(raw) + 1
        else:
            number = int(raw)
        if not 1 <= number <= 21:
            continue
        tail = masked[match.end():match.end() + 100]
        if re.match(r'\s*(?:满\s*分|小\s*题|每\s*题|每\s*空|本\s*题|得\s*分|共\s*\d|小\s*时|学\s*生|答\s*题|年\s*级|命\s*题|审\s*校)', tail):
            continue
        candidates.setdefault(number, []).append(match.start())
    return candidates


def split_appendix_answers(text):
    candidates = appendix_candidates(text)
    positions = []
    for number in range(1, 22):
        hits = candidates.get(number, [])
        if len(hits) != 1:
            return {}
        positions.append(hits[0])
    if positions != sorted(positions):
        return {}
    answers = {}
    for number, start in enumerate(positions, 1):
        end = positions[number] if number < 21 else len(text)
        fragment = text[start:end].strip()
        token = APPENDIX_NUMBER.search(mask_appendix(fragment))
        if not token:
            return {}
        fragment = fragment[token.end():].strip(' \t\r\n,，.．、:：;；')
        if not fragment:
            return {}
        answers[number] = fragment
    return answers


ANSWER_TRIM = ' \t\r\n,，.．、:：;；'

# 只剥离已知的排版标签：数学里的 `<`（如 `\cos<\overrightarrow{CP}>`）
# 不能被当成标签起始吞掉。
KNOWN_TAG_RE = re.compile(
    r'</?(?:sub|sup|table|thead|tbody|tr|td|th|p|div|span|br|img|strong|em|b|i|u)\b[^>]*>',
    re.I,
)


def normalize_answer(s):
    """答案比对用：去已知标签、解 HTML 实体、去空白。"""
    s = KNOWN_TAG_RE.sub('', s or '')
    s = unescape(s)
    s = re.sub(r'[\uf000-\uf8ff]', '', s)
    return re.sub(r'\s+', '', s)


def answer_matches(value, expected):
    """锚点校验：整段包含，或前缀一致且长度量级相当。

    锚点的 value 是人工摘录，可能丢掉 `$$…$$` 块或数学尖括号内容，
    所以不能要求整段逐字相等；但前缀必须一致，长度也不能差太多，
    避免错锚点把别的题答案挂上来。
    """
    actual = normalize_answer(value)
    wanted = normalize_answer(expected)
    if not wanted:
        return True
    if wanted in actual:
        return True
    head = wanted[:60]
    return actual.startswith(head) and len(actual) >= 0.3 * len(wanted)

def load_answer_anchors(district, answer_dir):
    path = answer_dir / f'answers-{district}.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    if data.get('district') != district:
        raise ValueError(f'答案锚点区名不符：{path.name}')
    return data['answers']


def anchor_slice(text, item):
    hits = []
    position = text.find(item['start'])
    while position >= 0:
        hits.append(position)
        position = text.find(item['start'], position + 1)
    occurrence = int(item.get('occurrence') or 1)
    if len(hits) < occurrence:
        return None
    start = hits[occurrence - 1]
    end = text.find(item['end'], start + len(item['start']))
    if end < 0:
        return None
    value = text[start + len(item['start']):end].strip(ANSWER_TRIM)
    value = re.sub(r'[\uf000-\uf8ff]', '', value)
    if not value:
        return None
    if not answer_matches(value, item.get('value')):
        return None
    return start, end, value


def match_appendix_answers(district, text, answer_dir):
    """按 answers-<区>.json 的 start/end 锚点逐题切片，校验不过就留空。"""
    if not text or district == '嘉定':
        return {}
    anchors = load_answer_anchors(district, answer_dir)
    if not anchors:
        return {}
    slices = {}
    for item in anchors:
        number = item['question']
        if not isinstance(number, int) or not 1 <= number <= 21:
            raise ValueError(f'{district} 答案锚点题号异常：{number}')
        sliced = anchor_slice(text, item)
        if sliced is None:
            continue
        slices[number] = sliced
    answers = {}
    for number, (start, end, value) in sorted(slices.items()):
        crossed = any(
            other != number and start < other_start < end
            for other, (other_start, _, _) in slices.items()
        )
        if crossed:
            continue
        answers[number] = value
    return answers


def choose_heads(sections, end, candidates, title, missing=()):
    heads = {}
    for (low, high, _), section_start, section_end in zip(SECTIONS, sections, (*sections[1:], end)):
        previous = section_start
        for number in range(low, high + 1):
            if number in missing:
                continue
            matches = [(index, payload) for index, payload in candidates.get(number, []) if previous < index < section_end]
            if not matches:
                raise ValueError(f'{title} 第 {number} 题题头缺失；候选 {candidates.get(number)}')
            if len(matches) > 1:
                raise ValueError(f'{title} 第 {number} 题题头不唯一：{[index + 1 for index, _ in matches]}')
            previous, payload = matches[-1]
            heads[number] = (previous, payload, section_end)
    return heads


def first_heads(lines, sections, district, title):
    fixes = {line - 1: (number, keep) for number, (line, keep) in FIRST_HEAD_FIXES.get(district, {}).items()}
    heads = {}
    for (low, high, _), start, end in zip(SECTIONS, sections, (*sections[1:], len(lines))):
        candidates = []
        for index in range(start + 1, end):
            line = lines[index]
            match = FIRST_HEAD.match(line)
            if index in fixes:
                number, keep = fixes[index]
                candidates.append((index, number, line if keep else ''))
            elif match:
                number = int(re.sub(r'\s+', '', match[1])) if match[1] else None
                payload = re.sub(r'^\s*(?:\d+\s*次作答\s*)?(?:正确率\s*[\d.]+\s*%\s*)?', '', match[2]).strip()
                if (district, number) == ('奉贤', 15):
                    payload = re.sub(r'^15〔单选题〕\(5分\)\s*', '', payload)
                candidates.append((index, number, payload))
        if len(candidates) != high - low + 1 or any(
            expected is not None and expected != number
            for number, (_, expected, _) in enumerate(candidates, low)
        ):
            raise ValueError(f'{title} 第 {low}–{high} 题题头不齐：{[(index + 1, number) for index, number, _ in candidates]}')
        heads.update({number: (index, payload, end) for number, (index, _, payload) in enumerate(candidates, low)})
    return heads


def find_paper(root, district, round_name, edition):
    stem = f'2024届{district}{round_name}数学试卷 {edition}'
    matches = list((root / f'2024届{round_name}').glob(f'{stem}/{stem}.md'))
    if len(matches) != 1:
        raise ValueError(f'无法唯一确定源稿：{stem}')
    return matches[0]


def shift_figures(questions, district, round_name):
    by_number = {question.number: question for question in questions}
    captioned = re.compile(r'(?m)^(!\[[^\]]*\]\(images/[^)]+\))[ \t]*\n[（( \t]*(?:第[ \t]*)?(\d+)[ \t]*题图[ \t]*\d*[）) \t]*$')
    moves = []
    for question in questions:
        def collect(match):
            target = int(match[2])
            if target == question.number:
                return match[0]
            if target in by_number and abs(target - question.number) <= 3:
                moves.append((target, match[0]))
            else:
                question.issues.append(f'邻近题图标注为第 {target} 题，归属待核。')
                return match[0]
            return ''

        question.prompt = captioned.sub(collect, question.prompt)
    if (district, round_name) == ('奉贤', '二模'):
        tail = re.search(r'(?m)^!\[\]\(images/[^)]+\)\s*$', by_number[15].prompt)
        if tail:
            moves.append((16, tail[0]))
            by_number[15].prompt = by_number[15].prompt[:tail.start()].rstrip()
    if (district, round_name) == ('青浦', '二模'):
        question = by_number[20]
        question.prompt, count = re.subn(r'(?m)^21（2）图[ \t]*$', '第20题（2）图', question.prompt)
        if count != 1:
            raise ValueError('青浦二模图注源行已变更')
        question.issues.append('原稿图注为“21（2）图”，按图中的双曲线、焦点与内切圆对应到本题。')
    for target, fragment in moves:
        by_number[target].prompt += '\n\n' + fragment.strip()


def parse_paper(root, district, round_name):
    first = round_name == '一模'
    path = find_paper(root, district, round_name, '解析版' if first else '教师版')
    lines = path.read_text(encoding='utf-8').splitlines()
    end = SECOND_ANSWERS.get(district, len(lines) + 1) - 1 if not first else len(lines)
    sections = [index for index, line in enumerate(lines[:end]) if SECTION_HEAD.match(line)]
    if [SECTION_HEAD.match(lines[index])[1] for index in sections] != list('一二三'):
        raise ValueError(f'{path.name} 题型分节异常：{[index + 1 for index in sections]}')
    inline = not first and district == '嘉定'
    title = f'2024届{district}区{round_name}'
    if first:
        heads = first_heads(lines, sections, district, title)
    else:
        candidates = {}
        for index, line in enumerate(lines[:end]):
            match = SECOND_HEAD.match(line)
            if match:
                candidates.setdefault(int(match[1]), []).append((index, match[2]))
        for number, line in SECOND_HEAD_FIXES.get(district, {}).items():
            candidates[number] = [(line - 1, re.sub(r'^\s*4\s+', '', lines[line - 1]))]
        heads = choose_heads(sections, end, candidates, title, missing=(12,) if inline else ())
    questions = []
    for number, (start, payload, section_end) in heads.items():
        stop = min(heads.get(number + 1, (section_end,))[0], section_end)
        body = [payload, *lines[start + 1:stop]]
        answer = ''
        if first or inline:
            marker = SOLUTION if first else ANSWER
            markers = [index for index, line in enumerate(body) if marker.match(line)]
            if (district, round_name, number) == ('浦东', '一模', 14):
                markers = [263 - start - 1]
                answer = clean(body[markers[0]:])
            elif len(markers) == 1:
                answer_end = 51 - start - 1 if inline and number == 11 else len(body)
                answer = clean([marker.sub('', body[markers[0]]), *body[markers[0] + 1:answer_end]])
            else:
                raise ValueError(f'{title} 第 {number} 题没有唯一答案边界：{markers}')
            body = body[:markers[0]]
        prompt = clean(body)
        if not prompt or EXPLICIT_ANSWER.search(prompt):
            raise ValueError(f'{title} 第 {number} 题题干空白或含答案标识：{start + 1}')
        questions.append(Question(number, start + 1, prompt, answer))
        if inline and number == 11:
            questions.append(Question(12, 51, '', clean(lines[50:section_end]), ['原稿没有可确认的第 12 题题干；保留相邻公式和解析残片供回源。'], answer_unassigned=True))
    if [item.number for item in questions] != list(range(1, 22)):
        raise ValueError(f'{title} 题号不连续')
    if (district, round_name) == ('奉贤', '二模'):
        lead = '\n'.join(lines[27 - 1:31])
        if lead not in questions[9].prompt:
            raise ValueError('奉贤二模相邻题图源行已变更')
    shift_figures(questions, district, round_name)
    supplement = find_paper(root, '浦东', '二模', '解析版') if not first and district == '浦东' else None
    appendix = '\n'.join(lines[end:]).strip()
    return Paper(round_name, district, path, questions, appendix, end + 1 if appendix else None, supplement, not inline)


def load_patches(patch_file):
    patches = json.loads(patch_file.read_text(encoding='utf-8'))
    seen = set()
    valid = {(round_name, district) for round_name in ROUNDS for district in DISTRICTS}
    for patch in patches:
        if patch['id'] in seen:
            raise ValueError(f'补丁 ID 重复：{patch["id"]}')
        seen.add(patch['id'])
        if (patch['round'], patch['district']) not in valid:
            raise ValueError(f'补丁定位异常：{patch["id"]}')
    return patches


def patch_field(paper, question, field):
    if field == 'prompt':
        return question.prompt
    if field == 'answer':
        return question.answer
    if field == 'appendix':
        return paper.appendix
    if field == 'matched_appendix_answer':
        return paper.matched_appendix_answers.get(question.number, '')
    if field == 'supplement':
        if paper.supplement is None:
            return ''
        if not hasattr(paper, 'supplement_override'):
            paper.supplement_override = paper.supplement.read_text(encoding='utf-8')
        return paper.supplement_override
    raise ValueError(f'未知补丁字段：{field}')


def apply_patches(paper, patches, fields=None):
    relevant = [
        item for item in patches
        if item['round'] == paper.round_name and item['district'] == paper.district
        and (fields is None or item['field'] in fields)
    ]
    for patch in relevant:
        question = next((item for item in paper.questions if item.number == patch['question']), None)
        if question is None:
            raise ValueError(f'{paper.title} 补丁指向不存在的题号：{patch["id"]}')
        field = patch['field']
        if field == 'missing_prompt':
            if (paper.round_name, paper.district, question.number) != ('二模', '嘉定', 12) \
                    or question.prompt or not patch['original'] or question.answer != patch['original'] \
                    or not patch['replacement'].strip() or EXPLICIT_ANSWER.search(patch['replacement']) \
                    or not re.search(r'\.pdf(?::p|\s+第\s*)\d+', patch['evidence'], re.I):
                raise ValueError(f'{paper.title} 缺题干补丁证据或原稿边界异常：{patch["id"]}')
            question.prompt = patch['replacement']
            question.issues.clear()
            continue
        current = patch_field(paper, question, field)
        if not patch['original'] or current.count(patch['original']) != 1:
            raise ValueError(f'{paper.title} 补丁原片段不唯一：{patch["id"]}')
        replaced = current.replace(patch['original'], patch['replacement'], 1)
        if field == 'prompt':
            question.prompt = replaced
        elif field == 'answer':
            question.answer = replaced
            if question.answer_unassigned and question.prompt and current == patch['original'] \
                    and re.search(r'\.pdf(?::p|\s+第\s*)\d+', patch['evidence'], re.I):
                question.answer_unassigned = False
        elif field == 'appendix':
            paper.appendix = replaced
        elif field == 'matched_appendix_answer':
            if question.number not in paper.matched_appendix_answers:
                raise ValueError(f'{paper.title} 补丁指向未匹配的卷末答案：{patch["id"]}')
            paper.matched_appendix_answers[question.number] = replaced
        elif field == 'supplement':
            paper.supplement_override = replaced
    return relevant


def apply_review_patches(paper, patches, answer_dir):
    relevant = [patch for patch in patches if (patch['round'], patch['district']) == (paper.round_name, paper.district)]
    source_fields = {'prompt', 'missing_prompt', 'answer', 'supplement'}
    appendix_fields = {'appendix', 'matched_appendix_answer'}
    for patch in relevant:
        if patch['field'] not in source_fields | appendix_fields:
            raise ValueError(f'未知补丁字段：{patch["id"]} {patch["field"]}')
    apply_patches(paper, relevant, fields=source_fields)
    if paper.round_name == '二模' and paper.appendix:
        paper.matched_appendix_answers = match_appendix_answers(paper.district, paper.appendix, answer_dir)
    apply_patches(paper, relevant, fields=appendix_fields)
    return relevant


def walk(value):
    if isinstance(value, dict):
        yield value
        yield from walk(value.get('c'))
    elif isinstance(value, list):
        for item in value:
            yield from walk(item)


def pandoc(text, *args):
    return subprocess.run(['pandoc', *args], input=text, text=True, capture_output=True, check=True).stdout


def safe_raw(raw):
    parts = re.split(r'(<[^>]*>)', raw)
    for index, part in enumerate(parts):
        if index % 2 and re.fullmatch(r'</?(?:sup|sub|table|tbody|thead|tr|td|th)(?:\s+(?:colspan|rowspan)="[1-9]\d?")*\s*>', part):
            continue
        parts[index] = escape(unescape(part))
    return ''.join(parts)


def write_asset(paper, source, href):
    relative = Path(unquote(href))
    if len(relative.parts) != 2 or relative.parts[0] != 'images' or relative.suffix.lower() not in ('.jpg', '.jpeg', '.png', '.webp'):
        raise ValueError(f'意外的图片路径：{source.name} {href}')
    original = source.parent / relative
    if not original.is_file():
        raise ValueError(f'图片缺失：{original}')
    data = original.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    name = digest + relative.suffix.lower()
    paper.images[name] = data
    return f'../../images/{name}'


def strip_score_notice(text):
    text = ORPHAN_SCORE_NOTICE.sub('', text, count=1)
    output = []
    position = 0
    for match in SCORE_NOTICE.finditer(text):
        if match.start() < position:
            continue
        output.append(text[position:match.start()])
        if re.search(
            r'(?:完卷时间|考试时间|答题(?:纸|时间)|成绩|得分|随机|变量|函数|数列|集合|矩阵|分布|试卷满分)',
            match.group(0),
        ):
            output.append(match.group(0))
            position = match.end()
            continue
        end = match.end()
        output.append(match.group('prefix'))
        if match.group('stop') == '\n':
            output.append('\n')
        position = match.end()
    output.append(text[position:])
    return ''.join(output)


def strip_subquestion_scores(text):
    text = SUBQ_SCORE_IN_SUP.sub('', text)
    text = SUBQ_SCORE_IN_SUP_UNCLOSED.sub('', text)
    text = SUBQ_SCORE_AFTER_ENUM.sub(r'\1', text)
    return SUBQ_SCORE_AT_LINE_START.sub(r'\1', text)


def normalize_math_delimiters(text):
    """收紧 $...$ 内侧空白，避免 Pandoc 把数学当普通文本。"""
    text = MATH_DOLLAR_DISPLAY.sub(
        lambda match: '$$' + match.group(1).strip() + '$$',
        text,
    )

    def inline(match):
        body = match.group(1).strip()
        return f'${body}$' if body else match.group(0)

    return MATH_DOLLAR_INLINE.sub(inline, text)


def render_fragments(paper):
    segments = [(f'q{q.number}', q.prompt, paper.path) for q in paper.questions]
    segments += [(f'a{q.number}', q.answer, paper.path) for q in paper.questions if q.answer]
    segments += [
        (f'aa{number}', text, paper.path)
        for number, text in sorted(paper.matched_appendix_answers.items())
    ]
    if paper.appendix:
        segments.append(('appendix', paper.appendix, paper.path))
    if paper.supplement:
        text = getattr(paper, 'supplement_override', paper.supplement.read_text(encoding='utf-8'))
        segments.append(('supplement', text, paper.supplement))
    manifest = {}
    fragments = {}
    math_nodes = []
    math_requests = []
    sep = 'IMPORTSEGMENT2024'
    stripped = []
    for key, text, source in segments:
        text = strip_score_notice(text)
        text = normalize_math_delimiters(text)
        if key.startswith('q'):
            text = strip_subquestion_scores(text)
        stripped.append((key, text, source))
    markdown = '\n\n'.join(f'{sep}{key}\n\n{text}' for key, text, _ in stripped)
    doc = json.loads(pandoc(markdown, '-f', 'markdown-implicit_figures-smart', '-t', 'json'))
    source_by_key = {key: source for key, _, source in stripped}
    for block in doc['blocks']:
        if block['t'] == 'Para' and len(block['c']) == 1 and block['c'][0]['t'] == 'Str' and block['c'][0]['c'].startswith(sep):
            key = block['c'][0]['c'][len(sep):]
            if key not in source_by_key or key in fragments:
                raise ValueError(f'分块标识冲突：{paper.title} {key}')
            fragments[key] = []
        else:
            fragments[key].append(block)
    if set(fragments) != set(source_by_key):
        raise ValueError(f'{paper.title} Markdown 语法吞掉了分块边界')
    for key, blocks in fragments.items():
        for token in walk(blocks):
            tag = token['t']
            if tag == 'Math':
                mode, tex = token['c']
                math_requests.append([mode['t'] == 'DisplayMath', tex])
                math_nodes.append((key, token))
            elif tag == 'Str' and '$' in token['c']:
                manifest.setdefault(key, []).append({
                    'tex': token['c'], 'error': 'Markdown 文本残留公式定界符，未进入 KaTeX',
                })
                token.update(t='RawInline', c=[
                    'html', f'<span class="formula-review" title="公式定界符待核">{escape(token["c"])}</span>',
                ])
            elif tag == 'Image':
                token['c'][2][0] = write_asset(paper, source_by_key[key], token['c'][2][0])
                token['c'][0] = ['', [], [['loading', 'lazy']]]
                if not token['c'][1]:
                    token['c'][1] = [{'t': 'Str', 'c': '原稿题图'}]
            elif tag == 'Link':
                token.update(t='Span', c=[['', [], []], token['c'][1]])
            elif tag in ('RawInline', 'RawBlock'):
                token['c'] = ['html', safe_raw(token['c'][1])]
            elif tag == 'Header':
                level, _, inlines = token['c']
                token['c'] = [max(4, level), ['', ['unnumbered'], []], inlines]
    katex = ROOT / 'FY27分类汇编/vendor/katex/katex.min.js'
    js = """
const katex = require(process.argv[1]);
const fs = require('node:fs');
const formulas = JSON.parse(fs.readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify(formulas.map(([displayMode, tex]) => {
  try {
    return [katex.renderToString(tex, {displayMode, strict: 'ignore', trust: false, maxExpand: 500, maxSize: 20}), null];
  } catch (error) {
    return [null, error.message];
  }
})));
"""
    rendered = subprocess.run(['node', '-e', js, str(katex)], input=json.dumps(math_requests), text=True, capture_output=True, check=True)
    for (key, token), (_, tex), (html, error) in zip(math_nodes, math_requests, json.loads(rendered.stdout), strict=True):
        if error:
            manifest.setdefault(key, []).append({'tex': tex, 'error': error})
            html = f'<span class="formula-review">〔公式待核〕<code>{escape(tex)}</code></span>'
        token.update(t='RawInline', c=['html', html])
    delimiter = '<!-- IMPORTSEGMENT2024 -->'
    doc['blocks'] = []
    for key, blocks in fragments.items():
        doc['blocks'].extend(blocks)
        doc['blocks'].append({'t': 'RawBlock', 'c': ['html', delimiter]})
    output = pandoc(json.dumps(doc, ensure_ascii=False), '-f', 'json', '-t', 'html5', '--wrap=none')
    pages = dict(zip(fragments, (item.strip() for item in output.split(delimiter)[:-1]), strict=True))
    return pages, manifest


PARAGRAPH = re.compile(r'<p(?:\s[^>]*)?>.*?</p>', re.S)
OPTION_START = re.compile(r'^\s*([ABCD])[.．、]')


def group_options(html, layout):
    """把连续的 A–D 段落包成选项区，保留题干与其他段落不动。"""
    if layout not in {'short', 'long'}:
        return html
    blocks = list(PARAGRAPH.finditer(html))
    output = []
    position = 0
    index = 0
    while index < len(blocks):
        run = []
        cursor = index
        while cursor < len(blocks) and len(run) < 4:
            block = blocks[cursor]
            plain = re.sub(r'<[^>]+>', '', block.group(0))
            match = OPTION_START.match(plain)
            if not match or match.group(1) != OPTION_LETTERS[len(run)]:
                break
            if run and html[blocks[cursor - 1].end():block.start()].strip():
                break
            run.append(block)
            cursor += 1
        if len(run) == 4:
            output.append(html[position:run[0].start()])
            output.append(f'<div class="options-grid {layout}">')
            output.append(''.join(item.group(0) for item in run))
            output.append('</div>')
            position = run[-1].end()
            index = cursor
        else:
            index += 1
    output.append(html[position:])
    return ''.join(output)


def make_page(paper, fragments, formula_issues, teacher):
    edition = '教师版' if teacher else '学生版'
    other = '学生版' if teacher else '教师版'
    switch = f'<a id="version-link" href="{other}.html">切换{other}</a>' if paper.student else ''
    switch_script = '''<script>
(() => {
  const key = 'version-switch-anchor';
  const link = document.getElementById('version-link');
  if (!link) return;
  const pending = sessionStorage.getItem(key);
  if (pending && /^#q\\d+$/.test(pending)) {
    sessionStorage.removeItem(key);
    link.href = link.getAttribute('href') + pending;
    if (location.hash !== pending) location.replace(location.pathname + pending);
    return;
  }
  link.addEventListener('click', () => {
    const anchored = /^#q\\d+$/.test(location.hash) ? location.hash : '';
    if (anchored) {
      sessionStorage.setItem(key, anchored);
      link.href = link.getAttribute('href').split('#')[0] + anchored;
    } else {
      sessionStorage.removeItem(key);
    }
  });
})();
</script>''' if paper.student else ''
    has_matched_answers = any(f'aa{question.number}' in fragments for question in paper.questions)
    controls = '<span class="controls" data-enhancement hidden><button type="button" id="open-all">展开全部答案</button> <button type="button" id="close-all">收起全部答案</button></span>' if teacher and (has_matched_answers or any(question.answer for question in paper.questions)) else ''
    notes = ['由本地 Markdown 识别稿导入，已按原卷证据修订部分内容，尚未完成全卷逐式校订；请勿作为正式下发稿。']
    if not paper.student:
        notes.append('第 12 题缺少可靠题干，暂不提供学生版。')
    if paper.round_name == '二模' and paper.district in {'宝山', '崇明', '金山', '长宁', '闵行'}:
        notes.append('源文件正文未标明区名，暂按文件名编目。')
    if teacher and paper.appendix:
        notes.append('原稿卷末参考答案完整保留在 <a href="#answers">卷末答案</a>；' + ('可确认的题目另附按题匹配答案。' if has_matched_answers else '当前未可靠确认逐题归属，未做匹配。'))
    article = []
    for section, (low, high, label) in enumerate(SECTIONS, 1):
        article.append(f'<h2 id="class-{section}">{label}</h2>')
        for question in paper.questions[low - 1:high]:
            key = f'q{question.number}'
            answer = f'a{question.number}'
            issues = list(question.issues)
            if key in formula_issues:
                issues.append(f'题干有 {len(formula_issues[key])} 处公式无法可靠渲染，原文标注保留。')
            article.append(f'<h3 id="{key}">第 {question.number} 题</h3>')
            if question.prompt:
                prompt_html = group_options(fragments[key], getattr(question, 'options_layout', ''))
                article.append(f'<div class="prompt">{prompt_html}</div>')
            if issues:
                article.append(f'<p class="issue">{escape(" ".join(issues))}</p>')
            if teacher and answer in fragments:
                summary = 'OCR 残片（归属未核）' if getattr(question, 'answer_unassigned', False) else '答案与解析'
                opened = '' if getattr(question, 'answer_unassigned', False) else ' open'
                article.append(f'<details class="source-answer"{opened}><summary>{summary}</summary><div>{fragments[answer]}</div></details>')
            matched_answer = f'aa{question.number}'
            if teacher and matched_answer in fragments:
                article.append(f'<details id="{matched_answer}" class="source-answer matched-answer" open><summary>卷末参考答案</summary><div>{fragments[matched_answer]}</div></details>')
    appendix = ''
    if teacher and 'appendix' in fragments:
        appendix_note = ''
        if (paper.round_name, paper.district) == ('二模', '静安'):
            appendix_note = '<p class="issue">原始 OCR 附录第 18–20 题有公式错位；请以题卡内校对后的参考答案为准。</p>'
        appendix += f'<details id="answers" class="source-answer"><summary>展开原始卷末参考答案</summary><div>{appendix_note}{fragments["appendix"]}</div></details>'
    if teacher and 'supplement' in fragments:
        appendix += f'<details class="source-answer"><summary>展开同卷独立解析稿（待校）</summary><div>{fragments["supplement"]}</div></details>'
    outline = ''.join(f'<a href="#q{number}">第 {number} 题</a> ' for number in range(1, 22))
    prefix = '../../../'
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{paper.title} · {edition}（OCR 待校）</title>
<link rel="stylesheet" href="{prefix}FY27分类汇编/vendor/katex/katex.min.css">
<link rel="stylesheet" href="{prefix}多年度分类汇编扩展/阅读模板/多年度阅读.css">
<link rel="stylesheet" href="../../模卷阅读.css"></head><body data-mode="{edition}">
<a class="skip-link" href="#paper">跳到试卷</a>
<header class="top"><div class="top-inner"><a data-level="home" href="{prefix}index.html#papers">首页目录</a><span>{paper.title}</span>{switch}</div></header>
<main class="layout">
<aside class="side" aria-label="试题目录"><h2>试题目录</h2><nav id="outline">{outline}</nav></aside>
<div class="page" id="paper" tabindex="-1">
<div class="hero"><h1>{paper.title}数学试卷</h1><p>{edition} · OCR 待校</p><p class="draft">{' '.join(notes)}</p></div>
<div class="reader-tools" data-enhancement hidden><label for="question-search">搜题</label> <input id="question-search" type="search" placeholder="题号或关键词（如 q18）"><span id="search-status" role="status"></span></div>
{controls}
<p id="empty-result" hidden>没有匹配的题目。</p>
<article class="read">{''.join(article)}</article>
{f'<section class="read source-appendix" aria-label="卷末资料">{appendix}</section>' if appendix else ''}
<footer class="source-credit">来源：{escape(paper.path.name)}</footer>
</div></main><script src="{prefix}多年度分类汇编扩展/阅读模板/多年度阅读.js" defer></script>{switch_script}
</body></html>
'''


def source_record(path, root):
    return {'source': path.relative_to(root).as_posix(), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def describe(paper, root):
    record = dict(source_record(paper.path, root), district=paper.district, round=paper.round_name, student=paper.student)
    record['question_lines'] = [question.line for question in paper.questions]
    record['missing_prompts'] = [question.number for question in paper.questions if not question.prompt]
    record['answer_appendix_line'] = paper.appendix_line
    if paper.supplement:
        record['supplement'] = source_record(paper.supplement, root)
    return record


def sync(path, content, check):
    if isinstance(content, str):
        if path.suffix == '.html':
            content = wire(path.relative_to(ROOT), content)
        content = content.encode('utf-8')
    if path.is_file() and path.read_bytes() == content:
        return
    if check:
        raise ValueError(f'生成物需要同步：{path.relative_to(ROOT)}')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)


def main():
    parser = argparse.ArgumentParser(description='从指定的本地 OCR 源稿生成 2024 届一模、二模待校阅读页。')
    parser.add_argument('source', type=Path, help='包含 2024届一模、2024届二模 的目录')
    parser.add_argument('--review-data', type=Path, default=DEFAULT_REVIEW_DATA, help='补丁与答案锚点目录')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--inspect', action='store_true', help='只检查题号、切分边界和源稿指纹')
    mode.add_argument('--check', action='store_true', help='重建比较，不写入站点')
    mode.add_argument('--record-sources', action='store_true', help='输出来源指纹清单至 stdout，供人工核对')
    args = parser.parse_args()
    papers = [parse_paper(args.source, district, round_name) for round_name in ROUNDS for district in DISTRICTS]
    sources = [describe(paper, args.source) for paper in papers]
    if args.record_sources:
        print(json.dumps(sources, ensure_ascii=False, indent=2))
        return
    lock = OUTPUT / 'sources.json'
    if json.loads(lock.read_text(encoding='utf-8')) != sources:
        parser.error('源稿指纹或题目边界已变更，请检查来源清单及例外行号后再构建。')
    if args.inspect:
        for item in sources:
            print(item['round'], item['district'], item['question_lines'], '卷末', item['answer_appendix_line'], '缺题干', item['missing_prompts'])
        return
    answer_dir = Path(os.environ.get('MOCK_ANSWER_DIR', args.review_data))
    patch_file = args.review_data / 'patches.json'
    review_files = [patch_file, *(answer_dir / f'answers-{district}.json' for district in DISTRICTS if district != '嘉定')]
    missing = [str(path) for path in review_files if not path.is_file()]
    if missing:
        parser.error('缺少校订输入，请检查 --review-data：' + '、'.join(missing))
    patches = load_patches(patch_file)
    applied_by_paper = {}
    for paper in papers:
        applied_by_paper[(paper.round_name, paper.district)] = apply_review_patches(paper, patches, answer_dir)
        finalize_options(paper)
    total_formulas = 0
    total_images = set()
    report = []
    for paper in papers:
        applied = applied_by_paper[(paper.round_name, paper.district)]
        fragments, formula_issues = render_fragments(paper)
        if not paper.student and all(question.prompt for question in paper.questions):
            paper.student = not any(
                question.issues or f'q{question.number}' in formula_issues or EXPLICIT_ANSWER.search(question.prompt)
                for question in paper.questions
            )
            if paper.student:
                student_html = make_page(paper, fragments, formula_issues, False)
                heads = [int(number) for number in re.findall(r'<h3 id="q(\d+)"', student_html)]
                if heads != list(range(1, 22)) or student_html.count('<div class="prompt">') != 21 \
                        or re.search(r'<details\b|class="(?:source-answer|matched-answer)\b', student_html):
                    raise ValueError(f'{paper.title} 恢复的学生版含答案或题目结构异常')
        total_formulas += sum(map(len, formula_issues.values()))
        total_images.update(paper.images)
        issues = {str(question.number): question.issues for question in paper.questions if question.issues}
        report.append({
            'paper': paper.title,
            'round': paper.round_name,
            'district': paper.district,
            'student': paper.student,
            'question_issues': issues,
            'formula_issues': formula_issues,
            'patches': [item['id'] for item in applied],
        })
        folder = OUTPUT / paper.round_name / paper.district
        sync(folder / '教师版.html', make_page(paper, fragments, formula_issues, True), args.check)
        if paper.student:
            sync(folder / '学生版.html', make_page(paper, fragments, formula_issues, False), args.check)
        for name, data in paper.images.items():
            sync(OUTPUT / 'images' / name, data, args.check)
    sync(OUTPUT / 'review.json', json.dumps(report, ensure_ascii=False, indent=2) + '\n', args.check)
    print(f'{len(papers)} 套，{sum(paper.student for paper in papers)} 个学生版，{len(total_images)} 张不重复源图，{total_formulas} 处公式待核，{len(patches)} 条补丁')


if __name__ == '__main__':
    main()
