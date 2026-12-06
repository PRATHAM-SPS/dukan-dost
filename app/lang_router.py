"""Economy mode: pick the text-to-speech voice that matches the language of each reply.

The model starts every reply with a tag like "[ta-IN]". This processor sits between the model and the voice,
removes the tag (it is never spoken) and switches the voice to that language before the words arrive.
If the model forgets the tag, the language is guessed from the script of the reply.
"""

from __future__ import annotations

from loguru import logger

from pipecat.frames.frames import (
    Frame, LLMFullResponseEndFrame, LLMFullResponseStartFrame, LLMTextFrame, TTSUpdateSettingsFrame)
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor
from pipecat.transcriptions.language import Language

from app import languages
from app.camera import bridge as default_bridge

MAX_TAG_CHARS = 14  # "[[ta-IN]] " is 10; longer than this without a ']' means there is no tag


class ReplyLanguageRouter(FrameProcessor):
    def __init__(self, tts_settings_cls, primary: str, voice: str = "Charon", bridge=None, **kwargs):
        super().__init__(**kwargs)
        self.bridge = bridge or default_bridge
        self._settings = tts_settings_cls
        self._voice = voice  # which of the 30 voices; the language part of the voice name changes per reply
        self.primary = languages.normalise(primary)
        self._current = languages.base(self.primary)  # language the voice is set to now
        self._buffer = ""
        self._decided = True

    def set_primary(self, primary: str) -> None:
        self.primary = languages.normalise(primary)

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, LLMFullResponseStartFrame):
            self._buffer, self._decided = "", False
            await self.push_frame(frame, direction)
        elif isinstance(frame, LLMTextFrame) and not self._decided:
            self._buffer += frame.text
            tag, rest = languages.split_tag(self._buffer)
            if tag is not None:
                await self._settle(tag, rest, frame)
            elif "]" in self._buffer or len(self._buffer.lstrip()) > MAX_TAG_CHARS or self._buffer.lstrip()[:1] not in ("[", ""):
                # no tag coming: strip any half-tag and guess from the script
                _, rest = languages.split_tag(self._buffer)
                await self._settle(languages.detect_from_script(rest, self.primary), rest, frame)
        elif isinstance(frame, LLMFullResponseEndFrame) and not self._decided:
            # a very short reply that never reached the threshold
            tag, rest = languages.split_tag(self._buffer)
            lang = tag or languages.detect_from_script(rest, self.primary)
            await self._settle(lang, rest, None)
            await self.push_frame(frame, direction)
        else:
            await self.push_frame(frame, direction)

    async def _settle(self, lang: str, text: str, template: LLMTextFrame | None) -> None:
        self._decided, self._buffer = True, ""
        lang = languages.base(lang)
        if lang != self._current:
            logger.info(f"Reply language: {self._current} -> {lang}")
            self._current = lang
            await self.push_frame(TTSUpdateSettingsFrame(delta=self._settings(
                voice=languages.tts_voice(lang, self._voice), language=Language(lang))))
        self.bridge.publish({"type": "reply_language", "code": lang})
        if text:
            await self.push_frame(LLMTextFrame(text))
