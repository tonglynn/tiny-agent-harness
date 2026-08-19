# Ablation Study Summary

## Objective

This experiment measures two harness-level interventions independently and in combination:

1. **Observation compression** reduces the amount of tool output returned to the model while preserving error-bearing lines.
2. **Repeat guarding** blocks consecutive identical tool actions after a configurable threshold.

The experiment uses a 2 × 2 ablation so that each intervention can be compared with the unchanged baseline.

## Experimental setup

| setting | value |
|---|---|
| Evaluation date | 2026-08-19 |
| Tasks | 6 synthetic Python code-repair tasks |
| Repeats | 1 run per task and mode |
| Task-runs | 24 total |
| Temperature | 0 |
| Maximum agent steps | 12 |
| Model interface | OpenAI-compatible `POST /chat/completions` |
| Runtime | Python 3.12 on Windows |

The model, prompt, task set, tool definitions, temperature, and step budget were held constant across all four modes. Only the two harness policies changed.

## Results

| mode | resolved | rate | avg steps (range) | avg repeats | avg observation chars (range) |
|---|---:|---:|---:|---:|---:|
| `baseline` | 6/6 | 100.0% | 8.00 (6–12) | 0.17 | 1,782.3 (486–7,821) |
| `compression_only` | 6/6 | 100.0% | 9.83 (9–11) | 0.00 | 1,071.2 (555–3,117) |
| `repeat_guard_only` | 6/6 | 100.0% | 9.00 (7–11) | 0.00 | 1,826.2 (511–7,842) |
| `optimized` | 6/6 | 100.0% | 7.33 (6–10) | 0.00 | 550.8 (494–632) |

## Changes relative to the baseline

| mode | avg-step change | observation-character change | observed outcome |
|---|---:|---:|---|
| `compression_only` | +22.9% | **−39.9%** | Lower context volume, but more steps in this sample |
| `repeat_guard_only` | +12.5% | +2.5% | Removed the only observed repeat; no efficiency gain |
| `optimized` | **−8.4%** | **−69.1%** | Best combined efficiency with unchanged task success |

## Interpretation

All four modes resolved every task, so none of the interventions reduced task success in this sample. Observation compression achieved its intended direct effect: it reduced the average amount of observation text sent back to the model. The repeat guard also behaved as designed, but repeated actions were too rare in the baseline to demonstrate a meaningful aggregate benefit.

The combined mode produced the lowest average step count and observation volume. This is consistent with a possible interaction between the policies, but the current experiment does not establish causality because each task-mode pair was run only once. Model nondeterminism could also explain part of the difference.

## Limitations

- The benchmark contains only six synthetic tasks.
- Each task-mode pair was run once, so uncertainty cannot be estimated reliably.
- Observation characters are a provider-independent context proxy, not exact tokens or monetary cost.
- Only one repeated action occurred in the baseline, limiting the power of the repeat-guard evaluation.
- The tasks do not represent the diversity or scale of production repositories.

## Next experiment

1. Run three repeats for every task and mode.
2. Report the mean and range without removing unsuccessful runs.
3. Add one or two adversarial tasks designed to induce repeated tool calls.
4. Add exact input/output token accounting when the provider exposes usage metadata.
5. Preserve sanitized raw JSON outputs alongside this summary for auditability.

## Reproduction

```powershell
python -m tiny_harness.eval --mode baseline --limit 6 --repeats 3
python -m tiny_harness.eval --mode compression_only --limit 6 --repeats 3
python -m tiny_harness.eval --mode repeat_guard_only --limit 6 --repeats 3
python -m tiny_harness.eval --mode optimized --limit 6 --repeats 3
python -m tiny_harness.report results\baseline.json results\compression_only.json results\repeat_guard_only.json results\optimized.json
```
