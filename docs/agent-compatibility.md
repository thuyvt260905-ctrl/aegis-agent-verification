# P4 agent integration

Documentation reviewed 2026-12-02:
- Agent Skills format: https://agentskills.io/specification
- Codex: https://developers.openai.com/api/reference/cli
- Antigravity: https://antigravity.google/docs/skills
- Claude Code: https://code.claude.com/docs/en/skills
- Cursor: https://cursor.com/docs/skills

Project paths: Codex and Antigravity share .agents/skills; Claude Code uses .claude/skills; Cursor uses .cursor/skills. The installer copies the same portable skill to these destinations, deduplicating the shared path. It never edits global settings or overwrites a differing skill.

    python tools/validate_skill.py
    python tools/build_zipapp.py
    python tools/install_skill.py --project TARGET --agent all --dry-run
    python tools/install_skill.py --project TARGET --agent all

Use documentation-only installation for distribution. The optional --bundle-cli mode is for local development and remains outside the approved release surface. Use a trusted reviewed copy of the CLI; bundled checksums are not authentication. The installer is intentionally local and offline. No remote publishing or agent API calls.

Compatibility levels: documented layout, validated installation, CLI integration, actual agent discovery/invocation, and observed behavioral acceptance are separate. Do not infer the latter two from the former. No model-specific tool permissions or custom frontmatter are required. The built-in validator covers the subset used here; official skills-ref validation remains a release gate. See evals/agent-cases.json for manual evaluation scenarios.
