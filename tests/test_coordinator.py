"""Connection loop edge cases: no disc, host names, unexpected errors, back-off."""

from __future__ import annotations

import logging
import socket
import time
from unittest.mock import patch

import pytest

from custom_components.denon_dn500bd import const
from custom_components.denon_dn500bd.coordinator import (
    DenonCoordinator,
    DenonData,
    _ip_literal,
    parse_version,
)
from custom_components.denon_dn500bd.sensor import _sample_rate
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant

from .common import entity_id, make_entry, setup_entry, unload_entry
from .fake_player import FakePlayer, free_port, wait_for


def test_parse_version() -> None:
    """The ?VN answer is split into model and firmware where it can be."""
    assert parse_version("00004072DN-500BDUS") == ("DN-500BDUS", "00004072")
    assert parse_version("DN-500BD") == ("DN-500BD", None)
    assert parse_version(None) == (None, None)
    assert parse_version("") == (None, None)


def test_data_without_values() -> None:
    """Nothing known yet means nothing shown, not an error."""
    data = DenonData()
    assert data.disc_status is None
    assert data.playback_status is None
    assert data.duration is None
    assert data.text("ti") is None
    data.values.update({"ET": "0000000", "RM": "0000000"})
    assert data.duration is None


def test_sample_rate() -> None:
    """Sample rate in kHz; anything else is unknown."""
    data = DenonData()
    assert _sample_rate(data) is None
    data.values["Fs"] = "48"
    assert _sample_rate(data) == 48.0
    data.values["Fs"] = "UKN"
    assert _sample_rate(data) is None


async def test_no_disc(hass: HomeAssistant, player: FakePlayer) -> None:
    """Without a disc, the media details are cleared."""
    player.values.update({"CD": "NC", "ST": "DVHM", "ET": "", "RM": ""})
    entry = make_entry(player.port)
    await setup_entry(hass, entry)
    try:
        disc = entity_id(hass, entry, "sensor", "disc_status")
        await wait_for(lambda: hass.states.get(disc).state == "no_disc")
        data = entry.runtime_data.data
        assert data.elapsed is None
        assert data.position is None
        player_id = entity_id(hass, entry, "media_player", "media_player")
        assert hass.states.get(player_id).attributes.get("media_position") is None
    finally:
        await unload_entry(hass, entry)


async def test_host_name(
    hass: HomeAssistant, player: FakePlayer, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A host name works; the IP address shown is the one it resolved to."""
    # Resolve the test name to IPv4 only: "localhost" can resolve to ::1 first
    # (GitHub runners), which the fake player and the test sandbox do not serve.
    resolve = socket.getaddrinfo

    def fake_getaddrinfo(host, *args, **kwargs):
        return resolve("127.0.0.1" if host == "player.test" else host, *args, **kwargs)

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)
    entry = make_entry(player.port)
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry, data={**entry.data, CONF_HOST: "player.test"})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    try:
        assert _ip_literal("player.test") is None
        sensor = entity_id(hass, entry, "sensor", "ip_address")
        await wait_for(lambda: hass.states.get(sensor).state == "127.0.0.1")
    finally:
        await unload_entry(hass, entry)


async def test_unknown_pushed_message_is_ignored(hass: HomeAssistant, player: FakePlayer) -> None:
    """A message with an unknown code changes nothing."""
    entry = make_entry(player.port)
    await setup_entry(hass, entry)
    try:
        before = dict(entry.runtime_data.data.values)
        player.push("ZZ99")
        player.push("STPP")
        await wait_for(lambda: entry.runtime_data.data.values.get("ST") == "PP")
        assert "ZZ99" not in entry.runtime_data.data.values
        assert set(entry.runtime_data.data.values) >= set(before) - {"ST"}
    finally:
        await unload_entry(hass, entry)


async def test_unexpected_error_is_logged_once_and_recovered(
    hass: HomeAssistant, player: FakePlayer, caplog: pytest.LogCaptureFixture
) -> None:
    """A bug in a poll does not stop the loop; it is logged once."""
    entry = make_entry(player.port)
    await setup_entry(hass, entry)
    coordinator = entry.runtime_data
    original = DenonCoordinator._poll
    failures = 0

    async def broken_poll(self: DenonCoordinator, *, full: bool) -> None:
        nonlocal failures
        if failures < 2:
            failures += 1
            raise RuntimeError("boom")
        await original(self, full=full)

    try:
        with (
            patch.object(DenonCoordinator, "_poll", broken_poll),
            patch.object(const, "RETRY_FIRST", 0.05),
            caplog.at_level(logging.DEBUG),
        ):
            await wait_for(lambda: failures == 2)
            await wait_for(lambda: coordinator.data.online, timeout=10)
        assert caplog.text.count("Unexpected error talking to") == 1
    finally:
        await unload_entry(hass, entry)


async def test_retry_delay_backs_off(hass: HomeAssistant) -> None:
    """Offline: 10 s, then 20 s, then 30 s; right after power-on every 5 s."""
    entry = make_entry(free_port())
    await setup_entry(hass, entry)
    coordinator = entry.runtime_data
    try:
        now = time.monotonic()
        coordinator._offline_since = now  # noqa: SLF001
        assert coordinator._retry_delay() == const.RETRY_FIRST  # noqa: SLF001
        coordinator._offline_since = now - const.FAST_RETRY_PERIOD - 0.1  # noqa: SLF001
        assert coordinator._retry_delay() == const.RETRY_MIDDLE  # noqa: SLF001
        coordinator._offline_since = now - const.MIDDLE_RETRY_PERIOD - 0.1  # noqa: SLF001
        assert coordinator._retry_delay() == const.RETRY_MAX  # noqa: SLF001
        coordinator._power_on_until = now + 60  # noqa: SLF001
        assert coordinator._retry_delay() == const.RETRY_POWER_ON  # noqa: SLF001
    finally:
        await unload_entry(hass, entry)


async def test_probe_when_the_player_comes_on_later(hass: HomeAssistant) -> None:
    """Added while off: the supported settings are detected once it answers."""
    port = free_port()
    entry = make_entry(port, capabilities=None)
    await setup_entry(hass, entry)
    fake = FakePlayer()
    try:
        assert entry.runtime_data.capabilities is None
        await fake.start(port)
        await wait_for(lambda: entry.data[const.CONF_CAPABILITIES] is not None, timeout=10)
        await wait_for(lambda: entry.state is ConfigEntryState.LOADED)
        assert "DVOV" in entry.data[const.CONF_CAPABILITIES]
        await hass.async_block_till_done()
    finally:
        await unload_entry(hass, entry)
        await fake.stop()


async def test_no_poll_scheduled_after_stop(hass: HomeAssistant, player: FakePlayer) -> None:
    """Once stopped, a push does not schedule a new poll."""
    entry = make_entry(player.port)
    await setup_entry(hass, entry)
    coordinator = entry.runtime_data
    await coordinator.async_stop()
    coordinator._schedule_poll(0.01)  # noqa: SLF001
    assert coordinator._poll_handle is None  # noqa: SLF001
    await unload_entry(hass, entry)
