"""Extract local paper assets with source locators. Never fetch linked media."""
from io import BytesIO
from pathlib import Path
import hashlib
import json
import re
from PIL import Image, ImageOps


def save_image(data, out):
    with Image.open(BytesIO(data)) as im:
        if im.width < 90 or im.height < 50:
            return None
        im = ImageOps.exif_transpose(im)
        dest = out / "media" / ("figure-" + hashlib.sha256(data).hexdigest()[:16] + ".png")
        dest.parent.mkdir(parents=True, exist_ok=True)
        im.convert("RGBA" if "A" in im.getbands() else "RGB").save(dest)
        return dict(type="image", src=dest.relative_to(out).as_posix(), pixels=list(im.size))


def word_assets(path, out, warnings):
    from docx import Document
    from docx.oxml.ns import qn
    from docx.table import Table
    from docx.text.paragraph import Paragraph
    doc = Document(path)
    paragraphs = doc.paragraphs
    n = t = 0
    for node in doc.element.body:
        if node.tag == qn("w:p"):
            n += 1
            para = Paragraph(node, doc)
            for blip in para._p.xpath(".//a:blip"):
                rid = blip.get(qn("r:embed"))
                if not rid or doc.part.rels[rid].is_external:
                    warnings.append(f"段落 {n} 的链接图片未加载")
                    continue
                try:
                    asset = save_image(doc.part.related_parts[rid].blob, out)
                except (OSError, ValueError):
                    warnings.append(f"段落 {n} 的图片格式需要复核")
                    continue
                if asset:
                    caption = next((p.text.strip() for p in paragraphs[n-1:n+2]
                                    if re.match(r"^(图\s*\d|Fig(?:ure)?\.?\s*\d)",p.text.strip(),re.I)), "")
                    yield dict(asset, loc=n, source=f"{path.name}#paragraph={n}", caption=caption)
        if node.tag == qn("w:tbl"):
            t += 1
            table = Table(node,doc)
            rows = [[c.text.strip() for c in row.cells] for row in table.rows]
            last = paragraphs[n-1].text.strip() if n else ""
            caption = last if re.match(r"^(表|Table)\s*\d",last,re.I) else ""
            if node.xpath(".//w:vMerge|.//w:gridSpan"):
                warnings.append(f"表 {t} 有合并单元格，已展开，请核对表头")
            yield dict(type="table", loc=n, rows=rows, source=f"{path.name}#table={t}",caption=caption)


def pdf_assets(path, out, warnings):
    try:
        import pymupdf as fitz
    except ImportError:
        warnings.append("未安装 PyMuPDF，未提取 PDF 图表")
        return
    with fitz.open(path) as doc:
        for n,page in enumerate(doc,1):
            ref = f"{path.name}#page={n}"
            try:
                for i, table in enumerate(page.find_tables().tables,1):
                    rows = [[str(c or "").strip() for c in row] for row in table.extract()]
                    if len(rows)>1 and len(rows[0])>1:
                        yield dict(type="table",loc=n,rows=rows,source=ref,object_id=f"table-{i}")
            except Exception as exc:
                warnings.append(f"第 {n} 页表格检测失败 · {type(exc).__name__}")
            for i,item in enumerate(page.get_image_info(),1):
                rect = fitz.Rect(item["bbox"]) & page.rect
                if rect.width < 65 or rect.height < 38 or rect.get_area() > .9*page.rect.get_area():
                    continue
                try:
                    data = page.get_pixmap(clip=rect,matrix=fitz.Matrix(2,2)).tobytes("png")
                    asset = save_image(data,out)
                    if asset:
                        yield dict(asset,loc=n,source=ref,object_id=f"image-{i}",bbox=list(rect))
                except (ValueError, OSError, RuntimeError):
                    warnings.append(f"第 {n} 页图片 {i} 无法导出")


def extract(path, out, warnings):
    out.mkdir(parents=True,exist_ok=True)
    loader = {".docx":word_assets, ".pdf":pdf_assets}.get(path.suffix.lower())
    assets = list(loader(path,out,warnings)) if loader else []
    for i,a in enumerate(assets,1):
        a["id"] = f"asset-{i}"
    (out/"assets.json").write_text(json.dumps(assets, ensure_ascii=False,indent=2),encoding="utf-8")
    return assets


def attach(spec, assets, limit):
    """Associate objects by source interval, keep ambiguous cases in the inventory."""
    slides = spec["slides"]
    bodies = slides[2:-1]
    def position(slide):
        return int(slide["elements"][1]["source"].rsplit("=",1)[1])
    extras = []
    for a in assets:
        rows = a.get("rows")
        if a["type"]=="table" and (not rows or not rows[0] or len(rows)>9 or len(rows[0])>7
                or any(len(r)!=len(rows[0]) for r in rows)):
            spec["warnings"].append(f"{a['id']} 表格过大或不规则，请根据 assets.json 拆表")
            continue
        matches = [s for s in bodies if position(s)<=a["loc"]]
        if "#page=" in a["source"]:
            matches = [s for s in bodies if a["loc"] in s["source_pages"]]
        slide = matches[-1] if matches else None
        if slide and "asset" not in slide and (len(matches)==1 or "#page=" not in a["source"]):
            slide["asset"] = a
        elif not limit or len(slides)+len(extras)<limit:
            extras.append(dict(id=a["id"],title=a.get("caption") or
                               ("研究图示" if a["type"]=="image" else "数据表"),
                               source_pages=[a["loc"]] if "#page=" in a["source"] else [],
                               asset=a,layout="full-image" if a["type"]=="image" else "table"))
        else:
            spec["warnings"].append(f"{a['id']} 未排入页数上限，见 assets.json")
    slides[-1:-1] = extras


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("paper",type=Path)
    p.add_argument("--output",type=Path,required=True)
    args = p.parse_args()
    warnings=[]
    print(len(extract(args.paper,args.output,warnings)),warnings)
