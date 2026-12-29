from datetime import UTC, datetime, timedelta
from email.utils import format_datetime
from unittest.mock import Mock

import httpx
import pytest
from tenacity import wait_none

from researchgraph.ingestion.retry import (
    build_retry_policy,
    is_retryable_error,
    retry_wait,
)


@pytest.mark.parametrize(
    "status_code, expected",
    [
        (400, False),
        (401, False),
        (403, False),
        (404, False),
        (408, True),
        (429, True),
        (500, True),
        (502, True),
        (503, True),
        (504, True),
    ],
)
def test_http_retry_policy(status_code, expected):
    request = httpx.Request("GET", "https://arxiv.org")

    response = httpx.Response(
        status_code=status_code,
        request=request,
    )

    error = httpx.HTTPStatusError(
        "Simulated HTTP error",
        request=request,
        response=response,
    )

    assert is_retryable_error(error) is expected


def test_timeout_retry():
    error = httpx.ReadTimeout("Request timed out")

    assert is_retryable_error(error) is True


def test_invalid_content_no_retry():
    error = ValueError("Invalid PDF")

    assert is_retryable_error(error) is False


def test_retry_eventually_succeeds():
    operation = Mock(
        side_effect=[
            httpx.ReadTimeout("Timeout"),
            httpx.ReadTimeout("Timeout"),
            "success",
        ]
    )

    retry = build_retry_policy(num_retries=3)
    retry.wait = wait_none()

    result = retry(operation)

    assert result == "success"
    assert operation.call_count == 3


def test_retry_exhausted():
    operation = Mock(side_effect=httpx.ReadTimeout("Timeout"))

    retry = build_retry_policy(num_retries=3)
    retry.wait = wait_none()

    with pytest.raises(httpx.ReadTimeout):
        retry(operation)

    assert operation.call_count == 4


def test_permanent_failure():
    operation = Mock(side_effect=ValueError("Invalid PDF"))

    retry = build_retry_policy(num_retries=3)
    retry.wait = wait_none()

    with pytest.raises(ValueError):
        retry(operation)

    assert operation.call_count == 1


def create_retry_state(attempt_number, error):
    state = Mock()

    state.attempt_number = attempt_number
    state.outcome.exception.return_value = error

    return state


@pytest.mark.parametrize(
    "attempt, minimum, maximum",
    [
        (1, 3, 4),
        (2, 6, 7),
        (3, 12, 13),
        (4, 24, 25),
        (5, 30, 31),
    ],
)
def test_exponential_backoff(attempt, minimum, maximum):
    error = httpx.ReadTimeout("Timeout")

    state = create_retry_state(attempt, error)

    delay = retry_wait(state)

    assert minimum <= delay <= maximum


def test_retry_after_seconds():
    request = httpx.Request("GET", "https://arxiv.org")

    response = httpx.Response(429, headers={"Retry-After": "60"}, request=request)

    error = httpx.HTTPStatusError(
        "Rate limted",
        request=request,
        response=response,
    )

    state = create_retry_state(1, error)

    assert retry_wait(state) == 60


def test_retry_after_date():
    request = httpx.Request("GET", "https://arxiv.org")

    future = datetime.now(UTC) + timedelta(seconds=60)

    response = httpx.Response(
        503,
        headers={"Retry-After": format_datetime(future)},
        request=request,
    )

    error = httpx.HTTPStatusError("Service unavailable", request=request, response=response)

    state = create_retry_state(1, error)
    delay = retry_wait(state)

    assert 55 <= delay <= 60


def test_invalid_retry_after():
    request = httpx.Request("GET", "https://arxiv.org")

    response = httpx.Response(
        429,
        headers={"Retry-After": "invalid"},
        request=request,
    )

    error = httpx.HTTPStatusError(
        "Rate limited",
        request=request,
        response=response,
    )

    state = create_retry_state(1, error)

    delay = retry_wait(state)

    assert 3 <= delay <= 4
