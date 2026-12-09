"""Thin adapters around the outside world (processes, HTTP, filesystem).

Checks only talk to the ``System`` protocol, so tests swap in a fake and never
touch Docker, the network or the disk.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class CommandResult:
    returncode: int
    stdout: str
    stderr: str = ""

    @property
    def ok(self) -> bool:
        return self.returncode == 0


@dataclass(frozen=True)
class HttpResponse:
    status: int
    body: str


@dataclass(frozen=True)
class DiskUsage:
    total: int
    free: int


class System(Protocol):
    def run(self, args: list[str], timeout: float) -> CommandResult: ...

    def http_get(self, url: str, timeout: float) -> HttpResponse | None:
        """Return the response, or None if the server could not be reached at all."""
        ...

    def http_post(self, url: str, body: str, headers: dict[str, str], timeout: float) -> bool:
        """Return True if the server accepted the request (2xx)."""
        ...

    def is_mount(self, path: str) -> bool: ...

    def disk_usage(self, path: str) -> DiskUsage: ...


class RealSystem:
    def run(self, args: list[str], timeout: float) -> CommandResult:
        try:
            proc = subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False)
        except FileNotFoundError:
            return CommandResult(127, "", f"{args[0]}: command not found")
        except subprocess.TimeoutExpired:
            return CommandResult(124, "", f"timed out after {timeout:.0f}s")
        return CommandResult(proc.returncode, proc.stdout, proc.stderr)

    def http_get(self, url: str, timeout: float) -> HttpResponse | None:
        request = urllib.request.Request(url, headers={"User-Agent": "homelab-doctor"})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as resp:
                return HttpResponse(resp.status, resp.read(4096).decode("utf-8", "replace"))
        except urllib.error.HTTPError as err:
            return HttpResponse(err.code, "")
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError):
            return None

    def http_post(self, url: str, body: str, headers: dict[str, str], timeout: float) -> bool:
        request = urllib.request.Request(url, data=body.encode(), headers=headers, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=timeout) as resp:
                return 200 <= resp.status < 300
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError):
            return False

    def is_mount(self, path: str) -> bool:
        return os.path.ismount(path)

    def disk_usage(self, path: str) -> DiskUsage:
        usage = shutil.disk_usage(path)
        return DiskUsage(total=usage.total, free=usage.free)
