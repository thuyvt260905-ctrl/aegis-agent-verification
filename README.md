<p align="center">
  <img src="assets/brand/aegis.svg" alt="AEGIS — The verification layer for AI coding agents" width="100%">
</p>

<p align="center">
  <a href="https://github.com/thuyvt260905-ctrl/aegis-agent-verification/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/thuyvt260905-ctrl/aegis-agent-verification/actions/workflows/ci.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="License: Apache-2.0" src="https://img.shields.io/badge/license-Apache--2.0-blue"></a>
  <img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-3776AB">
  <a href="https://github.com/thuyvt260905-ctrl/aegis-agent-verification/releases"><img alt="GitHub release" src="https://img.shields.io/github/v/release/thuyvt260905-ctrl/aegis-agent-verification?include_prereleases"></a>
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#agent-skills">Agent Skills</a> ·
  <a href="docs/README.md">Documentation</a> ·
  <a href="https://github.com/thuyvt260905-ctrl/aegis-agent-verification/releases">Releases</a>
</p>

## Stop trusting completion claims.

AEGIS is an open-source verification layer for AI-assisted software engineering. It ties approved acceptance criteria to current source fingerprints and actual check receipts, so stale or missing evidence cannot silently become a passing verification decision.

**PASS** means required evidence is current and passing. **FAIL** means a current required check failed. **BLOCKED** means proof is missing, invalid or stale, subject to failure precedence.

## See it in action

![Captured synthetic demo: initial PASS, replay PASS, after source change BLOCKED](assets/demo/verification.svg)

The demo runs real checks against a temporary synthetic Git project. It is not a coding-agent benchmark.

## Quick start

Python 3.11+ and Git are required. No third-party runtime Python dependencies.

    git clone https://github.com/thuyvt260905-ctrl/aegis-agent-verification.git
    cd aegis-agent-verification
    python tools/demo.py

In a reviewed target project:

    python aegis_cli.py doctor --root TARGET
    python aegis_cli.py init --root TARGET --dry-run
    python aegis_cli.py init --root TARGET
    python aegis_cli.py check --root TARGET --approved-digest APPROVED

Review the proposed contract and its exact commands before approving its digest. Store trusted evidence digests separately. See the [developer workflow](docs/developer-experience.md) for the full lifecycle.

For an installable Python wheel or portable archive, see [distribution](docs/distribution.md) and [releases](https://github.com/thuyvt260905-ctrl/aegis-agent-verification/releases). PyPI publication is not enabled.

## Agent Skills

Install from a reviewed GitHub revision using the external skills CLI. Replace REVIEWED_SHA with the full reviewed commit.

    npx skills@1.10.0 add thuyvt260905-ctrl/aegis-agent-verification@REVIEWED_SHA --list
    npx skills@1.10.0 add thuyvt260905-ctrl/aegis-agent-verification@REVIEWED_SHA --skill aegis-verification

| Skill | Purpose |
| --- | --- |
| [contract](skills/aegis-contract/SKILL.md) | Define acceptance criteria |
| [baseline](skills/aegis-baseline/SKILL.md) | Record pre-change evidence |
| [verification](skills/aegis-verification/SKILL.md) | Verify completion |
| [regression](skills/aegis-regression/SKILL.md) | Compare outcomes |
| [recovery](skills/aegis-recovery/SKILL.md) | Resume with validated context |
| [release](skills/aegis-release/SKILL.md) | Review release readiness |

The skills are documentation-only; use a separately reviewed CLI. Project-scoped layouts support Codex, Claude Code, Cursor and Antigravity. Installation support is not a claim of real agent behavior or automatic enforcement. See the [skills guide](docs/skills-suite.md).

## How it works

```text
Approved contract
       |
Current source fingerprint
       |
Execute approved checks
       |
Sealed receipts + independent expected digest
       |
Re-evaluate current evidence -> PASS / FAIL / BLOCKED
```

An integrating host can use the [completion gate](docs/completion-gate.md) before accepting completion. Export [offline HTML reports](docs/evidence-dashboard.md), [recover context](docs/context-recovery.md), or verify [CI build provenance](docs/trusted-ci-evidence.md).

## Evidence and limitations

AEGIS is an experimental alpha. Commands run with caller privileges; it is not a sandbox. Local receipts remain forgeable by a principal controlling all evidence. Trusted CI attestations cover reviewed build artifacts, not arbitrary local receipts.

Two local model pilots reduced false PASS decisions but also reduced model accuracy and increased token use. A deterministic gate matched synthetic fixture expectations. Full coding-agent effectiveness and independent security audit remain unestablished.

Read the [benchmark report](docs/agent-benchmark.md), [security review](docs/security-review.md), and revision-specific CI evidence before adopting the tool.

## Contributing

See [documentation](docs/README.md), [contributing](CONTRIBUTING.md), [code of conduct](CODE_OF_CONDUCT.md), and [security policy](SECURITY.md).

Apache-2.0. [License](LICENSE).
