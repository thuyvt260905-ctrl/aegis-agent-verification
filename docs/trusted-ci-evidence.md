# Trusted CI evidence (experimental)

The dedicated workflow builds the portable CLI and emits a JSON manifest containing the exact Git revision, CI run and attempt, Linux/Python environment, test counts, validator and demo results, and archive SHA-256. A separate hosted job downloads the artifact and uses GitHub Artifact Attestations to sign the manifest. It does not check out or execute project source. The build job has read-only repository permissions. Signing is not enabled for pull request events. Artifact metadata storage records are disabled; the workflow requests no registry or release write permission.

Download the workflow artifact named aegis-ci-evidence. Obtain the expected repository, full reviewed commit, source ref and minimum passing test count independently of the downloaded manifest. Supply an explicitly trusted local GitHub CLI executable:

    python tools/verify_ci_evidence.py --manifest manifest.json --archive aegis.pyz --repo OWNER/REPO --revision FULL_SHA --source-ref refs/heads/main --gh ABSOLUTE_GH_PATH --minimum-tests EXPECTED_COUNT

The verifier checks the archive digest, strict manifest shape and external policy. GitHub CLI performs cryptographic verification using the expected repository, workflow path, signer and source revision, source ref, SLSA provenance predicate, and hosted-runner restriction. An unavailable attestation, nonzero verifier exit, missing artifact or policy mismatch returns BLOCKED. The tool verifies the signed manifest and the corresponding archive bytes, not a standalone signature on the archive. Do not execute the archive until it has been verified. Verification may require GitHub access and authentication.

This workflow is specifically for AEGIS builds on Ubuntu and Python 3.12; the separate matrix remains responsible for cross-platform testing. Signed provenance establishes origin and integrity, not semantic correctness, security, absence of malicious source, or the truth of arbitrary claims. Trust the reviewed workflow and source revision. The build and signer jobs are separated, but this is not a hardened reusable builder or a claimed SLSA level. A malicious reviewed commit or compromised trusted infrastructure can still produce misleading results. Local task receipts remain separate and are not upgraded to authenticated CI evidence by this workflow.

References:
- https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations
- https://github.com/actions/attest
- https://cli.github.com/manual/gh_attestation_verify
