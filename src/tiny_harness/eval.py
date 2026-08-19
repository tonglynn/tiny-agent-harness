from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from .agent import Agent, AgentConfig
from .model import OpenAICompatibleModel


def materialize_task(task: dict, root: Path) -> Path:
    workspace = root / "workspace"
    for relative, content in task["files"].items():
        path = workspace / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return workspace


def score_task(task: dict, workspace: Path, root: Path) -> tuple[bool, str]:
    hidden = root / "hidden_tests"
    hidden.mkdir()
    test_file = hidden / "test_hidden.py"
    test_file.write_text(task["hidden_tests"], encoding="utf-8")
    env = os.environ.copy()
    env["PYTHONPATH"] = str(workspace)
    completed = subprocess.run(
        [sys.executable, str(test_file)],
        cwd=workspace,
        env=env,
        text=True,
        capture_output=True,
        timeout=30,
    )
    return completed.returncode == 0, (completed.stdout + completed.stderr)[-2000:]


def main() -> None:
    parser = argparse.ArgumentParser(description="Run TinyHarnessBench")
    parser.add_argument(
        "--mode",
        choices=["baseline", "compression_only", "repeat_guard_only", "optimized"],
        required=True,
    )
    parser.add_argument("--limit", type=int, default=6)
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--tasks", type=Path, default=Path("evals/tasks.json"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    if args.repeats < 1:
        parser.error("--repeats must be at least 1")
    tasks = json.loads(args.tasks.read_text(encoding="utf-8"))[: args.limit]
    model = OpenAICompatibleModel.from_env()
    results = []
    for repeat in range(1, args.repeats + 1):
        for task in tasks:
            with tempfile.TemporaryDirectory(prefix="tiny-harness-") as temp:
                root = Path(temp)
                workspace = materialize_task(task, root)
                run = Agent(model, workspace, AgentConfig(mode=args.mode)).run(task["issue"])
                passed, scorer_output = score_task(task, workspace, root)
                results.append(
                    {
                        "id": task["id"],
                        "category": task["category"],
                        "mode": args.mode,
                        "repeat": repeat,
                        "passed": passed,
                        "metrics": run["metrics"],
                        "trajectory": run["trajectory"],
                        "scorer_output": scorer_output,
                    }
                )
                print(
                    f"run {repeat}/{args.repeats} {task['id']}: "
                    f"{'PASS' if passed else 'FAIL'}"
                )

    output = args.output or Path("results") / f"{args.mode}.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    passed = sum(item["passed"] for item in results)
    print(f"Resolved task-runs: {passed}/{len(results)}; results: {output}")


if __name__ == "__main__":
    main()
