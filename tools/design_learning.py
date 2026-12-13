"""Private evidence-led learning extension to design_memory. Never promotes automatically."""
import json
import sqlite3
from .design_evaluation import fingerprint, identifier, obj, string, version
from .design_memory import connection, now, _propose, _row, optional_id
from .orchestrator import load

FIELDS=("schema_version","id","case_id","brand_id","product","technique","key","value","kind","reuse","evidence")
KINDS={"correction","approval","preference","rejection"}
REUSE={"order-only","potential","explicit"}
MAX_FEEDBACK=20000

def enable(path):
    """Add an isolated extension without modifying v1 decisions or their event history."""
    with connection(path,True) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS learning_meta (version INTEGER NOT NULL CHECK(version=1))""")
        versions=db.execute("SELECT version FROM learning_meta").fetchall()
        if not versions:db.execute("INSERT INTO learning_meta VALUES(1)")
        elif len(versions)!=1 or versions[0][0]!=1:raise ValueError("Unsupported learning extension")
        db.execute("""CREATE TABLE IF NOT EXISTS learning_feedback (
            sequence INTEGER PRIMARY KEY AUTOINCREMENT, id TEXT UNIQUE NOT NULL,
            case_id TEXT NOT NULL, brand_id TEXT NOT NULL, product TEXT, technique TEXT,
            rule_key TEXT NOT NULL, value TEXT NOT NULL, kind TEXT NOT NULL, reuse TEXT NOT NULL,
            evidence TEXT NOT NULL, created_at TEXT NOT NULL)""")
        db.execute("CREATE INDEX IF NOT EXISTS learning_by_brand ON learning_feedback(brand_id,sequence)")
        db.execute("""CREATE TABLE IF NOT EXISTS learning_stages (
            candidate_id TEXT PRIMARY KEY, decision_id TEXT UNIQUE NOT NULL REFERENCES decisions(id),
            evidence_ids TEXT NOT NULL, created_at TEXT NOT NULL)""")
    return {"status":"LEARNING_ENABLED","extension_version":1,"note":"Existing decisions preserved; no feedback inferred or approved."}

def require_enabled(db):
    try:
        versions=db.execute("SELECT version FROM learning_meta").fetchall()
    except sqlite3.OperationalError as exc:
        raise ValueError("Learning not enabled. Run memory learning-init first.") from exc
    if len(versions)!=1 or versions[0][0]!=1:raise ValueError("Unsupported learning extension")

def validate_feedback(data):
    obj(data,FIELDS,"feedback")
    version(data)
    for k in ("id","case_id","brand_id","key"):identifier(data[k])
    for k in ("product","technique"):optional_id(data[k])
    string(data["value"],"observed value",1000)
    string(data["evidence"],"observed evidence",1000)
    if data["kind"] not in KINDS or data["reuse"] not in REUSE:raise ValueError("Unknown feedback kind or reuse class")
    if data["reuse"]=="explicit" and data["kind"]!="preference":
        raise ValueError("Explicit reuse requires a reported durable preference, not an approval of one design")
    if data["kind"]=="preference" and data["reuse"]!="explicit":
        raise ValueError("Use approval or correction for provisional evidence")
    if data["kind"]=="rejection" and data["reuse"]!="potential":
        raise ValueError("Rejection of reuse must be potential; use order-only correction for a local change")
    return data

def capture(path,data):
    validate_feedback(data)
    with connection(path,True) as db:
        require_enabled(db)
        if db.execute("SELECT count(*) FROM learning_feedback").fetchone()[0]>=MAX_FEEDBACK:
            raise ValueError("Feedback limit reached; review privately before archiving")
        if db.execute("SELECT 1 FROM learning_feedback WHERE id=?",(data["id"],)).fetchone():
            raise ValueError("Duplicate feedback ID")
        db.execute("""INSERT INTO learning_feedback(id,case_id,brand_id,product,technique,rule_key,value,kind,reuse,evidence,created_at)
                  VALUES(?,?,?,?,?,?,?,?,?,?,?)""",tuple(data[k] for k in ("id","case_id","brand_id","product","technique","key","value","kind","reuse","evidence"))+(now(),))
    return {"id":data["id"],"status":"RECORDED_OBSERVATION","reuse":data["reuse"],"note":"Not a confirmed memory rule. No automatic promotion."}

def _observations(db,brand_id):
    require_enabled(db)
    identifier(brand_id)
    return [dict(r) for r in db.execute("SELECT * FROM learning_feedback WHERE brand_id=? ORDER BY sequence",(brand_id,))]

def _identity(r):
    return (r["product"],r["technique"],r["rule_key"])

def _candidates(db,brand_id):
    # Latest reusable evidence per case/selector, NOT a count of individual edits.
    rows=_observations(db,brand_id)
    latest={}
    for r in rows:
        if r["reuse"]!="order-only":latest[(r["case_id"],*_identity(r))]=r
    groups={}
    for r in latest.values():groups.setdefault(_identity(r),[]).append(r)
    result=[]
    for (product,technique,key),group in sorted(groups.items(),key=lambda x:repr(x[0])):
        positives=[r for r in group if r["kind"]!="rejection"]
        negatives=[r for r in group if r["kind"]=="rejection"]
        values=sorted({r["value"] for r in positives})
        for value in values:
            support=sorted((r for r in positives if r["value"]==value),key=lambda r:r["id"])
            competing=[r["id"] for r in positives if r["value"]!=value]+[r["id"] for r in negatives if r["value"]==value]
            explicit=any(r["reuse"]=="explicit" for r in support)
            sufficient=explicit or (len(support)>=2 and product is not None and technique is not None)
            active=[dict(r) for r in db.execute("""SELECT d.* FROM decisions d
              WHERE scope='brand' AND scope_id=? AND product IS ? AND technique IS ? AND rule_key=?
              AND (SELECT action FROM events e WHERE e.decision_id=d.id ORDER BY sequence DESC LIMIT 1)='confirmed'""",
               (brand_id,product,technique,key))]
            # More than one active prior rule requires manual cleanup; don't silently replace.
            matches=[r for r in active if r["value"]==value]
            replaces=[r["id"] for r in active if r["value"]!=value]
            candidate={"brand_id":brand_id,"product":product,"technique":technique,"key":key,"value":value,
                       "support_ids":[r["id"] for r in support],"distinct_cases":len(support),"explicit_preference":explicit,
                       "conflicting_feedback_ids":sorted(competing),"active_ids":sorted(r["id"] for r in active),
                       "replacement_ids":sorted(replaces)}
            cid=fingerprint(candidate)
            staged=db.execute("SELECT decision_id FROM learning_stages WHERE candidate_id=?",(cid,)).fetchone()
            if staged:status="STAGED"
            elif competing or len(active)>1:status="CONFLICT_REVIEW"
            elif not sufficient:status="INSUFFICIENT_EVIDENCE"
            elif matches:status="ALREADY_CONFIRMED"
            elif replaces:status="REPLACEMENT_REVIEW"
            else:status="READY_FOR_REVIEW"
            result.append({**candidate,"candidate_id":cid,"status":status,"decision_id":staged[0] if staged else None})
    return result

def candidates(path,brand_id):
    with connection(path) as db:
        rows=_observations(db,brand_id)
        items=_candidates(db,brand_id)
    return {"brand_id":brand_id,"observations":len(rows),"order_only":sum(r["reuse"]=="order-only" for r in rows),"candidates":items,
            "note":"Only candidate recommendations; no model training, auto-approval, or global generalization."}

def stage(path,brand_id,candidate_id,decision_id,supersedes=None):
    identifier(decision_id)
    optional_id(supersedes)
    if not isinstance(candidate_id,str) or len(candidate_id)!=64 or any(c not in "0123456789abcdef" for c in candidate_id):
        raise ValueError("Invalid candidate fingerprint")
    with connection(path,True) as db:
        found=next((c for c in _candidates(db,brand_id) if c["candidate_id"]==candidate_id),None)
        if found is None:raise ValueError("Stale or unknown candidate; review current candidates")
        if found["status"]=="READY_FOR_REVIEW":
            if supersedes is not None:raise ValueError("This candidate is not a replacement")
        elif found["status"]=="REPLACEMENT_REVIEW":
            if found["replacement_ids"]!=[supersedes]:raise ValueError("Explicitly identify the existing rule to replace")
        else:raise ValueError("Candidate is not eligible for proposal: "+found["status"])
        evidence="Learning candidate "+candidate_id+"; "+str(found["distinct_cases"])+" distinct case(s); review private feedback IDs in learning history."
        result=_propose(db,{"id":decision_id,"scope":"brand","scope_id":brand_id,"product":found["product"],
                            "technique":found["technique"],"key":found["key"],"value":found["value"],
                            "evidence":evidence,"supersedes":supersedes})
        db.execute("INSERT INTO learning_stages VALUES(?,?,?,?)",(candidate_id,decision_id,json.dumps(found["support_ids"]),now()))
    return {**result,"candidate_id":candidate_id,"note":"Proposed only. Explicit user approval is still required before recall."}

def validate_staged_approval(db,decision_id):
    """Refuse a stale proposal if newer observations or confirmed rules changed its fingerprint."""
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='learning_stages'").fetchone():
        return
    row=db.execute("SELECT candidate_id FROM learning_stages WHERE decision_id=?",(decision_id,)).fetchone()
    if row is None:return
    decision=_row(db,decision_id)
    current=next((c for c in _candidates(db,decision["scope_id"]) if c["candidate_id"]==row[0]),None)
    if current is None or current["decision_id"]!=decision_id or current["status"]!="STAGED":
        raise ValueError("Learning proposal is stale; review feedback and stage a current candidate")

def feedback_history(path,brand_id):
    with connection(path) as db:
        rows=_observations(db,brand_id)
    return {"brand_id":brand_id,"feedback":rows,"note":"Private local feedback; do not publish."}

def provenance(path,decision_id):
    identifier(decision_id)
    with connection(path) as db:
        require_enabled(db)
        row=db.execute("SELECT * FROM learning_stages WHERE decision_id=?",(decision_id,)).fetchone()
        if row is None:raise ValueError("Decision is not a staged learning proposal")
        decision=_row(db,decision_id)
        ids=json.loads(row["evidence_ids"])
        observations=[dict(db.execute("SELECT * FROM learning_feedback WHERE id=?",(i,)).fetchone()) for i in ids]
    return {"decision":decision,"candidate_id":row["candidate_id"],"feedback":observations,"note":"Private traceability; not authenticated user approval."}

def add_commands(subs):
    subs.add_parser("learning-init")
    p=subs.add_parser("feedback");p.add_argument("observation")
    p=subs.add_parser("learning-review");p.add_argument("brand_id")
    p=subs.add_parser("learning-history");p.add_argument("brand_id")
    p=subs.add_parser("learning-stage");p.add_argument("brand_id");p.add_argument("candidate_id");p.add_argument("decision_id");p.add_argument("--supersedes")
    p=subs.add_parser("learning-provenance");p.add_argument("decision_id")

def dispatch(args):
    if args.command=="learning-init":return enable(args.db)
    if args.command=="feedback":return capture(args.db,load(args.observation))
    if args.command=="learning-review":return candidates(args.db,args.brand_id)
    if args.command=="learning-history":return feedback_history(args.db,args.brand_id)
    if args.command=="learning-stage":return stage(args.db,args.brand_id,args.candidate_id,args.decision_id,args.supersedes)
    if args.command=="learning-provenance":return provenance(args.db,args.decision_id)
    raise ValueError("Unknown learning command")
