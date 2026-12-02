---
name: aegis-baseline
description: Record pre-change source identity and known verification state. Use before a refactor, risky migration, or work on a dirty Git tree.
compatibility: Requires a terminal-capable agent and a reviewed local AEGIS CLI for verification operations.
---

# AEGIS baseline

1. Identify the authorized Git worktree and approved contract scope. Preserve existing user changes.
2. With a reviewed local CLI, compute the contract digest and source fingerprint using digest and fingerprint. Record them with the Git revision if available.
3. Distinguish tracked changes, non-ignored untracked files, ignored content and out-of-scope dependencies.
4. If baseline checks are explicitly approved, capture sealed evidence using the existing contract. Otherwise record checks as not run.
5. Record known failures and coverage gaps without treating them as newly introduced defects.

Report contract digest, fingerprint, revision, baseline states and limitations. Keep evidence within approved local storage. A fingerprint is not independent attestation. Preserve the worktree; any destructive Git operation requires separate authorization.
