from __future__ import annotations

import logging
import time
from typing import Dict, List

from . import api, mdns
from .ssh_tunnel import is_running, start_tunnel
from .state import (
    assign_ports,
    ensure_base_dirs,
    ensure_beamer_dir,
    ensure_keypair,
    load_desired,
    load_state,
    save_desired,
    save_state,
)
from .usbip import attach as usbip_attach, find_busid_by_vid_pid, list_imported, parse_imported

log = logging.getLogger("beamer.daemon")


def reconcile(interval: int = 5, once: bool = False) -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    ensure_base_dirs()
    while True:
        _reconcile_once()
        if once:
            return
        time.sleep(interval)


def _reconcile_once() -> None:
    discoveries = mdns.discover()
    key_path = str(ensure_keypair())
    if not discoveries:
        log.info("no beamers discovered")
    for entry in discoveries:
        hostname = entry.get("hostname") or entry.get("name")
        if not hostname:
            continue
        ensure_beamer_dir(hostname)
        desired = load_desired(hostname) or {"tunnel": True, "attach": [], "pair": False}
        desired.setdefault("tunnel", True)
        desired.setdefault("attach", [])
        desired.setdefault("pair", False)
        # Persist only if we had to create defaults
        if not load_desired(hostname):
            save_desired(hostname, desired)
        state = load_state(hostname)
        local_api, local_usbip = assign_ports(hostname)
        state.setdefault("hostname", hostname)
        state["ports"] = {
            "api_port": local_api,
            "usbip_port": local_usbip
        }
        state["last_seen_ip"] = entry.get("addresses", [None])[0]
        # Pairing if requested
        if desired.get("pair") and not state.get("paired"):
            try:
                api.get_ready_to_pair(hostname)
                with open(key_path + ".pub", "r", encoding="utf-8") as f:
                    pubkey = f.read().strip()
                api.set_key(hostname, pubkey)
                state["paired"] = True
                log.info("paired %s", hostname)
            except Exception as exc:
                state["pair_error"] = str(exc)
                log.error("pairing failed %s: %s", hostname, exc)
        # Tunnel desired?
        if desired.get("tunnel", True):
            pid = state.get("tunnel_pid")
            if not is_running(pid):
                try:
                    proc = start_tunnel(hostname, local_api, local_usbip, key_path)
                    state["tunnel_pid"] = proc.pid
                    log.info("started tunnel %s api=%s usbip=%s pid=%s", hostname, local_api, local_usbip, proc.pid)
                except Exception as exc:
                    state["tunnel_error"] = str(exc)
                    log.error(
                        "tunnel failed %s: %s (api_port=%s usbip_port=%s pid=%s)",
                        hostname,
                        exc,
                        local_api,
                        local_usbip,
                        pid,
                    )
        else:
            pass
        # Devices
        try:
            devices_resp = api.list_devices(local_api)
            state["devices"] = devices_resp.get("devices", [])
        except Exception as exc:
            state["devices_error"] = str(exc)
            log.warning("devices fetch failed %s: %s", hostname, exc)
        # Attach desired state reconciliation
        desired_attach: List[Dict] = desired.get("attach", [])
        if not desired_attach:
            state["attachments"] = state.get("attachments", [])
        else:
            current_busids: set = set()
            try:
                imported_raw = list_imported(local_usbip)
                current_busids = set(parse_imported(imported_raw))
                state["attachments"] = [{"busid": b} for b in current_busids]
            except Exception as exc:
                state.setdefault("attach_errors", []).append(str(exc))
                log.error("usbip list failed %s err=%s", hostname, exc)

            for req in desired_attach:
                vid = req.get("vid")
                pid_val = req.get("pid")
                if not vid or not pid_val:
                    continue
                busid = find_busid_by_vid_pid(state.get("devices", []), vid, pid_val)
                if not busid:
                    continue
                if busid in current_busids:
                    continue
                try:
                    usbip_attach(busid, local_usbip)
                    current_busids.add(busid)
                    state.setdefault("attachments", []).append({"busid": busid, "vid": vid, "pid": pid_val})
                    log.info("usbip attached %s busid=%s vid=%s pid=%s", hostname, busid, vid, pid_val)
                except Exception as exc:
                    state.setdefault("attach_errors", []).append(str(exc))
                    log.error("usbip attach failed %s busid=%s vid=%s pid=%s err=%s", hostname, busid, vid, pid_val, exc)
        save_state(hostname, state)

