#!/usr/bin/env python3
"""Bootstrap a Remnawave Panel for a RU -> EU VLESS+Reality cascade.

Creates:
  1. EU-Exit-Profile (:8443 inbound-from-ru)
  2. RU-Entry-Profile (:443 inbound-clients -> EU, :8443 inbound-ru-direct -> direct)
  3. EU-Exit and RU-Entry nodes
  4. Default-Squad, Cascade-Bridge-Squad, and RU-Direct-Squad
  5. cascade_bridge service user (bound to Cascade-Bridge-Squad)
  6. Client-facing hosts: exitEU (:443) and exitRU (:8443)

Also queries GET /api/keygen and prints the panel's SECRET_KEY for node .env setup.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import secrets
import sys
import urllib.error
import urllib.request
import uuid
from typing import Any


def generate_x25519_keypair() -> tuple[str, str]:
    """Return (private_key_b64url, public_key_b64url) compatible with Xray Reality."""
    try:
        from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
    except ImportError as exc:
        raise RuntimeError(
            "Python 'cryptography' package is required for automatic X25519 keygen.\n"
            "Install it with: pip install cryptography\n"
            "Or pass --ru-priv/--ru-pub and --eu-priv/--eu-pub from `xray x25519`."
        ) from exc

    priv = X25519PrivateKey.generate()
    pub = priv.public_key()
    priv_b64 = base64.urlsafe_b64encode(priv.private_bytes_raw()).decode("ascii").rstrip("=")
    pub_b64 = base64.urlsafe_b64encode(pub.public_bytes_raw()).decode("ascii").rstrip("=")
    return priv_b64, pub_b64


class RemnawaveClient:
    """Minimal stdlib HTTP client for Remnawave Panel REST API."""

    def __init__(self, base_url: str, token: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as err:
            body = err.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"{method} {path} failed ({err.code}): {body}") from err


def build_eu_profile_config(eu_sni: str, eu_priv: str, eu_short_id: str) -> dict[str, Any]:
    return {
        "log": {"loglevel": "warning"},
        "inbounds": [
            {
                "tag": "inbound-from-ru",
                "port": 8443,
                "protocol": "vless",
                "settings": {
                    "clients": [],
                    "decryption": "none",
                },
                "streamSettings": {
                    "network": "tcp",
                    "security": "reality",
                    "realitySettings": {
                        "show": False,
                        "dest": f"{eu_sni}:443",
                        "xver": 0,
                        "serverNames": [eu_sni],
                        "privateKey": eu_priv,
                        "shortIds": [eu_short_id],
                    },
                },
                "sniffing": {
                    "enabled": True,
                    "destOverride": ["http", "tls", "quic"],
                    "routeOnly": True,
                },
            }
        ],
        "outbounds": [
            {"tag": "direct", "protocol": "freedom"},
            {"tag": "block", "protocol": "blackhole"},
        ],
        "routing": {
            "domainStrategy": "AsIs",
            "rules": [
                {
                    "type": "field",
                    "ip": ["geoip:private"],
                    "outboundTag": "block",
                },
                {
                    "type": "field",
                    "protocol": ["bittorrent"],
                    "outboundTag": "block",
                },
            ],
        },
    }


def build_ru_profile_config(
    ru_sni: str,
    ru_priv: str,
    ru_short_id: str,
    eu_public_ip: str,
    eu_sni: str,
    eu_pub: str,
    eu_short_id: str,
    bridge_uuid: str,
) -> dict[str, Any]:
    def reality_stream() -> dict[str, Any]:
        return {
            "network": "tcp",
            "security": "reality",
            "realitySettings": {
                "show": False,
                "dest": f"{ru_sni}:443",
                "xver": 0,
                "serverNames": [ru_sni],
                "privateKey": ru_priv,
                "shortIds": [ru_short_id],
            },
        }

    return {
        "log": {"loglevel": "warning"},
        "inbounds": [
            {
                "tag": "inbound-clients",
                "port": 443,
                "protocol": "vless",
                "settings": {"clients": [], "decryption": "none"},
                "streamSettings": reality_stream(),
                "sniffing": {"enabled": True, "destOverride": ["http", "tls", "quic"]},
            },
            {
                "tag": "inbound-ru-direct",
                "port": 8443,
                "protocol": "vless",
                "settings": {"clients": [], "decryption": "none"},
                "streamSettings": reality_stream(),
                "sniffing": {"enabled": True, "destOverride": ["http", "tls", "quic"], "routeOnly": True},
            },
        ],
        "outbounds": [
            {
                "tag": "to-eu-exit",
                "protocol": "vless",
                "settings": {
                    "vnext": [
                        {
                            "address": eu_public_ip,
                            "port": 8443,
                            "users": [
                                {
                                    "id": bridge_uuid,
                                    "encryption": "none",
                                    "flow": "xtls-rprx-vision",
                                }
                            ],
                        }
                    ]
                },
                "streamSettings": {
                    "network": "tcp",
                    "security": "reality",
                    "realitySettings": {
                        "fingerprint": "chrome",
                        "serverName": eu_sni,
                        "publicKey": eu_pub,
                        "shortId": eu_short_id,
                        "spiderX": "/",
                    },
                },
            },
            {"tag": "direct-out", "protocol": "freedom"},
            {"tag": "block", "protocol": "blackhole"},
        ],
        "routing": {
            "domainStrategy": "AsIs",
            "rules": [
                {
                    "type": "field",
                    "ip": ["geoip:private"],
                    "outboundTag": "block",
                },
                {
                    "type": "field",
                    "protocol": ["bittorrent"],
                    "outboundTag": "block",
                },
                {
                    "type": "field",
                    "inboundTag": ["inbound-clients"],
                    "outboundTag": "to-eu-exit",
                },
                {
                    "type": "field",
                    "inboundTag": ["inbound-ru-direct"],
                    "outboundTag": "direct-out",
                },
            ],
        },
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Bootstrap Remnawave Panel RU->EU cascade")
    parser.add_argument("--panel-url", required=True, help="Panel base URL, e.g. https://adm.example.com")
    parser.add_argument(
        "--api-token",
        default=os.environ.get("REMNAWAVE_API_TOKEN", ""),
        help="Remnawave API Bearer token (or set REMNAWAVE_API_TOKEN)",
    )
    parser.add_argument("--ru-ip", help="Public IP of the RU Entry node")
    parser.add_argument("--eu-public-ip", help="Public IP of the EU Exit node (used by RU->EU outbound)")
    parser.add_argument(
        "--eu-node-addr",
        default="172.30.0.1",
        help="EU node management address as seen by Panel (default: 172.30.0.1)",
    )
    parser.add_argument("--entry-domain", help="Client-facing entry domain, e.g. edge.example.com")
    parser.add_argument("--ru-sni", default="www.apple.com", help="Reality SNI for RU Entry (default: www.apple.com)")
    parser.add_argument("--eu-sni", default="dl.google.com", help="Reality SNI for EU Exit (default: dl.google.com)")
    parser.add_argument("--ru-country", default="RU", help="Country code for RU node (default: RU)")
    parser.add_argument("--eu-country", default="FI", help="Country code for EU node (default: FI)")
    parser.add_argument("--ru-priv", help="Optional RU X25519 private key")
    parser.add_argument("--ru-pub", help="Optional RU X25519 public key")
    parser.add_argument("--eu-priv", help="Optional EU X25519 private key")
    parser.add_argument("--eu-pub", help="Optional EU X25519 public key")
    parser.add_argument(
        "--print-keygen-only",
        action="store_true",
        help="Only query /api/keygen and print SECRET_KEY, then exit",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.api_token:
        print("Error: --api-token or REMNAWAVE_API_TOKEN is required.", file=sys.stderr)
        return 1

    client = RemnawaveClient(args.panel_url, args.api_token)

    keygen = client.request("GET", "/api/keygen")
    secret_key = keygen.get("response", {}).get("secretKey", "")
    print(f"Panel SECRET_KEY: {secret_key}")

    if args.print_keygen_only:
        return 0

    missing = [
        name
        for name, val in [
            ("--ru-ip", args.ru_ip),
            ("--eu-public-ip", args.eu_public_ip),
            ("--entry-domain", args.entry_domain),
        ]
        if not val
    ]
    if missing:
        print(f"Error: missing required arguments: {', '.join(missing)}", file=sys.stderr)
        return 1

    if bool(args.ru_priv) != bool(args.ru_pub) or bool(args.eu_priv) != bool(args.eu_pub):
        print("Error: provide both private and public keys for a keypair.", file=sys.stderr)
        return 1

    if args.ru_priv and args.ru_pub:
        ru_priv, ru_pub = args.ru_priv, args.ru_pub
    else:
        ru_priv, ru_pub = generate_x25519_keypair()

    if args.eu_priv and args.eu_pub:
        eu_priv, eu_pub = args.eu_priv, args.eu_pub
    else:
        eu_priv, eu_pub = generate_x25519_keypair()

    ru_short_id = secrets.token_hex(8)
    eu_short_id = secrets.token_hex(8)
    bridge_uuid = str(uuid.uuid4())

    print("1/6 Creating EU-Exit-Profile...")
    eu_profile_resp = client.request(
        "POST",
        "/api/config-profiles",
        {
            "name": "EU-Exit-Profile",
            "config": build_eu_profile_config(args.eu_sni, eu_priv, eu_short_id),
        },
    )["response"]
    eu_profile_uuid = eu_profile_resp["uuid"]
    eu_inbound_uuid = eu_profile_resp["inbounds"][0]["uuid"]

    print("2/6 Creating RU-Entry-Profile...")
    ru_profile_resp = client.request(
        "POST",
        "/api/config-profiles",
        {
            "name": "RU-Entry-Profile",
            "config": build_ru_profile_config(
                ru_sni=args.ru_sni,
                ru_priv=ru_priv,
                ru_short_id=ru_short_id,
                eu_public_ip=args.eu_public_ip,
                eu_sni=args.eu_sni,
                eu_pub=eu_pub,
                eu_short_id=eu_short_id,
                bridge_uuid=bridge_uuid,
            ),
        },
    )["response"]
    ru_profile_uuid = ru_profile_resp["uuid"]
    ru_inbounds = {ib["tag"]: ib["uuid"] for ib in ru_profile_resp["inbounds"]}
    inbound_clients_uuid = ru_inbounds["inbound-clients"]
    inbound_ru_direct_uuid = ru_inbounds["inbound-ru-direct"]

    print("3/6 Creating EU-Exit and RU-Entry nodes...")
    client.request(
        "POST",
        "/api/nodes",
        {
            "name": "EU-Exit",
            "address": args.eu_node_addr,
            "port": 2222,
            "countryCode": args.eu_country,
            "configProfile": {
                "activeConfigProfileUuid": eu_profile_uuid,
                "activeInbounds": [eu_inbound_uuid],
            },
        },
    )
    client.request(
        "POST",
        "/api/nodes",
        {
            "name": "RU-Entry",
            "address": args.ru_ip,
            "port": 2222,
            "countryCode": args.ru_country,
            "configProfile": {
                "activeConfigProfileUuid": ru_profile_uuid,
                "activeInbounds": [inbound_clients_uuid, inbound_ru_direct_uuid],
            },
        },
    )

    print("4/6 Configuring Internal Squads...")
    squads = client.request("GET", "/api/internal-squads")["response"]["internalSquads"]
    default_squad = next((s for s in squads if s["name"] == "Default-Squad"), None)
    if default_squad:
        client.request(
            "PATCH",
            "/api/internal-squads",
            {"uuid": default_squad["uuid"], "inbounds": [inbound_clients_uuid]},
        )
    else:
        client.request(
            "POST",
            "/api/internal-squads",
            {"name": "Default-Squad", "inbounds": [inbound_clients_uuid]},
        )

    bridge_squad = client.request(
        "POST",
        "/api/internal-squads",
        {"name": "Cascade-Bridge-Squad", "inbounds": [eu_inbound_uuid]},
    )["response"]
    client.request(
        "POST",
        "/api/internal-squads",
        {"name": "RU-Direct-Squad", "inbounds": [inbound_ru_direct_uuid]},
    )

    print("5/6 Creating cascade_bridge service user...")
    client.request(
        "POST",
        "/api/users",
        {
            "username": "cascade_bridge",
            "expireAt": "2099-01-01T00:00:00.000Z",
            "vlessUuid": bridge_uuid,
            "activeInternalSquads": [bridge_squad["uuid"]],
        },
    )

    print("6/6 Creating client Hosts (exitEU, exitRU)...")
    client.request(
        "POST",
        "/api/hosts",
        {
            "inbound": {
                "configProfileUuid": ru_profile_uuid,
                "configProfileInboundUuid": inbound_clients_uuid,
            },
            "remark": "exitEU",
            "address": args.entry_domain,
            "port": 443,
            "sni": args.ru_sni,
            "fingerprint": "chrome",
        },
    )
    client.request(
        "POST",
        "/api/hosts",
        {
            "inbound": {
                "configProfileUuid": ru_profile_uuid,
                "configProfileInboundUuid": inbound_ru_direct_uuid,
            },
            "remark": "exitRU",
            "address": args.entry_domain,
            "port": 8443,
            "sni": args.ru_sni,
            "fingerprint": "chrome",
        },
    )

    print("\nBootstrap complete!")
    print(f"  RU Public Key : {ru_pub}")
    print(f"  EU Public Key : {eu_pub}")
    print(f"  Bridge UUID   : {bridge_uuid}")
    print(f"  SECRET_KEY    : {secret_key}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
