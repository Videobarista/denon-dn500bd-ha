"""MAC and IP address on the device page: the ARP cache lookup and the device registry."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.denon_dn500bd import mac_address
from custom_components.denon_dn500bd.const import CONF_MAC, CONF_POLL_INTERVAL, DOMAIN
from custom_components.denon_dn500bd.diagnostics import async_get_config_entry_diagnostics
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr

from .common import entity_id, make_entry, unload_entry
from .fake_player import FakePlayer, free_port, wait_for

# Made-up MAC address (never a real one in the repo).
MAC = "7c:2e:0d:00:00:01"
HOST = "127.0.0.1"

ARP_TEXT = (
    "IP address       HW type     Flags       HW address            Mask     Device\n"
    f"192.0.2.10       0x1         0x2         {MAC.upper()}     *        eth0\n"
    "192.0.2.11       0x1         0x0         00:00:00:00:00:00     *        eth0\n"
    "192.0.2.12       0x1         0x2         ff:ff:ff:ff:ff:ff     *        eth0\n"
    "192.0.2.13       0x1         0x2         not-a-mac             *        eth0\n"
    "192.0.2.14       0x1         0x6         7c:2e:0d:00:00:02     *        eth0\n"
    "short line\n"
)


def test_parse_arp_table() -> None:
    """Only complete entries with a real MAC address are used."""
    assert mac_address.parse_arp_table(ARP_TEXT) == {
        "192.0.2.10": MAC,
        "192.0.2.14": "7c:2e:0d:00:00:02",
    }


def test_lookup_reads_the_cache(tmp_path: Path) -> None:
    """The lookup reads the ARP cache file and finds the address."""
    table = tmp_path / "arp"
    table.write_text(ARP_TEXT)
    with patch.object(mac_address, "ARP_TABLE", table):
        assert mac_address.lookup_mac_address("192.0.2.10") == MAC
        assert mac_address.lookup_mac_address("192.0.2.99") is None


def test_lookup_without_a_cache(tmp_path: Path) -> None:
    """A system without /proc/net/arp simply has no MAC address to offer."""
    with patch.object(mac_address, "ARP_TABLE", tmp_path / "missing"):
        assert mac_address.read_arp_table() == {}
        assert mac_address.lookup_mac_address("192.0.2.10") is None


def _device(hass: HomeAssistant, entry: MockConfigEntry) -> dr.DeviceEntry:
    registry = dr.async_get(hass)
    devices = [
        device
        for device in dr.async_entries_for_config_entry(registry, entry.entry_id)
        if (DOMAIN, entry.entry_id) in device.identifiers
    ]
    assert len(devices) == 1
    return devices[0]


async def _setup(hass: HomeAssistant, entry: MockConfigEntry, found: str | None) -> MagicMock:
    """Set the entry up with an ARP cache that knows ``found`` for the player."""
    entry.add_to_hass(hass)
    with patch("custom_components.denon_dn500bd.lookup_mac_address", return_value=found) as lookup:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        await wait_for(lambda: lookup.called)
        await hass.async_block_till_done()
    return lookup


def _mac_connections(device: dr.DeviceEntry) -> set[tuple[str, str]]:
    return {c for c in device.connections if c[0] == dr.CONNECTION_NETWORK_MAC}


async def test_mac_address_learned_from_the_arp_cache(
    hass: HomeAssistant, player: FakePlayer
) -> None:
    """Once the player answered, its MAC address shows on the device page."""
    entry = make_entry(player.port)
    lookup = await _setup(hass, entry, MAC)
    coordinator = entry.runtime_data
    try:
        lookup.assert_called_once_with(HOST)
        assert entry.data[CONF_MAC] == MAC
        assert _mac_connections(_device(hass, entry)) == {(dr.CONNECTION_NETWORK_MAC, MAC)}
        # Learning the MAC address is not a settings change: no reload.
        assert entry.state is ConfigEntryState.LOADED
        assert entry.runtime_data is coordinator
    finally:
        await unload_entry(hass, entry)


async def test_ip_address_sensor(hass: HomeAssistant, player: FakePlayer) -> None:
    """The IP address the player was reached at is shown, also while it is off."""
    entry = make_entry(player.port)
    await _setup(hass, entry, None)
    sensor = entity_id(hass, entry, "sensor", "ip_address")
    try:
        assert hass.states.get(sensor).state == HOST
        await player.stop()
        await wait_for(lambda: not entry.runtime_data.data.online)
        assert hass.states.get(sensor).state == HOST
    finally:
        await unload_entry(hass, entry)


async def test_ip_address_known_before_the_first_answer(hass: HomeAssistant) -> None:
    """A player that is off shows the configured IP address."""
    entry = make_entry(free_port())
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    try:
        assert hass.states.get(entity_id(hass, entry, "sensor", "ip_address")).state == HOST
        assert CONF_MAC not in entry.data
    finally:
        await unload_entry(hass, entry)


async def test_no_mac_address_in_the_cache(hass: HomeAssistant, player: FakePlayer) -> None:
    """A player outside the network segment just shows no MAC address."""
    entry = make_entry(player.port)
    await _setup(hass, entry, None)
    try:
        assert CONF_MAC not in entry.data
        assert _mac_connections(_device(hass, entry)) == set()
    finally:
        await unload_entry(hass, entry)


async def test_known_mac_address_is_shown_without_a_lookup(
    hass: HomeAssistant, player: FakePlayer
) -> None:
    """A MAC address found earlier is used as is."""
    entry = make_entry(player.port)
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry, data={**entry.data, CONF_MAC: MAC})
    with patch("custom_components.denon_dn500bd.lookup_mac_address") as lookup:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    try:
        lookup.assert_not_called()
        assert _mac_connections(_device(hass, entry)) == {(dr.CONNECTION_NETWORK_MAC, MAC)}
    finally:
        await unload_entry(hass, entry)


async def test_old_mac_address_is_removed(hass: HomeAssistant, player: FakePlayer) -> None:
    """After a new address (maybe another player) the old MAC address goes away."""
    entry = make_entry(player.port)
    await _setup(hass, entry, MAC)
    try:
        data = {key: value for key, value in entry.data.items() if key != CONF_MAC}
        with patch("custom_components.denon_dn500bd.lookup_mac_address", return_value=None):
            hass.config_entries.async_update_entry(entry, data=data)
            await hass.async_block_till_done()
            await wait_for(lambda: entry.state is ConfigEntryState.LOADED)
            await hass.async_block_till_done()
        assert _mac_connections(_device(hass, entry)) == set()
    finally:
        await unload_entry(hass, entry)


async def test_mac_address_that_cannot_be_added(
    hass: HomeAssistant, player: FakePlayer, caplog: pytest.LogCaptureFixture
) -> None:
    """Where Home Assistant refuses a MAC address another device has, setup goes on."""
    registry = dr.async_get(hass)
    collision = dr.DeviceConnectionCollisionError({(dr.CONNECTION_NETWORK_MAC, MAC)}, MagicMock())
    entry = make_entry(player.port)
    with patch.object(type(registry), "async_update_device", side_effect=collision):
        await _setup(hass, entry, MAC)
    try:
        assert entry.state is ConfigEntryState.LOADED
        assert _mac_connections(_device(hass, entry)) == set()
        assert "already registered to another device" in caplog.text
        assert MAC not in caplog.text
    finally:
        await unload_entry(hass, entry)


async def test_settings_change_still_reloads(hass: HomeAssistant, player: FakePlayer) -> None:
    """Changed options reload the entry, as before."""
    entry = make_entry(player.port)
    await _setup(hass, entry, None)
    coordinator = entry.runtime_data
    try:
        hass.config_entries.async_update_entry(entry, options={CONF_POLL_INTERVAL: 0.3})
        await hass.async_block_till_done()
        await wait_for(lambda: entry.runtime_data is not coordinator)
        await wait_for(lambda: entry.state is ConfigEntryState.LOADED)
    finally:
        await unload_entry(hass, entry)


async def test_diagnostics_hide_the_mac_address(hass: HomeAssistant, player: FakePlayer) -> None:
    """The MAC address does not end up in a diagnostics file."""
    entry = make_entry(player.port)
    await _setup(hass, entry, MAC)
    try:
        diagnostics = await async_get_config_entry_diagnostics(hass, entry)
        assert MAC not in str(diagnostics)
        assert MAC.upper() not in str(diagnostics)
        assert HOST not in str(diagnostics)
    finally:
        await unload_entry(hass, entry)
