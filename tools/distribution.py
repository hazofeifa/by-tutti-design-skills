"""Unified local CLI, portable agent profile, deterministic skill bundles and safe exports."""
import argparse
import hashlib
import importlib
import importlib.util
import json
import shutil
import sys
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from ._version import __version__
from .common import emit, skills_path
from .design_evaluation import load, obj, version, string
from .skill_validator import validate_skills

COMMANDS = {
    "print": "print_calculator", "image": "image_inspector", "alpha": "alpha_checker",
    "compare": "design_compare", "svg": "svg_validator", "material": "material_optimizer",
    "cost": "cost_calculator", "validate": "skill_validator", "workflow": "design_workflow",
    "evaluate": "design_evaluation", "inspect": "visual_inspector", "review": "visual_review",
    "creative": "creative_engine", "orchestrate": "orchestrator", "memory": "design_memory", "critique": "advanced_critique", "route": "skill_router", "identity": "design_identity",
}
EXPECTED = {
    "bytutti-art-direction","bytutti-creative-design","bytutti-image-generation","bytutti-image-restoration",
    "bytutti-print-ready","bytutti-vector-laser","bytutti-vinyl","bytutti-mockups","bytutti-brand-catalog",
    "bytutti-quality-control","bytutti-design-memory","bytutti-design-trends","bytutti-typography",
    "bytutti-color-management","bytutti-product-design","bytutti-pattern-design","bytutti-packaging",
    "bytutti-production-costs",
}

def profile(root, override=None):
    data=load(override if override else root/"agent-profile.json")
    obj(data,("schema_version","name","language","preferred_style","default_ppi","entry_skill","final_skill","remote_policy","physical_approval"),"agent profile")
    version(data)
    string(data["name"],"name",100)
    if data["language"] not in ("es","en") or data["preferred_style"] not in ("delicate","clean-catalog","bold-graphic"):
        raise ValueError("Unknown language/style")
    if type(data["default_ppi"]) is not int or not 1<=data["default_ppi"]<=2400:raise ValueError("Invalid default PPI")
    if not isinstance(data["entry_skill"],str) or data["entry_skill"] not in EXPECTED or data["final_skill"]!="bytutti-quality-control":raise ValueError("Unknown entry skill or missing QA")
    if data["remote_policy"]!="explicit-consent-only" or data["physical_approval"]!="manual-only":raise ValueError("Remote and physical review policies cannot be disabled")
    return data

def resources(root=None):
    root=skills_path() if root is None else Path(root)
    files={}
    for id in sorted(EXPECTED):
        directory=root/id
        if directory.is_symlink():raise ValueError("Symlink skill directory rejected")
        candidates=[directory/"SKILL.md"]
        ref=directory/"references"
        if ref.exists():
            if ref.is_symlink() or not ref.is_dir():raise ValueError("Invalid reference folder")
            candidates+=sorted(ref.glob("*.md"))
        for p in candidates:
            if p.is_symlink() or not p.is_file():raise ValueError("Invalid skill resource")
            files["skills/"+p.relative_to(root).as_posix()]=p.read_bytes()
    for name in ("agent-profile.json","agent-instructions.md","LICENSE"):
        p=root/name
        if p.is_symlink() or not p.is_file():raise ValueError("Missing agent resource")
        files[name]=p.read_bytes()
    report=validate_skills(root)
    if not report["valid"] or {s["skill"] for s in report["skills"]}!=EXPECTED:raise ValueError("Skill set fails structural validation")
    profile(root)
    return files

def manifest(entries):
    return {"version":__version__,"skills":len(EXPECTED),"files":{name:hashlib.sha256(raw).hexdigest() for name,raw in sorted(entries.items())}}

def write_zip(path, entries):
    path=Path(path)
    if path.suffix.lower()!=".zip":raise ValueError("Bundle must have .zip extension")
    with ZipFile(path,"x",compression=ZIP_DEFLATED,compresslevel=9) as z:
        for name,raw in sorted(entries.items()):
            meta=ZipInfo(name,date_time=(2020,1,1,0,0,0))
            meta.compress_type=ZIP_DEFLATED
            meta.external_attr=0o100644<<16
            z.writestr(meta,raw)
    return hashlib.sha256(path.read_bytes()).hexdigest()

def bundle(output,individual_dir=None,root=None):
    files=resources(root)
    output=Path(output)
    if output.exists():raise ValueError("Bundle already exists")
    if individual_dir is not None:
        individual_dir=Path(individual_dir)
        if individual_dir.exists():raise ValueError("Individual directory already exists")
        if not individual_dir.parent.is_dir():raise ValueError("Individual directory parent is missing")
    m=manifest(files)
    entries={**files,"MANIFEST.json":(json.dumps(m,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode()}
    sha=write_zip(output,entries)
    individual={}
    if individual_dir is not None:
        individual_dir.mkdir()
        for id in sorted(EXPECTED):
            entries={k.removeprefix("skills/"):v for k,v in files.items() if k.startswith(f"skills/{id}/")}
            entries[id+"/LICENSE"]=files["LICENSE"]
            individual[id]=write_zip(individual_dir/(id+".zip"),entries)
    return {"status":"BUNDLED","version":__version__,"skills":len(EXPECTED),"sha256":sha,"individual_sha256":individual,"files":len(files)}

def export_skills(destination,root=None):
    files=resources(root)
    target=Path(destination)
    target.mkdir(exist_ok=False)
    for name,raw in files.items():
        path=target/name
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("xb") as f:f.write(raw)
    return {"status":"EXPORTED","version":__version__,"skills":len(EXPECTED),
            "note":"Exported a new directory; manually import skill folders into a compatible assistant. No agent registration."}

def doctor(root=None):
    try:
        files=resources(root)
        skills={"status":"PASS","count":len(EXPECTED),"resources":len(files)}
    except (ValueError,OSError):
        skills={"status":"FAIL","reason":"Skill resources invalid or missing"}
    return {"version":__version__,"python":sys.version.split()[0],"skills":skills,
            "pillow":"AVAILABLE" if importlib.util.find_spec("PIL") else "MISSING",
            "tesseract":"AVAILABLE" if shutil.which("tesseract") else "OPTIONAL_NOT_FOUND",
            "openai_sdk":"AVAILABLE" if importlib.util.find_spec("openai") else "OPTIONAL_NOT_FOUND",
            "note":"No remote calls or credential checks performed."}

def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in COMMANDS:
        module=importlib.import_module(f"{__package__}.{COMMANDS[argv[0]]}")
        old=sys.argv;sys.argv=[f"bytutti {argv[0]}",*argv[1:]]
        try:module.main()
        finally:sys.argv=old
        return
    p=argparse.ArgumentParser(description="By Tutti local design toolkit. Commands: "+", ".join(COMMANDS))
    p.add_argument("--version",action="version",version=__version__)
    sub=p.add_subparsers(dest="command")
    sub.add_parser("doctor")
    sub.add_parser("commands")
    a=sub.add_parser("agent");a.add_argument("--profile")
    b=sub.add_parser("bundle");b.add_argument("output");b.add_argument("--individual-dir")
    e=sub.add_parser("export-skills");e.add_argument("destination")
    args=p.parse_args(argv)
    try:
        if args.command=="doctor":
            result=doctor()
            emit(result)
            if result["skills"]["status"]!="PASS" or result["pillow"]!="AVAILABLE":p.exit(1)
        elif args.command=="commands":emit(COMMANDS)
        elif args.command=="agent":
            root=skills_path();files=resources(root)
            emit({"version":__version__,"profile":profile(root,args.profile),"instructions":files["agent-instructions.md"].decode("utf-8"),
                  "skills":sorted(EXPECTED),"note":"Portable suggested profile; import manually. No automatic installation or changes to current assistant."})
        elif args.command=="bundle":emit(bundle(args.output,args.individual_dir))
        elif args.command=="export-skills":emit(export_skills(args.destination))
        else:p.print_help()
    except (ValueError,OSError,ImportError) as exc:p.exit(2,f"Error: {exc}\n")

if __name__=="__main__":main()
