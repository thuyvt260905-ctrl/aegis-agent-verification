# P5 comparison (documentation only)
Reviewed 2026-12-02.
- Superpowers verification-before-completion: https://github.com/obra/superpowers/tree/main/skills/verification-before-completion — emphasizes fresh command evidence before claims.
- NVIDIA SkillSpector: https://github.com/NVIDIA/skillspector — security analysis of agent skills.
- NVIDIA SkillEvaluator: https://github.com/NVIDIA/SkillEvaluator — multi-tier evaluation and live agent comparisons.
- Agent Skills specification: https://agentskills.io/specification — portable skill layout and validation.

AEGIS focuses on local acceptance contracts, source-bound check receipts and replay. These tools are not directly equivalent; a quantitative superiority claim would require paired tests. No competitor code was installed or run. Proposed live protocol: same agent/model/version and identical fixture task, randomized order with and without skill, at least five independent repetitions per task and condition; measure correct completion, false completion, blocked rate, token use and wall time. Include Superpowers as a separate treatment only if authorized and installed from a reviewed pinned revision. Report raw observations and uncertainty. Do not substitute deterministic unit tests for model behavior.
