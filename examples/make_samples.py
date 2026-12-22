"""生成示例试卷（examples 目录）。

运行：python examples/make_samples.py
需要 python-docx 和 PyMuPDF。
"""

import os

HERE = os.path.dirname(os.path.abspath(__file__))

SAMPLE_LINES = [
    ("1. 计算：(-2) + 5 = ______。", "答案：3"),
    ("2. 下列图形中，是轴对称图形的是（  ）", "答案：B"),
    ("   A. 平行四边形   B. 等腰三角形   C. 梯形   D. 任意四边形", None),
    ("3. 解方程：2x + 3 = 11。", "答案：x=4"),
    ("4. 已知一个正方形的边长为 4cm，求它的面积。", "答案：16cm²"),
]


def make_docx():
    from docx import Document
    from docx.shared import Pt

    doc = Document()
    doc.add_heading("七年级数学随堂测试（示例）", level=0)
    for stem, ans in SAMPLE_LINES:
        doc.add_paragraph(stem)
        if ans:
            p = doc.add_paragraph(ans)
            for run in p.runs:
                run.font.size = Pt(10)
    path = os.path.join(HERE, "sample.docx")
    doc.save(path)
    print("生成", path)
    return path


def make_pdf():
    import pymupdf as fitz

    doc = fitz.open()
    page = doc.new_page(width=595, height=842)  # A4

    # china-s 是 PyMuPDF 内置简体中文字体，无需嵌入整套字体文件，PDF 体积小
    y = 80
    lines = ["七年级数学随堂测试（示例）"]
    for stem, ans in SAMPLE_LINES:
        lines.append(stem)
        if ans:
            lines.append(ans)
    for line in lines:
        page.insert_text((60, y), line, fontname="china-s", fontsize=13)
        y += 40

    path = os.path.join(HERE, "sample.pdf")
    doc.save(path)
    print("生成", path)
    return path


if __name__ == "__main__":
    make_docx()
    make_pdf()
