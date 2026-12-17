# Port Monitor

[![Port Monitor CI](https://github.com/Hritik200399100/port-monitor/actions/workflows/tests.yml/badge.svg)](https://github.com/Hritik200399100/port-monitor/actions/workflows/tests.yml)

A lightweight Python TCP port availability monitor for systems you own or are explicitly authorized to monitor.

## Features
- Periodically checks a selected set of TCP ports.
- Detects transitions between `open`, `closed`, and `filtered` (timeout).
- Prints alerts when a port's state changes.
- Appends timestamped events to JSONL and CSV logs.
- Supports individual ports and ranges.
- Python standard library only; no third-party dependencies.
- Bounded settings: max 128 ports, 1–3600 second interval, 1–86400 second duration, 0.1–5 second timeout.

## Requirements
Python 3.10+ on Linux, macOS, or Windows.

## Run
One check cycle against your own machine:
```bash
python3 port_monitor.py --host 127.0.0.1 --ports 22,80,443,8080 --once
```

Monitor for two minutes:
```bash
python3 port_monitor.py --host 127.0.0.1 --ports 22,80,443,8080 --interval 5 --duration 120
```

Local test service (first terminal):
```bash
python3 -m http.server 8080 --bind 127.0.0.1
```
Then monitor it (second terminal):
```bash
python3 port_monitor.py --host 127.0.0.1 --ports 8080,8081 --interval 2 --duration 20
```

Logs are written to `logs/events.jsonl` and `logs/events.csv`. Stop with Ctrl+C.

## Tests
```bash
python3 -m unittest discover -s tests -v
```
Tests mock network outcomes and do not scan external systems.

## Event meanings
| Event | Meaning |
|---|---|
| `initial` | First observed state for a port |
| `state_change` | Port changed from its previous observed state |
| `no_change` | State remained the same; retained in logs |

| Status | Meaning |
|---|---|
| `open` | TCP connection succeeded |
| `closed` | Connection was refused or otherwise failed immediately |
| `filtered` | Connection attempt timed out |

## Limitations
- TCP connect monitoring only; it does not inspect payloads or identify vulnerabilities.
- `closed` groups socket errors; it does not distinguish every network failure.
- `filtered` indicates a timeout, not definitive proof of a firewall.
- Alerts are terminal-based; no external notification credentials required.
- Educational availability monitor, not enterprise monitoring or intrusion detection.

## Responsible use
Only monitor hosts and ports you own or have explicit permission to monitor. Keep monitoring rates reasonable.

## License
MIT.
