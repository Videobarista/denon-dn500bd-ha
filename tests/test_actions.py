"""Actions raise translated errors when they fail while the player is on."""

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.denon_dn500bd.const import DOMAIN
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .common import entity_id, make_entry, setup_entry, unload_entry
from .fake_player import FakePlayer, wait_for


@pytest.fixture
async def entry(hass: HomeAssistant, player: FakePlayer) -> AsyncGenerator[MockConfigEntry]:
    """The integration set up against the fake player, with all settings read."""
    config_entry = make_entry(player.port)
    await setup_entry(hass, config_entry)
    switch = entity_id(hass, config_entry, "switch", "pcap")
    await wait_for(lambda: hass.states.get(switch).state == "on")
    yield config_entry
    await unload_entry(hass, config_entry)


async def test_refused_setting_raises(
    hass: HomeAssistant, entry: MockConfigEntry, player: FakePlayer
) -> None:
    """A setting the player does not accept tells the user so."""
    player.nack.add("PCAP01")
    switch = entity_id(hass, entry, "switch", "pcap")
    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call("switch", "turn_off", {"entity_id": switch}, blocking=True)
    assert err.value.translation_domain == DOMAIN
    assert err.value.translation_key == "command_refused"
    assert "did not accept the new setting" in str(err.value)
    assert hass.states.get(switch).state == "on"


async def test_refused_mute_raises(
    hass: HomeAssistant, entry: MockConfigEntry, player: FakePlayer
) -> None:
    """Mute is a setting too: a refusal is reported."""
    player.nack.add("mt00")
    player_id = entity_id(hass, entry, "media_player", "media_player")
    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call(
            "media_player",
            "volume_mute",
            {"entity_id": player_id, "is_volume_muted": True},
            blocking=True,
        )
    assert err.value.translation_key == "command_refused"


async def test_player_stops_answering_during_a_command(
    hass: HomeAssistant, entry: MockConfigEntry, player: FakePlayer
) -> None:
    """A command that gets no answer raises, and the player is checked again."""
    player.respond = False
    button = entity_id(hass, entry, "button", "menu_home")
    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call("button", "press", {"entity_id": button}, blocking=True)
    assert err.value.translation_key == "command_failed"
    assert "stopped answering" in str(err.value)
    connection = entity_id(hass, entry, "sensor", "connection")
    await wait_for(lambda: hass.states.get(connection).state == "offline")


async def test_read_back_without_answer_raises(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    player: FakePlayer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A setting that is accepted but not read back raises as well."""
    status = player._status  # noqa: SLF001 - the fake's own answer function

    def silent_read_back(code: str) -> str | None:
        return None if code == "PCAP" else status(code)

    monkeypatch.setattr(player, "_status", silent_read_back)
    switch = entity_id(hass, entry, "switch", "pcap")
    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call("switch", "turn_off", {"entity_id": switch}, blocking=True)
    assert err.value.translation_key == "command_failed"


async def test_invalid_command_raises(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """A command the guard refuses is never sent and raises."""
    with pytest.raises(HomeAssistantError) as err:
        await entry.runtime_data.async_send_command("PC HM")
    assert err.value.translation_key == "invalid_command"


async def test_refused_remote_command_stays_quiet(
    hass: HomeAssistant, entry: MockConfigEntry, player: FakePlayer
) -> None:
    """A refused remote key (menus, unskippable content) is not an error."""
    player.nack.add("PCHM")
    button = entity_id(hass, entry, "button", "menu_home")
    await hass.services.async_call("button", "press", {"entity_id": button}, blocking=True)
    assert "PCHM" in player.received


async def test_commands_while_off_are_skipped(
    hass: HomeAssistant, entry: MockConfigEntry, player: FakePlayer
) -> None:
    """With the player off, a command is skipped without an error."""
    await player.stop()
    player_id = entity_id(hass, entry, "media_player", "media_player")
    await wait_for(lambda: hass.states.get(player_id).state == "off")
    received = len(player.received)
    await hass.services.async_call(
        "media_player", "media_play", {"entity_id": player_id}, blocking=True
    )
    await hass.services.async_call(
        "media_player", "turn_off", {"entity_id": player_id}, blocking=True
    )
    assert len(player.received) == received


async def test_turn_on_while_on(
    hass: HomeAssistant, entry: MockConfigEntry, player: FakePlayer
) -> None:
    """Turning on a player that is already on sends the power-on command."""
    assert await entry.runtime_data.async_set_setting("PCAP", "00")
    await entry.runtime_data.async_turn_on()
    assert "PW00" in player.received
