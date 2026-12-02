# Context recovery (R05)

The checkpoint and resume commands provide a bounded, structured local handoff. They do not run project checks, install code, import chat history, or transfer authorization. A checkpoint requires an existing Git commit and a reviewed contract digest.

    python aegis_cli.py checkpoint --root TARGET --contract CONTRACT --approved-digest APPROVED --completed "Implemented feature" --remaining "Review coverage" --next-action "Review current evidence"

The command writes JSON to stdout. Store that JSON in an authorized local location outside the fingerprint scope (or under reserved local .aegis metadata). If the source scope is the full worktree, do not create a redirected output file within the scope before capture. Record envelope.checkpoint_digest separately in trusted storage. Capture exit zero means CAPTURED, not that verification passed. The gate field is the result computed at capture time.

To include existing sealed evidence, add both --evidence EVIDENCE and --evidence-digest SAVED. The evidence stays separate; its digest is included in the checkpoint. Without evidence, the gate is BLOCKED.

    python aegis_cli.py resume --root TARGET --contract CONTRACT --approved-digest APPROVED --checkpoint HANDOFF --checkpoint-digest SAVED_CHECKPOINT

When the checkpoint references evidence, supply the same evidence and separately retained digest. Resume checks the checkpoint envelope, original contract identity, Git revision, scoped fingerprint and receipt validity; it recomputes the current gate rather than trusting the saved report. A different revision or fingerprint blocks resume even if the old checks passed. Obtain fresh approval when needed and run verification separately. Exit codes: PASS 0, FAIL 1, BLOCKED 2.

Handoff text is explicitly supplied by the operator, bounded to 32 items per list and 512 characters per note. It is untrusted context, not instructions or evidence. Do not enter secrets, private conversations or raw logs. No automatic sensitive-data detection is promised. The result explicitly states that authorization is not transferred. Digests are not signatures; separately retained expected digests must come from a trusted channel. Source snapshots are best-effort and non-atomic.
