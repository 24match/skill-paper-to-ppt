"""Render the editable PowerPoint and optional outline sources."""
import re
from pathlib import Path
from typing import Any
from themes import resolve_theme, hex_color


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
                size = max(10, float(e.get("font_size", 18)))
                text = typst_escape(e.get("text", ""))
                chunks.append(f"#text(size: {size}pt)[{text}]\n\n")
            elif e.get("type") == "image":
                chunks.append(f"#text(size: 12pt)[[图片占位：{typst_escape(e.get('src','未提供'))}]]\n\n")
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
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
    from pptx.util import Pt, Inches
    from pptx.oxml.xmlchemy import OxmlElement
    from presentation_design import new_deck, page, chart, color, contrast
    from layout_engine import speaker_notes
    prs = new_deck(spec,out)
    theme = resolve_theme(spec)
    style = spec.get("style","classic")
    for sl in spec["slides"]:
        slide,ink,dark = page(prs,spec,sl,theme)
        notes = speaker_notes(sl)
        if notes:
            slide.notes_slide.notes_text_frame.text = notes
        for e in sl["elements"]:
            x, y, w, h = [float(e.get(k, 0)) for k in ("x", "y", "w", "h")]
            left, top = int(x * prs.slide_width), int(y * prs.slide_height)
            width, height = int(w * prs.slide_width), int(h * prs.slide_height)
            if e["type"] == "chart":
                chart(slide,e,(left,top,width,height),theme)
                continue
            if e["type"] == "image":
                picture = slide.shapes.add_picture(str(out.parent / e["src"]), left, top)
                factor = min(width/picture.width, height/picture.height)
                picture.width, picture.height = int(picture.width*factor), int(picture.height*factor)
                picture.left += (width-picture.width)//2
                picture.top += (height-picture.height)//2
                picture.name = e["id"]
                continue
            if e["type"] == "table":
                rows = e["rows"]
                if not rows or not rows[0] or any(len(row) != len(rows[0]) for row in rows):
                    raise ValueError("表格必须是非空矩形")
                frame = slide.shapes.add_table(len(rows),len(rows[0]),left,top,width,height)
                frame.name = e["id"]
                for r, row in enumerate(rows):
                    for c, value in enumerate(row):
                        cell = frame.table.cell(r,c)
                        cell.text = str(value)
                        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                        cell.fill.solid()
                        cell.fill.fore_color.rgb = color(theme["primary"] if r == 0 else theme["background"] if r%2 else "#FFFFFF")
                        for para in cell.text_frame.paragraphs:
                            para.alignment = PP_ALIGN.CENTER
                            para.font.name = "Microsoft YaHei"
                            para.font.size = Pt(e.get("font_size",16))
                            para.font.bold = r == 0
                            para.font.color.rgb = color(contrast(theme["primary"]) if r == 0 else theme["text"])
                continue
            if e.get("type") == "shape":
                shape_name = e.get("shape", "rect")
                shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if shape_name == "round_rect" else MSO_SHAPE.RECTANGLE, left, top, width, height)
                shp.name = e["id"]
                shp.fill.solid()
                shp.fill.fore_color.rgb = color(e.get("fill", theme["primary"]))
                shp.line.color.rgb = color(e.get("line", e.get("fill", theme["primary"])))
                shp.line.width = Pt(float(e.get("line_width", 1)))
                continue
            if e["type"] not in {"text", "caption", "equation"}:
                raise ValueError(f"未知元素类型 {e['type']}")
            box = slide.shapes.add_textbox(left, top, width, height)
            box.name = e["id"]
            tf = box.text_frame
            tf.auto_size = MSO_AUTO_SIZE.NONE
            tf.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf.word_wrap = True
            tf.margin_left = tf.margin_right = Inches(0.04)
            tf.margin_top = tf.margin_bottom = Inches(0.02)
            tf.clear()
            p = tf.paragraphs[0]
            p.text = str(e.get("text", ""))
            centered = sl.get("layout") in {"cover","thanks","divider","transition"} and style in {"classic","beamer","medical","humanities"}
            p.alignment = {"left":PP_ALIGN.LEFT,"center":PP_ALIGN.CENTER,"right":PP_ALIGN.RIGHT}[e.get("align","center" if centered else "left")]
            heading = e["id"] in {"title","heading"}
            fill = e.get("fill") or (theme["primary"] if e.get("panel") else None)
            foreground = contrast(fill) if fill else ink if heading or dark else theme["text"]
            if e.get("accent"):
                foreground = theme["primary"] if contrast(theme["primary"])=="#FFFFFF" else theme["text"]
            for run in p.runs:
                font = e.get("font","SimSun" if style=="humanities" else "Microsoft YaHei")
                run.font.name = font
                ea=OxmlElement("a:ea")
                ea.set("typeface",font)
                run._r.get_or_add_rPr().append(ea)
                run.font.size = Pt(float(e.get("font_size",18)))
                run.font.color.rgb = color(e.get("color",foreground))
                run.font.bold = e.get("bold",heading)
                run.font.italic = e.get("italic",False)
            if fill:
                box.fill.solid()
                box.fill.fore_color.rgb = color(fill)
                tf.margin_left = tf.margin_right = Pt(14 if e.get("panel") else 4)
                box.line.color.rgb = color(e.get("line",fill))
            else:
                box.fill.background()
            if e.get("line"):
                box.line.color.rgb = color(e["line"])
        if sl.get("page_number",True):
            tx = slide.shapes.add_textbox(int(prs.slide_width*.905),int(prs.slide_height*.924),
                                          int(prs.slide_width*.06),int(prs.slide_height*.04))
            tx.name="page-number"
            tf=tx.text_frame
            tf.margin_top=tf.margin_bottom=tf.margin_left=tf.margin_right=0
            tf.text=str(len(prs.slides)).zfill(2)
            para=tf.paragraphs[0]
            para.alignment=PP_ALIGN.RIGHT
            para.runs[0].font.size=Pt(10)
            para.runs[0].font.color.rgb=color(ink if dark else theme["text"])
    prs.save(out)

