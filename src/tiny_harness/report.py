from __future__ import annotations

import argparse
import json
from pathlib import Path


def summarize(items: list[dict]) -> dict:
    count = len(items) or 1
    steps = [item["metrics"]["steps"] for item in items] or [0]
    repeats = [item["metrics"]["repeated_actions"] for item in items] or [0]
    characters = [item["metrics"]["sent_observation_chars"] for item in items] or [0]
    return {
        "task_runs": len(items),
        "unique_tasks": len({item["id"] for item in items}),
        "repeat_rounds": max((item.get("repeat", 1) for item in items), default=0),
        "resolved": sum(item["passed"] for item in items),
        "resolved_rate": round(sum(item["passed"] for item in items) / count, 3),
        "avg_steps": round(sum(steps) / count, 2),
        "min_steps": min(steps),
        "max_steps": max(steps),
        "avg_repeats": round(sum(repeats) / count, 2),
        "avg_chars": round(sum(characters) / count, 1),
        "min_chars": min(characters),
        "max_chars": max(characters),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("results", type=Path, nargs="+")
    args = parser.parse_args()
    rows = []
    for path in args.results:
        name = path.stem
        rows.append((name, summarize(json.loads(path.read_text(encoding="utf-8")))))
    print("| mode | resolved | rate | avg steps (range) | avg repeats | avg chars (range) |")
    print("|---|---:|---:|---:|---:|---:|")
    for name, row in rows:
        print(
            f"| {name} | {row['resolved']}/{row['task_runs']} | {row['resolved_rate']:.1%} | "
            f"{row['avg_steps']} ({row['min_steps']}-{row['max_steps']}) | "
            f"{row['avg_repeats']} | "
            f"{row['avg_chars']} ({row['min_chars']}-{row['max_chars']}) |"
        )


if __name__ == "__main__":
    main()
