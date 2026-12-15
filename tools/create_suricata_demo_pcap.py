#!/usr/bin/env python3
"""Create a harmless, local HTTP PCAP that matches SentinelAI's demo Suricata rule."""
import argparse
from scapy.all import Ether, IP, TCP, Raw, wrpcap


def build_packets():
    client = "192.0.2.10"
    server = "198.51.100.20"
    sport = 51515
    dport = 80
    client_seq = 1000
    server_seq = 2000
    base = Ether() / IP(src=client, dst=server)
    return [
        base / TCP(sport=sport, dport=dport, flags="S", seq=client_seq),
        Ether() / IP(src=server, dst=client) / TCP(
            sport=dport, dport=sport, flags="SA", seq=server_seq, ack=client_seq + 1
        ),
        base / TCP(sport=sport, dport=dport, flags="A", seq=client_seq + 1, ack=server_seq + 1),
        base / TCP(sport=sport, dport=dport, flags="PA", seq=client_seq + 1, ack=server_seq + 1)
        / Raw(b"GET /SENTINELAI-DEMO HTTP/1.1\r\nHost: example.test\r\nUser-Agent: sentinelai-lab\r\n\r\n"),
    ]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", help="Output PCAP path")
    args = parser.parse_args()
    wrpcap(args.output, build_packets())
    print(f"Wrote a controlled, benign HTTP demonstration PCAP to {args.output}")


if __name__ == "__main__":
    main()
