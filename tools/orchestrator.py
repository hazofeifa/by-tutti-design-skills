"""Replayable local skill orchestration. Receipts are reported evidence, not autonomous AI execution."""
import argparse
import json
import hashlib
from decimal import Decimal
from pathlib import Path

from .common import emit, read_text_limited, parse_json
from .design_evaluation import fingerprint, identifier, obj, string, unique, version
from .design_workflow import plan as workflow_plan, run as workflow_run

# Each role owns exactly one named handoff. Dependencies are filtered to active roles.
# Ordering establishes a DAG; roles absent from a job do not block it.
CONTRACTS = {
    "art-direction": ("design_brief", ()),
    "design-memory": ("approved_preferences", ("art-direction",)),
    "design-trends": ("research_notes", ("art-direction",)),
    "creative-design": ("composition_spec", ("art-direction", "design-memory", "design-trends")),
    "product-design": ("product_fit", ("art-direction",)),
    "packaging": ("packaging_spec", ("product-design", "creative-design")),
    "typography": ("text_spec", ("creative-design", "product-design")),
    "pattern-design": ("pattern_spec", ("creative-design", "product-design")),
    "color-management": ("color_spec", ("creative-design", "product-design")),
    "brand-catalog": ("brand_spec", ("creative-design", "product-design", "color-management", "typography")),
    "image-restoration": ("restored_assets", ("art-direction",)),
    "image-generation": ("artwork_spec", ("creative-design", "product-design", "typography", "pattern-design",
                                            "color-management", "brand-catalog", "image-restoration")),
    "image-restoration-final": ("final_restored_assets", ("image-generation",)),
    "print-ready": ("print_spec", ("product-design", "typography", "color-management", "image-restoration",
                                  "image-generation", "image-restoration-final", "pattern-design", "brand-catalog")),
    "vector-laser": ("vector_spec", ("creative-design", "product-design", "typography", "packaging", "image-generation", "image-restoration-final")),
    "vinyl": ("vinyl_spec", ("creative-design", "product-design", "typography", "vector-laser", "print-ready", "image-generation")),
    "production-costs": ("cost_spec", ("product-design", "packaging", "vinyl", "vector-laser", "print-ready")),
    "mockups": ("presentation_spec", ("creative-design", "product-design", "packaging", "image-generation",
                                      "image-restoration", "print-ready", "vector-laser", "vinyl", "brand-catalog")),
    "quality-control": ("review_record", ()),
}
TECHNICAL = "technical-preflight"
FINAL = "quality-control"
MAX_EVENTS = 120
MAX_REVISIONS = 3

def load(path, limit=2_000_000):
    def invalid(value):
        raise ValueError(f"Non-finite JSON value: {value}")
    return parse_json(read_text_limited(path, limit), object_pairs_hook=unique, parse_constant=invalid)

def text_list(value, label, max_items=40):
    if not isinstance(value, list) or len(value) > max_items:
        raise ValueError(f"{label} must be a list of at most {max_items} strings")
    for item in value:
        string(item, label, 500)
    if len(set(value)) != len(value):
        raise ValueError(f"{label} contains duplicates")
    return value

def build_plan(brief):
    obj(brief, ("schema_version", "case_id", "job", "context"), "orchestration brief")
    version(brief)
    identifier(brief["case_id"])
    context = brief["context"]
    obj(context, ("objective", "style", "exact_text", "locked_elements", "allowed_changes", "constraints"), "context")
    string(context["objective"], "objective", 2000)
    string(context["style"], "style", 1000)
    for field in ("exact_text", "locked_elements", "allowed_changes", "constraints"):
        text_list(context[field], field)
    if set(context["locked_elements"]) & set(context["allowed_changes"]):
        raise ValueError("An explicitly locked element cannot also be an allowed change")
    selected_plan = workflow_plan(brief["job"])
    typography = brief['job'].get('typography')
    if typography and context['exact_text'] and typography['text'] not in context['exact_text']:
        raise ValueError('Typography text must match an exact_text entry in the immutable context')
    chosen = {s["name"].removeprefix("bytutti-"): s["reasons"] for s in selected_plan["skills"]}
    if {"image-generation","image-restoration"} <= chosen.keys() and brief["job"].get("raster",{}).get("require_transparency"):
        chosen["image-restoration-final"]=["post-generation alpha and edge cleanup; reuse image-restoration skill"]
    # Dependencies always include direction of art (the shared context owner).
    nodes = {}
    for role, (output, deps) in CONTRACTS.items():
        if role not in chosen or role == FINAL:
            continue
        needs = [d for d in deps if d in chosen]
        if role != "art-direction" and "art-direction" not in needs:
            needs.insert(0, "art-direction")
        nodes[role] = {"role": role, "skill": "bytutti-image-restoration" if role=="image-restoration-final" else f"bytutti-{role}", "output": output,
                       "requires": needs, "reasons": chosen[role]}
    if any(x != "skill_structure" for x in selected_plan["planned_checks"]):
        nodes[TECHNICAL] = {"role": TECHNICAL, "skill": None, "output": "technical_evidence",
                            "requires": list(nodes), "reasons": selected_plan["planned_checks"]}
    nodes[FINAL] = {"role": FINAL, "skill": "bytutti-quality-control", "output": CONTRACTS[FINAL][0],
                    "requires": list(nodes), "reasons": chosen[FINAL]}
    # Validate topological order even if a later developer changes the contracts.
    done = set()
    for role, node in nodes.items():
        if not set(node["requires"]) <= done:
            raise ValueError(f"Non-topological dependency for {role}")
        done.add(role)
    plan = {"protocol_version": 1, "case_id": brief["case_id"],
            "context_fingerprint": fingerprint(context), "nodes": list(nodes.values()),
            "planned_checks": selected_plan["planned_checks"], "max_revisions": MAX_REVISIONS}
    plan["plan_fingerprint"] = fingerprint({"brief": brief, "plan": plan})
    return plan

def start(brief):
    plan = build_plan(brief)
    return {"schema_version": 1, "brief": brief, "plan_fingerprint": plan["plan_fingerprint"], "events": []}

def _digest(state, node, active, revisions):
    return fingerprint({"plan": state["plan_fingerprint"], "role": node["role"],
                        "upstream": {d: active[d]["event_fingerprint"] for d in node["requires"]},
                        # Changes to a role's revision instructions invalidate its old packets.
                        "requests": [x for x in revisions if node["role"] in x["invalidated"]]})

def _descendants(nodes, target):
    affected = {target}
    for role, node in nodes.items():
        if affected.intersection(node["requires"]):
            affected.add(role)
    return [role for role in nodes if role in affected]

def _ready(nodes, active, stopped):
    if stopped:
        return []
    return [k for k,v in nodes.items() if k not in active and set(v["requires"]) <= active.keys()]

def review_criteria(brief):
    criteria=["brief","constraints"]
    if brief["job"]["deliverable"] not in {"quote","tutorial","material-estimate"}:
        criteria.append("visual_quality")
    if brief["context"]["exact_text"]:
        criteria.append("exact_text")
    if brief["context"]["locked_elements"]:
        criteria.append("locked_elements")
    if brief["job"]["deliverable"]=="revision" or "revision" in brief["job"]:
        criteria.append("edit_scope")
    return criteria

def _packet(state, nodes, active, revisions, role):
    node = nodes[role]
    return {"schema_version": 1, "case_id": state["brief"]["case_id"],
            "plan_fingerprint": state["plan_fingerprint"],
            "input_fingerprint": _digest(state, node, active, revisions),
            "role": role, "skill": node["skill"], "expected_output": node["output"],
            "context": state["brief"]["context"], "job": state["brief"]["job"],
            "upstream": {d: {"output": nodes[d]["output"], "result": active[d]["result"],
                            "event_fingerprint": active[d]["event_fingerprint"]} for d in node["requires"]},
            "correction_requests": [x for x in revisions if role in x["invalidated"]],
            "required_review_criteria":review_criteria(state["brief"]) if role==FINAL else [],
            "note": "Context is read-only. Use the skill independently; report actual evidence; no automatic artwork modification."}

def _apply(state, nodes, active, revisions, stopped, event):
    obj(event, ("schema_version","role","input_fingerprint","kind","result","evidence","target","scope"), "event")
    version(event)
    role = event["role"]
    if not isinstance(role,str) or role not in _ready(nodes,active,stopped):
        raise ValueError("Role not ready, already complete, or workflow stopped")
    if event["input_fingerprint"] != _digest(state,nodes[role],active,revisions):
        raise ValueError("Stale or foreign handoff fingerprint")
    kind = event["kind"]
    if kind not in ("complete","revise","blocked","technical"):
        raise ValueError("Unknown event kind")
    evidence = text_list(event["evidence"], "evidence", 16)
    if not evidence:
        raise ValueError("Actual evidence or explicit limitation required")
    if kind == "technical":
        if role != TECHNICAL:
            raise ValueError("Technical evidence belongs only to technical-preflight")
        obj(event["result"], ("status","checks","report","artifacts"), "technical result")
        status = event["result"]["status"]
        checks = event["result"]["checks"]
        expected = state["brief"]["job"]
        planned = workflow_plan(expected)["planned_checks"]
        if not isinstance(checks,list) or len(checks)!=len(planned):
            raise ValueError("Technical check set differs from plan")
        for c,name in zip(checks,planned):
            obj(c, ("id","status","message"), "technical check")
            if c["id"]!=name or c["status"] not in ("PASS","FAIL","REVIEW","NOT_CHECKED","ERROR"):
                raise ValueError("Invalid technical check")
            string(c["message"], "technical message", 2000)
        report = event["result"]["report"]
        if not isinstance(report,dict) or report.get("status")!=status or report.get("production_approved") is not False:
            raise ValueError("Invalid full technical report")
        if not isinstance(report.get("checks"),list) or [{k:c[k] for k in ("id","status","message")} for c in report["checks"]]!=checks:
            raise ValueError("Technical summary differs from full report")
        artifacts=event["result"]["artifacts"]
        if not isinstance(artifacts,dict) or set(artifacts)!=set(artifact_paths(state["brief"]["job"])):
            raise ValueError("Technical artifact set differs from brief")
        for digest in artifacts.values():
            if digest is not None and (not isinstance(digest,str) or len(digest)!=64 or any(c not in "0123456789abcdef" for c in digest)):
                raise ValueError("Invalid artifact fingerprint")
        if status=="DIGITAL_CHECKS_PASSED" and None in artifacts.values():
            raise ValueError("Passing technical report lacks artifact fingerprint")
        if evidence!=["Local design_workflow executed; report sha256: "+fingerprint(report)]:
            raise ValueError("Technical report fingerprint mismatch")
        if status not in ("DIGITAL_CHECKS_PASSED","REVIEW_REQUIRED","BLOCKED"):
            raise ValueError("Invalid technical status")
        expected_status = ("BLOCKED" if any(c["status"] in ("FAIL","ERROR") for c in checks)
                           else "REVIEW_REQUIRED" if any(c["status"]!="PASS" for c in checks) else "DIGITAL_CHECKS_PASSED")
        # Existing coordinator can require review even if all elementary checks pass.
        if status != expected_status and not (status=="REVIEW_REQUIRED" and expected_status=="DIGITAL_CHECKS_PASSED"):
            raise ValueError("Inconsistent technical status")
        if event["target"] is not None or event["scope"] is not None:
            raise ValueError("Technical event cannot change scope")
        if status=="DIGITAL_CHECKS_PASSED":
            active[role] = {"result":event["result"],"event_fingerprint":fingerprint(event)}
        return stopped
    if role == TECHNICAL and kind != "revise" and kind != "blocked":
        raise ValueError("Run the dedicated check command; technical receipt cannot be submitted as completion")
    if kind == "complete":
        obj(event["result"], (nodes[role]["output"],), "handoff result")
        if role==FINAL:
            record=event["result"][nodes[role]["output"]]
            obj(record,review_criteria(state["brief"]),"final review record")
            for criterion,row in record.items():
                obj(row,("status","evidence"),criterion)
                if row["status"]!="PASS":
                    raise ValueError("Final review cannot complete with unverified or failed criteria; revise or block")
                string(row["evidence"],criterion,1000)
        else:
            string(event["result"][nodes[role]["output"]], nodes[role]["output"], 4000)
        if event["target"] is not None or event["scope"] is not None:
            raise ValueError("Completion cannot change scope")
        active[role]={"result":event["result"],"event_fingerprint":fingerprint(event)}
    elif kind == "blocked":
        string(event["result"], "block reason", 2000)
        if event["target"] is not None or event["scope"] is not None:
            raise ValueError("Blocked event cannot change scope")
        stopped=event["result"]
    else:
        string(event["result"], "correction issue", 2000)
        target=event["target"]
        # Reviewers can request only upstream work that actually feeds them, not unrelated roles.
        if not isinstance(target,str) or target not in active or target==TECHNICAL or role not in _descendants(nodes,target):
            raise ValueError("Correction target must be a completed upstream skill")
        if len(revisions) >= MAX_REVISIONS:
            raise ValueError("Correction limit reached; stop and request manual review")
        scope=event["scope"]
        allowed=state["brief"]["context"]["allowed_changes"]
        if not isinstance(scope,str) or scope not in allowed:
            raise ValueError("Correction must refer to an explicit allowed_changes entry")
        affected=_descendants(nodes,target)
        revisions.append({"reviewer":role,"target":target,"issue":event["result"],"scope":scope,
                          "invalidated":affected,"event_fingerprint":fingerprint(event)})
        for k in affected:
            active.pop(k,None)
    return stopped

def replay(state):
    obj(state, ("schema_version","brief","plan_fingerprint","events"), "state")
    version(state)
    plan=build_plan(state["brief"])
    if state["plan_fingerprint"]!=plan["plan_fingerprint"]:
        raise ValueError("Plan or immutable brief changed; start a new case")
    events=state["events"]
    if not isinstance(events,list) or len(events)>MAX_EVENTS:
        raise ValueError("Invalid event journal length")
    nodes={n["role"]:n for n in plan["nodes"]}
    active={};revisions=[];stopped=None
    for event in events:
        stopped=_apply(state,nodes,active,revisions,stopped,event)
    return plan,nodes,active,revisions,stopped

def status(state):
    plan,nodes,active,revisions,stopped=replay(state)
    ready=_ready(nodes,active,stopped)
    pending=[r for r in nodes if r not in active and r not in ready]
    return {"case_id":plan["case_id"],"plan_fingerprint":plan["plan_fingerprint"],
            "status":"BLOCKED" if stopped else "REPORTED_REVIEW_COMPLETE" if FINAL in active else "IN_PROGRESS",
            "ready":ready,"completed":list(active),"waiting":pending,"nodes":plan["nodes"],"context_fingerprint":plan["context_fingerprint"],
            "last_technical_status":next((x["result"]["status"] for x in reversed(state["events"]) if x["kind"]=="technical"),None),
            "revision_count":len(revisions),
            "revision_limit":MAX_REVISIONS,"correction_requests":revisions,"block_reason":stopped,
            "events":len(state["events"]),"production_approved":False,
            "note":"Completed means a receipt was supplied. Human visual and physical verification remain necessary."}

def handoff(state, role):
    plan,nodes,active,revisions,stopped=replay(state)
    if role not in _ready(nodes,active,stopped):
        raise ValueError("Requested role is not ready")
    return _packet(state,nodes,active,revisions,role)

def artifact_paths(job):
    paths = {f"{section}.{key}": job[section][key] for section,key in
            (("raster","file"),("revision","before"),("svg","file"),("typography","font")) if section in job}
    for index, operation in enumerate(job.get('operations', [])):
        for key in ('input', 'output'):
            if key in operation:
                paths[f'operations.{index}.{key}'] = operation[key]
        if operation.get('options', {}).get('protect_mask'):
            paths[f'operations.{index}.protect_mask'] = operation['options']['protect_mask']
        if operation['engine'] == 'color':
            for key in ('destination', 'source_profile'):
                value = operation.get('options', {}).get(key)
                if value and value not in {'sRGB', 'LAB'}:
                    paths[f'operations.{index}.{key}'] = value
    return paths

def artifact_manifest(job,base):
    base=Path(base).resolve()
    result={}
    for key,path in artifact_paths(job).items():
        file=Path(path)
        if file.is_absolute():
            result[key]=None
            continue
        target=(base/file).resolve()
        if not target.is_relative_to(base) or not target.is_file():
            result[key]=None
            continue
        digest=hashlib.sha256()
        with target.open("rb") as stream:
            for chunk in iter(lambda:stream.read(1024*1024),b""):
                digest.update(chunk)
        result[key]=digest.hexdigest()
    return result

def verify_artifacts(state,base):
    _,_,active,_,_=replay(state)
    if TECHNICAL not in active:
        return None
    actual=artifact_manifest(state["brief"]["job"],base)
    expected=active[TECHNICAL]["result"]["artifacts"]
    return actual==expected

def submit(state,event, internal=False, base=None):
    if not isinstance(event,dict):
        raise ValueError("Event must be an object")
    if event.get("kind")=="technical" and not internal:
        raise ValueError("Use check to generate actual technical evidence; do not submit it manually")
    if event.get("role")==FINAL and event.get("kind")=="complete":
        _,_,active,_,_=replay(state)
        if TECHNICAL in active and active[TECHNICAL]["result"]["artifacts"]:
            if base is None or verify_artifacts(state,base) is not True:
                raise ValueError("Technical artifacts changed or base missing; request a scoped correction and re-check")
    candidate={**state,"events":[*state["events"],event]}
    replay(candidate)
    if len(json.dumps(candidate,ensure_ascii=False,indent=2).encode("utf-8"))>2_000_000:
        raise ValueError("State exceeds local journal size limit; archive and start a new case")
    return candidate

def check(state,base):
    packet=handoff(state,TECHNICAL)
    artifacts=artifact_manifest(state["brief"]["job"],base)
    report=workflow_run(state["brief"]["job"],Path(base),execute=True)
    if artifact_manifest(state["brief"]["job"],base)!=artifacts:
        raise ValueError("Artifacts changed during technical verification; run again")
    def encode(value):
        if isinstance(value,Decimal):
            return str(value)
        raise TypeError("Unexpected evidence type")
    report=json.loads(json.dumps(report,default=encode,allow_nan=False))
    checks=[{k:c[k] for k in ("id","status","message")} for c in report["checks"]]
    event={"schema_version":1,"role":TECHNICAL,"input_fingerprint":packet["input_fingerprint"],
           "kind":"technical","result":{"status":report["status"],"checks":checks,"report":report,"artifacts":artifacts},
           "evidence":["Local design_workflow executed; report sha256: "+fingerprint(report)],
           "target":None,"scope":None}
    return submit(state,event,internal=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    s=p.add_subparsers(dest="command",required=True)
    q=s.add_parser("plan");q.add_argument("brief")
    q=s.add_parser("status");q.add_argument("state");q.add_argument("--verify-files",action="store_true")
    q=s.add_parser("handoff");q.add_argument("state");q.add_argument("role")
    q=s.add_parser("submit");q.add_argument("state");q.add_argument("event")
    q=s.add_parser("check");q.add_argument("state")
    a=p.parse_args()
    try:
        if a.command=="plan":result=start(load(a.brief))
        else:
            state=load(a.state)
            if a.command=="status":
                result=status(state)
                if a.verify_files:
                    result["artifact_fingerprints_match"]=verify_artifacts(state,Path(a.state).resolve().parent)
                    if result["artifact_fingerprints_match"] is False:
                        result["status"]="STALE_ARTIFACTS"
            elif a.command=="handoff":result=handoff(state,a.role)
            elif a.command=="submit":result=submit(state,load(a.event),base=Path(a.state).resolve().parent)
            else:result=check(state,Path(a.state).resolve().parent)
        emit(result)
    except (ValueError, OSError, ArithmeticError, ImportError, TypeError, KeyError) as exc:
        p.exit(2,f"Error: {exc}\n")

if __name__=="__main__": main()
