---
name: ecorp-delivery
description: Prepare releases, deploy approved revisions, verify service health and recover using the project owner's release process.
---
Require an active mandate, accepted issue, authorized repository, environment, release owner, approved spend and data class. Resolve the existing CI and release procedures in that project. Use a branch and scoped MR. Delegate implementation, independent review and normal-entry-point tests; record commit and test evidence. A failed gate returns the change to its PM.

Prepare release notes, immutable artifact digest, migration compatibility, backup/restore test, rollback version, monitoring signal and window. Obtain release and environment approvals, including external maintainer for upstream publication. Confirm exact target and current version immediately before use. Have the authorized protected pipeline/operator deploy the approved digest. Check job ID, health, user-visible behavior and backup compatibility. Verify no duplicate release/tag after an uncertain response. Close only after readback and observation over the agreed window.

If health falls below the agreed threshold, pause rollout and perform only the pre-approved rollback or restore. Recheck the old version and affected workflow. Escalate irreversible migration or failed restore to the accountable infrastructure holder and owner. Record operational follow-up in Kanban. Use ecorp-knowledge for reusable release lessons and approved decisions.
