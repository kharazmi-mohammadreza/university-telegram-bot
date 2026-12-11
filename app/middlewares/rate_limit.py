"""Rate-limiting middleware (OBS-02, OBS-03).

Sliding-window in-memory rate limiter keyed by user ID.
Default limit comes from settings.rate_limit_per_minute.
"""
from __future__ import annotations

import time
from collections import defaultdict, deque
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

from app.config import settings


class RateLimitMiddleware(BaseMiddleware):
    """Sliding-window per-user rate limiter.

    Works for both Message and CallbackQuery updates. Rejects with a
    short user-visible notice when the limit is exceeded.
    """

    def __init__(self, limit_per_minute: int | None = None) -> None:
        super().__init__()
        self.limit = limit_per_minute or settings.rate_limit_per_minute
        self._hit_times: dict[int, deque[float]] = defaultdict(deque)

    def _is_limited(self, user_id: int) -> bool:
        """Return True if the user exceeded the per-minute quota."""
        now = time.monotonic()
        window_start = now - 60.0
        hits = self._hit_times[user_id]
        # Drop entries outside the window.
        while hits and hits[0] < window_start:
            hits.popleft()
        if len(hits) >= self.limit:
            return True
        hits.append(now)
        return False

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        if user is None:
            return await handler(event, data)

        if self._is_limited(user.id):
            # OBS-02/OBS-03: silently drop or notify once per window.
            if isinstance(event, Message):
                await event.answer("⏳ تعداد درخواست‌های شما بیش از حد مجاز است. لطفاً کمی صبر کنید.")
            elif isinstance(event, CallbackQuery):
                await event.answer("⏳ لطفاً کمی صبر کنید.", show_alert=False)
            return None

        return await handler(event, data)