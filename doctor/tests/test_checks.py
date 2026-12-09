from __future__ import annotations

import json

from conftest import HOME_IP, VPN_IP, FakeSystem, container

from homelab_doctor.checks import (
    check_containers,
    check_endpoints,
    check_gpu,
    check_media,
    check_port_forward,
    check_tailscale,
    check_vpn,
    run_checks,
)
from homelab_doctor.models import Status, overall
from homelab_doctor.system import CommandResult, DiskUsage, HttpResponse


def statuses(results):
    return {r.name: r.status for r in results}


def test_healthy_server_is_all_ok(cfg, healthy):
    results = run_checks(cfg, healthy)
    assert overall(results) == Status.OK
    assert all(r.status == Status.OK for r in results), [r for r in results if r.status != Status.OK]


def test_results_keep_registry_order_despite_concurrency(cfg, healthy):
    names = [r.name.split(":")[0] for r in run_checks(cfg, healthy, only=["media", "vpn", "gpu"])]
    assert names == ["media", "vpn", "gpu"]


# --- containers -----------------------------------------------------------


def test_missing_and_stopped_containers_fail(cfg, healthy):
    healthy.containers = [c for c in healthy.containers if c["Name"] != "/bazarr"]
    healthy.containers[0] = container("jellyfin", running=False)
    s = statuses(check_containers(cfg, healthy))
    assert s["container:bazarr"] == Status.FAIL
    assert s["container:jellyfin"] == Status.FAIL
    assert s["container:sonarr"] == Status.OK


def test_container_health_states(cfg):
    cfg.containers = ["a", "b", "c"]
    host = FakeSystem(
        containers=[
            container("a", health="unhealthy"),
            container("b", health="starting"),
            container("c", restarting=True),
        ]
    )
    assert statuses(check_containers(cfg, host)) == {
        "container:a": Status.FAIL,
        "container:b": Status.WARN,
        "container:c": Status.FAIL,
    }


def test_docker_missing(cfg):
    host = FakeSystem()
    host.run = lambda args, timeout: CommandResult(127, "", "docker: command not found")  # type: ignore[method-assign]
    assert statuses(check_containers(cfg, host)) == {"docker": Status.FAIL}


# --- VPN ------------------------------------------------------------------


def test_vpn_ok_never_prints_home_ip(cfg, healthy):
    [result] = check_vpn(cfg, healthy)
    assert result.status == Status.OK
    assert VPN_IP in result.detail
    assert HOME_IP not in result.detail


def test_vpn_leak_is_detected(cfg, healthy):
    healthy.commands[("docker", "exec", "gluetun", "wget")] = CommandResult(0, HOME_IP)
    [result] = check_vpn(cfg, healthy)
    assert result.status == Status.FAIL
    assert "LEAK" in result.detail


def test_vpn_tunnel_down_is_fail_but_not_leak(cfg, healthy):
    healthy.commands[("docker", "exec", "gluetun", "wget")] = CommandResult(1, "", "bad address")
    [result] = check_vpn(cfg, healthy)
    assert result.status == Status.FAIL
    assert "no leak" in result.detail


def test_vpn_home_ip_unknown_is_warning(cfg, healthy):
    healthy.http[cfg.ip_echo_url] = None
    assert check_vpn(cfg, healthy)[0].status == Status.WARN


# --- port forwarding, GPU, media --------------------------------------------


def test_port_forward(cfg, healthy):
    assert check_port_forward(cfg, healthy)[0].detail == "port 51820"
    healthy.commands[("docker", "exec", "gluetun", "cat")] = CommandResult(0, "")  # gluetun empties the file
    assert check_port_forward(cfg, healthy)[0].status == Status.WARN


def test_gpu_missing_after_kernel_update(cfg, healthy):
    healthy.commands[("docker", "exec", "jellyfin", "nvidia-smi")] = CommandResult(1, "", "NVIDIA-SMI has failed")
    [result] = check_gpu(cfg, healthy)
    assert result.status == Status.FAIL
    assert "ubuntu-drivers" in result.detail


def test_gpu_check_can_be_disabled(cfg, healthy):
    cfg.gpu_container = None
    assert check_gpu(cfg, healthy)[0].status == Status.SKIP


def test_media_not_mounted(cfg, healthy):
    healthy.mounted = False
    assert check_media(cfg, healthy)[0].status == Status.FAIL


def test_media_low_space(cfg, healthy):
    healthy.disk = DiskUsage(total=1000, free=50)
    [result] = check_media(cfg, healthy)
    assert result.status == Status.WARN
    assert "5%" in result.detail


# --- endpoints and tailscale ------------------------------------------------


def test_endpoint_states(cfg, healthy):
    healthy.http[cfg.endpoints["sonarr"]] = None
    healthy.http[cfg.endpoints["radarr"]] = HttpResponse(503, "")
    healthy.http[cfg.endpoints["bazarr"]] = HttpResponse(401, "")  # auth wall still means "up"
    s = statuses(check_endpoints(cfg, healthy))
    assert s["http:sonarr"] == Status.FAIL
    assert s["http:radarr"] == Status.FAIL
    assert s["http:bazarr"] == Status.OK


def test_tailscale_states(cfg, healthy):
    assert "predator.tail1234.ts.net" in check_tailscale(cfg, healthy)[0].detail

    healthy.commands[("tailscale", "status", "--json")] = CommandResult(1, json.dumps({"BackendState": "NeedsLogin"}))
    assert check_tailscale(cfg, healthy)[0].status == Status.FAIL

    del healthy.commands[("tailscale", "status", "--json")]
    assert check_tailscale(cfg, healthy)[0].status == Status.WARN  # not installed


def test_crashing_check_does_not_hide_others(cfg, healthy, monkeypatch):
    from homelab_doctor import checks

    def boom(cfg, host):
        raise RuntimeError("bug")

    monkeypatch.setitem(checks.CHECKS, "gpu", boom)
    s = statuses(run_checks(cfg, healthy, only=["gpu", "media"]))
    assert s == {"gpu": Status.FAIL, "media": Status.OK}
