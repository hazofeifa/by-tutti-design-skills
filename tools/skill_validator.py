"""Validate this repository's SKILL.md structure and local reference links."""
import argparse
from pathlib import Path
import re
from .common import cli

EXPECTED = {
    "bytutti-art-direction","bytutti-creative-design","bytutti-image-generation","bytutti-image-restoration",
    "bytutti-print-ready","bytutti-vector-laser","bytutti-vinyl","bytutti-mockups","bytutti-brand-catalog",
    "bytutti-quality-control","bytutti-design-memory","bytutti-design-trends","bytutti-typography",
    "bytutti-color-management","bytutti-product-design","bytutti-pattern-design","bytutti-packaging",
    "bytutti-production-costs",
}

NAME=re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
LINK=re.compile(r"\]\(([^)]+)\)")
META=re.compile(r'^---\nname: ([a-z0-9-]+)\ndescription: (?:"([^"\n]+)"|([^\n]+))\n---\n',re.M)


def validate_skills(root):
    base=Path(root).resolve()
    if not base.is_dir():
        raise ValueError("Skills directory does not exist")
    paths=sorted(base.glob("*/SKILL.md"))
    report=[]
    for p in paths:
        content=p.read_text(encoding="utf-8")
        errors=[]
        meta=META.match(content)
        if not meta:
            errors.append("Missing or unsupported simple name/description frontmatter")
        else:
            name=meta[1]
            desc=meta[2] or meta[3]
            if name!=p.parent.name or not NAME.fullmatch(name) or len(name)>64:
                errors.append("Invalid name or directory mismatch")
            if not desc.strip():
                errors.append("Empty description")
        for section in ("## Entradas","## Flujo","## Aceptación"):
            if not re.search(r"^"+re.escape(section)+r"$",content,re.M):
                errors.append("Missing "+section)
        for m in LINK.finditer(content):
            target=m[1].split("#",1)[0]
            if not target or re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:",target):
                continue
            dest=(p.parent/target).resolve()
            if not dest.is_relative_to(p.parent.resolve()) or not dest.is_file():
                errors.append("Broken/out-of-skill link: "+target)
        report.append({"skill":p.parent.name,"errors":errors,"valid":not errors})
    missing=[p.name for p in base.iterdir() if p.is_dir() and p.name.startswith("bytutti-") and not (p/"SKILL.md").is_file()]
    present={x["skill"] for x in report}
    missing_expected=sorted(EXPECTED-present)
    unexpected=sorted(present-EXPECTED)
    return {"skills":report,"missing_skill_files":sorted(missing),"count":len(report),
            "expected_count":len(EXPECTED),"missing_expected_skills":missing_expected,"unexpected_skills":unexpected,
            "valid":not missing and not missing_expected and not unexpected and all(x["valid"] for x in report),
            "limitations":"Checks the project's simple frontmatter convention and required sections, not arbitrary YAML or behavior."}


def main():
    from .common import emit
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",default=None)
    a=p.parse_args()
    try:
        from .common import skills_path
        result=validate_skills(a.root if a.root is not None else skills_path())
        emit(result)
    except (OSError,ValueError) as e:
        p.exit(2,f"Error: {e}\n")
    if not result["valid"]:
        p.exit(1)


if __name__=="__main__":
    main()
