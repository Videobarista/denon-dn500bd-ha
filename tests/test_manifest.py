"""Repository metadata: manifest categories and connectivity, minimum version.

Hassfest only warns about an unknown category or connectivity in a custom
integration, while the HACS action fails on it; these tests catch a typo
before either of them runs.
"""

from __future__ import annotations

import json
from pathlib import Path

import homeassistant

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = json.loads(
    (ROOT / "custom_components" / "denon_dn500bd" / "manifest.json").read_text(encoding="utf-8")
)
GENERATED = Path(homeassistant.__file__).parent / "generated"


def _load(name: str) -> list[dict]:
    return json.loads((GENERATED / name).read_text(encoding="utf-8"))


def test_categories_are_known() -> None:
    """Every category exists in Home Assistant (a subcategory as parent.child)."""
    known: set[str] = set()
    for category in _load("integration_categories.json"):
        known.add(category["slug"])
        known.update(f"{category['slug']}.{sub['slug']}" for sub in category["subcategories"])
    assert MANIFEST["categories"]
    assert set(MANIFEST["categories"]) <= known


def test_connectivity_is_known_and_local() -> None:
    """The connectivity exists in Home Assistant and is the local network only."""
    known = {value["slug"] for value in _load("integration_connectivity.json")}
    assert set(MANIFEST["connectivity"]) <= known
    assert MANIFEST["connectivity"] == ["network"]


def test_readme_states_the_minimum_version() -> None:
    """The README names the same minimum Home Assistant version as hacs.json.

    2025.3 is the first release with AddConfigEntryEntitiesCallback, which every
    entity platform imports; on 2025.2 those platforms cannot load.
    """
    hacs = json.loads((ROOT / "hacs.json").read_text(encoding="utf-8"))
    major, minor, _patch = hacs["homeassistant"].split(".")
    assert (int(major), int(minor)) >= (2025, 3)
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert f"- Home Assistant {major}.{minor} or newer." in readme
