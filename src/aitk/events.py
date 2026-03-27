"""
AITK Event Bus - Lightweight event system for real-time traffic events.
Provides a pub/sub mechanism for proxy -> webui communication.
"""

import asyncio
import logging
from typing import Callable, Dict, List, Any
from dataclasses import dataclass, field
from datetime import datetime
import json

logger = logging.getLogger("aitk.events")


@dataclass
class TrafficEvent:
    """Event emitted when traffic is captured."""

    event_type: str = "traffic.captured"
    id: str = ""
    timestamp: str = ""
    request_host: str = ""
    request_method: str = ""
    request_path: str = ""
    request_size: int = 0
    response_size: int = 0
    duration_ms: int = 0
    provider: str = ""
    provider_confidence: float = 0.0
    model: str = ""
    confidence: float = 0.0
    is_ai_traffic: bool = False
    is_streaming: bool = False
    signals: List[str] = field(default_factory=list)
    error: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event": self.event_type,
            "data": {
                "id": self.id,
                "timestamp": self.timestamp,
                "request_host": self.request_host,
                "request_method": self.request_method,
                "request_path": self.request_path,
                "request_size": self.request_size,
                "response_size": self.response_size,
                "duration_ms": self.duration_ms,
                "provider": self.provider,
                "provider_confidence": self.provider_confidence,
                "model": self.model,
                "confidence": self.confidence,
                "is_ai_traffic": self.is_ai_traffic,
                "is_streaming": self.is_streaming,
                "signals": self.signals,
                "error": self.error,
            },
        }


class EventBus:
    """
    Singleton event bus for AITK.
    The proxy emits events here, and WebSocket clients subscribe to receive them.
    """

    _instance = None
    _lock = asyncio.Lock()

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._subscribers: List[asyncio.Queue] = []
        self._event_queue: asyncio.Queue = asyncio.Queue()
        self._running = False
        self._task: asyncio.Task | None = None
        self._initialized = True
        logger.info("EventBus initialized")

    async def start(self):
        """Start the event processing loop."""
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._process_events())
        logger.info("EventBus started")

    async def stop(self):
        """Stop the event processing loop."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("EventBus stopped")

    async def _process_events(self):
        """Process events from the queue and broadcast to subscribers."""
        while self._running:
            try:
                event = await asyncio.wait_for(self._event_queue.get(), timeout=1.0)
                event_dict = event.to_dict()

                for queue in self._subscribers:
                    try:
                        queue.put_nowait(json.dumps(event_dict))
                    except Exception as e:
                        logger.warning(f"Failed to queue event to subscriber: {e}")
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"Error processing event: {e}")

    def subscribe(self) -> asyncio.Queue:
        """Subscribe to events. Returns a queue to receive events."""
        queue = asyncio.Queue(maxsize=100)
        self._subscribers.append(queue)
        logger.info(f"Subscribed to events. Total subscribers: {len(self._subscribers)}")
        return queue

    def unsubscribe(self, queue: asyncio.Queue):
        """Unsubscribe from events."""
        if queue in self._subscribers:
            self._subscribers.remove(queue)
            logger.info(f"Unsubscribed from events. Total subscribers: {len(self._subscribers)}")

    async def emit(self, event: TrafficEvent):
        """Emit an event to all subscribers."""
        try:
            self._event_queue.put_nowait(event)
        except asyncio.QueueFull:
            logger.warning("Event queue full, dropping event")


_event_bus: EventBus | None = None


def get_event_bus() -> EventBus:
    """Get the singleton EventBus instance."""
    global _event_bus
    if _event_bus is None:
        _event_bus = EventBus()
    return _event_bus
