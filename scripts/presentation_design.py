"""PowerPoint masters, layout accents and native charts."""
from pathlib import Path
import hashlib
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.dml.color import RGBColor
from pptx.util import Pt, Inches
from themes import hex_color


def color(value):
    return RGBColor.from_string(hex_color(value)[1:])


def contrast(fill):
    vals=[v/255 for v in bytes.fromhex(hex_color(fill)[1:])]
    l=sum(k*(c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4)
          for c,k in zip(vals,(.2126,.7152,.0722)))
    return "#101820" if l>.18 else "#FFFFFF"


def load_template(spec, requested, root, out, index):
    src = requested or (root/spec["template"] if spec.get("template") else None)
    if not src:
        return
    if src.suffix.lower()!=".pptx" or not src.is_file():
        raise ValueError("请提供本地 .pptx 模板")
    data=src.read_bytes()
    path=out/"media"/("master-"+hashlib.sha256(data).hexdigest()[:16]+".pptx")
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.resolve()!=src.resolve():
        path.write_bytes(data)
    spec["template"]=path.relative_to(out).as_posix()
    prs=Presentation(path)
    layouts=list(prs.slide_layouts)
    if requested:
        spec.pop("template_layout",None)
    if index is None:
        index=spec.get("template_layout")
    if index is None:
        index=min(range(len(layouts)),key=lambda i:len(layouts[i].placeholders))
    if not 0<=index<len(layouts):
        raise ValueError("模板版式编号超出范围，编号从 0 开始")
    spec.update(template_layout=index,template_layouts=[l.name for l in layouts],
                page_pt=[prs.slide_width/12700,prs.slide_height/12700])


def new_deck(spec,out):
    if not spec.get("template"):
        prs=Presentation()
        prs.slide_width,prs.slide_height=Inches(13+1/3),Inches(7.5)
        return prs
    prs=Presentation(out.parent/spec["template"])
    for item in list(prs.slides._sldIdLst):
        prs.part.drop_rel(item.rId)
        prs.slides._sldIdLst.remove(item)
    return prs


def page(prs,spec,s,theme):
    template=bool(spec.get("template"))
    index=s.get("template_layout",spec.get("template_layout",6)) if template else 6
    slide=prs.slides.add_slide(prs.slide_layouts[index])
    for placeholder in list(slide.placeholders):
        node=placeholder._element
        node.getparent().remove(node)
    style=spec.get("style","classic")
    special=s.get("layout") in {"cover","divider","thanks","transition"}
    primary,accent=theme["primary"],theme["accent"]
    dark=special and style in {"technology","conference","data"} and not template
    ink=contrast(primary) if dark else primary if contrast(primary)=="#FFFFFF" else theme["text"]
    def rect(name,x,y,w,h,fill):
        shape=slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,int(prs.slide_width*x),
            int(prs.slide_height*y),int(prs.slide_width*w),int(prs.slide_height*h))
        shape.name="design-"+name
        shape.fill.solid()
        shape.fill.fore_color.rgb=color(fill)
        shape.line.fill.background()
    if not template:
        bg=slide.background.fill
        bg.solid()
        bg.fore_color.rgb=color(primary if dark else "#FFFFFF" if style in {"minimal","medical","conference"} else theme["background"])
        if style=="classic":
            rect("top",0,0,1,.016,primary)
            rect("rule",.065,.555 if special else .201,.87,.003,accent)
        elif style=="beamer":
            rect("band",0,0,1,.075 if special else .2,primary)
            rect("base",0,.964,1,.036,primary)
            if not special:
                ink=contrast(primary)
        elif style=="technology":
            rect("spine",0,0,.018,1,accent)
            if special:
                for i in range(5):
                    rect(f"signal-{i}",.845+i*.022,.06,.01,.05+i*.011,accent)
            if not special:
                rect("title",.04,.075,.005,.095,primary)
        elif style=="data":
            for i,w in enumerate((.3,.17,.08)):
                rect(f"bar-{i}",.065,.83+i*.035 if special else .205,.87 if not special else w,.009,accent if i==0 else ink)
                if not special:
                    break
        elif style=="humanities":
            rect("rule",.055,.08,.89,.002,primary) if special else rect("rule",.065,.20,.87,.002,primary)
            rect("foot",.055,.925,.89,.002,primary)
        elif style=="medical":
            rect("tab",.04,.068,.008,.12,primary)
            rect("rule",.04,.93,.9,.005,accent)
        elif style=="minimal":
            rect("mark",.075 if special else .065,.55 if special else .20,.09,.007,primary)
        elif style=="conference" and not special:
            rect("rule",0,.986,1,.014,primary)
    return slide,ink,dark


def chart(slide,e,rect,theme):
    data=CategoryChartData()
    spec=e["chart"]
    data.categories=spec["categories"]
    if not data.categories or not spec["series"]:
        raise ValueError("图表缺少分类或数列")
    for name,values in spec["series"].items():
        if len(values)!=len(data.categories) or not all(isinstance(x,(int,float)) for x in values):
            raise ValueError("图表数值必须与分类逐项对应")
        data.add_series(name,values)
    kind={"bar":XL_CHART_TYPE.BAR_CLUSTERED,"column":XL_CHART_TYPE.COLUMN_CLUSTERED,
          "line":XL_CHART_TYPE.LINE_MARKERS}[spec["kind"]]
    frame=slide.shapes.add_chart(kind,*rect,data)
    frame.name=e["id"]
    ch=frame.chart
    ch.has_legend=len(spec["series"])>1
    if ch.has_legend:
        ch.legend.position=XL_LEGEND_POSITION.BOTTOM
        ch.legend.include_in_layout=False
    ch.font.size=Pt(14)
    if spec.get("unit"):
        ch.value_axis.has_title=True
        ch.value_axis.axis_title.text_frame.text=spec["unit"]
    for series,fill in zip(ch.series,(theme["primary"],theme["accent"],"#C07832","#527664")):
        if spec["kind"]=="line":
            series.format.line.color.rgb=color(fill)
        else:
            series.format.fill.solid()
            series.format.fill.fore_color.rgb=color(fill)
