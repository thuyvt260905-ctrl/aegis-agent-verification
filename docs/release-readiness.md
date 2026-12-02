# Release readiness

The current target remains an experimental alpha, not version 1.0.0. The read-only release gate reviews a specific, independently selected source revision. It checks the GitHub Actions run identity and all twelve cross-platform job outcomes, the separate package build/signing jobs, archive contents against a clean checkout, and the cryptographic provenance of both Python distributions.

    python tools/release_gate.py --gh ABSOLUTE_GH_PATH --repo OWNER/REPO --revision FULL_SHA --branch BRANCH --matrix-run RUN_ID --package-run RUN_ID --source REVIEWED_CHECKOUT --packages PACKAGE_DIRECTORY --version 0.1.0a2

The two distribution files must be downloaded from the reviewed package workflow, not rebuilt locally. The expected repository, commit, branch and run IDs must come from a separately reviewed release decision. The gate does not create tags, publish releases, approve a task, or configure an external account. A passing machine gate is one part of manual release review. It is not a stable-release decision. An unavailable or incomplete CI run is BLOCKED, including cancelled jobs. The workflow checks refer to the latest job attempt in each selected run.

## Maintainer release steps

1. Review the exact candidate revision and its privacy, security, license and dependency evidence.
2. Run the release gate and retain the report outside the repository. Review the known limitations and record the maintainer's approval.
3. Create a GitHub draft prerelease targeting the full reviewed revision, attach only verified artifacts and their checksums, and inspect remote asset digests. Do not silently replace an existing tag or release asset.
4. Publish only with explicit approval. Do not describe the release as stable while independent audit and real coding-agent evaluation remain incomplete.
5. PyPI is a separate publication decision. Configure a pending Trusted Publisher on the official PyPI account page with the exact repository owner, repository name, reviewed workflow filename and protected environment. Pending registration does not reserve the project name. A future publication workflow must verify the released artifacts before the isolated publishing job uses OIDC. Do not use a long-lived token in source.

The first two pilots showed fewer false PASS decisions with guidance but lower model accuracy and higher token use. The host-side gate passed synthetic conformance cases, not real coding-agent effectiveness. Full agent evaluation, a competitor treatment, and independent security review are still required before a stable claim. No automatic PyPI upload workflow is enabled.

References:
- https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/
- https://docs.pypi.org/trusted-publishers/using-a-publisher/
- https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/secure-your-dependencies/verify-release-integrity
