"""Export actual slide PNGs, inspect text bounds and retry once."""
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from PIL import Image, ImageOps, ImageStat
from renderers import render_pptx
from validate_deck import check, TEXT
from themes import CONFIG


def export(file, count):
    out=file.parent/"preview"
    out.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=file.parent) as temp:
        work=Path(temp).resolve()
        if os.name=="nt":
            subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-File",
                str(Path(__file__).with_name("export_slides.ps1")),str(file.resolve()),str(work)],
                capture_output=True,timeout=100,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
            result=json.loads((work/"metrics.json").read_text(encoding="utf-8-sig"))
        else:
            import pymupdf
            subprocess.run(["soffice","-env:UserInstallation="+(work/"profile").as_uri(),"--headless",
                            "--convert-to","pdf","--outdir",str(work),str(file.resolve())],
                           timeout=100,check=True,capture_output=True)
            result=dict(engine="LibreOffice",issues=[])
            with pymupdf.open(work/"deck.pdf") as pdf:
                for i,page in enumerate(pdf,1):
                    page.get_pixmap(matrix=pymupdf.Matrix(1440/page.rect.width,1440/page.rect.width)).save(
                        work/f"page-{i:03}.png")
        pages=sorted(work.glob("page-*.png"))
        if len(pages)!=count:
            raise ValueError("渲染页数不符")
        with Image.open(pages[0]) as first:
            h=round(440*first.height/first.width)
        cols=min(count,3)
        sheet=Image.new("RGB",(cols*460+20,math.ceil(count/cols)*(h+20)+20),"#D9DFE5")
        for i,path in enumerate(pages):
            with Image.open(path) as im:
                thumb=ImageOps.contain(im.convert("RGB"),(440,h))
                sheet.paste(thumb,(20+i%cols*460,20+i//cols*(h+20)))
                if ImageStat.Stat(thumb.convert("L")).stddev[0]<1:
                    result["issues"].append(dict(page=i+1,kind="possible-blank-page"))
            shutil.copyfile(path,out/path.name)
        sheet.save(out/"overview.png")
    result["pages"]=[p.name for p in pages]
    return result


def review(spec,file,report,targets,mode):
    if mode=="off":
        return
    report["rendered"]=False
    try:
        result=export(file,len(spec["slides"]))
        repairs=[]
        for issue in result["issues"]:
            if issue["kind"]!="rendered-text-overflow":
                continue
            slide=spec["slides"][issue["page"]-1]
            e=next((e for e in slide["elements"] if e["id"]==issue["element"]),None)
            if not e or e.get("locked") or e["type"] not in TEXT or (targets and slide["id"] not in targets):
                continue
            before=e.get("font_size",18)
            size=max(CONFIG["page"]["min_font_size"],e.get("min_font_size",0),math.floor(before/issue["ratio"]))
            if size<before:
                repairs.append(dict(issue,slide=slide["id"],before=before,after=size))
                e["font_size"]=size
        if repairs:
            report["issues"].extend(result["issues"])
            report["repairs"].extend(repairs)
            spec.setdefault("repair_log",[]).extend(repairs)
            render_pptx(spec,file)
            report["remaining_issues"]=check(spec,False)["remaining_issues"]
            result=export(file,len(spec["slides"]))
        if not repairs:
            report["issues"].extend(result["issues"])
        report.update(rendered=True,preview=result,scope=report["scope"]+"+rendered-preview")
        report["remaining_issues"].extend(result["issues"])
    except (ImportError,OSError,subprocess.SubprocessError,ValueError) as exc:
        report["preview_error"]=f"{type(exc).__name__} · 无法完成渲染，请检查演示软件并人工复核"
        if mode=="required":
            report["remaining_issues"].append(dict(kind="preview-unavailable"))
    report["status"]="review" if report["remaining_issues"] else "pass"
