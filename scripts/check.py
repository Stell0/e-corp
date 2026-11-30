"""Offline preflight and deterministic role rendering. Requires Python 3.11+."""

import argparse
from pathlib import Path
import re
import sys
import tomllib


ROOT = Path(__file__).resolve().parents[1]
SLUG = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
MANDATE_FIELDS = (
    "Objective and scope", "Autonomy", "Budget and resources", "Permissions",
    "Approval", "Escalation", "Data handling",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def slug(value):
    require(isinstance(value, str) and SLUG.fullmatch(value), f"Invalid identifier: {value!r}")
    return value


def unique(items, label):
    require(len(set(items)) == len(items), f"Duplicate {label}")


def load(path):
    with path.open("rb") as stream:
        return tomllib.load(stream)


def content(root, relative):
    path = (root / relative).resolve()
    require(path.is_relative_to(root.resolve()), f"File outside checkout: {relative}")
    body = path.read_text(encoding="utf-8").strip()
    require(body, f"Empty file: {relative}")
    return body


def role(root, path):
    require(isinstance(path, str) and re.fullmatch(r"profiles/[a-z-]+\.md", path),
            f"Invalid role path: {path!r}")
    return content(root, path)


def check(root, deployment):
    target = load(deployment)
    fields = {"host", "module", "owner", "primary_agent", "storage"}
    require(target.keys() == fields, "Expected deployment fields: " + ", ".join(sorted(fields)))
    for field in fields:
        value = target[field]
        require(isinstance(value, str) and value.strip() == value and value and value.isprintable(),
                f"Invalid deployment field: {field}")
    require(target["storage"] in {"undecided", "ibay", "nextcloud"}, "Unknown storage backend")

    org = load(root / "ecorp.toml")
    role(root, org["ceo_role"])
    for key in ("workers", "groups", "skills"):
        items = org[key]
        require(isinstance(items, list) and items, f"Expected nonempty list: {key}")
        unique([slug(item) for item in items], key)
    for worker in org["workers"]:
        content(root, f"profiles/workers/{worker}.md")
    for skill in org["skills"]:
        body = content(root, f"skills/{skill}/SKILL.md")
        lines = body.splitlines()
        # The repository uses a minimal subset of Hermes YAML front matter.
        require(lines[:2] == ["---", f"name: {skill}"] and len(lines) >= 5
                and re.fullmatch(r"description: [^:#\n]+", lines[2])
                and lines[3] == "---", f"Invalid skill front matter: {skill}")

    projects = org["projects"]
    require(isinstance(projects, list) and projects, "No projects defined")
    ids = []
    profiles = [slug(org["ceo_directory_id"]), "default"]
    for project in projects:
        project_id = slug(project["id"])
        ids.append(project_id)
        require(project_id != "ceo", "Reserved role selector: ceo")
        profiles.append(slug(project["profile"]))
        require(isinstance(project["enabled"], bool), f"Invalid enabled flag: {project_id}")
        require(project["category"] in {"operations", "products", "services"},
                f"Invalid category: {project_id}")
        require(isinstance(project["owner"], str) and project["owner"].strip(),
                f"Missing owner: {project_id}")
        role(root, project["role"])
        mandate = content(root, f"projects/{project_id}.md")
        for field in MANDATE_FIELDS:
            require(re.search(rf"^- {field} — \S", mandate, re.M),
                    f"Missing {field} in mandate {project_id}")
    unique(ids, "project ID")
    unique(profiles, "profile or directory ID")
    require(target["owner"].casefold() not in profiles, "Agent ID collides with human owner")
    return target, org


def render_role(root, deployment, org, selector):
    parts = ["<!-- BEGIN E-CORP -->", f"Approved organizational checkout: {root.resolve()}",
             f"Selected deployment binding: {deployment.resolve()}",
             "Read governance/policy.md and the relevant skill in this checkout before acting."]
    if selector == "ceo":
        parts.append(role(root, org["ceo_role"]))
    else:
        project = next((p for p in org["projects"] if p["id"] == selector), None)
        require(project and project["enabled"], f"Unknown or disabled project: {selector}")
        parts.extend([f"Profile: {project['profile']} · Owner: {project['owner']}",
                      role(root, project["role"]), content(root, f"projects/{selector}.md")])
    return "\n\n".join([*parts, "<!-- END E-CORP -->"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deployment", type=Path)
    parser.add_argument("--role", help="print a SOUL.md section for ceo or an enabled project ID")
    args = parser.parse_args()
    try:
        target, org = check(ROOT, args.deployment)
        if args.role:
            print(render_role(ROOT, args.deployment, org, args.role))
        else:
            print(f"{org['organization']} · {target['host']} / {target['module']} / {target['owner']}")
            print(f"Adopt primary agent {target['primary_agent']}. Storage: {target['storage']}.")
            for project in org["projects"]:
                status = "plan" if project["enabled"] else "disabled"
                print(f"{status:8} {project['id']:20} {project['profile']}")
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.exit(1, f"Preflight failed: {error}\n")


if __name__ == "__main__":
    main()
