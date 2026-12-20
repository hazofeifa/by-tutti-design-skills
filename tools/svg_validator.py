"""Conservative SVG preflight: XML, units, raster/reference and simple path/duplicate flags."""
import argparse
from collections import Counter
import math
import re
from xml.etree import ElementTree as ET
from .common import cli, read_text_limited

SVG_NS = "http://www.w3.org/2000/svg"
NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
UNITS_MM = {"mm": 1, "cm": 10, "in": 25.4, "pt": 25.4/72, "pc": 25.4/6, "px": 25.4/96, "": 25.4/96}
SHAPES = {"path", "rect", "circle", "ellipse", "line", "polyline", "polygon"}
GEOMETRY_ATTRS = {"d","x","y","x1","x2","y1","y2","width","height","rx","ry","cx","cy","r","points"}


def local(q):
    return q.rsplit("}", 1)[-1]


def physical_mm(value):
    if value is None:
        return None
    m = re.fullmatch(r"\s*(" + NUMBER + r")\s*(mm|cm|in|pt|pc|px)?\s*", value)
    if not m:
        return None
    n = float(m[1]) * UNITS_MM[m[2] or ""]
    return round(n, 6) if math.isfinite(n) and n > 0 else None


def validate(path):
    raw = read_text_limited(path)
    if re.search(r"<!\s*(?:DOCTYPE|ENTITY)", raw, re.I):
        raise ValueError("DTD/entity declarations are not accepted")
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        raise ValueError(f"Invalid XML: {exc}") from exc
    if root.tag not in {"svg", f"{{{SVG_NS}}}svg"}:
        raise ValueError("Root is not SVG")
    counts = Counter()
    evidence = []
    duplicates = Counter()
    vb = root.get("viewBox")
    viewbox_valid = False
    vb_values = None
    if vb:
        try:
            vb_values = [float(x) for x in re.split(r"[\s,]+", vb.strip())]
            viewbox_valid = len(vb_values) == 4 and all(math.isfinite(x) for x in vb_values) and all(x > 0 for x in vb_values[2:])
        except ValueError:
            pass
    width, height = physical_mm(root.get("width")), physical_mm(root.get("height"))
    if width is None or height is None:
        evidence.append({"code":"physical_dimensions_unknown","severity":"warning","detail":"Explicit, positive absolute width/height required; percentages/relative units not resolved."})
    if not viewbox_valid:
        evidence.append({"code":"viewbox_missing_or_invalid","severity":"warning","detail":"Inspect scale in target software."})
        vb_values = None
    if width and height and viewbox_valid and not math.isclose(width/height, vb_values[2]/vb_values[3], rel_tol=1e-4):
        evidence.append({"code":"aspect_ratio_mismatch","severity":"warning","detail":"Physical dimensions and viewBox aspect differ; inspect preserveAspectRatio and actual scale."})
    # Iterative walk; duplicate detection only for identical local geometry in equivalent
    # textual transform chains. It does not flatten transforms, CSS or instanced geometry.
    stack = [(root, ())]
    while stack:
        e, transforms = stack.pop()
        tag = local(e.tag)
        foreign = e.tag.startswith('{') and not e.tag.startswith(f'{{{SVG_NS}}}')
        if foreign:
            tag = 'foreign:' + tag
        counts[tag] += 1
        tr = transforms + ((e.get("transform"),) if e.get("transform") else ())
        stack.extend((child, tr) for child in e)
        if foreign:
            evidence.append({'code': 'foreign_namespace', 'severity': 'warning', 'id': e.get('id'),
                             'detail': 'Foreign elements are not treated as SVG cut geometry.'})
            continue
        if tag in SHAPES:
            attrs = tuple(sorted((k, " ".join(v.split())) for k,v in e.attrib.items() if k in GEOMETRY_ATTRS))
            duplicates[(tag,tr,attrs)] += 1
        if tag == "path":
            commands = re.findall(r"[MmZzLlHhVvCcSsQqTtAa]", e.get("d",""))
            # Subpath flags only, not a path-grammar or topology parser.
            subpaths = re.split(r"(?=[Mm])", "".join(commands))
            if not commands:
                evidence.append({"code":"path_empty_or_unrecognized","severity":"warning","id":e.get("id")})
            elif any(s and s[-1] not in "Zz" for s in subpaths):
                evidence.append({"code":"path_without_explicit_close","severity":"warning","id":e.get("id"),"detail":"May be valid for engraving; verify intent. Explicit close is not proof of topology."})
        if tag in {"line","polyline"}:
            evidence.append({"code":"open_primitive","severity":"warning","id":e.get("id"),"detail":"Open geometry may be deliberate."})
        if tag == "image":
            href = next((v for k,v in e.attrib.items() if local(k)=="href"),"")
            evidence.append({"code":"image_element","severity":"warning","id":e.get("id"),"detail":"Embedded or linked image is not editable cut geometry; may be intended for engraving.","embedded":href.startswith("data:")})
        if tag in {"text","use","style","foreignObject","script","mask","clipPath","filter"}:
            evidence.append({"code":f"inspect_{tag}","severity":"warning","id":e.get("id"),"detail":"Target software support or rendering/instancing must be verified."})
        for k,v in e.attrib.items():
            if local(k)=="href" and v and not v.startswith(("#","data:")):
                evidence.append({"code":"external_reference","severity":"warning","id":e.get("id")})
    for (tag,_,_), count in duplicates.items():
        if count > 1:
            evidence.append({"code":"possible_duplicate_geometry","severity":"warning","element":tag,"count":count,"detail":"Matching raw geometry and transform chain; may be intentional or in definitions."})
    return {"xml_well_formed":True,"physical_size_mm":[width,height],"viewBox":vb_values,
            "element_counts":dict(sorted(counts.items())),"findings":evidence,
            "status":"REVIEW" if evidence else "NO_STATIC_FLAGS",
            "limitations":["Static preflight only. No full SVG path parsing, rendering, CSS resolution, actual curve equivalence, intersections, kerf or mechanical validation.",
                           "CSS pixels use 96 px/in; verify scale in cutter software. This is not a safety or cut-ready certificate."]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("svg")
    cli(p,lambda a:validate(a.svg))


if __name__=="__main__":
    main()
