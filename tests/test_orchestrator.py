import copy
import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image, ImageDraw
from tools.orchestrator import (start, build_plan, handoff, submit, status, check, replay,
                                load, TECHNICAL, FINAL, CONTRACTS, verify_artifacts)
from tools.design_workflow import FEATURES
from tools.distribution import EXPECTED

ROOT=Path(__file__).resolve().parents[1]
EXAMPLES=ROOT/"examples/orchestration"

def event(state, role, kind="complete", target=None, scope=None):
    pkt=handoff(state,role)
    result={pkt["expected_output"]:"Synthetic test receipt; not real artwork review"}
    if role==FINAL:
        result={pkt["expected_output"]:{c:{"status":"PASS","evidence":"Synthetic test observation only"} for c in pkt["required_review_criteria"]}}
    return {"schema_version":1,"role":role,"input_fingerprint":pkt["input_fingerprint"],
            "kind":kind,"result":result if kind=="complete" else "Synthetic test issue",
            "evidence":["Synthetic regression fixture"],"target":target,"scope":scope}

def advance(state, stop=TECHNICAL):
    while stop not in status(state)["ready"]:
        roles=[r for r in status(state)["ready"] if r not in (TECHNICAL, FINAL)]
        if not roles:
            raise AssertionError("No ready skill")
        state=submit(state,event(state,roles[0]))
    return state

class OrchestratorTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        self.pouch=load(EXAMPLES/"pouch.json")
        self.quote=load(EXAMPLES/"quote.json")

    def fixture(self):
        im=Image.new("RGBA",(2363,1477))
        ImageDraw.Draw(im).rectangle((200,200,2000,1200),fill=(130,60,150,255))
        im.save(self.base/"demo.png")

    def test_all_roles_have_contracts(self):
        brief=copy.deepcopy(self.pouch)
        brief["job"]["features"]=list(FEATURES)
        brief["job"]["techniques"]+=["vinyl-cut","laser-cut"]
        plan=build_plan(brief)
        self.assertEqual({n["skill"] for n in plan["nodes"] if n["skill"]},EXPECTED)
        self.assertEqual(len(CONTRACTS),19)  # one skill reused at two stages
        self.assertEqual(plan["nodes"][0]["role"],"art-direction")
        self.assertEqual(plan["nodes"][-1]["role"],FINAL)

    def test_plan_initial_context(self):
        state=start(self.pouch)
        self.assertEqual(status(state)["ready"],["art-direction"])
        self.assertEqual(handoff(state,"art-direction")["context"],self.pouch["context"])
        self.assertFalse(status(state)["production_approved"])
        self.assertEqual(start(self.pouch),state)

    def test_dynamic_quote(self):
        roles=[n["role"] for n in build_plan(self.quote)["nodes"]]
        self.assertEqual(roles,["art-direction","vinyl","production-costs",TECHNICAL,FINAL])

    def test_two_restoration_stages(self):
        nodes={n["role"]:n for n in build_plan(self.pouch)["nodes"]}
        self.assertIn("image-restoration",nodes["image-generation"]["requires"])
        self.assertIn("image-generation",nodes["image-restoration-final"]["requires"])
        self.assertIn("image-restoration-final",nodes["print-ready"]["requires"])
        self.assertEqual(nodes["image-restoration-final"]["skill"],"bytutti-image-restoration")

    def test_dependency_and_parallel_ready(self):
        state=start(self.pouch)
        with self.assertRaises(ValueError):handoff(state,"typography")
        with self.assertRaises(ValueError):handoff(state,FINAL)
        state=submit(state,event(state,"art-direction"))
        self.assertIn("product-design",status(state)["ready"])
        self.assertIn("creative-design",status(state)["ready"])
        self.assertIn("image-restoration",status(state)["ready"])

    def test_stale_duplicate_mutated_context(self):
        state=start(self.pouch)
        receipt=event(state,"art-direction")
        changed=copy.deepcopy(state)
        changed["brief"]["context"]["exact_text"]=["Different"]
        with self.assertRaises(ValueError):replay(changed)
        with self.assertRaises(ValueError):submit(start(self.quote),receipt)
        state=submit(state,receipt)
        with self.assertRaises(ValueError):submit(state,receipt)

    def test_reject_wrong_output_or_empty_evidence(self):
        state=start(self.pouch);receipt=event(state,"art-direction")
        receipt["result"]={"unknown":"x"}
        with self.assertRaises(ValueError):submit(state,receipt)
        receipt=event(state,"art-direction");receipt["evidence"]=[]
        with self.assertRaises(ValueError):submit(state,receipt)

    def test_scoped_revision_invalidates_descendants_only(self):
        state=advance(start(self.pouch))
        old=handoff(state,TECHNICAL)["input_fingerprint"]
        before=status(state)["completed"]
        state=submit(state,event(state,TECHNICAL,"revise","typography","Espaciado de tipografía"))
        after=status(state)
        self.assertIn("product-design",after["completed"])
        self.assertIn("image-restoration",after["completed"])
        self.assertNotIn("image-generation",after["completed"])
        self.assertIn("typography",after["ready"])
        self.assertEqual(after["revision_count"],1)
        self.assertIn("typography",before)
        state=advance(state)
        self.assertNotEqual(handoff(state,TECHNICAL)["input_fingerprint"],old)
        self.assertEqual(len(state["events"])>len(before),True)

    def test_scope_and_dependency_enforced(self):
        state=advance(start(self.pouch))
        with self.assertRaises(ValueError):submit(state,event(state,TECHNICAL,"revise","typography","Change name"))
        with self.assertRaises(ValueError):submit(state,event(state,TECHNICAL,"revise",FINAL,"Espaciado de tipografía"))
        brief=copy.deepcopy(self.pouch);brief["context"]["allowed_changes"].append("Fondo transparente")
        with self.assertRaises(ValueError):start(brief)

    def test_limit_corrections(self):
        state=advance(start(self.pouch))
        for _ in range(3):
            state=submit(state,event(state,TECHNICAL,"revise","typography","Espaciado de tipografía"))
            state=advance(state)
        with self.assertRaises(ValueError):submit(state,event(state,TECHNICAL,"revise","typography","Espaciado de tipografía"))

    def test_blocked(self):
        state=start(self.pouch)
        state=submit(state,event(state,"art-direction","blocked"))
        self.assertEqual(status(state)["status"],"BLOCKED")
        self.assertEqual(status(state)["ready"],[])

    def test_actual_quote_preflight(self):
        state=advance(start(self.quote))
        state=check(state,self.base)
        self.assertEqual(status(state)["last_technical_status"],"DIGITAL_CHECKS_PASSED")
        result=state["events"][-1]["result"]
        self.assertEqual(result["checks"][-1]["id"],"batch_cost")
        self.assertIn("report",result)
        state=submit(state,event(state,FINAL))
        self.assertEqual(status(state)["status"],"REPORTED_REVIEW_COMPLETE")
        self.assertIs(status(state)["production_approved"],False)

    def test_real_raster_and_artifact_staleness(self):
        self.fixture()
        state=check(advance(start(self.pouch)),self.base)
        self.assertEqual(status(state)["last_technical_status"],"DIGITAL_CHECKS_PASSED")
        self.assertTrue(verify_artifacts(state,self.base))
        receipt=event(state,FINAL)
        # CLI/API must bind final review to the same actual raster as the preflight.
        with self.assertRaises(ValueError):submit(state,receipt)
        self.assertEqual(status(submit(state,receipt,base=self.base))["status"],"REPORTED_REVIEW_COMPLETE")
        with (self.base/"demo.png").open("ab") as f:f.write(b"changed")
        self.assertFalse(verify_artifacts(state,self.base))
        with self.assertRaises(ValueError):submit(state,receipt,base=self.base)

    def test_real_missing_raster_does_not_pass(self):
        state=check(advance(start(self.pouch)),self.base)
        self.assertIn(TECHNICAL,status(state)["ready"])
        self.assertNotIn(FINAL,status(state)["ready"])
        self.assertEqual(status(state)["last_technical_status"],"BLOCKED")
        self.fixture()
        state=check(state,self.base)
        self.assertIn(FINAL,status(state)["ready"])

    def test_forged_technical_submission_rejected(self):
        state=advance(start(self.quote))
        with self.assertRaises(ValueError):submit(state,event(state,TECHNICAL))
        valid=check(state,self.base)
        with self.assertRaises(ValueError):submit(state,valid["events"][-1])
        broken=copy.deepcopy(valid)
        broken["events"][-1]["result"]["report"]["production_approved"]=True
        with self.assertRaises(ValueError):replay(broken)

    def test_duplicate_json_and_nan(self):
        file=self.base/"bad.json"
        for text in ('{"a":1,"a":2}','{"a":NaN}'):
            file.write_text(text,encoding="utf-8")
            with self.assertRaises(ValueError):load(file)

    def test_final_requires_all_manual_criteria(self):
        state=check(advance(start(self.quote)),self.base)
        receipt=event(state,FINAL)
        receipt["result"]["review_record"]["brief"]["status"]="NOT_CHECKED"
        with self.assertRaises(ValueError):submit(state,receipt)
        receipt=event(state,FINAL)
        del receipt["result"]["review_record"]["brief"]
        with self.assertRaises(ValueError):submit(state,receipt)

    def test_replay_roundtrip(self):
        state=check(advance(start(self.quote)),self.base)
        self.assertEqual(status(json.loads(json.dumps(state))),status(state))

if __name__=="__main__":unittest.main()
