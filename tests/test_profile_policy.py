from contextlib import redirect_stdout, redirect_stderr
from importlib.util import find_spec
from io import StringIO
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import profile_policy
from scripts.check import ROOT
from scripts.profile_policy import (BEGIN, END, replace, require_context, snapshot, update_config,
                                    update_role, verify_skill_origin)


class ProfilePolicyTests(unittest.TestCase):
    def test_requires_the_selected_unprivileged_profile_home(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            home = root / "profiles/communications-lead"
            home.mkdir(parents=True)
            require_context(root, str(root), 10000, "default", root)
            require_context(home, str(home), 10000, "communications-lead", root)
            for runtime_home, uid, profile in (
                (None, 10000, "communications-lead"),
                (str(home/"sibling"), 10000, "communications-lead"),
                (str(home), 0, "communications-lead"),
                (str(home), 10000, "pm-infra"),
                (str(home), 10000, "default"),
            ):
                with self.subTest(runtime_home=runtime_home, uid=uid, profile=profile):
                    with self.assertRaises(ValueError):
                        require_context(home, runtime_home, uid, profile, root)

    def test_role_adoption_is_repeatable_and_keeps_unmanaged_text(self):
        original = b"Original role\n\n"
        block = BEGIN + b"\nRole\n" + END + b"\n"
        adopted = update_role(original, block)
        self.assertTrue(adopted.startswith(original))
        self.assertEqual(update_role(adopted, block), adopted)
        surrounding = adopted + b"\nOther instruction\n"
        replacement = block.replace(b"Role", b"Updated role")
        self.assertEqual(update_role(surrounding, replacement), surrounding.replace(block, replacement))

    def test_refuses_unmatched_duplicate_or_inline_markers(self):
        for malformed in (BEGIN, END + b"\n" + BEGIN, BEGIN + b"\n" + BEGIN + b"\n" + END,
                          b"Text " + BEGIN + b"\n" + END):
            with self.subTest(malformed=malformed), self.assertRaises(ValueError):
                update_role(malformed, b"replacement")

    def test_existing_role_origin_requires_the_exact_prior_release(self):
        soul = (BEGIN + b"\nApproved organizational checkout: /releases/old\n" + END + b"\n")
        verify_skill_origin(soul, "/releases/new/skills", "/releases/old/skills")
        for prior in (None, "/releases/other/skills", "/releases/old/../old/skills",
                      "/releases/new/skills"):
            with self.subTest(prior=prior), self.assertRaises(ValueError):
                verify_skill_origin(soul, "/releases/new/skills", prior)

    def test_changed_preimage_is_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            path = base / "config.yaml"
            path.write_bytes(b"first")
            path.chmod(0o600)
            prior = snapshot(path)
            path.write_bytes(b"concurrent write")
            with self.assertRaisesRegex(ValueError, "changed after preview"):
                replace(path, prior, b"replacement")
            self.assertEqual(path.read_bytes(), b"concurrent write")
            replace(path, snapshot(path), b"replacement")
            self.assertEqual(path.read_bytes(), b"replacement")
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            link = base / "link"
            os.symlink(path, link)
            with self.assertRaises(OSError):
                snapshot(link)


@unittest.skipUnless(find_spec("hermes_yaml"), "installed Hermes YAML module unavailable")
class SkillRegistrationTests(unittest.TestCase):
    def test_replaces_in_place_and_replays_with_unrelated_entries_and_comments(self):
        from hermes_yaml import safe_load

        content = (b"# Keep this file comment\nmodel: preserved\nskills:\n  external_dirs:\n"
                   b"    - /local/a # first\n    - /old/skills # managed\n    - /local/b\n"
                   b"  other: preserved\n")
        planned = update_config(content, "/new/skills", "/old/skills")
        self.assertIn(b"# Keep this file comment", planned)
        self.assertIn(b"# managed", planned)
        self.assertEqual(safe_load(planned), {
            "model": "preserved",
            "skills": {"external_dirs": ["/local/a", "/new/skills", "/local/b"],
                       "other": "preserved"},
        })
        self.assertEqual(update_config(planned, "/new/skills", "/old/skills"), planned)
        self.assertEqual(update_config(planned, "/new/skills"), planned)
        self.assertEqual(safe_load(update_config(b"model: preserved\n", "/new/skills")),
                         {"model": "preserved", "skills": {"external_dirs": ["/new/skills"]}})

    def test_rejects_duplicate_conflicting_or_unowned_origins(self):
        for paths in ("[/old/skills, /old/skills]", "[/new/skills, /new/skills]",
                      "[/old/skills, /new/skills]", "[/unrelated]", "[/old/../old/skills, /old/skills]"):
            with self.subTest(paths=paths), self.assertRaises(ValueError):
                update_config(f"skills: {{external_dirs: {paths}}}\n".encode(),
                              "/new/skills", "/old/skills")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            shadow = root / "department/another-name"
            shadow.mkdir(parents=True)
            (shadow / "SKILL.md").write_text("---\nname: ecorp-bootstrap\n---\nConflict\n")
            with self.assertRaisesRegex(ValueError, "Conflicting or unverified"):
                update_config(f"skills: {{external_dirs: [{temp}]}}\n".encode(),
                              "/new/skills", managed_skills=["ecorp-bootstrap"])

    def test_expands_aliases_using_the_hermes_profile_home(self):
        with tempfile.TemporaryDirectory() as temp:
            previous = f"{temp}/prior/skills"
            with patch.dict(os.environ, {"HERMES_HOME": temp, "PRIOR": f"{temp}/prior"}):
                for alias in ("prior/skills", "${PRIOR}/skills"):
                    with self.subTest(alias=alias), self.assertRaisesRegex(ValueError, "Conflicting alias"):
                        current = f'skills: {{external_dirs: ["{previous}", "{alias}"]}}\n'
                        update_config(current.encode(), "/new/skills", previous)

    def test_cli_preview_apply_resume_and_noop(self):
        if not find_spec("hermes_constants"):
            self.skipTest("installed Hermes home resolver unavailable")
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            old = home / "prior"
            soul, config = home / "SOUL.md", home / "config.yaml"
            initial_soul = (f"Original role\n\n<!-- BEGIN E-CORP -->\n"
                            f"Approved organizational checkout: {old}\n"
                            "<!-- END E-CORP -->\n").encode()
            initial_config = f"skills: {{external_dirs: [/local, {old}/skills]}}\n".encode()
            soul.write_bytes(initial_soul)
            config.write_bytes(initial_config)
            args = ["profile_policy", str(ROOT / "deployments/makako.toml"), "--role", "ceo",
                    "--home", str(home), "--previous-skills-dir", str(old / "skills")]

            def invoke(*flags):
                output = StringIO()
                with patch("sys.argv", [*args, *flags]), redirect_stdout(output):
                    profile_policy.main()
                return output.getvalue()

            sibling = home / "profiles/not-the-ceo"
            sibling.mkdir(parents=True)
            (sibling / "config.yaml").write_bytes(initial_config)
            (sibling / "SOUL.md").write_bytes(initial_soul)
            with patch.dict(os.environ, {"HERMES_HOME": str(sibling)}):
                with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
                    invoke("--home", str(sibling), "--apply")
            self.assertEqual((sibling / "config.yaml").read_bytes(), initial_config)
            self.assertEqual((sibling / "SOUL.md").read_bytes(), initial_soul)

            with patch.dict(os.environ, {"HERMES_HOME": str(home)}):
                shadow = home / "other-skills/nethserver-pr"
                shadow.mkdir(parents=True)
                (shadow / "SKILL.md").write_bytes((ROOT / "skills/nethserver-pr/SKILL.md").read_bytes())
                conflicting = initial_config.replace(b"/local,", f"{shadow.parent},".encode())
                config.write_bytes(conflicting)
                with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
                    invoke("--apply")
                self.assertEqual(config.read_bytes(), conflicting)
                self.assertEqual(soul.read_bytes(), initial_soul)
                config.write_bytes(initial_config)
                for bad_metadata in ("text <!-- END E-CORP -->", "Approved organizational checkout: /other"):
                    section = (f"<!-- BEGIN E-CORP -->\nApproved organizational checkout: {ROOT}\n"
                               f"{bad_metadata}\n<!-- END E-CORP -->")
                    with patch.object(profile_policy, "render_role", return_value=section):
                        with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
                            invoke("--apply")
                    self.assertEqual(config.read_bytes(), initial_config)
                    self.assertEqual(soul.read_bytes(), initial_soul)
                self.assertEqual(invoke().count("managed change planned"), 2)
                self.assertEqual(config.read_bytes(), initial_config)
                self.assertEqual(soul.read_bytes(), initial_soul)

                def interrupt(path, before, result):
                    if path == soul:
                        raise OSError("interrupted")
                    replace(path, before, result)

                with patch.object(profile_policy, "replace", side_effect=interrupt):
                    with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
                        invoke("--apply")
                self.assertEqual(soul.read_bytes(), initial_soul)
                self.assertIn(str(ROOT / "skills").encode(), config.read_bytes())
                self.assertIn("SOUL.md: managed change verified", invoke("--apply"))
                self.assertEqual(invoke().count("already matches"), 2)
                self.assertIn(b"Original role", soul.read_bytes())
