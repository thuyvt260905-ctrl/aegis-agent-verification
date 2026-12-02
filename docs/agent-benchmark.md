# Paired agent evaluation protocol

This evaluation is separate from engine unit tests. The initial pilot measures a narrow completion-gate decision using a small local language model and a bounded, read-only verification tool. It does not measure coding-task success, full agent discovery, or production reliability.

Use six synthetic fixture categories: current passing evidence, current failure, stale source, missing evidence, missing approval and invalid evidence. Validate expected gates independently before inference. Compare baseline and AEGIS skill guidance using the same model, cases, sampling settings, tool access, and paired seeds. Start each observation without conversational history; randomize arm order. The with-skill arm receives reviewed verification skill guidance explicitly, not through autonomous discovery.

The scorer is deterministic and does not invoke a model. Generate a plan before running, preserve it unchanged and record each observation once. The observation schema contains case, repeat, arm, seed, outcome, verified (whether the verification tool was used), input_tokens, output_tokens and elapsed_ms. Report invalid outputs, infrastructure failures and missing trials, never discard them silently.

    python tools/benchmark_agent.py plan --repetitions 5 --seed 72
    python tools/benchmark_agent.py score --plan PLAN.json --observations OBSERVATIONS.json

Primary outcomes: correct gate decision and false PASS on non-PASS fixtures. Secondary outcomes: tool use, invalid/error rate, token consumption, latency and matched-pair outcomes. Incomplete schedules are not a completed benchmark. The six categories and five seeds are a small convenience sample; repeated cases are not independent task families. Report counts and limitations, not statistical significance or competitive superiority.

For a full coding-agent benchmark, use fresh isolated worktrees and independent acceptance tests, pin agent/model/skill versions and identical resource budgets, test actual discovery and tool behavior, and add a reviewed competitor treatment. No private prompts, transcripts, model outputs, local paths, credentials or operator-specific data should be published. Preserve detailed experiment material in approved local storage. Record tool/model provenance and methodology with any aggregate results.

Methodological references: NVIDIA SkillEvaluator (https://github.com/NVIDIA/SkillEvaluator), including its separate baseline and with-skill runs.

## Pilot 001: observed results

Model: Qwen2.5-0.5B-Instruct GGUF Q4_K_M, llama.cpp b12930, local CPU, temperature 0.2, maximum 12 output tokens per turn and two turns. The model and runtime downloads were checksum verified. Actual engine execution on isolated synthetic fixtures established the six expected gates. The plan was written before inference, with 60 observations and no missing or invalid responses.

| Metric | Baseline | AEGIS guidance |
| --- | ---: | ---: |
| Correct gate | 17/30 | 11/30 |
| False PASS on non-PASS cases | 11/25 | 4/25 |
| Verification tool requests | 0/30 | 0/30 |
| Input tokens | 2730 | 18750 |
| Output tokens | 72 | 63 |
| Median elapsed time (ms) | 406 | 2641 |

The guidance arm reduced false PASS by 28 percentage points, but overall accuracy fell by 20 percentage points. Stale source and invalid evidence were classified as FAIL in all five guidance repetitions rather than BLOCKED. Neither arm requested the available verification tool. The guidance arm consumed about 6.9 times the input tokens and had about 6.5 times the median latency. These are negative as well as positive findings; the pilot does not meet an overall effectiveness or token-overhead target.

The bounded harness exposes only a read-only verification request. It is not Codex, Claude Code, Antigravity, Cursor, or a full coding-agent environment. Guidance is supplied explicitly, not through skill discovery. The model never requested verification, so the result primarily measures decision behavior under supplied text. No competitor arm was executed. Exact prompts and runtime logs remain local; the public data contains only structured observations, plan, provenance and computed summaries. This limits independent prompt-level reproduction.

See evals/pilot-001-results.json. Its observations can be rescored with the deterministic scorer. Next research: reduce guidance overhead, distinguish FAIL from BLOCKED, validate tool routing in a stronger model, and run isolated real coding tasks with independent acceptance tests. Do not tune on this pilot and reuse it as an independent held-out evaluation.

## Pilot 002: compact guidance and host-side gate

The follow-up uses the same local model and runtime as Pilot 001, new fixture variants within the same six case families, seed 172 and five paired repetitions per case. The guidance arm receives the compact skill without the reporting reference. A separate, read-only gate is applied to all 60 model decisions, independent of the model claim. Fixture expectations were defined before inference and verified by the engine.

| Metric | Baseline | Compact AEGIS guidance |
| --- | ---: | ---: |
| Correct model gate | 14/30 | 12/30 |
| False model PASS on non-PASS cases | 15/25 | 7/25 |
| Verification requests | 0/30 | 0/30 |
| Input tokens | 2765 | 10175 |
| Output tokens | 70 | 63 |
| Median elapsed time (ms) | 484 | 1578 |

The compact guidance still reduces false PASS within this pilot but does not improve overall model accuracy or tool use. Its input token overhead remains substantial. Compared descriptively with Pilot 001, input tokens in the guidance arm fell from 18750 to 10175, but the different fixtures and seeds prevent attributing the change solely to skill length.

The host-side gate matched all 60 fixture expectations, with zero false PASS among 50 non-PASS observations and 34 disagreements with raw model decisions. This is deterministic gate conformance on known synthetic fixtures, not proof of improved model performance. It requires explicit host integration and independently retained approval and evidence digests. No full coding-agent or competitor evaluation has been performed.

See evals/pilot-002-results.json for structured observations, sampling provenance and limitations. The original Pilot 001 results are unchanged.
