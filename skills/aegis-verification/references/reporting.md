# Reporting

Include status, acceptance criteria covered, check IDs and results, source fingerprint if available, evidence digest if available, remaining limitations and next action. Distinguish verified execution, local receipt verification and replay. Do not claim an agent, OS or production deployment was tested unless there is actual execution evidence.

BLOCKED is appropriate for missing approval, missing executable, stale source, incomplete criteria, timeout, or malformed evidence. FAIL denotes a current required check that failed. PASS covers only the approved checks and scope, never general software correctness.

Example: BLOCKED — unit checks passed on the previous source snapshot; current changes require fresh verification.
