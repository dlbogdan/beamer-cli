from __future__ import annotations

import subprocess
import threading
import time
from typing import List, Optional

from .constants import DISCOVERY_SERVICE


def discover(timeout: int = 5) -> List[dict]:
    """Discover Beamers via zeroconf; if no results or error, fall back to avahi-browse."""
    try:
        zc_results = _discover_zeroconf(timeout)
        if zc_results:
            return zc_results
    except Exception:
        pass
    return _discover_avahi(timeout)


def _discover_zeroconf(timeout: int) -> List[dict]:
    from zeroconf import ServiceBrowser, ServiceInfo, ServiceListener, Zeroconf

    results: List[dict] = []
    done = threading.Event()

    class Listener(ServiceListener):
        def add_service(self, zc: Zeroconf, typ: str, name: str) -> None:
            info: Optional[ServiceInfo] = zc.get_service_info(typ, name, timeout=timeout * 1000)
            if info:
                host = info.server.rstrip(".")
                ipv4s = [addr for addr in info.parsed_addresses() if ":" not in addr]
                results.append(
                    {
                        "name": name,
                        "hostname": host,
                        "addresses": ipv4s,
                        "port": info.port,
                    }
                )
                done.set()

        def remove_service(self, zc, typ, name):
            return

        def update_service(self, zc, typ, name):
            return

    zc = Zeroconf()
    try:
        ServiceBrowser(zc, DISCOVERY_SERVICE, Listener())
        done.wait(timeout)
        # Give a brief additional window for multiple entries
        time.sleep(0.2)
    finally:
        zc.close()
    return results


def _discover_avahi(timeout: int) -> List[dict]:
    cmd = ["avahi-browse", "-rtk", "_beamerzf._tcp"]
    try:
        out = subprocess.check_output(cmd, text=True, timeout=timeout)
    except Exception:
        return []
    results = []
    for line in out.splitlines():
        parts = line.split(";")
        if len(parts) < 7:
            continue
        # Format: =;eth0;IPv4;Beamer-XXXX;_beamerzf._tcp;local;hostname.local;5000;...
        if parts[0] not in ("+", "="):
            continue
        hostname = parts[6].strip()
        try:
            port = int(parts[7])
        except Exception:
            port = 0
        results.append(
            {
                "name": parts[3].strip(),
                "hostname": hostname,
                "addresses": [],
                "port": port,
            }
        )
    return results

