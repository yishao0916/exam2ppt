# exam2ppt

把 Word / PDF 试卷批量转换成 PPTX 的小工具：**一题一页，文字可编辑**。

老师备课时经常需要把纸质试卷或 Word 讲义搬到课件里。手工复制粘贴很慢，
这个工具帮你自动完成：识别题号 → 拆成一道道题 → 每道题生成一页幻灯片。

## 特性

- 📄 支持 `.docx` 和 `.pdf` 两种输入
- ✏️ 文字版试卷：题干可编辑，配图自动等比缩放
- 🖼️ 扫描件 PDF：自动降级为「一页一张原图」保真模式
- 🔍 轻量题号识别，不依赖大模型、不联网
- 🈶 中文字体友好（默认微软雅黑）
- 🧩 代码简单，方便二次开发

## 安装

需要 Python 3.9+。

```bash
git clone https://github.com/yishao0916/exam2ppt.git
cd exam2ppt
pip install -r requirements.txt
```

## 用法

```bash
# 基本：Word 转 PPT
python -m exam2ppt 数学期中.docx

# 指定输出路径
python -m exam2ppt 数学期中.pdf -o 课件.pptx

# 自定义封面标题 + 追加答案页
python -m exam2ppt 试卷.docx --title "高三一模讲评" --with-answer

# 扫描件提高清晰度（默认 144 dpi）
python -m exam2ppt 扫描卷.pdf --dpi 200
```

不写 `-o` 时，输出到输入文件同目录、同名 `.pptx`。

### 命令行参数

| 参数 | 说明 |
| --- | --- |
| `input` | 输入试卷（`.docx` / `.pdf`） |
| `-o, --output` | 输出 `.pptx` 路径 |
| `--title` | 自定义封面标题 |
| `--with-answer` | 若识别到「答案：」等行，末尾追加答案页 |
| `--dpi` | 扫描件 PDF 渲染精度，默认 144 |
| `-v, --version` | 查看版本 |

## 识别规则

工具用一组可解释的正则做切分，规则在 `exam2ppt/splitter.py`：

- **题号**：`1.` `（2）` `三、` `第4题` `【5】` 等行首形式
- **答案行**：`答案：` `答：` `解析：` `【答案】`
- **排除项**：选项行 `A. B. C. D.` 和小数 `3.14` 不会被误切成新题

如果整份材料没识别出任何题号，会退化为「全文作为一题」，保证内容不丢。

## 项目结构

```
exam2ppt/
├── exam2ppt/
│   ├── models.py         # 数据模型 Exam / Question
│   ├── splitter.py       # 题号切分逻辑
│   ├── readers.py        # Word / PDF 读取
│   ├── pptx_writer.py    # PPT 生成
│   ├── cli.py            # 命令行入口
│   └── __main__.py       # python -m exam2ppt
├── examples/             # 示例试卷
├── tests/                # 单元测试
├── requirements.txt
└── LICENSE
```

## 局限

- 旧版 `.doc` 不支持，请先另存为 `.docx`
- 复杂公式、矢量图可能还原不完美，建议核对输出
- 扫描件需本地已装字体，图片模式下不可编辑文字

## 测试

```bash
python -m pytest tests/ -q
```

## License

[MIT](LICENSE)
