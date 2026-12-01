import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.check import ROOT, check, render_role


DEPLOYMENT = ROOT / "deployments/makako.toml"
MANIFEST = (ROOT / "ecorp.toml").read_text()
BASE = MANIFEST.split("[[roles]]")[0]
LEGACY = (BASE + "[[projects]]" + MANIFEST.split("[[projects]]", 1)[1]).replace(
    ', "copywriter"', "").replace(', "ecorp-knowledge"', "")
COMMUNICATIONS = MANIFEST.split("[[projects]]")[0].replace("enabled = false", "enabled = true")


def linked_project(name, enabled=True):
    return f"""
[[projects]]
id = "{name}"
category = "operations"
owner = "E-Corp"
accountable_role = "communications-lead"
enabled = {str(enabled).lower()}
"""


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
        root, binding = self.fixtures()
        for before, after, error in [
            ('profile = "pm-c0"', 'profile = "pm-infra"', "Duplicate"),
            ('id = "infra"', 'id = "../escape"', "Invalid identifier"),
            ('enabled = false', 'enabled = "false"', "Invalid enabled"),
        ]:
            with self.subTest(error=error):
                (root / "ecorp.toml").write_text(MANIFEST.replace(before, after))
                with self.assertRaisesRegex(ValueError, error):
                    check(root, binding)
        (root / "ecorp.toml").write_text(MANIFEST)
        (root / "projects/c0.md").write_text("# Empty mandate")
        with self.assertRaisesRegex(ValueError, "Missing Objective"):
            check(root, binding)

    def fixtures(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        for directory in ("departments", "projects", "profiles", "skills"):
            shutil.copytree(ROOT / directory, root / directory)
        binding = root / "deployment.toml"
        binding.write_text(DEPLOYMENT.read_text().split("[knowledge]")[0])
        return root, binding

    def test_legacy_and_project_free_organizations(self):
        root, binding = self.fixtures()
        manifest = root / "ecorp.toml"
        manifest.write_text(LEGACY)
        target, org = check(root, binding)
        self.assertNotIn("knowledge", target)
        infra = render_role(root, binding, org, "infra")
        self.assertIn("Profile: pm-infra · Owner: E-Corp", infra)
        self.assertIn((root / "projects/infra.md").read_text().strip(), infra)
        for content in (BASE, BASE + "projects = []\n", COMMUNICATIONS):
            manifest.write_text(content)
            _, org = check(root, binding)
            self.assertIn("Kabutojira", render_role(root, binding, org, "ceo"))
        rendered = render_role(root, binding, org, "communications-lead")
        self.assertIn("# Communications Lead", rendered)
        self.assertIn("# Communications department charter", rendered)

    def test_unstaffed_and_disabled_roles(self):
        root, binding = self.fixtures()
        manifest = root / "ecorp.toml"
        manifest.write_text(COMMUNICATIONS.replace('profile = "communications-lead"\n', ""))
        _, org = check(root, binding)
        self.assertIn("Profile: unstaffed", render_role(root, binding, org, "communications-lead"))
        manifest.write_text(MANIFEST)
        _, org = check(root, binding)
        with self.assertRaisesRegex(ValueError, "Unknown or disabled"):
            render_role(root, binding, org, "communications-lead")

    def test_project_aliases_render_the_complete_holder_in_id_order(self):
        root, binding = self.fixtures()
        for name in ("alpha", "zeta", "disabled"):
            body = (root / "projects/infra.md").read_text()
            (root / f"projects/{name}.md").write_text(f"# Project {name}\n{body}")
        (root / "ecorp.toml").write_text(COMMUNICATIONS + linked_project("zeta")
                                       + linked_project("disabled", enabled=False)
                                       + linked_project("alpha").replace('owner = "E-Corp"',
                                                                         'owner = "External owner"'))
        _, org = check(root, binding)
        section = render_role(root, binding, org, "communications-lead")
        self.assertEqual(render_role(root, binding, org, "alpha"), section)
        self.assertEqual(render_role(root, binding, org, "zeta"), section)
        self.assertIn("Project: alpha · Owner: External owner", section)
        self.assertLess(section.index("# Project alpha"), section.index("# Project zeta"))
        self.assertNotIn("# Project disabled", section)
        with self.assertRaisesRegex(ValueError, "Unknown or disabled"):
            render_role(root, binding, org, "disabled")

    def test_role_references_and_paths_must_be_valid_even_before_activation(self):
        root, binding = self.fixtures()
        manifest = root / "ecorp.toml"
        linked = linked_project("infra")
        for source, error in (
            (COMMUNICATIONS + linked.replace("communications-lead", "missing"), "Unknown accountable"),
            (COMMUNICATIONS.replace('profile = "communications-lead"\n', "") + linked, "Unstaffed"),
            (COMMUNICATIONS.replace("enabled = true", "enabled = false") + linked, "requires enabled"),
            (COMMUNICATIONS + linked + 'profile = "pm-infra"\n', "Expected profile and role"),
            (COMMUNICATIONS + linked.replace('id = "infra"', 'id = "communications-lead"'), "Duplicate"),
            (MANIFEST.replace('profile = "communications-lead"', 'profile = "pm-infra"'), "Duplicate"),
            (MANIFEST.replace('profile = "communications-lead"', 'profile = "stefanof"'), "human owner"),
            (MANIFEST.replace('id = "communications-lead"', 'id = "ceo"'), "Reserved"),
            (COMMUNICATIONS.replace("departments/communications.md", "../outside.md"), "outside checkout"),
            (COMMUNICATIONS.replace("departments/communications.md", "/outside.md"), "relative checkout"),
        ):
            with self.subTest(error=error):
                manifest.write_text(source)
                with self.assertRaisesRegex(ValueError, error):
                    check(root, binding)
        manifest.write_text(COMMUNICATIONS)
        charter = root / "departments/communications.md"
        original = charter.read_text()
        charter.write_text(original.replace("- Required capabilities", "- Capabilities"))
        with self.assertRaisesRegex(ValueError, "Missing Required capabilities"):
            check(root, binding)
        charter.unlink()
        charter.symlink_to(ROOT / "departments/communications.md")
        with self.assertRaisesRegex(ValueError, "outside checkout"):
            check(root, binding)

    def test_knowledge_binding_validation(self):
        root, binding = self.fixtures()
        (root / "ecorp.toml").write_text(BASE)
        observed = DEPLOYMENT.read_text()
        space = "b9c9ae80-6630-42e5-b57f-ba95230d5e0c"
        binding.write_text(observed)
        self.assertNotIn("mcp_server", check(root, binding)[0]["knowledge"])
        configured = observed + 'mcp_server = "c0_Makako"\n[knowledge.spaces]\n'
        binding.write_text(configured + f'communications-pilot = "{space}"\n')
        self.assertEqual(check(root, binding)[0]["knowledge"]["spaces"]["communications-pilot"], space)
        for source, error in (
            (observed.replace("https://", "http://"), "HTTPS URL"),
            (observed.replace("https://", "https://user:pass@"), "without credentials"),
            (observed.replace('/mcp"', '/mcp?token=secret"'), "HTTPS URL"),
            (observed.replace("c0.makako.sf.nethserver.net/mcp", "%zz/mcp"), "HTTPS URL"),
            (observed.replace("c0.makako", "c0.ma|kako"), "HTTPS URL"),
            (observed.replace('/oauth"', '/oauth%GG"'), "HTTPS URL"),
            (observed.replace('/oauth"', '/oa<uth"'), "HTTPS URL"),
            (configured + 'department = "not-a-uuid"\n', "Invalid knowledge space UUID"),
            (configured + f'one = "{space}"\ntwo = "{space.upper()}"\n', "Duplicate"),
            (configured + f'Bad = "{space}"\n', "Invalid identifier"),
        ):
            with self.subTest(error=error):
                binding.write_text(source)
                with self.assertRaisesRegex(ValueError, error):
                    check(root, binding)
