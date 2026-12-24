import unittest
from pathlib import Path
import importlib.util
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("capture_provenance",ROOT/"scripts/capture_provenance.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class ProvenanceTests(unittest.TestCase):
    def test_bom_refs_and_actual_runtime_version(self):
        x=m.bom([{"name":"PyYAML","version":"6.0.5","role":"runtime","license":"MIT"}],
                {"sha256":"0"*64},
                [{"parent":"pip","components":[{"name":"demo","version":"1","license_review":"pending"}]}],"0.2.6",True)
        self.assertEqual(x["dependencies"][0]["dependsOn"],["pypi:PyYAML@6.0.5"])
        refs=[c["bom-ref"] for c in x["components"]]
        self.assertEqual(len(refs),len(set(refs)))
        self.assertIn("vendored:pip:demo@1",refs)
        self.assertIn("embedded:libyaml@0.2.6",refs)
        self.assertEqual(x["dependencies"][1]["dependsOn"],["embedded:libyaml@0.2.6"])
    def test_lock_requires_verified_hashes(self):
        text=(ROOT/"provenance/ci-lock.txt").read_text()
        self.assertEqual(text.count("--hash=sha256:"),5)
        self.assertIn("pip==26.3.1",text)
        self.assertIn("setuptools==84.2.1",text)
        self.assertIn("PyYAML==6.0.5",text)
    def test_workflow_fail_closed(self):
        import yaml
        w=(ROOT/".github/workflows/ci.yml").read_text()
        parsed=yaml.safe_load(w)
        self.assertIn("test",parsed["jobs"])
        self.assertIn("--require-hashes",w)
        self.assertIn("cmp ",w)
        self.assertIn("--no-build-isolation",w)
        self.assertIn("--profile ci",w)
        self.assertIn("pip check",w)

    def test_entry_points_reject_collision(self):
        m.validate_entry_points(b"[console_scripts]\ncheddarseal = cheddarseal.cli:main\n")
        bad = (
            b"[console_scripts]\nskilllint = cheddarseal.cli:main\n",
            b"[console_scripts]\ncheddarseal = skilllint.cli:main\n",
            b"[console_scripts]\ncheddarseal = cheddarseal.cli:main\nskilllint = cheddarseal.cli:main\n",
            b"[console_scripts]\ncheddarseal = cheddarseal.cli:main\n[other]\nextra = cheddarseal.cli:main\n",
        )
        for payload in bad:
            with self.assertRaises(ValueError):
                m.validate_entry_points(payload)

    def test_wheel_entry_allowlist_rejects_extra_missing_duplicate(self):
        expected=sorted(m.OWN_WHEEL_ENTRIES)
        m.validate_wheel_names(expected)
        for wrong in (expected+["cheddarseal/extra.py"],expected+["skilllint/__init__.py"],expected[:-1],expected+[expected[0]],expected+["other.dist-info/METADATA"]):
            with self.assertRaises(ValueError):m.validate_wheel_names(wrong)
