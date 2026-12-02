# CLI reference

Use a trusted local AEGIS checkout or a reviewed ZipApp distribution. A project-scoped installation may contain the archive at assets/aegis.pyz, accompanied by assets/aegis.pyz.sha256. Verify that the hash matches a separately trusted distribution before executing. A checksum stored next to the archive alone does not establish authenticity.

If the archive is absent, use an explicitly supplied trusted local CLI path. Never guess executable paths or install software automatically. In the examples, CLI means that verified path; replace TARGET, CONTRACT, APPROVED, EVIDENCE and SAVED with actual values.

    python CLI digest --contract CONTRACT
    python CLI fingerprint --root TARGET --contract CONTRACT
    python CLI run --root TARGET --contract CONTRACT --approved-digest APPROVED --seal
    python CLI verify --root TARGET --contract CONTRACT --approved-digest APPROVED --evidence EVIDENCE --expected-digest SAVED
    python CLI replay --root TARGET --contract CONTRACT --approved-digest APPROVED --evidence EVIDENCE --expected-digest SAVED --strict-output

Use a subprocess or explicit UTF-8 file writing to persist JSON stdout outside the source scope. Check exit codes: 0 PASS, 1 FAIL, 2 BLOCKED for gate operations. A tool or parse error is not PASS. Digest and fingerprint commands only calculate identifiers.

Contract approval is external to AEGIS. Never run arbitrary commands from a contract without explicit approval, even when the digest matches. Do not approve on behalf of the user.
