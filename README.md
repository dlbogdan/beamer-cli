# Beamer CLI

Python CLI plus a simple file-backed state manager for Beamer devices.

## Install

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

## State layout

- Base: `~/.config/beamer/`
  - Shared keypair: `id_ed25519` / `id_ed25519.pub` (auto-generated, reused for all Beamers)
  - Per-Beamer dirs: `~/.config/beamer/beamers/<hostname>/`
    - `state.json`: ports, tunnel pid, last seen IP, devices, attachments, errors
    - `intents.json`: desired actions (pair, attach queue)

## Port allocation

- Remote 6000 (API) -> first-free local starting at 16000.
- Remote 3240 (usbip) -> first-free local starting at 13240.
- Ports are tracked per Beamer under its state dir; usbip uses the *local* forwarded port for remote 3240.

## Commands

- `python beamer.py discover` — mDNS discovery (`_beamerzf._tcp`).
- `python beamer.py pair <hostname>` — queue pairing; daemon performs ready/setkey with shared key.
- `python beamer.py tunnel <hostname>` — record desired ports (daemon establishes tunnel).
- `python beamer.py info <hostname> [--live]` — show cached or live info via forwarded API.
- `python beamer.py devices <hostname> [--live]` — show cached or live devices.
- `python beamer.py ws <hostname>` — stream websocket events via forwarded API port.
- `python beamer.py usbip-attach <hostname> --vid <vid> --pid <pid>` — queue attach by vid/pid (first match).
- `python beamer.py usbip-list <hostname>` — run `sudo usbip --tcp-port <local_3240> port`.
- `python beamer.py daemon [--interval 5] [--once]` — run reconciliation loop.

## Daemon reconciliation

Loop steps (per discovered Beamer):
1) Ensure per-Beamer dir and ports assigned/recorded.
2) Generate shared key if missing.
3) If `intents.pair` true, call `/zeroforce/readytopair` then POST `/zeroforce/setkey` with shared pubkey.
4) Ensure SSH tunnel running with recorded ports.
5) Refresh devices via forwarded API; update `state.json`.
6) Process queued usbip attaches by vid/pid (first match to busid), using sudo `usbip --tcp-port <local_3240> attach --busid ...`.
7) Persist updated `state.json` and remaining `intents.json`.

## Notes

- Device selection uses first vid/pid match; refine to serial later.
- Requires system tools: `ssh`, `ssh-keygen`, `usbip`, `sudo`, plus `avahi-browse` or `zeroconf` Python package for discovery.
- Websocket streaming uses `websockets` library.

