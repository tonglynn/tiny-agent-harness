from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from .model import Model
from .tools import SafeWorkspace, parse_action


SYSTEM_PROMPT = """You are a coding agent. Fix the issue inside the task workspace.
Return exactly one JSON action per turn, using one of these tools:
{"tool":"list_files","args":{}}
{"tool":"read_file","args":{"path":"relative/path.py"}}
{"tool":"write_file","args":{"path":"relative/path.py","content":"complete new file content"}}
{"tool":"run_tests","args":{}}
{"tool":"finish","args":{"summary":"what you changed"}}
Inspect relevant files, make the smallest correct change, run tests, then finish.
Never use Markdown fences. Paths must be relative to the workspace.
"""


@dataclass
class AgentConfig:
    max_steps: int = 12
    mode: str = "optimized"
    max_observation_chars: int = 2400
    repeat_limit: int = 2

    def __post_init__(self) -> None:
        valid_modes = {"baseline", "compression_only", "repeat_guard_only", "optimized"}
        if self.mode not in valid_modes:
            raise ValueError(f"Unknown mode {self.mode!r}; choose one of {sorted(valid_modes)}")

    @property
    def compression_enabled(self) -> bool:
        return self.mode in {"compression_only", "optimized"}

    @property
    def repeat_guard_enabled(self) -> bool:
        return self.mode in {"repeat_guard_only", "optimized"}


@dataclass
class RunMetrics:
    steps: int = 0
    model_calls: int = 0
    repeated_actions: int = 0
    format_errors: int = 0
    raw_observation_chars: int = 0
    sent_observation_chars: int = 0
    elapsed_seconds: float = 0.0
    finished: bool = False


def compress_observation(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    important = [
        line for line in text.splitlines()
        if any(word in line.lower() for word in ("error", "failed", "assert", "traceback"))
    ]
    important_text = "\n".join(important[-8:])
    separator = "\n... observation compressed ...\n"
    tail_separator = "\n... tail ...\n"
    important_budget = min(len(important_text), max(60, limit // 3))
    remaining = max(0, limit - len(separator) - len(tail_separator) - important_budget)
    head_budget = remaining // 2
    tail_budget = remaining - head_budget
    return (
        text[:head_budget]
        + separator
        + important_text[-important_budget:]
        + tail_separator
        + text[-tail_budget:]
    )[:limit]


class Agent:
    def __init__(self, model: Model, workspace: Path, config: AgentConfig | None = None):
        self.model = model
        self.workspace = SafeWorkspace(workspace)
        self.config = config or AgentConfig()

    def run(self, issue: str) -> dict:
        started = time.monotonic()
        metrics = RunMetrics()
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Issue:\n{issue}"},
        ]
        trajectory: list[dict] = []
        last_signature = ""
        consecutive_repeats = 0

        for step in range(1, self.config.max_steps + 1):
            metrics.steps = step
            metrics.model_calls += 1
            response = self.model.complete(messages)
            messages.append({"role": "assistant", "content": response})
            try:
                action = parse_action(response)
            except (ValueError, json.JSONDecodeError) as exc:
                metrics.format_errors += 1
                observation = f"FORMAT ERROR: {exc}. Return one valid JSON action."
                messages.append({"role": "user", "content": observation})
                trajectory.append({"step": step, "response": response, "observation": observation})
                continue

            if action["tool"] == "finish":
                metrics.finished = True
                trajectory.append({"step": step, "action": action, "observation": "finished"})
                break

            signature = json.dumps(action, sort_keys=True, ensure_ascii=False)
            if signature == last_signature:
                consecutive_repeats += 1
                metrics.repeated_actions += 1
            else:
                consecutive_repeats = 0
            last_signature = signature

            if self.config.repeat_guard_enabled and consecutive_repeats >= self.config.repeat_limit:
                observation = "REPEAT GUARD: choose a different action or finish the task."
            else:
                try:
                    result = self.workspace.execute(action["tool"], action.get("args", {}))
                    observation = f"returncode={result.returncode}\n{result.output}"
                except Exception as exc:
                    observation = f"TOOL ERROR: {type(exc).__name__}: {exc}"

            metrics.raw_observation_chars += len(observation)
            if self.config.compression_enabled:
                observation = compress_observation(observation, self.config.max_observation_chars)
            metrics.sent_observation_chars += len(observation)
            messages.append({"role": "user", "content": f"Tool observation:\n{observation}"})
            trajectory.append({"step": step, "action": action, "observation": observation})

        metrics.elapsed_seconds = round(time.monotonic() - started, 3)
        return {"metrics": asdict(metrics), "trajectory": trajectory}
