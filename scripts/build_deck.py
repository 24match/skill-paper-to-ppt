#!/usr/bin/env python3
"""Build editable PPTX, a reusable manifest and validation report. Optionally add outline source."""
import argparse
import hashlib
import json
from pathlib import Path
from paper_input import make_draft
from layout_engine import prepare, allocate_time, STYLES
from extract_assets import extract, attach
from presentation_design import load_template
from preview import review
from renderers import render_beamer, render_pptx, render_typst
from themes import select_theme
from validate_deck import check, write_json, TEXT


def edit_text(spec, edit):
    target, pair = edit.split(":", 1)
    field, value = pair.split("=", 1)
    slides = spec["slides"]
    if target.isdecimal():
        index = int(target)
        if not 1 <= index <= len(slides):
            raise ValueError(f"页码越界 {index}")
        slide = slides[index-1]
    else:
        slide = next((s for s in slides if s["id"] == target), None)
        if not slide:
            raise ValueError(f"未知页面 {target}")
    elements = {e["id"]:e for e in slide["elements"]}
    if field == "heading" and field not in elements:
        field = "title"
    elem = elements.get(field)
    if not elem or elem["type"] not in TEXT:
        raise ValueError(f"页面 {target} 缺少文本元素 {field}")
    spec.setdefault("change_log",[]).append(dict(slide=slide["id"],field=field,
                                                before=elem.get("text",""),value=value))
    elem["text"] = value
    if slide.get("layout") == "cover" and field in ("title","heading"):
        spec["title"] = value
    return slide["id"]


def stage_images(spec, root, output):
    for slide in spec["slides"]:
        for e in slide["elements"]:
            if e["type"] != "image":
                continue
            src = root / e["src"]
            if not src.is_file():
                raise ValueError(f"{slide['id']} 缺少图片 {src}")
            relative = Path(e["src"])
            portable = not relative.anchor and ".." not in relative.parts
            if portable and root.resolve() == output.resolve():
                continue
            data = src.read_bytes()
            dest = output / relative
            if not portable or (dest.exists() and dest.read_bytes() != data):
                dest = output / "media" / (hashlib.sha256(data).hexdigest()[:20]+src.suffix.lower())
            dest.parent.mkdir(parents=True,exist_ok=True)
            if not dest.exists():
                dest.write_bytes(data)
            e["src"] = dest.relative_to(output).as_posix()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--paper", type=Path)
    source.add_argument("--spec", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--engine", choices=["pptx","typst","beamer"],default="pptx")
    parser.add_argument("--theme")
    parser.add_argument("--school")
    parser.add_argument("--brand-color", action="append")
    parser.add_argument("--discipline")
    parser.add_argument("--purpose")
    parser.add_argument("--pages",type=int)
    parser.add_argument("--edit",action="append",default=[],help="页码或页面ID:文本元素ID=新内容")
    parser.add_argument("--repair-page",action="append",type=int,default=[],help="限定自动修复的页码，可重复")
    parser.add_argument("--style",choices=STYLES)
    parser.add_argument("--minutes",type=float)
    parser.add_argument("--template",type=Path)
    parser.add_argument("--template-layout",type=int)
    parser.add_argument("--preview",choices=["auto","required","off"],default="auto")
    parser.add_argument("--no-assets",action="store_true")
    args = parser.parse_args()
    out = args.output
    out.mkdir(parents=True,exist_ok=True)
    if args.template and args.template.resolve()==(out/"deck.pptx").resolve():
        parser.error("请勿覆盖原模板")
    if args.spec:
        spec = json.loads(args.spec.read_text(encoding="utf-8-sig"))
        if args.pages or args.school or args.discipline or args.purpose:
            parser.error("已有清单的学校、学科、场景和页数请直接在清单中修改")
    else:
        spec = make_draft(args.paper,args.school or "",args.discipline or "",
                          args.purpose or "defense",args.pages)
        if not args.no_assets:
            attach(spec,extract(args.paper,out,spec["warnings"]),args.pages)
    spec["engine"] = args.engine
    spec["style"] = args.style or spec.get("style","classic")
    if spec["style"] not in STYLES:
        parser.error("未知风格")
    load_template(spec,args.template,(args.spec or args.paper).parent,out,args.template_layout)
    prepare(spec,draft=bool(args.paper))
    allocate_time(spec,args.minutes)
    select_theme(spec,args.theme,args.brand_color)
    targets = {edit_text(spec,edit) for edit in args.edit}
    for number in args.repair_page:
        if not 1 <= number <= len(spec["slides"]):
            parser.error(f"页码越界 {number}")
        targets.add(spec["slides"][number-1]["id"])
    if args.edit or (args.spec and (args.theme or args.brand_color or args.style or args.template or args.minutes)):
        spec["revision"] = int(spec.get("revision",1))+1
    report = check(spec,targets=targets or None)
    stage_images(spec,args.spec.parent if args.spec else out,out)
    render_pptx(spec,out/"deck.pptx")
    review(spec,out/"deck.pptx",report,targets,args.preview)
    if args.engine == "typst":
        render_typst(spec,out/"deck.typ")
    elif args.engine == "beamer":
        render_beamer(spec,out/"deck.tex")
    write_json(out/"deck.json",spec)
    write_json(out/"deck.validation.json",report)
    print(json.dumps(dict(pptx=str(out/"deck.pptx"),slides=report["slides"],theme=spec["theme"],
                          status=report["status"],rendered=report["rendered"],warnings=spec.get("warnings",[])),ensure_ascii=False))
    return 2 if report["remaining_issues"] else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, KeyError, OSError, ImportError) as error:
        raise SystemExit(f"构建失败 · {error}")
