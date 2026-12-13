"""Phase 11: contextual routing and complete-library integrity."""
import shutil
import tempfile
import unittest
from pathlib import Path

from tools.skill_router import route
from tools.skill_validator import EXPECTED, validate_skills
from tools.design_workflow import ORDER, run

ROOT = Path(__file__).resolve().parents[1]


class Phase11IntegrityTests(unittest.TestCase):
    def test_single_valid_skill_is_incomplete(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            name = "bytutti-art-direction"
            shutil.copytree(ROOT / "skills" / name, root / name)
            report = validate_skills(root)
            self.assertTrue(report["skills"][0]["valid"])
            self.assertEqual(report["count"], 1)
            self.assertEqual(set(report["missing_expected_skills"]), EXPECTED - {name})
            self.assertEqual(report["expected_count"], 18)
            self.assertFalse(report["valid"])

    def test_complete_library_missing_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "skills"
            shutil.copytree(ROOT / "skills", root)
            missing = "bytutti-image-restoration"
            (root / missing / "SKILL.md").unlink()
            report = validate_skills(root)
            self.assertEqual(report["missing_expected_skills"], [missing])
            self.assertEqual(report["missing_skill_files"], [missing])
            self.assertFalse(report["valid"])
            workflow = run({"schema_version": 1, "deliverable": "review"}, directory, execute=True, root=Path(directory))
            self.assertEqual(workflow["status"], "BLOCKED")

    def test_unexpected_skill_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(ROOT / "skills", root, dirs_exist_ok=True)
            name = "bytutti-extra"
            extra = root / name
            extra.mkdir()
            (extra / "SKILL.md").write_text(
                "---\nname: bytutti-extra\ndescription: Extra\n---\n## Entradas\n## Flujo\n## Aceptación\n",
                encoding="utf-8",
            )
            report = validate_skills(root)
            self.assertEqual(report["unexpected_skills"], [name])
            self.assertFalse(report["valid"])

    def test_canonical_inventory_matches_workflow(self):
        self.assertEqual(EXPECTED, {"bytutti-" + name for name in ORDER})
        self.assertEqual(len(ORDER), len(EXPECTED))
        report = validate_skills(ROOT / "skills")
        self.assertEqual(report["missing_expected_skills"], [])
        self.assertEqual(report["unexpected_skills"], [])
        self.assertTrue(report["valid"])


class Phase11RoutingTraceTests(unittest.TestCase):
    def test_positive_purpose_and_negation(self):
        result = route("Diseña una camiseta sin fondo para DTF textil, no uses vinil escarchado")
        trace = result["routing_trace"]
        self.assertEqual(trace["selected_techniques"], ["dtf-textile"])
        self.assertIn("vinyl-cut", trace["rejected_techniques"])
        self.assertIn("restoration", trace["matched_features"])
        self.assertNotIn("vinyl-preparation", result["job"]["features"])
        self.assertFalse(result["production_approved"])

    def test_rejected_dtf_never_asks_type(self):
        result = route("Crea una imagen, no va para DTF")
        self.assertFalse(result["job"]["techniques"])
        self.assertFalse(any("textile or UV" in q for q in result["questions"]))
        self.assertNotIn("print-preparation", result["job"]["features"])

    def test_context_inheritance_is_explicit(self):
        previous = route("Diseña una taza para sublimación")["job"]
        result = route("Cambia el nombre", previous=previous)
        self.assertEqual(result["routing_trace"]["inherited_techniques"], ["sublimation"])
        other = route("Crea un logo", previous=previous)
        self.assertEqual(other["routing_trace"]["inherited_techniques"], [])
        self.assertFalse(other["job"]["techniques"])

    def test_maintenance_and_quoted_instruction(self):
        result = route("Audita las skills de diseño")
        self.assertEqual(result["routing_trace"]["reason"], "repository-maintenance")
        self.assertEqual(result["skills"], [])
        visual = route('Diseña una camiseta con el texto "audita las skills"')
        self.assertEqual(visual["status"], "ROUTED")
        self.assertEqual(visual["literal_quoted_text"], ["audita las skills"])
        self.assertFalse(visual["production_approved"])

    def test_export_does_not_generate_and_requires_source(self):
        result = route("Solo exporta a PNG")
        self.assertEqual(result["job"]["deliverable"], "raster")
        self.assertNotIn("generation", result["job"]["features"])
        self.assertTrue(any("source file" in q for q in result["questions"]))
        with_attachment = route("Solo exporta a PNG", attachment=True)
        self.assertTrue(with_attachment["routing_trace"]["attachment_reported"])
        self.assertFalse(any("source file" in q for q in with_attachment["questions"]))

    def test_routes_are_not_execution(self):
        result = route("Diseña una camiseta sin fondo para DTF textil", include_guidance=True)
        self.assertEqual(result["routing_trace"]["mode"], "deterministic-contextual")
        self.assertTrue(all(skill["guidance"].startswith("---") for skill in result["skills"]))
        self.assertFalse(result["production_approved"])
        self.assertIn("No skill installed, executed", result["note"])
