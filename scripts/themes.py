"""Resolve a single palette for all renderers."""
from pathlib import Path
import re
import yaml

_HERE = Path(__file__).resolve().parent
_CONFIG_PATH = _HERE / "config.yaml" if (_HERE / "SKILL.md").is_file() else _HERE.parent / "assets/config.yaml"
CONFIG = yaml.safe_load(_CONFIG_PATH.read_text(encoding="utf-8-sig"))
THEMES = CONFIG["themes"]


def hex_color(value):
    value = str(value).strip()
    if re.fullmatch(r"#?[0-9a-fA-F]{6}", value):
        return "#" + value.lstrip("#").upper()
    match = re.fullmatch(r"rgb\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*\)", value, re.I)
    if match and all(int(x) <= 255 for x in match.groups()):
        return "#%02X%02X%02X" % tuple(map(int, match.groups()))
    raise ValueError(f"无效的 HEX/RGB 色值 {value}")


def select_theme(spec, explicit=None, colors=None):
    school = spec.setdefault("school", {})
    if colors:
        school.update(brand_colors=colors, color_source="user-provided")
        school.pop("source_url", None)
    if not school.get("brand_colors") and school.get("name") in CONFIG.get("schools", {}):
        record = CONFIG["schools"][school["name"]]
        school.update(brand_colors=record["brand_colors"], color_source=record.get("color_source","local-config"))
        if record.get("source_url"):
            school["source_url"] = record["source_url"]
    palette = [hex_color(c) for c in school.get("brand_colors", [])]
    school["brand_colors"] = palette
    if palette and school.get("color_source") in (None,"generic-recommendation","user-selected"):
        school["color_source"] = "user-provided"
    selected = explicit or (None if colors else spec.get("theme"))
    if not selected or selected == "auto":
        mapping = CONFIG["recommendations"]
        selected = "school-brand" if palette else mapping.get(spec.get("discipline","").lower(),
                   mapping.get(spec.get("purpose","").lower(),"blue"))
        reason = "学校配色" if palette else "按学科或用途通用推荐"
    elif selected == "school-brand":
        reason = "学校配色"
    else:
        reason = "指定主题" if explicit else "清单主题"
    if selected == "school-brand" and not palette:
        raise ValueError("学校主题需要品牌色")
    if selected not in THEMES and selected != "school-brand":
        raise ValueError(f"未知主题 {selected}")
    if not palette:
        school["color_source"] = "user-selected" if explicit and explicit != "auto" else school.get("color_source","generic-recommendation")
    if explicit or colors or not school.get("recommendation"):
        school["recommendation"] = f"{reason} · {selected}"
    spec["theme"] = selected


def resolve_theme(spec):
    name = spec["theme"]
    if name == "school-brand":
        colors = spec["school"]["brand_colors"]
        return dict(THEMES["blue"], primary=colors[0], accent=colors[min(1,len(colors)-1)])
    return THEMES[name]
