# 学校与主题

1. 用户指定主题时用该方案。用户指定学校色值时传入 `--brand-color "#123456"`，可重复一次指定辅助色，也接受 `"rgb(26,58,92)"`。两者同时给出时采用指定主题并保留校色记录。
2. 只给学校时先检查 [config.yaml](../assets/config.yaml) 中 `schools` 的全称匹配。可依据用户给出的学校规范或可核实的学校官网补充色值，将网址写入 `school.source_url`，`color_source` 记为 `official-guide`。不要将论文内容发给检索服务。
3. 无依据时按 `recommendations` 中学科、场景、蓝色的顺序回退。告诉用户这是通用推荐。脚本本身只读取本地资料。
4. 需长期自定义时可将配置中的 `schools: {}` 替换为下列结构，示例值仅用于说明。单次汇报直接在清单 `school` 中指定，避免修改公共配置。

```yaml
schools:
  示例大学:
    brand_colors: ["#123456", "#387CAD"]
    color_source: user-provided
```

预设有蓝 `blue`、红 `red`、绿 `green`、紫 `purple`、青 `teal`。用 `--theme purple` 切换，用 `--theme auto` 重算。旧清单更换学校时同步清除旧校色、来源、推荐理由及封面旧校名。逐项核对手动指定颜色的对象和浅色品牌下的文字对比度。
