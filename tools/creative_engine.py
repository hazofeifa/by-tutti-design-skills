"""Creative briefs, distinct composition prompts, opt-in generation, protected edits and raster fitting."""
import argparse
import base64
import hashlib
import io
import json
import os
from pathlib import Path
from decimal import ROUND_CEILING
from PIL import Image, ImageChops, ImageDraw
from .common import decimal, emit
from .design_evaluation import load, obj, version, identifier, string, fingerprint, plan as evaluation_plan
from .design_workflow import run as workflow_run, PRINT
from .print_calculator import calculate
from .raster import load_rgba, MAX_PIXELS
from .visual_inspector import color, composition
from .visual_review import STYLES

LAYOUTS = {
    "hero": ("Protagonista lateral", "Place the main subject on one side and literal text on the other, with an intentional counterbalance and restrained corner motifs."),
    "center": ("Emblema central", "Center the protagonist and arrange the literal text in a clearly separate aligned band; use a compact symmetrical frame of sparse motifs."),
    "scatter": ("Campo decorativo", "Create an open field of small spaced motifs, a distinct focal cluster and a clear text zone; no solid background or crowded ornamentation unless explicitly requested."),
}
FIELDS = {"schema_version","job_id","operation","product","technique","subject","text","style","palette","motifs","locked","avoid","width_cm","height_cm","ppi","margin_cm","background","reference_required","change","allowed_box"}

def strings(value,label):
    if not isinstance(value,list) or len(value)>16:raise ValueError(f"{label} requires a list of up to 16 strings")
    for v in value:string(v,label,300)
    return value

def number(value, *, positive=False):
    if isinstance(value,bool) or not isinstance(value,(str,int,float)):raise ValueError("Expected a decimal number")
    return decimal(value,positive=positive,nonnegative=not positive)

def box_valid(box,size=None):
    if not isinstance(box,(list,tuple)) or len(box)!=4 or any(type(v) is not int for v in box) or not (0<=box[0]<box[2] and 0<=box[1]<box[3]):
        raise ValueError("Rectangle must be four integer half-open pixel coordinates")
    if size and (box[2]>size[0] or box[3]>size[1]):raise ValueError("Rectangle outside original pixels")
    return tuple(box)

def validate(brief):
    obj(brief,FIELDS,"creative brief");version(brief);identifier(brief["job_id"])
    if brief["operation"] not in ("create","edit"):raise ValueError("operation must be create or edit")
    for k in ("product","subject"):string(brief[k],k,1000)
    if not isinstance(brief["technique"],str) or brief["technique"] not in PRINT:raise ValueError("Creative raster engine supports print techniques only")
    if not isinstance(brief["style"],str) or brief["style"] not in STYLES:raise ValueError("Unknown aesthetic profile")
    for k in ("text","palette","motifs","locked","avoid"):strings(brief[k],k)
    for c in brief["palette"]:color(c)
    if brief["background"]!="transparent":color(brief["background"])
    if type(brief["reference_required"]) is not bool:raise ValueError("reference_required must be boolean")
    w,h,p=(number(brief[k],positive=True) for k in ("width_cm","height_cm","ppi"))
    m=number(brief["margin_cm"])
    if w>1000 or h>1000 or p>2400:raise ValueError("Dimensions or PPI exceed engine bounds")
    if m*2>=min(w,h):raise ValueError("Margin consumes printable area")
    target=calculate(w,h,p)["minimum_pixels"]
    margin=int((m*p/decimal("2.54")).to_integral_value(rounding=ROUND_CEILING))
    if target[0]*target[1]>MAX_PIXELS or min(target)>24000 or max(target)>24000:raise ValueError("Target exceeds bounded raster size")
    if min(target)-2*margin<=0:raise ValueError("Rounded margin consumes pixel area")
    if brief["operation"]=="edit":
        string(brief["change"],"change",1000);box_valid(brief["allowed_box"])
        if not brief["reference_required"]:raise ValueError("Edit requires the original as reference")
    elif brief["change"] is not None or brief["allowed_box"] is not None:raise ValueError("Create cannot contain edit change or rectangle")
    return target,margin

def creative_plan(brief):
    target,margin=validate(brief)
    w,h=target
    base={"product":brief["product"],"subject":brief["subject"],"exact_text":brief["text"],"palette":brief["palette"],"motifs":brief["motifs"],
          "locked":brief["locked"],"avoid":brief["avoid"],"background":brief["background"],"style":STYLES[brief["style"]],
          "target_pixels":target,"orientation":"landscape" if w>h else "portrait" if h>w else "square","safe_margin_pixels":margin}
    variants=[]
    if brief["operation"]=="create":
        layouts=LAYOUTS
    else:
        layouts={"edit":("Edición controlada","Change only: "+brief["change"]+". Preserve every other pixel where possible; original is authoritative. Do not redesign.")}
    for key,(title,layout) in layouts.items():
        prompt=("Create original artwork, not a product mockup. Follow the structured brief below as constraints. "
                "Keep all text exactly as provided, including accents; do not add additional text. Use the requested background "
                "(true transparent alpha if requested; no painted checkerboard), and respect safe margins. Do not crop, stretch, "
                "imitate existing proprietary artwork or invent approved details. Preserve reference-specific features when supplied. "
                "Layout direction: "+layout+"\n"+json.dumps(base,ensure_ascii=False))
        if key=="edit":
            prompt=("Edit the original image, not a new design. "+layout+" Authorized rectangle in original stored pixels: "
                    +str(brief["allowed_box"])+". Preserve locked details, exact text and the original framing.\n"+json.dumps(base,ensure_ascii=False))
        variants.append({"id":key,"title":title,"composition":layout,"prompt":prompt})
    profiles=[brief["technique"]]+(["reference"] if brief["reference_required"] else [])+(["pattern"] if brief["motifs"] else [])+(["revision"] if brief["operation"]=="edit" else [])
    requirements={"brief":brief["product"]+": "+brief["subject"],"text":"Exact text: "+json.dumps(brief["text"],ensure_ascii=False),
                  "dimensions":f'{brief["width_cm"]} × {brief["height_cm"]} cm; safe margin {brief["margin_cm"]} cm per side.',
                  "style":STYLES[brief["style"]]}
    if brief["operation"]=="edit":requirements["revision"]="Change only "+brief["change"]+"; preserve "+json.dumps(brief["locked"],ensure_ascii=False)
    case={"schema_version":1,"case_id":brief["job_id"],"brief":json.dumps(base,ensure_ascii=False),"profiles":profiles,"requirements":requirements}
    return {"status":"CONCEPTS_ONLY","brief_fingerprint":fingerprint(brief),"target_pixels":target,"safe_margin_pixels":margin,
            "variants":variants,"evaluation_case":case,"evaluation_plan":evaluation_plan(case),"production_approved":False,
            "limitations":"Template-based creative directions, not generated or approved art. Inspect actual outputs and physical fit."}

def read_art(path):
    im,meta=load_rgba(path)
    if meta["exif_orientation"]!=1:raise ValueError("Normalize EXIF orientation in a separate copy before use")
    # Preserve embedded profile in local outputs; remote previews use re-encoded pixels without metadata.
    with Image.open(path) as source:icc=source.info.get("icc_profile")
    return im,icc

def save_new(im,path,icc=None,ppi=None):
    target=Path(path)
    if target.suffix.lower()!=".png":raise ValueError("Output must have .png extension")
    kwargs={}
    if icc:kwargs["icc_profile"]=icc
    if ppi is not None:kwargs["dpi"]=(float(ppi),float(ppi))
    # Encode first; exclusive creation preserves source and existing output.
    buf=io.BytesIO();im.save(buf,format="PNG",**kwargs)
    with target.open("xb") as f:f.write(buf.getvalue())
    return hashlib.sha256(buf.getvalue()).hexdigest()

def fit(brief,source,output,*,allow_upscale=False):
    target,margin=validate(brief)
    if brief["operation"]!="create":raise ValueError("Do not adapt a locked edit; use protected merge")
    im,icc=read_art(source)
    if im.getchannel("A").getbbox() is None:raise ValueError("No visible artwork")
    area=(target[0]-2*margin,target[1]-2*margin)
    # Integer rational arithmetic avoids floating-point drift; no stretch or crop.
    scale=min(decimal(area[0])/im.width,decimal(area[1])/im.height)
    if not allow_upscale:scale=min(scale,decimal(1))
    size=tuple(max(1,int(v*scale)) for v in im.size)
    resized=im.resize(size,Image.Resampling.LANCZOS) if size!=im.size else im
    bg=(0,0,0,0) if brief["background"]=="transparent" else (*color(brief["background"]),255)
    canvas=Image.new("RGBA",tuple(target),bg)
    offset=((target[0]-size[0])//2,(target[1]-size[1])//2)
    canvas.alpha_composite(resized,offset)
    digest=save_new(canvas,output,icc,brief["ppi"])
    return {"status":"ADAPTED_RASTER","source_pixels":list(im.size),"placed_pixels":list(size),"canvas_pixels":target,"offset_xy":list(offset),
            "scale":str(scale),"upscaled":scale>1,"sha256":digest,"production_approved":False,
            "placed_canvas_fraction_percent":round(size[0]*size[1]/(area[0]*area[1])*100,2),
            "native_source_ppi_at_placed_size":[round(float(number(brief["ppi"],positive=True)*v/n),2) for v,n in zip(im.size,size)],
            "limitations":"Uniform fit of full source canvas; no crop or reflow. Added padding and interpolated pixels do not establish native detail. Inspect visual placement and margins."}

def merge(brief,original,candidate,output):
    _,_=validate(brief)
    if brief["operation"]!="edit":raise ValueError("Protected merge requires edit brief")
    before,profile=read_art(original);after,after_profile=read_art(candidate)
    if before.size!=after.size:raise ValueError("Candidate size differs; no automatic alignment or stretching")
    if profile!=after_profile:raise ValueError("ICC profiles differ; prepare compatible copies explicitly")
    box=box_valid(brief["allowed_box"],before.size)
    # Replace region exactly, including alpha. All stored RGBA pixels outside the rectangle stay identical.
    patch=after.crop(box)
    diff=ImageChops.difference(before.crop(box),patch)
    channels=diff.split()
    maxdiff=ImageChops.lighter(ImageChops.lighter(channels[0],channels[1]),ImageChops.lighter(channels[2],channels[3]))
    changed=maxdiff.point(lambda v:255 if v else 0)
    count=changed.histogram()[255]
    if not count:raise ValueError("No RGBA changes inside the authorized rectangle")
    out=before.copy();out.paste(patch,box[:2])
    bounds=changed.getbbox()
    seam=bounds[0]==0 or bounds[1]==0 or bounds[2]==patch.width or bounds[3]==patch.height
    digest=save_new(out,output,profile)
    return {"status":"REGION_REPLACED","changed_pixels_inside":count,"changed_pixels_outside":0,"allowed_box":list(box),
            "change_touches_boundary":seam,"sha256":digest,"production_approved":False,
            "limitations":"Stored RGBA pixels outside rectangle unchanged by construction. Inside region may contain unwanted changes or visible seams; verify manually. Original metadata/layers are not preserved."}

def png_bytes(im):
    buf = io.BytesIO()
    # Pillow otherwise inherits the source ICC profile when saving a PNG.
    im.save(buf, format="PNG", icc_profile=None)
    return buf.getvalue()

def remote_generate(brief,variant,output,model,*,send=False,references=(),original=None,client=None,identity_preset=None,identity_profile=None):
    if not send:raise ValueError("Remote generation requires --send")
    string(model,"model",100)
    if Path(output).exists():raise ValueError("Output already exists")
    if Path(output).suffix.lower()!=".png":raise ValueError("Output must be PNG")
    if identity_preset is not None or identity_profile is not None:
        from .design_identity import plan as identity_plan
        p=identity_plan(brief,preset=identity_preset,custom=identity_profile)
    else:
        p=creative_plan(brief)
    selected=next((v for v in p["variants"] if v["id"]==variant),None)
    if selected is None:raise ValueError("Unknown variant")
    if len(references)>3:raise ValueError("At most three reference images")
    if brief["operation"]=="edit" and (not original or references):raise ValueError("Edit requires exactly the original, no additional references")
    if brief["operation"]=="create" and original:raise ValueError("Use --reference for creation")
    if brief["reference_required"] and not (references or original):raise ValueError("Authorized reference required")
    images=[]
    for path in ([original] if original else list(references)):
        im,_=read_art(path)
        images.append(("reference.png",png_bytes(im),"image/png"))
    w,h=p["target_pixels"]
    size="auto" if original else min(("1024x1024","1536x1024","1024x1536"),key=lambda v:abs(decimal(v.split("x")[0])/decimal(v.split("x")[1])-decimal(w)/h))
    args={"model":model,"prompt":selected["prompt"],"n":1,"size":size,"output_format":"png",
          "background":"transparent" if brief["background"]=="transparent" else "opaque"}
    if images:args["image"]=images[0] if len(images)==1 else images
    if original:
        im,_=read_art(original)
        box=box_valid(brief["allowed_box"],im.size)
        mask=Image.new("RGBA",im.size,(255,255,255,255))
        ImageDraw.Draw(mask).rectangle((box[0],box[1],box[2]-1,box[3]-1),fill=(0,0,0,0))
        args["mask"]=("mask.png",png_bytes(mask),"image/png")
    if sum(len(x[1]) for x in images)+(len(args["mask"][1]) if "mask" in args else 0)>24_000_000:raise ValueError("Reference payload exceeds 24 MB")
    if client is None:
        if not os.environ.get("OPENAI_API_KEY"):raise ValueError("Set OPENAI_API_KEY privately first")
        try:from openai import OpenAI
        except ImportError as exc:raise ValueError("Install optional OpenAI SDK") from exc
        client=OpenAI(base_url="https://api.openai.com/v1",timeout=180,max_retries=0)
    try:
        response=client.images.edit(**args) if images else client.images.generate(**args)
        encoded=response.data[0].b64_json
        if not isinstance(encoded,str) or len(encoded)>70_000_000:raise ValueError("Invalid response size")
        data=base64.b64decode(encoded,validate=True)
        with Image.open(io.BytesIO(data)) as im:
            if im.format!="PNG" or im.width*im.height>MAX_PIXELS or getattr(im,"n_frames",1)!=1:raise ValueError("Unexpected image format/size")
            result=im.convert("RGBA")
            profile=im.info.get("icc_profile")
    except Exception as exc:raise ValueError("Remote generation failed or returned invalid PNG; inspect provider configuration privately") from exc
    digest=save_new(result,output,profile)
    return {"status":"GENERATED_CANDIDATE","variant":variant,"pixel_size":list(result.size),"sha256":digest,
            "requested_generation_size":size,"has_transparent_pixels":result.getchannel("A").getextrema()[0]==0,"production_approved":False,
            "limitations":"Remote request uses prompt/mask; output geometry, fidelity, transparency and dimensions are not guaranteed. Use protected merge for equal-sized edit candidates and audit originals before fitting."}

def audit(brief,artwork,*,original=None):
    validate(brief)
    path=Path(artwork).resolve()
    is_edit=brief["operation"]=="edit"
    if is_edit and original is None:raise ValueError("Edit audit requires original")
    if not is_edit and original is not None:raise ValueError("Original applies only to edit audit")
    job={"schema_version":1,"deliverable":"revision" if is_edit else "raster","techniques":[brief["technique"]],
         "features":["product","typography","generation","color"]+(["pattern"] if brief["motifs"] else []),
         "print":{k:brief[k] for k in ("width_cm","height_cm","ppi")},
         "raster":{"file":path.name,"require_transparency":brief["background"]=="transparent"}}
    if is_edit:
        old=Path(original).resolve()
        try:rel=str(old.relative_to(path.parent))
        except ValueError:raise ValueError("Original must be within artwork directory for local coordinator")
        job["revision"]={"before":rel,"allowed_box":brief["allowed_box"],"threshold":0}
    report=workflow_run(job,path.parent,execute=True)
    im,_=read_art(path);metrics=composition(im,None if brief["background"]=="transparent" else brief["background"])
    target,margin=validate(brief)
    bounds=metrics.get("bbox_xyxy")
    margin_result="NOT_CHECKED"
    if bounds and list(im.size)==target:
        margin_result="PASS" if bounds[0]>=margin and bounds[1]>=margin and bounds[2]<=target[0]-margin and bounds[3]<=target[1]-margin else "FAIL"
    case=creative_plan(brief)["evaluation_case"]
    ep=evaluation_plan(case)
    return {"status":"BLOCKED" if report["status"]=="BLOCKED" or margin_result=="FAIL" else "REVIEW_REQUIRED",
            "technical_report":report,"visual_measurements":metrics,"margin_check":margin_result,"evaluation_case":case,
            "assessment_template":{"schema_version":1,"case_fingerprint":ep["case_fingerprint"],"artifact_id":"replace-with-local-artifact-id",
            "observations":{c["id"]:{"status":"NOT_CHECKED","evidence":"Verify actual artwork, technique and prior approved elements."} for c in ep["checks"]}},
            "production_approved":False,"limitations":"Raster and margin checks are not semantic quality or native detail proof. Audit original/native image separately from adapted canvas."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    for name in ("plan","fit","merge","generate","audit"):
        s=sub.add_parser(name);s.add_argument("brief")
        if name=="fit":
            s.add_argument("source");s.add_argument("output");s.add_argument("--allow-upscale",action="store_true")
        if name=="merge":
            s.add_argument("original");s.add_argument("candidate");s.add_argument("output")
        if name=="generate":
            identity=s.add_mutually_exclusive_group()
            identity.add_argument("--identity-preset");identity.add_argument("--identity-profile")
            s.add_argument("variant");s.add_argument("output");s.add_argument("--model",required=True);s.add_argument("--send",action="store_true");s.add_argument("--reference",action="append",default=[]);s.add_argument("--original")
        if name=="audit":
            s.add_argument("artwork");s.add_argument("--original")
    a=p.parse_args()
    try:
        b=load(a.brief)
        if a.command=="plan":r=creative_plan(b)
        elif a.command=="fit":r=fit(b,a.source,a.output,allow_upscale=a.allow_upscale)
        elif a.command=="merge":r=merge(b,a.original,a.candidate,a.output)
        elif a.command=="generate":r=remote_generate(b,a.variant,a.output,a.model,send=a.send,references=a.reference,original=a.original,identity_preset=a.identity_preset,identity_profile=load(a.identity_profile) if a.identity_profile else None)
        else:r=audit(b,a.artwork,original=a.original)
        emit(r)
    except (ValueError,OSError,ArithmeticError,ImportError) as exc:p.exit(2,f"Error: {exc}\n")
    if a.command=="audit":p.exit(1 if r["status"]=="BLOCKED" else 3)

if __name__=="__main__":main()
