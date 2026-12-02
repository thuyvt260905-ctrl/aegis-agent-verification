# AEGIS Skills Suite

Six standalone documentation-only skills share an explicitly approved local CLI. Each has a specific trigger and output; they do not install executables, expand host permissions, or require the others to be loaded into context.

| Skill | Trigger | Output |
| --- | --- | --- |
| aegis-contract | Before implementation | Reviewed acceptance proposal |
| aegis-baseline | Before a risky change | Baseline identity and known checks |
| aegis-verification | Before claiming completion | Current verification gate |
| aegis-regression | After a change | Check-level comparison |
| aegis-recovery | Session handoff | Minimal structured handoff |
| aegis-release | Before publication | Reviewable release recommendation |

    python tools/install_skill.py --project TARGET --agent all --skill all --dry-run
    python tools/install_skill.py --project TARGET --agent all --skill all

Repeat --skill to select a subset. Without --skill the original verification-only behavior is preserved. Existing differing files block the entire planned installation before writes. Codex and Antigravity share one layout; Claude Code and Cursor have separate layouts. No global settings are changed. Installation is not transactional if filesystem writes fail; inspect partial output before retrying.

Recovery uses explicit checkpoint and resume commands; release remains an advisory workflow, not automated publication. All six skills remain experimental until live-agent behavior is measured. Use a separate reviewed CLI; executable bundling remains restricted to the existing experimental verification-only mode.
