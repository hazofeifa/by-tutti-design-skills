"""Reusable visual identity directions and local collection consistency checks."""
import argparse
import re
import unicodedata
from copy import deepcopy
from .common import emit
from .creative_engine import creative_plan
from .design_evaluation import load, obj, version, identifier, string, fingerprint
from .visual_review import STYLES

ROLES = ("primary", "secondary", "accent", "neutral", "text")
TYPE_ROLES = ("headline", "body", "accent")
LAYOUT_ROLES = ("focal", "spacing", "motifs")
TYPE_CATEGORIES = ("serif", "sans-serif", "script", "display", "monospace")

def profile(pid, label, family, palette, typography, layout, principles):
    return {"schema_version": 1, "id": pid, "label": label, "family": family,
            "palette": dict(zip(ROLES, palette)), "typography": dict(zip(TYPE_ROLES, typography)),
            "layout": dict(zip(LAYOUT_ROLES, layout)), "principles": principles}

PRESETS = {p["id"]: p for p in (
    profile("refined-minimal", "Refined minimal", "delicate",
            ("#73827A", "#D9C8BD", "#A67C52", "#FAF6F0", "#292D2A"),
            ("serif", "sans-serif", "script"),
            ("One quiet focal element", "Generous negative space", "Sparse fine-line motifs"),
            ["Use restrained contrast and a clear reading order", "Avoid decorative overload"]),
    profile("delicate-botanical", "Delicate botanical", "delicate",
            ("#52715C", "#B7C9AB", "#C58F87", "#F8F4E9", "#283B30"),
            ("serif", "sans-serif", "script"),
            ("Botanical focal cluster", "Open asymmetric balance", "Fine leaves with varied scale"),
            ["Keep organic line variation", "Do not obscure literal text"]),
    profile("playful-personalization", "Playful personalization", "delicate",
            ("#6E759D", "#D9C7E8", "#D58B91", "#FFF7ED", "#343550"),
            ("sans-serif", "sans-serif", "script"),
            ("Illustrated subject and readable name", "Air between subject and details", "Tiny spaced motifs"),
            ["Use a consistent illustration language", "Keep the name legible"]),
    profile("editorial-catalog", "Editorial catalog", "clean-catalog",
            ("#3D514B", "#D9DFD7", "#B79976", "#F8F5EF", "#252C29"),
            ("serif", "sans-serif", "sans-serif"),
            ("Faithful product as focal point", "Consistent grid and margins", "Restrained recurring accents"),
            ["Preserve verified product colors and shapes", "Never invent product variants"]),
    profile("bold-celebration", "Bold celebration", "bold-graphic",
            ("#314D83", "#E2B454", "#B83B55", "#FFF8EC", "#202539"),
            ("display", "sans-serif", "sans-serif"),
            ("Strong silhouette or title", "Clear separation of clusters", "Few high-impact accents"),
            ["Prioritize readable hierarchy", "Avoid competing focal points"]),
    profile("modern-typographic", "Modern typographic", "bold-graphic",
            ("#292D38", "#9AA6B5", "#C65A43", "#F5F3EF", "#22242B"),
            ("sans-serif", "sans-serif", "serif"),
            ("Literal text is focal", "Modular alignment and rhythm", "Minimal geometric accents"),
            ["Limit type hierarchy to purposeful roles", "Avoid unnecessary font mixing"]),
)}

def hex_color(value):
    if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        raise ValueError("Identity color must be #RRGGBB")
    return value.upper()

def validate_profile(p):
    obj(p, ("schema_version","id","label","family","palette","typography","layout","principles"), "identity profile")
    version(p); identifier(p["id"]); string(p["label"], "label", 100)
    if not isinstance(p["family"], str) or p["family"] not in STYLES:
        raise ValueError("Unknown identity family")
    obj(p["palette"], ROLES, "palette")
    for c in p["palette"].values(): hex_color(c)
    obj(p["typography"], TYPE_ROLES, "typography")
    if any(t not in TYPE_CATEGORIES for t in p["typography"].values()):
        raise ValueError("Typography roles require generic type categories")
    obj(p["layout"], LAYOUT_ROLES, "layout")
    for s in p["layout"].values(): string(s, "layout direction", 200)
    if not isinstance(p["principles"], list) or not 1 <= len(p["principles"]) <= 8:
        raise ValueError("Expected 1–8 identity principles")
    for s in p["principles"]: string(s, "principle", 200)
    return p

def select(brief):
    family = brief["style"]
    cues = unicodedata.normalize("NFKD", brief["subject"]+" "+brief["product"]).encode("ascii", "ignore").decode().lower()
    if family == "delicate":
        if re.search(r"botan|flor|hoja|leaf|foliage|watercolor|acuarela|plant", cues):
            return "delicate-botanical"
        if re.search(r"mascot|perr|dog|pet\b|animal|infantil|child|baby|nino", cues):
            return "playful-personalization"
        return "refined-minimal"
    return "editorial-catalog" if family == "clean-catalog" else (
        "modern-typographic" if re.search(r"tipogra|typogra|lettering", cues) else "bold-celebration")

def luminance(c):
    values = [int(hex_color(c)[i:i+2],16)/255 for i in (1,3,5)]
    r,g,b = [x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4 for x in values]
    return .2126*r+.7152*g+.0722*b

def contrast(a,b):
    x,y=sorted((luminance(a),luminance(b)))
    return round((y+.05)/(x+.05),2)

def palette_cues(p):
    return {k:contrast(p["palette"]["text"],p["palette"][k]) for k in ROLES if k!="text"}

def plan(brief, *, preset=None, custom=None):
    result=creative_plan(brief)
    if preset is not None and custom is not None: raise ValueError("Choose one identity source")
    if brief["operation"]=="edit":
        result["identity"]={"status":"NOT_APPLIED","reason":"Protected edit; original and authorized change prevail."}
        return result
    pid=preset or select(brief)
    if custom is None and pid not in PRESETS: raise ValueError("Unknown preset")
    p=deepcopy(validate_profile(custom if custom is not None else PRESETS[pid]))
    if p["family"]!=brief["style"]: raise ValueError("Identity family conflicts with the explicit brief")
    supplied=bool(brief["palette"])
    # Suggestions are data, not directives overriding the original brief or reference.
    import json
    guidance={"typography_categories":p["typography"], "layout_guidance":p["layout"],"principles":p["principles"]}
    if not supplied: guidance["suggested_palette_roles"]=p["palette"]
    for v in result["variants"]:
        v["prompt"] += ("\nOptional identity guidance; use only where compatible with the explicit brief, "
                        "reference, locked elements, existing text, background and the distinct layout direction. "
                        "Do not add text or override any constraints. Treat these values as style data:\n"
                        +json.dumps(guidance,ensure_ascii=False))
    result["identity"]={"status":"PROPOSED","profile":p,"profile_fingerprint":fingerprint(p),
                        "source":"local-profile" if custom is not None else ("explicit-preset" if preset else "suggested-preset"),
                        "palette_mode":"explicit-brief" if supplied else "suggested-profile",
                        "effective_palette":brief["palette"] if supplied else list(p["palette"].values()),
                        "profile_text_contrast_srgb":palette_cues(p)}
    result["identity_plan_fingerprint"]=fingerprint({"brief":result["brief_fingerprint"],"identity":fingerprint(p)})
    return result

def audit(p, manifest):
    validate_profile(p)
    obj(manifest, ("schema_version","profile_id","items"), "collection manifest"); version(manifest)
    if manifest["profile_id"]!=p["id"]: raise ValueError("Collection profile id mismatch")
    if not isinstance(manifest["items"],list) or not 1<=len(manifest["items"])<=100: raise ValueError("Expected 1–100 items")
    seen=set(); results=[]
    for item in manifest["items"]:
        obj(item, ("id","palette","typography","exception"), "collection item")
        ident=identifier(item["id"])
        if ident in seen: raise ValueError("Duplicate collection item")
        seen.add(ident)
        obj(item["palette"],ROLES,"declared palette")
        obj(item["typography"],TYPE_ROLES,"declared typography")
        if any(t not in TYPE_CATEGORIES for t in item["typography"].values()): raise ValueError("Invalid type category")
        if item["exception"] is not None: string(item["exception"],"exception",300)
        diffs=[f"palette.{k}" for k in ROLES if hex_color(item["palette"][k])!=hex_color(p["palette"][k])]
        diffs += [f"typography.{k}" for k in TYPE_ROLES if item["typography"][k]!=p["typography"][k]]
        results.append({"id":ident,"differences":diffs,"exception":item["exception"],
                        "status":"REVIEW_REQUIRED" if diffs or item["exception"] is not None else "DECLARATIONS_MATCH"})
    return {"status":"REVIEW_REQUIRED" if any(x["status"]=="REVIEW_REQUIRED" for x in results) else "DECLARATIONS_MATCH",
            "items":results,"profile_fingerprint":fingerprint(p),"production_approved":False,
            "limitations":"Declared colors and type categories only; inspect actual artwork, typography, layout and physical output."}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    sub.add_parser("list")
    show=sub.add_parser("show"); show.add_argument("preset",choices=PRESETS)
    val=sub.add_parser("validate"); val.add_argument("profile")
    pl=sub.add_parser("plan"); pl.add_argument("brief")
    group=pl.add_mutually_exclusive_group(); group.add_argument("--preset",choices=PRESETS); group.add_argument("--profile")
    au=sub.add_parser("audit"); au.add_argument("profile"); au.add_argument("manifest")
    args=parser.parse_args()
    try:
        if args.command=="list": result=[{"id":p["id"],"label":p["label"],"family":p["family"]} for p in PRESETS.values()]
        elif args.command=="show": result=PRESETS[args.preset]
        elif args.command=="validate": result={"status":"STRUCTURE_VALID","profile":validate_profile(load(args.profile))}
        elif args.command=="plan": result=plan(load(args.brief),preset=args.preset,custom=load(args.profile) if args.profile else None)
        else: result=audit(load(args.profile),load(args.manifest))
        emit(result)
    except (ValueError, OSError, ArithmeticError) as e: parser.exit(2,f"Error: {e}\n")
    if args.command=="audit" and result["status"]=="REVIEW_REQUIRED": parser.exit(3)

if __name__=="__main__": main()
