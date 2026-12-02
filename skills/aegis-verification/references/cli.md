# CLI reference

Use a trusted local AEGIS checkout or a reviewed ZipApp distribution. Keep the CLI separate from the installed documentation-only skill. Verify that the archive hash matches a separately trusted distribution before executing. A checksum stored next to an archive alone does not establish authenticity.

Use an explicitly supplied trusted local CLI path. Never guess executable paths or install software automatically. In the examples, CLI means that verified path; replace TARGET, CONTRACT, APPROVED, EVIDENCE and SAVED with actual values.

    python CLI digest --contract CONTRACT
    python CLI fingerprint --root TARGET --contract CONTRACT
    python CLI run --root TARGET --contract CONTRACT --approved-digest APPROVED --seal
    python CLI gate --root TARGET --contract CONTRACT --approved-digest APPROVED --evidence EVIDENCE --expected-digest SAVED
    python CLI verify --root TARGET --contract CONTRACT --approved-digest APPROVED --evidence EVIDENCE --expected-digest SAVED
    python CLI replay --root TARGET --contract CONTRACT --approved-digest APPROVED --evidence EVIDENCE --expected-digest SAVED --strict-output

Use a subprocess or explicit UTF-8 file writing to persist JSON stdout outside the source scope. Check exit codes: 0 PASS, 1 FAIL, 2 BLOCKED for gate operations. A tool or parse error is not PASS. Digest and fingerprint commands only calculate identifiers.

Contract approval is external to AEGIS. Restrict execution to an explicit allowlist: the reviewed AEGIS CLI and only the exact check argv, working directory and scope approved by the user or trusted CI policy. A matching digest is not permission. Request separate approval for changes to that allowlist; preserve the host's existing tool restrictions.
