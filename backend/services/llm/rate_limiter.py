import asyncio
import time
from collections import deque
from typing import Deque, Optional, Tuple


class LLMRateLimiter:
    """Async rate limiter supporting RPM, RPD, and TPM constraints."""

    _MINUTE_WINDOW = 60.0
    _DAY_WINDOW = 86400.0

    def __init__(
        self,
        requests_per_minute: Optional[int] = None,
        requests_per_day: Optional[int] = None,
        tokens_per_minute: Optional[int] = None,
    ) -> None:
        self._rpm = requests_per_minute if requests_per_minute and requests_per_minute > 0 else None
        self._rpd = requests_per_day if requests_per_day and requests_per_day > 0 else None
        self._tpm = tokens_per_minute if tokens_per_minute and tokens_per_minute > 0 else None

        self._minute_requests: Deque[float] = deque()
        self._day_requests: Deque[float] = deque()
        self._token_events: Deque[Tuple[float, int]] = deque()
        self._token_total: int = 0

        self._lock = asyncio.Lock()

    def is_enabled(self) -> bool:
        """Return True when at least one limit is configured."""
        return any((self._rpm, self._rpd, self._tpm))

    async def acquire(self, requested_tokens: Optional[int] = None) -> None:
        """Block until a request can proceed under the configured limits."""
        if not self.is_enabled():
            return

        tokens_to_charge = int(requested_tokens or 0)
        if tokens_to_charge <= 0:
            tokens_to_charge = 1
        if self._tpm is not None:
            tokens_to_charge = min(tokens_to_charge, self._tpm)

        while True:
            async with self._lock:
                now = time.monotonic()
                self._prune(now)

                wait_time = 0.0

                if self._rpm is not None and len(self._minute_requests) >= self._rpm:
                    oldest = self._minute_requests[0]
                    wait_time = max(wait_time, (oldest + self._MINUTE_WINDOW) - now)

                if self._rpd is not None and len(self._day_requests) >= self._rpd:
                    oldest = self._day_requests[0]
                    wait_time = max(wait_time, (oldest + self._DAY_WINDOW) - now)

                token_record = None
                if self._tpm is not None:
                    if self._token_total + tokens_to_charge <= self._tpm:
                        token_record = tokens_to_charge
                    else:
                        if self._token_events:
                            earliest = self._token_events[0][0]
                            wait_time = max(wait_time, (earliest + self._MINUTE_WINDOW) - now)
                        else:
                            # No recorded events yet but we exceeded the limit; wait for window reset
                            wait_time = max(wait_time, self._MINUTE_WINDOW)
                else:
                    token_record = tokens_to_charge

                if wait_time <= 0.0:
                    self._record(now, token_record)
                    return

            await asyncio.sleep(wait_time)

    def _prune(self, now: float) -> None:
        if self._rpm is not None:
            cutoff = now - self._MINUTE_WINDOW
            while self._minute_requests and self._minute_requests[0] <= cutoff:
                self._minute_requests.popleft()

        if self._rpd is not None:
            cutoff = now - self._DAY_WINDOW
            while self._day_requests and self._day_requests[0] <= cutoff:
                self._day_requests.popleft()

        if self._tpm is not None:
            cutoff = now - self._MINUTE_WINDOW
            while self._token_events and self._token_events[0][0] <= cutoff:
                _, tokens = self._token_events.popleft()
                self._token_total -= tokens

    def _record(self, now: float, token_record: Optional[int]) -> None:
        if self._rpm is not None:
            self._minute_requests.append(now)

        if self._rpd is not None:
            self._day_requests.append(now)

        if self._tpm is not None and token_record is not None:
            self._token_events.append((now, token_record))
            self._token_total += token_record
