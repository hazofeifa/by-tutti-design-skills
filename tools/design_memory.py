"""Local, explicitly approved design memory. No automated publication or training."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3

from .common import emit
from .design_evaluation import identifier, obj, string, version
from .orchestrator import handoff, load

DEFAULT_DB = Path.home()/".by-tutti"/"memory.sqlite3"
SCOPES = {"global":0,"brand":1,"order":2}
SCHEMA = """
CREATE TABLE decisions (
 id TEXT PRIMARY KEY, scope TEXT NOT NULL, scope_id TEXT NOT NULL,
 product TEXT, technique TEXT, rule_key TEXT NOT NULL, value TEXT NOT NULL,
 evidence TEXT NOT NULL, supersedes TEXT REFERENCES decisions(id), created_at TEXT NOT NULL
);
CREATE TABLE events (
 sequence INTEGER PRIMARY KEY AUTOINCREMENT, decision_id TEXT NOT NULL REFERENCES decisions(id),
 action TEXT NOT NULL CHECK(action IN ('proposed','confirmed','retired')),
 evidence TEXT NOT NULL, at TEXT NOT NULL
);
CREATE INDEX events_by_decision ON events(decision_id,sequence);
PRAGMA user_version=1;
"""
FIELDS=("id","scope","scope_id","product","technique","key","value","evidence","supersedes")
QUERY_FIELDS=("schema_version","brand_id","order_id","product","technique","current")
MAX_DECISIONS=10000

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def private_path(path):
    p=Path(path).expanduser()
    if p.is_symlink():
        raise ValueError("Memory database must not be a symlink")
    p=p.resolve()
    # Do not put real memory under source checkouts, even when Git is unavailable.
    if any((a/".git").exists() or ((a/"pyproject.toml").is_file() and (a/"skills").is_dir())
           for a in (p.parent,*p.parents)):
        raise ValueError("Use a private directory outside source repositories")
    if p.exists() and not p.is_file():
        raise ValueError("Memory path must be a regular file")
    return p

def init(path):
    p=private_path(path)
    p.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    os.close(fd)
    db=sqlite3.connect(p)
    try:
        db.executescript(SCHEMA)
        db.commit()
    finally:
        db.close()
    return {"status":"INITIALIZED","schema_version":1,"path":str(p),"note":"Local database; no remote sync or encryption."}

@contextmanager
def connection(path,write=False):
    p=private_path(path)
    if not p.exists():
        raise ValueError("Memory does not exist. Run memory init first.")
    db=sqlite3.connect(p,timeout=5)
    db.row_factory=sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys=ON")
        if db.execute("PRAGMA user_version").fetchone()[0]!=1:
            raise ValueError("Unsupported memory schema; no migration performed")
        if write:
            db.execute("BEGIN IMMEDIATE")
        else:
            db.execute("PRAGMA query_only=ON")
        yield db
        if write:
            db.commit()
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()

def optional_id(value):
    return None if value is None else identifier(value)

def validate_decision(data):
    obj(data,FIELDS,"decision")
    identifier(data["id"])
    if data["scope"] not in SCOPES:
        raise ValueError("Unknown decision scope")
    identifier(data["scope_id"])
    if data["scope"]=="global" and data["scope_id"]!="global":
        raise ValueError("Global scope_id must be global")
    for k in ("product","technique","supersedes"):
        optional_id(data[k])
    identifier(data["key"])
    string(data["value"],"decision value",1000)
    string(data["evidence"],"source evidence",1000)
    return data

def _row(db,decision_id):
    r=db.execute("""
      SELECT d.*, (SELECT action FROM events e WHERE e.decision_id=d.id ORDER BY sequence DESC LIMIT 1) status
      FROM decisions d WHERE d.id=?""",(identifier(decision_id),)).fetchone()
    if r is None:
        raise ValueError("Unknown decision")
    return dict(r)

def selector(row):
    return (row["scope"],row["scope_id"],row["product"],row["technique"],row["rule_key"])

def record_event(db,decision_id,action,evidence):
    db.execute("INSERT INTO events(decision_id,action,evidence,at) VALUES(?,?,?,?)",
               (decision_id,action,string(evidence,"evidence",1000),now()))

def _propose(db,data):
    validate_decision(data)
    if db.execute("SELECT count(*) FROM decisions").fetchone()[0]>=MAX_DECISIONS:
        raise ValueError("Memory limit reached; archive privately before creating a new database")
    if db.execute("SELECT 1 FROM decisions WHERE id=?",(data["id"],)).fetchone():
        raise ValueError("Duplicate decision ID")
    if data["supersedes"] is not None:
        prior=_row(db,data["supersedes"])
        if prior["status"]!="confirmed" or selector(prior)!=(data["scope"],data["scope_id"],data["product"],data["technique"],data["key"]):
            raise ValueError("Superseded decision must be active and have identical scope, conditions and key")
    db.execute("INSERT INTO decisions VALUES(?,?,?,?,?,?,?,?,?,?)",
               (data["id"],data["scope"],data["scope_id"],data["product"],data["technique"],
                data["key"],data["value"],data["evidence"],data["supersedes"],now()))
    record_event(db,data["id"],"proposed",data["evidence"])
    return {"id":data["id"],"status":"PROPOSED","note":"Not eligible for recall until explicitly approved."}

def propose(path,data):
    with connection(path,True) as db:
        return _propose(db,data)

def approve(path,decision_id,evidence):
    string(evidence,"explicit approval evidence",1000)
    with connection(path,True) as db:
        row=_row(db,decision_id)
        if row["status"]!="proposed":
            raise ValueError("Only a proposed decision may be approved")
        from .design_learning import validate_staged_approval
        validate_staged_approval(db,decision_id)
        if row["supersedes"] is not None:
            prior=_row(db,row["supersedes"])
            if prior["status"]!="confirmed" or selector(prior)!=selector(row):
                raise ValueError("Prior decision changed; propose again against current memory")
            record_event(db,prior["id"],"retired","Superseded by "+decision_id+"; "+evidence[:850])
        record_event(db,decision_id,"confirmed",evidence)
    return {"id":decision_id,"status":"CONFIRMED","superseded":row["supersedes"],
            "note":"Recorded user-reported approval; does not authenticate its truth."}

def retire(path,decision_id,evidence):
    string(evidence,"retirement evidence",1000)
    with connection(path,True) as db:
        row=_row(db,decision_id)
        if row["status"]=="retired":
            raise ValueError("Decision already retired")
        record_event(db,decision_id,"retired",evidence)
    return {"id":decision_id,"status":"RETIRED","note":"Retained in history, excluded from recall."}

def history(path,decision_id):
    with connection(path) as db:
        row=_row(db,decision_id)
        events=[dict(r) for r in db.execute("SELECT sequence,action,evidence,at FROM events WHERE decision_id=? ORDER BY sequence",(decision_id,))]
    return {"decision":row,"events":events,"note":"Private working record; do not publish."}

def summary(path):
    with connection(path) as db:
        rows=[dict(r) for r in db.execute("""
          SELECT d.id,d.scope,d.scope_id,d.rule_key,d.product,d.technique,
            (SELECT action FROM events e WHERE e.decision_id=d.id ORDER BY sequence DESC LIMIT 1) status
          FROM decisions d ORDER BY d.created_at,d.id""")]
    return {"counts":{s:sum(r["status"]==s for r in rows) for s in ("proposed","confirmed","retired")},"decisions":rows}

def validate_query(q):
    obj(q,QUERY_FIELDS,"memory query")
    version(q)
    for f in ("brand_id","order_id","product","technique"):
        optional_id(q[f])
    if not isinstance(q["current"],dict) or len(q["current"])>100:
        raise ValueError("current must map up to 100 explicit brief keys to values")
    for k,v in q["current"].items():
        identifier(k)
        string(v,"current brief value",1000)
    return q

def recall(path,q):
    validate_query(q)
    with connection(path) as db:
        rows=[dict(r) for r in db.execute("""
          SELECT d.*, (SELECT action FROM events e WHERE e.decision_id=d.id ORDER BY sequence DESC LIMIT 1) status,
            (SELECT evidence FROM events e WHERE e.decision_id=d.id AND e.action='confirmed' ORDER BY sequence DESC LIMIT 1) approval
          FROM decisions d
          WHERE (d.scope='global' AND d.scope_id='global')
             OR (d.scope='brand' AND d.scope_id=?)
             OR (d.scope='order' AND d.scope_id=?) ORDER BY d.id""",(q["brand_id"],q["order_id"]))]
    groups={}
    for r in rows:
        if r["status"]!="confirmed" or any(r[k] is not None and r[k]!=q[k] for k in ("product","technique")):
            continue
        key=r["rule_key"]
        rank=(SCOPES[r["scope"]],sum(r[k] is not None for k in ("product","technique")))
        groups.setdefault(key,[]).append((rank,r))
    selected={};conflicts={};overrides={};shadowed={}
    for k,candidates in sorted(groups.items()):
        if k in q["current"]:
            overrides[k]={"current":q["current"][k],"ignored_ids":[r["id"] for _,r in candidates]}
            continue
        rank=max(x[0] for x in candidates)
        top=[r for n,r in candidates if n==rank]
        others=[r["id"] for n,r in candidates if n!=rank]
        if others:
            shadowed[k]=others
        if len({r["value"] for r in top})>1:
            conflicts[k]=[{"id":r["id"],"value":r["value"],"scope":r["scope"],"approval":r["approval"]} for r in top]
        else:
            selected[k]={"value":top[0]["value"],"scope":top[0]["scope"],"ids":[r["id"] for r in top],
                         "evidence":[{"id":r["id"],"source":r["evidence"],"approval":r["approval"]} for r in top]}
    return {"status":"CONFLICTS_REQUIRE_REVIEW" if conflicts else "RECALLED_ADVISORY",
            "suggestions":selected,"conflicts":conflicts,"current_overrides":overrides,"shadowed_ids":shadowed,
            "note":"Advisory only. Current brief and locked elements prevail. Confirm semantic compatibility before use. No automatic edits or cross-chat sync."}

def memory_packet(path,state,q):
    validate_query(q)
    packet=handoff(state,"design-memory")
    if q["order_id"] not in (None,packet["case_id"]):
        raise ValueError("Order scope does not match orchestration case")
    if q["technique"] is not None and q["technique"] not in packet["job"].get("techniques",[]):
        raise ValueError("Technique not present in case")
    result=recall(path,{**q,"order_id":packet["case_id"]})
    return {"handoff":packet,"memory":result,
            "note":"Review memory against immutable context. Submit approved_preferences receipt only with verified observations. No automatic context changes."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",default=str(DEFAULT_DB),help="Private SQLite file outside repository")
    s=p.add_subparsers(dest="command",required=True)
    s.add_parser("init")
    s.add_parser("list")
    sub=s.add_parser("propose");sub.add_argument("decision")
    for cmd in ("approve","retire"):
        sub=s.add_parser(cmd);sub.add_argument("id");sub.add_argument("--evidence",required=True)
    sub=s.add_parser("history");sub.add_argument("id")
    sub=s.add_parser("recall");sub.add_argument("query")
    sub=s.add_parser("packet");sub.add_argument("state");sub.add_argument("query")
    from . import design_learning
    design_learning.add_commands(s)
    a=p.parse_args()
    try:
        if a.command=="init":result=init(a.db)
        elif a.command=="list":result=summary(a.db)
        elif a.command=="propose":result=propose(a.db,load(a.decision))
        elif a.command=="approve":result=approve(a.db,a.id,a.evidence)
        elif a.command=="retire":result=retire(a.db,a.id,a.evidence)
        elif a.command=="history":result=history(a.db,a.id)
        elif a.command=="recall":result=recall(a.db,load(a.query))
        elif a.command=="packet":result=memory_packet(a.db,load(a.state),load(a.query))
        else:result=design_learning.dispatch(a)
        emit(result)
    except (ValueError,OSError,sqlite3.Error,TypeError,KeyError) as exc:
        p.exit(2,f"Error: {exc}\n")

if __name__=="__main__":main()
