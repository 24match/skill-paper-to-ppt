# 页面版式与自动选择

新页面可省略坐标和 `elements`，写 `title`、以下所列内容字段、可选的 `caption`、`notes` 与 `source`。默认 `layout: auto` 根据图表、表格、图片、公式、条目或正文进行选择。标题含计划、流程、结论等词时辅助判断。封面、目录、过渡和致谢需指明版式。

| layout | 所需字段与用途 |
| --- | --- |
| cover | 标题，`body` 放作者、院系、学校与汇报场景 |
| toc | `items` 目录，超过 5 项分两栏，最多 12 项 |
| divider | 章节名与一句主旨 |
| transition | 承上启下的研究问题 |
| thanks | 致谢和问答提示 |
| text | `body` 纯文段 |
| quote | `body` 引文，`caption` 注出处 |
| list | `items` 编号列表 |
| columns | `items` 分两栏，自左向右逐行排列 |
| comparison | `items` 两两比较，左侧突出 |
| matrix | `items` 推荐 4 项，形成四格矩阵 |
| timeline | `items` 里注明各阶段时间，最多 5 项横排，6 项纵排 |
| process | `items` 实验步骤或技术路线 |
| text-image | `body` 左文，`image` 右图 |
| image-text | `image` 左图，`body` 右文 |
| image-top | `image` 上图，`body` 下文 |
| full-image | `image` 大图，说明用 `caption` |
| equation | `equation` 线性公式，`body` 解释变量 |
| metric | `metric` 关键数字含单位，`body` 说明适用条件 |
| table | `rows` 表格含表头，可加短句 `body` |
| bar | `chart` 分类对比横条图 |
| column | `chart` 纵向柱图 |
| line | `chart` 有序趋势折线图 |
| conclusion | `body` 核心结论框 |

列表每栏最多 6 项。需要精准控制时使用[逐页清单](schema.md)的元素坐标。已有 `elements` 时直接使用元素；切换布局须把该页改写成上述内容字段并移除该页旧元素，保留 ID、来源及讲稿。
