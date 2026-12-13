"""Server-Sent Events (SSE) queue registry for live eval progress streaming."""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import AsyncIterator
from typing import Any
from uuid import UUID

logger = logging.getLogger(__name__)

# Maps run_id -> list of subscriber queues
_subscribers: dict[str, list[asyncio.Queue]] = {}


def subscribe(run_id: UUID) -> asyncio.Queue:
    """Create and register a new SSE queue for a run."""
    q: asyncio.Queue = asyncio.Queue(maxsize=256)
    key = str(run_id)
    _subscribers.setdefault(key, []).append(q)
    logger.debug("SSE subscriber added for run %s (total: %d)", key, len(_subscribers[key]))
    return q


def unsubscribe(run_id: UUID, q: asyncio.Queue) -> None:
    key = str(run_id)
    subs = _subscribers.get(key, [])
    try:
        subs.remove(q)
    except ValueError:
        pass
    if not subs:
        _subscribers.pop(key, None)


def publish(run_id: UUID, event: str, data: Any) -> None:
    """Publish an event to all subscribers of a run (non-blocking)."""
    key = str(run_id)
    payload = json.dumps(data)
    for q in list(_subscribers.get(key, [])):
        try:
            q.put_nowait({"event": event, "data": payload})
        except asyncio.QueueFull:
            logger.warning("SSE queue full for run %s, dropping event", key)


def publish_done(run_id: UUID) -> None:
    """Signal stream end to all subscribers."""
    publish(run_id, "done", {"status": "completed"})


async def event_stream(run_id: UUID, q: asyncio.Queue) -> AsyncIterator[str]:
    """Yield SSE-formatted strings from the queue until the 'done' event."""
    try:
        while True:
            try:
                msg = await asyncio.wait_for(q.get(), timeout=30.0)
            except TimeoutError:
                yield ": keepalive\n\n"
                continue

            event = msg.get("event", "message")
            data = msg.get("data", "")
            yield f"event: {event}\ndata: {data}\n\n"

            if event == "done":
                break
    finally:
        unsubscribe(run_id, q)
