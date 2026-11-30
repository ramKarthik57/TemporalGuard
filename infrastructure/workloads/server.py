#!/usr/bin/env python3
import socket
import sys
import time
import json
import argparse

def main():
    parser = argparse.ArgumentParser(description="TemporalGuard Synthetic Test TCP Server")
    parser.add_argument("--port", type=int, default=5432, help="Port to listen on")
    parser.add_argument("--log", type=str, default="/var/log/tg_receipts.jsonl", help="Receipts log path")
    args = parser.parse_args()

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("0.0.0.0", args.port))
    sock.listen(128)
    print(f"TemporalGuard Test Server listening on 0.0.0.0:{args.port}", flush=True)

    with open(args.log, "a", buffering=1, encoding="utf-8") as log_file:
        while True:
            try:
                conn, addr = sock.accept()
                rcv_ts = time.time_ns()
                conn.settimeout(2.0)
                data = conn.recv(1024)
                payload_str = data.decode("utf-8", errors="replace").strip()
                
                receipt = {
                    "server_receipt_ns": rcv_ts,
                    "client_ip": addr[0],
                    "client_port": addr[1],
                    "payload": payload_str,
                }
                log_file.write(json.dumps(receipt) + "\n")
                conn.sendall(b"ACK-TG\n")
                conn.close()
            except Exception as e:
                pass

if __name__ == "__main__":
    main()
