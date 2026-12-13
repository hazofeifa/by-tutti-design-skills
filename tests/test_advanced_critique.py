import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image, ImageDraw
from tools.advanced_critique import inspect, template, assess, compare_reviews, validate_spec, validate_packet
from tools.design_evaluation import fingerprint

ROOT=Path(__file__).resolve().parents[1]

class CritiqueTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.spec=json.loads((ROOT/"examples/critique/contract.json").read_text(encoding="utf-8"))
        self.a=self.art("a.png",(0,25,49,74))
        self.b=self.art("b.png",(25,25,74,74))

    def art(self,name,box=None,size=(100,100),color=(0,0,0,0)):
        im=Image.new("RGBA",size,color)
        if box:ImageDraw.Draw(im).rectangle(box,fill=(80,40,130,255))
        path=self.root/name;im.save(path);return path

    def gates(self,packet):
        return {g["id"]:g["status"] for g in packet["digital_gates"]}

    def report(self,path,**kw):
        packet=inspect(self.spec,path,**kw)
        return assess(packet,template(packet),path,**kw)

    def test_measured_gates(self):
        a,b=inspect(self.spec,self.a),inspect(self.spec,self.b)
        self.assertEqual(self.gates(a)["safe_margin"],"FAIL")
        self.assertEqual(self.gates(a)["centroid_target"],"FAIL")
        self.assertTrue(all(x=="PASS" for x in self.gates(b).values()))
        self.assertEqual(b["metrics"]["coverage_percent"],25)
        self.assertEqual(b["sample_details"]["component_count"],1)
        self.assertFalse(b["production_approved"])

    def test_missing_manual_and_failed_digital(self):
        self.assertEqual(self.report(self.a)["status"],"BLOCKED")
        self.assertEqual(self.report(self.b)["status"],"REVIEW_REQUIRED")

    def test_report_complete_is_not_production_approval(self):
        p=inspect(self.spec,self.b);o=template(p)
        for r in o["observations"].values():r.update(status="PASS",evidence="Actual fictional fixture inspected")
        r=assess(p,o,self.b)
        self.assertEqual(r["status"],"REPORTED_REVIEW_COMPLETE")
        self.assertFalse(r["production_approved"])

    def test_comparison_and_quantitative_delta(self):
        r=compare_reviews(self.report(self.a),self.report(self.b))
        self.assertEqual(r["status"],"IMPROVEMENTS_REPORTED")
        self.assertEqual(r["measurement_deltas"]["centroid_normalized_xy"],[.25,0])
        self.assertEqual(compare_reviews(self.report(self.b),self.report(self.a))["status"],"REGRESSION_OR_TRADEOFF")

    def test_resolution_transparency_and_opaque_unknown(self):
        c=self.art("c.png",size=(60,40),color=(255,255,255,255))
        g=self.gates(inspect(self.spec,c))
        self.assertEqual(g["pixel_target"],"FAIL")
        self.assertEqual(g["aspect_ratio"],"FAIL")
        self.assertEqual(g["background_requirement"],"FAIL")
        self.assertEqual(g["safe_margin"],"NOT_CHECKED")
        self.assertEqual(self.gates(inspect(self.spec,self.art("empty.png")))["visible_artwork"],"FAIL")

    def test_protected_pixels(self):
        self.spec["allowed_box"]=[0,0,50,100]
        self.assertEqual(self.gates(inspect(self.spec,self.b))["protected_pixels"],"NOT_CHECKED")
        self.assertEqual(self.gates(inspect(self.spec,self.b,before=self.a))["protected_pixels"],"FAIL")
        self.assertEqual(self.gates(inspect(self.spec,self.a,before=self.a))["protected_pixels"],"PASS")
        self.spec["allowed_box"]=[0,0,101,100]
        with self.assertRaises(ValueError):inspect(self.spec,self.a)

    def test_stale_changed_and_tampered_packet(self):
        p=inspect(self.spec,self.a);o=template(p)
        with self.assertRaises(ValueError):assess(p,o,self.b)
        o["packet_fingerprint"]="stale"
        with self.assertRaises(ValueError):assess(p,o,self.a)
        p["digital_gates"].pop()
        p["packet_fingerprint"]=fingerprint({k:v for k,v in p.items() if k!="packet_fingerprint"})
        with self.assertRaises(ValueError):validate_packet(p)

    def test_manual_correction_and_location(self):
        p=inspect(self.spec,self.b);o=template(p)
        r=o["observations"]["visual_defects"]
        r.update(status="FAIL",evidence="Unwanted mark",location=[0,0,200,100])
        with self.assertRaises(ValueError):assess(p,o,self.b)
        r["location"]=[0,0,10,10]
        with self.assertRaises(ValueError):assess(p,o,self.b)
        r["correction"]="Remove the mark only"
        self.assertEqual(assess(p,o,self.b)["status"],"BLOCKED")

    def test_reference_required_and_bound(self):
        self.spec["case"]["profiles"].append("reference")
        p=inspect(self.spec,self.b);o=template(p)
        o["observations"]["reference"].update(status="PASS",evidence="Compared")
        with self.assertRaises(ValueError):assess(p,o,self.b)
        p=inspect(self.spec,self.b,reference=self.a)
        with self.assertRaises(ValueError):assess(p,template(p),self.b,reference=self.b)

    def test_ocr_never_passes_manual_text(self):
        self.spec["expected_text"]="Example"
        with patch("tools.advanced_critique.ocr",return_value={"status":"MATCH_CANDIDATE"}):
            p=inspect(self.spec,self.b,run_ocr=True)
        self.assertEqual(p["ocr"]["status"],"MATCH_CANDIDATE")
        self.assertEqual(template(p)["observations"]["text"]["status"],"NOT_CHECKED")

    def test_invalid_spec(self):
        for key,value in (("coverage_range_percent",[70,10]),("alpha_min",True),("style","unknown"),("min_margin_percent",float("nan")),("transparency",1)):
            s=copy.deepcopy(self.spec);s[key]=value
            with self.assertRaises(ValueError):validate_spec(s)

    def test_different_contract_or_reference_rejected(self):
        a=self.report(self.a,reference=self.a);b=self.report(self.b,reference=self.b)
        with self.assertRaises(ValueError):compare_reviews(a,b)
        self.spec["min_margin_percent"]=12
        with self.assertRaises(ValueError):compare_reviews(a,self.report(self.b,reference=self.a))
