"""题号切分单元测试。运行：python -m pytest tests/ -q"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from exam2ppt.splitter import (
    Block,
    detect_answer,
    detect_question_number,
    split_blocks,
)


def test_detect_question_number():
    assert detect_question_number("1. 下列哪个正确？") == ("1", "下列哪个正确？")
    assert detect_question_number("（2）填空") == ("2", "填空")
    assert detect_question_number("三、计算题") == ("三", "计算题")
    assert detect_question_number("第4题 证明") == ("4", "证明")
    assert detect_question_number("【5】作图") == ("5", "作图")


def test_option_not_question():
    assert detect_question_number("A. 苹果") is None
    assert detect_question_number("(B) 香蕉") is None
    assert detect_question_number("3.14 是圆周率") is None


def test_detect_answer():
    assert detect_answer("答案：B") == "B"
    assert detect_answer("【答案】x=2") == "x=2"
    assert detect_answer("解析：因为...") == "因为..."
    assert detect_answer("题干一句话") is None


def test_split_blocks():
    blocks = [
        Block("text", "1. 1+1=?", 0),
        Block("text", "A. 1", 1),
        Block("text", "B. 2", 2),
        Block("text", "答案：B", 3),
        Block("text", "2. 2+2=?", 4),
        Block("text", "答案：4", 5),
    ]
    qs = split_blocks(blocks)
    assert len(qs) == 2
    assert qs[0].number == "1"
    assert qs[0].answer == "B"
    assert "A. 1" in qs[0].text
    assert qs[1].number == "2"
    assert qs[1].answer == "4"


def test_no_question_number_fallback():
    blocks = [Block("text", "一段没有题号的文字", 0)]
    qs = split_blocks(blocks)
    assert len(qs) == 1
    assert "没有题号" in qs[0].text


if __name__ == "__main__":
    test_detect_question_number()
    test_option_not_question()
    test_detect_answer()
    test_split_blocks()
    test_no_question_number_fallback()
    print("all tests passed")
