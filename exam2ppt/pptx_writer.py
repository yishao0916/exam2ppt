"""把 Exam 生成 PPTX：一题一页，文字可编辑。

版式约定（16:9）：
- 顶部：题号标签
- 中部偏上：题干文本
- 下部：题目配图（等比缩放，不变形）
- 扫描件模式：一页一张原图铺满
- 末尾可选：答案页
"""

from __future__ import annotations

import os
from typing import List

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

from .models import Exam, Question

# 16:9
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

INK = RGBColor(0x1A, 0x1A, 0x1A)
MUTED = RGBColor(0x88, 0x88, 0x88)
FONT = "Microsoft YaHei"


def _add_text(slide, text: str, x, y, w, h, size: int,
              color=INK, bold: bool = False, align=PP_ALIGN.LEFT,
              anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(x, y, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return box


def _add_image_fit(slide, path: str, x, y, max_w, max_h):
    """等比缩放图片，居中放进给定框，不拉伸。"""
    from PIL import Image

    with Image.open(path) as im:
        iw, ih = im.size
    ratio = min(max_w / iw, max_h / ih)
    w = int(iw * ratio)
    h = int(ih * ratio)
    px = x + int((max_w - w) / 2)
    py = y + int((max_h - h) / 2)
    slide.shapes.add_picture(path, Emu(px), Emu(py), Emu(w), Emu(h))


def _new_slide(prs: Presentation):
    return prs.slides.add_slide(prs.slide_layouts[6])  # 空白版式


def _add_question_slide(prs: Presentation, q: Question, index: int):
    slide = _new_slide(prs)

    # 题号
    label = f"第 {q.number} 题" if q.number else f"第 {index} 题"
    _add_text(slide, label, Inches(0.7), Inches(0.45), Inches(11), Inches(0.5),
              size=18, color=MUTED, bold=True)

    # 题干
    stem_y = Inches(1.05)
    stem_text = q.text if q.text else ""
    stem_h = Inches(3.0)
    if stem_text:
        _add_text(slide, stem_text, Inches(0.7), stem_y, Inches(12.0), stem_h,
                  size=26, color=INK, anchor=MSO_ANCHOR.TOP)

    # 配图区：题干下方，多张图横向均分
    if q.images:
        img_top = Inches(4.15)
        img_h = Inches(2.9)
        n = len(q.images)
        slot_w = int(Inches(12.0) / n)
        for i, img in enumerate(q.images):
            if os.path.exists(img):
                _add_image_fit(slide, img,
                               Inches(0.7) + i * slot_w, img_top,
                               slot_w, int(img_h))


def _add_answer_slide(prs: Presentation, answers: List[tuple]):
    slide = _new_slide(prs)
    _add_text(slide, "参考答案", Inches(0.7), Inches(0.45), Inches(11), Inches(0.5),
              size=18, color=MUTED, bold=True)
    lines = "\n".join(
        f"{num}  {ans}" if num else ans
        for num, ans in answers
    )
    _add_text(slide, lines, Inches(0.7), Inches(1.1), Inches(12.0), Inches(5.8),
              size=20, color=INK)


def write_pptx(exam: Exam, output_path: str, with_answer: bool = False) -> str:
    """生成 PPTX，返回输出路径。"""
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    # 封面
    cover = _new_slide(prs)
    _add_text(cover, exam.title, Inches(0.8), Inches(3.0), Inches(11.7), Inches(1.4),
              size=40, color=INK, bold=True, align=PP_ALIGN.CENTER,
              anchor=MSO_ANCHOR.MIDDLE)

    if exam.is_image_mode:
        # 扫描件：一页一张，铺满
        for img in exam.page_images:
            slide = _new_slide(prs)
            _add_image_fit(slide, img, Inches(0.3), Inches(0.3),
                           SLIDE_W - Inches(0.6), SLIDE_H - Inches(0.6))
    else:
        for i, q in enumerate(exam.questions, start=1):
            _add_question_slide(prs, q, i)

        if with_answer:
            answers = [(q.number, q.answer) for q in exam.questions if q.answer]
            if answers:
                _add_answer_slide(prs, answers)

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    prs.save(output_path)
    return output_path
