"""Check slide geometry and flag likely text overflow before PPTX generation."""
import argparse
import json
import math
import unicodedata
from pathlib import Path
from themes import CONFIG

EPS = 1e-7
TEXT = {"text", "caption", "equation"}


def overlap(a, b):
    if a.get("background") or b.get("background"):
        return False
    return all(min(a[k]+a[d], b[k]+b[d])-max(a[k], b[k]) > EPS
               for k,d in (("x","w"),("y","h")))


def fits(e, size, page_pt):
    # Conservative estimate in PowerPoint points, not rendered glyph metrics.
    width = max(1, e["w"]*page_pt[0]-(28 if e.get("panel") else 6))
    lines = 0
    for line in str(e.get("text","")).split("\n"):
        units = sum(1 if unicodedata.east_asian_width(c) in "FW" else .55 for c in line)
        lines += max(1, math.ceil(units*size/width))
    return lines*size*1.24 <= e["h"]*page_pt[1]-3


def validate(spec, repair=True, targets=None):
    issues, changes = [], []
    page_pt = spec.get("page_pt",[960,540])
    slides = spec.get("slides", [])
    if not slides or len({s["id"] for s in slides}) != len(slides):
        raise ValueError("清单不能为空，且每页 id 必须唯一")
    for page, slide in enumerate(slides, 1):
        elems = slide["elements"]
        if not elems or len({e["id"] for e in elems}) != len(elems):
            raise ValueError(f"第 {page} 页需要非空且 id 唯一的元素")
        for e in elems:
            if not all(math.isfinite(e[k]) and e[k] > 0 if k in "wh" else math.isfinite(e[k]) for k in "xywh"):
                raise ValueError(f"第 {page} 页 {e['id']} 的位置或尺寸无效")
        for i,e in enumerate(elems):
            tag = dict(page=page, slide=slide["id"], element=e["id"])
            editable = repair and not e.get("locked") and (targets is None or slide["id"] in targets)
            before = {k:e[k] for k in "xywh"}
            for k,d in (("x","w"),("y","h")):
                if e[k] < -EPS or e[k]+e[d] > 1+EPS:
                    issues.append(dict(tag, kind="overflow", axis=k))
                    if editable:
                        e[d] = min(1,e[d])
                        e[k] = max(0,min(e[k],1-e[d]))
            for a in elems[:i]:
                if not overlap(a,e):
                    continue
                issues.append(dict(tag, kind="overlap", other=a["id"]))
                if editable:
                    for axis,dim in (("y","h"),("x","w")):
                        options = (a[axis]+a[dim]+.015, a[axis]-e[dim]-.015)
                        for pos in options:
                            candidate = dict(e, **{axis:pos})
                            if 0 <= pos <= 1-e[dim] and not any(overlap(candidate,b) for b in elems if b is not e):
                                e[axis] = pos
                                break
                        if not overlap(a,e):
                            break
            after = {k:e[k] for k in "xywh"}
            if before != after:
                changes.append(dict(tag,kind="geometry",before=before,after=after))
            if e["type"] not in TEXT:
                continue
            old = float(e.get("font_size",18))
            minimum = max(CONFIG["page"]["min_font_size"],float(e.get("min_font_size",0)))
            size = max(old,minimum)
            if old < minimum:
                issues.append(dict(tag,kind="small-font"))
            if not fits(e,old,page_pt):
                issues.append(dict(tag,kind="possible-text-overflow"))
                while size > minimum and not fits(e,size,page_pt):
                    size = max(minimum,size-1)
                if not fits(e,size,page_pt) and old >= minimum:
                    size = old
            if editable and size != old:
                e["font_size"] = size
                changes.append(dict(tag,kind="font_size",before=old,after=size))
    return issues,changes


def check(spec,repair=True,targets=None):
    issues,changes = validate(spec,repair,targets)
    remaining = validate(spec,False)[0] if changes else issues
    if changes:
        spec.setdefault("repair_log",[]).extend(changes)
    return dict(slides=len(spec["slides"]),issues=issues,repairs=changes,remaining_issues=remaining,
                status="review" if remaining else "pass",scope="geometry-and-estimated-text",rendered=False)


def write_json(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--no-repair", action="store_true")
    args = parser.parse_args()
    spec = json.loads(args.spec.read_text(encoding="utf-8-sig"))
    report = check(spec,not args.no_repair)
    out = args.output or args.spec
    if args.output or report["repairs"]:
        write_json(out,spec)
    write_json(out.parent/"deck.validation.json",report)
    print(json.dumps(report,ensure_ascii=False))
    return 2 if report["remaining_issues"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
