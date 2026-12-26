# 输出引擎说明

## PowerPoint PPTX

默认使用 `python-pptx` 生成可编辑的 `deck.pptx`。文本框、图片、页码和背景都保留为独立对象，便于用户在 PowerPoint 中继续修改。生成前运行版面验证，生成后可在 PowerPoint 或兼容演示软件中复核字体替换和图片裁切。

## Typst

按用户要求生成 `deck.typ`，使用固定 16:9 页面和页面分隔。复杂图表保留为 SVG/PNG 资源，公式使用 Typst 数学语法。Typst 源文件是辅助编辑路径，不替代 PPTX 主交付物。

## LaTeX Beamer

按用户要求生成 `deck.tex`，使用 `aspectratio=169`、`ctex`（中文）和 `amsmath`。图表使用 `graphicx`，表格使用 `booktabs`。公式和图表来源放在 frame 底部。Beamer 源文件是辅助编辑路径，不替代 PPTX 主交付物。

除非用户明确要求，否则不生成 PDF，也不把 PDF 作为交付物。
