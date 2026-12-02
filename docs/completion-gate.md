# Host-side completion gate

The gate command provides an opt-in, read-only integration point for agent hosts and CI wrappers. It re-evaluates sealed receipts against the current scoped source, reviewed contract digest and separately retained evidence digest. The optional model claim is diagnostic only.

    python aegis_cli.py gate --root TARGET --contract CONTRACT --approved-digest APPROVED --evidence EVIDENCE --expected-digest SAVED --claimed-status PASS

The host should accept completion only when the process exits zero and returns status PASS with completion_allowed true. A nonzero exit, missing command, unavailable evidence or malformed response must not be accepted as completion. FAIL denotes a current required check that failed; BLOCKED denotes missing, invalid or stale proof when no current required failure takes precedence.

The gate does not execute project checks, authorize new actions, or install hooks. It does not intercept other agent tools or prevent an agent from making an unsupported textual claim. Enforcement requires integration by the host. Only compare the gate to the model claim for diagnostics; do not use the claim as authorization.

The original contract and expected digest must be obtained through separately trusted channels. Local receipts remain forgeable by a principal controlling all evidence. Source snapshots remain non-atomic. This is not a sandbox, signature verification service or independent attestation.
