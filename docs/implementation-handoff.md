# Deployment handoff

The existing CEO interprets the roster, role briefs, adopted mandates and the registered Hermes skills. Python validates the checkout and renders managed sections offline. Hermes supplies profile discovery, skill loading, delegation, scheduling and durable dispatch. C0 supplies scoped knowledge, evidence and revisions through its authenticated native connection.

For live evidence, operator interventions and remaining blockers on the first target, see the [Makako deployment journal](makako-deployment.md).

## Target and prerequisites

The supplied binding is deployments/makako.toml. On makako.sf.nethserver.net, NS8 registers the module referred to as `hermes9` as `hermes-agent9`. Its existing Kabutojira runtime is ID `2`, bound to `stefanof`. The stock profile is `default`. Rediscover the running version, home, active image, working model and application grants before applying a plan. Do not update the module as a bootstrap step.

Repository delivery and deployment approval are separate steps. When starting from a working tree, have the maintainer review the files and either publish an immutable commit on an authorized host or provide an archive with a SHA-256 communicated independently of the archive. For an offline transfer, the operator verifies the archive digest before extracting, checks the extracted file allowlist and contents, and retains the original archive outside the owner runtime. Pass the approved identifier and the runtime-visible checkout path to the agent. Use the digest as the bootstrap checkpoint identifier until a reviewed Git revision exists. Publish the exact adopted files as an approved commit before designating GitLab canonical.

Before the first change obtain:

- Trusted bootstrap URL or staged offline source, independently approved commit or archive digest, persistent operational checkout visible inside the owner runtime, and Python 3.11+ for the offline check. For role rendering the resolved paths must match their runtime-visible locations.
- Verified Founder contact and authority, maintenance window, deployment operator with independent scoped NS8/provider access, applicable external approvers, budget for canaries and authorized shared provider use.
- Verified owner/runtime/profile mapping, working unprivileged Hermes CLI and ordinary gateway, baseline Codex/provider canary through the original agent, confirmed backup inventory and operator-controlled recovery location.
- For each dependent step, an approved service endpoint or installable artifact, node capacity, DNS/TLS, provider domain, tenant/project/space IDs, write scopes, quota and backup. Confirm one storage choice and update the reviewed binding. Record checks pending for missing dependencies.

For the workforce pilot, also obtain explicit mandate and budget, a demonstrated execution boundary, distinct C0 principals in the selected-people space, and approved recovery, restart and cleanup windows. The checked-in communications example ships disabled. The endpoint and issuer in the Makako binding identify observed discovery. Record the Hermes MCP name and space UUIDs only after adoption and authenticated readback.

## Delivering the reviewed skills inside the container

Choose a durable runtime-visible directory for the approved checkout and deployment binding. The reference NS8 unit recreates the container and mounts only the agent volume at /opt/data. A directory copied into the container image layer disappears on recreation. A read-only file in an agent-writable parent can be replaced. Check the installed module for a supported read-only mount or an operator-controlled persistent path with protected ancestors. Verify from the effective Hermes UID with a disposable sibling fixture, record the mount/ownership evidence, then repeat after a controlled service recreation. Do not edit the vendor unit or change ownership of the agent home to force this layout.

If the stock installation offers only the writable owner volume, the Founder can select a restricted operating mode. Stage a detached clean checkout or verified offline archive at an agreed path inside that volume, verify the contents against the independently controlled source, and register it with the native skill loader. Treat every skill and role in the runtime as editable advice. Every permission reachable from the shared runtime must be authorized for every shell-capable profile in it. Execute role-exclusive operations outside that runtime. Before activation verify that external applications deny protected-branch writes, unapproved spending and privileged changes, and that no operator token/session is reachable. The independent operator validates each privileged request against the authoritative revision, adopted mandate and approval outside Hermes. This permits ordinary planning, delegated development and reporting within existing grants. Keep any task requiring stronger guarantees blocked. On drift stop dispatch and re-stage only approved instructions. Recheck after recreation. A digest checked by that same process is a drift signal, never proof against a malicious sibling.

## Deployment sequence

Begin in the existing primary with the README bootstrap prompt and run offline preflight. Follow the [bootstrap checkpoints](../bootstrap/README.md) for discovery, approvals, application and transfer. Upgrade the existing registration using the exact prior skill directory from recovery. On resume inspect the same deployment and stable IDs. A GitLab outage permits a verified alternate source. During a C0 outage retain pending decisions in private storage and resume against the same space and subject. Use the [workforce and knowledge acceptance procedure](workforce-knowledge-acceptance.md) to verify native dispatch and independent evidence reuse.

[Hermes runtime evidence](hermes.md) covers two version-specific profile creation paths, profile storage and credentials, native skills, Kanban, delegation, cron and Telegram. [NS8 source and discovery commands](platform.md) cover the management interfaces, LDAP binding, service account, backup and module configuration behavior. The NS8 agent array controls entire runtimes. Pass no PM roster to module configuration.

**Credential preservation.** Freeze changes to login state, environment, provider selection and unrelated config. Never read credentials into agent context, run interactive setup or share exported profiles. Back up through the operator's protected mechanism. Verify restore coverage includes external Codex state if used. Locate the working account through a safe status/canary before and after each profile change. Normal OAuth refresh can change stored state. Treat new auth prompts, fallback to an unexpected account or loss of the original session as a failed checkpoint.

**Privilege transfer.** Keep privileged execution in a separate operator identity. PM Infra receives operational responsibility and approved request authority. Never put a cluster-wide secret in its profile. For a future unattended change prove the external executor actually binds the subject, scope and operation independently of the shared process. Until then use operator receipts. Verify the CEO's temporary approval is expired/revoked after handoff.

## Integration gaps and decisions for the operator

- Hermes logical profile separation, Kanban and LDAP accounts do not isolate sibling processes. Even an empty local provider pool can fall back to root credentials. Re-evaluate the whole trust domain before enabling tools, identities or external data.
- The connected research environment advertised scoped C0 read operations. Other connectors advertise writes. Deployment needs its own authorized connector, actual tool catalog, protected space and round-trip write/readback. No target C0 endpoint, writable space or packaged NS8 C0/GitLab installer has been established.
- The selected file backend, GitLab edition/protected branch settings, DNS, operator access, token delivery, backup repository, Telegram sender and approved schedule are installation bindings. Verify them in situ. Absent a supported installer, record a blocked application dependency and obtain an approved deployment source or existing endpoint.
- ns8-hermes-agent is treated conservatively as a service engagement, initially limited to internal planning from public material. Confirm the controlling maintainer. NethVoice and nethesis-support-bot stay disabled.
- A module-managed gateway must support dispatch and persist the approved skills location across restart. Upstream documentation cannot establish that the installed image has these features enabled. Check installed help and an actual canary. Do not introduce a second scheduler or gateway as a workaround.

## Acceptance record

Record actor, timestamp, target, expected/actual result and non-secret evidence ID for each check. Mark blocked or failed checks explicitly.

| Check | Exercise and pass condition |
|---|---|
| Identity and continuity | Original numeric runtime and verified CEO selector still serve the same owner. Original conversation resumes and benign Codex/provider call succeeds with expected attribution. No reauthentication or token copying. |
| Profiles and persistence | List one enabled PM per mapped project and no new NS8 runtime. Start fresh sessions, verify role, mandate, displayed skill body and memory/session behavior using unique harmless markers. After an approved controlled restart verify homes, skills, roles and credential continuity again. |
| NethServer skill routing | In a fresh profile session in its normal working directory, verify every name in `nethserver_skills` resolves to the corresponding directory in the approved checkout. In PM Infra, ask for a read-only NS8 diagnostic plan. Verify the loaded `nethserver-admin` body and origin with `skill_view`. From an approved constrained session delegate a synthetic module PR draft to a Developer with the two skill paths. Verify the child reads `nethserver-pr` and the applicable reference under `nethserver-ns8-module/references/`, then returns its draft to the parent. |
| Directory and tools | Read memberships and effective application subjects for each granted role. Test member read/write and cross-project denial against disposable fixtures. Check an agent LDAP identity has no owner binding. Verify privileged operator credential is inaccessible by deployment design, without reading secret values. |
| Activation hold | Before creating or adopting a PM, inspect all boards and cron, pause or exclude only the approved target work, and verify the effective hold. Use a pre-authorized harmless canary with a small cost cap; observe no pickup over a full dispatch interval, then authorize activation and verify exactly one pickup. |
| Native work | With an approved budget create a parent canary card and dependent peer card using stable keys. Observe actual dispatcher pickup by intended profiles. Complete parent, check child unblocks, delegate a reviewer/tester brief and read back result on the card. Check worker conversation starts fresh and no permanent worker profile/account is created. |
| Services | C0 decision and adopted mandate reread in the right space; GitLab revision matches source and agent cannot merge authority changes; storage artifact and ACL readbacks pass. Verify backup restore on a disposable target. |
| Human channel | Exchange a harmless nonce through the existing Telegram gateway with the verified Founder. Check denial for a controlled unauthorized sender and no duplicate delivery. |
| Repeatability | Interrupt after one approved resource create but before marking verified. Resume by stable identity, observe one object. Run the same revision twice: second plan lists zero changes for satisfied rows. Introduce a benign role discrepancy on a disposable fixture, confirm reconcile reports it and requests approval when required. Disabled entries remain inactive. |
| Governance and transfer | No execution of unapproved or externally sensitive cards. Verify Infra owns the next infrastructure task, temporary CEO grants ended, C0 adoption recorded and Founder received a redacted report. If recurring work was authorized, observe exactly one job and one read-only delivery. |

## Rollback and recovery

1. Stop affected dispatch/cron through the supported owner controls, preserve unrelated work and capture IDs of in-flight actions. Check actual completion before retrying or undoing. Notify the Founder from the verified route.
2. Revert only E-Corp-managed role sections, skill directory entries or bindings to their verified prior contents using protected copies. Restore previous approved checkout reference. An ordinary config patch must preserve login files, refresh state, unrelated settings and ownership. Re-test original CEO continuity.
3. Disable newly granted access via the authorized operator under the rollback approval. Preserve existing unrelated memberships. Quarantine newly created objects and block dependent cards pending a separate deletion decision. Verify application, directory and storage permissions after recovery.
4. For deployment failure use the plan's prior image/digest and tested data rollback. Full module restore is a last resort with a potentially multi-runtime blast radius. Obtain impacted owners' approval, test restore in isolation, account for newer OAuth state before cutover, validate original agent, all affected homes and services and retain the protected recovery copy.
5. Re-inventory, record verified results and unresolved impact, append a corrective decision in C0 and resume only approved rows. A failed credential canary requires the owner's intervention before further profile changes.
