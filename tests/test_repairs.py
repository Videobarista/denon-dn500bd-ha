"""Repair issue for a power-on entity that no longer exists."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pytest_homeassistant.common import async_mock_service

from custom_components.denon_dn500bd import issues
from custom_components.denon_dn500bd.const import CONF_POWER_ON_ENTITY, DOMAIN
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import issue_registry as ir

from .common import entity_id, make_entry, setup_entry, unload_entry
from .fake_player import free_port

POWER_ON = "script.denon_on"
TRANSLATIONS = Path(__file__).resolve().parents[1] / "custom_components" / DOMAIN / "translations"


def _issue(hass: HomeAssistant, entry) -> ir.IssueEntry | None:
    return ir.async_get(hass).async_get_issue(DOMAIN, issues.power_on_issue_id(entry))


async def test_missing_power_on_entity_creates_an_issue(hass: HomeAssistant) -> None:
    """A power-on entity that does not exist is reported, and turning on says why."""
    entry = make_entry(free_port(), options={CONF_POWER_ON_ENTITY: POWER_ON})
    await setup_entry(hass, entry)
    player_id = entity_id(hass, entry, "media_player", "media_player")
    try:
        issue = _issue(hass, entry)
        assert issue is not None
        assert issue.translation_key == "power_on_entity_missing"
        assert issue.translation_placeholders == {"entity_id": POWER_ON, "name": entry.title}
        assert not issue.is_fixable
        with pytest.raises(HomeAssistantError) as err:
            await hass.services.async_call(
                "media_player", "turn_on", {"entity_id": player_id}, blocking=True
            )
        assert err.value.translation_key == "power_on_entity_missing"
    finally:
        await unload_entry(hass, entry)


async def test_issue_follows_the_entity(hass: HomeAssistant) -> None:
    """The issue goes away when the entity appears and comes back when it is removed."""
    calls = async_mock_service(hass, "script", "turn_on")
    entry = make_entry(free_port(), options={CONF_POWER_ON_ENTITY: POWER_ON})
    await setup_entry(hass, entry)
    try:
        assert _issue(hass, entry) is not None
        hass.states.async_set(POWER_ON, "off")
        await hass.async_block_till_done()
        assert _issue(hass, entry) is None
        await entry.runtime_data.async_turn_on()
        assert len(calls) == 1
        hass.states.async_remove(POWER_ON)
        await hass.async_block_till_done()
        assert _issue(hass, entry) is not None
    finally:
        await unload_entry(hass, entry)


async def test_existing_entity_creates_no_issue(hass: HomeAssistant) -> None:
    """An existing power-on entity, or none at all, is fine."""
    hass.states.async_set(POWER_ON, "off")
    entry = make_entry(free_port(), options={CONF_POWER_ON_ENTITY: POWER_ON})
    await setup_entry(hass, entry)
    other = make_entry(free_port(), title="Second player")
    other.add_to_hass(hass)
    assert await hass.config_entries.async_setup(other.entry_id)
    await hass.async_block_till_done()
    try:
        assert _issue(hass, entry) is None
        assert _issue(hass, other) is None
    finally:
        await unload_entry(hass, entry)
        await unload_entry(hass, other)


async def test_clearing_the_option_removes_the_issue(hass: HomeAssistant) -> None:
    """Choosing no power-on entity in the options clears the issue."""
    entry = make_entry(free_port(), options={CONF_POWER_ON_ENTITY: POWER_ON})
    await setup_entry(hass, entry)
    assert _issue(hass, entry) is not None
    options = {key: value for key, value in entry.options.items() if key != CONF_POWER_ON_ENTITY}
    hass.config_entries.async_update_entry(entry, options=options)
    await hass.async_block_till_done()
    try:
        assert entry.state is ConfigEntryState.LOADED
        assert _issue(hass, entry) is None
    finally:
        await unload_entry(hass, entry)


async def test_removing_the_entry_removes_the_issue(hass: HomeAssistant) -> None:
    """A deleted entry leaves no repair issue behind."""
    entry = make_entry(free_port(), options={CONF_POWER_ON_ENTITY: POWER_ON})
    await setup_entry(hass, entry)
    assert _issue(hass, entry) is not None
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert _issue(hass, entry) is None


async def test_unsupported_power_on_entity(hass: HomeAssistant) -> None:
    """An entity outside the supported domains is refused with an explanation."""
    hass.states.async_set("light.denon_power", "off")
    entry = make_entry(free_port(), options={CONF_POWER_ON_ENTITY: "light.denon_power"})
    await setup_entry(hass, entry)
    try:
        with pytest.raises(HomeAssistantError) as err:
            await entry.runtime_data.async_turn_on()
        assert err.value.translation_key == "power_on_entity_unsupported"
    finally:
        await unload_entry(hass, entry)


@pytest.mark.parametrize("language", ["en", "nl"])
def test_issue_and_errors_are_translated(language: str) -> None:
    """Every issue and error the code raises has a text with the right placeholders."""
    strings = json.loads((TRANSLATIONS / f"{language}.json").read_text(encoding="utf-8"))
    issue = strings["issues"]["power_on_entity_missing"]
    for text in (issue["title"], issue["description"]):
        assert "{name}" in text
    assert "{entity_id}" in issue["description"]
    errors = strings["exceptions"]
    for key in (
        "command_failed",
        "command_refused",
        "too_many_commands",
        "invalid_command",
        "power_on_entity_missing",
        "power_on_entity_unsupported",
    ):
        assert "{name}" in errors[key]["message"], key
