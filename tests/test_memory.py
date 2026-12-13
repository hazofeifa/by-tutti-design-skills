import copy
from contextlib import closing
import tempfile
import unittest
from pathlib import Path
import sqlite3
from tools.design_memory import (init, propose, approve, retire, recall, summary, history,
                                 memory_packet, private_path)
from tools.orchestrator import start, handoff, submit
from tools.design_evaluation import load

ROOT=Path(__file__).resolve().parents[1]

def rule(id="r1",scope="brand",scope_id="example-brand",product=None,technique=None,
         key="stroke-weight",value="fine",supersedes=None):
    return dict(id=id,scope=scope,scope_id=scope_id,product=product,technique=technique,
                key=key,value=value,evidence="Fictional evidence for regression testing",supersedes=supersedes)

def query(**kwargs):
    return {"schema_version":1,"brand_id":"example-brand","order_id":"order-1",
            "product":"pouch","technique":"dtf-textile","current":{},**kwargs}

class MemoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        self.db=self.base/"private.sqlite3"
        init(self.db)

    def confirm(self,**kwargs):
        data=rule(**kwargs)
        propose(self.db,data)
        approve(self.db,data["id"],"Fictional user approval in test")
        return data

    def test_init_refuses_overwrite(self):
        with self.assertRaises(FileExistsError):init(self.db)
        self.assertEqual(summary(self.db)["counts"],{"proposed":0,"confirmed":0,"retired":0})
        with self.assertRaises(ValueError):summary(self.base/"missing.sqlite3")

    def test_recall_approved_only(self):
        propose(self.db,rule())
        self.assertEqual(recall(self.db,query())["suggestions"],{})
        approve(self.db,"r1","Explicit test approval")
        got=recall(self.db,query())
        self.assertEqual(got["suggestions"]["stroke-weight"]["value"],"fine")
        self.assertEqual(got["suggestions"]["stroke-weight"]["evidence"][0]["approval"],"Explicit test approval")
        self.assertEqual([x["action"] for x in history(self.db,"r1")["events"]],["proposed","confirmed"])

    def test_retire_keeps_history(self):
        self.confirm()
        retire(self.db,"r1","Test retirement")
        self.assertFalse(recall(self.db,query())["suggestions"])
        self.assertEqual(history(self.db,"r1")["decision"]["status"],"retired")
        with self.assertRaises(ValueError):approve(self.db,"r1","No")

    def test_scope_priority(self):
        self.confirm(id="g",scope="global",scope_id="global",value="global")
        self.confirm(id="b",value="brand")
        self.confirm(id="o",scope="order",scope_id="order-1",value="order")
        self.assertEqual(recall(self.db,query())["suggestions"]["stroke-weight"]["value"],"order")
        self.assertEqual(recall(self.db,query(order_id="other"))["suggestions"]["stroke-weight"]["value"],"brand")
        self.assertEqual(recall(self.db,query(order_id=None,brand_id=None))["suggestions"]["stroke-weight"]["value"],"global")

    def test_no_cross_client_or_brand(self):
        self.confirm(id="b",scope_id="private-other-brand")
        self.confirm(id="o",scope="order",scope_id="private-other-order")
        self.assertFalse(recall(self.db,query())["suggestions"])

    def test_specificity(self):
        self.confirm(id="general")
        self.confirm(id="narrow",product="pouch",technique="dtf-textile",value="extra-fine")
        self.assertEqual(recall(self.db,query())["suggestions"]["stroke-weight"]["value"],"extra-fine")
        self.assertEqual(recall(self.db,query(product="mug"))["suggestions"]["stroke-weight"]["value"],"fine")
        self.assertEqual(recall(self.db,query(technique=None))["suggestions"]["stroke-weight"]["value"],"fine")

    def test_current_brief_wins(self):
        self.confirm()
        result=recall(self.db,query(current={"stroke-weight":"bold"}))
        self.assertFalse(result["suggestions"])
        self.assertEqual(result["current_overrides"]["stroke-weight"]["current"],"bold")

    def test_equal_rank_conflict_not_silent(self):
        self.confirm(id="a",value="fine",product="pouch")
        self.confirm(id="b",value="bold",technique="dtf-textile")
        r=recall(self.db,query())
        self.assertEqual(r["status"],"CONFLICTS_REQUIRE_REVIEW")
        self.assertFalse(r["suggestions"])
        self.assertEqual({x["id"] for x in r["conflicts"]["stroke-weight"]},{"a","b"})

    def test_matching_duplicates_coalesce(self):
        self.confirm(id="a")
        self.confirm(id="b")
        r=recall(self.db,query())
        self.assertEqual(r["suggestions"]["stroke-weight"]["ids"],["a","b"])
        self.assertFalse(r["conflicts"])

    def test_supersede_waits_for_approval(self):
        self.confirm(id="old")
        propose(self.db,rule(id="new",value="medium",supersedes="old"))
        self.assertEqual(recall(self.db,query())["suggestions"]["stroke-weight"]["value"],"fine")
        approve(self.db,"new","Test explicit update")
        self.assertEqual(recall(self.db,query())["suggestions"]["stroke-weight"]["value"],"medium")
        self.assertEqual(history(self.db,"old")["decision"]["status"],"retired")

    def test_supersede_no_cross_scope_or_condition(self):
        self.confirm(id="old")
        for changed in ({"scope":"order","scope_id":"order-1"},{"product":"pouch"},{"key":"another"}):
            with self.assertRaises(ValueError):propose(self.db,rule(id="new",supersedes="old",**changed))

    def test_stale_supersede_approval_atomic(self):
        self.confirm(id="old")
        propose(self.db,rule(id="new-1",supersedes="old",value="medium"))
        propose(self.db,rule(id="new-2",supersedes="old",value="bold"))
        approve(self.db,"new-1","First approval")
        with self.assertRaises(ValueError):approve(self.db,"new-2","Stale approval")
        self.assertEqual(history(self.db,"new-2")["decision"]["status"],"proposed")
        self.assertEqual(recall(self.db,query())["suggestions"]["stroke-weight"]["value"],"medium")

    def test_validation(self):
        for changed in ({"scope":"global","scope_id":"not-global"},{"id":"invalid id"},{"value":""},{"evidence":""}):
            with self.assertRaises(ValueError):propose(self.db,{**rule(),**changed})
        propose(self.db,rule())
        with self.assertRaises(ValueError):propose(self.db,rule())
        with self.assertRaises(ValueError):approve(self.db,"r1","")
        with self.assertRaises(ValueError):recall(self.db,query(current={"x":False}))

    def test_repo_guard(self):
        repo=self.base/"repo";repo.mkdir();(repo/".git").mkdir()
        with self.assertRaises(ValueError):private_path(repo/"memory.sqlite3")
        with self.assertRaises(ValueError):private_path(ROOT/"data.sqlite3")

    def test_persistence(self):
        self.confirm()
        # Fresh read opens a separate connection; no in-memory state is needed.
        self.assertEqual(summary(self.db)["counts"]["confirmed"],1)
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0],"ok")

    def test_orchestration_packet(self):
        self.confirm(id="order",scope="order",scope_id="demo-pouch")
        brief=load(ROOT/"examples/orchestration/pouch.json")
        brief["job"]["features"].append("memory")
        state=start(brief)
        p=handoff(state,"art-direction")
        event={"schema_version":1,"role":"art-direction","input_fingerprint":p["input_fingerprint"],
               "kind":"complete","result":{"design_brief":"Fictional test"},"evidence":["Fixture"],"target":None,"scope":None}
        state=submit(state,event)
        before=copy.deepcopy(state)
        packet=memory_packet(self.db,state,query(order_id=None))
        self.assertEqual(packet["handoff"]["role"],"design-memory")
        self.assertEqual(packet["memory"]["suggestions"]["stroke-weight"]["scope"],"order")
        self.assertEqual(state,before)
        with self.assertRaises(ValueError):memory_packet(self.db,state,query(order_id="another"))
        with self.assertRaises(ValueError):memory_packet(self.db,state,query(order_id=None,technique="laser-cut"))

if __name__=="__main__":unittest.main()
