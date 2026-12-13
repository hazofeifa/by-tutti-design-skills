import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch
from PIL import Image, ImageDraw
from tools.visual_inspector import composition, ocr, normalized_text
from tools.visual_review import prepare, schema, validate_suggestions, request_ai, style_notes

ROOT=Path(__file__).resolve().parents[1]
CASE=ROOT/"examples/evaluation/pouch-dtf.json"

class VisualTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"art.png"
        im=Image.new("RGBA",(100,80),(0,0,0,0))
        ImageDraw.Draw(im).rectangle((10,20,29,39),fill="#aa33cc")
        im.save(self.path)
        self.im=im
    def packet(self,refs=()):
        return prepare(json.loads(CASE.read_text(encoding="utf-8")),self.path,refs)
    def suggestions(self,p):
        return {"observations":{x["id"]:{"status":"PASS","evidence":"Synthetic evidence","correction":"Review"} for x in p["criteria"]},
                "directions":[dict(title="A",composition="Centered",palette="Lilac",typography="Script"),dict(title="B",composition="Asymmetric",palette="Lilac",typography="Sans")]}
    def test_exact_centroid_bbox(self):
        r=composition(self.im)
        self.assertEqual(r["bbox_xyxy"],[10,20,30,40])
        self.assertEqual(r["foreground_pixels"],400)
        self.assertEqual(r["coverage_percent"],5)
        self.assertEqual(r["centroid_normalized_xy"],[.2,.375])
        self.assertEqual(r["quadrant_foreground_percent"]["top_left"],100)
    def test_opaque_requires_background(self):
        im=Image.new("RGBA",(20,20),"white")
        self.assertEqual(composition(im)["status"],"BACKGROUND_REQUIRED")
        self.assertEqual(composition(im,"#ffffff")["status"],"NO_FOREGROUND")
    def test_background_difference(self):
        im=Image.new("RGBA",(20,20),"white")
        im.putpixel((2,3),(0,0,0,255))
        self.assertEqual(composition(im,"#ffffff")["foreground_pixels"],1)
    def test_transparent_rgb_ignored(self):
        im=Image.new("RGBA",(5,5),(255,0,0,0))
        self.assertEqual(composition(im)["status"],"NO_FOREGROUND")
    def test_alpha_threshold(self):
        im=Image.new("RGBA",(5,5),(255,0,0,15))
        self.assertEqual(composition(im)["status"],"NO_FOREGROUND")
        self.assertEqual(composition(im,alpha_min=15)["foreground_pixels"],25)
    def test_invalid_color_threshold(self):
        for args in [dict(background="white"),dict(tolerance=-1),dict(alpha_min=0)]:
            with self.assertRaises(ValueError):composition(self.im,**args)
    def test_ocr_unicode(self):
        self.assertEqual(normalized_text("Ai\u0301da  \n"),"Aída")
    @patch("tools.visual_inspector.shutil.which",return_value="/fake/tesseract")
    def test_ocr_exact_and_wrong(self,which):
        runner=Mock(return_value=SimpleNamespace(returncode=0,stdout="Aída\n".encode()))
        self.assertEqual(ocr(self.im,"Aída",runner=runner)["status"],"MATCH_CANDIDATE")
        self.assertEqual(ocr(self.im,"Aida",runner=runner)["status"],"MISMATCH_CANDIDATE")
        self.assertEqual(runner.call_args.args[0][1:3],["stdin","stdout"])
    @patch("tools.visual_inspector.shutil.which",return_value=None)
    def test_ocr_unavailable(self,which):
        self.assertEqual(ocr(self.im)["status"],"NOT_CHECKED")
    @patch("tools.visual_inspector.shutil.which",return_value="/fake/tesseract")
    def test_ocr_timeout(self,which):
        runner=Mock(side_effect=subprocess.TimeoutExpired("tesseract",40))
        self.assertEqual(ocr(self.im,runner=runner)["status"],"NOT_CHECKED")
    @patch("tools.visual_inspector.shutil.which",return_value="/fake/tesseract")
    def test_ocr_crop(self,which):
        runner=Mock(return_value=SimpleNamespace(returncode=0,stdout=b"Ada"))
        self.assertEqual(ocr(self.im,"Ada",runner=runner,box=[20,20,60,50])["ocr_box_xyxy"],[20,20,60,50])
        with self.assertRaises(ValueError):ocr(self.im,box=[0,0,101,80])
    def test_packet_reproducible(self):
        p,images=self.packet()
        self.assertEqual(p,self.packet()[0])
        self.assertEqual(len(images),2)
        for desc,raw in images:self.assertEqual(desc["sha256"],hashlib.sha256(raw).hexdigest())
        self.assertNotIn(str(self.path),json.dumps(p))
    def test_reference_fingerprint(self):
        self.assertNotEqual(self.packet()[0]["packet_fingerprint"],self.packet([self.path])[0]["packet_fingerprint"])
        with self.assertRaises(ValueError):self.packet([self.path]*4)
    def test_style_schema(self):
        self.assertIn("custom",style_notes("delicate",{"schema_version":1,"notes":"custom"}))
        with self.assertRaises(ValueError):style_notes("invalid")
    def test_schema_matches_criteria(self):
        p,_=self.packet()
        self.assertEqual(set(schema(p)["properties"]["observations"]["required"]),{c["id"] for c in p["criteria"]})
    def test_unverified_suggestions(self):
        p,_=self.packet()
        r=validate_suggestions(p,self.suggestions(p),"mock")
        self.assertEqual(r["suggestions"]["alpha"]["status"],"NOT_CHECKED")
        self.assertEqual(r["suggestions"]["reference"]["status"],"NOT_CHECKED")
        self.assertEqual(r["suggestions"]["composition"]["status"],"PASS")
        self.assertTrue(all(x["status"]=="NOT_CHECKED" for x in r["assessment_template"]["observations"].values()))
        self.assertFalse(r["production_approved"])
    def test_bad_suggestions(self):
        p,_=self.packet()
        s=self.suggestions(p);del s["observations"]["text"]
        with self.assertRaises(ValueError):validate_suggestions(p,s,"mock")
        s=self.suggestions(p);s["directions"][1]["composition"]="Centered"
        with self.assertRaises(ValueError):validate_suggestions(p,s,"mock")
    def test_consent_required(self):
        p,images=self.packet();client=Mock()
        with self.assertRaises(ValueError):request_ai(p,images,"model",client=client)
        client.responses.create.assert_not_called()
    def test_api_mock(self):
        p,images=self.packet();client=Mock()
        client.responses.create.return_value=SimpleNamespace(status="completed",output_text=json.dumps(self.suggestions(p)))
        r=request_ai(p,images,"model",send=True,client=client)
        self.assertEqual(r["status"],"AI_SUGGESTIONS_UNVERIFIED")
        args=client.responses.create.call_args.kwargs
        self.assertFalse(args["store"]);self.assertTrue(args["text"]["format"]["strict"])
        self.assertEqual(len([x for x in args["input"][0]["content"] if x["type"]=="input_image"]),2)
    def test_api_refusal(self):
        p,images=self.packet();client=Mock()
        client.responses.create.return_value=SimpleNamespace(status="incomplete",output_text="")
        with self.assertRaises(ValueError):request_ai(p,images,"model",send=True,client=client)
    def test_cli_export_and_no_overwrite(self):
        folder=Path(self.tmp.name)/"previews"
        args=[sys.executable,"-m","tools.visual_review","packet",str(CASE),str(self.path),"--preview-dir",str(folder)]
        p=subprocess.run(args,cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(len(list(folder.glob("*.png"))),2)
        self.assertEqual(subprocess.run(args,cwd=ROOT,capture_output=True).returncode,2)
    def test_cli_import_fingerprint(self):
        p,_=self.packet()
        file=Path(self.tmp.name)/"result.json"
        data=dict(packet_fingerprint=p["packet_fingerprint"],suggestions=self.suggestions(p))
        file.write_text(json.dumps(data))
        args=[sys.executable,"-m","tools.visual_review","import",str(CASE),str(self.path),"--suggestions",str(file)]
        self.assertEqual(subprocess.run(args,cwd=ROOT,capture_output=True).returncode,0)
        data["packet_fingerprint"]="incorrect";file.write_text(json.dumps(data))
        self.assertEqual(subprocess.run(args,cwd=ROOT,capture_output=True).returncode,2)
