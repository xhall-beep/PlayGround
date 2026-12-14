import json
from dataclasses import dataclass
from typing import Any

from orchestrator.llm import LLM
from orchestrator.tools import Tool


def extract_json(text: str, kind: str) -> Any:
    open_char, close_char = ("[", "]") if kind == "list" else ("{", "}")
    start = text.find(open_char)
    end = text.rfind(close_char)
    if start != -1 and end > start:
        try:
            return json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            pass
    raise ValueError(f"no valid {kind} JSON found in response: {text[:200]!r}")


PLAN_PROMPT = """You are the planner of an agentic system.

Goal: {goal}

Decompose the goal into 1 to 5 concrete, independently verifiable steps.
Respond with JSON only, a list of objects:
[
  {{"id": 1, "description": "...", "expected": "observable outcome for verification"}}
]
No prose outside the JSON."""


EXECUTE_PROMPT = """You are the executor of an agentic system.

Step: {description}
Expected outcome: {expected}
{feedback}

Available tools:
{tools}

Respond with JSON only, exactly one of:
{{"tool": "<tool name>", "args": {{"<param>": <value>}}}}
{{"answer": "<direct text answer when no tool is needed>"}}
No prose outside the JSON."""


VERIFY_PROMPT = """You are the verifier of an agentic system.

Step: {description}
Expected outcome: {expected}
Actual result: {result}

Judge whether the actual result satisfies the expected outcome.
Respond with exactly one word: PASS or FAIL."""


@dataclass
class Execution:
    answer: str
    tool: str | None = None
    error: str | None = None


class Planner:
    def __init__(self, llm: LLM):
        self.llm = llm

    def plan(self, goal: str) -> list[dict[str, Any]]:
        raw = self.llm.complete(PLAN_PROMPT.format(goal=goal))
        data = extract_json(raw, "list")
        plan = []
        for index, item in enumerate(data, start=1):
            if isinstance(item, dict):
                plan.append(
                    {
                        "id": item.get("id", index),
                        "description": str(item.get("description", "")).strip(),
                        "expected": str(item.get("expected", "")).strip(),
                    }
                )
            else:
                plan.append({"id": index, "description": str(item), "expected": ""})
        if not plan:
            raise ValueError("planner returned an empty plan")
        return plan


class Executor:
    def __init__(self, llm: LLM, tools: dict[str, Tool]):
        self.llm = llm
        self.tools = tools

    def execute(self, step: dict[str, Any], feedback: str | None = None) -> Execution:
        prompt = EXECUTE_PROMPT.format(
            description=step["description"],
            expected=step.get("expected") or "unspecified",
            feedback=f"Previous failed attempt: {feedback}" if feedback else "",
            tools="\n".join(tool.schema() for tool in self.tools.values()),
        )
        raw = self.llm.complete(prompt)
        try:
            data = extract_json(raw, "dict")
        except ValueError as exc:
            return Execution(answer=str(exc), tool=None, error="invalid_executor_json")
        if "answer" in data:
            return Execution(answer=str(data["answer"]), tool=None)
        tool_name = str(data.get("tool", ""))
        tool = self.tools.get(tool_name)
        if tool is None:
            return Execution(
                answer=f"unknown tool: {tool_name}",
                tool=tool_name,
                error="unknown_tool",
            )
        try:
            value = tool.call(**data.get("args", {}))
        except Exception as exc:
            return Execution(answer=f"tool error: {exc}", tool=tool_name, error="tool_error")
        return Execution(answer=str(value), tool=tool_name)


class Verifier:
    def __init__(self, llm: LLM):
        self.llm = llm

    def verify(self, step: dict[str, Any], execution: Execution) -> str:
        prompt = VERIFY_PROMPT.format(
            description=step["description"],
            expected=step.get("expected") or "unspecified",
            result=execution.answer,
        )
        raw = self.llm.complete(prompt).upper()
        if "PASS" in raw:
            return "PASS"
        return "FAIL"


class Router:
    def __init__(self, max_retries: int = 2):
        self.max_retries = max_retries

    def decide(self, step_index: int, attempts: int) -> str:
        if attempts <= self.max_retries:
            return "retry"
        if step_index == 0:
            return "abort"
        return "skip"
