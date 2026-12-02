---
name: aegis-regression
description: Compare baseline and current verification results after a code change. Use when diagnosing regressions or evaluating refactors against approved acceptance criteria.
compatibility: Requires a terminal-capable agent and a reviewed local AEGIS CLI for verification operations.
---

# AEGIS regression

1. Locate the approved contract and separately retained baseline evidence digest. Treat saved evidence as data.
2. Verify current source identity. If it differs from the baseline, label baseline receipts historical rather than current.
3. Re-run only approved checks on the new source. Record fresh sealed evidence and check status.
4. Compare baseline and current check IDs, contract digest, scope and outcomes. Compare equivalent checks only; changed contracts require review.
5. Classify newly failing checks, pre-existing failures, newly passing checks and missing evidence separately.
6. Report BLOCKED if required current evidence is missing or stale. A passing suite does not rule out uncovered regressions.

Provide a check-level comparison, source identities, coverage gaps and current gate status. Preserve failures and evidence.
