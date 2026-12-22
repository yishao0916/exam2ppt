"""题号切分：把一串带顺序的内容块切分成一道道题。

只做轻量、可解释的启发式识别，不依赖任何模型：
- 识别行首题号（1. / （2） / 三、 / 第4题 等）
- 识别答案行（答案：/ 答：/ 【答案】/ 解析：）
- 明确排除选项行（A. B. C. D.）与小数，避免误切成新题
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional, Tuple

# 内容块：reader 读完按顺序产出，splitter 消费
@dataclass
class Block:
    kind: str            # "text" 或 "image"
    value: str           # 文本内容 或 图片路径
    order: int = 0       # 阅读顺序

    @property
    def is_text(self) -> bool:
        return self.kind == "text"


# 题号：行首，允许前面有空白
_Q_NUM = r"[0-9０-９]+|[一二三四五六七八九十百]+"
QUESTION_PATTERNS = [
    re.compile(rf"^\s*第\s*({_Q_NUM})\s*题"),          # 第1题 / 第 三 题
    re.compile(rf"^\s*[（(]\s*({_Q_NUM})\s*[)）]"),    # （1） / (2)
    re.compile(rf"^\s*【\s*({_Q_NUM})\s*】"),            # 【1】
    re.compile(rf"^\s*({_Q_NUM})\s*[.．、]"),           # 1. / 1、/ 三、
    re.compile(rf"^\s*({_Q_NUM})\s*[）)]"),             # 1） / 2)
]

# 选项行：A. / (A) / A、   ——命中即认为不是新题
OPTION_RE = re.compile(r"^\s*[（(]?\s*[A-Da-dＡ-Ｄ]\s*[)）.．、]")

# 小数：3.14 这类，避免把 "3.14" 当成 3 题
DECIMAL_RE = re.compile(r"^\s*\d+[.．]\d")

# 答案/解析行
ANSWER_RE = re.compile(
    r"^\s*(?:【?\s*(?:参考)?答案\s*】?\s*[:：]?|答\s*[:：]|解析\s*[:：]?|解\s*[:：])\s*(.*)$"
)


def detect_question_number(line: str) -> Optional[Tuple[str, str]]:
    """返回 (题号, 去掉题号后的剩余文本)；不是题号则返回 None。"""
    if not line.strip():
        return None
    if OPTION_RE.match(line) or DECIMAL_RE.match(line):
        return None
    for pattern in QUESTION_PATTERNS:
        m = pattern.match(line)
        if m:
            number = m.group(1)
            rest = line[m.end():].lstrip(" 　:：.．、")
            return number, rest
    return None


def detect_answer(line: str) -> Optional[str]:
    """是答案行则返回答案正文，否则返回 None。"""
    m = ANSWER_RE.match(line)
    if m:
        return m.group(1).strip()
    return None


def split_blocks(blocks: List[Block]) -> List["Question"]:
    """把内容块切成题目列表。

    没有识别到任何题号时，退化为「整份材料作为一题的题干」，
    保证不会丢内容。
    """
    # 延迟导入避免循环（models 不依赖 splitter，这里只是保险）
    from .models import Question

    ordered = sorted(blocks, key=lambda b: b.order)
    questions: List[Question] = []
    current: Optional[Question] = None
    preamble: List[str] = []   # 首个题号之前的文字（标题/说明），不应算作一道题

    for block in ordered:
        if not block.is_text:
            if current is not None:
                current.images.append(block.value)
            continue

        for raw_line in block.value.splitlines():
            line = raw_line.rstrip().replace("\xa0", " ")  # 归一 PDF 不换行空格
            if not line.strip():
                continue

            ans = detect_answer(line)
            if ans is not None and current is not None:
                current.answer = ((current.answer or "") + "\n" + ans).strip()
                continue

            qnum = detect_question_number(line)
            if qnum is not None:
                number, rest = qnum
                current = Question(number=number)
                questions.append(current)
                if rest:
                    current.stem.append(rest)
                continue

            # 题号出现前的文字存为前言；出现后归入当前题
            if current is None:
                preamble.append(line.strip())
            else:
                current.stem.append(line.strip())

    questions = [q for q in questions if not q.is_empty()]

    # 兜底：整份材料没有任何题号时，把前言作为唯一一题，保证内容不丢
    if not questions and preamble:
        fallback = Question(number="")
        fallback.stem = preamble
        questions.append(fallback)

    return questions
