"""The repo as a Claude Code plugin: manifests, the launcher and the four skills."""

import json
import os
import re
import subprocess
from pathlib import Path

import pytest
import typer.main
import yaml

from nivesh_cli.main import app
from nivesh_core.config import load_settings
from nivesh_core.profile import load_profile
from nivesh_mcp.registry import SERVERS

ROOT = Path(__file__).resolve().parents[2]
LAUNCHER = ROOT / "bin" / "nivesh"
SKILLS = sorted((ROOT / "skills").glob("*/SKILL.md"))


def manifest(name: str) -> dict:
    return json.loads((ROOT / ".claude-plugin" / name).read_text())


def test_marketplace_offers_the_repo_root_as_the_plugin() -> None:
    plugin, market = manifest("plugin.json"), manifest("marketplace.json")
    assert plugin["name"] == "nivesh" and plugin["version"] and plugin["license"] == "MIT"
    assert [(p["name"], p["source"]) for p in market["plugins"]] == [("nivesh", "./")]
    assert (ROOT / "LICENSE").read_text().startswith("MIT License")


def test_every_registry_server_is_declared_through_the_launcher() -> None:
    # all of them: a name left out falls back to the dev `.mcp.json`, which cannot run elsewhere
    servers = manifest("plugin.json")["mcpServers"]
    assert set(servers) == set(SERVERS)
    for name, cfg in servers.items():
        assert cfg["command"] == "${CLAUDE_PLUGIN_ROOT}/bin/nivesh"
        assert cfg["args"] == ["mcp-serve", name]


def run_launcher(tmp_path: Path, *args: str) -> dict[str, str]:
    """Run bin/nivesh with a stand-in `uv` that prints what it was given."""
    stub = tmp_path / "stub"
    stub.mkdir(exist_ok=True)
    (stub / "uv").write_text(
        '#!/bin/sh\necho "args=$*"\necho "cfg=$NIVESH_CONFIG_DIR"\n'
        'echo "venv=$UV_PROJECT_ENVIRONMENT"\n'
    )
    (stub / "uv").chmod(0o755)
    env = {"HOME": str(tmp_path), "PATH": f"{stub}:{os.environ['PATH']}"}
    done = subprocess.run(  # noqa: S603 - our own launcher, fixed arguments
        [str(LAUNCHER), *args], env=env, cwd=tmp_path, capture_output=True, text=True, check=True
    )
    return dict(line.split("=", 1) for line in done.stdout.splitlines())


def test_launcher_keeps_config_data_and_venv_outside_the_plugin(tmp_path: Path) -> None:
    seen = run_launcher(tmp_path, "xray", "--json")
    home = tmp_path / ".nivesh"
    assert seen["cfg"] == str(home / "config")
    assert seen["venv"] == str(home / "venv")
    assert seen["args"] == f"run --quiet --frozen --no-dev --project {ROOT} nivesh xray --json"
    settings = load_settings(home / "config" / "nivesh.yaml")
    assert settings.data_dir == str(home / "data")
    text = (home / "config" / "nivesh.yaml").read_text()
    assert "example.invalid" not in text and 'IN: "NIFTY 50"' in text
    load_profile(home / "config" / "profile.yaml")
    assert list((home / "config" / "screens").glob("*.yaml"))


def test_launcher_never_overwrites_the_users_config(tmp_path: Path) -> None:
    run_launcher(tmp_path, "status")
    cfg = tmp_path / ".nivesh" / "config" / "nivesh.yaml"
    cfg.write_text(cfg.read_text() + "# mine\n")
    run_launcher(tmp_path, "status")
    assert cfg.read_text().endswith("# mine\n")


def test_launcher_serves_mcp_without_importing_from_the_users_folder(tmp_path: Path) -> None:
    seen = run_launcher(tmp_path, "mcp-serve", "market")
    assert seen["args"].endswith("python -P -m nivesh_mcp market")


def front(path: Path) -> dict:
    return yaml.safe_load(path.read_text().split("---\n")[1])


def test_the_four_skills_exist_with_routable_descriptions() -> None:
    assert {p.parent.name for p in SKILLS} == {"setup", "stock", "portfolio", "status"}
    for path in SKILLS:
        meta = front(path)
        assert meta["name"] == path.parent.name
        assert len(meta["description"]) > 60, path
        assert "${CLAUDE_PLUGIN_ROOT}/bin/nivesh" in path.read_text(), path


@pytest.mark.parametrize("skill", ["stock", "portfolio"])
def test_verdict_skills_carry_the_disclaimer(skill: str) -> None:
    assert "not investment advice" in (ROOT / "skills" / skill / "SKILL.md").read_text()


@pytest.mark.parametrize("path", SKILLS, ids=lambda p: p.parent.name)
def test_every_command_a_skill_names_exists(path: Path) -> None:
    lines = re.findall(r"^\s*nivesh ([^\n#]+)", path.read_text(), re.M)
    assert lines, path
    for line in lines:
        node = typer.main.get_command(app)
        for word in line.split():
            children = getattr(node, "commands", None)
            if children is None:
                break
            assert word in children, f"{path.parent.name}: nivesh {line}"
            node = children[word]


@pytest.mark.parametrize("char", ["&", "|", "\\", '"'])
def test_launcher_refuses_a_home_it_would_corrupt(tmp_path: Path, char: str) -> None:
    home = tmp_path / f"a{char}b"
    done = subprocess.run(  # noqa: S603 - our own launcher, fixed arguments
        [str(LAUNCHER), "status"],
        env={"NIVESH_HOME": str(home), "HOME": str(tmp_path), "PATH": os.environ["PATH"]},
        capture_output=True,
        text=True,
    )
    assert done.returncode != 0 and "NIVESH_HOME" in done.stderr
    assert not home.exists()
