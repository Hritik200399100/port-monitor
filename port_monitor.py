#!/usr/bin/env python3
"""Lightweight TCP port state monitor for systems you own or are authorized to monitor."""
from __future__ import annotations
import argparse, csv, json, socket, sys, time
from datetime import datetime, timezone
from pathlib import Path

def utc_now():
    return datetime.now(timezone.utc).isoformat()

def parse_ports(value: str) -> list[int]:
    ports=set()
    for part in value.split(","):
        part=part.strip()
        if not part: continue
        if "-" in part:
            pieces=part.split("-",1)
            if not all(p.isdigit() for p in pieces):
                raise argparse.ArgumentTypeError("Ports must be numbers or ranges.")
            start,end=map(int,pieces)
            if start>end: raise argparse.ArgumentTypeError("Port range start must be <= end.")
            ports.update(range(start,end+1))
        else:
            if not part.isdigit(): raise argparse.ArgumentTypeError("Ports must be numeric.")
            ports.add(int(part))
    if not ports or any(p<1 or p>65535 for p in ports):
        raise argparse.ArgumentTypeError("Provide ports in the range 1-65535.")
    if len(ports)>128: raise argparse.ArgumentTypeError("A maximum of 128 ports is allowed per run.")
    return sorted(ports)

def check_port(host: str, port: int, timeout: float=1.0) -> str:
    try:
        with socket.create_connection((host,port),timeout=timeout): return "open"
    except socket.timeout: return "filtered"
    except OSError: return "closed"

class PortMonitor:
    def __init__(self,host,ports,timeout=1.0,output=Path("logs")):
        self.host,self.ports,self.timeout=host,ports,timeout
        self.output=Path(output); self.output.mkdir(parents=True,exist_ok=True)
        self.state={}

    def scan_once(self):
        events=[]
        for port in self.ports:
            status=check_port(self.host,port,self.timeout)
            previous=self.state.get(port)
            event="initial" if previous is None else ("state_change" if previous!=status else "no_change")
            row={"timestamp_utc":utc_now(),"host":self.host,"port":port,
                 "status":status,"previous_status":previous,"event":event}
            self.state[port]=status; events.append(row)
            if event!="no_change":
                print(f"[{row['timestamp_utc']}] {self.host}:{port} {previous or 'unknown'} -> {status}")
        self._write_logs(events)
        return events

    def _write_logs(self,rows):
        with (self.output/"events.jsonl").open("a",encoding="utf-8") as f:
            for row in rows: f.write(json.dumps(row)+"\n")
        path=self.output/"events.csv"; exists=path.exists()
        with path.open("a",newline="",encoding="utf-8") as f:
            writer=csv.DictWriter(f,fieldnames=["timestamp_utc","host","port","status","previous_status","event"])
            if not exists: writer.writeheader()
            writer.writerows(rows)

def build_parser():
    p=argparse.ArgumentParser(description="Monitor TCP port availability on an authorized host.")
    p.add_argument("--host",required=True,help="Hostname or IP address you are authorized to monitor.")
    p.add_argument("--ports",required=True,type=parse_ports,help="Ports/ranges, e.g. 22,80,443 or 8000-8010 (max 128).")
    p.add_argument("--interval",type=float,default=5.0,help="Seconds between checks (1-3600; default 5).")
    p.add_argument("--duration",type=float,default=60.0,help="Total monitoring time (1-86400; default 60).")
    p.add_argument("--timeout",type=float,default=1.0,help="Connection timeout (0.1-5; default 1).")
    p.add_argument("--output",type=Path,default=Path("logs"),help="Directory for CSV and JSONL logs.")
    p.add_argument("--once",action="store_true",help="Run one check cycle and exit.")
    return p

def main(argv=None):
    args=build_parser().parse_args(argv)
    if not 1<=args.interval<=3600: print("interval must be between 1 and 3600 seconds",file=sys.stderr); return 2
    if not 1<=args.duration<=86400: print("duration must be between 1 and 86400 seconds",file=sys.stderr); return 2
    if not 0.1<=args.timeout<=5: print("timeout must be between 0.1 and 5 seconds",file=sys.stderr); return 2
    monitor=PortMonitor(args.host,args.ports,args.timeout,args.output)
    print(f"Monitoring {args.host} ports {', '.join(map(str,args.ports))}")
    try:
        if args.once:
            monitor.scan_once(); return 0
        end=time.monotonic()+args.duration
        while time.monotonic()<end:
            start=time.monotonic(); monitor.scan_once()
            remaining=end-time.monotonic()
            if remaining<=0: break
            time.sleep(min(max(0,args.interval-(time.monotonic()-start)),remaining))
    except KeyboardInterrupt: print("\nMonitoring stopped by user.")
    print(f"Logs saved to: {monitor.output.resolve()}")
    return 0

if __name__=="__main__": raise SystemExit(main())
