"""Bridge between the voice agent and the browser: events out, camera snapshots in.

The browser shows the live camera. When the agent needs to look at someone it calls
`request_snapshot()`, which tells the browser (over the /api/events stream) to grab a frame and
upload it. Everything runs in the one server process, so plain asyncio objects are enough.
"""

from __future__ import annotations

import asyncio
import os
import time
import uuid
from dataclasses import dataclass, field

import numpy as np


class CameraError(Exception):
    pass


@dataclass
class Capture:
    embedding: np.ndarray
    thumbnail: bytes
    matched_customer_id: int | None
    at: float = field(default_factory=time.time)


class Bridge:
    CAPTURE_TTL = 300  # seconds a captured face may wait for "save it as <name>"

    def __init__(self):
        self._subs: set[asyncio.Queue] = set()
        self._waiting: dict[str, asyncio.Future] = {}
        self.last_capture: Capture | None = None
        self.sleep_requested = False  # set by the end_conversation tool; the wake gate then sleeps
        self.gate = None  # the active WakeGate, if the counter is in standby
        self.user_turns = 0  # spoken shopkeeper turns so far; lets tools require a fresh answer
        self.dealer_calls_active = 0  # phone calls to dealers in progress: the owner's microphone is ignored meanwhile
        self.speak = None  # async callable(order): the owner's voice assistant, to read out a finished dealer call

    # ---- events to every open browser tab
    def publish(self, event: dict) -> None:
        for q in list(self._subs):
            try:
                q.put_nowait(event)
            except asyncio.QueueFull:
                pass

    def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=200)
        self._subs.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        self._subs.discard(q)

    @property
    def viewers(self) -> int:
        return len(self._subs)

    # ---- snapshot round trip
    async def request_snapshot(self, timeout: float = 8.0) -> bytes:
        if not self._subs:
            raise CameraError("The screen is not open, so I cannot see the camera.")
        sid = uuid.uuid4().hex
        fut: asyncio.Future = asyncio.get_running_loop().create_future()
        self._waiting[sid] = fut
        self.publish({"type": "capture_request", "id": sid})
        try:
            return await asyncio.wait_for(fut, timeout)
        except asyncio.TimeoutError:
            raise CameraError("The camera did not respond. Check that the camera is on and allowed.") from None
        finally:
            self._waiting.pop(sid, None)

    def deliver(self, sid: str, jpeg: bytes) -> bool:
        fut = self._waiting.get(sid)
        if fut and not fut.done():
            fut.set_result(jpeg)
            return True
        return False

    def fail(self, sid: str, reason: str) -> None:
        fut = self._waiting.get(sid)
        if fut and not fut.done():
            fut.set_exception(CameraError(reason))

    def fresh_capture(self) -> Capture | None:
        c = self.last_capture
        return c if c and time.time() - c.at < self.CAPTURE_TTL else None


_bridges: dict[int, Bridge] = {}


def bridge_for(shop_id: int) -> Bridge:
    """Each shop has its own bridge, so one shop's screen, camera and wake state never reach another shop."""
    if shop_id not in _bridges:
        _bridges[shop_id] = Bridge()
    return _bridges[shop_id]


# The bridge of the default shop (SHOP_ID). Kept for the single-shop tests and `python bot.py`.
bridge = bridge_for(int(os.getenv("SHOP_ID", "1")))
