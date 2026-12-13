"""Evidence-bound local raster critique and comparative review; not an aesthetic classifier."""
import argparse
from collections import deque
import hashlib
import re
from pathlib import Path
from PIL import Image

from .common import emit
from .design_evaluation import fingerprint, obj, string, version, plan as evaluation_plan
from .orchestrator import load
from .raster import load_rgba, alpha_summary
from .visual_inspector import composition, foreground, color, ocr
from .visual_review import STYLES
from .print_calculator import calculate
from .alpha_checker import check_alpha
from .design_compare import compare as compare_raster

FIELDS=("schema_version","case","style","background","alpha_min","background_tolerance","print",
        "transparency","min_margin_percent","coverage_range_percent","centroid",
        "expected_text","allowed_box","pixel_threshold")
VISUAL = {
    "hierarchy":"Is the focal point clear, with purposeful visual hierarchy?",
    "balance":"Are visual weight, negative space and intentional asymmetry appropriate?",
    "legibility":"Are exact text, contrast, legibility, spelling and typography appropriate?",
    "style_fidelity":"Does the result match the requested style, proportions, and intended details?",
    "visual_defects":"Check unintended artifacts, seams, halos, anatomy, distortions and clipped details on actual artwork.",
    "composition":"Check arrangement, rhythm, proportion and relationship among decorative elements.",
}
CRITICAL={"brief","text","reference","revision","visual_defects","legibility"}
STATUSES=("PASS","FAIL","NOT_CHECKED")
SCORE_LIMIT=512

def number(v,label,lo,hi):
    if isinstance(v,bool) or not isinstance(v,(int,float)):
        raise ValueError(label+" must be a number")
    if not lo<=v<=hi:
        raise ValueError(label+" outside allowed range")
    return v

def validate_spec(spec):
    obj(spec,FIELDS,"critique contract")
    version(spec)
    evaluation_plan(spec["case"])
    if spec["style"] not in STYLES:
        raise ValueError("Unknown style profile")
    if spec["background"] is not None:
        color(spec["background"])
    for field,lo,hi in (("alpha_min",1,255),("background_tolerance",0,255),("pixel_threshold",0,255)):
        if type(spec[field]) is not int or not lo<=spec[field]<=hi:
            raise ValueError(field+" invalid threshold")
    if spec["transparency"] is not None and type(spec["transparency"]) is not bool:
        raise ValueError("transparency must be true, false or null")
    if spec["print"] is not None:
        obj(spec["print"],("width_cm","height_cm","ppi","aspect_tolerance_percent"),"print")
        for k in ("width_cm","height_cm","ppi"):
            number(spec["print"][k],k,0.001,10000)
        number(spec["print"]["aspect_tolerance_percent"],"aspect tolerance",0,100)
    if spec["min_margin_percent"] is not None:
        number(spec["min_margin_percent"],"minimum margin",0,49)
    r=spec["coverage_range_percent"]
    if r is not None:
        if not isinstance(r,list) or len(r)!=2:
            raise ValueError("coverage range must have two values")
        number(r[0],"coverage min",0,100);number(r[1],"coverage max",0,100)
        if r[0]>r[1]:raise ValueError("coverage range reversed")
    c=spec["centroid"]
    if c is not None:
        obj(c,("x","y","tolerance"),"centroid")
        for k in c:number(c[k],k,0,1)
    if spec["expected_text"] is not None:
        string(spec["expected_text"],"expected text",500)
    box=spec["allowed_box"]
    if box is not None and (not isinstance(box,list) or len(box)!=4 or any(type(x) is not int for x in box) or not (0<=box[0]<box[2] and 0<=box[1]<box[3])):
        raise ValueError("allowed_box must be a positive pixel rectangle")
    return spec

def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()

def sample_details(im,mask):
    """Bounded four-connected mask component candidates and luminance context."""
    if mask is None:return {"status":"NOT_CHECKED","reason":"Explicit background required for opaque artwork"}
    sample=im.copy()
    sample.thumbnail((SCORE_LIMIT,SCORE_LIMIT),Image.Resampling.NEAREST)
    sm=mask.resize(sample.size,Image.Resampling.NEAREST)
    w,h=sm.size
    data=bytearray(sm.tobytes())
    count=sum(v!=0 for v in data)
    if not count:return {"status":"NOT_CHECKED","reason":"No foreground in bounded sample"}
    components=[];edges=0
    for i,v in enumerate(data):
        if not v:continue
        x=i%w;y=i//w
        if x==0 or x==w-1 or y==0 or y==h-1 or not data[i-1] or not data[i+1] or not data[i-w] or not data[i+w]:
            edges+=1
    for i in range(len(data)):
        if not data[i]:continue
        data[i]=0
        queue=deque([i]);n=0
        while queue:
            j=queue.popleft();n+=1
            x=j%w;y=j//w
            for k in ((j-1 if x else -1),(j+1 if x<w-1 else -1),(j-w if y else -1),(j+w if y<h-1 else -1)):
                if k>=0 and data[k]:
                    data[k]=0;queue.append(k)
        components.append(n)
    # Luminance ratios are sampled pixel/background context, not text recognition or WCAG conformance.
    def lum(rgb):
        f=lambda x:x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4
        return sum(a*f(b/255) for a,b in zip((.2126,.7152,.0722),rgb))
    contrasts={}
    for label,bg in (("light",(255,255,255)),("dark",(36,36,36))):
        canvas=Image.alpha_composite(Image.new("RGBA",sample.size,(*bg,255)),sample).convert("RGB")
        base=lum(bg)
        pix=canvas.get_flattened_data() if hasattr(canvas,"get_flattened_data") else canvas.getdata()
        low=0
        for rgb,m in zip(pix,sm.tobytes()):
            if m:
                a=lum(rgb)
                low+= (max(a,base)+.05)/(min(a,base)+.05)<3
        contrasts[label]=round(low/count*100,3)
    return {"status":"HEURISTIC_SAMPLE","sample_size":[w,h],"foreground_sample_pixels":count,
            "component_count":len(components),"tiny_components_le_3_sample_px":sum(n<=3 for n in components),
            "largest_component_percent":round(max(components)/count*100,3),
            "boundary_foreground_percent":round(edges/count*100,3),"low_contrast_sample_percent":contrasts,
            "limitations":"Nearest-neighbor sample; small strokes can vanish or split. Components, boundary and contrast are visual review cues, not defect verdicts or typography/machine tolerances."}

def manual_rubric(spec,has_reference,has_before):
    p=evaluation_plan(spec["case"])
    # Production technical criteria remain manual if not explicitly measured by digital gates.
    rows={c["id"]:c["expectation"] for c in p["checks"]}
    for k,v in VISUAL.items():rows.setdefault(k,v)
    rows["style_fidelity"] += " " + STYLES[spec["style"]]
    if spec["expected_text"] is not None:rows["text"]="Exact text: "+spec["expected_text"]
    if has_reference:rows.setdefault("reference","Compare approved reference details and proportions.")
    if has_before or spec["allowed_box"] is not None:
        rows.setdefault("revision","Only allowed modifications; preserve locked elements.")
    return [{"id":k,"expectation":v,"critical":k in CRITICAL} for k,v in sorted(rows.items())]

def inspect(spec,artwork,reference=None,before=None,run_ocr=False,language="eng"):
    validate_spec(spec)
    files={"artwork":sha(artwork),"reference":sha(reference) if reference else None,"before":sha(before) if before else None}
    im,meta=load_rgba(artwork)
    if reference:load_rgba(reference)
    if before:load_rgba(before)
    metrics=composition(im,spec["background"],spec["background_tolerance"],spec["alpha_min"])
    mask=foreground(im,spec["background"],spec["background_tolerance"],spec["alpha_min"])
    details=sample_details(im,mask)
    alpha=alpha_summary(im)
    fringe=check_alpha(artwork)["edge_candidates"]
    gates=[]
    def gate(id,status,evidence):gates.append({"id":id,"status":status,"evidence":evidence})
    gate("visible_artwork","FAIL" if alpha["fully_transparent"] else "NOT_CHECKED" if metrics["status"]=="NO_FOREGROUND" else "PASS",
         {"alpha_visible":not alpha["fully_transparent"],"mask_status":metrics["status"]})
    gate("stored_orientation","PASS" if meta["exif_orientation"]==1 else "NOT_CHECKED",{"exif_orientation":meta["exif_orientation"]})
    flag=spec["transparency"]
    if flag is not None:
        ok=alpha["has_fully_transparent_pixels"] if flag else alpha["fully_opaque"]
        gate("background_requirement","PASS" if ok else "FAIL",{"requested_transparency":flag,"alpha":alpha})
    if spec["print"] is not None:
        p=spec["print"]
        result=calculate(p["width_cm"],p["height_cm"],p["ppi"],list(im.size))
        gate("pixel_target","PASS" if result["meets_pixel_target"] else "FAIL",result)
        gate("aspect_ratio","PASS" if float(result["aspect_ratio_delta_percent"])<=p["aspect_tolerance_percent"] else "FAIL",
             {"delta_percent":result["aspect_ratio_delta_percent"],"tolerance_percent":p["aspect_tolerance_percent"]})
    if spec["min_margin_percent"] is not None:
        margins=metrics.get("margin_percent")
        gate("safe_margin","NOT_CHECKED" if margins is None else "PASS" if min(margins.values())>=spec["min_margin_percent"] else "FAIL",
             {"measured_percent":margins,"minimum_percent":spec["min_margin_percent"]})
    if spec["coverage_range_percent"] is not None:
        cov=metrics.get("coverage_percent");lo,hi=spec["coverage_range_percent"]
        gate("foreground_coverage","NOT_CHECKED" if cov is None else "PASS" if lo<=cov<=hi else "FAIL",
             {"measured_percent":cov,"allowed_percent":[lo,hi]})
    if spec["centroid"] is not None:
        target=spec["centroid"];center=metrics.get("centroid_normalized_xy")
        ok=center is not None and None not in center
        gate("centroid_target","NOT_CHECKED" if not ok else "PASS" if max(abs(center[0]-target["x"]),abs(center[1]-target["y"]))<=target["tolerance"] else "FAIL",
             {"measured_xy":center,"target":target})
    if spec["allowed_box"] is not None:
        if spec["allowed_box"][2]>im.width or spec["allowed_box"][3]>im.height:
            raise ValueError("Allowed box exceeds artwork dimensions")
        if before is None:
            gate("protected_pixels","NOT_CHECKED",{"reason":"Baseline required"})
        else:
            try:
                diff=compare_raster(before,artwork,spec["pixel_threshold"],spec["allowed_box"])
                outcome="NOT_CHECKED" if any("EXIF" in w for w in diff["warnings"]) else "FAIL" if diff["changed_outside_allowed_box"] else "PASS"
                gate("protected_pixels",outcome,diff)
            except ValueError as e:gate("protected_pixels","NOT_CHECKED",{"reason":str(e)})
    ocr_result=ocr(im,spec["expected_text"],language) if run_ocr else {"status":"NOT_CHECKED","reason":"OCR not requested"}
    rubric=manual_rubric(spec,bool(reference),bool(before))
    # Detect file changes during the inspection instead of binding mixed snapshots.
    if files!={"artwork":sha(artwork),"reference":sha(reference) if reference else None,"before":sha(before) if before else None}:
        raise ValueError("Input files changed during critique; repeat the inspection")
    packet={"schema_version":1,"contract_fingerprint":fingerprint(spec),"contract":spec,"files":files,
            "metadata":meta,"metrics":metrics,"sample_details":details,"alpha_edge_candidates":fringe,
            "ocr":ocr_result,"digital_gates":gates,"manual_rubric":rubric,
            "note":"Measured gates are explicit contract checks. Heuristics and OCR candidates are not approvals or AI provenance detection.",
            "production_approved":False}
    packet["packet_fingerprint"]=fingerprint(packet)
    return packet

def validate_files(files):
    obj(files,("artwork","reference","before"),"artifact hashes")
    for k,v in files.items():
        if v is None and k!="artwork":continue
        if not isinstance(v,str) or not re.fullmatch(r"[0-9a-f]{64}",v):
            raise ValueError("Invalid artifact fingerprint")

def validate_gates(gates,spec):
    expected={"visible_artwork","stored_orientation"}
    if spec["transparency"] is not None:expected.add("background_requirement")
    if spec["print"] is not None:expected.update(("pixel_target","aspect_ratio"))
    for key,id in (("min_margin_percent","safe_margin"),("coverage_range_percent","foreground_coverage"),("centroid","centroid_target"),("allowed_box","protected_pixels")):
        if spec[key] is not None:expected.add(id)
    if not isinstance(gates,list) or len(gates)!=len(expected):raise ValueError("Digital gates mismatch")
    for g in gates:
        obj(g,("id","status","evidence"),"digital gate")
        if g["id"] not in expected or g["status"] not in STATUSES or not isinstance(g["evidence"],dict):
            raise ValueError("Invalid digital gate")
        expected.remove(g["id"])
    if expected:raise ValueError("Missing digital gates")

def validate_packet(packet):
    obj(packet,("schema_version","contract_fingerprint","contract","files","metadata","metrics","sample_details","alpha_edge_candidates","ocr","digital_gates","manual_rubric","note","production_approved","packet_fingerprint"),"critique packet")
    version(packet)
    validate_spec(packet["contract"])
    if packet["contract_fingerprint"]!=fingerprint(packet["contract"]) or packet["packet_fingerprint"]!=fingerprint({k:v for k,v in packet.items() if k!="packet_fingerprint"}):
        raise ValueError("Packet fingerprint mismatch")
    if packet["production_approved"] is not False:
        raise ValueError("Invalid production flag")
    validate_files(packet["files"])
    validate_gates(packet["digital_gates"],packet["contract"])
    if packet["manual_rubric"]!=manual_rubric(packet["contract"],bool(packet["files"]["reference"]),bool(packet["files"]["before"])):
        raise ValueError("Rubric mismatch")
    return packet

def template(packet):
    validate_packet(packet)
    return {"schema_version":1,"packet_fingerprint":packet["packet_fingerprint"],
            "observations":{r["id"]:{"status":"NOT_CHECKED","evidence":"Pending actual review","location":None,"correction":None} for r in packet["manual_rubric"]}}

def assess(packet,observations,artwork,reference=None,before=None):
    validate_packet(packet)
    # Recompute every identity field; packet fingerprint is not a signature.
    actual={"artwork":sha(artwork),"reference":sha(reference) if reference else None,"before":sha(before) if before else None}
    if packet["files"]!=actual:raise ValueError("Artifacts differ from inspected packet; re-inspect")
    obj(observations,("schema_version","packet_fingerprint","observations"),"review")
    version(observations)
    if observations["packet_fingerprint"]!=packet["packet_fingerprint"]:raise ValueError("Stale review packet")
    ids={r["id"] for r in packet["manual_rubric"]}
    obj(observations["observations"],ids,"observations")
    rows=[]
    w,h=packet["metadata"]["pixel_size"]
    for criterion in packet["manual_rubric"]:
        c=criterion["id"];r=observations["observations"][c]
        obj(r,("status","evidence","location","correction"),c)
        if r["status"] not in STATUSES:raise ValueError("Invalid manual status")
        string(r["evidence"],c+" evidence",2000)
        if r["location"] is not None:
            b=r["location"]
            if not isinstance(b,list) or len(b)!=4 or any(type(v) is not int for v in b) or not(0<=b[0]<b[2]<=w and 0<=b[1]<b[3]<=h):
                raise ValueError("Observation location outside pixel axes")
        if r["status"]=="FAIL":
            string(r["correction"],c+" correction",1000)
        elif r["correction"] is not None:raise ValueError("Correction only valid for FAIL")
        if r["status"]=="PASS" and ((c=="reference" and not reference) or (c=="revision" and not before)):
            raise ValueError("Reference/revision PASS requires the corresponding bound file")
        rows.append({**criterion,**r})
    g=packet["digital_gates"]
    bad=[r["id"] for r in g if r["status"]=="FAIL"]
    missing=[r["id"] for r in g if r["status"]=="NOT_CHECKED"]
    failed=[r["id"] for r in rows if r["status"]=="FAIL"]
    pending=[r["id"] for r in rows if r["status"]=="NOT_CHECKED"]
    status="BLOCKED" if bad or failed else "REVIEW_REQUIRED" if missing or pending else "REPORTED_REVIEW_COMPLETE"
    measurements={k:packet["metrics"].get(k) for k in ("coverage_percent","margin_percent","centroid_normalized_xy")}
    report={"schema_version":1,"contract_fingerprint":packet["contract_fingerprint"],"packet_fingerprint":packet["packet_fingerprint"],
            "files":packet["files"],"status":status,"digital_gates":g,"observations":rows,"measurements":measurements,
            "blocking_gates":bad,"manual_failures":failed,"pending_gates":missing,"pending_manual":pending,
            "production_approved":False,"note":"Manual statuses are supplied observations, not authenticated aesthetic judgments or production approval."}
    report["report_fingerprint"]=fingerprint(report)
    return report

def compare_reviews(a,b):
    for r in (a,b):
        obj(r,("schema_version","contract_fingerprint","packet_fingerprint","files","status","digital_gates","observations","measurements","blocking_gates","manual_failures","pending_gates","pending_manual","production_approved","note","report_fingerprint"),"critique report")
        version(r)
        if r["report_fingerprint"]!=fingerprint({k:v for k,v in r.items() if k!="report_fingerprint"}) or r["production_approved"] is not False:
            raise ValueError("Report fingerprint mismatch")
    if a["contract_fingerprint"]!=b["contract_fingerprint"] or any(a["files"][k]!=b["files"][k] for k in ("reference","before")):
        raise ValueError("Reviews use different contract or reference/baseline")
    # No weighted average. Compare status transition criterion by criterion.
    def delta(x,y):
        if isinstance(x,(int,float)) and isinstance(y,(int,float)):return round(y-x,5)
        if isinstance(x,dict) and isinstance(y,dict) and x.keys()==y.keys():return {k:delta(x[k],y[k]) for k in x}
        if isinstance(x,list) and isinstance(y,list) and len(x)==len(y):return [delta(a,b) for a,b in zip(x,y)]
        return None
    for r in (a,b):
        validate_files(r["files"])
        for key in ("digital_gates","observations"):
            rows=r[key]
            if len({x["id"] for x in rows})!=len(rows) or any(x["status"] not in STATUSES for x in rows):
                raise ValueError("Invalid report criteria")

    def mapping(r):
        return {**{"digital:"+x["id"]:x["status"] for x in r["digital_gates"]},
                **{"manual:"+x["id"]:x["status"] for x in r["observations"]}}
    x,y=mapping(a),mapping(b)
    if x.keys()!=y.keys():raise ValueError("Review criteria differ")
    order={"FAIL":0,"NOT_CHECKED":1,"PASS":2}
    changes=[{"criterion":k,"before":x[k],"after":y[k]} for k in sorted(x) if x[k]!=y[k]]
    improved=[z for z in changes if order[z["after"]]>order[z["before"]] and z["after"]=="PASS"]
    regressed=[z for z in changes if order[z["after"]]<order[z["before"]] or z["before"]=="FAIL" and z["after"]=="NOT_CHECKED"]
    # FAIL -> NOT_CHECKED is loss of evidence, not improvement.
    outcome="REGRESSION_OR_TRADEOFF" if regressed else "IMPROVEMENTS_REPORTED" if improved else "NO_STATUS_IMPROVEMENT"
    return {"status":outcome,"before_status":a["status"],"after_status":b["status"],"improvements":improved,"regressions":regressed,
            "changes":changes,"measurement_deltas":delta(a["measurements"],b["measurements"]),"production_approved":False,"note":"Compare reported states; no universal aesthetic ranking. Pending and failed criteria remain open."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    for name in ("inspect","assess"):
        q=sub.add_parser(name);q.add_argument("contract" if name=="inspect" else "packet");q.add_argument("artwork")
        q.add_argument("--reference");q.add_argument("--before")
        if name=="inspect":q.add_argument("--ocr",action="store_true");q.add_argument("--ocr-language",default="eng")
        else:q.add_argument("observations")
    q=sub.add_parser("template");q.add_argument("packet")
    q=sub.add_parser("compare");q.add_argument("before");q.add_argument("after")
    args=p.parse_args()
    try:
        if args.command=="inspect":result=inspect(load(args.contract),args.artwork,args.reference,args.before,args.ocr,args.ocr_language)
        elif args.command=="template":result=template(load(args.packet))
        elif args.command=="assess":result=assess(load(args.packet),load(args.observations),args.artwork,args.reference,args.before)
        else:result=compare_reviews(load(args.before),load(args.after))
        emit(result)
    except (ValueError,OSError,TypeError,KeyError,ArithmeticError) as exc:p.exit(2,f"Error: {exc}\n")

if __name__=="__main__":main()
