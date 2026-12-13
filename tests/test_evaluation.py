import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tools.design_evaluation import plan, evaluate, feedback, PROFILES, CRITERIA

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples" / "evaluation"

def case():
    return dict(schema_version=1, case_id="case-1", brief="Synthetic brief", profiles=["concept"], requirements={})

def assessment(c, status="PASS"):
    p = plan(c)
    return dict(schema_version=1, case_fingerprint=p["case_fingerprint"], artifact_id="sample", observations={x["id"]:dict(status=status,evidence="Synthetic evidence") for x in p["checks"]})

class EvaluationTests(unittest.TestCase):
    def test_all_profiles_known(self):
        for profile, ids in PROFILES.items():
            self.assertTrue(set(ids) <= CRITERIA.keys())
            c = case(); c["profiles"]=[profile]
            self.assertEqual({x["id"] for x in plan(c)["checks"]},set(ids))

    def test_all_cases_valid(self):
        paths=[p for p in EXAMPLES.glob("*.json") if not p.name.startswith("sample-")]
        self.assertEqual(len(paths),12)
        covered=set()
        for path in paths:
            c=json.loads(path.read_text(encoding="utf-8")); plan(c); covered.update(c["profiles"])
        self.assertEqual(covered,set(PROFILES))

    def test_union_and_custom(self):
        c=case(); c["profiles"]+=["dtf-textile"]; c["requirements"]={"text":"Ada","reference":"Keep features"}
        checks={x["id"]:x for x in plan(c)["checks"]}
        self.assertEqual(checks["text"]["expectation"],"Ada")
        self.assertIn("reference",checks)
        self.assertEqual(len(checks),9)

    def test_empty_missing_unknown_profile(self):
        for profiles in [[],["bad"],["concept","concept"],[{}]]:
            c=case(); c["profiles"]=profiles
            with self.assertRaises(ValueError):plan(c)

    def test_bad_criterion(self):
        c=case(); c["requirements"]={"invented":"foo"}
        with self.assertRaises(ValueError):plan(c)

    def test_all_pass_is_not_production(self):
        c=case(); r=evaluate(c,assessment(c))
        self.assertEqual(r["status"],"REVIEW_PASSED")
        self.assertFalse(r["production_approved"])

    def test_one_fail_blocks(self):
        c=case(); a=assessment(c); a["observations"]["text"]["status"]="FAIL"
        self.assertEqual(evaluate(c,a)["status"],"BLOCKED")

    def test_missing_observation(self):
        c=case(); a=assessment(c); del a["observations"]["text"]
        r=evaluate(c,a)
        self.assertEqual(r["status"],"REVIEW_REQUIRED")
        self.assertEqual(r["counts"]["NOT_CHECKED"],1)

    def test_bad_evidence(self):
        c=case(); a=assessment(c); a["observations"]["text"]["evidence"]=""
        with self.assertRaises(ValueError):evaluate(c,a)

    def test_not_applicable_cannot_bypass(self):
        c=case(); a=assessment(c); a["observations"]["text"]["status"]="N/A"
        with self.assertRaises(ValueError):evaluate(c,a)

    def test_unknown_observation(self):
        c=case(); a=assessment(c); a["observations"]["fake"]={"status":"PASS","evidence":"x"}
        with self.assertRaises(ValueError):evaluate(c,a)

    def test_fingerprint_change(self):
        c=case(); a=assessment(c); c["brief"]="Changed"
        with self.assertRaises(ValueError):evaluate(c,a)

    def test_regression_failure_and_missing(self):
        c=case(); old=assessment(c); new=copy.deepcopy(old)
        new["observations"]["text"]["status"]="FAIL"; del new["observations"]["brief"]
        r=evaluate(c,new,old)
        self.assertEqual({x["type"] for x in r["regressions"]},{"failure","lost_evidence"})

    def test_fail_not_checked_is_unresolved(self):
        c=case(); old=assessment(c,"FAIL"); new=assessment(c,"NOT_CHECKED")
        self.assertEqual(len(evaluate(c,new,old)["regressions"]),4)

    def test_improvement(self):
        c=case(); old=assessment(c,"FAIL"); new=assessment(c)
        self.assertEqual(len(evaluate(c,new,old)["improvements"]),4)

    def test_baseline_mismatch(self):
        c=case(); old=assessment(c); old["case_fingerprint"]="other"
        with self.assertRaises(ValueError):evaluate(c,assessment(c),old)

    def test_feedback_scopes(self):
        d=json.loads((EXAMPLES/"sample-feedback.json").read_text(encoding="utf-8"))
        r=feedback(d)
        self.assertEqual(len(r["active_confirmed"]),1)
        self.assertEqual(r["active_confirmed"][0]["scope"],"order")

    def test_feedback_supersession(self):
        d=json.loads((EXAMPLES/"sample-feedback.json").read_text(encoding="utf-8"))
        row=copy.deepcopy(d["decisions"][0]); row.update(id="new",supersedes="demo-1",rule="New rule")
        d["decisions"].append(row)
        self.assertEqual([x["id"] for x in feedback(d)["active_confirmed"]],["new"])
        row["scope"]="global"; row["scope_id"]="global"
        with self.assertRaises(ValueError):feedback(d)

    def test_feedback_proposed_does_not_supersede(self):
        d=json.loads((EXAMPLES/"sample-feedback.json").read_text(encoding="utf-8"))
        row=copy.deepcopy(d["decisions"][0]); row.update(id="new",supersedes="demo-1",status="proposed")
        d["decisions"].append(row)
        self.assertEqual([x["id"] for x in feedback(d)["active_confirmed"]],["demo-1"])

    def test_cli_examples(self):
        def cli(*args):
            return subprocess.run([sys.executable,"-m","tools.design_evaluation",*map(str,args)],cwd=ROOT,capture_output=True,text=True)
        p=cli("plan",EXAMPLES/"pouch-dtf.json"); self.assertEqual(p.returncode,0)
        p=cli("evaluate",EXAMPLES/"pouch-dtf.json",EXAMPLES/"sample-current.json","--baseline",EXAMPLES/"sample-baseline.json")
        self.assertEqual(p.returncode,1); self.assertEqual(len(json.loads(p.stdout)["regressions"]),2)
        self.assertEqual(cli("feedback",EXAMPLES/"sample-feedback.json").returncode,0)
        self.assertEqual(cli("plan",EXAMPLES/"no-file.json").returncode,2)
