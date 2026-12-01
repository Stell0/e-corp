"""Preview or apply E-Corp role and skill registration in one verified Hermes home."""

import argparse
from io import StringIO
import os
from pathlib import Path
import stat
import tempfile

from scripts.check import ROOT, check, nethserver_skills, render_role, require, selected_holder


BEGIN = b"<!-- BEGIN E-CORP -->"
END = b"<!-- END E-CORP -->"
CHECKOUT = b"Approved organizational checkout: "


def role_bounds(current):
    lines = current.splitlines(keepends=True)
    if BEGIN not in current and END not in current:
        return None
    begin = [i for i, line in enumerate(lines) if line.rstrip(b"\r\n") == BEGIN]
    end = [i for i, line in enumerate(lines) if line.rstrip(b"\r\n") == END]
    require(len(begin) == len(end) == current.count(BEGIN) == current.count(END) == 1
            and begin[0] < end[0], "Malformed or repeated E-Corp role markers")
    return begin[0], end[0]


def update_role(current, section):
    bounds = role_bounds(current)
    if bounds is None:
        separator = b"\n" if current.endswith(b"\n") else b"\n\n"
        return current + (separator if current else b"") + section
    begin, end = bounds
    lines = current.splitlines(keepends=True)
    return b"".join(lines[:begin]) + section + b"".join(lines[end + 1:])


def verify_skill_origin(soul, directory, previous, required=False):
    if previous is not None:
        path = Path(previous)
        require(path.is_absolute() and path.name == "skills"
                and previous == str(path.resolve()) and previous != directory,
                "Expected a distinct resolved prior skills directory")
    bounds = role_bounds(soul)
    require(not required or bounds is not None, "Rendered role lacks E-Corp markers")
    if bounds:
        begin, end = bounds
        lines = soul.splitlines()[begin + 1:end]
        origins = [line.removeprefix(CHECKOUT).decode("utf-8")
                   for line in lines if line.startswith(CHECKOUT)]
        require(len(origins) == 1 and str(Path(origins[0]) / "skills") in (directory, previous),
                "Existing managed checkout needs a verified previous skills directory")


def update_config(current, directory, previous=None, managed_skills=()):
    from agent.skill_utils import _expand_path, _home_relative
    from hermes_yaml import roundtrip_yaml, safe_load

    editor = roundtrip_yaml()
    parsed = editor.load(current)
    skills = parsed.setdefault("skills", {})
    paths = skills.setdefault("external_dirs", [])
    require(isinstance(paths, list) and all(isinstance(path, str) for path in paths),
            "Invalid external skill directory list")
    require(paths.count(directory) <= 1 and paths.count(previous) <= 1,
            "Repeated E-Corp skill directory")
    require(previous is None or (previous in paths) != (directory in paths),
            "Expected exactly one of the previous and current E-Corp skill directories")
    other_origins = [_home_relative(_expand_path(path.strip())).resolve() for path in paths
                     if path.strip() and path not in (directory, previous)]
    require(not any(str(origin) in (directory, previous) for origin in other_origins),
            "Conflicting alias for an E-Corp skill directory")
    other_dirs = [origin for origin in other_origins if origin.is_dir()]
    if managed_skills and other_dirs:
        from tools.skills_tool import _collect_skill_candidates

        require(not any(_collect_skill_candidates(skill, None, other_dirs) for skill in managed_skills),
                "Conflicting or unverified E-Corp skill origin")
    if directory in paths:
        return current

    original = safe_load(current)
    original_skills = original.get("skills", {})
    if previous is None:
        paths.append(directory)
    else:
        paths[paths.index(previous)] = directory
    expected = {**original, "skills": {**original_skills, "external_dirs": list(paths)}}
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


def require_context(home, runtime_home, uid, profile, hermes_root):
    require(uid != 0 and runtime_home == str(home) and home == home.resolve(strict=True),
            "Use the unprivileged user and resolved home of the selected Hermes profile")
    root = hermes_root.resolve(strict=True)
    expected = root if profile == "default" else root / "profiles" / profile
    require(home == expected, "Profile home does not match the canonical role holder")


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
    parser.add_argument("--role", required=True, help="ceo or an enabled staffed role or project ID")
    parser.add_argument("--home", type=Path, required=True, help="verified absolute Hermes profile home")
    parser.add_argument("--primary-profile", help="verified existing CEO profile when it is not default")
    parser.add_argument("--previous-skills-dir", help="exact prior managed skills directory from the checkpoint")
    parser.add_argument("--apply", action="store_true", help="apply approved changes after preview")
    args = parser.parse_args()
    try:
        from hermes_constants import PROFILE_ID_RE, get_default_hermes_root

        _, org = check(ROOT, args.deployment)
        holder = selected_holder(org, args.role)
        profile = holder.get("profile") if holder is not None else args.primary_profile or "default"
        require(profile is not None, "An unstaffed role has no profile home")
        if args.primary_profile is not None:
            require(holder is None and PROFILE_ID_RE.fullmatch(args.primary_profile)
                    and all(item.get("profile") != profile
                            for item in [*org.get("roles", []), *org.get("projects", [])]),
                    "Invalid or reserved CEO profile")
        require_context(args.home, os.environ.get("HERMES_HOME"), os.geteuid(),
                        profile, get_default_hermes_root())
        directory = str(ROOT/"skills")
        section = (render_role(ROOT, args.deployment, org, args.role) + "\n").encode("utf-8")
        verify_skill_origin(section, directory, None, required=True)
        config, soul = args.home/"config.yaml", args.home/"SOUL.md"
        config_before, soul_before = snapshot(config), snapshot(soul)
        verify_skill_origin(soul_before[1], directory, args.previous_skills_dir)
        changes = (
            (config, config_before, update_config(
                config_before[1], directory, args.previous_skills_dir,
                [*org["skills"], *nethserver_skills(org)])),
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
