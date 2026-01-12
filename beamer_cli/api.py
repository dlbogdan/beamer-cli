from __future__ import annotations

import requests
from typing import Any, Dict

DEFAULT_TIMEOUT = 5


def get_ready_to_pair(hostname: str) -> Dict[str, Any]:
    url = f"http://{hostname}:5000/zeroforce/readytopair"
    resp = requests.get(url, timeout=DEFAULT_TIMEOUT)
    resp.raise_for_status()
    return resp.json()


def set_key(hostname: str, public_key: str) -> Dict[str, Any]:
    url = f"http://{hostname}:5000/zeroforce/setkey"
    resp = requests.post(url, json={"key": public_key}, timeout=DEFAULT_TIMEOUT)
    resp.raise_for_status()
    return resp.json()


def get_info(local_api_port: int) -> Dict[str, Any]:
    url = f"http://127.0.0.1:{local_api_port}/api/info"
    resp = requests.get(url, timeout=DEFAULT_TIMEOUT)
    resp.raise_for_status()
    return resp.json()


def get_uptime(local_api_port: int) -> Dict[str, Any]:
    url = f"http://127.0.0.1:{local_api_port}/api/uptime"
    resp = requests.get(url, timeout=DEFAULT_TIMEOUT)
    resp.raise_for_status()
    return resp.json()


def list_devices(local_api_port: int) -> Dict[str, Any]:
    url = f"http://127.0.0.1:{local_api_port}/api/list-devices"
    resp = requests.get(url, timeout=DEFAULT_TIMEOUT)
    resp.raise_for_status()
    return resp.json()

