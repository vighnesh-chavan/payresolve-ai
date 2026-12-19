from __future__ import annotations

import time
from collections import defaultdict, deque
from datetime import datetime, timezone

from fastapi import Header, HTTPException, Request, status

from backend.config import settings


def require_demo_token(
    x_demo_token: str | None = Header(default=None),
    authorization: str | None = Header(default=None),
) -> str:
    """Verifies the fixed demo reviewer token (PRD §6 & §10)."""
    token = x_demo_token
    if not token and authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()

    if not token or token != settings.demo_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing demo token. Pass X-Demo-Token header.",
        )
    return settings.demo_reviewer


class ScenarioRateLimiter:
    """Per-IP sliding window + global daily cap for scenario generation (PRD §4.3 Rule 6)."""

    def __init__(self) -> None:
        self._ip_hits: dict[str, deque[float]] = defaultdict(deque)
        self._daily_date: str = ""
        self._daily_count: int = 0

    def check_and_record(self, request: Request) -> None:
        now = time.time()
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        if self._daily_date != today:
            self._daily_date = today
            self._daily_count = 0

        if self._daily_count >= settings.scenario_daily_global_cap:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Global daily scenario generation cap reached. Please use the preset scenarios.",
            )

        ip = request.client.host if request.client else "unknown"
        window = settings.scenario_rate_limit_window_seconds
        dq = self._ip_hits[ip]
        while dq and now - dq[0] > window:
            dq.popleft()

        if len(dq) >= settings.scenario_rate_limit_count:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=(
                    f"Rate limit exceeded: max {settings.scenario_rate_limit_count} generations "
                    f"per {window // 60} minutes. Please try again shortly or use presets."
                ),
            )

        dq.append(now)
        self._daily_count += 1


scenario_rate_limiter = ScenarioRateLimiter()
