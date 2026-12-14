# PlayGround

## Agentic orchestrator scaffold

A real multi-agent pipeline — planner → executor → verifier → router — with a safe tool registry, retry/abort routing, and a scripted-LLM evaluation harness that runs without an API key.

```bash
python3 -m unittest discover -s tests
python3 orchestrator_demo.py
```

The demo uses `mistral-small-latest` via the official SDK; set `MISTRAL_API_KEY` first (generate one at [console.mistral.ai](https://console.mistral.ai/api-keys)). `prompts/agentic-operator.md` contains a production-grade system prompt for autonomous coding/ops agents.

Layout:

- `orchestrator/llm.py` — `MistralLLM` (live) and `FakeLLM` (scripted, for tests)
- `orchestrator/tools.py` — tool registry with a sandboxed arithmetic evaluator
- `orchestrator/agents.py` — planner, executor, verifier, router prompts and logic
- `orchestrator/orchestrator.py` — the run loop and `RunReport`
- `tests/test_orchestrator.py` — 15 tests covering the happy path, retries, aborts, and malformed LLM output

<!-- omgithub:readme:start -->
## 🚀 Build, play, and remix with OMGithub

**Created using [OMGithub.com](https://omgithub.com).**

[![OMGithub](https://img.shields.io/badge/OMGithub-Open%20project-orange?style=for-the-badge)](https://omgithub.com/xhall-beep/PlayGround)
[![GitHub](https://img.shields.io/badge/GitHub-Source-181717?logo=github&style=for-the-badge)](https://github.com/xhall-beep/PlayGround)

- 🎮 [Open the project](https://omgithub.com/xhall-beep/PlayGround).
- ✨ [Remix this project](https://omgithub.com/?remix=xhall-beep%2FPlayGround).
- 💻 [Explore the source](https://github.com/xhall-beep/PlayGround).
- 🛠️ [Check build runs](https://github.com/xhall-beep/PlayGround/actions).
- 🐛 [Report an issue](https://github.com/xhall-beep/PlayGround/issues).
- 👤 [Explore the creator's projects](https://omgithub.com/xhall-beep).
- 🌍 [Create with OMGithub](https://omgithub.com).
<!-- omgithub:readme:end -->
