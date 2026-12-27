"""Icons come from icons.json, one for every translated entity."""

from __future__ import annotations

import json
from pathlib import Path
import re

FOLDER = Path(__file__).resolve().parents[1] / "custom_components" / "denon_dn500bd"


def _load(name: str) -> dict:
    return json.loads((FOLDER / name).read_text(encoding="utf-8"))


def test_every_entity_has_an_icon() -> None:
    """icons.json and the entity translations name the same entities."""
    icons = _load("icons.json")["entity"]
    names = _load("translations/en.json")["entity"]
    for platform, entities in names.items():
        assert set(icons.get(platform, {})) == set(entities), platform
    for platform, entities in icons.items():
        for key, icon in entities.items():
            assert re.fullmatch(r"mdi:[a-z0-9-]+", icon["default"]), (platform, key)
            for state, state_icon in icon.get("state", {}).items():
                assert state in names[platform][key]["state"], (platform, key, state)
                assert re.fullmatch(r"mdi:[a-z0-9-]+", state_icon), (platform, key, state)


def test_no_icons_in_the_code() -> None:
    """Icons are not set in Python, so icons.json is the only source."""
    for path in FOLDER.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "_attr_icon" not in text, path.name
        assert '"mdi:' not in text, path.name
