"""DukaanDost voice agent built on Pipecat.

Two voice modes behind one agent (same tools, same prompt, same Postgres data):
  VOICE_MODE=live     Premium: Gemini Live (speech-to-speech)
  VOICE_MODE=economy  Economy: Google STT -> Gemini -> Google TTS

Run:  python bot.py -t webrtc      then open http://localhost:7860

Structure follows pipecat's examples/realtime/realtime-gemini-live.py and
examples/voice/voice-google.py.
"""

import os
from datetime import datetime, timezone

from loguru import logger

from pipecat.adapters.llm.schemas.tools_schema import ToolsSchema
from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.evals.transport import EvalTransportParams
from pipecat.frames.frames import InputAudioRawFrame, LLMMessagesAppendFrame, LLMRunFrame
from pipecat.processors.frame_processor import FrameProcessor
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.worker import PipelineParams, PipelineWorker, ProcessorUnusablePolicy
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import (
    AssistantTurnStoppedMessage,
    LLMContextAggregatorPair,
    LLMUserAggregatorParams,
    UserTurnMessageAddedMessage,
)
from pipecat.runner.types import RunnerArguments
from pipecat.runner.utils import create_transport
from pipecat.services.google.gemini_live.llm import GeminiLiveLLMService
from pipecat.services.google.gemini_live.vertex.llm import GeminiLiveVertexLLMService
from pipecat.services.google.llm import GoogleLLMService
from pipecat.services.google.stt import GoogleSTTService
from pipecat.services.google.tts import GoogleTTSService
from pipecat.services.google.vertex.llm import GoogleVertexLLMService
from pipecat.transcriptions.language import Language
from pipecat.transports.base_transport import BaseTransport, TransportParams
from pipecat.workers.runner import WorkerRunner

from app import config, db
from app.camera import bridge_for
from app import languages, voices
from app.lang_router import ReplyLanguageRouter
from app.prompts import build_system_prompt, dealer_summary_for_owner, greeting, wake_ack
from app import wake
from app.wake import WakeGate
from app.tools import TOOLS, Session, make_tools

# We use lambdas to defer transport parameter creation until the transport
# type is selected at runtime.
transport_params = {
    "eval": lambda: EvalTransportParams(audio_in_enabled=True, audio_out_enabled=True),
    "webrtc": lambda: TransportParams(audio_in_enabled=True, audio_out_enabled=True),
}


class DealerCallMute(FrameProcessor):
    """While the assistant is on the phone with a dealer, the owner's microphone is not listened to."""

    def __init__(self, bridge):
        super().__init__()
        self._bridge = bridge

    async def process_frame(self, frame, direction):
        await super().process_frame(frame, direction)
        if isinstance(frame, InputAudioRawFrame) and self._bridge.dealer_calls_active:
            return
        await self.push_frame(frame, direction)


def build_live_pipeline_parts(primary: str, voice: str = voices.DEFAULT, name: str = "Pant", phrase: str = "Hey Pant",
                              tools=None, camera: bool = True):
    """Premium mode: one realtime service does listening, thinking and speaking."""
    if config.HAS_SERVICE_ACCOUNT:
        # Service account -> Gemini Live on Vertex AI.
        llm = GeminiLiveVertexLLMService(
            credentials_path=config.SERVICE_ACCOUNT_FILE,
            project_id=config.GOOGLE_PROJECT_ID,
            location=config.VERTEX_LOCATION_LIVE,
            settings=GeminiLiveVertexLLMService.Settings(
                system_instruction=build_system_prompt(primary, name=name, phrase=phrase, camera=camera),
                voice=voice,
            ),
            tools=ToolsSchema(standard_tools=tools or TOOLS),
        )
    else:
        llm = GeminiLiveLLMService(
            api_key=os.environ["GOOGLE_API_KEY"],
            settings=GeminiLiveLLMService.Settings(
                system_instruction=build_system_prompt(primary, name=name, phrase=phrase, camera=camera),
                voice=voice,
            ),
            tools=ToolsSchema(standard_tools=tools or TOOLS),
        )
    context = LLMContext()
    aggregators = LLMContextAggregatorPair(context)
    return context, aggregators, [llm], llm


def build_economy_pipeline_parts(primary: str, voice: str = voices.DEFAULT, name: str = "Pant", phrase: str = "Hey Pant",
                                 tools=None, bridge=None, camera: bool = True):
    """Economy mode: Google STT -> Gemini text model -> Google TTS."""
    # The service account (if present) is used for STT, TTS and the Gemini text model.
    creds_path = config.SERVICE_ACCOUNT_FILE if config.HAS_SERVICE_ACCOUNT else None

    # Chirp 3 with language "auto": understands any of the Indian languages without being told which one.
    stt = GoogleSTTService(
        settings=GoogleSTTService.Settings(
            model="chirp_3",
            languages=None,  # otherwise Pipecat's default (en-US) wins over language_codes
            language_codes=["auto"],
            enable_automatic_punctuation=True,
        ),
        credentials_path=creds_path,
        location=config.GOOGLE_STT_LOCATION,
    )
    tts = GoogleTTSService(
        settings=GoogleTTSService.Settings(
            voice=languages.tts_voice(primary, voice),
            language=Language(languages.base(primary)),
        ),
        credentials_path=creds_path,
    )
    router = ReplyLanguageRouter(GoogleTTSService.Settings, primary, voice, bridge=bridge)
    if config.HAS_SERVICE_ACCOUNT:
        llm = GoogleVertexLLMService(
            credentials_path=config.SERVICE_ACCOUNT_FILE,
            project_id=config.GOOGLE_PROJECT_ID,
            location=config.VERTEX_LOCATION_TEXT,
            settings=GoogleVertexLLMService.Settings(
                model=config.GEMINI_TEXT_MODEL,
                system_instruction=build_system_prompt(primary, tagged=True, name=name, phrase=phrase, camera=camera),
                thinking=GoogleLLMService.ThinkingConfig(thinking_level=config.GEMINI_THINKING),  # hidden "thinking" adds seconds per reply
            ),
        )
    else:
        llm = GoogleLLMService(
            api_key=os.environ["GOOGLE_API_KEY"],
            settings=GoogleLLMService.Settings(
                model=config.GEMINI_TEXT_MODEL,
                system_instruction=build_system_prompt(primary, tagged=True, name=name, phrase=phrase, camera=camera),
                thinking=GoogleLLMService.ThinkingConfig(thinking_level=config.GEMINI_THINKING),  # hidden "thinking" adds seconds per reply
            ),
        )
    context = LLMContext(tools=tools or TOOLS)
    aggregators = LLMContextAggregatorPair(
        context,
        user_params=LLMUserAggregatorParams(vad_analyzer=SileroVADAnalyzer()),
    )
    # Order matters: stt feeds the user aggregator, tts follows the llm.
    return context, aggregators, {"stt": stt, "llm": llm, "tts": tts, "router": router}, llm


async def run_bot(transport: BaseTransport, mode: str | None = None, idle_timeout_secs: float | None = None,
                  handle_sigint: bool = False, standby: bool = False, session_id: str | None = None,
                  shop_id: int | None = None):
    mode = mode or config.VOICE_MODE
    shop_id = shop_id or config.SHOP_ID  # the server passes the logged-in shop; `python bot.py` uses SHOP_ID
    bridge = bridge_for(shop_id)  # this shop's screen, camera and wake state
    shop = await db.shop_info(shop_id)
    camera = shop["has_camera"]  # no camera: no camera tools, and the prompt asks for each customer's name and phone instead
    tools = make_tools(Session(shop_id, bridge, camera))
    primary, voice = shop["language"], shop["voice"]  # all chosen on the Settings page
    try:
        spec = wake.make_spec(shop["wake"]["prefix"], shop["wake"]["name"], shop["wake"]["sounds"])
    except ValueError as e:  # a phrase the offline listener can no longer use: fall back rather than fail to start
        logger.warning(f"Saved wake phrase unusable ({e}); using the default")
        spec = wake.DEFAULT_SPEC
    name, phrase = spec.name, spec.phrase
    logger.info(f"Starting DukaanDost bot in '{mode}' mode, primary language {primary}, voice {voice}, wake '{phrase}', camera {camera}")
    owns_pool = db._pool is None  # standalone `python bot.py`; inside the server the pool is shared by every shop
    await db.init_pool()
    started_at = datetime.now(timezone.utc)
    transcript: list[dict] = []

    if mode == "live":
        context, (user_aggregator, assistant_aggregator), llm_chain, _llm = build_live_pipeline_parts(primary, voice, name, phrase, tools, camera)
        middle = llm_chain
        pre_user = []
    elif mode == "economy":
        context, (user_aggregator, assistant_aggregator), parts, _llm = build_economy_pipeline_parts(primary, voice, name, phrase, tools, bridge, camera)
        pre_user = [parts["stt"]]
        middle = [parts["llm"], parts["router"], parts["tts"]]
    else:
        raise SystemExit(f"VOICE_MODE must be 'live' or 'economy', got '{mode}'")

    gate = None
    if standby:
        # Always-on counter: ignore the room until the wake phrase. No idle timeout, we sit quietly for hours.
        idle_timeout_secs = None

        async def ack():
            context.add_message({"role": "developer", "content": wake_ack(primary)})
            await worker.queue_frames([LLMRunFrame()])

        gate = WakeGate(ack_callback=ack,
                        credentials=config.SERVICE_ACCOUNT_FILE if config.HAS_SERVICE_ACCOUNT else None,
                        project_id=config.GOOGLE_PROJECT_ID, session_id=session_id, spec=spec, bridge=bridge)
        bridge.gate = gate

    pipeline = Pipeline(
        [
            transport.input(),
            DealerCallMute(bridge),
            *([gate] if gate else []),
            *pre_user,
            user_aggregator,
            *middle,
            transport.output(),
            assistant_aggregator,
        ]
    )

    worker = PipelineWorker(
        pipeline,
        params=PipelineParams(enable_metrics=True, enable_usage_metrics=True),
        idle_timeout_secs=idle_timeout_secs,
        processor_unusable_policy=ProcessorUnusablePolicy.END,
    )

    runner = WorkerRunner(handle_sigint=handle_sigint)
    await runner.add_workers(worker)

    async def speak_dealer_result(order: dict):
        """A dealer call finished: the assistant tells the owner what the dealer said."""
        if bridge.gate is not None and not bridge.gate._awake:
            await bridge.gate._wake()  # the counter may have gone to standby during the call: wake it so the owner's answer is heard
        # An append frame (not context.add_message) so the live model also receives it mid-session, and answers it at once.
        await worker.queue_frames([LLMMessagesAppendFrame(
            messages=[{"role": "developer", "content": dealer_summary_for_owner(order, primary)}], run_llm=True)])

    bridge.speak = speak_dealer_result

    @transport.event_handler("on_client_connected")
    async def on_client_connected(transport, client):
        logger.info("Client connected")
        bridge.publish({"type": "call", "state": "connected", "mode": mode, "session": session_id})
        if standby:
            bridge.publish({"type": "wake", "state": "asleep", "session": session_id})
            return  # stay quiet until someone says the wake phrase
        # Kick off the conversation.
        context.add_message({"role": "developer", "content": greeting(primary)})
        await worker.queue_frames([LLMRunFrame()])

    @transport.event_handler("on_client_disconnected")
    async def on_client_disconnected(transport, client):
        logger.info("Client disconnected")
        bridge.publish({"type": "call", "state": "ended", "session": session_id})
        if bridge.gate is gate:
            bridge.gate = None
        if bridge.speak is speak_dealer_result:
            bridge.speak = None
        await runner.cancel()

    @user_aggregator.event_handler("on_user_turn_message_added")
    async def on_user_turn_message_added(aggregator, message: UserTurnMessageAddedMessage):
        logger.info(f"user: {message.content}")
        transcript.append({"role": "user", "text": message.content, "at": message.timestamp})
        bridge.user_turns += 1
        bridge.publish({"type": "transcript", "role": "user", "text": message.content})

    @assistant_aggregator.event_handler("on_assistant_turn_stopped")
    async def on_assistant_turn_stopped(aggregator, message: AssistantTurnStoppedMessage):
        logger.info(f"assistant: {message.content}")
        transcript.append({"role": "assistant", "text": message.content, "at": message.timestamp})
        if message.content.strip():
            bridge.publish({"type": "transcript", "role": "assistant", "text": message.content})

    try:
        await runner.run()
    finally:
        try:
            await db.save_call_log(shop_id, mode, transcript, started_at)
        except Exception:
            logger.exception("Could not save call log")
        if owns_pool:
            await db.close_pool()


async def bot(runner_args: RunnerArguments):
    """Main bot entry point compatible with Pipecat Cloud."""
    transport = await create_transport(runner_args, transport_params)
    await run_bot(transport, idle_timeout_secs=runner_args.pipeline_idle_timeout_secs,
                  handle_sigint=runner_args.handle_sigint)


if __name__ == "__main__":
    from pipecat.runner.run import main

    main()
