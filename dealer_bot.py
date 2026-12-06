"""The voice assistant that phones a dealer (Plivo audio stream in and out, one Gemini Live speech-to-speech session in the middle).

Started by the /plivo/ws websocket in dashboard/app.py once Plivo connects the call. It knows only the order the owner
approved (see prompts.build_dealer_prompt), has one tool (`finish_call`), and hands the transcript to
`dealer_calls.finalize()` when the call ends.
"""

import asyncio

from fastapi import WebSocket
from loguru import logger

from pipecat.adapters.llm.schemas.function_schema import FunctionSchema
from pipecat.frames.frames import EndWorkerFrame, LLMRunFrame, TTSAudioRawFrame
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.worker import PipelineParams, PipelineWorker, ProcessorUnusablePolicy
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import (
    AssistantTurnStoppedMessage, LLMContextAggregatorPair, LLMUserAggregatorParams, UserTurnMessageAddedMessage)
from pipecat.processors.frame_processor import FrameDirection
from pipecat.runner.utils import parse_telephony_websocket
from pipecat.serializers.plivo import PlivoFrameSerializer
from pipecat.adapters.llm.schemas.tools_schema import ToolsSchema
from pipecat.services.google.gemini_live.llm import GeminiLiveLLMService
from pipecat.services.google.gemini_live.vertex.llm import GeminiLiveVertexLLMService
from pipecat.services.llm_service import FunctionCallParams
from pipecat.transports.websocket.fastapi import FastAPIWebsocketParams, FastAPIWebsocketTransport
from pipecat.workers.runner import WorkerRunner

import os

import time

from app import config, dealer_calls, db, voices
from app.prompts import build_dealer_prompt, dealer_greeting

def _finish_call_tool(handler) -> FunctionSchema:
    return FunctionSchema(
    name="finish_call",
    description="Call this together with your goodbye, in the same reply, at the very end of the dealer call, to record what the dealer said and end the call.",
    properties={
        "outcome": {"type": "string", "enum": ["confirmed", "partial", "declined", "unavailable", "callback_later"],
                    "description": "confirmed = every item accepted; partial = some accepted; declined = refused; "
                                   "unavailable = nothing in stock; callback_later = no decision (or voicemail)."},
        "confirmed_items": {"type": "string", "description": "Items and quantities the dealer agreed to supply."},
        "unavailable_items": {"type": "string", "description": "Items that are out of stock or short."},
        "total_price": {"type": "number", "description": "Total price in rupees the dealer quoted, if any."},
        "delivery": {"type": "string", "description": "When it will be delivered, as the dealer said."},
        "notes": {"type": "string", "description": "Anything else: advance asked, extra items the dealer tried to sell (and that you declined), callback time."},
    },
    required=["outcome"],
    handler=handler,
)


async def run_dealer_call(websocket: WebSocket, order_id: int) -> None:
    t0 = time.monotonic()
    order = await db.get_order(order_id)
    if not order or order["status"] != "calling":
        await websocket.close()
        return
    shop = await db.shop_info(order["shop_id"])
    voice = shop["voice"]
    owner_language = shop["language"]

    _kind, call_data = await parse_telephony_websocket(websocket)
    serializer = PlivoFrameSerializer(stream_id=call_data["stream_id"], call_id=call_data["call_id"],
                                      auth_id=config.PLIVO_AUTH_ID, auth_token=config.PLIVO_AUTH_TOKEN)
    transport = FastAPIWebsocketTransport(
        websocket=websocket,
        params=FastAPIWebsocketParams(audio_in_enabled=True, audio_out_enabled=True, add_wav_header=False, serializer=serializer))

    gender = {"female": "Speak as a woman: use feminine verb forms.", "male": "Speak as a man: use masculine verb forms."}.get(
        voices.BY_ID[voice].gender, "")
    task = dealer_calls._openings.pop(order_id, None)
    opening, opening_audio = ("", b"")
    if task:
        try:
            opening, opening_audio = await asyncio.wait_for(task, 4)
        except Exception:
            pass
    prompt = build_dealer_prompt(order, shop["owner"], shop["shop"], gender, tagged=False, opening=opening)

    result: dict = {}
    transcript: list[dict] = []
    state = {"finished": False}

    async def _end_soon(worker_: PipelineWorker, delay: float):
        await asyncio.sleep(delay)
        await worker_.queue_frame(EndWorkerFrame())

    async def finish_call(params: FunctionCallParams):
        result.update({k: v for k, v in params.arguments.items() if v not in (None, "")})
        state["finished"] = True
        await params.result_callback({"ok": True})
        asyncio.create_task(_end_soon(worker, 10))  # safety net; normally the call ends as soon as the goodbye has been spoken

    tools = ToolsSchema(standard_tools=[_finish_call_tool(finish_call)])
    if config.HAS_SERVICE_ACCOUNT:
        llm = GeminiLiveVertexLLMService(
            credentials_path=config.SERVICE_ACCOUNT_FILE, project_id=config.GOOGLE_PROJECT_ID, location=config.VERTEX_LOCATION_LIVE,
            settings=GeminiLiveVertexLLMService.Settings(system_instruction=prompt, voice=voice), tools=tools,
            inference_on_context_initialization=False)  # the opening line is played from a recording; the model answers the dealer
    else:
        llm = GeminiLiveLLMService(
            api_key=os.environ["GOOGLE_API_KEY"],
            settings=GeminiLiveLLMService.Settings(system_instruction=prompt, voice=voice), tools=tools,
            inference_on_context_initialization=False)

    context = LLMContext()
    user_agg, assistant_agg = LLMContextAggregatorPair(context)
    pipeline = Pipeline([transport.input(), user_agg, llm, transport.output(), assistant_agg])
    worker = PipelineWorker(pipeline, params=PipelineParams(audio_in_sample_rate=8000, audio_out_sample_rate=8000, enable_metrics=False),
                            idle_timeout_secs=60, processor_unusable_policy=ProcessorUnusablePolicy.END)
    runner = WorkerRunner(handle_sigint=False)
    await runner.add_workers(worker)
    logger.info(f"Dealer call {order_id}: audio stream ready after {time.monotonic() - t0:.1f}s")

    @transport.event_handler("on_client_connected")
    async def on_connected(_t, _c):
        logger.info(f"Dealer picked up: order {order_id} ({order['dealer']}), greeting after {time.monotonic() - t0:.1f}s")
        await dealer_calls.on_connected(order_id)
        if opening_audio:  # the bot speaks first, at once: this sentence is already recorded
            await worker.queue_frames([TTSAudioRawFrame(audio=opening_audio, sample_rate=8000, num_channels=1)])
            transcript.append({"role": "assistant", "text": opening})
            dealer_calls.bridge_for(order["shop_id"]).publish({"type": "dealer_call", "state": "transcript", "role": "assistant", "text": opening, "order_id": order_id})
            context.add_message({"role": "assistant", "content": opening})  # so the model knows what the dealer has heard
            await worker.queue_frames([LLMRunFrame()])  # starts the session from that context; it does not make the model speak
        else:  # no recording: let the live model open the call
            context.add_message({"role": "developer", "content": dealer_greeting()})
            await worker.queue_frames([LLMRunFrame()])

    @transport.event_handler("on_client_disconnected")
    async def on_disconnected(_t, _c):
        logger.info(f"Dealer hung up: order {order_id}")
        await runner.cancel()

    @user_agg.event_handler("on_user_turn_message_added")
    async def on_user(_a, m: UserTurnMessageAddedMessage):
        transcript.append({"role": "dealer", "text": m.content})
        dealer_calls.bridge_for(order["shop_id"]).publish({"type": "dealer_call", "state": "transcript", "role": "dealer", "text": m.content, "order_id": order_id})

    @assistant_agg.event_handler("on_assistant_turn_stopped")
    async def on_assistant(_a, m: AssistantTurnStoppedMessage):
        if m.content.strip():
            transcript.append({"role": "assistant", "text": m.content})
            dealer_calls.bridge_for(order["shop_id"]).publish({"type": "dealer_call", "state": "transcript", "role": "assistant", "text": m.content, "order_id": order_id})
        if state["finished"]:
            asyncio.create_task(_end_soon(worker, 1.5))  # goodbye spoken: hang up

    try:
        await asyncio.wait_for(runner.run(), config.DEALER_CALL_MAX_SECS)
    except asyncio.TimeoutError:
        logger.warning(f"Dealer call {order_id} hit the time limit")
    except Exception:
        logger.exception("Dealer call crashed")
    finally:
        await dealer_calls.hangup_call(order.get("call_uuid") or (await db.get_order(order_id) or {}).get("call_uuid"))
        await dealer_calls.finalize(order_id, transcript, result or None, owner_language)
