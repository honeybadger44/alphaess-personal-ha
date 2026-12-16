import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "custom_components" / "alphaess_personal"


def test_hacs_package_complete_and_one_integration_only():
    manifest = json.loads((PACKAGE / "manifest.json").read_text())
    assert manifest["domain"] == "alphaess_personal"
    assert manifest["config_flow"] is True
    assert manifest["version"] == "0.2.0"
    for key in ("name", "documentation", "issue_tracker", "codeowners"):
        assert manifest[key]
    assert json.loads((ROOT / "hacs.json").read_text())["homeassistant"] == "2025.12.0"
    assert (ROOT / "brand" / "icon.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    assert (
        len(
            [
                p
                for p in (ROOT / "custom_components").iterdir()
                if p.is_dir() and p.name != "__pycache__"
            ]
        )
        == 1
    )
    assert (ROOT / "LICENSE").is_file()


def test_translations_match_and_cover_all_flow_errors():
    strings = json.loads((PACKAGE / "strings.json").read_text())
    assert strings == json.loads((PACKAGE / "translations" / "en.json").read_text())
    assert {"user", "site", "roles", "reauth_confirm"} <= strings["config"]["step"].keys()
    assert {
        "invalid_auth",
        "cannot_connect",
        "invalid_roles",
        "no_sites",
        "need_two_units",
        "invalid_site",
        "site_not_found",
        "unsupported_telemetry",
    } <= strings["config"]["error"].keys()


def test_runtime_has_no_control_surface_or_device_write_paths():
    assert not any(
        (PACKAGE / name).exists()
        for name in ("services.yaml", "switch.py", "button.py", "number.py", "actions.py")
    )
    for file in PACKAGE.glob("*.py"):
        source = file.read_text()
        ast.parse(source)
        assert "charge-control" not in source
        assert "updateChargeConfigInfo" not in source
        assert "setTimeChargeBySn" not in source
        assert "async_register(" not in source
