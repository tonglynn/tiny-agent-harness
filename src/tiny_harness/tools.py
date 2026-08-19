from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass
class ToolResult:
    output: str
    returncode: int = 0


class SafeWorkspace:
    """File tools confined to one task directory; no arbitrary shell access."""

    def __init__(self, root: Path):
        self.root = root.resolve()

    def _resolve(self, relative: str) -> Path:
        candidate = (self.root / relative).resolve()
        if candidate != self.root and self.root not in candidate.parents:
            raise ValueError("Path escapes the task workspace")
        return candidate

    def execute(self, tool: str, args: dict) -> ToolResult:
        if tool == "list_files":
            files = [
                str(path.relative_to(self.root)).replace("\\", "/")
                for path in self.root.rglob("*")
                if path.is_file() and ".pytest_cache" not in path.parts
            ]
            return ToolResult("\n".join(sorted(files)))

        if tool == "read_file":
            path = self._resolve(str(args.get("path", "")))
            return ToolResult(path.read_text(encoding="utf-8"))

        if tool == "write_file":
            path = self._resolve(str(args.get("path", "")))
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(str(args.get("content", "")), encoding="utf-8")
            return ToolResult(f"Wrote {path.relative_to(self.root)}")

        if tool == "run_tests":
            test_files = sorted((self.root / "tests").glob("test_*.py"))
            if not test_files:
                return ToolResult("No public tests found", returncode=1)
            outputs: list[str] = []
            returncode = 0
            for test_file in test_files:
                completed = subprocess.run(
                    [sys.executable, str(test_file)],
                    cwd=self.root,
                    text=True,
                    capture_output=True,
                    timeout=30,
                )
                outputs.append(completed.stdout + completed.stderr)
                returncode = max(returncode, completed.returncode)
            outputs.append("PASS" if returncode == 0 else "FAILED")
            return ToolResult(output="\n".join(outputs), returncode=returncode)

        raise ValueError(f"Unknown tool: {tool}")


def parse_action(text: str) -> dict:
    """Accept plain JSON or a JSON object surrounded by model commentary."""
    text = text.strip()
    try:
        action = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end <= start:
            raise ValueError("Response did not contain a JSON action")
        action = json.loads(text[start : end + 1])
    if not isinstance(action, dict) or "tool" not in action:
        raise ValueError("Action must be an object containing 'tool'")
    action.setdefault("args", {})
    return action
