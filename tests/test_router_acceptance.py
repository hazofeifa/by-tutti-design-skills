"""Public synthetic acceptance cases and independent workflow invariants."""
import json
import unittest
from pathlib import Path
from tools.skill_router import route, orchestration_candidate
from tools.design_workflow import plan

class RoutingAcceptanceTests(unittest.TestCase):
    def test_fixture(self):
        cases=json.loads((Path(__file__).parent/"fixtures/routing_cases.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(cases),50)
        self.assertEqual(len({c["id"] for c in cases}),len(cases))
        for case in cases:
            with self.subTest(case=case["id"]):
                r=route(case["request"],previous=case.get("previous"),attachment=case.get("attachment",False),memory_authorized=case.get("memory_authorized",False))
                self.assertEqual(r["status"],case.get("status","ROUTED"))
                self.assertIs(r["production_approved"],False)
                if "deliverable" in case:self.assertEqual(r["job"]["deliverable"],case["deliverable"])
                if "techniques" in case:self.assertEqual(set(r["job"]["techniques"]),set(case["techniques"]))
                names={s["name"].removeprefix("bytutti-") for s in r["skills"]}
                self.assertTrue(set(case.get("required",[]))<=names)
                self.assertFalse(set(case.get("forbidden",[]))&names)
                if "question" in case:self.assertTrue(any(case["question"].lower() in q.lower() for q in r.get("questions",[])))
                if r["status"]=="ROUTED":
                    self.assertEqual(r["skills"][0]["name"],"bytutti-art-direction")
                    self.assertEqual(r["skills"][-1]["name"],"bytutti-quality-control")

    def test_material_is_not_a_quote(self):
        r=route("Cuántas piezas caben en un rollo de vinil de 50 cm")
        self.assertEqual(r["planned_checks"],["skill_structure","material_layout"])
        self.assertNotIn("batch_cost",r["planned_checks"])
        c={"objective":"Find a usable layout","style":"Not applicable","exact_text":[],"locked_elements":[],"allowed_changes":[],"constraints":[]}
        o=orchestration_candidate(r,"fictional-layout",c)
        self.assertEqual(o["plan"]["nodes"][-1]["role"],"quality-control")
        self.assertIs(o["production_approved"],False)

    def test_review_read_only(self):
        r=route("Revisa esta imagen, no cambies nada",attachment=True)
        self.assertEqual(r["job"]["deliverable"],"review")
        self.assertNotIn("image-generation",[x["name"].removeprefix("bytutti-") for x in r["skills"]])
        self.assertEqual(r["planned_checks"],["skill_structure"])
        self.assertFalse(r["revision_scope_required"])
        self.assertIn("raster_inspection",plan({**r["job"],"raster":{"file":"fictional.png"}})["planned_checks"])

    def test_tutorial_is_not_artwork(self):
        r=route("¿Cómo hago para quitarle el fondo a esta imagen en Photoshop?")
        self.assertEqual(r["job"]["deliverable"],"tutorial")
        self.assertEqual(r["planned_checks"],["skill_structure"])
        self.assertNotIn("image-generation",[x["name"].removeprefix("bytutti-") for x in r["skills"]])

    def test_review_quote_is_numeric(self):
        r=route("Revisa cuánto debo cobrar por una camiseta con vinil escarchado")
        self.assertEqual(r["job"]["deliverable"],"quote")
        self.assertIn("batch_cost",r["planned_checks"])

    def test_continuation_variants(self):
        prev={"schema_version":1,"deliverable":"raster","techniques":["dtf-uv"],"features":["generation","product"]}
        r=route("otra opción totalmente distinta",previous=prev)
        self.assertEqual(r["job"]["techniques"],["dtf-uv"])
        self.assertEqual(r["job"]["deliverable"],"raster")
        self.assertEqual(route("otra opción totalmente distinta")["status"],"CONTEXT_REQUIRED")
