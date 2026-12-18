from collections import defaultdict, deque
import math
from threading import Lock
import time
from fastapi import Depends, HTTPException, Request, status
from api.core.config import APISettings, get_api_settings


class SlidingWindowRateLimiter:
    """Thread-safe in-process sliding-window rate limiter."""

    def __init__(self):
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(
        self,
        key: str,
        limit: int,
        window_seconds: int = 60,
    ) -> tuple[bool, int]:
        if limit <= 0:
            return True, 0

        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                retry_after = max(1, math.ceil(window_seconds - (now - bucket[0])))
                return False, retry_after
            bucket.append(now)
            return True, 0

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


rate_limiter = SlidingWindowRateLimiter()


def rate_limit_dependency(bucket: str, limit_attr: str):
    """Create a FastAPI dependency enforcing per-user/IP sliding-window limits."""

    def _enforce(
        request: Request,
        settings: APISettings = Depends(get_api_settings),
    ) -> None:
        if not settings.rate_limit_enabled:
            return

        limit = int(getattr(settings, limit_attr, 0) or 0)
        if limit <= 0:
            return

        user_id = getattr(request.state, "user_id", None)
        client_host = request.client.host if request.client else "unknown"
        subject = f"user:{user_id}" if user_id is not None else f"ip:{client_host}"
        key = f"{bucket}:{subject}"

        allowed, retry_after = rate_limiter.check(key, limit=limit, window_seconds=60)
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please wait before trying again.",
                headers={"Retry-After": str(retry_after)},
            )

    return _enforce
