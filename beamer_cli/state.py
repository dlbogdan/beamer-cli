from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .constants import (
    BEAMERS_ROOT,
    DESIRED_FILENAME,
    LOCAL_API_BASE,
    LOCAL_USBIP_BASE,
    PRIVATE_KEY_PATH,
    PUBLIC_KEY_PATH,
    STATE_FILENAME,
    config_root,
)


def ensure_base_dirs() -> None:
    config_root().mkdir(parents=True, exist_ok=True)
    BEAMERS_ROOT.mkdir(parents=True, exist_ok=True)


def beamer_dir(hostname: str) -> Path:
    return BEAMERS_ROOT / hostname


def state_path(hostname: str) -> Path:
    return beamer_dir(hostname) / STATE_FILENAME


def desired_path(hostname: str) -> Path:
    return beamer_dir(hostname) / DESIRED_FILENAME


def load_json(path: Path, default):
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default
    except json.JSONDecodeError:
        return default


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def load_state(hostname: str) -> Dict:
    return load_json(state_path(hostname), {})


def save_state(hostname: str, data: Dict) -> None:
    save_json(state_path(hostname), data)


def load_desired(hostname: str) -> Dict:
    return load_json(desired_path(hostname), {})


def save_desired(hostname: str, data: Dict) -> None:
    save_json(desired_path(hostname), data)


def list_beamers() -> List[str]:
    if not BEAMERS_ROOT.exists():
        return []
    return [p.name for p in BEAMERS_ROOT.iterdir() if p.is_dir()]


def _collect_used_ports(exclude_hostname: Optional[str] = None) -> Tuple[set, set]:
    used_api = set()
    used_usbip = set()
    for host in list_beamers():
        if exclude_hostname and host == exclude_hostname:
            continue
        st = load_state(host)
        ports = st.get("ports", {})
        api = ports.get("api_port")
        usbip = ports.get("usbip_port")
        if api:
            used_api.add(api)
        if usbip:
            used_usbip.add(usbip)
    return used_api, used_usbip


def assign_ports(hostname: str) -> Tuple[int, int]:
    used_api, used_usbip = _collect_used_ports(exclude_hostname=hostname)
    current = load_state(hostname).get("ports", {})
    local_api = current.get("api_port")
    local_usbip = current.get("usbip_port")
    if not local_api or local_api in used_api:
        local_api = _first_free(LOCAL_API_BASE, used_api)
    if not local_usbip or local_usbip in used_usbip:
        local_usbip = _first_free(LOCAL_USBIP_BASE, used_usbip)
    return local_api, local_usbip


def _first_free(start: int, used: set) -> int:
    port = start
    while port in used:
        port += 1
    return port


def ensure_keypair(comment: str = "beamer-cli") -> Path:
    ensure_base_dirs()
    if PRIVATE_KEY_PATH.exists() and PUBLIC_KEY_PATH.exists():
        return PRIVATE_KEY_PATH
    PRIVATE_KEY_PATH.unlink(missing_ok=True)
    PUBLIC_KEY_PATH.unlink(missing_ok=True)
    cmd = [
        "ssh-keygen",
        "-t",
        "ed25519",
        "-N",
        "",
        "-C",
        comment,
        "-f",
        str(PRIVATE_KEY_PATH),
    ]
    subprocess.run(cmd, check=True)
    return PRIVATE_KEY_PATH


def ensure_beamer_dir(hostname: str) -> Path:
    ensure_base_dirs()
    path = beamer_dir(hostname)
    path.mkdir(parents=True, exist_ok=True)
    return path

