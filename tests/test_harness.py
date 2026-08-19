import tempfile
import unittest
from pathlib import Path

from tiny_harness.agent import Agent, AgentConfig, compress_observation
from tiny_harness.model import ScriptedModel
from tiny_harness.report import summarize
from tiny_harness.tools import SafeWorkspace, parse_action


class HarnessTests(unittest.TestCase):
    def test_parse_action_with_commentary(self):
        action = parse_action('I will inspect. {"tool":"list_files","args":{}}')
        self.assertEqual(action["tool"], "list_files")

    def test_workspace_blocks_path_escape(self):
        with tempfile.TemporaryDirectory() as temp:
            workspace = SafeWorkspace(Path(temp))
            with self.assertRaises(ValueError):
                workspace.execute("read_file", {"path": "../secret.txt"})

    def test_observation_compression_preserves_error(self):
        text = "start\n" + ("noise\n" * 1000) + "AssertionError: expected 2\nend"
        compressed = compress_observation(text, 400)
        self.assertLessEqual(len(compressed), 400)
        self.assertIn("AssertionError", compressed)

    def test_agent_can_write_and_finish(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            model = ScriptedModel(
                [
                    '{"tool":"write_file","args":{"path":"answer.py","content":"VALUE = 2\\n"}}',
                    '{"tool":"finish","args":{"summary":"done"}}',
                ]
            )
            run = Agent(model, root, AgentConfig(max_steps=3)).run("Create answer.py")
            self.assertEqual((root / "answer.py").read_text(), "VALUE = 2\n")
            self.assertTrue(run["metrics"]["finished"])

    def test_repeat_guard_stops_third_identical_action(self):
        with tempfile.TemporaryDirectory() as temp:
            repeated = '{"tool":"list_files","args":{}}'
            model = ScriptedModel([repeated, repeated, repeated, '{"tool":"finish","args":{}}'])
            run = Agent(
                model,
                Path(temp),
                AgentConfig(max_steps=4, mode="optimized", repeat_limit=2),
            ).run("Inspect")
            self.assertEqual(run["metrics"]["repeated_actions"], 2)
            self.assertIn("REPEAT GUARD", run["trajectory"][2]["observation"])

    def test_ablation_modes_toggle_one_feature_at_a_time(self):
        baseline = AgentConfig(mode="baseline")
        compression = AgentConfig(mode="compression_only")
        repeat_guard = AgentConfig(mode="repeat_guard_only")
        optimized = AgentConfig(mode="optimized")
        self.assertFalse(baseline.compression_enabled)
        self.assertFalse(baseline.repeat_guard_enabled)
        self.assertTrue(compression.compression_enabled)
        self.assertFalse(compression.repeat_guard_enabled)
        self.assertFalse(repeat_guard.compression_enabled)
        self.assertTrue(repeat_guard.repeat_guard_enabled)
        self.assertTrue(optimized.compression_enabled)
        self.assertTrue(optimized.repeat_guard_enabled)

    def test_unknown_ablation_mode_is_rejected(self):
        with self.assertRaises(ValueError):
            AgentConfig(mode="magic")

    def test_report_summarizes_repeated_runs(self):
        items = [
            {
                "id": "T01",
                "repeat": 1,
                "passed": True,
                "metrics": {"steps": 4, "repeated_actions": 0, "sent_observation_chars": 100},
            },
            {
                "id": "T01",
                "repeat": 2,
                "passed": False,
                "metrics": {"steps": 6, "repeated_actions": 2, "sent_observation_chars": 300},
            },
        ]
        row = summarize(items)
        self.assertEqual(row["task_runs"], 2)
        self.assertEqual(row["unique_tasks"], 1)
        self.assertEqual(row["resolved_rate"], 0.5)
        self.assertEqual(row["avg_steps"], 5.0)
        self.assertEqual(row["avg_repeats"], 1.0)
        self.assertEqual(row["avg_chars"], 200.0)


if __name__ == "__main__":
    unittest.main()
