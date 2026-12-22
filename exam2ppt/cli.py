"""命令行入口：exam2ppt input.docx -o output.pptx"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
import tempfile

from . import __version__
from .readers import read_exam
from .pptx_writer import write_pptx


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="exam2ppt",
        description="把 Word / PDF 试卷转换成 PPTX（一题一页，文字可编辑）",
    )
    parser.add_argument("input", help="输入试卷文件（.docx 或 .pdf）")
    parser.add_argument("-o", "--output", help="输出 .pptx 路径，默认与输入同名")
    parser.add_argument(
        "--with-answer", action="store_true",
        help="若试卷中识别到答案，追加一页参考答案",
    )
    parser.add_argument(
        "--title", help="自定义封面标题，默认取文件名",
    )
    parser.add_argument(
        "--dpi", type=int, default=144,
        help="扫描件 PDF 渲染精度（默认 144）",
    )
    parser.add_argument("-v", "--version", action="version", version=f"exam2ppt {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    input_path = os.path.abspath(args.input)
    if not os.path.isfile(input_path):
        print(f"错误：找不到文件 {input_path}", file=sys.stderr)
        return 2

    if args.output:
        output_path = os.path.abspath(args.output)
    else:
        output_path = os.path.splitext(input_path)[0] + ".pptx"

    workdir = tempfile.mkdtemp(prefix="exam2ppt_")
    try:
        exam = read_exam(input_path, workdir=workdir, dpi=args.dpi)
        if args.title:
            exam.title = args.title

        write_pptx(exam, output_path, with_answer=args.with_answer)

        mode = "图片保真" if exam.is_image_mode else "可编辑"
        print(f"完成：{output_path}")
        print(f"  输入格式：{exam.source_format.upper()}")
        print(f"  生成模式：{mode}")
        print(f"  题目数量：{len(exam.page_images) if exam.is_image_mode else len(exam.questions)}")
        return 0
    except Exception as exc:  # noqa: BLE001 - CLI 顶层统一报错
        print(f"失败：{exc}", file=sys.stderr)
        return 1
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
