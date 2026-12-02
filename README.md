# AEGIS — Agent Verification

**No proof. No pass.**

A local, evidence-driven verification toolkit for AI-assisted software engineering. AEGIS connects an approved acceptance contract to current source fingerprints, check receipts, and reproducible re-execution.

> Experimental alpha candidate (v0.1.0-alpha.1). See the release evidence for the tested revision and environments. AEGIS is not a sandbox or a cryptographic attestation service.

## Why AEGIS?

A successful build is not necessarily completion of a task. Evidence may be missing, stale, or unrelated to the current code. AEGIS makes these conditions explicit:

- Define acceptance criteria and the exact commands that cover them.
- Fingerprint tracked and scoped non-ignored untracked source files, including dirty changes.
- Execute approved checks and collect structured receipts.
- Re-evaluate evidence against the current source and contract.
- Replay checks; optionally require identical output digests.

The gate returns **PASS**, **FAIL**, or **BLOCKED**, never a blanket guarantee of correctness.

## Quick start

Requirements: Python 3.11+ and Git. No third-party runtime Python packages.

From a trusted checkout, run the self-contained synthetic demo:

```sh
python tools/demo.py
```

The demo creates a temporary Git fixture, verifies a passing check, changes the source, and verifies that the previous evidence is blocked.

For your own project, review examples/contract.json and docs/runner.md. Use only trusted commands and obtain explicit approval of the exact contract and scope before running checks.

```sh
python aegis_cli.py digest --contract CONTRACT.json
python aegis_cli.py run --root TARGET --contract CONTRACT.json --approved-digest APPROVED --seal
python aegis_cli.py verify --root TARGET --contract CONTRACT.json --approved-digest APPROVED --evidence EVIDENCE.json --expected-digest SAVED
python aegis_cli.py replay --root TARGET --contract CONTRACT.json --approved-digest APPROVED --evidence EVIDENCE.json --expected-digest SAVED
```

Persist run JSON to UTF-8 outside the source scope; store the expected digest separately. The digest itself does not grant approval.

## Simplified workflow

    python aegis_cli.py doctor --root TARGET
    python aegis_cli.py init --root TARGET --dry-run
    python aegis_cli.py init --root TARGET
    python aegis_cli.py check --root TARGET --approved-digest APPROVED

See [developer workflow](docs/developer-experience.md) for explicit approval, current-source reporting and discovery limitations.

## Portable CLI

    python tools/build_zipapp.py
    python dist/aegis.pyz --version
    python dist/aegis.pyz --help

Build from a reviewed checkout or use a separately verified release archive. The archive contains the runtime and license; skill installation is separate. See [alpha release scope](docs/alpha-readiness.md).

## Agent skill

The portable skill is in skills/aegis-verification. Build and install from a reviewed checkout:

```sh
python tools/build_zipapp.py
python tools/install_skill.py --project TARGET --agent all --dry-run
python tools/install_skill.py --project TARGET --agent all
```

Project layouts for Codex, Antigravity, Claude Code and Cursor have passed installation and installed-CLI fixtures on Windows. Actual agent discovery and behavioral effectiveness have not yet been established. No global agent settings are changed. Use the separate reviewed CLI path with the documentation-only skill. The optional bundled CLI layout is a development feature and is not approved for public distribution.

## Agent Skills Suite (experimental)

Six focused documentation-only workflows share the same local CLI: contract, baseline, verification, regression, recovery and release. Install the entire suite with the command below after reviewing a dry run. The default remains verification only.

    python tools/install_skill.py --project TARGET --agent all --skill all --dry-run
    python tools/install_skill.py --project TARGET --agent all --skill all

See [suite guide](docs/skills-suite.md). Recovery uses explicit checkpoint and resume CLI commands; release remains an advisory workflow. Actual agent behavior remains unmeasured.

## Context recovery

Capture structured handoffs with checkpoint and revalidate with resume. The commands do not run project checks or transfer authorization. See [context recovery](docs/context-recovery.md) for the workflow and trust boundaries.

## Offline evidence dashboard

Export a self-contained HTML verification snapshot with report --format html --output REPORT.html. Optional historical baseline and checkpoint summaries are supported. No server or browser scripts are required. See [dashboard guide](docs/evidence-dashboard.md).

## Agent evaluation

The paired evaluation scorer and [benchmark protocol](docs/agent-benchmark.md) separate behavioral measurements from engine regression tests. Two local model pilots reduced false completion decisions but also reduced overall accuracy and increased token use. A separate deterministic host-side gate matched the synthetic fixture expectations; it does not demonstrate model improvement. See the benchmark report for both findings. No full coding-agent effectiveness claim is made.

## Host-side completion gate

An integrating host can use the read-only gate command to evaluate current sealed evidence before accepting completion. A model claim is diagnostic only. See [completion gate](docs/completion-gate.md). This is opt-in integration, not automatic interception of agent actions.

## Trusted CI build evidence (experimental)

A dedicated hosted workflow creates an attested manifest binding test results and the portable CLI digest to a reviewed source revision. The separate verifier requires GitHub CLI and explicit trust policy. See [trusted CI evidence](docs/trusted-ci-evidence.md). This is not an attestation of arbitrary local task receipts.

## Python distribution (candidate)

Build and inspect an installable wheel and source distribution from the reviewed source. The CLI exposes aegis-verify as well as aegis; the Python distribution has no runtime dependencies. PyPI publication is pending. See [distribution guide](docs/distribution.md) for offline installation and pinned Agent Skills discovery.

## Release readiness

The read-only [release gate](docs/release-readiness.md) checks revision-specific CI and attested Python distributions. A passing machine gate is not publication approval or a stable-release decision.

## Verification status

| Area | Status |
| --- | --- |
| Windows/Linux/macOS Python 3.11-3.14 | 12/12 hosted jobs passed for revision acb3358; later revisions require their own CI evidence |
| Agent model effectiveness | Narrow local decision pilot completed; full coding-agent benchmark pending |
| Independent security audit | Not completed |

Synthetic engine measurements and methodology are in docs/engine-benchmark.json. They are not model benchmarks or evidence of superiority to another tool.

## Security and limits

Commands execute with caller privileges. Source scope is not a sandbox. The local receipt store and digest are not trusted attestations; a caller who controls all evidence may forge a receipt. Replay is re-execution, not an independent security principal. Keep approval and trusted execution separate, include relevant configuration in scope, and review the threat model in docs/security-review.md. Never submit credentials or private code in issues.

## Development

```sh
python -m unittest discover -s tests -v
python tools/validate_skill.py
python tools/build_zipapp.py
python tools/benchmark_engine.py --samples 3 --output benchmark.json
```

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), and [CHANGELOG.md](CHANGELOG.md).

## License

Apache-2.0. See [LICENSE](LICENSE).
