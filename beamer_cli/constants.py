from __future__ import annotations

import os
from pathlib import Path


def config_root() -> Path:
    """Return base config directory."""
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "beamer"


BEAMERS_ROOT = config_root() / "beamers"
MAIN_STATE = config_root()
PRIVATE_KEY_PATH = config_root() / "id_ed25519"
PUBLIC_KEY_PATH = config_root() / "id_ed25519.pub"

REMOTE_API_PORT = 6000
REMOTE_USBIP_PORT = 3240
REMOTE_SSH_PORT = 8007

LOCAL_API_BASE = 16000
LOCAL_USBIP_BASE = 13240

DEFAULT_SSH_OPTS = [
    "-o",
    "ExitOnForwardFailure=yes",
    "-o",
    "ServerAliveInterval=1",
    "-o",
    "ServerAliveCountMax=1",
    "-o",
    "StrictHostKeyChecking=no",
    "-o",
    "UserKnownHostsFile=/dev/null",
]

STATE_FILENAME = "state.json"
DESIRED_FILENAME = "desired.json"

DISCOVERY_SERVICE = "_beamerzf._tcp.local."

