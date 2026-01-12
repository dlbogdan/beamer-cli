from __future__ import annotations

import re
import subprocess
from typing import List, Dict, Optional


def list_imported(tcp_port: int) -> str:
    cmd = ["sudo", "usbip", "--tcp-port", str(tcp_port), "port"]
    return subprocess.check_output(cmd, text=True, stderr=subprocess.DEVNULL)


def attach(busid: str, tcp_port: int) -> None:
    cmd = ["sudo", "usbip", "--tcp-port", str(tcp_port), "attach", "--busid", busid, "--remote", "127.0.0.1"]
    subprocess.check_call(cmd)


def detach(port: int, tcp_port: int) -> None:
    cmd = ["sudo", "usbip", "--tcp-port", str(tcp_port), "detach", "--port", str(port)]
    subprocess.check_call(cmd)


def find_busid_by_vid_pid(devices: List[Dict], vid: str, pid: str) -> Optional[str]:
    vid = vid.lower()
    pid = pid.lower()
    for d in devices:
        if d.get("vid", "").lower() == vid and d.get("pid", "").lower() == pid:
            return d.get("busid")
    return None


def parse_imported(output: str) -> List[str]:
    """
    Parse usbip port output to extract busids attached locally.
    Looks for patterns like '-> usbip://127.0.0.1:26642/1-1.4'.
    """
    busids = []
    for line in output.splitlines():
        m = re.search(r"usbip://[^/]+/([0-9A-Za-z\-\.:]+)", line)
        if m:
            busids.append(m.group(1))
    return busids

