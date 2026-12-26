import asyncio
import logging
import math
import re
import time

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import anyio
import httpx
import httpx2


logger = logging.getLogger(__name__)
MAX_TRANSIENT_RETRIES = 2
RATE_LIMIT_BACKOFF_SECONDS = 15
RETRY_DELAY_SAFETY_BUFFER_SECONDS = 1


class AsyncRateLimiter:
    def __init__(self, requests_per_minute, period_seconds=60):
        if requests_per_minute < 1:
            raise ValueError("requests_per_minute must be positive")
        if period_seconds <= 0:
            raise ValueError("period_seconds must be positive")

        self.requests_per_minute = requests_per_minute
        self.period_seconds = period_seconds
        self._request_times = []
        self._lock = asyncio.Lock()

    async def acquire(self):
        while True:
            async with self._lock:
                now = time.monotonic()
                cutoff = now - self.period_seconds
                self._request_times = [
                    request_time
                    for request_time in self._request_times
                    if request_time > cutoff
                ]

                if len(self._request_times) < self.requests_per_minute:
                    self._request_times.append(now)
                    return

                wait_seconds = (
                    self._request_times[0]
                    + self.period_seconds
                    - now
                )

            await asyncio.sleep(max(0, wait_seconds))


def _exception_nodes(error):
    pending = [error]
    seen = set()

    while pending:
        current = pending.pop()
        if id(current) in seen:
            continue
        seen.add(id(current))
        yield current

        pending.extend(getattr(current, "exceptions", ()))
        for related in (
            getattr(current, "__cause__", None),
            getattr(current, "__context__", None)
        ):
            if related is not None:
                pending.append(related)


def _status_values(error):
    for current in _exception_nodes(error):
        yield (
            getattr(current, "status_code", None)
            or getattr(current, "code", None)
            or getattr(current, "status", None)
        )
        response = getattr(current, "response", None)
        if response is not None:
            yield getattr(response, "status_code", None)


def _as_status_code(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        match = re.search(r"\b(429|5\d\d)\b", str(value).upper())
        return int(match.group(1)) if match else None


def is_rate_limit_error(error):
    return any(
        _as_status_code(status) == 429
        or "RESOURCE_EXHAUSTED" in str(status).upper()
        for status in _status_values(error)
        if status is not None
    )


def is_daily_quota_error(error):
    for current in _exception_nodes(error):
        if not any(
            _as_status_code(status) == 429
            or "RESOURCE_EXHAUSTED" in str(status).upper()
            for status in (
                getattr(current, "status_code", None),
                getattr(current, "code", None),
                getattr(current, "status", None),
                getattr(
                    getattr(current, "response", None),
                    "status_code",
                    None
                )
            )
            if status is not None
        ):
            continue

        details = getattr(current, "details", None)
        message = getattr(current, "message", None)
        text = f"{message or ''} {details or ''} {current}".lower()
        if (
            re.search(r"per[\s_-]*day", text)
            or "daily quota" in text
            or "daily limit" in text
        ):
            return True

    return False


def contains_transient_error(error):
    for current in _exception_nodes(error):
        if isinstance(
            current,
            (
                asyncio.TimeoutError,
                anyio.BrokenResourceError,
                anyio.ClosedResourceError,
                anyio.EndOfStream,
                httpx.TimeoutException,
                httpx.TransportError,
                httpx2.TimeoutException,
                httpx2.TransportError,
                ConnectionError
            )
        ):
            return True

        if any(
            (status := _as_status_code(value)) == 429
            or status is not None and 500 <= status <= 599
            for value in (
                getattr(current, "status_code", None),
                getattr(current, "code", None),
                getattr(current, "status", None),
                getattr(
                    getattr(current, "response", None),
                    "status_code",
                    None
                )
            )
            if value is not None
        ):
            return True

        if "RESOURCE_EXHAUSTED" in str(
            getattr(current, "status", "")
        ).upper():
            return True

    return False


def _duration_seconds(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return max(0.0, float(value)) if math.isfinite(value) else None

    if isinstance(value, dict):
        seconds = value.get("seconds")
        nanos = value.get("nanos", 0)
        if seconds is not None:
            try:
                return max(0.0, float(seconds) + float(nanos) / 1_000_000_000)
            except (TypeError, ValueError):
                return None

    seconds = getattr(value, "seconds", None)
    if seconds is not None:
        nanos = getattr(value, "nanos", 0)
        try:
            return max(0.0, float(seconds) + float(nanos) / 1_000_000_000)
        except (TypeError, ValueError):
            return None

    match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)(?:s)?\s*", str(value))
    if match:
        return float(match.group(1))
    return None


def _retry_info_seconds(value):
    if isinstance(value, dict):
        for key, item in value.items():
            normalized = key.replace("_", "").lower()
            if normalized == "retrydelay":
                delay = _duration_seconds(item)
                if delay is not None:
                    return delay
            nested = _retry_info_seconds(item)
            if nested is not None:
                return nested
    elif isinstance(value, (list, tuple)):
        for item in value:
            delay = _retry_info_seconds(item)
            if delay is not None:
                return delay
    elif value is not None and not isinstance(value, (str, bytes, int, float)):
        delay = _duration_seconds(getattr(value, "retry_delay", None))
        if delay is not None:
            return delay
        delay = _duration_seconds(getattr(value, "retryDelay", None))
        if delay is not None:
            return delay
    return None


def _server_retry_delay_seconds(error):
    for current in _exception_nodes(error):
        retry_info_delay = _retry_info_seconds(
            getattr(current, "details", None)
        )
        if retry_info_delay is not None:
            return retry_info_delay

        response = getattr(current, "response", None)
        headers = getattr(response, "headers", {}) or {}
        value = headers.get("Retry-After") or headers.get("retry-after")
        if value:
            delay = _duration_seconds(value)
            if delay is not None:
                return delay
            try:
                retry_at = parsedate_to_datetime(value)
                if retry_at.tzinfo is None:
                    retry_at = retry_at.replace(tzinfo=timezone.utc)
                return max(
                    0.0,
                    (retry_at - datetime.now(timezone.utc)).total_seconds()
                )
            except (TypeError, ValueError, OverflowError):
                pass

    return None


async def call_with_transient_retries(
    operation,
    timeout,
    label,
    before_attempt=None
):
    for attempt in range(MAX_TRANSIENT_RETRIES + 1):
        if before_attempt is not None:
            await before_attempt()

        try:
            return await asyncio.wait_for(
                operation(),
                timeout=timeout
            )
        except Exception as error:
            if is_daily_quota_error(error):
                logger.error(
                    "%s failed because Gemini reports an exhausted daily "
                    "quota; no retry will be attempted",
                    label
                )
                raise

            if (
                attempt >= MAX_TRANSIENT_RETRIES
                or not contains_transient_error(error)
            ):
                raise

            if is_rate_limit_error(error):
                retry_delay = _server_retry_delay_seconds(error)
                if retry_delay is None:
                    delay = RATE_LIMIT_BACKOFF_SECONDS * (2 ** attempt)
                else:
                    delay = retry_delay + RETRY_DELAY_SAFETY_BUFFER_SECONDS
            else:
                delay = 0.5 * (2 ** attempt)

            logger.warning(
                "Transient %s failure (%s); retrying in %.1fs "
                "(attempt %d/%d)",
                label,
                type(error).__name__,
                delay,
                attempt + 1,
                MAX_TRANSIENT_RETRIES
            )
            await asyncio.sleep(delay)
