# E-Corp

This repository gives an existing Hermes agent the roles, mandates and operating procedures for a small organization. The Founder sets objectives and spending limits. Kabutojira runs the portfolio and acts as COO. Permanent PMs share one owner runtime. Developers, reviewers and testers take individual assignments through native delegation.

## Start here

Give the existing primary agent a trusted repository URL and Founder-approved commit, or an operator-staged offline checkout identified by its verified archive digest. Supply the deployment file for this owner runtime. Use this prompt with the actual values:

> Bootstrap E-Corp in this existing Hermes runtime from `<trusted URL or staged checkout>` at `<approved commit or verified archive SHA-256>`, using `<deployment TOML>`. Verify the source, read AGENTS.md and bootstrap/README.md, then inventory and present the plan. Preserve all existing authentication and wait for approval before applying changes.

From the checkout, run the offline preflight with Python 3.11 or later:

```sh
python3 scripts/check.py deployments/makako.toml
python3 -m unittest discover -s tests
```

[Start or resume bootstrap](bootstrap/README.md) · [Deployment handoff and acceptance](docs/implementation-handoff.md) · [Authority and identity policy](governance/policy.md)

[Makako deployment journal and acceptance evidence](docs/makako-deployment.md)

## Sources of truth

| System | Owns |
|---|---|
| GitLab | Versioned organizational intent, mandate proposals, code, CI and release history. An approved read-only mirror can supply bootstrap. |
| C0 | Adopted mandates and their approval evidence, decisions, experience and organizational history. Link the Git revision for policy text. |
| NS8 | Installed applications, routes, backups and runtime state. |
| LDAP | Directory identities and effective memberships. |
| Hermes | Profile instructions, individual memories and sessions. |
| Hermes Kanban | Operational assignments, dependencies, blockers and handoffs. |
| Nextcloud or Ibay | Project files, artifacts and documents under owner-specific ACLs. |
| Telegram | Founder communication. Record significant decisions in C0. |

Edit ecorp.toml and projects/ through reviewed merge requests. Use an installation-specific deployments/*.toml to bind intent to a real runtime. A new installation still needs an existing primary agent and a human to establish its identity. The repository has no running services.

## Operating skills

| Skill | When to use it |
|---|---|
| ecorp-bootstrap | Discover the installation, obtain a provisioning decision and resume verified checkpoints. |
| ecorp-reconcile | Detect drift, classify its impact and verify an authorized correction. |
| ns8-management | Inspect module state, provision applications and administer directory identities through the correct provider. |
| hermes-management | Adopt or create profiles, install approved instructions and skills, and check runtime continuity. |
| ecorp-services | Set up C0 knowledge records, GitLab repositories and scoped shared storage. |
| ecorp-portfolio | Onboard agents and projects, apply governance, hand work to peers and workers, and report to the Founder. |
| ecorp-delivery | Release software, deploy, verify and roll back under the project owner's mandate. |

The two platform management skills take a verified target and an approved change as inputs. The E-Corp skills supply portfolio-specific choices and authority.
