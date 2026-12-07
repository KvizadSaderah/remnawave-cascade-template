# Remnawave RU → EU Cascade Template

Production-ready, sanitized template for deploying a **dual-hop VLESS + Vision + Reality cascade** managed by **Remnawave Panel**:

`Client` → **RU Entry Node** (`edge.example.com:443` / `:8443`) → **EU Exit Node** (`198.51.100.20:8443`) → **Internet**

## Why Cascade?

1. **Whitelist & DPI Resilience:** Clients inside Russia connect to a domestic Russian IP (`203.0.113.10`) over TLS 1.3 + XTLS-Reality (`www.apple.com`), avoiding cross-border DPI throttling and foreign-IP blocks.
2. **Dual Exit Profiles (`exitEU` & `exitRU`):**
   - `exitEU` (`:443`): Routes traffic through the encrypted RU → EU Reality bridge to the EU Exit node for unrestricted global internet access.
   - `exitRU` (`:8443`, optional): Exits directly from the RU Entry node for domestic services (banking, local apps) that block foreign IPs.
3. **One-Command Automation:**
   - **Ansible** provisions both servers (`ufw`, `fail2ban`, `unattended-upgrades`, Docker, Caddy, PostgreSQL, Valkey, Remnawave Panel, Subscription Page, and both `remnanode` containers).
   - **`scripts/bootstrap_panel.py`** configures Remnawave Panel via REST API (Config Profiles, X25519 Reality keys, Nodes, Squads, `cascade_bridge` user, and `exitEU` / `exitRU` Hosts).

## Endpoints (Example Placeholders)

| Service | Hostname / IP | Port | Purpose |
| :--- | :--- | :--- | :--- |
| **Client Entry (`exitEU`)** | `edge.example.com` (`203.0.113.10`) | `443/tcp` | VLESS + Reality → EU Exit |
| **Client Entry (`exitRU`)** | `edge.example.com` (`203.0.113.10`) | `8443/tcp` | VLESS + Reality → RU Direct |
| **Admin Panel** | `adm.example.com` (`198.51.100.20`) | `443/tcp` | Remnawave Panel UI & API |
| **Subscription Page** | `sub.example.com` (`198.51.100.20`) | `443/tcp` | User subscription links & Happ/v2RayTun import |
| **EU Bridge Inbound** | `198.51.100.20` | `8443/tcp` | RU → EU VLESS + Vision + Reality trunk |
| **Node Management** | `203.0.113.10` / `172.30.0.1` | `2222/tcp` | Panel ↔ `remnanode` control channel |

## Quick Start

1. **Prepare inventory & secrets:**
   ```bash
   cp remnawave-cascade/inventory/hosts.example.yml remnawave-cascade/inventory/hosts.yml
   cp remnawave-cascade/group_vars/vault.example.yml remnawave-cascade/group_vars/vault.yml
   ```
   Edit `hosts.yml`, `remnawave-cascade/group_vars/all.yml`, and `vault.yml` with your real IPs, domains, SSH keys, and generated secrets, then encrypt `vault.yml`:
   ```bash
   ansible-vault encrypt remnawave-cascade/group_vars/vault.yml
   ```
2. **Deploy infrastructure with Ansible:**
   ```bash
   cd remnawave-cascade
   ansible-playbook site.yml --ask-vault-pass
   ```
3. **Register admin account & API token:**
   Open `https://adm.example.com`, create your admin user (and enable Passkey 2FA), then create an API Token in **Settings → API Tokens**.
4. **Bootstrap Panel objects automatically:**
   ```bash
   python3 scripts/bootstrap_panel.py \
     --panel-url https://adm.example.com \
     --api-token YOUR_API_TOKEN \
     --ru-ip 203.0.113.10 \
     --eu-public-ip 198.51.100.20 \
     --entry-domain edge.example.com
   ```
   Copy the printed `SECRET_KEY` into `remnawave-cascade/group_vars/vault.yml` (`vault_ru_ssl_cert` / `vault_eu_ssl_cert`) if you didn't pre-populate it before running `site.yml`, then re-run `ansible-playbook nodes.yml --ask-vault-pass`.

## Repository Layout

```text
.
├── docs/
│   ├── images/                         # Architecture & perimeter diagrams
│   ├── 01-architecture-and-tunnels.md  # Cascade topology, Xray routing, Reality SNI
│   ├── 02-infrastructure-and-security.md # Ansible layout, UFW, fail2ban, TLS, Vault
│   ├── 03-operator-manual.md           # User management, squads, backups, RU hot-swap
│   ├── 04-client-setup-guide.md        # iOS / Android / Desktop client onboarding
│   └── 05-troubleshooting.md           # Common pitfalls & diagnostics
├── remnawave-cascade/
│   ├── ansible.cfg
│   ├── site.yml                        # Full deployment playbook
│   ├── nodes.yml                       # Node-only / RU hot-swap playbook
│   ├── group_vars/
│   │   ├── all.yml                     # Non-secret config (domains, IPs, image tags)
│   │   └── vault.example.yml           # Encrypted secrets template
│   ├── inventory/
│   │   └── hosts.example.yml           # Inventory template
│   └── roles/
│       ├── common/                     # UFW, fail2ban, sysctl BBR, Docker, user setup
│       ├── remnawave_panel/            # Panel, PostgreSQL, Valkey, Sub Page, Caddy
│       └── remnanode/                  # Xray-core node container
└── scripts/
    └── bootstrap_panel.py              # One-shot Remnawave Panel API bootstrapper
```
