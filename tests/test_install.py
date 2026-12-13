import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from install import install

class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
    def test_existing_destination(self):
        builder=Mock()
        with self.assertRaises(ValueError):install(self.root,builder=builder)
        builder.assert_not_called()
    def test_offline_needs_wheel(self):
        with self.assertRaises(ValueError):install(self.root/"venv",wheelhouse=self.root)
    def test_install_invokes_no_shell(self):
        wheel=self.root/"dist.whl";wheel.write_bytes(b"mock")
        builder=Mock();run=Mock()
        path=install(self.root/"venv",wheel=wheel,vision=True,wheelhouse=self.root,builder=builder,run=run)
        self.assertTrue(path.name.startswith("bytutti"))
        self.assertIn("--no-index",run.call_args_list[0].args[0])
        self.assertTrue(run.call_args_list[0].args[0][-1].endswith("[vision]"))
        self.assertEqual(run.call_args_list[1].args[0][-1],"doctor")
        self.assertTrue(all(c.kwargs=={"check":True} for c in run.call_args_list))
