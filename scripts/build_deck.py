#!/usr/bin/env python3
"""Create an editable Typst/Beamer deck from deck.json or a paper file.

The script deliberately keeps the content contract in deck.json so a single slide
can be edited without regenerating the rest of the presentation.
"""
from __future__ import annotations
import argparse, json, re, sys
from pathlib import Path
from typing import Any

THEMES = {
    "blue": {"primary":"#1A3A5C", "accent":"#4A90E2", "background":"#F7F9FC", "text":"#1F2937"},
    "red": {"primary":"#8B0000", "accent":"#E64B5D", "background":"#FFF8F8", "text":"#2B1B1B"},
    "green": {"primary":"#00643C", "accent":"#47C98A", "background":"#F6FCF8", "text":"#1D2B24"},
    "purple": {"primary":"#4B1F6F", "accent":"#9B6BD3", "background":"#FBF8FF", "text":"#2B2035"},
    "teal": {"primary":"#005F6B", "accent":"#2BA7B5", "background":"#F5FCFD", "text":"#193037"},
}
RECOMMEND = {"engineering":"blue", "stem":"blue", "medicine":"teal", "agriculture":"green", "humanities":"red", "arts":"purple", "defense":"blue", "proposal":"teal", "开题":"teal", "答辩":"blue"}

def extract_text(path: Path) -> str:
    if path.suffix.lower() in {".txt", ".md", ".markdown"}:
        return path.read_text(encoding="utf-8-sig", errors="ignore")
    if path.suffix.lower() == ".pdf":
        for module_name in ("fitz", "pypdf"):
            try:
                if module_name == "fitz":
                    import fitz
                    return "\n".join(page.get_text() for page in fitz.open(path))
                from pypdf import PdfReader
                return "\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)
            except Exception:
                continue
    if path.suffix.lower() == ".docx":
        try:
            from docx import Document
            return "\n".join(p.text for p in Document(path).paragraphs)
        except Exception:
            pass
    return path.read_text(encoding="utf-8-sig", errors="ignore")

def choose_theme(school: dict[str, Any], discipline: str, purpose: str, explicit: str | None) -> tuple[str, str]:
    if explicit in THEMES:
        return explicit, "user-selected"
    if school.get("brand_colors"):
        return "school-brand", "user-provided"
    key = (discipline or purpose or "engineering").lower()
    return RECOMMEND.get(key, RECOMMEND.get(purpose, "blue")), "generic-recommendation"

def resolve_theme(spec: dict[str, Any]) -> dict[str, str]:
    if spec.get("theme") == "school-brand":
        colors = spec.get("school", {}).get("brand_colors", [])
        if colors:
            return {"primary": colors[0], "accent": colors[1] if len(colors) > 1 else colors[0], "background": "#F7F9FC", "text": "#1F2937"}
    return THEMES.get(spec.get("theme"), THEMES["blue"])

def text_title(text: str, fallback: str) -> str:
    for line in text.splitlines():
        line = re.sub(r"^\s*[#]+\s*", "", line).strip()
        if 4 <= len(line) <= 100 and not re.match(r"^(abstract|摘要|关键词|引言|introduction)$", line, re.I):
            return line
    return fallback

def make_spec(paper: Path, school_name: str, discipline: str, purpose: str, theme: str | None, engine: str, count: int | None) -> dict[str, Any]:
    raw = extract_text(paper)
    title = text_title(raw, paper.stem)
    lines = [re.sub(r"^\s*[#\d.、]+\s*", "", x).strip() for x in raw.splitlines()]
    section_re = re.compile(r"^(摘要|引言|绪论|相关工作|方法|实验|结果|讨论|结论|展望|参考文献|abstract|introduction|method|results?|discussion|conclusion|references)$", re.I)
    sections = [x for x in lines if section_re.match(x)]
    sections = list(dict.fromkeys(sections)) or ["研究背景", "研究方法", "实验与结果", "讨论与结论"]
    if count and count >= 4:
        sections = sections[: max(2, count - 3)]
    school = {"name": school_name, "brand_colors": [], "color_source": "generic-recommendation"}
    chosen, source = choose_theme(school, discipline, purpose, theme)
    school["color_source"] = source
    school["recommendation"] = f"{school_name or '未提供学校'}：未找到可验证品牌色，按 {discipline or purpose or 'engineering'} 学科与 {purpose or 'defense'} 场景推荐 {chosen} 主题"
    slides: list[dict[str, Any]] = []
    def slide(sid: str, layout: str, heading: str, body: str, page: int = 1, elements: list[dict[str, Any]] | None = None):
        elems = elements or [{"id":"heading", "type":"text", "text":heading, "x":0.07, "y":0.07, "w":0.86, "h":0.10, "font_size":24}, {"id":"body", "type":"text", "text":body[:900], "x":0.08, "y":0.22, "w":0.84, "h":0.62, "font_size":18, "source":f"{paper.name}#page={page}"}]
        slides.append({"id":sid, "layout":layout, "source_pages":[page], "elements":elems})
    slide("s01-cover", "cover", title, f"{school_name or '学术汇报'} · {purpose or '答辩'}", 1, [{"id":"title","type":"text","text":title,"x":0.08,"y":0.24,"w":0.84,"h":0.18,"font_size":32},{"id":"meta","type":"text","text":f"{school_name or '学校'}  ·  {purpose or '学术汇报'}","x":0.08,"y":0.55,"w":0.84,"h":0.10,"font_size":18}])
    slide("s02-toc", "toc", "目录", "\n".join(f"{i+1}. {s}" for i, s in enumerate(sections)), 1)
    for i, section in enumerate(sections, 3):
        layout = "divider" if i % 2 else "text"
        body = f"本页内容来自论文的“{section}”章节。请根据证据索引补充关键论点、图表或公式。"
        slide(f"s{i:02d}-{i-2}", layout, section, body, min(i, 999))
    slide(f"s{len(slides)+1:02d}-thanks", "thanks", "谢谢", "欢迎提问", 1)
    return {"title": title, "school": school, "discipline": discipline, "purpose": purpose, "engine": engine, "theme": chosen, "revision": 1, "slides": slides, "warnings": ["自动提取仅建立大纲，图表与公式需要根据 source 补齐。"], "change_log": []}

def typst_escape(s: str) -> str:
    return str(s).replace("\\", "\\\\").replace("#", "\\#").replace("[", "\\[").replace("]", "\\]")

def render_typst(spec: dict[str, Any], out: Path) -> None:
    theme = resolve_theme(spec)
    chunks = [f"#set page(width: 16cm, height: 9cm, margin: 0.55cm)\n#set text(font: \"Noto Sans CJK SC\", fill: rgb(\"{theme['text']}\"))\n"]
    for idx, sl in enumerate(spec["slides"]):
        if idx: chunks.append("#pagebreak()\n")
        chunks.append(f"#rect(width: 100%, height: 100%, fill: rgb(\"{theme['background']}\"), inset: 0.35cm)[\n")
        chunks.append(f"#text(size: 24pt, fill: rgb(\"{theme['primary']}\"), weight: \"bold\")[{typst_escape(sl.get('id',''))}]\n")
        for e in sl.get("elements", []):
            if e.get("type") in {"text", "equation", "caption"}:
                size = max(10, int(e.get("font_size", 18)))
                text = typst_escape(e.get("text", ""))
                chunks.append(f"#text(size: {size}pt)[{text}]\\\\\n")
            elif e.get("type") == "image":
                chunks.append(f"#text(size: 12pt)[[图片占位：{typst_escape(e.get('src','未提供'))}]]\\\\\n")
        chunks.append("]\n")
    out.write_text("".join(chunks), encoding="utf-8")

def tex_escape(s: str) -> str:
    return re.sub(r"([%&_#$\\{}])", r"\\\1", str(s))

def render_beamer(spec: dict[str, Any], out: Path) -> None:
    theme = resolve_theme(spec)
    body = ["\\documentclass[aspectratio=169]{beamer}", "\\usepackage[UTF8]{ctex}", "\\usepackage{amsmath,booktabs,graphicx}", "\\usetheme{default}", f"\\definecolor{{deckprimary}}{{HTML}}{{{theme['primary'][1:]}}}", "\\setbeamercolor{structure}{fg=deckprimary}", f"\\title{{{tex_escape(spec.get('title','学术汇报'))}}}", "\\begin{document}"]
    for sl in spec["slides"]:
        body.append(f"\\begin{{frame}}[t]{{{tex_escape(sl.get('id',''))}}}")
        for e in sl.get("elements", []):
            if e.get("type") in {"text", "equation", "caption"}:
                body.append(tex_escape(e.get("text", "")) + "\\par\\medskip")
            elif e.get("type") == "image":
                body.append("\\fbox{\\parbox{0.8\\textwidth}{图片占位：" + tex_escape(e.get("src", "未提供")) + "}}")
        body.append("\\end{frame}")
    body.append("\\end{document}")
    out.write_text("\n".join(body), encoding="utf-8")

def render_pptx(spec: dict[str, Any], out: Path) -> None:
    """Render an editable PowerPoint file. Requires python-pptx."""
    try:
        from pptx import Presentation
        from pptx.dml.color import RGBColor
        from pptx.enum.shapes import MSO_SHAPE
        from pptx.enum.dml import MSO_THEME_COLOR
        from pptx.enum.text import PP_ALIGN
        from pptx.util import Inches, Pt
    except ImportError as exc:
        raise SystemExit("生成 PPTX 需要 python-pptx，请先运行: python -m pip install python-pptx") from exc
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    # Remove the template's initial blank slide.
    while len(prs.slides):
        rel = prs.slides._sldIdLst[0].rId
        prs.part.drop_rel(rel)
        del prs.slides._sldIdLst[0]
    theme = resolve_theme(spec)
    def color(value: str):
        value = value.lstrip("#")
        return RGBColor.from_string((value + "FFFFFF")[:6])
    for sl in spec.get("slides", []):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        bg = slide.background.fill
        bg.solid()
        bg.fore_color.rgb = color(theme["background"])
        for e in sl.get("elements", []):
            x, y, w, h = [float(e.get(k, 0)) for k in ("x", "y", "w", "h")]
            left, top = Inches(max(0, x) * 13.333), Inches(max(0, y) * 7.5)
            width, height = Inches(max(0.01, min(w, 1-x)) * 13.333), Inches(max(0.01, min(h, 1-y)) * 7.5)
            if e.get("type") == "image" and e.get("src") and Path(e["src"]).exists():
                slide.shapes.add_picture(e["src"], left, top, width=width, height=height)
                continue
            if e.get("type") == "shape":
                shape_name = e.get("shape", "rect")
                shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if shape_name == "round_rect" else MSO_SHAPE.RECTANGLE, left, top, width, height)
                shp.fill.solid()
                shp.fill.fore_color.rgb = color(e.get("fill", theme["primary"]))
                shp.line.color.rgb = color(e.get("line", e.get("fill", theme["primary"])))
                shp.line.width = Pt(float(e.get("line_width", 1)))
                continue
            box = slide.shapes.add_textbox(left, top, width, height)
            tf = box.text_frame
            tf.word_wrap = True
            tf.margin_left = tf.margin_right = Inches(0.04)
            tf.margin_top = tf.margin_bottom = Inches(0.02)
            tf.clear()
            p = tf.paragraphs[0]
            p.text = str(e.get("text", ""))
            p.alignment = PP_ALIGN.CENTER if sl.get("layout") in {"cover", "thanks", "divider"} else PP_ALIGN.LEFT
            if p.runs:
                run = p.runs[0]
                run.font.name = e.get("font", "Microsoft YaHei")
                run.font.size = Pt(max(10, int(e.get("font_size", 18))))
                run.font.color.rgb = color(e.get("color", theme["primary"] if e.get("id") in {"title", "heading"} else theme["text"]))
                if e.get("id") in {"title", "heading"}:
                    run.font.bold = True
                if e.get("bold"):
                    run.font.bold = True
            if e.get("fill"):
                box.fill.solid()
                box.fill.fore_color.rgb = color(e["fill"])
                box.line.color.rgb = color(e.get("line", e["fill"]))
            else:
                box.fill.background()
            if e.get("line"):
                box.line.color.rgb = color(e["line"])
        # Keep a small page number in the editable deck.
        tx = slide.shapes.add_textbox(Inches(12.65), Inches(7.1), Inches(0.4), Inches(0.2))
        tx.text_frame.text = str(len(prs.slides))
        tx.text_frame.paragraphs[0].runs[0].font.size = Pt(9)
        tx.text_frame.paragraphs[0].runs[0].font.color.rgb = color(theme["accent"])
    prs.save(out)

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--paper", type=Path)
    ap.add_argument("--spec", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--engine", choices=["pptx", "typst", "beamer"])
    ap.add_argument("--theme")
    ap.add_argument("--school", default="")
    ap.add_argument("--brand-color", action="append", default=[], help="学校品牌 HEX/RGB，可重复传入主色和辅助色")
    ap.add_argument("--discipline", default="engineering")
    ap.add_argument("--purpose", default="defense")
    ap.add_argument("--pages", type=int)
    ap.add_argument("--edit", action="append", default=[], help="slide-id-or-number:field=value")
    args = ap.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    spec_path = args.spec or (args.output / "deck.json")
    if args.spec:
        spec = json.loads(args.spec.read_text(encoding="utf-8-sig"))
    elif args.paper:
        spec = make_spec(args.paper, args.school, args.discipline, args.purpose, args.theme, args.engine or "pptx", args.pages)
    else:
        raise SystemExit("需要 --paper 或 --spec")
    if args.engine: spec["engine"] = args.engine
    if args.theme: spec["theme"] = args.theme
    if args.brand_color:
        spec.setdefault("school", {})["brand_colors"] = args.brand_color
        spec["school"]["color_source"] = "user-provided"
        spec["school"]["recommendation"] = "使用用户提供的学校品牌色"
        if not args.theme:
            spec["theme"] = "school-brand"
    for edit in args.edit:
        try:
            target, assignment = edit.split(":", 1)
            field, value = assignment.split("=", 1)
            # target is 1-based slide number or stable id
            sl = spec["slides"][int(target)-1] if target.isdigit() else next(s for s in spec["slides"] if s["id"] == target)
            original_field = field
            if field == "heading": field = "text"
            elem = next((e for e in sl.get("elements", []) if e.get("id") in {original_field, field, "heading", "title"}), None)
            if elem: elem["text"] = value
            else: sl[field] = value
            spec.setdefault("change_log", []).append({"slide": sl["id"], "field": field, "value": value})
        except Exception as exc:
            raise SystemExit(f"无法应用 --edit {edit}: {exc}")
    spec["revision"] = int(spec.get("revision", 0)) + (1 if args.edit else 0)
    spec_path = args.output / "deck.json"
    spec_path.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    engine = spec.get("engine", "typst")
    suffix = {"pptx": ".pptx", "typst": ".typ", "beamer": ".tex"}[engine]
    source = args.output / ("deck" + suffix)
    renderer = {"pptx": render_pptx, "typst": render_typst, "beamer": render_beamer}[engine]
    renderer(spec, source)
    print(json.dumps({"spec": str(spec_path), "source": str(source), "slides": len(spec["slides"]), "theme": spec.get("theme")}, ensure_ascii=False))
    return 0
if __name__ == "__main__":
    raise SystemExit(main())

