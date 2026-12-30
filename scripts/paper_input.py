"""Local text extraction with real source locators for an initial draft."""
import re

HEAD = re.compile(r"摘要|背景|研究背景|引言|绪论|相关工作|研究目标|研究内容|研究方法|方法|实验|结果|讨论|结论|展望|研究计划|预期成果|参考文献|abstract|introduction|methods?|results?|discussion|conclusions?|references", re.I)


def read_blocks(path):
    kind = path.suffix.lower()
    if kind == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError:
            import fitz
            with fitz.open(path) as pdf:
                for n, page in enumerate(pdf, 1):
                    yield f"page={n}", page.get_text()
        else:
            for n, page in enumerate(PdfReader(path).pages, 1):
                yield f"page={n}", page.extract_text() or ""
    elif kind == ".docx":
        from docx import Document
        for n, paragraph in enumerate(Document(path).paragraphs, 1):
            yield f"paragraph={n}", paragraph.text
    elif kind in {".txt", ".md", ".markdown"}:
        for n, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
            yield f"line={n}", line
    else:
        raise ValueError("支持 PDF、DOCX、Markdown 和 TXT 文件")


def textbox(key, text, y, height, size, source=None):
    box = dict(id=key, type="text", text=text, x=.08, y=y, w=.84, h=height, font_size=size)
    if source:
        box["source"] = source
    return box


def make_draft(path, school, discipline, purpose, count):
    if count is not None and count < 4:
        raise ValueError("摘录初稿至少需要 4 页，更短的演示稿请按清单编排")
    warnings = ["章节摘录初稿，请核对摘录、图表归属及公式。"]
    sections = []
    heading = "研究内容"
    group = []
    title = title_ref = None
    for loc, block in read_blocks(path):
        if not block.strip() and loc.startswith("page="):
            warnings.append(f"{loc} 未提取到正文")
        for raw in block.splitlines():
            line = raw.strip()
            if not line:
                continue
            ref = f"{path.name}#{loc}"
            clean = re.sub(r"^#+\s*", "", line)
            key = re.sub(r"^\d+(?:\.\d+)*[.、\s]+", "", clean)
            if title is None:
                title, title_ref = path.stem, ref
                if len(clean) <= 100 and not HEAD.fullmatch(key) and not clean.endswith(("。","！","？")):
                    title = clean
                    continue
            if re.match(r"^(图|表|Fig\.|Figure|Table)\s*\d", clean, re.I):
                continue
            if HEAD.fullmatch(key) or re.match(r"^#{1,6}\s+", line):
                if group:
                    sections.append((heading, group))
                    group = []
                heading = key
                continue
            if heading.lower() not in {"参考文献", "references"}:
                group.append((clean, ref))
    if group:
        sections.append((heading, group))
    if not sections:
        raise ValueError("未识别到正文，请核对原稿、文本层或 OCR 结果")
    if count and len(sections) > count-3:
        warnings.append("按页数上限截取章节，请复核取舍。")
        sections = sections[:count-3]
    slides = []

    def add(layout, *elements):
        pages = sorted({int(e["source"].rsplit("=", 1)[1]) for e in elements
                        if "#page=" in e.get("source", "")})
        slides.append(dict(id=f"s{len(slides)+1:02d}-{layout}", layout=layout,
                           source_pages=pages, elements=list(elements)))

    label = {"proposal":"开题报告","defense":"学术答辩","midterm":"中期汇报","meeting":"组会汇报"}.get(purpose,purpose)
    add("cover", textbox("title", title, .23, .28, 32, title_ref),
        textbox("meta", " · ".join(filter(None, [school, label])), .58, .12, 18))
    add("toc", textbox("heading","目录",.08,.1,26),
        textbox("body","\n".join(f"{i:02d}   {h}" for i,(h,_) in enumerate(sections,1)),.23,.65,18))
    for heading, lines in sections:
        excerpt, refs = [], []
        for line, ref in lines:
            if sum(map(len,excerpt)) >= 180:
                break
            excerpt.append(line)
            refs.append(ref)
        body = textbox("body", "\n".join(excerpt), .23, .64, 18, refs[0])
        body["sources"] = list(dict.fromkeys(refs))
        add("text", textbox("heading",heading,.08,.1,26), body)
        slides[-1]["source_pages"] = sorted({int(r.rsplit("=",1)[1]) for r in refs if "#page=" in r})
    add("thanks", textbox("heading","谢谢",.32,.15,32), textbox("body","欢迎提问",.54,.12,20))
    return dict(title=title, school=dict(name=school), discipline=discipline, purpose=purpose,
                slides=slides, revision=1, warnings=warnings, change_log=[])
