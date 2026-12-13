import copy
import unittest
from pathlib import Path
from tools.design_identity import PRESETS, validate_profile, plan, audit, contrast
from tools.creative_engine import creative_plan
from tools.design_evaluation import load

ROOT=Path(__file__).resolve().parents[1]

class IdentityTests(unittest.TestCase):
    def setUp(self):
        self.brief=load(ROOT/"examples/creative/pouch.json")
        self.profile=copy.deepcopy(PRESETS["playful-personalization"])
        self.manifest={"schema_version":1,"profile_id":self.profile["id"],"items":[
            {"id":"page-1","palette":copy.deepcopy(self.profile["palette"]),
             "typography":copy.deepcopy(self.profile["typography"]),"exception":None}]}

    def test_all_six_profiles(self):
        self.assertEqual(len(PRESETS),6)
        for p in PRESETS.values(): self.assertEqual(validate_profile(p),p)

    def test_invalid_profile(self):
        for key,value in [("schema_version",True),("family","other"),("principles",[]),("palette",{}),("typography",[])]:
            p=copy.deepcopy(self.profile); p[key]=value
            with self.assertRaises(ValueError): validate_profile(p)

    def test_invalid_color(self):
        self.profile["palette"]["text"]="red"
        with self.assertRaises(ValueError): validate_profile(self.profile)

    def test_automatic_direction_and_explicit_palette(self):
        result=plan(self.brief)
        self.assertEqual(result["identity"]["profile"]["id"],"playful-personalization")
        self.assertEqual(result["identity"]["effective_palette"],self.brief["palette"])
        self.assertEqual(result["identity"]["palette_mode"],"explicit-brief")
        self.assertNotIn("suggested_palette_roles",result["variants"][0]["prompt"])
        self.assertFalse(result["production_approved"])

    def test_empty_palette(self):
        self.brief["palette"]=[]
        result=plan(self.brief)
        self.assertEqual(result["identity"]["palette_mode"],"suggested-profile")
        self.assertIn("suggested_palette_roles",result["variants"][0]["prompt"])

    def test_original_brief_and_distinct_variants(self):
        before=copy.deepcopy(self.brief)
        base=creative_plan(self.brief)
        result=plan(self.brief)
        self.assertEqual(self.brief,before)
        for k in ("brief_fingerprint","target_pixels","safe_margin_pixels","evaluation_case"):
            self.assertEqual(result[k],base[k])
        self.assertEqual(len({v["composition"] for v in result["variants"]}),3)
        for v,b in zip(result["variants"],base["variants"]): self.assertTrue(v["prompt"].startswith(b["prompt"]))

    def test_protected_edit(self):
        edit=load(ROOT/"examples/creative/revision.json")
        result=plan(edit,custom=self.profile)
        self.assertEqual(result.pop("identity")["status"],"NOT_APPLIED")
        self.assertEqual(result,creative_plan(edit))

    def test_family_conflict(self):
        with self.assertRaises(ValueError): plan(self.brief,preset="editorial-catalog")

    def test_fingerprint(self):
        self.assertEqual(plan(self.brief),plan(self.brief))
        self.assertNotEqual(plan(self.brief)["identity_plan_fingerprint"],plan(self.brief,preset="refined-minimal")["identity_plan_fingerprint"])

    def test_custom_is_not_mutated(self):
        before=copy.deepcopy(self.profile)
        result=plan(self.brief,custom=self.profile)
        result["identity"]["profile"]["palette"]["text"]="#FFFFFF"
        self.assertEqual(before,self.profile)

    def test_contrast(self):
        self.assertEqual(contrast("#000000","#FFFFFF"),21)
        self.assertEqual(contrast("#FFFFFF","#ffffff"),1)

    def test_collection_matching(self):
        report=audit(self.profile,self.manifest)
        self.assertEqual(report["status"],"DECLARATIONS_MATCH")
        self.assertFalse(report["production_approved"])

    def test_collection_mismatch(self):
        self.manifest["items"][0]["palette"]["accent"]="#000000"
        self.manifest["items"][0]["typography"]["body"]="serif"
        report=audit(self.profile,self.manifest)
        self.assertEqual(report["status"],"REVIEW_REQUIRED")
        self.assertEqual(report["items"][0]["differences"],["palette.accent","typography.body"])

    def test_exception_requires_review_even_when_matching(self):
        self.manifest["items"][0]["exception"]="Different product needs review"
        self.assertEqual(audit(self.profile,self.manifest)["status"],"REVIEW_REQUIRED")

    def test_duplicate_item(self):
        self.manifest["items"]*=2
        with self.assertRaises(ValueError): audit(self.profile,self.manifest)

    def test_other_families_and_botanical(self):
        for family,subject,preset in [("delicate","flores","delicate-botanical"),
            ("clean-catalog","bottle","editorial-catalog"),("bold-graphic","lettering","modern-typographic"),
            ("bold-graphic","party","bold-celebration")]:
            self.brief["style"]=family; self.brief["subject"]=subject
            self.assertEqual(plan(self.brief)["identity"]["profile"]["id"],preset)
