import sys

from orchestrator import MistralLLM, Orchestrator

GOAL = (
    "Compute 1234*56 with the calculator, then report how many words and characters "
    "are in the sentence 'Agentic systems verify their own work before reporting success'."
)


def main() -> None:
    try:
        llm = MistralLLM()
    except RuntimeError as exc:
        sys.exit(f"{exc}\nGet a key at https://console.mistral.ai/api-keys")
    report = Orchestrator(llm).run(GOAL)
    print(report.summary())


if __name__ == "__main__":
    main()
