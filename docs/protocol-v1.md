# AEGIS protocol 1.0 (draft)

## Acceptance contract
A contract defines an approved task, explicit source scope, checks (argv, relative working directory, timeout), and criteria mapped to one or more checks. IDs are unique in their respective collections. Every check must be referenced by at least one criterion. Unknown fields and duplicate JSON object keys are rejected. Commands are data, never shell snippets; argv still does not make execution safe. Execution requires separate user/CI authorization of the exact contract digest and runner policy. P1 does not execute commands.

## Digest and source identity
Contract digest: SHA-256 of UTF-8 JSON, keys sorted, separators comma/colon with no whitespace, ASCII escaping, no trailing newline; strict JSON; no floats in v1 contract/receipt. Arrays retain order. No Unicode normalization. Hashes use lowercase hexadecimal.
Source fingerprint target for P2: SHA-256 of the same canonical JSON encoding of a sorted manifest of relative POSIX paths, file kind, byte SHA-256 and executable flag (Git index mode for tracked files, defined host adapter for others). Enumerate tracked files and non-ignored untracked regular files in explicitly scoped paths; record tracked deletions as absent. Include dirty content, not only commit ID. Reject symlinks, junctions, case-colliding paths, submodules and paths escaping root; exclude .git and .aegis by policy; reject empty or unresolved scope. Excluded dependencies/environment are NOT represented. Recompute immediately before and after each check and at gate time. Changes restored between snapshots may be undetected. P1 accepts an externally supplied fingerprint; it does not compute it.

## Receipts
Each receipt identifies a check, contract digest, before/after source fingerprints, outcome, exit code, elapsed milliseconds, and SHA-256 of captured output bytes. Passed requires exit code 0; failed requires a nonzero exit code; other outcomes are unavailable for completion. A receipt is not a signature or proof of execution. Output digest is a reference, not verified in P1. Duplicate receipts for a check are blocked; no selection by timestamp.

## Completion decision
Validate the contract and each receipt. Invalid inputs, unknown/duplicate checks and approval mismatch block completion. For each required check, only a unique valid receipt bound to the approved contract and current source before AND after execution can qualify. A current failed check yields FAIL even when another check is blocked. Missing, stale, timeout, error, skipped and malformed receipts yield BLOCKED. PASS only if all required checks are passed and no global errors. Evidence remains a snapshot, not proof of correctness. Exit status convention for future CLI: 0 PASS, 1 FAIL, 2 BLOCKED.

## Trust and privacy
An agent with write access to receipts, approval metadata, source or runner can falsify them. Do not claim adversarial tamper resistance. Stronger mode requires protected CI runner, trusted acceptance policy, isolated credentials and independent replay. Never execute commands from receipts. Reject absolute/parent paths, shell invocation by default, and unsafe executable policy in P2; require explicit approved argv. Sandbox/least privilege is external to P1. Do not store raw logs by default; output digest alone is not redaction. No telemetry or network calls. No deployment authority.

## Compatibility
JSON Schema Draft 2020-12 describes shape; reference Python validator enforces shape plus cross-field constraints. It is not a general JSON Schema implementation. P1 uses only Python 3.11 standard library. Packaging, license choice, external JSON Schema conformance and cross-platform runner tests remain future gates.
