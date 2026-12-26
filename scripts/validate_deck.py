#!/usr/bin/env python3
"""Validate and conservatively repair deck.json geometry."""
from __future__ import annotations
import argparse, json
from pathlib import Path

def overlap(a, b):
    return max(0, min(a["x"]+a["w"], b["x"]+b["w"]) - max(a["x"], b["x"])) * max(0, min(a["y"]+a["h"], b["y"]+b["h"]) - max(a["y"], b["y"])) > 0.002

def validate(spec, repair=True):
    issues, repairs = [], []
    for slide in spec.get("slides", []):
        elems = slide.get("elements", [])
        for e in elems:
            for k in ("x", "y", "w", "h"):
                e[k] = float(e.get(k, 0))
            if e["w"] <= 0 or e["h"] <= 0:
                issues.append({"slide":slide["id"],"element":e.get("id"),"kind":"invalid-size"})
            if e["x"] < 0 or e["y"] < 0 or e["x"]+e["w"] > 1 or e["y"]+e["h"] > 1:
                issues.append({"slide":slide["id"],"element":e.get("id"),"kind":"overflow"})
                if repair and not e.get("locked"):
                    old = dict(e)
                    e["x"] = max(0, min(e["x"], 1-e["w"]))
                    e["y"] = max(0, min(e["y"], 1-e["h"]))
                    e["w"] = min(e["w"], 1-e["x"])
                    e["h"] = min(e["h"], 1-e["y"])
                    repairs.append({"slide":slide["id"],"element":e.get("id"),"kind":"clamped","before":old})
        for i, a in enumerate(elems):
            for b in elems[i+1:]:
                if overlap(a,b):
                    issues.append({"slide":slide["id"],"element":f"{a.get('id')}+{b.get('id')}","kind":"overlap"})
                    if repair and not b.get("locked"):
                        old = dict(b)
                        b["y"] = min(1-b["h"], a["y"] + a["h"] + 0.015)
                        if overlap(a,b):
                            b["y"] = max(0, a["y"] - b["h"] - 0.015)
                        if overlap(a,b):
                            b["h"] = max(0.05, min(b["h"], max(0.05, a["y"] - b["y"])))
                        repairs.append({"slide":slide["id"],"element":b.get("id"),"kind":"moved-or-shrunk","before":old})
        for e in elems:
            if e.get("type") == "text" and float(e.get("font_size", 18)) < 12:
                issues.append({"slide":slide["id"],"element":e.get("id"),"kind":"small-font"})
    return issues, repairs

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("spec", type=Path)
    ap.add_argument("--output", type=Path)
    ap.add_argument("--no-repair", action="store_true")
    args=ap.parse_args()
    spec=json.loads(args.spec.read_text(encoding="utf-8-sig"))
    issues, repairs=validate(spec, not args.no_repair)
    remaining = validate(spec, False)[0] if repairs and not args.no_repair else issues
    if repairs:
        spec.setdefault("repair_log", []).extend(repairs)
        (args.output or args.spec).write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    report={"slides":len(spec.get("slides",[])),"issues":issues,"remaining_issues":remaining,"repairs":repairs,"status":"pass" if not remaining else "review"}
    report_path=(args.output.parent if args.output else args.spec.parent)/"deck.validation.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    return 0 if not issues else 2
if __name__ == "__main__": raise SystemExit(main())
