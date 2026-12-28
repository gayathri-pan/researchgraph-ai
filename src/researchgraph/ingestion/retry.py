from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

import httpx
from loguru import logger
from tenacity import (
    RetryCallState,
    Retrying,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
    wait_random,
)


def is_retryable_error(error: BaseException) -> bool:
    if isinstance(error, (httpx.TimeoutException, httpx.NetworkError)):
        return True

    if isinstance(error, httpx.HTTPStatusError):
        return error.response.status_code in {
            408,
            429,
            500,
            502,
            503,
            504,
        }

    return False


def retry_wait(state: RetryCallState) -> float:
    backoff = wait_exponential(
        multiplier=3,
        min=3,
        max=30,
    )(state)

    jitter = wait_random(0, 1)(state)

    if state.outcome is not None:
        error = state.outcome.exception()

        if isinstance(error, httpx.HTTPStatusError):
            header = error.response.headers.get("Retry-After")

            if header:
                try:
                    if header.isdigit():
                        return max(backoff + jitter, float(header))

                    retry_date = parsedate_to_datetime(header)

                    delay = (retry_date - datetime.now(UTC)).total_seconds()

                    return max(backoff + jitter, delay)

                except (TypeError, ValueError, OverflowError):
                    pass

    return backoff + jitter


def log_retry(state: RetryCallState) -> None:
    logger.warning(
        "Attempt {} failed. Retrying in {:.2f} seconds",
        state.attempt_number,
        state.next_action.sleep if state.next_action else 0,
    )


def build_retry_policy(num_retries: int) -> Retrying:
    return Retrying(
        retry=retry_if_exception(is_retryable_error),
        stop=stop_after_attempt(num_retries + 1),
        wait=retry_wait,
        before_sleep=log_retry,
        reraise=True,
    )
