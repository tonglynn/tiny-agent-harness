# Tiny Agent Harness Lab

A small, provider-agnostic coding-agent harness built to study two common failure modes: oversized tool observations and repeated tool calls. The repository includes a safe tool layer, six hidden-test code-repair tasks, trajectory logging, and a four-way ablation study.

## Why this project exists

Agent changes should be measured, not judged by a few successful demos. This project starts with a reproducible evaluation suite, records every tool interaction, and changes one harness mechanism at a time.

## Highlights

- Implements a complete model → JSON action → tool → observation loop in plain Python.
- Works with any provider exposing an OpenAI-compatible `POST /chat/completions` endpoint.
- Exposes only scoped file operations and public test execution; arbitrary shell access is not available to the agent.
- Keeps hidden tests outside the agent workspace to reduce answer leakage.
- Compares observation compression and a repeated-action guard independently.
- Records task success, model calls, steps, repeated actions, format errors, observation size, latency, and full trajectories.
- Uses only the Python standard library at runtime.

## Architecture

```mermaid
flowchart TD
    I[Issue] --> A[Agent loop]
    A --> M[Compatible model API]
    M --> J[JSON action]
    J --> T[Scoped tools]
    T --> O[Observation]
    O --> H[Harness policies]
    H --> A
    A --> R[Trajectory and metrics]
```

## Failure modes and interventions

### 1. Oversized observations

The baseline sends complete test output back to the model. The compression policy keeps the beginning, end, and recent lines containing signals such as `error`, `failed`, `assert`, and `traceback`. Task T06 deliberately produces noisy output so this policy can be measured.

### 2. Repeated actions

The baseline executes identical actions without intervention. The repeat guard tracks consecutive identical structured actions. At the configured limit, it returns a deterministic warning instead of executing the tool again.

## Ablation design

| mode | observation compression | repeat guard |
|---|---:|---:|
| `baseline` | no | no |
| `compression_only` | yes | no |
| `repeat_guard_only` | no | yes |
| `optimized` | yes | yes |

All modes use the same model, prompt, tasks, temperature, and step budget. This isolates the effect of each harness policy.

## Preliminary ablation result

Each mode below was run once on the same six tasks. This is a complete four-way ablation, but it should still be treated as preliminary because there is only one run per task and mode.

| mode | resolved | rate | avg steps (range) | avg repeats | avg observation chars (range) |
|---|---:|---:|---:|---:|---:|
| `baseline` | 6/6 | 100.0% | 8.00 (6–12) | 0.17 | 1,782.3 (486–7,821) |
| `compression_only` | 6/6 | 100.0% | 9.83 (9–11) | 0.00 | 1,071.2 (555–3,117) |
| `repeat_guard_only` | 6/6 | 100.0% | 9.00 (7–11) | 0.00 | 1,826.2 (511–7,842) |
| `optimized` | 6/6 | 100.0% | 7.33 (6–10) | 0.00 | 550.8 (494–632) |

All four modes resolved every task. Compared with the baseline, compression alone reduced average sent observation characters by **39.9%**, but used **22.9% more steps** in this sample. The repeat guard alone removed the one observed repeat but did not reduce context volume or steps. The combined mode produced the best efficiency result: **69.1% fewer observation characters** and **8.4% fewer steps** than the baseline, with no loss in task success.

The combined result is consistent with a possible interaction between the policies, but one run is not enough to establish that claim. Model nondeterminism is a plausible alternative explanation. The next experiment is therefore three repeats per task and mode, followed by reporting means and ranges without discarding unsuccessful runs.

## Installation

Python 3.10 or newer is required.

### Windows PowerShell

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e .
python -m unittest discover -s tests -v
```

If PowerShell blocks the activation script:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.venv\Scripts\Activate.ps1
```

### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m unittest discover -s tests -v
```

## Model configuration

Never commit an API key. Set these variables in the current terminal session:

```powershell
$env:HARNESS_API_BASE="https://provider.example/v1"
$env:HARNESS_API_KEY="your-api-key"
$env:HARNESS_MODEL="your-model-id"
```

The base URL must not include `/chat/completions`. Verify the connection before running paid evaluations:

```powershell
python -m tiny_harness.check_api
```

## Run the evaluation

Start with one task per mode:

```powershell
python -m tiny_harness.eval --mode baseline --limit 1
python -m tiny_harness.eval --mode optimized --limit 1
```

Run the complete three-repeat ablation when the smoke test succeeds:

```powershell
python -m tiny_harness.eval --mode baseline --limit 6 --repeats 3
python -m tiny_harness.eval --mode compression_only --limit 6 --repeats 3
python -m tiny_harness.eval --mode repeat_guard_only --limit 6 --repeats 3
python -m tiny_harness.eval --mode optimized --limit 6 --repeats 3
```

Each mode produces 18 task-runs. Generate a Markdown summary with:

```powershell
python -m tiny_harness.report results/baseline.json results/compression_only.json results/repeat_guard_only.json results/optimized.json
```

## Evaluation protocol

1. Keep the model ID, task set, prompt, temperature, and step budget fixed.
2. Run a one-task smoke test before a paid batch.
3. Do not tune against hidden-test contents.
4. Preserve raw result JSON files so conclusions can be audited.
5. Report unsuccessful runs and limitations; do not select only favorable samples.

## Repository layout

```text
src/tiny_harness/   agent loop, model client, tools, evaluator, and reporter
evals/tasks.json    six code-repair tasks and hidden checks
tests/              deterministic unit tests with no API calls
results/summary.md  committed experiment summary and interpretation
results/*.json      generated raw trajectories, ignored by default
```

## Safety properties

- File paths are resolved against a temporary task directory and path traversal is rejected.
- The agent cannot invoke arbitrary shell commands.
- Public tests are run through a fixed tool interface.
- Hidden checks execute outside the workspace presented to the agent.
- Credentials are read from environment variables and are never included in trajectories.

This is an educational harness, not a hardened sandbox for untrusted production workloads. OS-level isolation, network egress controls, resource limits, and secret scanning would be required before running untrusted code at scale.

## Limitations and next steps

- Six synthetic tasks are useful for iteration but too small to establish broad coding-agent capability.
- Observation characters are a provider-independent proxy, not an exact tokenizer-based cost measurement.
- `temperature=0` reduces but does not eliminate nondeterminism.
- The harness currently executes tasks sequentially and has no retry/backoff policy.
- A stronger follow-up would add 20–30 tasks, token and monetary cost accounting, p50/p95 latency, malformed-tool adversarial cases, and a regression gate in CI using a deterministic mock model.

## Interview summary

> Built a provider-agnostic Python coding-agent harness and a hidden-test evaluation suite. Instrumented full tool trajectories and cost proxies, identified context bloat and repeated tool calls as failure modes, and designed a four-way ablation to measure observation compression and repeat guarding independently. In a preliminary six-task run, the optimized harness retained 100% task success while reducing observation characters by 69.1% and average steps by 8.4%.

## License

MIT
