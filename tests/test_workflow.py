import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image
from tools.design_workflow import FEATURES, ORDER, plan, run, validate_job

ROOT=Path(__file__).resolve().parents[1]


def brief(deliverable="raster", **kwargs):
    return {"schema_version":1,"deliverable":deliverable,**kwargs}


def status(report, name):
    return next(c["status"] for c in report["checks"] if c["id"]==name)


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.base=Path(t.name)

    def png(self,name,color=(0,0,0,0),size=(300,300),art=True):
        im=Image.new("RGBA",size,color)
        if art:
            im.putpixel((1,1),(0,125,0,255))
        im.save(self.base/name)
        return name

    def raster_job(self,name,**more):
        return brief(techniques=["dtf-textile"],print={"width_cm":"2.54","height_cm":"2.54","ppi":300},
                     raster={"file":name,"require_transparency":True},**more)

    def test_route_all18(self):
        job=brief("mockup",techniques=["dtf-textile","vinyl-cut","laser-cut"],
                  features=list(FEATURES.keys()))
        p=plan(job)
        self.assertEqual([s["name"] for s in p["skills"]],["bytutti-"+n for n in ORDER])
        self.assertEqual(len(p["skills"]),18)

    def test_plan_no_artifact_access(self):
        r=run(self.raster_job("does-not-exist.png"),self.base)
        self.assertEqual(r["status"],"PLAN_ONLY")
        self.assertTrue(all(c["status"]=="NOT_CHECKED" for c in r["checks"]))
        self.assertFalse(r["production_approved"])

    def test_digital_pass_not_production(self):
        r=run(self.raster_job(self.png("clear.png")),self.base,True)
        self.assertEqual(r["status"],"DIGITAL_CHECKS_PASSED")
        self.assertFalse(r["production_approved"])
        self.assertEqual(status(r,"raster_inspection"),"PASS")
        self.assertEqual(status(r,"alpha_review"),"PASS")

    def test_no_artwork_checks_never_claim_digital_pass(self):
        r=run(brief("concept",features=["creative"]),self.base,True)
        self.assertEqual(r["status"],"REVIEW_REQUIRED")

    def test_missing_file_and_print_target(self):
        r=run(brief(techniques=["dtf-textile"]),self.base,True)
        self.assertEqual(r["status"],"REVIEW_REQUIRED")
        self.assertEqual(status(r,"print_target"),"NOT_CHECKED")
        self.assertEqual(status(r,"raster_inspection"),"NOT_CHECKED")

    def test_nonexistent_named_file(self):
        r=run(self.raster_job("missing.png"),self.base,True)
        self.assertEqual(r["status"],"BLOCKED")
        self.assertEqual(status(r,"raster_inspection"),"ERROR")

    def test_raster_insufficient_pixels(self):
        r=run(self.raster_job(self.png("small.png",size=(10,10))),self.base,True)
        self.assertEqual(status(r,"raster_inspection"),"FAIL")
        self.assertEqual(r["status"],"BLOCKED")

    def test_aspect_ratio_review(self):
        r=run(self.raster_job(self.png("wide.png",size=(400,300))),self.base,True)
        self.assertEqual(status(r,"raster_inspection"),"REVIEW")

    def test_opaque_and_empty(self):
        for name,color,art in [("opaque.png",(255,255,255,255),True),("empty.png",(0,0,0,0),False)]:
            with self.subTest(name=name):
                r=run(self.raster_job(self.png(name,color,art=art)),self.base,True)
                self.assertEqual(status(r,"alpha_review"),"FAIL")
                self.assertEqual(r["status"],"BLOCKED")

    def test_fringe_review(self):
        name=self.png("fringe.png")
        with Image.open(self.base/name) as im:
            im.putpixel((2,2),(255,255,255,128))
            im.save(self.base/name)
        r=run(self.raster_job(name),self.base,True)
        self.assertEqual(status(r,"alpha_review"),"REVIEW")
        self.assertEqual(r["status"],"REVIEW_REQUIRED")

    def test_revision_outside_box(self):
        a=self.png("before.png")
        b=self.png("after.png")
        with Image.open(self.base/b) as im:
            im.putpixel((10,10),(255,0,0,255))
            im.save(self.base/b)
        r=run(brief("revision",raster={"file":b,"require_transparency":True},
                    revision={"before":a,"allowed_box":[0,0,4,4]}),self.base,True)
        self.assertEqual(status(r,"revision_comparison"),"FAIL")

    def test_revision_inside_box(self):
        a=self.png("before.png")
        b=self.png("after.png")
        with Image.open(self.base/b) as im:
            im.putpixel((2,2),(255,0,0,255))
            im.save(self.base/b)
        r=run(brief("revision",raster={"file":b,"require_transparency":True},
                    revision={"before":a,"allowed_box":[0,0,4,4]}),self.base,True)
        self.assertEqual(status(r,"revision_comparison"),"PASS")

    def test_svg_scale_and_empty(self):
        p=self.base/"a.svg"
        for body,expected in [('<rect width="10" height="10"/>',"FAIL"),("", "FAIL")]:
            p.write_text(f'<svg width="10mm" height="10mm" viewBox="0 0 10 10">{body}</svg>')
            r=run(brief("vector",techniques=["laser-cut"],svg={"file":"a.svg","width_mm":20,"height_mm":10}),self.base,True)
            self.assertEqual(status(r,"svg_preflight"),expected)

    def test_quote_does_not_require_artwork(self):
        p=ROOT/"examples/workflow/quote.json"
        r=run(json.loads(p.read_text(encoding="utf-8")),p.parent,True)
        self.assertEqual(r["status"],"DIGITAL_CHECKS_PASSED")
        self.assertEqual(status(r,"batch_cost"),"PASS")
        self.assertEqual(status(r,"material_layout"),"PASS")
        self.assertNotIn("svg_preflight",r["planned_checks"])

    def test_invalid_schema(self):
        bad=[brief(features=["bogus"]),brief(techniques=["laser-cut","laser-cut"]),
             brief(unknown=True),brief(print={"width_cm":10}),
             brief(print={"width_cm":"NaN","height_cm":10,"ppi":300}),
             brief(raster={"file":"a","require_transparency":"true"}),
             brief(revision={"before":"a"}),
             brief(svg={"file":"a.svg","width_mm":10})]
        for job in bad:
            with self.subTest(job=job),self.assertRaises(ValueError):
                validate_job(job)

    def test_path_escape_blocked(self):
        outside=self.base.parent/"nonexistent-or-private.png"
        for path in ("../nonexistent-or-private.png",str(outside)):
            r=run(self.raster_job(path),self.base,True)
            self.assertEqual(status(r,"raster_inspection"),"ERROR")
            self.assertEqual(r["status"],"BLOCKED")

    def test_symlink_escape_blocked(self):
        with tempfile.TemporaryDirectory() as external:
            img=Path(external)/"outside.png"
            Image.new("RGBA",(300,300),(0,0,0,0)).save(img)
            (self.base/"link.png").symlink_to(img)
            r=run(self.raster_job("link.png"),self.base,True)
            self.assertEqual(status(r,"raster_inspection"),"ERROR")

    def test_guidance_real_files(self):
        r=run(brief("concept",features=["typography"]),self.base,include_guidance=True)
        self.assertTrue(all("## Entradas" in s["guidance"] for s in r["skills"]))
        self.assertEqual(r["status"],"PLAN_ONLY")

    def test_cli_plan_check_review_invalid(self):
        command=[sys.executable,"-m","tools.design_workflow"]
        p=self.base/"job.json"
        p.write_text(json.dumps(self.raster_job(self.png("a.png"))))
        for flags,expected in [([],0),(["--run"],0)]:
            r=subprocess.run(command+[str(p),*flags],cwd=ROOT,capture_output=True,text=True)
            self.assertEqual(r.returncode,expected,r.stderr)
            self.assertFalse(json.loads(r.stdout)["production_approved"])
        p.write_text(json.dumps(brief(techniques=["paper-print"])))
        r=subprocess.run(command+[str(p),"--run"],cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(r.returncode,3)
        p.write_text(json.dumps(self.raster_job("missing.png")))
        r=subprocess.run(command+[str(p),"--run"],cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(r.returncode,1)
        p.write_text('{"schema_version":1,"schema_version":1,"deliverable":"concept"}')
        r=subprocess.run(command+[str(p),"--run"],cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(r.returncode,2)
        p.write_text("{}")
        r=subprocess.run(command+[str(p),"--run"],cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(r.returncode,2)


if __name__=="__main__":
    unittest.main()
