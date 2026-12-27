#!/usr/bin/env python3
"""Fail when the SSH connection of this run would not match any allowed source."""

import ipaddress
import json
import os
import subprocess
import sys


def interface_of(address):
    output = subprocess.run(["ip", "-json", "address"], check=True, capture_output=True, text=True).stdout
    for link in json.loads(output):
        for entry in link.get("addr_info", []):
            if ipaddress.ip_address(entry["local"]) == address:
                return link["ifname"]
    return ""


def parse(address):
    parsed = ipaddress.ip_address(address.split("%")[0])
    return getattr(parsed, "ipv4_mapped", None) or parsed


def matches(source, client, interface):
    if "from_ip" in source and client not in ipaddress.ip_network(source["from_ip"]):
        return False
    return source.get("interface", interface) == interface


def main():
    sources = json.loads(sys.argv[1])
    for source in sources:
        if "from_ip" in source:
            ipaddress.ip_network(source["from_ip"])
    connection = os.environ.get("SSH_CONNECTION", "").split()
    if not connection:
        print("OK: this run does not use SSH")
        return 0
    client = parse(connection[0])
    interface = interface_of(parse(connection[2]))
    if any(matches(source, client, interface) for source in sources):
        print(f"OK: {client} on {interface} is an allowed SSH source")
        return 0
    print(f"ERROR: this run connects from {client} on {interface or 'an unknown interface'}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
