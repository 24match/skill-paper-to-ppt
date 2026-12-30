# 输出与依赖

在技能目录用同一 Python 环境运行。缺依赖时可执行 `python -m pip install -r requirements.txt`。PPTX 依赖 python-pptx，配置依赖 PyYAML，Word 正文和 PDF 文本层分别使用 python-docx 和 pypdf，图表提取使用 Pillow 与 PyMuPDF。预览需要可用的演示软件，见[验收与复核](evaluation.md)。

- 主输出为 `deck.pptx`、`deck.json` 和 `deck.validation.json`。同目录同名产物会更新，改稿时使用独立输出目录。图片与清单一起保存。
- 直接从论文提取初稿可选 `--school`、`--discipline`、`--purpose`、`--pages`。已编排清单用 `--spec`，见[逐页清单](schema.md)。
- 明确需要附加提纲时，指定 `--engine typst` 增加 `deck.typ`，或 `--engine beamer` 增加 `deck.tex`。两者均保留 PPTX。这些提纲仅含文本和图片路径提示，表格、形状、原生数学排版和精确位置需要单独处理。未经编译不得声称已验证源稿版面。
- 如果脚本提示缺图或解析失败，检查清单所在目录、图片路径、文件格式和文本层。禁止将二进制文件当作纯文本读取。
