"""Run fictional routing acceptance cases against this or another checkout."""
import argparse
import json
import sys
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--checkout",type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument("--cases",type=Path,default=Path(__file__).resolve().parents[1]/"tests/fixtures/routing_cases.json")
    a=p.parse_args()
    sys.path.insert(0,str(a.checkout.resolve()))
    from tools.skill_router import route
    rows=json.loads(a.cases.read_text(encoding="utf-8"))
    failures=[]
    for case in rows:
        try:
            r=route(case["request"],previous=case.get("previous"),attachment=case.get("attachment",False),memory_authorized=case.get("memory_authorized",False))
        except (ValueError,TypeError,KeyError) as exc:
            failures.append({"id":case["id"],"errors":["routing error: "+str(exc)]})
            continue
        names={s["name"].removeprefix("bytutti-") for s in r["skills"]}
        errors=[]
        if r["status"]!=case.get("status","ROUTED"):errors.append("status="+r["status"])
        if "deliverable" in case and (r["job"] or {}).get("deliverable")!=case["deliverable"]:errors.append("deliverable="+str((r["job"] or {}).get("deliverable")))
        if "techniques" in case and set((r["job"] or {}).get("techniques",[]))!=set(case["techniques"]):errors.append("techniques="+str((r["job"] or {}).get("techniques")))
        if set(case.get("required",[]))-names:errors.append("missing="+str(sorted(set(case["required"])-names)))
        if set(case.get("forbidden",[]))&names:errors.append("extra="+str(sorted(set(case["forbidden"])&names)))
        if "question" in case and not any(case["question"].lower() in q.lower() for q in r.get("questions",[])):errors.append("missing question")
        if r.get("production_approved") is not False:errors.append("production flag")
        if errors:failures.append({"id":case["id"],"errors":errors})
    print(json.dumps({"cases":len(rows),"passed":len(rows)-len(failures),"failed":len(failures),"failures":failures},indent=2,ensure_ascii=False))
    return bool(failures)

if __name__=="__main__":sys.exit(main())
