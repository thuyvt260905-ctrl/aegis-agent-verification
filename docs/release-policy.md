# Public release policy

Use a clean release tree, not the history of internal working repositories. All public content must be professional English, except intentional localized documentation.

Before publication:
- Allowlist source, documentation, tests, synthetic fixtures and release metadata.
- Exclude personal conversations, private prompts, local paths, credentials, internal customer data, unrelated workspaces and temporary logs.
- Inspect tracked files, staged changes, generated artifacts, and all history intended for publication.
- Run secret scanning (for example Gitleaks), dependency/license review and a manual privacy review. Rotate any exposed credentials; deletion alone is insufficient.
- Review third-party attributions; use only licensed material.
- Run clean-clone installation and regression tests, then record actual results.
- Publish only after authorized review. Use the revision-specific release gate described in [release readiness](release-readiness.md). Do not publish or label stable without separate authorization and review.

Technical SKILL.md instructions are public deliverables; author them from scratch and keep them professional.
