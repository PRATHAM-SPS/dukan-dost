"""Runs our tools through a REAL Pipecat pipeline, with a scripted stand-in for Gemini.

    .venv/bin/python tests/test_pipeline_tools.py

The stand-in LLM issues function calls exactly like Gemini would, so this checks that Pipecat
registers our FunctionSchema handlers, runs them, writes to PostgreSQL and feeds the results back
into the conversation context. It needs no Google access. Uses a throwaway database.
"""

import asyncio
import os
import subprocess
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

TEST_DB = "dukaandost_pipeline_test"
os.environ["DATABASE_URL"] = f"postgresql:///{TEST_DB}"
os.environ["PATH"] = "/opt/homebrew/opt/postgresql@17/bin" + os.pathsep + os.environ["PATH"]

from app import config, db  # noqa: E402

assert config.DATABASE_URL.endswith(TEST_DB), f"Refusing to run against {config.DATABASE_URL}"

from pipecat.frames.frames import EndFrame, FunctionCallFromLLM, LLMContextFrame, LLMRunFrame  # noqa: E402
from pipecat.pipeline.pipeline import Pipeline  # noqa: E402
from pipecat.pipeline.worker import PipelineParams, PipelineWorker  # noqa: E402
from pipecat.processors.aggregators.llm_context import LLMContext  # noqa: E402
from pipecat.processors.aggregators.llm_response_universal import LLMContextAggregatorPair  # noqa: E402
from pipecat.services.llm_service import LLMService  # noqa: E402
from pipecat.workers.runner import WorkerRunner  # noqa: E402

from app.tools import TOOLS  # noqa: E402


class ScriptedLLM(LLMService):
    """Issues one scripted function call per context frame, like a model calling tools in turn."""

    def __init__(self, steps, done: asyncio.Event):
        super().__init__()
        self._steps = list(steps)
        self._done = done
        self.called = []

    async def process_frame(self, frame, direction):
        await super().process_frame(frame, direction)
        if isinstance(frame, LLMContextFrame):
            if self._steps:
                name, args = self._steps.pop(0)
                self.called.append(name)
                await self.run_function_calls([
                    FunctionCallFromLLM(function_name=name, tool_call_id=f"call_{uuid.uuid4().hex[:8]}",
                                        arguments=args, context=frame.context)
                ])
            else:
                self._done.set()
        else:
            await self.push_frame(frame, direction)


failed = 0


def check(label, cond, detail=""):
    global failed
    print(("PASS " if cond else "FAIL ") + label + ("" if cond else f"  {detail}"))
    failed += 0 if cond else 1


async def main():
    await db.apply_schema(seed=True)
    pool = await db.init_pool()

    steps = [
        ("get_morning_briefing", {}),
        ("record_udhaar", {"customer_name": "Ramesh", "amount": 500, "note": "oil"}),
        ("get_customer_balance", {"customer_name": "Ramesh"}),
        ("draft_reminder", {"customer_name": "Ramesh", "language": "mr", "message": "Namaskar Ramesh, 1250 rupaye baaki aahet."}),
        ("decide_pending_action", {"action_id": 1, "approve": True}),
        ("record_payment", {"customer_name": "Nobody", "amount": 5}),  # error path
    ]
    done = asyncio.Event()
    llm = ScriptedLLM(steps, done)
    context = LLMContext(tools=TOOLS)
    user_agg, assistant_agg = LLMContextAggregatorPair(context)
    worker = PipelineWorker(Pipeline([user_agg, llm, assistant_agg]), params=PipelineParams())
    runner = WorkerRunner(handle_sigint=False)
    await runner.add_workers(worker)

    run_task = asyncio.create_task(runner.run())
    context.add_message({"role": "developer", "content": "start"})
    await worker.queue_frames([LLMRunFrame()])
    try:
        await asyncio.wait_for(done.wait(), 30)
    except asyncio.TimeoutError:
        check("all scripted tool calls finished in 30s", False, f"called so far: {llm.called}")
    await worker.queue_frames([EndFrame()])
    await asyncio.wait_for(run_task, 15)

    check("handlers auto-registered from FunctionSchema", llm.has_function("record_udhaar") and llm.has_function("decide_pending_action"))
    check("every scripted tool was called", llm.called == [s[0] for s in steps], llm.called)

    text = str(context.get_messages())
    check("tool results reached the conversation context", "balance_now" in text and "1250" in text, text[-300:])
    check("error results reach the context too", "No customer named" in text)

    ledger = await pool.fetchval("SELECT count(*) FROM ledger_entries WHERE note='oil'")
    check("udhaar written to PostgreSQL", ledger == 1, ledger)
    sent = await pool.fetchrow("SELECT status FROM pending_actions WHERE id=1")
    check("approval gate: reminder approved and sent", sent and sent["status"] == "sent", sent)
    out = await pool.fetchval("SELECT count(*) FROM outbox")
    check("approved reminder queued in outbox", out == 1, out)

    await db.close_pool()


def sh(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


if __name__ == "__main__":
    sh("dropdb", "--if-exists", TEST_DB)
    r = sh("createdb", TEST_DB)
    if r.returncode:
        sys.exit(f"Could not create test database: {r.stderr}")
    try:
        asyncio.run(main())
    finally:
        sh("dropdb", "--if-exists", TEST_DB)
    print("\nALL PASSED" if not failed else f"\n{failed} FAILED")
    sys.exit(1 if failed else 0)
