"""Synthetic feedback and safe promotion invariants; no actual customer data."""
import tempfile
import unittest
from pathlib import Path
from tools.design_memory import init, propose, approve, retire, recall, summary, history
from tools.design_learning import enable, capture, candidates, stage, provenance, feedback_history

def obs(id="f1",case_id="case-1",brand_id="demo-brand",product="pouch",technique="dtf-textile",key="stroke-weight",value="fine",kind="correction",reuse="potential"):
    return dict(schema_version=1,id=id,case_id=case_id,brand_id=brand_id,product=product,technique=technique,key=key,value=value,kind=kind,reuse=reuse,evidence="Fictional observation for test")
def query(**kw):
    return dict(schema_version=1,brand_id="demo-brand",order_id="new",product="pouch",technique="dtf-textile",current={},**kw)

class LearningTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.db=Path(t.name)/"memory.sqlite3";init(self.db)
    def add(self,**kw):return capture(self.db,obs(**kw))
    def row(self):return candidates(self.db,"demo-brand")["candidates"][0]
    def stage(self,id="learned",**kw):return stage(self.db,"demo-brand",self.row()["candidate_id"],id,**kw)
    def ready(self):
        enable(self.db);self.add();self.add(id="f2",case_id="case-2",kind="approval")
    def test_explicit_enable_preserves_legacy_db(self):
        propose(self.db,dict(id="old",scope="brand",scope_id="demo-brand",product=None,technique=None,key="style",value="delicate",evidence="fictional",supersedes=None));approve(self.db,"old","fictional")
        before=history(self.db,"old")
        with self.assertRaises(ValueError):self.add()
        enable(self.db);enable(self.db)
        self.assertEqual(history(self.db,"old"),before)
        self.assertEqual(summary(self.db)["counts"]["confirmed"],1)
    def test_order_only_never_generalized(self):
        enable(self.db);self.add(reuse="order-only");self.add(id="f2",case_id="case-2",reuse="order-only")
        self.assertEqual(candidates(self.db,"demo-brand")["candidates"],[])
        self.assertEqual(candidates(self.db,"demo-brand")["order_only"],2)
    def test_distinct_cases_not_repetitions(self):
        enable(self.db);self.add();self.add(id="f2")
        self.assertEqual(self.row()["distinct_cases"],1)
        self.assertEqual(self.row()["status"],"INSUFFICIENT_EVIDENCE")
        with self.assertRaises(ValueError):self.stage()
    def test_stage_before_explicit_approval(self):
        self.ready();self.assertEqual(self.row()["status"],"READY_FOR_REVIEW")
        r=self.stage();self.assertEqual(r["status"],"PROPOSED")
        self.assertFalse(recall(self.db,query())["suggestions"])
        self.assertEqual(len(provenance(self.db,"learned")["feedback"]),2)
        with self.assertRaises(ValueError):self.stage(id="another")
        approve(self.db,"learned","Fictional explicit approval")
        self.assertEqual(recall(self.db,query())["suggestions"]["stroke-weight"]["value"],"fine")
    def test_scope_isolation(self):
        enable(self.db);self.add();self.add(id="f2",case_id="case-2",brand_id="other")
        self.assertEqual(self.row()["status"],"INSUFFICIENT_EVIDENCE")
        self.add(id="f3",case_id="case-3",technique="sublimation")
        self.assertTrue(all(r["status"]=="INSUFFICIENT_EVIDENCE" for r in candidates(self.db,"demo-brand")["candidates"]))
    def test_unknown_technique_not_generalized(self):
        enable(self.db);self.add(technique=None);self.add(id="f2",case_id="case-2",technique=None)
        self.assertEqual(self.row()["status"],"INSUFFICIENT_EVIDENCE")
    def test_explicit_permanent_preference(self):
        enable(self.db);self.add(kind="preference",reuse="explicit",product=None,technique=None)
        self.assertEqual(self.row()["status"],"READY_FOR_REVIEW")
        self.stage();approve(self.db,"learned","fictional lasting approval")
        self.assertEqual(recall(self.db,query())["suggestions"]["stroke-weight"]["value"],"fine")
    def test_conflicting_values_and_rejection(self):
        self.ready();self.add(id="f3",case_id="case-3",value="bold")
        self.assertTrue(all(r["status"]=="CONFLICT_REVIEW" for r in candidates(self.db,"demo-brand")["candidates"]))
        self.add(id="f4",case_id="case-3",value="fine",kind="rejection")
        self.assertEqual(self.row()["status"],"CONFLICT_REVIEW")
    def test_stale_candidate_id(self):
        self.ready();cid=self.row()["candidate_id"];self.add(id="f3",case_id="case-3")
        with self.assertRaises(ValueError):stage(self.db,"demo-brand",cid,"learned")
        self.assertEqual(summary(self.db)["counts"]["proposed"],0)
    def test_stale_proposal_not_approved(self):
        self.ready();self.stage();self.add(id="f3",case_id="case-3",kind="rejection")
        with self.assertRaises(ValueError):approve(self.db,"learned","fictional")
        self.assertEqual(history(self.db,"learned")["decision"]["status"],"proposed")
    def test_confirmed_replacement(self):
        enable(self.db)
        propose(self.db,dict(id="old",scope="brand",scope_id="demo-brand",product="pouch",technique="dtf-textile",key="stroke-weight",value="bold",evidence="fictional",supersedes=None));approve(self.db,"old","fictional")
        self.add(kind="preference",reuse="explicit")
        self.assertEqual(self.row()["status"],"REPLACEMENT_REVIEW")
        with self.assertRaises(ValueError):self.stage()
        self.stage(supersedes="old")
        self.assertEqual(recall(self.db,query())["suggestions"]["stroke-weight"]["value"],"bold")
        approve(self.db,"learned","fictional replacement")
        self.assertEqual(history(self.db,"old")["decision"]["status"],"retired")
    def test_already_confirmed_no_duplicate(self):
        self.ready();self.stage();approve(self.db,"learned","fictional")
        self.assertEqual(self.row()["status"],"ALREADY_CONFIRMED")
    def test_bad_feedback_and_duplicates(self):
        enable(self.db)
        for bad in ({"kind":"approval","reuse":"explicit"},{"kind":"preference","reuse":"potential"},{"id":"real name"},{"evidence":""}):
            with self.assertRaises(ValueError):capture(self.db,{**obs(),**bad})
        self.add()
        with self.assertRaises(ValueError):self.add()
        self.assertEqual(len(feedback_history(self.db,"demo-brand")["feedback"]),1)
    def test_case_latest_and_private_queries(self):
        self.ready();self.add(id="f3",case_id="case-2",kind="rejection")
        self.assertEqual(self.row()["status"],"CONFLICT_REVIEW")
        self.assertEqual(feedback_history(self.db,"other")["feedback"],[])
    def test_current_brief_overrides_learning(self):
        self.ready();self.stage();approve(self.db,"learned","fictional")
        q=query();q["current"]={"stroke-weight":"bold"}
        r=recall(self.db,q);self.assertFalse(r["suggestions"]);self.assertIn("stroke-weight",r["current_overrides"])
