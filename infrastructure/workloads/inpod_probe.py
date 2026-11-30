#!/usr/bin/env python3
import socket
import sys
import time
import json
import argparse
import uuid

def main():
    parser = argparse.ArgumentParser(description="In-pod High Frequency TCP Probe")
    parser.add_argument("--dest-ip", type=str, required=True)
    parser.add_argument("--dest-port", type=int, default=5432)
    parser.add_argument("--interval-ms", type=float, default=20.0)
    parser.add_argument("--duration-sec", type=float, default=10.0)
    parser.add_argument("--source", type=str, required=True)
    parser.add_argument("--trial-id", type=str, default="trial-001")
    parser.add_argument("--out", type=str, default="/tmp/probes.jsonl")
    args = parser.parse_args()

    t_end = time.time() + args.duration_sec
    seq = 0
    records = []

    with open(args.out, "w", buffering=1, encoding="utf-8") as f:
        while time.time() < t_end:
            seq += 1
            payload = f"TG-{args.trial_id}-{args.source}-{seq}-{uuid.uuid4().hex[:6]}"
            t0 = time.time_ns()
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(0.015) # 15ms timeout
            status = "DENIED"
            try:
                s.connect((args.dest_ip, args.dest_port))
                s.sendall(payload.encode("utf-8"))
                resp = s.recv(32)
                if b"ACK-TG" in resp:
                    status = "ALLOWED_ACK"
                else:
                    status = "ALLOWED"
            except Exception:
                status = "DENIED"
            finally:
                s.close()
                t1 = time.time_ns()

            rec = {
                "seq": seq,
                "trial": args.trial_id,
                "src": args.source,
                "t_start_ns": t0,
                "t_end_ns": t1,
                "status": status,
                "payload": payload,
            }
            f.write(json.dumps(rec) + "\n")
            # Interval wait
            time.sleep(max(0.001, args.interval_ms / 1000.0))

if __name__ == "__main__":
    main()
