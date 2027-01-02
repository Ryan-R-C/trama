## 12. Evaluation

**RN-1001 — Hidden tests.** Each evaluation task MUST have tests that the agent does not see, run after the implementation.

**RN-1002 — Benchmark.** [Q 9.1, 9.2, 9.3] The benchmark MUST compare Trama with the same briefing in Claude Code without the skills, with a light model and a strong one, in three domains, with `BENCHMARK_RUNS` runs per combination.

**RN-1003 — Metrics.** Each run MUST record: hidden tests passed (%), layer contract violations, security findings, human interventions, tokens, cost in dollars, and minutes.

**RN-1004 — Pilot target.** [Q 9.4] In the new-product pilot, at least `PILOT_GREEN_TARGET` of the tasks MUST turn green without intervention after the plan's approval.

**RN-1005 — Bad results are published too.** Runs in which Trama did worse than the baseline MUST appear in the published report.
