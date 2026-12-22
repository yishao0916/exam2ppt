"""统一的数据模型。

Word 和 PDF 两条读取链路都把内容归一化成 Exam -> Question 结构，
再由 pptx_writer 统一生成幻灯片。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Question:
    """一道题。"""

    number: str = ""                 # 题号，如 "1" / "二" / "（3）"
    stem: List[str] = field(default_factory=list)   # 题干文本行
    images: List[str] = field(default_factory=list) # 本地图片路径
    answer: Optional[str] = None     # 答案/解析（可选）

    @property
    def text(self) -> str:
        return "\n".join(self.stem)

    def is_empty(self) -> bool:
        return not self.stem and not self.images


@dataclass
class Exam:
    """一份试卷。"""

    title: str = "试卷"
    questions: List[Question] = field(default_factory=list)
    source_format: str = ""          # "docx" / "pdf"

    # 图片模式：当 PDF 是扫描件、无法可靠提取文字时，
    # 用 page_images 保存每页渲染图，一页一张铺满幻灯片。
    page_images: List[str] = field(default_factory=list)

    @property
    def is_image_mode(self) -> bool:
        return bool(self.page_images) and not self.questions
