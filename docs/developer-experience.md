# Developer workflow (R02 prototype)

Run the reviewed CLI from its checkout or ZipApp. No runtime dependencies beyond Python and Git.

    python aegis_cli.py doctor --root TARGET
    python aegis_cli.py init --root TARGET --dry-run
    python aegis_cli.py init --root TARGET
    python aegis_cli.py check --root TARGET --approved-digest APPROVED
    python aegis_cli.py report --root TARGET --evidence EVIDENCE --approved-digest APPROVED --expected-digest SAVED

Discovery reads root manifests and suggests fixed argv checks, never executes project scripts, installs dependencies or auto-approves. Review the generated contract, actual test collection, source scope, working directories and command effects. The default scope is the whole Git worktree except ignored files and reserved metadata; override with repeated --scope if appropriate. Build-generated untracked files can cause BLOCKED and should be addressed by correct project ignore/scope policy, never by weakening required coverage.

Init displays a proposed contract digest, not an approval. It writes .aegis/contract.json exclusively; it refuses overwrite. Dry-run performs no writes. Check requires the exact approved digest or explicit interactive full-digest confirmation; this is not an independent authorization boundary. Noninteractive runs cannot silently approve. Evidence files have unique names and are written under .aegis, excluded from the fingerprint. Preserve the bundle digest separately. Report recomputes the current gate, rather than trusting a saved PASS. Use --format json for automation. Existing run/verify/replay interfaces remain unchanged.

Detection: JavaScript package scripts and npm/pnpm/yarn/Bun lockfiles, Python unittest fixtures, Cargo, Go, Maven, Gradle, .NET and configured CTest. This is root-only heuristic discovery, not a full monorepo planner. Python projects using pytest may need custom contracts; the generated unittest check explicitly rejects zero collected tests. Custom contracts must implement their own non-vacuity checks. Some package manager executables are Windows script wrappers, intentionally unsupported by the current engine. Doctor labels unavailable executables. No auto-install, automatic network isolation, test semantic proof, or trusted attestation is provided. Review commands for network use and side effects before approval.

The local approval prompt is available only in a terminal, not JSON mode. Use explicit digest from separately trusted approval in CI. The report needs both the approved contract digest and the separately saved evidence digest; a matching digest does not authenticate the caller.
