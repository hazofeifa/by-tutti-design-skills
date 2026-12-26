import base64
import copy
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from PIL import Image, ImageChops, ImageCms
from tools.creative_engine import creative_plan, validate, fit, merge, remote_generate, audit

ROOT=Path(__file__).resolve().parents[1]
CASES=ROOT/"examples/creative"
def case(name="pouch"):
    return json.loads((CASES/f"{name}.json").read_text(encoding="utf-8"))
def response(im):
    b=io.BytesIO();im.save(b,format="PNG")
    return SimpleNamespace(data=[SimpleNamespace(b64_json=base64.b64encode(b.getvalue()).decode())])

class CreativeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.original=self.root/"original.png";self.candidate=self.root/"candidate.png";self.output=self.root/"output.png"
        self.im=Image.new("RGBA",(100,80),(0,0,0,0))
        self.im.paste((90,40,130,255),(20,20,40,40))
        self.im.save(self.original)
        self.alt=self.im.copy();self.alt.paste((160,120,220,255),(20,20,40,40));self.alt.putpixel((1,1),(255,0,0,255));self.alt.save(self.candidate)
    def test_variants_distinct(self):
        p=creative_plan(case())
        self.assertEqual(len(p["variants"]),3)
        self.assertEqual(len({v["composition"] for v in p["variants"]}),3)
        self.assertTrue(all('"Ada"' in v["prompt"] for v in p["variants"]))
        self.assertEqual(p["target_pixels"],[2363,1477]);self.assertEqual(p["safe_margin_pixels"],36)
        self.assertFalse(p["production_approved"])
    def test_edit_only_one(self):
        p=creative_plan(case("revision"))
        self.assertEqual([v["id"] for v in p["variants"]],["edit"])
        self.assertIn("Cambiar únicamente",p["variants"][0]["prompt"])
        self.assertIn("revision",p["evaluation_case"]["profiles"])
    def test_invalid_operation_and_margin(self):
        for update in [dict(operation="bad"),dict(margin_cm=10),dict(ppi=True),dict(palette=["red"]),dict(width_cm=999,ppi=2400),dict(technique="laser-cut")]:
            c=case();c.update(update)
            with self.assertRaises(ValueError):validate(c)
    def test_exact_unicode(self):
        self.assertIn("Día feliz",creative_plan(case("mug"))["variants"][0]["prompt"])
    def test_reference_gate(self):
        c=case();c["reference_required"]=True;client=Mock()
        with self.assertRaises(ValueError):remote_generate(c,"hero",self.output,"model",send=True,client=client)
        client.images.generate.assert_not_called()
    def test_no_send(self):
        client=Mock()
        with self.assertRaises(ValueError):remote_generate(case(),"hero",self.output,"model",client=client)
        client.images.generate.assert_not_called()
    def test_provider_mock(self):
        client=Mock();client.images.generate.return_value=response(self.im)
        r=remote_generate(case(),"hero",self.output,"model",send=True,client=client)
        self.assertEqual(r["status"],"GENERATED_CANDIDATE");self.assertTrue(self.output.exists())
        self.assertFalse(r["production_approved"]);self.assertEqual(client.images.generate.call_args.kwargs["n"],1)
        self.assertEqual(client.images.generate.call_args.kwargs["size"],"1536x1024")
        self.assertEqual(client.images.generate.call_args.kwargs["background"],"transparent")
    def test_identity_remote_matches_local_plan(self):
        from tools.design_identity import plan
        client=Mock();client.images.generate.return_value=response(self.im)
        brief=case();preset="playful-personalization"
        remote_generate(brief,"hero",self.output,"model",send=True,client=client,identity_preset=preset)
        self.assertEqual(client.images.generate.call_args.kwargs["prompt"],plan(brief,preset=preset)["variants"][0]["prompt"])
    def test_identity_remote_requires_send(self):
        client=Mock()
        with self.assertRaises(ValueError):
            remote_generate(case(),"hero",self.output,"model",client=client,identity_preset="playful-personalization")
        client.images.generate.assert_not_called()
    def test_identity_remote_edit_unchanged(self):
        client=Mock();client.images.edit.return_value=response(self.alt)
        brief=case("revision")
        remote_generate(brief,"edit",self.output,"model",send=True,original=self.original,client=client,identity_preset="playful-personalization")
        self.assertEqual(client.images.edit.call_args.kwargs["prompt"],creative_plan(brief)["variants"][0]["prompt"])
    def test_provider_mask(self):
        client=Mock();client.images.edit.return_value=response(self.alt)
        remote_generate(case("revision"),"edit",self.output,"model",send=True,original=self.original,client=client)
        args=client.images.edit.call_args.kwargs
        mask=Image.open(io.BytesIO(args["mask"][1]))
        self.assertEqual(mask.getpixel((20,20))[3],0);self.assertEqual(mask.getpixel((40,40))[3],255)
    def test_uploads_strip_icc_and_local_outputs_preserve_it(self):
        profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
        self.im.save(self.original, icc_profile=profile)
        self.alt.save(self.candidate, icc_profile=profile)

        for brief, variant, image_args in (
            (case(), "hero", {"references": [self.original]}),
            (case("revision"), "edit", {"original": self.original}),
        ):
            with self.subTest(variant=variant):
                client = Mock()
                edit = client.images.edit
                edit.return_value = response(self.alt)
                remote_generate(brief, variant, self.root / f"{variant}.png", "model",
                                send=True, client=client, **image_args)
                edit.assert_called_once()
                with Image.open(io.BytesIO(edit.call_args.kwargs["image"][1])) as uploaded:
                    self.assertNotIn("icc_profile", uploaded.info)
                    self.assertEqual(uploaded.tobytes(), self.im.tobytes())

        fitted = self.root / "fitted.png"
        fit(case(), self.original, fitted)
        merge(case("revision"), self.original, self.candidate, self.output)
        for path in (fitted, self.output):
            with self.subTest(output=path.name), Image.open(path) as local:
                self.assertEqual(local.info.get("icc_profile"), profile)
    def test_malformed_result(self):
        client=Mock();client.images.generate.return_value=SimpleNamespace(data=[SimpleNamespace(b64_json="??")])
        with self.assertRaises(ValueError):remote_generate(case(),"hero",self.output,"model",send=True,client=client)
        self.assertFalse(self.output.exists())
    def test_fit_no_upscale(self):
        r=fit(case(),self.original,self.output)
        self.assertEqual(r["placed_pixels"],[100,80]);self.assertEqual(r["canvas_pixels"],[2363,1477])
        self.assertFalse(r["upscaled"])
        with Image.open(self.output) as im:self.assertEqual(im.getpixel((0,0))[3],0)
    def test_fit_allow_upscale(self):
        r=fit(case(),self.original,self.output,allow_upscale=True)
        self.assertTrue(r["upscaled"]);self.assertLessEqual(r["placed_pixels"][1],1477-72)
        self.assertAlmostEqual(r["placed_pixels"][0]/r["placed_pixels"][1],1.25,places=2)
    def test_fit_opaque_background(self):
        r=fit(case("mug"),self.original,self.output)
        with Image.open(self.output) as im:self.assertEqual(im.getpixel((0,0)),(255,255,255,255))
    def test_fit_no_overwrite(self):
        self.output.write_bytes(b"original")
        with self.assertRaises(FileExistsError):fit(case(),self.original,self.output)
        self.assertEqual(self.output.read_bytes(),b"original")
    def test_fit_no_edit(self):
        with self.assertRaises(ValueError):fit(case("revision"),self.original,self.output)
    def test_merge_preserves_outside(self):
        r=merge(case("revision"),self.original,self.candidate,self.output)
        self.assertEqual(r["changed_pixels_inside"],400);self.assertEqual(r["changed_pixels_outside"],0)
        with Image.open(self.output) as im:
            self.assertEqual(im.getpixel((1,1)),self.im.getpixel((1,1)))
            self.assertEqual(im.getpixel((20,20)),self.alt.getpixel((20,20)))
            for y in range(80):
                for x in range(100):
                    if not (20<=x<40 and 20<=y<40):self.assertEqual(im.getpixel((x,y)),self.im.getpixel((x,y)))
        self.assertTrue(r["change_touches_boundary"])
    def test_merge_no_change(self):
        with self.assertRaises(ValueError):merge(case("revision"),self.original,self.original,self.output)
        self.assertFalse(self.output.exists())
    def test_merge_dimensions(self):
        Image.new("RGBA",(50,50)).save(self.candidate)
        with self.assertRaises(ValueError):merge(case("revision"),self.original,self.candidate,self.output)
    def test_merge_bad_box(self):
        c=case("revision");c["allowed_box"]=[20,20,110,40]
        with self.assertRaises(ValueError):merge(c,self.original,self.candidate,self.output)
    def test_audit_native_resolution_blocked(self):
        r=audit(case(),self.original)
        self.assertEqual(r["status"],"BLOCKED");self.assertFalse(r["production_approved"])
    def test_audit_adjusted_still_review(self):
        fit(case(),self.original,self.output)
        r=audit(case(),self.output)
        self.assertEqual(r["margin_check"],"PASS")
        self.assertNotEqual(r["status"],"APPROVED")
        self.assertTrue(all(x["status"]=="NOT_CHECKED" for x in r["assessment_template"]["observations"].values()))
    def test_audit_margin_violation(self):
        c=case()
        im=Image.new("RGBA",(2363,1477),(0,0,0,0));im.putpixel((0,0),(255,0,0,255));im.save(self.output)
        r=audit(c,self.output)
        self.assertEqual(r["margin_check"],"FAIL");self.assertEqual(r["status"],"BLOCKED")
    def test_audit_edit_requires_original(self):
        with self.assertRaises(ValueError):audit(case("revision"),self.output)
    def test_cli(self):
        p=subprocess.run([sys.executable,"-m","tools.creative_engine","plan",str(CASES/"pouch.json")],cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(len(json.loads(p.stdout)["variants"]),3)
