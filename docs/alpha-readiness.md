# AEGIS 0.1.0-alpha.1 release scope

This is an experimental local verification toolkit, not a stable or certified security product. A candidate is not a published release.

## Distribution

- Source checkout and a separately reviewed Python ZipApp.
- Documentation-only Agent Skill. Executable bundling remains experimental and outside the recommended distribution surface.
- No runtime third-party Python dependencies. Python and Git are required.
- The ZipApp includes the Apache-2.0 license. The build uses a fixed archive manifest, normalized text line endings, sorted paths, fixed timestamps and uncompressed entries. Identical normalized source inputs should produce identical bytes; verify using the published checksum. Checksums do not authenticate a publisher.

## Acceptance gates

The release decision requires the final commit to be tested from a clean clone, the archive to be exercised as a subprocess, the skill to pass format and static validation, source and history secret scans, manual review of privacy-sensitive metadata, and explicit publication approval. Linux/macOS and actual agent behavior require separate evidence. Do not infer portability or model effectiveness from Windows fixtures. The independent security review remains a separate gate.

## Cost and visibility

Standard GitHub-hosted runners are free for public repositories, but private hosted usage draws from an account allowance. Do not enable private hosted CI without verifying the budget or receiving approval for possible charges. Public visibility exposes repository history and Actions logs; review all branches, tags and metadata before switching visibility.

References:
- https://docs.github.com/en/actions/concepts/billing-and-usage
- https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/setting-repository-visibility

## Known limitations

Local receipts can be forged by someone controlling the environment. Approved commands retain caller privileges. The tool is not a sandbox, source snapshots are not atomic, and project detection is heuristic. Actual AI agent discovery and effectiveness remain unmeasured. No claim of security certification, support for every package manager, or competitive superiority is made.
