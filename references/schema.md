# 输出数据结构

`deck.json` 顶层字段：

```json
{
  "title": "论文标题",
  "school": {"name": "学校", "brand_colors": [], "color_source": "generic-recommendation"},
  "discipline": "engineering",
  "purpose": "defense",
  "engine": "typst",
  "theme": "blue",
  "revision": 1,
  "slides": [
    {
      "id": "s01-cover",
      "layout": "cover",
      "source_pages": [1],
      "elements": [
        {"id":"title","type":"text","text":"标题","x":0.08,"y":0.18,"w":0.84,"h":0.18,"font_size":32}
      ]
    }
  ],
  "warnings": [],
  "change_log": []
}
```

坐标是相对页面的左上角坐标，`x + w <= 1`、`y + h <= 1`。元素可有 `source`、`alt`、`caption`、`min_font_size`、`locked` 和 `fit` 字段。`locked: true` 的元素不应被自动修复。页码修改使用数组下标或 `id`，并在 `change_log` 中记录。
