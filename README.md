# E-Corp

This repository gives an existing Hermes agent the roles, mandates and operating procedures for a small organization. The Founder sets objectives and spending limits. Kabutojira runs the portfolio and acts as COO. Permanent holders use named profiles in the existing runtime when approved. Temporary specialists, including the Copywriter, take bounded assignments through native delegation. C0 holds reusable evidence and adopted decisions.

## Start here

Give the existing primary agent a trusted repository URL and Founder-approved commit, or an operator-staged offline checkout identified by its verified archive digest. Supply the deployment file for this owner runtime. Use this prompt with the actual values:

> Bootstrap E-Corp in this existing Hermes runtime from `<trusted URL or staged checkout>` at `<approved commit or verified archive SHA-256>`, using `<deployment TOML>`. Verify the source, read AGENTS.md and bootstrap/README.md, then inventory and present the plan. Preserve all existing authentication and wait for approval before applying changes.

From the checkout, run the offline preflight with Python 3.11 or later:

```sh
python3 scripts/check.py deployments/makako.toml
python3 -m unittest discover -s tests   # sync fixtures require PyYAML
```

[Start or resume bootstrap](bootstrap/README.md) · [Deployment handoff and acceptance](docs/implementation-handoff.md) · [Authority and identity policy](governance/policy.md)

[Makako deployment journal and acceptance evidence](docs/makako-deployment.md)

## Workforce and knowledge bindings

- `ecorp.toml` can declare CEO-only, department and organization-wide roles, and projects. A role names its brief and charter. Its optional `profile` names a permanent holder. An omitted profile leaves the function available for separate adoption by an existing officer. A project can keep its own `profile` and `role`, or refer to a staffed `accountable_role`.
- `python3 scripts/check.py <deployment-file> --role <selector>` renders the managed SOUL section. Use `ceo`, an enabled role ID or an enabled project ID. A linked project renders the same complete section as its holder, with enabled project mandates in project-ID order. `scripts.profile_policy` previews and applies only to the holder's verified home. [Profile policy and release migration](docs/hermes.md#load-instructions-from-a-reviewed-revision)
- The optional deployment `[knowledge]` records HTTPS `endpoint` and `oauth_issuer`. Add the verified Hermes `mcp_server` name and `[knowledge.spaces]` aliases with UUIDs after adoption. A missing binding or grant blocks the affected C0 operation. Offline work can continue. [Workforce and knowledge acceptance](docs/workforce-knowledge-acceptance.md)
- The Communications Lead example ships disabled. Activation requires an adopted mandate, controlled dispatch, verified access and budget. Keep its temporary Copywriter in `profiles/workers/`.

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

Edit the roster, role briefs and mandates through reviewed merge requests. Use an installation-specific `deployments/*.toml` to bind intent to a real runtime. Start with an existing primary agent and verify its identity with the human owner.

## Operating skills

| Skill | When to use it |
|---|---|
| ecorp-bootstrap | Discover the installation, obtain a provisioning decision and resume verified checkpoints. |
| ecorp-reconcile | Detect drift, classify its impact and verify an authorized correction. |
| ns8-management | Inspect module state, provision applications and administer directory identities through the correct provider. |
| hermes-management | Adopt or create profiles, install approved instructions and skills, and check runtime continuity. |
| ecorp-services | Adopt C0 connections and space grants, GitLab repositories and scoped shared storage. |
| ecorp-portfolio | Onboard agents and projects, apply governance, hand work to peers and workers, and report to the Founder. |
| ecorp-delivery | Release software, deploy, verify and roll back under the project owner's mandate. |
| ecorp-knowledge | Retrieve, publish, verify, correct and maintain C0 evidence and decisions. |

The two platform management skills take a verified target and an approved change as inputs. The E-Corp skills supply portfolio-specific choices and authority.

### NethServer administration and development

The approved checkout includes ten skills from [NethServer/agents](https://github.com/NethServer/agents/tree/main/skills), with their references, scripts and license. PM Infra uses `nethserver-admin` alongside `ns8-management`. Developers, reviewers and testers select the appropriate core, module, Containerfile, issue, commit or PR guidance from their worker briefs. The project manager uses the release skills under `ecorp-delivery`. NethVoice work requires an adopted mandate for the assignment. Hermes loads these skills from the same directory as the e-corp skills, including during offline bootstrap.

To refresh the bundle, use a disposable Linux development checkout with Git and Python’s PyYAML package installed. From that checkout, run `python3 -m scripts.sync_nethserver`, then run the offline preflight and tests above. Review changes to skill bodies, references, executable files and license together. The upstream revision represented by the bundle is in [REVISION](vendor/nethserver/REVISION).

The GitHub Actions workflow in `Stell0/e-corp` checks upstream `main` every Monday at 06:00 UTC and supports a manual run. It maintains one update PR when the selected content changes. Before enabling it, the repository owner must verify independent human review and default-branch protection that dismisses approvals after new commits, and enable **Allow GitHub Actions to create and approve pull requests** in the repository’s Actions settings. The workflow only proposes an update. After review and adoption, roll out the approved e-corp revision with the existing profile procedure and run the [skill-routing acceptance check](docs/implementation-handoff.md#acceptance-record).
