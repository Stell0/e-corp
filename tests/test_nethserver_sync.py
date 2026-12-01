import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.check import check_imported_skill
from scripts.sync_nethserver import UPSTREAM, VENDOR, bundle_digest, git, sync, validate_discovery


class SyncTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "ecorp"
        self.upstream = Path(temp.name) / "source"
        self.name = "nethserver-pr"
        self.skill = self.upstream / "skills" / self.name
        self.skill.mkdir(parents=True)
        self.native = self.root / "skills/native"
        self.native.mkdir(parents=True)
        self.native.joinpath("SKILL.md").write_text("Local skill")
        (self.root / VENDOR).mkdir(parents=True)
        (self.root / VENDOR / "SOURCE").write_text(UPSTREAM)
        (self.root / "ecorp.toml").write_text('skills = ["native"]\nnethserver_skills = ["nethserver-pr"]\n')
        (self.upstream / "LICENSE").write_text("Fixture license")
        (self.skill / "SKILL.md").write_text("---\nname: nethserver-pr\ndescription: Help.\nmodel: small\n---\nBody")
        (self.skill / "references").mkdir()
        self.reference = self.skill / "references/topic.md"
        self.reference.write_text("Old")
        git(self.upstream, "init", "-q", "-b", "main")
        self.commit()

    def commit(self):
        git(self.upstream, "add", "-A")
        git(self.upstream, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "-c", "commit.gpgSign=false", "commit", "-qm", "test: update upstream fixture")

    def refresh(self):
        sync(self.root, self.upstream)

    def test_import_update_removal_license_and_unchanged_revision(self):
        self.refresh()
        stamp = self.root / VENDOR / "REVISION"
        installed = self.root / "skills" / self.name
        self.assertEqual(stamp.read_bytes(), git(self.upstream, "rev-parse", "HEAD"))
        self.assertEqual((installed / "references/topic.md").read_text(), "Old")
        initial = stamp.read_bytes()
        (self.upstream / "README.md").write_text("Unrelated")
        self.commit()
        self.refresh()
        self.assertEqual(stamp.read_bytes(), initial)
        self.reference.unlink()
        (self.skill / "helper").write_text("Fixture")
        (self.skill / "helper").chmod(0o755)
        self.commit()
        self.refresh()
        self.assertFalse((installed / "references/topic.md").exists())
        self.assertTrue(os.access(installed / "helper", os.X_OK))
        self.assertEqual(stamp.read_bytes(), git(self.upstream, "rev-parse", "HEAD"))
        (self.upstream / "LICENSE").write_text("Changed")
        self.commit()
        self.refresh()
        self.assertEqual((self.root / VENDOR / "LICENSE").read_text(), "Changed")
        self.refresh()
        self.assertEqual((self.native / "SKILL.md").read_text(), "Local skill")

    def test_missing_skill_and_upstream_link_preserve_bundle(self):
        self.refresh()
        digest = bundle_digest(self.root, [self.name])
        stamp = self.root / VENDOR / "REVISION"
        old = stamp.read_bytes()
        (self.skill / "escape").symlink_to("/etc/passwd")
        self.commit()
        with self.assertRaisesRegex(ValueError, "ordinary upstream file"):
            self.refresh()
        (self.skill / "escape").unlink()
        (self.skill / "SKILL.md").unlink()
        self.commit()
        with self.assertRaises(FileNotFoundError):
            self.refresh()
        self.assertEqual(bundle_digest(self.root, [self.name]), digest)
        self.assertEqual(stamp.read_bytes(), old)

    def test_git_ignored_import_requires_review(self):
        git(self.root, "init", "-q")
        (self.root / ".gitignore").write_text("*.fixture\n")
        (self.skill / "example.fixture").write_text("Included upstream")
        self.commit()
        with self.assertRaisesRegex(ValueError, "omit imported files"):
            self.refresh()
        self.assertFalse((self.root / VENDOR / "REVISION").exists())

    def test_rejects_collisions_and_preserves_local_edits(self):
        target = self.root / "skills" / self.name
        target.mkdir()
        with self.assertRaisesRegex(ValueError, "collides"):
            self.refresh()
        target.rmdir()
        self.refresh()
        (target / "new-local-file").write_text("Local edit")
        with self.assertRaisesRegex(ValueError, "differs"):
            self.refresh()
        (self.root / "ecorp.toml").write_text('skills = ["native"]\nnethserver_skills = ["native"]')
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.refresh()

    def test_preserves_restricted_files_and_directories(self):
        self.refresh()
        installed = self.root / "skills" / self.name
        self.reference.write_text("New")
        self.commit()
        for path, mode in [(installed, 0o700), (installed / "references/topic.md", 0o600)]:
            previous = path.stat().st_mode
            path.chmod(mode)
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "Local permissions"):
                self.refresh()
            self.assertEqual((installed / "references/topic.md").read_text(), "Old")
            self.assertEqual(path.stat().st_mode & 0o777, mode)
            path.chmod(previous)

    def test_interrupted_install_restores_previous_content(self):
        self.refresh()
        initial = (self.root / VENDOR / "REVISION").read_bytes()
        self.reference.write_text("New")
        self.commit()
        rename = Path.rename

        def fail_license(path, target):
            if target == self.root / VENDOR / "LICENSE" and "previous" not in path.parts:
                raise OSError("interrupted")
            return rename(path, target)

        with patch.object(Path, "rename", fail_license), self.assertRaisesRegex(OSError, "interrupted"):
            self.refresh()
        self.assertEqual((self.root / "skills" / self.name / "references/topic.md").read_text(), "Old")
        self.assertEqual((self.root / VENDOR / "REVISION").read_bytes(), initial)
        self.refresh()

    def test_checks_linux_discovery_and_parses_description(self):
        def skill(description, platforms):
            return (f"---\nname: {self.name}\ndescription: {description}\n"
                    f"platforms: {platforms}\n---\nBody")

        for description, platforms in [("null", "linux"), ("Description", "[darwin]"), ("[broken", "linux")]:
            with self.subTest(description=description, platforms=platforms), self.assertRaises(ValueError):
                validate_discovery(self.name, skill(description, platforms))
        validate_discovery(self.name, skill("Runs here", "[linux, darwin]"))

    def test_rejects_duplicate_and_missing_discovery_fields(self):
        for header in ("name: nethserver-pr\nname: other\ndescription: valid",
                       "name: nethserver-pr\ndescription: ", "name: other\ndescription: text"):
            with self.subTest(header=header), self.assertRaisesRegex(ValueError, "front matter"):
                check_imported_skill(self.name, f"---\n{header}\n---\nBody")
