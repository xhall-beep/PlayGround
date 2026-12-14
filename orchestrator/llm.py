import os
from typing import Any, Protocol


class LLM(Protocol):
    def complete(self, prompt: str) -> str: ...


class MistralLLM:
    def __init__(self, model: str = "mistral-small-latest"):
        from mistralai.client import Mistral

        api_key = os.environ.get("MISTRAL_API_KEY")
        if not api_key:
            raise RuntimeError("MISTRAL_API_KEY is not set")
        self.model = model
        self._client = Mistral(api_key=api_key)

    def complete(self, prompt: str) -> str:
        response = self._client.chat.complete(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.choices[0].message.content


class FakeLLM:
    def __init__(self, script: dict[str, str] | None = None, default: str = ""):
        self.script = script or {}
        self.default = default
        self.calls: list[str] = []

    def complete(self, prompt: str) -> str:
        self.calls.append(prompt)
        for key, value in self.script.items():
            if key in prompt:
                return value
        return self.default


def as_json_response(payload: Any) -> str:
    import json

    return json.dumps(payload)
