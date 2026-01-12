from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from . import api, mdns
from .daemon import reconcile
from .state import (
    assign_ports,
    beamer_dir,
    ensure_base_dirs,
    ensure_beamer_dir,
    ensure_keypair,
    load_desired,
    load_state,
    save_desired,
    save_state,
)
from .usbip import list_imported
from .ws_client import stream_events


def _print(obj) -> None:
    sys.stdout.write(json.dumps(obj, indent=2) + "\n")


def cmd_discover(args) -> None:
    _print(mdns.discover(timeout=args.timeout))


def cmd_pair(args) -> None:
    ensure_base_dirs()
    ensure_keypair()
    host = args.hostname
    ensure_beamer_dir(host)
    desired = load_desired(host) or {"tunnel": True, "attach": [], "pair": False}
    desired["pair"] = True
    save_desired(host, desired)
    _print({"status": "desired", "action": "pair", "hostname": host})


def cmd_tunnel(args) -> None:
    # Tunnel establishment is handled by daemon; ensure ports recorded so daemon uses them.
    host = args.hostname
    ensure_beamer_dir(host)
    local_api, local_usbip = assign_ports(host)
    state = load_state(host)
    state["ports"] = {
        "api_port": local_api,
        "usbip_port": local_usbip
    }
    save_state(host, state)
    _print({"status": "recorded", "hostname": host, "ports": state["ports"]})


def cmd_info(args) -> None:
    host = args.hostname
    state = load_state(host)
    if args.live and "ports" in state:
        try:
            info = api.get_info(state["ports"]["api_port"])
            _print(info)
            return
        except Exception as exc:
            _print({"error": str(exc)})
            return
    _print(state)


def cmd_devices(args) -> None:
    host = args.hostname
    state = load_state(host)
    if args.live and "ports" in state:
        try:
            devices = api.list_devices(state["ports"]["local_6000"])
            _print(devices)
            return
        except Exception as exc:
            _print({"error": str(exc)})
            return
    _print(state.get("devices", []))


def cmd_ws(args) -> None:
    host = args.hostname
    state = load_state(host)
    port = state.get("ports", {}).get("local_6000")
    if not port:
        _print({"error": "no local api port recorded; run daemon/tunnel first"})
        return

    async def run():
        async for event in stream_events(port):
            print(json.dumps(event))

    asyncio.run(run())


def cmd_usbip_attach(args) -> None:
    host = args.hostname
    ensure_beamer_dir(host)
    desired = load_desired(host)
    if not desired:
        desired = {"tunnel": True, "attach": []}
    attach_list = desired.setdefault("attach", [])
    entry = {"vid": args.vid, "pid": args.pid}
    if entry not in attach_list:
        attach_list.append(entry)
    save_desired(host, desired)
    _print({"status": "desired", "hostname": host, "vid": args.vid, "pid": args.pid, "attach_count": len(attach_list)})


def cmd_usbip_list(args) -> None:
    host = args.hostname
    state = load_state(host)
    port = state.get("ports", {}).get("usbip_port")
    if not port:
        _print({"error": "no local usbip port recorded"})
        return
    try:
        out = list_imported(port)
        print(out)
    except Exception as exc:
        _print({"error": str(exc)})


def cmd_daemon(args) -> None:
    reconcile(interval=args.interval, once=args.once)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Beamer CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("discover", help="Discover beamers via mDNS")
    d.add_argument("--timeout", type=int, default=5)
    d.set_defaults(func=cmd_discover)

    pair = sub.add_parser("pair", help="Queue pairing for a beamer")
    pair.add_argument("hostname", help="Hostname (e.g., Beamer-123.local)")
    pair.set_defaults(func=cmd_pair)

    tun = sub.add_parser("tunnel", help="Record desired tunnel ports (daemon establishes)")
    tun.add_argument("hostname")
    tun.set_defaults(func=cmd_tunnel)

    info = sub.add_parser("info", help="Show cached or live info")
    info.add_argument("hostname")
    info.add_argument("--live", action="store_true")
    info.set_defaults(func=cmd_info)

    dev = sub.add_parser("devices", help="Show cached or live devices")
    dev.add_argument("hostname")
    dev.add_argument("--live", action="store_true")
    dev.set_defaults(func=cmd_devices)

    ws = sub.add_parser("ws", help="Stream websocket events")
    ws.add_argument("hostname")
    ws.set_defaults(func=cmd_ws)

    ua = sub.add_parser("usbip-attach", help="Queue usbip attach by vid/pid")
    ua.add_argument("hostname")
    ua.add_argument("--vid", required=True)
    ua.add_argument("--pid", required=True)
    ua.set_defaults(func=cmd_usbip_attach)

    desired_show = sub.add_parser("desired", help="Show desired state for a beamer")
    desired_show.add_argument("hostname")
    desired_show.set_defaults(
        func=lambda a: _print(load_desired(a.hostname) or {"tunnel": True, "attach": []})
    )

    ul = sub.add_parser("usbip-list", help="List usbip ports via forwarded tcp")
    ul.add_argument("hostname")
    ul.set_defaults(func=cmd_usbip_list)

    dm = sub.add_parser("daemon", help="Run reconciliation loop")
    dm.add_argument("--interval", type=int, default=5)
    dm.add_argument("--once", action="store_true")
    dm.set_defaults(func=cmd_daemon)

    return p


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()

