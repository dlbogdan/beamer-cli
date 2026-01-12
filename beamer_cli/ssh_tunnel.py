from __future__ import annotations

import os
import signal
import socket
import subprocess
from typing import Optional

from .constants import DEFAULT_SSH_OPTS, REMOTE_API_PORT, REMOTE_SSH_PORT, REMOTE_USBIP_PORT


def _port_in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.2)
        return s.connect_ex(("127.0.0.1", port)) == 0


def start_tunnel(hostname: str, local_api_port: int, local_usbip_port: int, key_path: str) -> subprocess.Popen:
    if _port_in_use(local_api_port):
        raise RuntimeError(f"Local API port {local_api_port} already in use")
    if _port_in_use(local_usbip_port):
        raise RuntimeError(f"Local usbip port {local_usbip_port} already in use")
    target = f"root@{hostname}"
    cmd = [
        "ssh",
        "-i",
        key_path,
        *DEFAULT_SSH_OPTS,
        "-N",
        "-L",
        f"{local_api_port}:localhost:{REMOTE_API_PORT}",
        "-L",
        f"{local_usbip_port}:localhost:{REMOTE_USBIP_PORT}",
        "-p",
        str(REMOTE_SSH_PORT),
        target,
    ]
    return subprocess.Popen(cmd, preexec_fn=os.setsid)


def stop_tunnel(pid: int) -> None:
    try:
        os.killpg(pid, signal.SIGTERM)
    except ProcessLookupError:
        return


def is_running(pid: Optional[int]) -> bool:
    if not pid:
        return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False

