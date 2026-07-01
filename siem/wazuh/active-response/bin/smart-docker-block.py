#!/usr/bin/env python3
"""Wazuh Active Response for Docker-host blocking via DOCKER-USER.

The script validates the source IP, optionally enriches it with country/ISP/ASN
metadata, then inserts/removes a DROP rule in the Docker-controlled path.
Install on the Docker host Wazuh agent at:
  /var/ossec/active-response/bin/smart-docker-block.py
"""
from __future__ import annotations

import ipaddress
import json
import os
import subprocess
import sys
import urllib.request

LOG_PATH = os.environ.get("SMART_BLOCK_LOG", "/var/ossec/logs/active-responses.log")
IP_API_URL = os.environ.get("SMART_BLOCK_IP_API", "http://ip-api.com/json/{ip}?fields=status,countryCode,isp,org,as,proxy,hosting,query")
BLOCK_UNKNOWN_BR = os.environ.get("SMART_BLOCK_UNKNOWN_BR", "true").lower() == "true"
DRY_RUN = os.environ.get("SMART_BLOCK_DRY_RUN", "false").lower() == "true"

RESIDENTIAL_ISPS = [
    "CLARO", "NET", "VIVO", "TELEFONICA", "TELEFÔNICA", "TIM", "OI", "TELEMAR",
    "ALGAR", "SKY", "BRISANET", "MOB", "DESKTOP", "UNIFIQUE", "SUMICITY",
    "COPEL", "SERCOMTEL", "VERO", "LIGGA", "FIBRA", "GIGA", "PROVEDOR",
]
HOSTING_KEYWORDS = [
    "AMAZON", "AWS", "GOOGLE", "MICROSOFT", "AZURE", "DIGITALOCEAN", "HETZNER",
    "OVH", "M247", "DATACAMP", "HOSTINGER", "LINODE", "VULTR", "ORACLE", "CLOUDFLARE",
    "FASTLY", "AKAMAI", "LEASEWEB", "QUADRANET", "CONTABO", "VPN", "PROXY", "HOSTING", "DATACENTER",
]


def log(message: str) -> None:
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as handle:
            handle.write(f"[smart-docker-block] {message}\n")
    except Exception:
        pass


def extract_ip(event: dict) -> str | None:
    alert = event.get("parameters", {}).get("alert", {})
    data = alert.get("data", {}) or {}
    return data.get("client_addr") or data.get("src_ip") or alert.get("srcip")


def validate_public_ip(value: str) -> str:
    ip = ipaddress.ip_address(value)
    if ip.is_private or ip.is_loopback or ip.is_multicast or ip.is_reserved or ip.is_link_local:
        raise ValueError(f"refusing to block non-public IP: {value}")
    return str(ip)


def ip_details(ip: str) -> dict | None:
    try:
        req = urllib.request.Request(IP_API_URL.format(ip=ip), headers={"User-Agent": "wazuh-smart-docker-block/1.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        log(f"ip enrichment failed for {ip}: {exc}")
        return None


def should_block(ip: str, details: dict | None) -> tuple[bool, str]:
    if not details or details.get("status") != "success":
        return True, "no_ip_reputation_available"
    country = str(details.get("countryCode") or "").upper()
    isp_blob = f"{details.get('isp','')} {details.get('org','')} {details.get('as','')}".upper()
    if country != "BR":
        return True, f"non_br_country:{country or 'unknown'}"
    if details.get("proxy") or details.get("hosting"):
        return True, "proxy_or_hosting_flag"
    if any(keyword in isp_blob for keyword in HOSTING_KEYWORDS):
        return True, "hosting_keyword"
    if any(keyword in isp_blob for keyword in RESIDENTIAL_ISPS):
        return False, "br_residential_isp"
    return (True, "unknown_br_isp") if BLOCK_UNKNOWN_BR else (False, "unknown_br_isp_alert_only")


def iptables(action: str, ip: str) -> None:
    if DRY_RUN:
        log(f"DRY_RUN {action} {ip}")
        return
    if action == "add":
        check = subprocess.run(["iptables", "-C", "DOCKER-USER", "-s", ip, "-j", "DROP"], capture_output=True)
        if check.returncode != 0:
            subprocess.run(["iptables", "-I", "DOCKER-USER", "-s", ip, "-j", "DROP"], check=True)
    elif action == "delete":
        while subprocess.run(["iptables", "-C", "DOCKER-USER", "-s", ip, "-j", "DROP"], capture_output=True).returncode == 0:
            subprocess.run(["iptables", "-D", "DOCKER-USER", "-s", ip, "-j", "DROP"], check=False)


def main() -> int:
    try:
        event = json.loads(sys.stdin.read() or "{}")
        command = event.get("parameters", {}).get("command")
        ip = validate_public_ip(extract_ip(event) or "")
    except Exception as exc:
        log(f"invalid active-response payload: {exc}")
        return 1
    if command == "delete":
        iptables("delete", ip)
        log(f"unblocked {ip}")
        return 0
    if command != "add":
        log(f"unsupported command {command!r} for {ip}")
        return 1
    details = ip_details(ip)
    block, reason = should_block(ip, details)
    log(f"decision ip={ip} block={block} reason={reason} details={details}")
    if block:
        iptables("add", ip)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
