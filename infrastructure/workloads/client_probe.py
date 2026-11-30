#!/usr/bin/env python3
import socket
import sys
import time
import json
import argparse
import uuid

def main():
    parser = argparse.ArgumentParser(description="TemporalGuard High-Resolution In-Pod Client Probe")
    parser.add_argument("--dest-ip", type=str, required=True, help="Destination IP")
    parser.add_argument("--dest-port", type=int, default=5432, help="Destination port")
    parser.add_argument("--interval-ms", type=float, default=20.0, help="Probe interval in ms")
    parser.add_argument("--source-name", type=str, default="probe", help="Source workload identifier")
    parser.add_argument("--trial-id", type=str, default="trial-001", help="Trial identifier")
    parser.add_argument("--log", type=str, default="/var/log/tg_probes.jsonl", help="Probe log file")
    args = parser.parse_args()

    probe_seq = 0
    with open(args.log, "a", buffering=1, encoding="utf-8") as f:
        while True:
            probe_seq += 1
            payload_id = f"TG-{args.trial_id}-{args.source_name}-{probe_seq}-{uuid.uuid4().hex[:8]}"
            t_start = time.time_ns()
            status = "UNKNOWN"
            ack_received = False
            error_cat = None

            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(0.05)  # 50ms timeout for fresh connection
            try:
                s.connect((args.dest_ip, args.dest_port))
                s.sendall(payload_id.encode("utf-8"))
                resp = s.recv(64)
                if b"ACK-TG" in resp:
                    ack_received = True
                    status = "APPLICATION_ACKNOWLEDGED"
                else:
                    status = "CONNECTION_ESTABLISHED"
            except socket.timeout:
                status = "CONNECTION_TIMEOUT"
                error_cat = "TIMEOUT"
            except ConnectionRefusedError:
                status = "CONNECTION_REFUSED"
                error_cat = "REFUSED"
            except Exception as e:
                status = "NETWORK_FAILURE"
                error_cat = str(type(e).__name__)
            finally:
                s.close()
                t_end = time.time_ns()

            record = {
                "trial_id": args.trial_id,
                "probe_id": probe_seq,
                "payload_id": payload_id,
                "source": args.source_name,
                "dest_ip": args.dest_ip,
                "dest_port": args.dest_port,
                "start_time_ns": t_start,
                "end_time_ns": t_end,
                "status": status,
                "ack_received": ack_received,
                "error_category": error_cat,
            }
            f.write(json.dumps(record) + "\n")
            time.sleep(max(0.001, args.interval_ms / 1000.0))

if __name__ == "__main__":
    main()
