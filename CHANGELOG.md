# Changelog

## Unreleased - Release readiness

- Add a read-only revision-specific release gate for CI status, package content and cryptographic provenance.
- Document manual prerelease and Trusted Publishing requirements without enabling automatic publication.

## 0.1.0-alpha.2 - Unreleased

- Add explicit Python packaging metadata, minimal wheel and sdist staging, offline install smoke tests, and hosted artifact attestation.
- Document pinned skill distribution and maintainer-controlled publication.

## Unreleased - Trusted CI build evidence

- Add isolated build and signing jobs with pinned actions and scoped permissions.
- Add external policy verification of attested manifests and matching CLI archives.

## Unreleased - Completion gate and compact guidance

- Add an opt-in read-only completion gate that independently evaluates current sealed evidence and reports claim disagreement.
- Shorten verification guidance and distinguish current failures from missing or stale evidence.
- Publish a second bounded model pilot and separate deterministic gate conformance results, with limitations.

## Unreleased - Agent evaluation pilot

- Add deterministic paired evaluation planning and scoring.
- Record a bounded local model pilot with positive and negative outcomes; full coding-agent efficacy remains unverified.

## Unreleased - Evidence dashboard

- Export a current verification snapshot as standalone HTML with optional historical baseline and checkpoint summary.
- Keep output outside the source worktree and refuse overwrite.
- Preserve explicit digest verification and omit command arguments, raw output and handoff note content.

## 0.1.0-alpha.1 - Unreleased

- Reproducible portable CLI builds with explicit license inclusion and version reporting.
- Recheck the local evidence directory identity before persisting evidence.
- Add packaged CLI workflow and reproducibility tests.
- Document experimental alpha distribution boundaries and pending acceptance gates.

## R02 developer experience - Unreleased

- Add project discovery and contract proposal without project execution.
- Add init, doctor, check and report CLI commands.
- Require explicit approval, preserve sealed evidence, and recompute current status.
- Reject zero collected unittest tests in generated contracts.

## 0.1.0-rc.2 - Unreleased

- Stop scheduling checks after detected source drift.
- Enforce a stable JSON nesting limit across interpreters.
- Read only named environment variables.
- Separate documentation-only skill installation from experimental executable bundling.

## 0.1.0-rc.1 — Unreleased

- Acceptance contract and check receipt schemas.
- Git-based source fingerprinting and deterministic completion gate.
- Approved local command execution, bounded output, process cleanup and evidence sealing.
- Local replay with optional strict output comparison.
- Portable Python ZipApp and project-scoped Agent Skill installer.
- Regression, adversarial, and release-filter fixtures.
- Synthetic performance benchmark and documented trust boundaries.

This candidate is not a production security product. Platform and live-agent acceptance remain open unless independently verified.
