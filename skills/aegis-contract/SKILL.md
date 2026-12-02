---
name: aegis-contract
description: Define reviewable acceptance contracts for AI-assisted coding tasks. Use before implementation when scope, success criteria, or authorized checks need agreement.
compatibility: Requires a terminal-capable agent and a reviewed local AEGIS CLI for verification operations.
---

# AEGIS contract

1. Identify the requested outcome and separate acceptance criteria from implementation choices.
2. Inspect relevant source, tests and configuration. Identify existing check commands and missing coverage.
3. Use the reviewed local AEGIS CLI doctor and init --dry-run commands to propose a contract, or construct a v1 contract using the schema.
4. Review exact argv, working directories, timeout, source scope and criterion-to-check mapping. Include relevant configuration and tests. Avoid vacuous checks.
5. Present the proposed contract and canonical digest for human approval before executing checks. A digest alone is not authorization.
6. Save the agreed contract in an approved location. Changes to requirements require a new proposal and fresh approval.

Report scope, criteria, coverage, proposed digest, gaps and approval status. A proposal is not verification evidence. Use the verification skill for approved execution.
