---
name: aegis-release
description: Review release readiness using current verification evidence, explicit release criteria and outstanding risks. Use before a release, deployment or publication decision.
compatibility: Requires a terminal-capable agent and a reviewed local AEGIS CLI for verification operations.
---

# AEGIS release

1. Identify the exact release candidate, scope, version, target revision and release criteria. Verify the approved contract and current source identity.
2. Collect current evidence for required checks, including platform-specific CI where relevant. Distinguish local fixtures from hosted CI and model behavior evaluation.
3. Review release artifacts, checksums, dependency and license review, secret scanning, privacy review, and known limitations as separate gates.
4. Check that each required gate has current evidence. Mark missing evidence BLOCKED, failed checks FAIL, and successful checks PASS within tested scope.
5. Present the release decision, unverified claims and scope restrictions. Obtain separate authorization for external publication or deployment.

Report candidate revision, gate matrix, artifact digests, limitations and recommendation. A recommendation does not grant publication permission. Local digests are not signatures or attestations.
