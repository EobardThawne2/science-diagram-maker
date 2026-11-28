"""Conservative SVG validator: unsupported geometry fails closed."""
import math
import re
from lxml import etree

SVG_NS = "http://www.w3.org/2000/svg"
ANIMATION_TAGS = {"animate", "animateTransform", "animateMotion", "set"}
SUPPORTED_SHAPES = {"rect", "circle", "ellipse", "line", "text", "title", "desc", "g", "svg", "animate", "animateTransform", "animateMotion", "set", "style"}

def _local(element):
    return etree.QName(element).localname

def _num(value, default=0):
    if value is None:
        return float(default)
    if not re.fullmatch(r"[-+]?\d+(?:\.\d+)?", value.strip()):
        raise ValueError("Only numeric SVG coordinates are supported")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("Non-finite coordinate")
    return number

def _bounds(element):
    a = element.attrib
    tag = _local(element)
    if tag == "rect":
        x, y, w, h = (_num(a.get(k)) for k in ("x", "y", "width", "height"))
        if w < 0 or h < 0: raise ValueError("Negative dimensions")
        return x, y, x+w, y+h
    if tag == "circle":
        x, y, r = _num(a.get("cx")), _num(a.get("cy")), _num(a.get("r"))
        if r < 0: raise ValueError("Negative radius")
        return x-r, y-r, x+r, y+r
    if tag == "ellipse":
        x, y, rx, ry = (_num(a.get(k)) for k in ("cx", "cy", "rx", "ry"))
        if rx < 0 or ry < 0: raise ValueError("Negative radius")
        return x-rx, y-ry, x+rx, y+ry
    if tag == "line":
        x1,y1,x2,y2 = (_num(a.get(k)) for k in ("x1","y1","x2","y2"))
        return min(x1,x2), min(y1,y2), max(x1,x2), max(y1,y2)
    if tag == "text":
        raise ValueError("Text glyph bounds require browser rendering")
    return None

def validate_svg(svg: str) -> dict[str, bool]:
    checks = dict.fromkeys(["parseable", "within_viewbox", "title_and_labels", "animated", "safe_svg"], False)
    try:
        root = etree.fromstring(svg.encode("utf-8"), parser=etree.XMLParser(resolve_entities=False, no_network=True, remove_comments=True))
        if root.tag != "{"+SVG_NS+"}svg":
            return checks
        checks["parseable"] = True
        vb = [_num(x) for x in root.get("viewBox", "").split()]
        if len(vb) != 4 or vb[2] <= 0 or vb[3] <= 0: raise ValueError("Invalid viewBox")
        x,y,w,h = vb
        elements = [e for e in root.iter() if isinstance(e.tag,str)]
        checks["title_and_labels"] = any(_local(e)=="title" and "".join(e.itertext()).strip() for e in elements) and sum(_local(e)=="text" and bool("".join(e.itertext()).strip()) for e in elements)>=3
        checks["animated"] = any(_local(e) in ANIMATION_TAGS for e in elements)
        safe = not bool(root.getroottree().docinfo.doctype)
        bounded = True
        for e in elements:
            tag = _local(e)
            if tag not in SUPPORTED_SHAPES or etree.QName(e).namespace != SVG_NS:
                safe = False
                bounded = False
            if tag == "style":
                safe = False
                bounded = False
            if e.get("transform") or e.get("style"):
                bounded = False
            for key,value in e.attrib.items():
                attr = etree.QName(key).localname.lower()
                if attr.startswith("on") or attr in {"href","src","style"} or re.search(r"url\s*\(",value,re.I):
                    safe = False
            if tag in {"rect","circle","ellipse","line","text"}:
                try:
                    extent = _bounds(e)
                    if extent and not (x <= extent[0] <= extent[2] <= x+w and y <= extent[1] <= extent[3] <= y+h): bounded = False
                except ValueError:
                    bounded = False
        checks["within_viewbox"] = bounded
        checks["safe_svg"] = safe
    except (ValueError, etree.XMLSyntaxError, UnicodeError):
        pass
    return checks
