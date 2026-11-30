
from pathlib import Path
import shutil

import pytest

import config
import data_loader
import hitl


@pytest.fixture(autouse=True)
def isolated_workspace(tmp_path, monkeypatch):

    fixture_dir = (
        Path(__file__).resolve().parent
        / "fixtures"
        / "demo"
    )

    data_root = tmp_path / "data"
    demo_root = data_root / "demo"
    professor_root = data_root / "professor"
    state_root = tmp_path / "state"

    data_root.mkdir(parents=True)

    shutil.copytree(fixture_dir, demo_root)
    shutil.copytree(fixture_dir, professor_root)

    for source in fixture_dir.glob("*.json"):

        shutil.copy2(
            source,
            data_root / source.name
        )

    monkeypatch.setattr(config, "DATA_DIR", data_root)
    monkeypatch.setattr(config, "STATE_DIR", state_root)

    monkeypatch.setattr(
        data_loader, "DATA_DIR", data_root
    )

    monkeypatch.setattr(
        data_loader, "DEMO_DIR", demo_root
    )

    monkeypatch.setattr(
        data_loader, "PROFESSOR_DIR", professor_root
    )

    monkeypatch.setattr(
        data_loader,
        "WORKSPACE_DIRS",
        {
            "personal": data_root,
            "demo": demo_root,
            "professor": professor_root
        }
    )

    monkeypatch.setattr(
        hitl, "STATE_DIR", state_root
    )
