"""Preview or apply E-Corp role and skill registration in one verified Hermes home."""

import argparse
from io import StringIO
import os
from pathlib import Path
import stat
import tempfile

from scripts.check import ROOT, check, render_role, require


BEGIN = b"<!-- BEGIN E-CORP -->"
END = b"<!-- END E-CORP -->"


def update_role(current, section):
    lines = current.splitlines(keepends=True)
    if BEGIN not in current and END not in current:
        separator = b"\n" if current.endswith(b"\n") else b"\n\n"
        return current + (separator if current else b"") + section
    begin = [i for i, line in enumerate(lines) if line.rstrip(b"\r\n") == BEGIN]
    end = [i for i, line in enumerate(lines) if line.rstrip(b"\r\n") == END]
    require(len(begin) == len(end) == current.count(BEGIN) == current.count(END) == 1
            and begin[0] < end[0], "Malformed or repeated E-Corp role markers")
    return b"".join(lines[:begin[0]]) + section + b"".join(lines[end[0] + 1:])


def update_config(current, directory):
    from hermes_yaml import roundtrip_yaml, safe_load

    editor = roundtrip_yaml()
    parsed = editor.load(current)
    skills = parsed.setdefault("skills", {})
    paths = skills.setdefault("external_dirs", [])
    require(isinstance(paths, list) and all(isinstance(path, str) for path in paths),
            "Invalid external skill directory list")
    require(paths.count(directory) <= 1, "Repeated E-Corp skill directory")
    if directory in paths:
        return current

    original = safe_load(current)
    original_skills = original.get("skills", {})
    expected = {**original, "skills": {**original_skills, "external_dirs": [*paths, directory]}}
    skills["external_dirs"] = [*paths, directory]
    output = StringIO()
    editor.dump(parsed, output)
    result = output.getvalue().encode("utf-8")
    require(safe_load(result) == expected, "Config comparison detected an unrelated change")
    return result


def snapshot(path):
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        info = os.fstat(stream.fileno())
        require(stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid() and info.st_nlink == 1,
                "Unexpected profile file type or owner")
        require("system.posix_acl_access" not in os.listxattr(stream.fileno()),
                "Profile file has an extended access ACL")
        body = stream.read()
    return info, body


def identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_ctime_ns, info.st_mtime_ns)


def require_context(home, runtime_home, uid):
    require(uid != 0 and runtime_home == str(home) and home == home.resolve(strict=True),
            "Use the unprivileged user and resolved home of the selected Hermes profile")


def replace(path, before, result):
    info, original = before
    fd, filename = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary = Path(filename)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(result)
            stream.flush()
            os.fchown(stream.fileno(), -1, info.st_gid)
            os.fchmod(stream.fileno(), stat.S_IMODE(info.st_mode))
            os.fsync(stream.fileno())
        ready, _ = snapshot(temporary)
        require((ready.st_mode, ready.st_uid, ready.st_gid) == (info.st_mode, info.st_uid, info.st_gid),
                "Profile replacement metadata differs")
        now, current = snapshot(path)
        require(identity(now) == identity(info) and current == original,
                "Profile file changed after preview")
        os.replace(temporary, path)
        require(snapshot(path)[1] == result, "Profile file readback differs")
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deployment", type=Path)
    parser.add_argument("--role", required=True, help="ceo or an enabled project ID")
    parser.add_argument("--home", type=Path, required=True, help="verified absolute Hermes profile home")
    parser.add_argument("--apply", action="store_true", help="apply approved changes after preview")
    args = parser.parse_args()
    try:
        require_context(args.home, os.environ.get("HERMES_HOME"), os.geteuid())
        _, org = check(ROOT, args.deployment)
        section = (render_role(ROOT, args.deployment, org, args.role) + "\n").encode("utf-8")
        config, soul = args.home/"config.yaml", args.home/"SOUL.md"
        config_before, soul_before = snapshot(config), snapshot(soul)
        changes = (
            (config, config_before, update_config(config_before[1], str(ROOT/"skills"))),
            (soul, soul_before, update_role(soul_before[1], section)),
        )
    except Exception as error:
        parser.exit(1, f"Profile policy preflight stopped ({type(error).__name__}). No files written.\n")

    for path, before, result in changes:
        if result == before[1]:
            print(f"{path.name}: already matches")
        elif not args.apply:
            print(f"{path.name}: managed change planned")
        else:
            try:
                replace(path, before, result)
            except (OSError, ValueError) as error:
                parser.exit(1, f"{path.name}: apply stopped ({type(error).__name__}). Verify both files before retrying.\n")
            print(f"{path.name}: managed change verified")


if __name__ == "__main__":
    main()
