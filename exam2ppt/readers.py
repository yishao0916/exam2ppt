"""读取 Word / PDF，输出统一的 Block 序列（或直接产出图片模式试卷）。"""

from __future__ import annotations

import os
import tempfile
from typing import List, Tuple

from .models import Exam, Question
from .splitter import Block, split_blocks


def _make_workdir() -> str:
    """创建用于存放提取图片的临时目录（由调用方负责清理）。"""
    return tempfile.mkdtemp(prefix="exam2ppt_")


# --------------------------------------------------------------------------- #
# Word (.docx)
# --------------------------------------------------------------------------- #
def _iter_inner_content(document, workdir: str) -> List[Block]:
    """按文档正文顺序遍历段落与内嵌图片。

    Word 的图片挂在 run 里，python-docx 不直接给顺序，
    所以这里走底层 XML：paragraph._p 的所有 a:blip 即为图片引用。
    """
    from docx.oxml.ns import qn

    blocks: List[Block] = []
    order = 0

    # 正文中的段落（含表格单元格里的段落），按 XML 文档顺序
    body = document.element.body
    for p in body.iter(qn("w:p")):
        # 文本
        text = "".join(node.text or "" for node in p.iter(qn("w:t")))
        if text.strip():
            blocks.append(Block(kind="text", value=text, order=order))
            order += 1

        # 图片
        seen = set()
        for blip in p.iter(qn("a:blip")):
            rid = blip.get(qn("r:embed"))
            if not rid or rid in seen:
                continue
            seen.add(rid)
            try:
                image_part = document.part.related_parts[rid]
                ext = image_part.ext or "png"
                img_path = os.path.join(workdir, f"img_{order:04d}.{ext}")
                with open(img_path, "wb") as f:
                    f.write(image_part.blob)
                blocks.append(Block(kind="image", value=img_path, order=order))
                order += 1
            except (KeyError, AttributeError):
                continue

    return blocks


def read_docx(path: str, workdir: str | None = None) -> Exam:
    """读取 .docx 试卷。"""
    try:
        from docx import Document
    except ImportError as exc:
        raise RuntimeError("缺少 python-docx，请先 pip install python-docx") from exc

    workdir = workdir or _make_workdir()
    document = Document(path)
    blocks = _iter_inner_content(document, workdir)

    title = os.path.splitext(os.path.basename(path))[0]
    # 第一个非空段落作为标题候选（前 30 字，且不含题号）
    for b in sorted(blocks, key=lambda x: x.order):
        if b.is_text and len(b.value.strip()) <= 30:
            title = b.value.strip()
            break

    return Exam(
        title=title,
        questions=split_blocks(blocks),
        source_format="docx",
    )


# --------------------------------------------------------------------------- #
# PDF (.pdf)
# --------------------------------------------------------------------------- #
def _render_page_to_image(page, workdir: str, index: int, dpi: int = 144) -> str:
    """把 PDF 某页渲染成 PNG（扫描件保真模式）。"""
    import pymupdf

    pix = page.get_pixmap(matrix=pymupdf.Matrix(dpi / 72, dpi / 72), alpha=False)
    img_path = os.path.join(workdir, f"page_{index:04d}.png")
    pix.save(img_path)
    return img_path


def read_pdf(path: str, workdir: str | None = None, dpi: int = 144) -> Exam:
    """读取 .pdf 试卷。

    判定策略：若整份 PDF extractable 文字极少（< 每页 15 字符），
    视为扫描件 -> 图片模式；否则按文字提取 + 题号切分。
    """
    try:
        import pymupdf as fitz
    except ImportError as exc:
        raise RuntimeError("缺少 PyMuPDF，请先 pip install PyMuPDF") from exc

    workdir = workdir or _make_workdir()
    document = fitz.open(path)
    title = os.path.splitext(os.path.basename(path))[0]

    # 先统计可提取文字量
    total_chars = 0
    for page in document:
        total_chars += len(page.get_text("text").strip())
    avg_chars = total_chars / max(1, len(document))

    # 扫描件 / 图片型 PDF -> 保真图片模式
    if avg_chars < 15:
        page_images = [
            _render_page_to_image(page, workdir, i, dpi=dpi)
            for i, page in enumerate(document)
        ]
        return Exam(title=title, source_format="pdf", page_images=page_images)

    # 文字版 -> 提取文字与图片，按阅读顺序排成 Block
    blocks: List[Block] = []
    order = 0
    for page in document:
        # 文本块，按 PDF 给的 bbox 顺序（PyMuPDF 已基本按阅读顺序）
        text = page.get_text("text")
        for line in text.splitlines():
            if line.strip():
                blocks.append(Block(kind="text", value=line, order=order))
                order += 1

        # 内嵌图片
        for img_index, img in enumerate(page.get_images(full=True)):
            xref = img[0]
            try:
                base = document.extract_image(xref)
                ext = base.get("ext", "png")
                img_path = os.path.join(workdir, f"pdfimg_{order:04d}.{ext}")
                with open(img_path, "wb") as f:
                    f.write(base["image"])
                blocks.append(Block(kind="image", value=img_path, order=order))
                order += 1
            except Exception:
                continue

    # 第一个短文本行作为标题候选（题号行、答案行不算）
    from .splitter import detect_answer, detect_question_number
    for b in sorted(blocks, key=lambda x: x.order):
        if not b.is_text:
            continue
        line = b.value.strip()
        if (0 < len(line) <= 30
                and detect_question_number(line) is None
                and detect_answer(line) is None):
            title = line
            break

    questions = split_blocks(blocks)
    return Exam(title=title, questions=questions, source_format="pdf")


# --------------------------------------------------------------------------- #
# 统一入口
# --------------------------------------------------------------------------- #
def read_exam(path: str, workdir: str | None = None, dpi: int = 144) -> Exam:
    """根据扩展名自动选择读取器。"""
    ext = os.path.splitext(path)[1].lower()
    if ext in (".docx", ".doc"):
        if ext == ".doc":
            raise ValueError("暂不支持旧版 .doc，请另存为 .docx")
        return read_docx(path, workdir)
    if ext == ".pdf":
        return read_pdf(path, workdir, dpi=dpi)
    raise ValueError(f"不支持的文件格式：{ext}（仅支持 .docx / .pdf）")
