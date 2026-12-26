import json
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from PIL import Image
from tools.alpha_checker import check_alpha
from tools.cost_calculator import calculate_cost
from tools.design_compare import compare
from tools.image_inspector import inspect_image
from tools.material_optimizer import optimize
from tools.print_calculator import calculate
from tools.skill_validator import validate_skills
from tools.svg_validator import validate

ROOT=Path(__file__).resolve().parents[1]


class Calculators(unittest.TestCase):
    def test_pixels(self):
        out=calculate(22,14,300,[1536,1024])
        self.assertEqual(out["minimum_pixels"],[2599,1654])
        self.assertFalse(out["meets_pixel_target"])
        self.assertAlmostEqual(out["effective_ppi"][0],177.338,3)
        self.assertAlmostEqual(out["effective_ppi"][1],185.783,3)

    def test_pixel_exact(self):
        self.assertEqual(calculate("2.54","2.54",300,[300,300])["minimum_pixels"],[300,300])
        self.assertTrue(calculate("2.54","2.54",300,[300,300])["meets_pixel_target"])

    def test_pixel_invalid(self):
        for x in ("NaN","Infinity",0,-4):
            with self.subTest(x=x), self.assertRaises(ValueError):
                calculate(x,14)
        with self.assertRaises(ValueError):
            calculate(22,14,pixels=[1,0])

    def test_continuous(self):
        r=optimize(50,20,22,17,gap=1,side_margin=1,end_margin=1,increment="50")
        b=r["best"]
        self.assertEqual((b["columns"],b["rows_total"],b["continuous_length"],b["purchase_length"]),(2,9,208,250))
        self.assertEqual(b["unused_purchase_length"],42)

    def test_fixed_segments(self):
        r=optimize(50,20,22,17,gap=1,side_margin=1,end_margin=1,segment_length=100)["best"]
        self.assertEqual((r["pieces_per_segment"],r["segments_to_purchase"],r["purchase_length"]),(8,3,300))
        self.assertEqual(r["used_length"],210)

    def test_rotation(self):
        self.assertEqual(optimize(50,30,20,6,rotate=True)["best"]["rotation_degrees"],90)
        self.assertEqual(optimize(50,30,20,6,rotate=False)["best"]["rotation_degrees"],0)

    def test_decimal_fit(self):
        self.assertEqual(optimize("0.3","0.1","0.1",3)["best"]["columns"],3)

    def test_no_fit(self):
        with self.assertRaises(ValueError):
            optimize(10,20,30,1)
        with self.assertRaises(ValueError):
            optimize(10,1,1,1,side_margin=5)
        with self.assertRaises(ValueError):
            optimize(10,1,1,1,increment=3,segment_length=10)

    def test_markup(self):
        r=calculate_cost(10,materials=500,consumables=100,labor=200,overhead=200,markup=30)
        self.assertEqual(r["target_sale_price_per_unit"],Decimal(130))
        self.assertEqual(r["batch_profit_before_unlisted_costs"],Decimal(300))
        self.assertEqual(r["actual_markup_percent"],Decimal("30"))
        self.assertEqual(r["gross_margin_percent"],Decimal("23.0769"))

    def test_cent_rounding(self):
        r=calculate_cost(3,materials="0.005",sale_price="0.335")
        self.assertEqual(r["batch_cost"],Decimal("0.01"))
        self.assertEqual(r["sale_price_per_unit"],Decimal("0.34"))
        self.assertEqual(r["batch_revenue"],Decimal("1.02"))

    def test_loss_and_zero(self):
        self.assertEqual(calculate_cost(1,materials=15,sale_price=10)["batch_profit_before_unlisted_costs"],-5)
        self.assertIsNone(calculate_cost(1)["gross_margin_percent"])
        with self.assertRaises(ValueError):
            calculate_cost(1,labor=-1)


class FileTools(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir=Path(self.temp.name)

    def png(self,name,mode="RGBA",color=(0,0,0,0),size=(4,4)):
        p=self.dir/name
        Image.new(mode,size,color).save(p)
        return p

    def svg(self,body,head='width="100mm" height="50mm" viewBox="0 0 100 50"'):
        p=self.dir/"test.svg"
        p.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" {head}>{body}</svg>',encoding="utf-8")
        return p

    def test_rgba_and_rgb(self):
        p=self.png("clear.png")
        r=inspect_image(p,2,2)
        self.assertTrue(r["alpha"]["fully_transparent"])
        self.assertTrue(r["image"]["explicit_alpha_or_transparency"])
        p=self.png("opaque.png","RGB",(255,255,255))
        r=inspect_image(p)
        self.assertTrue(r["alpha"]["fully_opaque"])
        self.assertFalse(r["image"]["explicit_alpha_or_transparency"])
        self.assertTrue(check_alpha(p)["warnings"])

    def test_palette_transparency(self):
        p=self.dir/"palette.png"
        im=Image.new("P",(2,2),0)
        im.putpalette([0,0,0,255,255,255]+[0]*762)
        im.putpixel((0,0),1)
        im.save(p,transparency=0)
        self.assertEqual(inspect_image(p)["alpha"]["transparent_pixels"],3)

    def test_fringe_candidate_and_internal_white(self):
        p=self.png("edge.png")
        with Image.open(p) as im:
            im.putpixel((1,1),(255,255,255,128))
            im.putpixel((2,2),(255,255,255,255))
            im.putpixel((2,1),(0,0,0,128))
            im.save(p)
        r=check_alpha(p)
        self.assertEqual(r["edge_candidates"]["light"],1)
        self.assertEqual(r["edge_candidates"]["dark"],1)
        self.assertEqual(r["alpha"]["opaque_pixels"],1)

    def test_multiframe(self):
        p=self.dir/"anim.gif"
        Image.new("RGB",(4,4),"red").save(p,save_all=True,append_images=[Image.new("RGB",(4,4),"blue")])
        with self.assertRaises(ValueError):
            inspect_image(p)
        self.assertEqual(inspect_image(p,first_frame=True)["image"]["frames"],2)

    def test_missing_physical_dimension(self):
        with self.assertRaises(ValueError):
            inspect_image(self.png("a.png"),width_cm=4)

    def test_compare_hidden_rgb(self):
        a=self.png("a.png",color=(255,0,0,0))
        b=self.png("b.png",color=(0,255,0,0))
        self.assertEqual(compare(a,b)["changed_pixels"],0)

    def test_compare_localized_and_threshold(self):
        a=self.png("a.png",color=(255,0,0,255))
        b=self.png("b.png",color=(255,0,0,255))
        with Image.open(b) as im:
            im.putpixel((1,1),(255,10,0,255))
            im.putpixel((3,3),(0,0,0,0))
            im.save(b)
        r=compare(a,b,allowed_box=[0,0,2,2])
        self.assertEqual(r["changed_pixels"],2)
        self.assertEqual(r["changed_outside_allowed_box"],1)
        self.assertEqual(compare(a,b,threshold=10)["changed_pixels"],1)

    def test_compare_invalid_size(self):
        with self.assertRaises(ValueError):
            compare(self.png("a.png"),self.png("b.png",size=(5,4)))

    def test_svg_clean(self):
        r=validate(self.svg('<path d="M 0 0 L 10 0 L 10 10 Z"/>'))
        self.assertEqual(r["physical_size_mm"],[100.0,50.0])
        self.assertEqual(r["status"],"NO_STATIC_FLAGS")

    def test_svg_flags(self):
        r=validate(self.svg('<path d="M 0 0 L 10 0"/><path d="M 0 0 L 10 0"/><image href="data:image/png;base64,abc"/><use href="https://example.com/x"/>'))
        codes={f["code"] for f in r["findings"]}
        self.assertTrue({"path_without_explicit_close","possible_duplicate_geometry","image_element","external_reference"}.issubset(codes))

    def test_svg_subpaths_and_relative_dimensions(self):
        r=validate(self.svg('<path d="M0 0L1 1Z M2 2L3 3"/>','width="100%" height="50mm" viewBox="0 0 100 50"'))
        self.assertIsNone(r["physical_size_mm"][0])
        self.assertIn("path_without_explicit_close",{f["code"] for f in r["findings"]})

    def test_svg_dtd_and_malformed(self):
        p=self.dir/"invalid.svg"
        for text in ('<!DOCTYPE svg [<!ENTITY x "a">]><svg>&x;</svg>', '<svg><path></svg>', '<html/>'):
            p.write_text(text, encoding="utf-8")
            with self.assertRaises(ValueError):
                validate(p)


class ProjectTests(unittest.TestCase):
    def test_all_skills(self):
        r=validate_skills(ROOT/"skills")
        self.assertTrue(r["valid"],r)
        self.assertEqual(r["count"],18)

    def test_validator_broken_reference(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"bytutti-test"
            p.mkdir()
            (p/"SKILL.md").write_text('---\nname: bytutti-test\ndescription: "Test"\n---\n## Entradas\n## Flujo\n[bad](references/no.md)\n## Aceptación\n', encoding='utf-8')
            self.assertFalse(validate_skills(d)["valid"])

    def test_specializations_registered_and_referenced(self):
        skills=("typography","color-management","product-design","pattern-design","packaging","production-costs")
        direction=(ROOT/"skills/bytutti-art-direction/SKILL.md").read_text(encoding="utf-8")
        en=(ROOT/"README.md").read_text(encoding="utf-8")
        es=(ROOT/"README.es.md").read_text(encoding="utf-8")
        for name in skills:
            with self.subTest(skill=name):
                key="bytutti-"+name
                path=ROOT/"skills"/key
                self.assertTrue((path/"SKILL.md").is_file())
                self.assertEqual(len(list((path/"references").glob("*.md"))),1)
                self.assertIn(key,direction)
                for doc in (en,es):
                    self.assertIn("skills/"+key+"/SKILL.md",doc)

    def test_acceptance_cases_and_document_links(self):
        import re
        cases=(ROOT/"tests/acceptance-cases.md").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"^\| A(\d{2}) \|",cases,re.M),[f"{n:02}" for n in range(1,19)])
        for path in (ROOT/"README.md",ROOT/"README.es.md",ROOT/"docs/workflows.md"):
            for link in re.findall(r"\]\(([^)]+)\)",path.read_text(encoding="utf-8")):
                link = link.split('#', 1)[0]
                if link and "://" not in link and not link.startswith("#"):
                    self.assertTrue((path.parent/link).is_file(),f"{path}: {link}")

    def test_cli_all_modules(self):
        with tempfile.TemporaryDirectory() as d:
            png=Path(d)/"sample.png"
            Image.new("RGBA",(2,2),(0,0,0,0)).save(png)
            svg=Path(d)/"sample.svg"
            svg.write_text('<svg width="10mm" height="10mm" viewBox="0 0 10 10"><rect width="10" height="10"/></svg>')
            cmds={
                "image_inspector":[str(png)],
                "alpha_checker":[str(png)],
                "design_compare":[str(png),str(png)],
                "svg_validator":[str(svg)],
                "print_calculator":["--width-cm","2","--height-cm","2"],
                "material_optimizer":["--roll-width","50","--piece-width","20","--piece-height","22","--quantity","2"],
                "cost_calculator":["--quantity","2","--materials","100"],
                "skill_validator":[],
            }
            for module,args in cmds.items():
                with self.subTest(module=module):
                    result=subprocess.run([sys.executable,"-m","tools."+module,*args],cwd=ROOT,capture_output=True,text=True)
                    self.assertEqual(result.returncode,0,result.stderr)
                    self.assertIsInstance(json.loads(result.stdout),dict)

    def test_cli_json_and_error(self):
        command=[sys.executable,"-m","tools.print_calculator"]
        r=subprocess.run(command+["--width-cm","22","--height-cm","14"],cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(json.loads(r.stdout)["minimum_pixels"],[2599,1654])
        r=subprocess.run(command+["--width-cm","-1","--height-cm","14"],cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(r.returncode,2)


if __name__=="__main__":
    unittest.main()
