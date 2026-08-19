# One-Week Release Checklist

## Day 1 — Understand the system

- Run all unit tests.
- Read `Agent.run()` in `src/tiny_harness/agent.py`.
- Explain the model, action, tool, observation, and trajectory in your own words.

Exit criterion: all eight unit tests pass and you can describe one agent loop without reading the code.

## Day 2 — Verify the model connection

- Set the three required environment variables locally.
- Run `python -m tiny_harness.check_api`.
- Run one baseline task before spending credits on a batch.

Exit criterion: the connection check succeeds and `results/baseline.json` is created.

## Day 3 — Inspect the failure modes

- Read `compress_observation()`.
- Read the repeat-guard branch in `Agent.run()`.
- Compare the four ablation modes.
- Inspect one saved trajectory and its metrics.

Exit criterion: you can explain why long observations and repeated actions consume an agent's budget.

## Day 4 — Run the ablation

- Run all six tasks in all four modes.
- Keep the model, tasks, prompt, temperature, and step budget unchanged.
- Generate the comparison table.
- If budget permits, collect three repeats per mode.

Exit criterion: every reported number can be traced to a saved JSON result.

## Day 5 — Publish and rehearse

- Replace the preliminary README table with the complete four-mode result.
- Add a short conclusion and an honest limitations paragraph.
- Confirm that no `.env` file or API key appears in the repository or Git history.
- Push to GitHub and confirm that CI passes.
- Rehearse a two-minute project explanation and one failure-trace walkthrough.

Exit criterion: a new reader can install, run, and understand the experiment using only the README.

## Minimum release standard

- Installation succeeds on a clean environment.
- Unit tests and GitHub Actions pass.
- At least one complete four-mode ablation is recorded.
- The README contains real results and experiment limitations.
- No credential appears in tracked files or Git history.
- You can explain every line of the resume bullet and one unsuccessful trajectory.

