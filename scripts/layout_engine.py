"""Expand semantic pages once. Subsequent builds use the editable element list."""
import re

STYLES = ("classic","minimal","beamer","technology","conference","medical","humanities","data")
CHARTS = {"bar","line","column"}
LAYOUTS = {"cover","toc","divider","text","text-image","image-text","image-top","equation",
           "table","full-image","conclusion","transition","list","thanks","quote","columns",
           "metric","timeline","process","matrix","comparison"} | CHARTS


def box(key,kind,rect,**kwargs):
    x,y,w,h = rect
    return dict(id=key,type=kind,x=x,y=y,w=w,h=h,**kwargs)


def text(key, value, rect, size=20, **kwargs):
    return box(key,"text",rect,text=str(value),font_size=size,**kwargs)


def infer(s):
    if s.get("layout") not in (None,"auto"):
        return s["layout"]
    if s.get("chart"):
        return s["chart"].get("kind","column")
    if s.get("rows"):
        return "table"
    if s.get("image"):
        return "text-image" if s.get("body") else "full-image"
    if s.get("equation"):
        return "equation"
    if s.get("items"):
        if re.search("进度|计划|时间",s["title"]):
            return "timeline"
        if re.search("流程|路线|步骤",s["title"]):
            return "process"
        return "list"
    if re.search("结论|总结|贡献|展望|conclusion",s["title"],re.I):
        return "conclusion"
    return "text"


def expand(s):
    layout = s["layout"] = infer(s)
    if layout not in LAYOUTS:
        raise ValueError(f"未知版式 {layout}")
    title,body = s.get("title",""),s.get("body","")
    items = s.get("items",[])
    content = []
    if layout in {"cover","thanks","transition","divider"}:
        content.append(text("title" if layout=="cover" else "heading",title,(.075,.24,.84,.30),36,bold=True))
        if body:
            content.append(text("meta" if layout=="cover" else "body",body,(.075,.60,.84,.18),19))
        return content
    content.append(text("heading",title,(.065,.064,.865,.128),27,bold=True))
    if layout in {"text-image","image-text","image-top","full-image"}:
        image_rect = {"text-image":(.45,.23,.49,.57),"image-text":(.06,.23,.49,.57),
                      "image-top":(.07,.215,.86,.39),"full-image":(.045,.205,.91,.63)}[layout]
        content.append(box("figure","image",image_rect,src=s["image"]))
        if body:
            rect = {"text-image":(.065,.265,.35,.51),"image-text":(.59,.265,.35,.51),
                    "image-top":(.07,.63,.86,.17)}.get(layout)
            if not rect:
                raise ValueError("满版图的说明请使用 caption")
            content.append(text("body",body,rect,19))
    elif layout=="table" or layout in CHARTS:
        rect = (.07,.235,.86,.47 if body else .56)
        if layout=="table":
            content.append(box("data","table",rect,rows=s["rows"],font_size=16))
        else:
            content.append(box("data","chart",rect,chart=dict(s["chart"],kind=layout)))
        if body:
            content.append(text("body",body,(.07,.72,.86,.098),16))
    elif layout in {"toc","list","timeline","process","matrix","columns","comparison"}:
        if not items:
            items = body.splitlines()
        if layout=="timeline" and 1<=len(items)<=5:
            span=.86/len(items)
            content.append(box("axis","shape",(.07,.429,.86,.005),background=True))
            for i,item in enumerate(items):
                x=.07+i*span
                content.append(text(f"number-{i+1}",f"{i+1:02}",(x,.29,span,.105),21,align="center",accent=True,bold=True))
                content.append(box(f"tick-{i+1}","shape",(x+span/2-.004,.41,.008,.045),background=True))
                content.append(text(f"item-{i+1}",item,(x+.005,.465,span-.01,.25),18,align="center"))
        else:
            content.extend(list_items(s,layout,items))
    elif layout in {"metric","equation"}:
        content.append(text("value",s[layout],(.08,.255,.84,.245),46 if layout=="metric" else 30,
                            accent=True,align="center",bold=layout=="metric"))
        if body:
            content.append(text("body",body,(.10,.55,.80,.22),19,align="center"))
    else:
        if not body:
            raise ValueError(f"{s['id']} 缺少正文")
        content.append(text("body",body,(.09,.25,.82,.52),26 if len(body)<65 else 21,
                            panel=layout=="conclusion",italic=layout=="quote"))
    if s.get("caption"):
        content.append(box("caption","caption",(.065,.845,.85,.065),text=s["caption"],font_size=13))
    return content


def list_items(s,layout,items):
    content=[]
    columns = 2 if layout in {"matrix","columns","comparison"} or (layout=="toc" and len(items)>5) else 1
    if not 1<=len(items)<=columns*6:
        raise ValueError(f"{s['id']} 请将列表拆成每栏 1 至 6 项")
    rows = (len(items)+columns-1)//columns
    step = .59/rows
    for i,item in enumerate(items):
        row,col = (i%rows,i//rows) if layout=="toc" else divmod(i,columns)
        x,y = .065+col*.45,.22+row*step
        if layout in {"matrix","columns","comparison"}:
            if layout=="columns" and i==0:
                content.append(box("separator","shape",(.494,.245,.002,.52),background=True))
            content.append(text(f"item-{i+1}",item,(x,y,.41,step-.025),20,
                                panel=layout=="matrix" or (layout=="comparison" and col==0),
                                align="center" if layout!="columns" else "left"))
        else:
            content.append(text(f"number-{i+1}",f"{i+1:02}",(x,y,.065,step-.01),18,accent=True,bold=True))
            content.append(text(f"item-{i+1}",item,(x+.085,y,.78 if columns==1 else .325,step-.01),20))
            if layout in {"timeline","process"} and row<rows-1:
                content.append(box(f"link-{i}","shape",(x+.016,y+step*.72,.002,step*.48),background=True))
    return content


def prepare(spec,draft=False):
    for i,s in enumerate(spec["slides"],1):
        s.setdefault("id",f"s{i:02d}")
        if s.get("elements") and not draft:
            continue
        old = s.pop("elements",[])
        sources = []
        if old:
            s["title"],s["body"] = (e["text"] for e in old)
            for e in old:
                sources.extend(e.get("sources") or ([e["source"]] if e.get("source") else []))
            if s["layout"]=="text":
                s["layout"]="auto"
            if s["layout"]=="toc":
                if len(s["body"].splitlines())>12:
                    spec.setdefault("warnings",[]).append("目录只列出前 12 节，请按主题合并")
                s["items"]=[re.sub(r"^\d+\s+","",l) for l in s["body"].splitlines()][:12]
        a = s.pop("asset",None)
        if a:
            sources.append(a["source"])
            s["caption"] = a.get("caption") or (f"原文第 {a['loc']} 页" if "#page=" in a["source"] else "")
            if s["caption"] == s["title"]:
                s["caption"]=""
            if a["type"]=="table":
                s.update(layout="table",rows=a["rows"])
                if "#page=" in a["source"] and s.get("body"):
                    tokens = [part for row in a["rows"] for cell in row for part in cell.split()]
                    if len(tokens)>=4:
                        pattern = r"(?m)^[ \t]*" + r"\s+".join(map(re.escape,tokens)) + r"[ \t]*$"
                        s["body"] = re.sub(pattern,"",s["body"],count=1).strip()
            else:
                s["image"]=a["src"]
            if len(s.get("body",""))> (75 if a["type"]=="table" else 160) or (a["type"]=="table" and s.get("body","").count("\n")>=2):
                s.setdefault("notes",s["body"])
                s["body"]=""
                if a["type"]=="image":
                    s["layout"]="full-image"
                spec.setdefault("warnings",[]).append(f"{s['id']} 长段落已移至演讲者备注")
        if sources:
            s["sources"]=list(dict.fromkeys(sources))
        s["elements"]=expand(s)
        for e in s["elements"]:
            if e["id"] in ("figure","data") and a:
                e["source"]=a["source"]
            elif e["id"] in ("body","title") and sources:
                e["source"]=sources[0]
        for key in ("title","body","items","image","rows","metric","equation","chart","caption"):
            s.pop(key,None)


def allocate_time(spec,minutes):
    if minutes is None:
        return
    slides=spec["slides"]
    total=round(minutes*60)
    if total<len(slides):
        raise ValueError("时长过短，请调整 --minutes")
    weights=[.35 if s.get("layout") in {"cover","toc","thanks","transition","divider"} else
             1.5 if s.get("layout") in CHARTS|{"table","equation","text-image","full-image"} else 1
             for s in slides]
    assigned=0
    for i,s in enumerate(slides):
        cumulative=round((total-len(slides))*sum(weights[:i+1])/sum(weights))+i+1
        s["seconds"]=cumulative-assigned
        assigned=cumulative
    spec["minutes"]=minutes


def speaker_notes(s):
    refs=list(s.get("sources",[]))
    if s.get("source"):
        refs.append(s["source"])
    for e in s["elements"]:
        refs.extend(e.get("sources",[]))
        if e.get("source"):
            refs.append(e["source"])
    parts=[]
    if s.get("seconds"):
        parts.append(f"建议用时 {s['seconds']} 秒")
    if s.get("notes"):
        parts.append(s["notes"])
    if refs:
        parts.append("原文定位\n"+"\n".join(dict.fromkeys(refs)))
    return "\n\n".join(parts)
