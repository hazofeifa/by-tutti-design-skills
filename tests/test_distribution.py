import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from tools._version import __version__
from tools.distribution import COMMANDS, EXPECTED, profile, resources, bundle, export_skills, doctor

ROOT=Path(__file__).resolve().parents[1]

class DistributionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
    def test_version_and_commands(self):
        self.assertEqual(__version__,"2.11.0")
        self.assertEqual(len(COMMANDS),18)
    def test_assets_and_license(self):
        files=resources(ROOT/"skills")
        self.assertEqual(len([k for k in files if k.endswith("SKILL.md")]),18)
        self.assertEqual(files["LICENSE"].decode("utf-8").strip().splitlines(), (ROOT/"LICENSE").read_text(encoding="utf-8").strip().splitlines())
        self.assertIn("agent-profile.json",files)
    def test_zip_manifest(self):
        path=self.base/"skills.zip";r=bundle(path)
        self.assertEqual(r["sha256"],hashlib.sha256(path.read_bytes()).hexdigest())
        with ZipFile(path) as z:
            m=json.loads(z.read("MANIFEST.json"))
            self.assertEqual(m["version"],__version__)
            self.assertEqual(m["skills"],18)
            self.assertEqual(set(m["files"]),set(z.namelist())-{"MANIFEST.json"})
            for name,sha in m["files"].items():self.assertEqual(sha,hashlib.sha256(z.read(name)).hexdigest())
    def test_bundle_reproducible(self):
        a=self.base/"a.zip";b=self.base/"b.zip"
        self.assertEqual(bundle(a)["sha256"],bundle(b)["sha256"])
    def test_individual_zips(self):
        directory=self.base/"individual";r=bundle(self.base/"full.zip",directory)
        self.assertEqual(set(r["individual_sha256"]),EXPECTED)
        for id in EXPECTED:
            with ZipFile(directory/(id+".zip")) as z:
                self.assertIn(id+"/SKILL.md",z.namelist())
                self.assertIn(id+"/LICENSE",z.namelist())
                self.assertTrue(all(k.startswith(id+"/") for k in z.namelist()))
    def test_no_overwrite(self):
        p=self.base/"full.zip";p.write_bytes(b"preserve")
        with self.assertRaises(ValueError):bundle(p)
        self.assertEqual(p.read_bytes(),b"preserve")
    def test_export(self):
        dest=self.base/"export";export_skills(dest)
        self.assertEqual(len(list((dest/"skills").glob("*/SKILL.md"))),18)
        with self.assertRaises(FileExistsError):export_skills(dest)
    def test_invalid_profile(self):
        src=json.loads((ROOT/"skills/agent-profile.json").read_text(encoding="utf-8"))
        for change in [dict(default_ppi=True),dict(remote_policy="always"),dict(final_skill="bytutti-creative-design"),dict(entry_skill=[])]:
            merged={**src,**change};p=self.base/"profile.json";p.write_text(json.dumps(merged))
            with self.assertRaises(ValueError):profile(ROOT/"skills",p)
    def test_profile_override(self):
        src=json.loads((ROOT/"skills/agent-profile.json").read_text(encoding="utf-8"));src["preferred_style"]="bold-graphic"
        p=self.base/"profile.json";p.write_text(json.dumps(src))
        self.assertEqual(profile(ROOT/"skills",p)["preferred_style"],"bold-graphic")
    def test_missing_skill(self):
        root=self.base/"skills";shutil.copytree(ROOT/"skills",root,ignore=shutil.ignore_patterns("__pycache__"))
        (root/"bytutti-art-direction"/"SKILL.md").unlink()
        with self.assertRaises(ValueError):resources(root)
    def test_doctor(self):
        self.assertEqual(doctor()["skills"]["status"],"PASS")
        self.assertEqual(doctor(self.base/"nonexistent")["skills"]["status"],"FAIL")
    def test_cli_dispatch(self):
        r=subprocess.run([sys.executable,"-m","tools.distribution","print","--width-cm","20","--height-cm","10"],cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(json.loads(r.stdout)["minimum_pixels"],[2363,1182])
    def test_cli_agent(self):
        r=subprocess.run([sys.executable,"-m","tools.distribution","agent"],cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(len(json.loads(r.stdout)["skills"]),18)
