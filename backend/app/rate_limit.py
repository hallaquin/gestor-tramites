"""In-memory rate limiting per client IP (single backend process)."""
import os
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

RATE_LIMIT_PER_MINUTE = int(os.getenv("RATE_LIMIT_PER_MINUTE", "300"))
MAX_FAILED_LOGINS = int(os.getenv("MAX_FAILED_LOGINS", "5"))
LOGIN_LOCKOUT_MINUTES = int(os.getenv("LOGIN_LOCKOUT_MINUTES", "15"))


class SlidingWindow:
    def __init__(self, limit: int, seconds: float):
        self.limit = limit
        self.seconds = seconds
        self.hits: dict[str, deque[float]] = defaultdict(deque)

    def retry_after(self, key: str) -> int:
        """Seconds until `key` may act again; 0 if it is under the limit."""
        now = time.monotonic()
        q = self.hits.get(key)
        while q and q[0] <= now - self.seconds:
            q.popleft()
        if not q:
            self.hits.pop(key, None)  # keep memory bounded for one-off clients
            return 0
        return 0 if len(q) < self.limit else max(1, int(q[0] + self.seconds - now) + 1)

    def add(self, key: str) -> None:
        self.hits[key].append(time.monotonic())

    def reset(self, key: str) -> None:
        self.hits.pop(key, None)


api_limiter = SlidingWindow(RATE_LIMIT_PER_MINUTE, 60)
# Only failed logins are counted; reaching the limit locks the IP out for the window.
failed_login_limiter = SlidingWindow(MAX_FAILED_LOGINS, LOGIN_LOCKOUT_MINUTES * 60)


def client_ip(request: Request) -> str:
    # Behind nginx, uvicorn --proxy-headers sets request.client from X-Forwarded-For.
    return request.client.host if request.client else "unknown"


def check_login_allowed(request: Request, scope: str) -> str:
    # One counter per kind of login: a citizen sign-in must not clear the failures against officials.
    key = f"{scope}-ip:{client_ip(request)}"
    wait = failed_login_limiter.retry_after(key)
    if wait:
        raise HTTPException(429, f"Demasiados intentos fallidos. Intente de nuevo en {(wait + 59) // 60} min.",
                            headers={"Retry-After": str(wait)})
    return key


class ApiRateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        if request.url.path.startswith("/api/"):
            key = client_ip(request)
            wait = api_limiter.retry_after(key)
            if wait:
                return JSONResponse({"detail": "Demasiadas peticiones. Espere un momento."},
                                    status_code=429, headers={"Retry-After": str(wait)})
            api_limiter.add(key)
        return await call_next(request)
