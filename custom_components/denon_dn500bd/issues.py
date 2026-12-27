"""Repair issues for the Denon DN-500BD MKII.

The player's network port is off in standby, so it can only be switched on
through a Home Assistant entity the user picks in the options. When that
entity no longer exists (a script deleted or renamed, a smart plug removed),
the player cannot be switched on from Home Assistant anymore: a repair issue
explains how to choose another one. The issue disappears by itself once the
entity exists again or the option is changed.
"""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.start import async_at_started

from .const import CONF_POWER_ON_ENTITY, DOMAIN

ISSUE_POWER_ON_MISSING = "power_on_entity_missing"


def power_on_issue_id(entry: ConfigEntry) -> str:
    """Issue id of the missing power-on entity for one entry."""
    return f"{ISSUE_POWER_ON_MISSING}_{entry.entry_id}"


@callback
def async_check_power_on_entity(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Create or remove the issue; True when the entity exists or none is set."""
    entity_id = entry.options.get(CONF_POWER_ON_ENTITY)
    if entity_id and hass.states.get(entity_id) is None:
        ir.async_create_issue(
            hass,
            DOMAIN,
            power_on_issue_id(entry),
            is_fixable=False,
            is_persistent=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key=ISSUE_POWER_ON_MISSING,
            translation_placeholders={"entity_id": entity_id, "name": entry.title},
        )
        return False
    ir.async_delete_issue(hass, DOMAIN, power_on_issue_id(entry))
    return True


@callback
def async_setup_power_on_check(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Check the power-on entity once Home Assistant has started, then follow it.

    Checking earlier would report scripts and switches that simply have not
    been set up yet.
    """
    entity_id = entry.options.get(CONF_POWER_ON_ENTITY)
    if not entity_id:
        async_delete_issues(hass, entry)
        return

    @callback
    def _async_started(_hass: HomeAssistant) -> None:
        async_check_power_on_entity(hass, entry)

    @callback
    def _async_changed(event: Event[EventStateChangedData]) -> None:
        if event.data["old_state"] is None or event.data["new_state"] is None:
            async_check_power_on_entity(hass, entry)

    entry.async_on_unload(async_at_started(hass, _async_started))
    entry.async_on_unload(async_track_state_change_event(hass, [entity_id], _async_changed))


@callback
def async_delete_issues(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Remove the issues of an entry (power-on entity cleared, entry removed)."""
    ir.async_delete_issue(hass, DOMAIN, power_on_issue_id(entry))
