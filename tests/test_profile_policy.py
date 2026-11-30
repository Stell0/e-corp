import os
from pathlib import Path
import tempfile
import unittest

from scripts.profile_policy import BEGIN, END, replace, require_context, snapshot, update_role


class ProfilePolicyTests(unittest.TestCase):
    def test_requires_the_selected_unprivileged_profile_home(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            require_context(home, str(home), 10000)
            for runtime_home, uid in ((None, 10000), (str(home/"sibling"), 10000), (str(home), 0)):
                with self.subTest(runtime_home=runtime_home, uid=uid), self.assertRaises(ValueError):
                    require_context(home, runtime_home, uid)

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
