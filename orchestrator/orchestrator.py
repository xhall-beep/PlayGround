from dataclasses import dataclass, field

from orchestrator.agents import Execution, Executor, Planner, Router, Verifier
from orchestrator.llm import LLM
from orchestrator.tools import Tool, default_registry


@dataclass
class StepRecord:
    step: dict
    attempts: int
    executions: list[Execution]
    status: str


@dataclass
class RunReport:
    goal: str
    plan: list[dict]
    records: list[StepRecord] = field(default_factory=list)
    status: str = "failed"

    def summary(self) -> str:
        lines = [f"goal: {self.goal}", f"status: {self.status}", "steps:"]
        for record in self.records:
            outcome = record.executions[-1].answer if record.executions else "no execution"
            lines.append(
                f"  [{record.status}] {record.step['description']} "
                f"(attempts={record.attempts}, result={outcome})"
            )
        return "\n".join(lines)


class Orchestrator:
    def __init__(
        self,
        llm: LLM,
        tools: dict[str, Tool] | None = None,
        max_retries: int = 2,
    ):
        self.planner = Planner(llm)
        self.executor = Executor(llm, tools if tools is not None else default_registry())
        self.verifier = Verifier(llm)
        self.router = Router(max_retries=max_retries)

    def run(self, goal: str) -> RunReport:
        plan = self.planner.plan(goal)
        report = RunReport(goal=goal, plan=plan)
        for index, step in enumerate(plan):
            attempts = 0
            executions: list[Execution] = []
            verdict = "FAIL"
            decision = "retry"
            while verdict != "PASS" and decision == "retry":
                attempts += 1
                feedback = executions[-1].answer if executions else None
                execution = self.executor.execute(step, feedback=feedback)
                executions.append(execution)
                verdict = self.verifier.verify(step, execution)
                if verdict != "PASS":
                    decision = self.router.decide(index, attempts)
            if verdict == "PASS":
                status = "success"
            elif decision == "skip":
                status = "skipped"
            else:
                status = "failed"
            report.records.append(
                StepRecord(
                    step=step,
                    attempts=attempts,
                    executions=executions,
                    status=status,
                )
            )
            if status == "failed":
                report.status = "failed"
                return report
        if plan and all(record.status == "success" for record in report.records):
            report.status = "completed"
        else:
            report.status = "partial"
        return report
