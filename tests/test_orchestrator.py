import unittest

from orchestrator import FakeLLM, Orchestrator, extract_json
from orchestrator.tools import calculator, default_registry, text_stats


PLAN = (
    '[{"id": 1, "description": "multiply 1234 by 56 with the calculator",'
    ' "expected": "69104"},'
    ' {"id": 2, "description": "count words in the given sentence",'
    ' "expected": "word count reported"}]'
)

PLAN_WITH_PROSE = (
    'Here is the plan:\n```json\n'
    '[{"id": 1, "description": "compute the answer", "expected": "a number"}]\n'
    '```\nLet me know if you need changes.'
)

EXEC_TOOL_1 = '{"tool": "calculator", "args": {"expression": "1234*56"}}'
EXEC_TOOL_2 = '{"tool": "text_stats", "args": {"text": "agentic systems verify work"}}'
EXEC_DIRECT = '{"answer": "The word count is seven."}'
EXEC_UNKNOWN = '{"tool": "web_search", "args": {}}'
EXEC_BROKEN = "I think the best approach is to just do it."


def make_llm(**overrides):
    script = {
        "Judge whether": "PASS",
        "Decompose the goal": PLAN,
        "calculator": EXEC_TOOL_1,
        "text_stats": EXEC_TOOL_2,
        **overrides,
    }
    return FakeLLM(script=script)


class ToolTests(unittest.TestCase):
    def test_calculator_precedence(self):
        self.assertEqual(calculator("2+3*4"), 14)

    def test_calculator_rejects_non_arithmetic(self):
        with self.assertRaises(ValueError):
            calculator("__import__('os').system('true')")

    def test_text_stats(self):
        self.assertEqual(text_stats("one two\nthree"), {"chars": 13, "words": 3, "lines": 2})

    def test_registry_has_expected_tools(self):
        registry = default_registry()
        self.assertEqual(
            set(registry), {"calculator", "text_stats", "now_utc"}
        )


class ExtractJsonTests(unittest.TestCase):
    def test_plain_list(self):
        self.assertEqual(extract_json("[1, 2]", "list"), [1, 2])

    def test_list_wrapped_in_prose(self):
        self.assertEqual(extract_json(PLAN_WITH_PROSE, "list"), [
            {"id": 1, "description": "compute the answer", "expected": "a number"}
        ])

    def test_invalid_raises(self):
        with self.assertRaises(ValueError):
            extract_json("no json here", "dict")


class OrchestratorSuccessTests(unittest.TestCase):
    def test_full_pipeline(self):
        llm = make_llm()
        report = Orchestrator(llm).run("do the two steps")
        self.assertEqual(report.status, "completed")
        self.assertEqual(len(report.records), 2)
        self.assertEqual(report.records[0].executions[0].answer, "69104")
        self.assertEqual(report.records[0].executions[0].tool, "calculator")
        self.assertEqual(report.records[1].status, "success")
        self.assertEqual(len(llm.calls), 5)

    def test_plan_with_surrounding_prose(self):
        llm = make_llm(**{"Decompose the goal": PLAN_WITH_PROSE, "text_stats": EXEC_DIRECT})
        report = Orchestrator(llm).run("goal")
        self.assertEqual(report.status, "completed")
        self.assertEqual(report.plan[0]["description"], "compute the answer")


class OrchestratorRetryTests(unittest.TestCase):
    def test_retry_then_success(self):
        verdicts = iter(["FAIL", "FAIL", "PASS", "PASS"])

        class Alternating(FakeLLM):
            def complete(self, prompt):
                if "Judge whether" in prompt:
                    return next(verdicts)
                return super().complete(prompt)

        llm = Alternating(script=make_llm().script)
        report = Orchestrator(llm, max_retries=2).run("goal")
        self.assertEqual(report.status, "completed")
        self.assertEqual(report.records[0].attempts, 3)

    def test_first_step_failure_aborts(self):
        llm = make_llm(**{"Judge whether": "FAIL"})
        report = Orchestrator(llm, max_retries=1).run("goal")
        self.assertEqual(report.status, "failed")
        self.assertEqual(report.records[0].status, "failed")
        self.assertEqual(report.records[0].attempts, 2)

    def test_later_step_skip_continues(self):
        verdicts = iter(["PASS", "FAIL", "FAIL", "FAIL", "PASS"])

        class Alternating(FakeLLM):
            def complete(self, prompt):
                if "Judge whether" in prompt:
                    return next(verdicts)
                return super().complete(prompt)

        llm = Alternating(script=make_llm().script)
        report = Orchestrator(llm, max_retries=1).run("goal")
        self.assertEqual(report.status, "partial")
        self.assertEqual(report.records[0].status, "success")
        self.assertEqual(report.records[1].status, "skipped")


class OrchestratorRobustnessTests(unittest.TestCase):
    def test_unknown_tool_reported_as_failure_input(self):
        llm = make_llm(calculator=EXEC_UNKNOWN, verifier="PASS")
        report = Orchestrator(llm).run("goal")
        self.assertEqual(report.status, "completed")
        self.assertIn("unknown tool", report.records[0].executions[0].answer)

    def test_unparseable_executor_answer_still_runs(self):
        llm = make_llm(calculator=EXEC_BROKEN, verifier="PASS")
        report = Orchestrator(llm).run("goal")
        self.assertEqual(report.status, "completed")
        self.assertEqual(
            report.records[0].executions[0].error, "invalid_executor_json"
        )

    def test_tool_exception_is_captured(self):
        llm = make_llm(
            calculator='{"tool": "calculator", "args": {"expression": "1/0"}}',
            verifier="PASS",
        )
        report = Orchestrator(llm).run("goal")
        self.assertIn("tool error", report.records[0].executions[0].answer)


if __name__ == "__main__":
    unittest.main()
