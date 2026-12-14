import ast
import inspect
import operator
import time
from dataclasses import dataclass
from typing import Any, Callable


_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _eval_node(node: ast.AST) -> Any:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval_node(node.operand))
    raise ValueError(f"unsupported expression element: {type(node).__name__}")


def calculator(expression: str) -> float:
    return _eval_node(ast.parse(expression, mode="eval"))


def text_stats(text: str) -> dict[str, int]:
    words = text.split()
    return {
        "chars": len(text),
        "words": len(words),
        "lines": text.count("\n") + 1,
    }


def now_utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


@dataclass
class Tool:
    name: str
    description: str
    func: Callable[..., Any]

    def schema(self) -> str:
        params = ", ".join(inspect.signature(self.func).parameters)
        return f"{self.name}({params}) -> {self.description}"

    def call(self, **kwargs: Any) -> Any:
        return self.func(**kwargs)


def default_registry() -> dict[str, Tool]:
    tools = [
        Tool(
            name="calculator",
            description="evaluate an arithmetic expression and return the number",
            func=calculator,
        ),
        Tool(
            name="text_stats",
            description="return chars, words, and lines counts for a text",
            func=text_stats,
        ),
        Tool(
            name="now_utc",
            description="return the current UTC timestamp",
            func=now_utc,
        ),
    ]
    return {tool.name: tool for tool in tools}
