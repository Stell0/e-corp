"""Refresh the reviewed NethServer skill bundle from upstream main."""

import fcntl
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile

from scripts.check import ROOT, check_imported_skill, load, nethserver_skills, require

UPSTREAM = "https://github.com/NethServer/agents.git"
VENDOR = Path("vendor/nethserver")


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args])


def validate_discovery(name, body):
    # Parse candidate metadata as data. Hermes skill_view may install declared
    # dependencies and render inline shell, so it belongs in post-review acceptance.
    try:
        import yaml
    except ImportError as error:
        raise ValueError("Install PyYAML to validate the upstream bundle") from error
    check_imported_skill(name, body)
    lines = body.splitlines()
    try:
        meta = yaml.safe_load("\n".join(lines[1:lines.index("---", 1)]))
    except yaml.YAMLError as error:
        raise ValueError(f"Invalid YAML metadata for {name}") from error
    require(isinstance(meta, dict) and meta.get("name") == name
            and isinstance(meta.get("description"), str) and meta["description"].strip(),
            f"Missing discovery metadata for {name}")
    platforms = meta.get("platforms")
    if platforms:
        values = platforms if isinstance(platforms, list) else [platforms]
        require(any(str(value).strip().lower() == "linux" for value in values),
                f"{name} cannot be loaded on Linux")


def fetch_bundle(stage, source, names):
    repo = stage / "upstream.git"
    subprocess.run(["git", "init", "--quiet", "--bare", repo], check=True)
    git(repo, "fetch", "--quiet", "--no-tags", "--depth=1", source, "refs/heads/main")
    revision = git(repo, "rev-parse", "--verify", "FETCH_HEAD^{commit}").decode().strip()
    selected = ["LICENSE", *(f"skills/{name}" for name in names)]
    entries = git(repo, "ls-tree", "-rz", revision, "--", *selected)
    for entry in entries.split(b"\0")[:-1]:
        info, raw_path = entry.split(b"\t", 1)
        mode, kind, oid = info.split()
        path = Path(os.fsdecode(raw_path))
        require(kind == b"blob" and mode in (b"100644", b"100755"),
                f"Expected an ordinary upstream file: {path}")
        require(not path.is_absolute() and all(not part.startswith(".") for part in path.parts),
                f"Unexpected upstream path: {path}")
        require(path.name != "SKILL.md" or path.parent.as_posix() in selected,
                f"Unexpected nested skill: {path}")
        destination = stage / (VENDOR / path if path == Path("LICENSE") else path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        permissions = 0o777 if mode == b"100755" else 0o666
        with os.fdopen(os.open(destination, os.O_CREAT | os.O_EXCL | os.O_WRONLY, permissions), "wb") as file:
            file.write(git(repo, "cat-file", "blob", oid))
    require((stage / VENDOR / "LICENSE").read_text().strip(), "Missing upstream license")
    for name in names:
        validate_discovery(name, (stage / "skills" / name / "SKILL.md").read_text())
    return revision


def bundle_digest(root, names):
    """Fingerprint relative names, executable bits and bytes, including removed references."""
    digest = hashlib.sha256()
    paths = [root / VENDOR / "LICENSE"]
    for name in names:
        directory = root / "skills" / name
        require(directory.is_dir() and not directory.is_symlink(), f"Missing bundle directory: {name}")
        paths.extend(directory.rglob("*"))
    for path in sorted(paths):
        require(not path.is_symlink(), f"Unexpected bundle symlink: {path}")
        if path.is_dir():
            continue
        require(path.is_file(), f"Missing bundle file: {path}")
        digest.update(os.fsencode(path.relative_to(root)) + b"\0")
        digest.update(b"x" if path.stat().st_mode & 0o111 else b"-")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def check_replacement_permissions(root, stage, paths):
    # Git records executability only. Keep local protection decisions with the
    # operator when replacing a tree staged under different ownership or ACLs.
    for directory in (root / "skills", root / VENDOR):
        require("system.posix_acl_default" not in os.listxattr(directory),
                f"Refresh in a disposable checkout without a default ACL on {directory}")
    for path in paths:
        previous = root / path
        entries = [previous]
        if previous.is_dir():
            entries.extend(previous.rglob("*"))
        for old in entries:
            new = stage / old.relative_to(root)
            if not old.exists() or not new.exists():
                continue
            before, after = old.stat(), new.stat()
            # A change in the upstream executable bit is part of the reviewed diff.
            mask = 0o7777 if old.is_dir() else 0o7666
            protected = (before.st_uid, before.st_gid, stat.S_IMODE(before.st_mode) & mask)
            candidate = (after.st_uid, after.st_gid, stat.S_IMODE(after.st_mode) & mask)
            acl_names = {"system.posix_acl_access", "system.posix_acl_default"}
            require(protected == candidate and not acl_names.intersection(os.listxattr(old)),
                    f"Local permissions on {old} differ from a fresh import; use a disposable checkout")


def install(root, stage, paths):
    # Rename within the same filesystem; restore replaced paths if any install step fails.
    backup = stage / "previous"
    installed = []
    saved = []
    try:
        for path in paths:
            if (root / path).exists():
                previous = backup / path
                previous.parent.mkdir(parents=True, exist_ok=True)
                (root / path).rename(previous)
                saved.append(path)
            (stage / path).rename(root / path)
            installed.append(path)
    except BaseException:
        for path in reversed(installed):
            (root / path).rename(stage / path)
        for path in reversed(saved):
            (backup / path).rename(root / path)
        raise


def check_git_ignores(root, stage):
    if not (root / ".git").exists():
        return
    files = [os.fsencode(path.relative_to(stage)) for path in (stage / "skills").rglob("*")
             if path.is_file()]
    ignored = subprocess.run(["git", "-C", root, "check-ignore", "-z", "--stdin"],
                             input=b"\0".join(files) + b"\0", stdout=subprocess.PIPE)
    require(ignored.returncode == 1, "Git could not verify that all imported files can be staged"
            if ignored.returncode else f"Git would omit imported files: {ignored.stdout!r}")


def sync(root, source=UPSTREAM):
    # Serialize maintenance runs without leaving a lock file in the release tree.
    lock = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return refresh(root, source)
    finally:
        os.close(lock)


def refresh(root, source):
    names = nethserver_skills(load(root / "ecorp.toml"))
    require(names, "No NethServer skills selected")
    for path in (root / "skills", root / VENDOR):
        require(path.resolve() == path and path.is_dir(), f"Expected checkout directory: {path}")
    require((root / VENDOR / "SOURCE").read_text().strip() == UPSTREAM, "Unexpected bundle source")
    paths = [*(Path("skills") / name for name in names), VENDOR / "LICENSE",
             VENDOR / "SHA256", VENDOR / "REVISION"]
    for path in paths:
        require(not (root / path).is_symlink(), f"Unexpected bundle symlink: {path}")
    stamp = root / VENDOR / "REVISION"
    previous_digest = None
    if stamp.exists():
        require(re.fullmatch(r"[a-f0-9]{40}", stamp.read_text().strip()), "Invalid bundle revision")
        previous_digest = (root / VENDOR / "SHA256").read_text().strip()
        require(previous_digest == bundle_digest(root, names),
                "Existing bundle differs from its recorded digest")
    else:
        require(not any((root / path).exists() for path in paths), "Existing path collides with first import")

    with tempfile.TemporaryDirectory(dir=root, prefix=".nethserver-sync-") as work:
        stage = Path(work)
        revision = fetch_bundle(stage, source, names)
        check_git_ignores(root, stage)
        digest = bundle_digest(stage, names)
        if digest == previous_digest:
            return "NethServer skills already match upstream."
        (stage / VENDOR / "REVISION").write_text(revision + "\n")
        (stage / VENDOR / "SHA256").write_text(digest + "\n")
        check_replacement_permissions(root, stage, paths)
        install(root, stage, paths)
        return f"Imported {len(names)} NethServer skills at {revision}."


if __name__ == "__main__":
    try:
        print(sync(ROOT))
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"NethServer sync failed: {error}")
