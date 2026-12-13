import unittest
from tools.skill_router import route, orchestration_candidate
from tools.distribution import EXPECTED

def skills(r):
    return {x["name"].removeprefix("bytutti-") for x in r["skills"]}

class RouterTests(unittest.TestCase):
    def test_pouch(self):
        r=route("Hazme un diseño para cosmetiquera con un perrito, nombre Luna, huellitas, trazos delgados y fondo transparente listo para imprimir en DTF textil.")
        self.assertEqual(r["status"],"ROUTED")
        self.assertTrue({"art-direction","creative-design","product-design","typography","pattern-design","image-generation","image-restoration","print-ready","color-management","quality-control"}<=skills(r))
        self.assertEqual(r["job"]["techniques"],["dtf-textile"])
        self.assertNotIn("production-costs",skills(r))
        self.assertFalse(r["production_approved"])

    def test_quote(self):
        r=route("¿Cuánto cobrar por 17 camisetas con vinil escarchado? material y mano de obra.")
        self.assertEqual(r["job"]["deliverable"],"quote")
        self.assertTrue({"production-costs","vinyl","product-design","quality-control"}<=skills(r))
        self.assertNotIn("image-generation",skills(r))
        self.assertIn("vinyl-cut",r["job"]["techniques"])

    def test_revision(self):
        r=route("Exacto así pero solo cambia el color del huesito del collar en la imagen",attachment=True)
        self.assertEqual(r["job"]["deliverable"],"revision")
        self.assertTrue(r["revision_scope_required"])
        self.assertIn("color-management",skills(r))
        self.assertIn("revision_comparison",r["planned_checks"])

    def test_reference_context(self):
        prev=route("Diseño para taza sublimable con nombre")["job"]
        r=route("dale",previous=prev)
        self.assertEqual(r["status"],"ROUTED")
        self.assertEqual(r["job"]["techniques"],["sublimation"])
        self.assertEqual(route("dale")["status"],"CONTEXT_REQUIRED")
        self.assertEqual(route("cambia el color",previous=prev)["job"]["techniques"],["sublimation"])
        self.assertNotIn("sublimation",route("Diseño para camiseta",previous=prev)["job"]["techniques"])

    def test_negative_and_quoted_text(self):
        r=route('Diseña un catálogo sin precios, no quiero mockup. Texto exacto: "Vinil y costos"')
        self.assertIn("brand-catalog",skills(r))
        self.assertNotIn("mockups",skills(r))
        self.assertNotIn("production-costs",skills(r))
        self.assertNotIn("vinyl",skills(r))
        self.assertEqual(r["literal_quoted_text"],["Vinil y costos"])

    def test_english(self):
        r=route("Create a mug mockup with a name and a seamless pattern")
        self.assertEqual(r["job"]["deliverable"],"mockup")
        self.assertTrue({"mockups","image-generation","typography","pattern-design","product-design"}<=skills(r))

    def test_packaging_vector(self):
        r=route("Crea los vectores SVG de una caja para corte láser")
        self.assertEqual(r["job"]["deliverable"],"vector")
        self.assertTrue({"vector-laser","packaging"}<=skills(r))

    def test_print_no_technique(self):
        r=route("Extrae las hojitas de la imagen en HD sin fondo y listas para imprimir")
        self.assertTrue({"image-generation","image-restoration","print-ready"}<=skills(r))
        self.assertEqual(r["job"]["techniques"],[])
        self.assertTrue(r["questions"])

    def test_memory_and_trends(self):
        a=route("Diseño de camiseta con tendencias y recuerda mi estilo habitual")
        self.assertIn("design-trends",skills(a))
        self.assertNotIn("design-memory",skills(a))
        b=route("Diseño de camiseta con tendencias y recuerda mi estilo habitual",memory_authorized=True)
        self.assertIn("design-memory",skills(b))
        self.assertFalse(route("dale",previous=b["job"])["job"]["features"].count("memory"))

    def test_non_design(self):
        for s in ("Cuánto cuesta bitcoin", "Configura un servidor SQL", "Dame el precio de una acción"):
            self.assertEqual(route(s)["status"],"NO_DESIGN_MATCH")

    def test_unknown_dtf(self):
        r=route("Diseño para DTF, listo para imprimir")
        self.assertFalse(r["job"]["techniques"])
        self.assertTrue(any("textile or UV" in s for s in r["questions"]))

    def test_all_eighteen_reachable(self):
        requests=[
            "Haz un diseño para cosmetiquera con nombre, huellitas y fondo transparente listo para imprimir en DTF textil. Recuerda preferencias y tendencias.",
            "Diseño vector SVG de caja para corte láser con color y catálogo. Mockup",
            "Cuánto cobrar por camisetas con vinil escarchado"
        ]
        all_names=set().union(*(set(x["name"] for x in route(r,memory_authorized=True)["skills"]) for r in requests))
        self.assertEqual(all_names,EXPECTED)

    def test_orchestration_and_guidance(self):
        r=route("Diseño de taza con nombre y sublimación",include_guidance=True)
        self.assertTrue(all(s["guidance"].startswith("---") for s in r["skills"]))
        ctx={"objective":"Fictional mug","style":"Clean","exact_text":["Luna"],"locked_elements":[],"allowed_changes":[],"constraints":[]}
        p=orchestration_candidate(r,"fictional",ctx)
        self.assertEqual(p["plan"]["nodes"][0]["role"],"art-direction")
        self.assertEqual(p["plan"]["nodes"][-1]["role"],"quality-control")
