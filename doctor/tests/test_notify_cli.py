from __future__ import annotations

import json

import pytest

from homelab_doctor.cli import main
from homelab_doctor.config import load_config
from homelab_doctor.models import CheckResult, Status
from homelab_doctor.notify import diff, format_message, load_state
from homelab_doctor.system import CommandResult


def r(name: str, status: Status) -> CheckResult:
    return CheckResult(name, status, "detail")


# --- change detection -------------------------------------------------------


def test_first_run_reports_only_problems():
    changes = diff({}, [r("a", Status.OK), r("b", Status.FAIL)])
    assert [c.name for c in changes.problems] == ["b"]
    assert changes.recovered == []


def test_unchanged_failure_is_not_repeated():
    assert not diff({"b": "FAIL"}, [r("b", Status.FAIL)])


def test_escalation_and_recovery():
    changes = diff({"a": "WARN", "b": "FAIL"}, [r("a", Status.FAIL), r("b", Status.OK)])
    assert [c.name for c in changes.problems] == ["a"]
    assert changes.recovered == ["b"]


def test_message_priority():
    assert format_message(diff({}, [r("a", Status.FAIL)]))[2] == "high"
    assert format_message(diff({}, [r("a", Status.WARN)]))[2] == "default"
    assert format_message(diff({"a": "FAIL"}, [r("a", Status.OK)]))[0] == "Home server: recovered"


# --- config ------------------------------------------------------------------


def test_config_overrides_and_rejects_typos(tmp_path):
    good = tmp_path / "good.toml"
    good.write_text('media_path = "/srv/media"\ngpu_container = ""\ntailscale = false\n')
    cfg = load_config(good)
    assert (cfg.media_path, cfg.gpu_container, cfg.tailscale) == ("/srv/media", None, False)

    bad = tmp_path / "bad.toml"
    bad.write_text('media_pth = "/srv/media"\n')
    with pytest.raises(ValueError, match="media_pth"):
        load_config(bad)


# --- CLI end to end (with the fake system) ---------------------------------------


@pytest.fixture
def config_file(tmp_path, cfg):
    path = tmp_path / "config.toml"
    path.write_text(f'state_file = "{cfg.state_file}"\nnotify_url = "{cfg.notify_url}"\n')
    return path


def test_cli_exit_codes(config_file, healthy, capsys):
    assert main(["-c", str(config_file)], host=healthy) == 0

    healthy.mounted = False
    assert main(["-c", str(config_file)], host=healthy) == 2
    assert "not mounted" in capsys.readouterr().out


def test_cli_json_output(config_file, healthy, capsys):
    main(["-c", str(config_file), "--json", "--only", "media"], host=healthy)
    data = json.loads(capsys.readouterr().out)
    assert data["status"] == "OK"
    assert data["checks"][0]["name"] == "media"


def test_cli_notifies_once_per_change(config_file, healthy, cfg):
    healthy.commands[("docker", "exec", "jellyfin", "nvidia-smi")] = CommandResult(1, "")
    main(["-c", str(config_file), "--notify"], host=healthy)
    main(["-c", str(config_file), "--notify"], host=healthy)  # same failure: no second alert
    assert len(healthy.posts) == 1
    assert healthy.posts[0][2]["Priority"] == "high"
    assert load_state(cfg.state_path)["gpu"] == "FAIL"


def test_partial_run_keeps_other_state(config_file, healthy, cfg):
    cfg.state_path.write_text(json.dumps({"gpu": "FAIL"}))
    main(["-c", str(config_file), "--notify", "--only", "media"], host=healthy)
    assert load_state(cfg.state_path) == {"gpu": "FAIL", "media": "OK"}


def test_cli_bad_config_is_unknown(tmp_path):
    bad = tmp_path / "bad.toml"
    bad.write_text("nope = 1\n")
    assert main(["-c", str(bad)]) == 3
