"""Network errors become reasons the Connection sensor can show."""

from __future__ import annotations

import errno
from unittest.mock import patch

import pytest

from custom_components.denon_dn500bd import const
from custom_components.denon_dn500bd.api import DenonClient, DenonConnectionError

from .fake_player import free_port


@pytest.mark.parametrize(
    ("error", "reason", "detail"),
    [
        (TimeoutError(), const.REASON_TIMEOUT, ""),
        (
            OSError(errno.EHOSTUNREACH, "No route to 192.0.2.1"),
            const.REASON_UNREACHABLE,
            "EHOSTUNREACH",
        ),
        (
            OSError(errno.ENETUNREACH, "Network unreachable"),
            const.REASON_UNREACHABLE,
            "ENETUNREACH",
        ),
        (OSError(errno.EACCES, "Permission denied"), const.REASON_NETWORK, "EACCES"),
        (OSError("something odd"), const.REASON_NETWORK, "OSError"),
    ],
)
async def test_connect_errors(error: Exception, reason: str, detail: str) -> None:
    """Every connect error maps to a reason; the detail never holds the address."""
    client = DenonClient("192.0.2.1", 9030)
    with (
        patch("asyncio.open_connection", side_effect=error),
        pytest.raises(DenonConnectionError) as err,
    ):
        await client.connect()
    assert err.value.reason == reason
    assert err.value.detail == detail
    assert "192.0.2.1" not in str(err.value)
    if detail:
        assert str(err.value) == f"{reason}: {detail}"
    else:
        assert str(err.value) == reason


async def test_close_twice_is_fine() -> None:
    """Closing a client that never connected, or twice, does nothing."""
    client = DenonClient("127.0.0.1", free_port())
    await client.close()
    await client.close()
    assert not client.connected
    assert client.peer_address is None
