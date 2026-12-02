# Local runner — P3 prototype

Requires Python 3.11+ and Git. Run from a trusted checkout of AEGIS. All commands below use an explicitly selected target Git root and a contract JSON file. Obtain human approval of the exact contract digest and check commands before invoking run.

    python aegis_cli.py digest --contract CONTRACT.json
    python aegis_cli.py fingerprint --root TARGET --contract CONTRACT.json
    python aegis_cli.py run --root TARGET --contract CONTRACT.json --approved-digest DIGEST
    python aegis_cli.py verify --root TARGET --contract CONTRACT.json --approved-digest DIGEST --evidence EVIDENCE.json

Save the run JSON to a file outside the source scope (UTF-8). Verify recomputes source identity and ignores the previously reported gate result. Run and verify return 0 PASS, 1 FAIL, 2 BLOCKED. Digest and fingerprint return 0 on successful calculation.

The runner enumerates scoped tracked and non-ignored untracked files; tracks deletion and index executable mode, rejects unsafe paths and unsupported index entries. Scope must include relevant code, tests and configuration. Ignored files, dependencies, runtime environment and Git metadata are not covered. Source hashing is not atomic; transient changes between snapshots can escape detection. Untracked executable bit is false on Windows and uses owner execute bit on POSIX.

Commands run directly, with an allowlisted environment and user privileges, using the current PATH (Python aliases resolve to the runner interpreter). Explicit digest matching is NOT an authorization boundary: callers can compute their own digest. Approval must be enforced outside this tool. Direct common shell names and script wrappers are rejected; arbitrary approved executables can still execute code, access files or the network, and launch subprocesses. Use only trusted project commands under appropriate isolation.

Output is streamed and hashed with an 8 MiB processing cap, not exported. Oversized output, execution errors and timeout block completion. Process groups on POSIX and Windows Job Objects provide best-effort cleanup; assignment races and session escapes remain possible. No sandbox or independently trusted attestation is provided. See docs/verification.md for replay, environment limits and evidence integrity.

R01: If scoped source identity changes during a multi-check run, the runner stops scheduling subsequent checks and marks missing or stale evidence. This is best-effort snapshot detection, not an atomic source lock; transient mutations can still escape detection.
