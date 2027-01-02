## 13. Parameters

| Parameter | Default | Used in | Source |
|---|---|---|---|
| `MAX_QUESTIONS_PER_BLOCK` | 4 | RN-303 | [Q 3.3] |
| `MAX_FILES_PER_TASK` | 5 | RN-402 | [Q 3.5] |
| `HOOK_TIMEOUT_MS` | 200 | RN-701 | [Q 5.4] |
| `MAX_STOP_RETRIES` | 3 | RN-705 | [Q 5.3] |
| `STOP_OUTPUT_LINES` | 40 | RN-705 | plan |
| `CI_WARN_DAYS` | 7 | RN-810 | [Q 7.6] |
| `MAX_TURNS_PLAN` | 40 | RN-906 | [Q 8.6] |
| `MAX_TURNS_IMPLEMENT` | 60 | RN-906 | [Q 8.6] |
| `JOB_TIMEOUT_MIN` | 45 | RN-906 | [Q 8.6] |
| `DOCS_LANGUAGE` | pt-BR | RN-105 | [Q 1.9] |
| `PILOT_GREEN_TARGET` | 0.70 | RN-1004 | [Q 9.4] |
| `BENCHMARK_RUNS` | 3 | RN-1002 | [Q 9.3] |

Each scaffold MAY change a parameter in the `[params]` section of `.trama/config.toml`. The CLI MUST use the default from this table when the parameter is not there.
