import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.check import ROOT, check


class PreflightTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, "scripts/check.py", "deployments/makako.toml", *args],
            cwd=ROOT, capture_output=True, text=True,
        )

    def test_portfolio(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("disabled nethvoice", result.stdout)
        self.assertIn("plan     ns8-hermes-agent", result.stdout)

    def test_repeatable_role_sections(self):
        for selector in ("ceo", "infra", "c0", "ns8-hermes-agent"):
            with self.subTest(selector=selector):
                result = self.run_cli("--role", selector)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("<!-- BEGIN E-CORP -->", result.stdout)
                self.assertEqual(result.stdout, self.run_cli("--role", selector).stdout)

    def test_roles_bind_the_selected_installation(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "installation.toml"
            text = (ROOT / "deployments/makako.toml").read_text()
            path.write_text(text.replace("makako.sf.nethserver.net", "ns8.example.test"))
            result = subprocess.run(
                [sys.executable, "scripts/check.py", str(path), "--role", "ceo"],
                cwd=ROOT, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(f"Selected deployment binding: {path}", result.stdout)
            self.assertNotEqual(result.stdout, self.run_cli("--role", "ceo").stdout)

    def test_disabled_project_cannot_render(self):
        result = self.run_cli("--role", "nethvoice")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")

    def test_malformed_desired_state(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for directory in ("projects", "profiles", "skills"):
                shutil.copytree(ROOT / directory, root / directory)
            manifest = (ROOT / "ecorp.toml").read_text()
            binding = ROOT / "deployments/makako.toml"
            for before, after, error in [
                ('profile = "pm-c0"', 'profile = "pm-infra"', "Duplicate"),
                ('id = "infra"', 'id = "../escape"', "Invalid identifier"),
                ('enabled = false', 'enabled = "false"', "Invalid enabled"),
            ]:
                with self.subTest(error=error):
                    (root / "ecorp.toml").write_text(manifest.replace(before, after))
                    with self.assertRaisesRegex(ValueError, error):
                        check(root, binding)
            (root / "ecorp.toml").write_text(manifest)
            (root / "projects/c0.md").write_text("# Empty mandate")
            with self.assertRaisesRegex(ValueError, "Missing Objective"):
                check(root, binding)
