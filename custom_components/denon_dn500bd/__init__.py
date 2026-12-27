"""Denon DN-500BD MKII Blu-ray player integration.

Not affiliated with, endorsed by or connected to Denon, Denon Professional,
inMusic Brands or D&M Holdings. All product names are used for
identification only.
"""

from __future__ import annotations

import logging

from homeassistant.const import EVENT_HOMEASSISTANT_STOP, Platform
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr

from . import issues
from .const import CONF_MAC, DEFAULT_TITLE, DOMAIN, OLD_DEFAULT_TITLE
from .coordinator import DenonConfigEntry, DenonCoordinator, settings_snapshot
from .mac_address import lookup_mac_address

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.MEDIA_PLAYER,
    Platform.SENSOR,
    Platform.BUTTON,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SWITCH,
]


async def async_setup_entry(hass: HomeAssistant, entry: DenonConfigEntry) -> bool:
    """Set up the player. Never fails because the player is switched off."""
    if entry.title == OLD_DEFAULT_TITLE:
        hass.config_entries.async_update_entry(entry, title=DEFAULT_TITLE)
    coordinator = DenonCoordinator(hass, entry)
    entry.runtime_data = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    async def _async_close_on_stop(_event: Event) -> None:
        """Home Assistant does not unload entries when it stops: close the connection."""
        _LOGGER.debug("Home Assistant is stopping, closing connection to %s", entry.title)
        await coordinator.async_stop()

    entry.async_on_unload(hass.bus.async_listen(EVENT_HOMEASSISTANT_STOP, _async_close_on_stop))
    await coordinator.async_start()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    async_link_mac_address(hass, entry)
    _async_learn_mac_address(hass, entry)
    issues.async_setup_power_on_check(hass, entry)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: DenonConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: DenonConfigEntry) -> None:
    """Remove the repair issues of a deleted entry."""
    issues.async_delete_issues(hass, entry)


async def _async_update_listener(hass: HomeAssistant, entry: DenonConfigEntry) -> None:
    """Reload when the options or the data (address, capability cache) changed.

    A MAC address found on the network changes no setting, so it is only added
    to the device page, without a reload.
    """
    if settings_snapshot(entry) != entry.runtime_data.setup_snapshot:
        hass.config_entries.async_schedule_reload(entry.entry_id)
        return
    async_link_mac_address(hass, entry)


@callback
def async_link_mac_address(hass: HomeAssistant, entry: DenonConfigEntry) -> None:
    """Show the player's MAC address on its device page, once it is known.

    A MAC address left from an earlier address (another player) is removed. A
    MAC address that another integration (a router, for instance) already
    registered on a device of its own cannot be added; the device then shows
    no MAC address and nothing else changes.
    """
    registry = dr.async_get(hass)
    identifier = (DOMAIN, entry.entry_id)
    device = next(
        (
            device
            for device in dr.async_entries_for_config_entry(registry, entry.entry_id)
            if identifier in device.identifiers
        ),
        None,
    )
    if device is None:
        return
    mac = entry.data.get(CONF_MAC)
    wanted = {(dr.CONNECTION_NETWORK_MAC, dr.format_mac(mac))} if mac else set()
    stale = {c for c in device.connections if c[0] == dr.CONNECTION_NETWORK_MAC} - wanted
    connections = (set(device.connections) - stale) | wanted
    if connections == set(device.connections):
        return
    try:
        registry.async_update_device(device.id, new_connections=connections)
    except dr.DeviceConnectionCollisionError:
        # The error names the other device and the address; neither belongs in
        # a log that may end up in a public issue.
        _LOGGER.info(
            "The MAC address of %s is already registered to another device in Home "
            "Assistant, so it is not shown on the player's device page",
            entry.title,
        )


@callback
def _async_learn_mac_address(hass: HomeAssistant, entry: DenonConfigEntry) -> None:
    """Look the MAC address up in the ARP cache once the player has answered.

    One lookup per start, and only while no MAC address is known. The address
    is stored in the entry, which the update listener adds to the device page.
    """
    if entry.data.get(CONF_MAC):
        return
    coordinator = entry.runtime_data
    started = False

    async def _async_lookup(address: str) -> None:
        mac = await hass.async_add_executor_job(lookup_mac_address, address)
        if mac is None:
            _LOGGER.debug("No MAC address for %s in the ARP cache", entry.title)
            return
        hass.config_entries.async_update_entry(entry, data={**entry.data, CONF_MAC: mac})

    @callback
    def _async_check() -> None:
        nonlocal started
        address = coordinator.client.peer_address
        if started or address is None or not coordinator.data.online:
            return
        started = True
        entry.async_create_background_task(hass, _async_lookup(address), f"{DOMAIN} MAC lookup")

    entry.async_on_unload(coordinator.async_add_listener(_async_check))
    _async_check()
