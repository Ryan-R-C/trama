"""T-50: ``trama init`` declares the plugin in the scaffold (RN-904, RN-909)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner
from trama import plugin_declaration
from trama.cli import main
from trama.plugin_declaration import (
    MARKETPLACE_NAME,
    PLUGIN_ID,
    declaration,
    declare_plugin,
)

ROOT = Path(__file__).resolve().parents[2]
BRIEFING = "# My App\n\nA test briefing.\n"


def _init(tmp_path: Path) -> Any:
    briefing = tmp_path / "briefing.md"
    briefing.write_text(BRIEFING, encoding="utf-8")
    return CliRunner().invoke(
        main, ["init", "--briefing", str(briefing), "--dest", str(tmp_path / "out")]
    )


def _settings_file(tmp_path: Path, content: str) -> Path:
    path = tmp_path / "out" / ".claude" / "settings.json"
    path.parent.mkdir(parents=True)
    path.write_text(content, encoding="utf-8")
    return path


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def test_rn909_declaration_names_match_the_marketplace_manifest() -> None:
    manifest = _read(ROOT / ".claude-plugin" / "marketplace.json")
    plugin = manifest["plugins"][0]["name"]

    assert MARKETPLACE_NAME == manifest["name"]
    assert PLUGIN_ID == f"{plugin}@{manifest['name']}"


def test_rn904_init_writes_the_plugin_declaration(tmp_path: Path) -> None:
    result = _init(tmp_path)

    assert result.exit_code == 0, result.output
    settings = tmp_path / "out" / ".claude" / "settings.json"
    assert _read(settings) == {
        "extraKnownMarketplaces": {
            "trama": {"source": {"source": "github", "repo": "Ryan-R-C/trama"}}
        },
        "enabledPlugins": {"trama-agent@trama": True},
    }
    assert settings.read_text(encoding="utf-8").endswith("}\n")
    assert str(settings) in result.output


def test_rn909_declaration_adds_the_ref_when_set(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(plugin_declaration, "MARKETPLACE_REF", "a-tag")

    source = declaration()["extraKnownMarketplaces"]["trama"]["source"]

    assert source["ref"] == "a-tag"


def test_rn909_declaration_keeps_permissions_and_sandbox_unchanged(
    tmp_path: Path,
) -> None:
    template = (ROOT / ".claude" / "settings.json").read_text(encoding="utf-8")
    original = json.loads(template)
    for key in ("extraKnownMarketplaces", "enabledPlugins"):
        original.pop(key, None)
    settings = _settings_file(tmp_path, json.dumps(original))

    assert declare_plugin(settings) == []

    merged = _read(settings)
    assert merged == {**original, **declaration()}
    assert list(merged)[: len(original)] == list(original)


def test_rn909_declaration_keeps_other_marketplaces_and_plugins(
    tmp_path: Path,
) -> None:
    other = {"source": {"source": "github", "repo": "acme/tools"}}
    settings = _settings_file(
        tmp_path,
        json.dumps(
            {
                "extraKnownMarketplaces": {"acme": other},
                "enabledPlugins": {"tool@acme": False},
                "model": "é",
            }
        ),
    )

    assert declare_plugin(settings) == []

    merged = _read(settings)
    assert merged["extraKnownMarketplaces"]["acme"] == other
    assert merged["extraKnownMarketplaces"]["trama"]
    assert merged["enabledPlugins"] == {"tool@acme": False, PLUGIN_ID: True}
    assert '"é"' in settings.read_text(encoding="utf-8")


def test_rn909_declaration_is_idempotent(tmp_path: Path) -> None:
    settings = tmp_path / "out" / ".claude" / "settings.json"
    assert declare_plugin(settings) == []
    first = settings.read_bytes()

    assert declare_plugin(settings) == []
    assert settings.read_bytes() == first

    # A complete declaration is left as it is, formatting included.
    compact = json.dumps(declaration())
    settings.write_text(compact, encoding="utf-8")
    assert declare_plugin(settings) == []
    assert settings.read_text(encoding="utf-8") == compact


def test_rn909_declaration_keeps_an_existing_ref_or_disabled_plugin(
    tmp_path: Path,
) -> None:
    pinned = {"source": {"source": "github", "repo": "Ryan-R-C/trama", "ref": "v9"}}
    settings = _settings_file(
        tmp_path,
        json.dumps(
            {
                "extraKnownMarketplaces": {MARKETPLACE_NAME: pinned},
                "enabledPlugins": {PLUGIN_ID: False},
            }
        ),
    )
    before = settings.read_bytes()

    result = _init(tmp_path)

    assert result.exit_code == 0, result.output
    assert settings.read_bytes() == before
    assert "⚠" in result.output
    assert MARKETPLACE_NAME in result.output
    assert f"{PLUGIN_ID} is disabled" in result.output


@pytest.mark.parametrize(
    "content",
    [
        "{not json",
        "",
        "[]",
        '{"extraKnownMarketplaces": []}',
        '{"extraKnownMarketplaces": {"trama": "Ryan-R-C/trama"}}',
        '{"extraKnownMarketplaces": {"trama": {"source": "github"}}}',
        '{"enabledPlugins": ["trama-agent@trama"]}',
        '{"enabledPlugins": {"trama-agent@trama": "yes"}}',
    ],
)
def test_rn706_init_refuses_unreadable_settings_and_writes_nothing(
    tmp_path: Path, content: str
) -> None:
    settings = _settings_file(tmp_path, content)

    result = _init(tmp_path)

    assert result.exit_code == 1, result.output
    assert str(settings) in result.output
    assert "Traceback" not in result.output
    assert settings.read_text(encoding="utf-8") == content
    written = [p for p in (tmp_path / "out").rglob("*") if p.is_file()]
    assert written == [settings]


def test_rn706_init_refuses_a_claude_path_that_is_a_file(tmp_path: Path) -> None:
    dest = tmp_path / "out"
    dest.mkdir()
    (dest / ".claude").write_text("x", encoding="utf-8")

    result = _init(tmp_path)

    assert result.exit_code == 1, result.output
    assert [p.name for p in dest.iterdir()] == [".claude"]
