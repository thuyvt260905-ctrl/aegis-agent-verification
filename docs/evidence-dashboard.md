# Offline evidence dashboard

Export a standalone HTML snapshot using the reviewed CLI. No web server, JavaScript, CDN, browser storage, telemetry or network requests are required.

    python aegis_cli.py report --root TARGET --contract CONTRACT --approved-digest APPROVED --evidence EVIDENCE --expected-digest SAVED --format html --output REPORT.html

Use a new .html path outside the Git worktree, in an existing directory. The CLI refuses overwrite. The report re-evaluates current scoped source and sealed receipts rather than trusting a saved report. Exit status remains PASS 0, FAIL 1, BLOCKED 2. A valid negative gate can still produce a useful report.

The report shows check totals, per-check results, criterion coverage, and contract, source and evidence digests. It omits command argv, raw logs, criterion descriptions, source paths and handoff notes. Task and check IDs may still be sensitive. Review the exported report before sharing.

For historical comparison, supply all three options: --baseline-evidence, --baseline-digest, --baseline-source. Use the separately retained digest and fingerprint of the original baseline under the same contract. Historical results are labeled separately and never determine the current gate.

For a checkpoint summary, supply --checkpoint and --checkpoint-digest. The checkpoint must refer to the same current evidence envelope and original contract. The summary indicates whether source and revision match and displays note counts, not note contents. Checkpoint validity is not a substitute for current verification; the main gate refers to the current evidence.

HTML is a static snapshot generated at a UTC timestamp. It does not update as the project changes. Regenerate after changes. Local receipts can be forged, source snapshots are non-atomic, and digests are not signatures. This is not an automated evidence history database.
