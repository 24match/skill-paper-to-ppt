# 逐页清单

只需提供一份 UTF-8 JSON。下例是可构建的单页示意，数字和学校均为虚构，仅用于说明结构。

```json
{
  "title": "样点分布",
  "purpose": "defense",
  "discipline": "agriculture",
  "school": {"name": "示例大学", "brand_colors": []},
  "engine": "pptx",
  "revision": 1,
  "change_log": [],
  "slides": [
    {
      "id": "sampling",
      "layout": "table",
      "source_pages": [6],
      "elements": [
        {"id":"heading","type":"text","text":"两类样地各取三个样点","x":0.07,"y":0.07,"w":0.86,"h":0.12,"font_size":26},
        {"id":"data","type":"table","rows":[["类型","样点数"],["林地","3"],["草地","3"]],"x":0.10,"y":0.27,"w":0.80,"h":0.40,"source":"示例.pdf#page=6"},
        {"id":"caption","type":"caption","text":"资料来源  表 2 · 样点分布","x":0.10,"y":0.73,"w":0.80,"h":0.08,"font_size":14}
      ]
    }
  ]
}
```

- `slides` 按播放顺序排列。页面 `id` 全局唯一，元素 `id` 在页内唯一。用稳定字符串，避免纯数字。页码从 1 开始。`source_pages` 仅用于真实原文页码，其余用空数组。
- `elements` 按从底层到顶层绘制。每个元素给出 `id/type/x/y/w/h`。坐标从左上角起，宽高为页面比例，尺寸为正，边界不超过 1。`locked: true` 禁止自动修复该对象。仅有意衬底可用 `background: true` 免于相交检查。
- `text`、`caption`、`equation` 用 `text`，可选 `font`、`font_size`（磅）、`min_font_size`、`bold`、`color`、`fill` 和 `line`。公式以线性文本显示。`source` 标出证据位置，跨段可用 `sources`，投影可见的来源另用 caption。
- `image` 的 `src` 使用相对清单的本地图片路径。图片等比放入指定区域。`table` 的 `rows` 为非空等列二维数组，首行为表头。`shape` 的 `shape` 可用 `rect` 或 `round_rect`，可设 `fill/line/line_width`。
- `theme` 可省略以自动推荐。`warnings` 存储提取和内容限制，`change_log` 记录修改，`repair_log` 记录版面修复。
## 自动布局输入

新建时可先写以下简版清单。示例数据为虚构。不要在同一页混用内容字段和手工元素，已有 elements 时脚本沿用元素坐标。

~~~json
{
  "title": "样点分布",
  "style": "minimal",
  "theme": "green",
  "slides": [
    {"id":"cover","layout":"cover","title":"样点分布","body":"示例大学 · 开题汇报"},
    {"id":"method","title":"研究路线","items":["划分样区","记录地形","复核采样密度"]},
    {
      "id":"counts",
      "title":"两类样地各有三个样点",
      "chart":{"kind":"column","categories":["林地","草地"],"series":{"样点数":[3,3]},"unit":"个"},
      "source":"示例.pdf#page=6",
      "caption":"表 2 · 样点分布（模拟数据）",
      "notes":"先说明选点依据，再解释为何采用相同的样点数。"
    }
  ]
}
~~~

图表的 series 为名称到数值数组的映射，按 categories 顺序排列，每组数值的个数必须与分类数一致。已展开的清单使用 type 为 chart 的元素，图表参数仍放在 chart 字段中。不得从图片推测小数、标准差或缺测值。原生图表含嵌入式数据，可在 PowerPoint 中编辑。

图片使用 image 字段指向相对清单路径，例如 "media/fig1.png"。页面级 notes 保存实际讲稿，source 或 sources 保存证据，seconds 为本页建议用时。生成结果 deck.json 已展开为坐标元素，后续改稿沿用该文件。
