"""Offline preflight and deterministic role rendering. Requires Python 3.11+."""

import argparse
from pathlib import Path
import re
import sys
import tomllib
from urllib.parse import urlsplit
from uuid import UUID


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


def checkout_path(root, relative):
    require(not Path(relative).is_absolute(), f"Expected a relative checkout path: {relative}")
    path = (root / relative).resolve()
    require(path.is_relative_to(root.resolve()), f"File outside checkout: {relative}")
    return path


def content(root, relative):
    body = checkout_path(root, relative).read_text(encoding="utf-8").strip()
    require(body, f"Empty file: {relative}")
    return body


def role(root, path):
    require(isinstance(path, str) and re.fullmatch(r"profiles/[a-z0-9-]+\.md", path),
            f"Invalid role path: {path!r}")
    return content(root, path)


def mandate(root, path, selector, charter=False):
    require(isinstance(path, str) and Path(path).suffix == ".md",
            f"Invalid mandate path: {selector}")
    body = content(root, path)
    fields = MANDATE_FIELDS
    if charter:
        fields += ("Accountable owner", "Reporting relationship", "Required capabilities")
    for field in fields:
        require(re.search(rf"^- {field} — \S", body, re.M),
                f"Missing {field} in mandate {selector}")
    return body


def check_knowledge(binding):
    fields = {"endpoint", "oauth_issuer"}
    require(isinstance(binding, dict) and fields <= binding.keys()
            and binding.keys() <= fields | {"mcp_server", "spaces"},
            "Expected endpoint and oauth_issuer in knowledge binding")
    for field in fields:
        value = binding[field]
        error = f"Invalid knowledge {field}: expected an HTTPS URL without credentials"
        require(isinstance(value, str)
                and re.fullmatch(r"[A-Za-z0-9._~:/\[\]@!$&'()*+,;=%-]+", value)
                and re.search(r"%(?![0-9A-Fa-f]{2})", value) is None, error)
        try:
            url = urlsplit(value)
            port = url.port
        except ValueError:
            raise ValueError(error) from None
        require(url.scheme == "https" and url.hostname and "%" not in url.hostname
                and url.username is None
                and (port is None or port > 0), error)
    if "mcp_server" in binding:
        name = binding["mcp_server"]
        require(isinstance(name, str) and re.fullmatch(r"[a-zA-Z0-9_-]+", name),
                "Invalid knowledge MCP server name")
    spaces = binding.get("spaces", {})
    require(isinstance(spaces, dict), "Expected a knowledge spaces table")
    space_ids = []
    for alias, value in spaces.items():
        slug(alias)
        require(isinstance(value, str) and re.fullmatch(
            r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", value),
            f"Invalid knowledge space UUID: {alias}")
        space_ids.append(UUID(value))
    unique(space_ids, "knowledge space UUID")


def nethserver_skills(org):
    imported = org.get("nethserver_skills", [])
    require(isinstance(imported, list), "Expected a list of NethServer skills")
    unique([*org["skills"], *(slug(name) for name in imported)], "skill name")
    return imported


def check_imported_skill(name, body):
    # Upstream adds model, license and nested metadata to its one-line identity fields.
    lines = body.splitlines()
    error = f"Invalid upstream skill front matter: {name}"
    require(lines and lines[0] == "---" and "---" in lines[1:], error)
    end = lines.index("---", 1)
    header = lines[1:end]
    require([line for line in header if line.startswith("name:")] == [f"name: {name}"], error)
    descriptions = [line for line in header if line.startswith("description:")]
    require(len(descriptions) == 1 and re.fullmatch(r"description: \S.*", descriptions[0])
            and any(line.strip() for line in lines[end + 1:]), error)


def check(root, deployment):
    target = load(deployment)
    fields = {"host", "module", "owner", "primary_agent", "storage"}
    require(fields <= target.keys() <= fields | {"knowledge"},
            "Expected deployment fields: " + ", ".join(sorted(fields)) + " (knowledge is optional)")
    for field in fields:
        value = target[field]
        require(isinstance(value, str) and value.strip() == value and value and value.isprintable(),
                f"Invalid deployment field: {field}")
    require(target["storage"] in {"undecided", "ibay", "nextcloud"}, "Unknown storage backend")
    if "knowledge" in target:
        check_knowledge(target["knowledge"])

    org = load(checkout_path(root, "ecorp.toml"))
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
    for skill in nethserver_skills(org):
        check_imported_skill(skill, content(root, f"skills/{skill}/SKILL.md"))

    roles = org.get("roles", [])
    projects = org.get("projects", [])
    require(isinstance(roles, list) and isinstance(projects, list),
            "Expected lists of role and project declarations")
    declarations = [*roles, *projects]
    require(all(isinstance(item, dict) for item in declarations), "Expected role and project tables")
    ids = [slug(item["id"]) for item in declarations]
    require("ceo" not in ids, "Reserved role selector: ceo")
    unique(ids, "role or project selector")
    profiles = [slug(org["ceo_directory_id"]), "default"]
    for item in declarations:
        selector = item["id"]
        require(isinstance(item["enabled"], bool), f"Invalid enabled flag: {selector}")
        owner = item["owner"]
        require(isinstance(owner, str) and owner and owner.strip() == owner and owner.isprintable(),
                f"Invalid owner: {selector}")
        if "profile" in item:
            profile = slug(item["profile"])
            require(len(profile) <= 64, f"Profile name exceeds 64 characters: {selector}")
            profiles.append(profile)
    unique(profiles, "profile or directory ID")
    require(target["owner"].casefold() not in profiles, "Agent ID collides with human owner")

    named_roles = {item["id"]: item for item in roles}
    for item in roles:
        role(root, item["role"])
        mandate(root, item["mandate"], item["id"], charter=True)
    for project in projects:
        project_id = project["id"]
        require(project["category"] in {"operations", "products", "services"},
                f"Invalid category: {project_id}")
        form = project.keys() & {"role", "profile", "accountable_role"}
        require(form in ({"role", "profile"}, {"accountable_role"}),
                f"Expected profile and role or accountable_role: {project_id}")
        if "accountable_role" in project:
            holder = named_roles.get(slug(project["accountable_role"]))
            require(holder is not None, f"Unknown accountable role: {project_id}")
            require("profile" in holder, f"Unstaffed accountable role: {project_id}")
            require(not project["enabled"] or holder["enabled"],
                    f"Enabled project requires enabled accountable role: {project_id}")
        else:
            role(root, project["role"])
        mandate(root, f"projects/{project_id}.md", project_id)
    return target, org


def selected_holder(org, selector):
    if selector == "ceo":
        return None
    roles = {item["id"]: item for item in org.get("roles", [])}
    projects = {item["id"]: item for item in org.get("projects", [])}
    item = roles.get(selector) or projects.get(selector)
    require(item is not None and item["enabled"],
            f"Unknown or disabled role or project: {selector}")
    if selector in projects and "accountable_role" in item:
        return roles[item["accountable_role"]]
    return item


def render_role(root, deployment, org, selector):
    parts = ["<!-- BEGIN E-CORP -->", f"Approved organizational checkout: {root.resolve()}",
             f"Selected deployment binding: {deployment.resolve()}",
             "Read governance/policy.md and the relevant skill in this checkout before acting."]
    holder = selected_holder(org, selector)
    if holder is None:
        parts.append(role(root, org["ceo_role"]))
    else:
        parts.extend([f"Profile: {holder.get('profile', 'unstaffed')} · Owner: {holder['owner']}",
                      role(root, holder["role"])])
        if holder in org.get("roles", []):
            parts.append(content(root, holder["mandate"]))
            linked = [p for p in org.get("projects", [])
                      if p["enabled"] and p.get("accountable_role") == holder["id"]]
            for project in sorted(linked, key=lambda p: p["id"]):
                parts.extend([f"Project: {project['id']} · Owner: {project['owner']}",
                              content(root, f"projects/{project['id']}.md")])
        else:
            parts.append(content(root, f"projects/{holder['id']}.md"))
    return "\n\n".join([*parts, "<!-- END E-CORP -->"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deployment", type=Path)
    parser.add_argument("--role", help="print a SOUL.md section for ceo or an enabled role or project ID")
    args = parser.parse_args()
    try:
        target, org = check(ROOT, args.deployment)
        if args.role:
            print(render_role(ROOT, args.deployment, org, args.role))
        else:
            print(f"{org['organization']} · {target['host']} / {target['module']} / {target['owner']}")
            print(f"Adopt primary agent {target['primary_agent']}. Storage: {target['storage']}.")
            role_profiles = {item["id"]: item.get("profile", "unstaffed")
                             for item in org.get("roles", [])}
            for item in [*org.get("roles", []), *org.get("projects", [])]:
                status = "plan" if item["enabled"] else "disabled"
                profile = item.get("profile", role_profiles.get(item.get("accountable_role"), "unstaffed"))
                print(f"{status:8} {item['id']:20} {profile}")
    except (OSError, KeyError, RuntimeError, TypeError, ValueError) as error:
        parser.exit(1, f"Preflight failed: {error}\n")


if __name__ == "__main__":
    main()
