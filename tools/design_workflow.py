"""Local workflow coordinator with explicitly requested raster/vector processing."""
import argparse
import json
from pathlib import Path
from .common import decimal, emit, read_text_limited, skills_path, parse_json
from .print_calculator import calculate
from .image_inspector import inspect_image
from .alpha_checker import check_alpha
from .design_compare import compare
from .svg_validator import validate
from .material_optimizer import optimize
from .cost_calculator import calculate_cost
from .skill_validator import validate_skills
from .local_processing import validate_operations, process_operations
from .color_management import inspect_color
from .font_preflight import inspect_font, validate_text

ROOT = Path(__file__).resolve().parents[1]
TECHNIQUES = {"dtf-textile", "dtf-uv", "sublimation", "paper-print", "printable-vinyl", "vinyl-cut", "laser-cut", "laser-engrave"}
PRINT = {"dtf-textile", "dtf-uv", "sublimation", "paper-print", "printable-vinyl"}
VECTOR = {"vinyl-cut", "laser-cut", "laser-engrave"}
DELIVERABLES = {"concept", "mockup", "raster", "vector", "editable", "revision", "quote", "review", "tutorial", "material-estimate"}
FEATURES = {
    "typography": "typography", "color": "color-management", "product": "product-design",
    "pattern": "pattern-design", "packaging": "packaging", "catalog": "brand-catalog",
    "restoration": "image-restoration", "generation": "image-generation",
    "memory": "design-memory", "trends": "design-trends", "costing": "production-costs",
    "mockup": "mockups", "creative": "creative-design",
    "print-preparation": "print-ready", "vector-preparation": "vector-laser", "vinyl-preparation": "vinyl",
}
ORDER = ("art-direction","design-memory","design-trends","creative-design","product-design",
         "packaging","typography","pattern-design","color-management","brand-catalog",
         "image-generation","image-restoration","print-ready","vector-laser","vinyl",
         "production-costs","mockups","quality-control")
JOB_FIELDS = {"schema_version","deliverable","techniques","features","print","raster","revision","svg","material","costs","operations","typography"}
SECTIONS = {
    "typography": {"font", "text"},
    "print": {"width_cm","height_cm","ppi","aspect_tolerance_percent"},
    "raster": {"file","require_transparency","first_frame"},
    "revision": {"before","allowed_box","threshold"},
    "svg": {"file","width_mm","height_mm","tolerance_mm"},
    "material": {"roll_width","piece_width","piece_height","quantity","unit","gap","side_margin","end_margin","segment_length","increment","rotate"},
    "costs": {"quantity","materials","consumables","labor","overhead","markup","sale_price","currency"},
}
REQUIRED = {
    "typography": {"font", "text"},
    "print": {"width_cm","height_cm","ppi"}, "raster":{"file"}, "revision":{"before"},
    "svg":{"file"}, "material":{"roll_width","piece_width","piece_height","quantity","unit"},
    "costs":{"quantity","materials","consumables","labor","overhead","markup","currency"},
}


def _object(obj, allowed, label):
    if not isinstance(obj, dict):
        raise ValueError(f"{label} must be an object")
    unknown = set(obj) - allowed
    if unknown:
        raise ValueError(f"{label} contains unknown fields: {', '.join(sorted(unknown))}")


def _choice_list(obj, allowed, label):
    if not isinstance(obj, list) or any(not isinstance(x,str) or x not in allowed for x in obj):
        raise ValueError(f"{label} must be a list of known values")
    if len(set(obj)) != len(obj):
        raise ValueError(f"{label} contains duplicates")


def _number(obj, field, positive=False):
    v = obj[field]
    if isinstance(v,bool) or not isinstance(v,(int,float,str)):
        raise ValueError(f"{field} must be a finite decimal number")
    return decimal(v, positive=positive, nonnegative=not positive)


def validate_job(job):
    _object(job, JOB_FIELDS, "brief")
    if type(job.get("schema_version")) is not int or job["schema_version"] != 1:
        raise ValueError("schema_version must be 1")
    if not isinstance(job.get("deliverable"),str) or job["deliverable"] not in DELIVERABLES:
        raise ValueError("Specify a known deliverable")
    _choice_list(job.get("techniques",[]), TECHNIQUES, "techniques")
    _choice_list(job.get("features",[]), set(FEATURES), "features")
    if "operations" in job:
        validate_operations(job['operations'])
    for section, fields in SECTIONS.items():
        if section not in job:
            continue
        data = job[section]
        _object(data, fields, section)
        missing = REQUIRED[section]-set(data)
        if missing:
            raise ValueError(f"{section} missing fields: {', '.join(sorted(missing))}")
        for k,v in data.items():
            if k in {"file","before","font"}:
                if not isinstance(v,str) or not v.strip():
                    raise ValueError(f"{section}.{k} requires a nonempty local file path")
            elif k == "text":
                validate_text(v)
            elif k in {"rotate","require_transparency","first_frame"}:
                if type(v) is not bool:
                    raise ValueError(f"{section}.{k} must be boolean")
            elif k=="quantity":
                if type(v) is not int or v<=0:
                    raise ValueError(f"{section}.{k} must be a positive integer")
            elif k=="allowed_box":
                if not isinstance(v,list) or len(v)!=4 or any(type(x) is not int for x in v) or not (0<=v[0]<v[2] and 0<=v[1]<v[3]):
                    raise ValueError("allowed_box must contain four nonnegative integer coordinates with positive area")
            elif k=="threshold":
                if type(v) is not int or not 0<=v<=255:
                    raise ValueError("threshold must be integer 0..255")
            elif k=="unit":
                if v not in ("mm","cm","m","in"):
                    raise ValueError("material.unit must be mm, cm, m or in")
            elif k=="currency":
                if not isinstance(v,str) or len(v)!=3 or not v.isascii() or not v.isalpha() or not v.isupper():
                    raise ValueError("costs.currency must be three uppercase letters; use one currency")
            else:
                _number(data,k,positive=k in {"width_cm","height_cm","ppi","width_mm","height_mm","roll_width","piece_width","piece_height","segment_length","increment"})
    if "svg" in job and (("width_mm" in job["svg"]) != ("height_mm" in job["svg"])):
        raise ValueError("Both expected SVG dimensions are required together")
    if "material" in job and "segment_length" in job["material"] and "increment" in job["material"]:
        raise ValueError("material uses either fixed segments or continuous purchase increment")
    if "material" in job and "costs" in job and job["material"]["quantity"]!=job["costs"]["quantity"]:
        raise ValueError("material and costs quantities differ; model lots separately")
    if "revision" in job and "raster" not in job:
        raise ValueError("revision comparison requires raster.file")
    return job


def _safe_file(base, value):
    p=Path(value)
    if p.is_absolute():
        raise ValueError("Use relative paths inside the brief directory")
    target=(base/p).resolve()
    if not target.is_relative_to(base.resolve()) or not target.is_file():
        raise ValueError("File must exist inside the brief directory")
    return target


def plan(job, *, process=False):
    validate_job(job)
    selected={"art-direction":["brief and scope"],"quality-control":["review and delivery"]}
    def add(name,reason):
        selected.setdefault(name,[])
        if reason not in selected[name]:
            selected[name].append(reason)
    d=job["deliverable"]
    techniques=set(job.get("techniques",[]))
    if d in {"concept","mockup","raster","vector","editable","revision"}:
        add("creative-design","visual deliverable")
    if d=="mockup":
        add("mockups","mockup requested")
        add("product-design","physical placement")
    if d=="revision" or "revision" in job:
        add("image-generation","targeted revision")
    if d=="vector" or "svg" in job or techniques & {"laser-cut","laser-engrave"}:
        add("vector-laser","vector/laser geometry")
    if techniques & PRINT or "print" in job or "print-preparation" in job.get("features",[]):
        add("print-ready","print dimensions/technique")
        add("color-management","print color review")
        add("product-design","printable area")
    if d=="material-estimate":
        add("product-design","piece dimensions and fit")
        add("vinyl","material layout estimate")
    if techniques & {"vinyl-cut","printable-vinyl"} or "material" in job:
        add("vinyl","material/cut planning")
    if d=="quote" or "costs" in job:
        add("production-costs","quote or cost inputs")
    if "raster" in job and job["raster"].get("require_transparency"):
        add("image-restoration","required transparency")
    if "typography" in job:
        add("typography", "explicit local font and literal text")
    for operation in job.get('operations', []):
        add('color-management' if operation['engine'] == 'color' else 'image-restoration' if operation['engine'] == 'restore' else 'vector-laser', 'explicit local processing')
        if operation['engine'] == 'packaging':
            add('packaging', 'parametric tray generation')
            add('product-design', 'nominal dimensions and physical fit')
    for feature in job.get("features",[]):
        add(FEATURES[feature],"explicit feature: "+feature)
    checks=["skill_structure"]
    if "typography" in job:
        checks.append("font_preflight")
    if (d not in {"quote","tutorial","material-estimate","review"} and (techniques & PRINT or "print-preparation" in job.get("features",[]))) or "print" in job:
        checks.append("print_target")
    if d in {"raster","revision"} or "raster" in job or (d not in {"quote","tutorial","material-estimate","review"} and techniques & PRINT):
        checks.extend(["raster_inspection","alpha_review"])
    if d=="revision" or "revision" in job:
        checks.append("revision_comparison")
    if d=="vector" or "svg" in job or (d not in {"quote","tutorial","material-estimate","review"} and techniques & VECTOR):
        checks.append("svg_preflight")
    if "material" in job or d=="material-estimate" or (d!="tutorial" and "vinyl-cut" in techniques):
        checks.append("material_layout")
    if d=="quote" or "costs" in job or "costing" in job.get("features",[]):
        checks.append("batch_cost")
    if job.get('operations'):
        operation_checks = ['local_processing'] if process else []
        engines = {step['engine'] for step in job['operations']}
        if 'color' in engines:
            operation_checks.append('color_proof')
        if 'packaging' in engines:
            operation_checks.append('packaging_prototype')
        operation_checks.append('processing_files')
        if any('width_px' in step.get('options', {}) for step in job['operations'] if step['engine'] == 'restore'):
            operation_checks.append('native_detail')
        checks[1:1] = operation_checks
        final_engine = job['operations'][-1]['engine']
        if final_engine == 'color':
            checks = [check for check in checks if check not in {'raster_inspection', 'alpha_review'}]
        for check in (('color_profile',) if final_engine == 'color' else ('raster_inspection', 'alpha_review') if final_engine == 'restore' else ('svg_preflight',)):
            if check not in checks:
                checks.append(check)
    return {"schema_version":1,"deliverable":d,"techniques":sorted(techniques),
            "skills":[{"name":"bytutti-"+n,"path":f"skills/bytutti-{n}/SKILL.md","reasons":selected[n]} for n in ORDER if n in selected],
            "planned_checks":checks,"planned_operations":job.get('operations', []),
            "note":"Selected skills are reading guidance, not executed AI agents."}


def run(job, base, execute=False, include_guidance=False, root=ROOT, process=False):
    if process and not execute:
        raise ValueError('Processing requires explicit execution')
    base=Path(base).resolve()
    root=Path(root).resolve()
    result=plan(job, process=process)
    if include_guidance:
        for s in result["skills"]:
            s["guidance"]=read_text_limited(skills_path(root)/Path(s["path"]).relative_to("skills"),limit=100_000)
    result["mode"]="check" if execute else "plan"
    result["checks"]=[]
    result["manual_review"]=[
        "Confirm brief, reference fidelity, approved text, composition and visual quality.",
        "Confirm file editability and provider requirements when applicable.",
        "Physical print, material, machine, color and assembly tests are not performed by this tool.",
    ]
    selected={x["name"] for x in result["skills"]}
    for name,check in {
        "bytutti-typography":"Review exact text, glyphs, font licensing and legibility.",
        "bytutti-color-management":"Review ICC/profile, intended substrate and actual color proof.",
        "bytutti-product-design":"Confirm measured printable area, orientation and physical fit.",
        "bytutti-pattern-design":"Inspect seamless joins in a repeat preview if requested.",
        "bytutti-packaging":"Review dieline, folds, glue zones, closure and prototype.",
        "bytutti-brand-catalog":"Verify original assets, product variants and approved identity.",
        "bytutti-production-costs":"Confirm cost completeness, supplier prices and applicable taxes/fees.",
        "bytutti-image-restoration":"Review alpha visually on contrasting backgrounds; preserve intentional whites.",
        "bytutti-design-memory":"Confirm actual prior approvals; no history accessed by coordinator.",
        "bytutti-design-trends":"Research current sources separately; no online lookup performed.",
    }.items():
        if name in selected:
            result["manual_review"].append(check)

    def record(name,status,message,evidence=None):
        result["checks"].append({"id":name,"status":status,"message":message,"evidence":evidence})
    def action(name, fn):
        try:
            status,message,evidence=fn()
            record(name,status,message,evidence)
        except (ValueError,OSError,ArithmeticError,ImportError) as e:
            record(name,"ERROR",str(e))
    if not execute:
        for name in result["planned_checks"]:
            record(name,"NOT_CHECKED","Plan only; no tool executed.")
        result["status"]="PLAN_ONLY"
        result["production_approved"]=False
        return result

    # Call fixed local functions only; no dynamic command execution or network.
    def check_skills():
        a=validate_skills(skills_path(root))
        expected={f"bytutti-{n}" for n in ORDER}
        present={s["skill"] for s in a["skills"]}
        ok=a["valid"] and expected<=present
        return ("PASS" if ok else "FAIL","Skill files and reference structure; not behavioral validation.",a)
    action("skill_structure",check_skills)
    if process and job.get('operations'):
        if result['checks'][0]['status'] != 'PASS':
            result.update(status='BLOCKED', production_approved=False)
            return result
        try:
            result['processing'] = process_operations(job['operations'], base)
            resampled = any(step['evidence'].get('resampled') for step in result['processing'])
            record('local_processing', 'REVIEW' if resampled else 'PASS',
                   'Local outputs created. Resampling never certifies native detail.', result['processing'])
        except (ValueError, OSError, ArithmeticError, ImportError) as exc:
            record('local_processing', 'ERROR', str(exc))
            result.update(status='BLOCKED', production_approved=False)
            return result
    pd=job.get("print")
    rd=job.get("raster")
    svg=job.get("svg")
    if job.get('operations'):
        if any(step['engine'] == 'color' for step in job['operations']):
            record('color_proof', 'REVIEW', 'ICC processing does not certify physical color. Confirm substrate, profile and RIP/driver settings with the provider.')
        if any(step['engine'] == 'packaging' for step in job['operations']):
            record('packaging_prototype', 'REVIEW', 'Nominal cardstock tray geometry requires material, scoring and physical assembly verification.')
        def processing_files():
            for operation in job['operations']:
                for key in ('input', 'output'):
                    if key in operation:
                        _safe_file(base, operation[key])
                mask = operation.get('options', {}).get('protect_mask')
                if mask:
                    _safe_file(base, mask)
                if operation['engine'] == 'color':
                    for key in ('destination', 'source_profile'):
                        value = operation.get('options', {}).get(key)
                        if value and value not in {'sRGB', 'LAB'}:
                            _safe_file(base, value)
            return 'PASS', 'Declared local processing files exist; this check does not execute or authenticate their creation.', None
        action('processing_files', processing_files)
        final = job['operations'][-1]
        if final['engine'] in {'restore', 'color'} and not rd:
            rd = {'file': final['output']}
        elif final['engine'] != 'restore' and not svg:
            svg = {'file': final['output']}
        if any('width_px' in step.get('options', {}) for step in job['operations'] if step['engine'] == 'restore'):
            record('native_detail', 'REVIEW', 'Requested resampling requires native-source PPI review; output pixels cannot certify source detail.')
    def print_target():
        if not pd:
            return "NOT_CHECKED","Real print dimensions and target PPI required.",None
        a=calculate(pd["width_cm"],pd["height_cm"],pd["ppi"])
        return "PASS","Pixel requirements calculated; native artwork not certified.",a
    def color_profile():
        if not rd:
            return 'NOT_CHECKED', 'No color artifact supplied.', None
        operation = job.get('operations', [])[-1]
        destination = operation['options']['destination']
        if destination not in {'sRGB', 'LAB'}:
            destination = _safe_file(base, destination)
        report = inspect_color(_safe_file(base, rd['file']), first_frame=rd.get('first_frame', False), destination=destination)
        if not report['profile'] or report['profile_matches_mode'] is not True:
            return 'FAIL', 'A valid embedded profile matching the image mode is required.', report
        if not report['destination_matches']:
            return 'FAIL', 'Embedded ICC profile differs from the declared destination; regenerate or correct the brief.', report
        if report['source_metadata']['exif_orientation'] != 1 or report['source_metadata']['frames'] > 1:
            return 'REVIEW', 'Stored orientation or frame selection requires review.', report
        alpha = report['alpha']
        if alpha and alpha['fully_transparent']:
            return 'FAIL', 'Color artifact has no visible pixels.', report
        if rd.get('require_transparency') and (not alpha or not alpha['has_fully_transparent_pixels']):
            return 'FAIL', 'Requested transparency is absent.', report
        if pd:
            report['print'] = calculate(pd['width_cm'], pd['height_cm'], pd['ppi'], report['source_metadata']['pixel_size'])
            if not report['print']['meets_pixel_target']:
                return 'FAIL', 'Native color artifact is below print target.', report
            tolerance = float(decimal(pd.get('aspect_tolerance_percent', 1), nonnegative=True))
            if report['print']['aspect_ratio_delta_percent'] > tolerance:
                return 'REVIEW', 'Color artifact aspect ratio requires review.', report
        return 'PASS', 'Embedded ICC profile and artifact mode checked; no physical color approval.', report
    def raster_inspection():
        if not rd:
            return "NOT_CHECKED","No raster supplied.",None
        p=_safe_file(base,rd["file"])
        a=inspect_image(p,pd["width_cm"] if pd else None,pd["height_cm"] if pd else None,
                        pd["ppi"] if pd else 300,rd.get("first_frame",False))
        if a["alpha"]["fully_transparent"]:
            return "FAIL","Artwork contains no visible pixels.",a
        if a["image"]["exif_orientation"]!=1 or a["image"]["frames"]>1:
            return "REVIEW","Stored orientation or frame selection requires review.",a
        if pd:
            if not a["print"]["meets_pixel_target"]:
                return "FAIL","Native pixels below specified PPI target.",a
            tolerance=float(decimal(pd.get("aspect_tolerance_percent",1),nonnegative=True))
            if a["print"]["aspect_ratio_delta_percent"]>tolerance:
                return "REVIEW","Aspect ratio differs beyond tolerance; do not distort artwork.",a
        elif set(job.get("techniques",[])) & PRINT:
            return "REVIEW","Raster inspected; production dimensions/PPI unknown.",a
        return "PASS","Digital raster checks completed; image appearance not verified.",a
    def alpha_review():
        if not rd:
            return "NOT_CHECKED","No raster supplied.",None
        a=check_alpha(_safe_file(base,rd["file"]),first_frame=rd.get("first_frame",False))
        if a["alpha"]["fully_transparent"]:
            return "FAIL","No visible artwork.",a
        if rd.get("require_transparency") and not a["alpha"]["has_fully_transparent_pixels"]:
            return "FAIL","Requested transparent background has no fully transparent pixels.",a
        if a["edge_candidates"]["light"] or a["edge_candidates"]["dark"]:
            return "REVIEW","Potential fringe candidates; inspect visually.",a
        if "require_transparency" not in rd:
            return "REVIEW","Background requirement not specified.",a
        return "PASS","Alpha conditions met; no candidate count proves halo-free artwork.",a
    def revision_comparison():
        rv=job.get("revision")
        if not rv:
            return "NOT_CHECKED","Original reference and allowed region not supplied.",None
        a=compare(_safe_file(base,rv["before"]),_safe_file(base,rd["file"]),rv.get("threshold",0),rv.get("allowed_box"),rd.get("first_frame",False))
        if any("EXIF" in w for w in a["warnings"]):
            return "REVIEW","EXIF orientation needs normalization.",a
        if a["changed_outside_allowed_box"]:
            return "FAIL","Detected changes outside permitted rectangle.",a
        if rv.get("allowed_box") is None or a["changed_pixels"]==0:
            return "REVIEW","No permitted region or no detectable change; inspect intent.",a
        return "PASS","No pixel differences above threshold outside allowed region; review semantic fidelity.",a
    def svg_preflight():
        if not svg:
            return "NOT_CHECKED","No SVG supplied.",None
        a=validate(_safe_file(base,svg["file"]))
        if (job["deliverable"]=="vector" or set(job.get("techniques",[])) & {"laser-cut","vinyl-cut"}) and not any(a["element_counts"].get(k,0) for k in ("path","rect","circle","ellipse","line","polyline","polygon","use","text")):
            return "FAIL","No candidate vector geometry detected for vector/cut deliverable.",a
        if "width_mm" in svg:
            size=a["physical_size_mm"]
            if None in size:
                return "REVIEW","Expected physical dimensions cannot be verified.",a
            t=decimal(svg.get("tolerance_mm","0.1"),nonnegative=True)
            if any(abs(decimal(actual)-decimal(svg[k],positive=True))>t for actual,k in zip(size,("width_mm","height_mm"))):
                return "FAIL","SVG physical dimensions outside specified tolerance.",a
        if a["findings"] or "width_mm" not in svg:
            return "REVIEW","Static flags or expected physical dimensions require review.",a
        return "PASS","No static flags and specified SVG size matches; not cut-ready certification.",a
    def material_layout():
        if "material" not in job:
            return "NOT_CHECKED","Material dimensions, quantity and constraints missing.",None
        m=job["material"].copy()
        unit=m.pop("unit")
        a=optimize(**m)
        a["unit"]=unit
        return "PASS","Rectangular layout calculated; no free-form nesting or reserve proof.",a
    def batch_cost():
        if "costs" not in job:
            return "NOT_CHECKED","Batch costs, labor and markup not supplied.",None
        c=job["costs"].copy()
        currency=c.pop("currency")
        a=calculate_cost(**c)
        a["currency"]=currency
        return "PASS","Quoted calculation only; completeness/taxes require review.",a
    def font_preflight():
        spec = job['typography']
        evidence = inspect_font(_safe_file(base, spec['font']), spec['text'])
        if evidence['missing_codepoints']:
            return 'FAIL', 'Literal text has characters without usable base Unicode cmap mappings; do not substitute silently.', evidence
        return 'REVIEW', 'Base cmap covers literal text; licensing, shaping, legibility and target-software review remain required.', evidence
    handlers={"font_preflight":font_preflight,"color_profile":color_profile,"print_target":print_target,"raster_inspection":raster_inspection,"alpha_review":alpha_review,
              "revision_comparison":revision_comparison,"svg_preflight":svg_preflight,"material_layout":material_layout,"batch_cost":batch_cost}
    recorded = {row['id'] for row in result['checks']}
    for name in result["planned_checks"]:
        if name in recorded:
            continue
        action(name,handlers[name])
    statuses={c["status"] for c in result["checks"]}
    result["status"]="BLOCKED" if statuses & {"FAIL","ERROR"} else "REVIEW_REQUIRED" if statuses & {"REVIEW","NOT_CHECKED"} or len(result["checks"])==1 else "DIGITAL_CHECKS_PASSED"
    result["production_approved"]=False
    result["limitations"]="Listed checks and explicitly requested local processing only. No AI, semantic fidelity certification, quote approval or physical production testing. Existing outputs may be checked without re-executing operations."
    return result


def strict_object(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key]=value
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("brief",help="JSON brief; assets must be relative to the brief directory")
    p.add_argument("--run",action="store_true",help="Execute planned local checks; default plans only")
    p.add_argument('--process', action='store_true', help='With --run, create the explicitly listed local operation outputs')
    p.add_argument("--include-guidance",action="store_true",help="Include selected SKILL.md bodies (not executed)")
    a=p.parse_args()
    try:
        brief=Path(a.brief).resolve()
        job=parse_json(read_text_limited(brief,limit=100_000),object_pairs_hook=strict_object)
        report=run(job,brief.parent,a.run,a.include_guidance,process=a.process)
        emit(report)
    except (ValueError,OSError,ArithmeticError,ImportError) as exc:
        p.exit(2,f"Error: {exc}\n")
    if report["status"]=="BLOCKED":
        p.exit(1)
    if report["status"]=="REVIEW_REQUIRED":
        p.exit(3)


if __name__=="__main__":
    main()
