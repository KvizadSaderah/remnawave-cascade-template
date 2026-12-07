# Architecture & Tunnels

![Cascade Overview](images/cascade-overview.png)

## 1. Topology Overview

The system separates **client entry** (inside Russia) from **internet egress** (in Europe) using a dedicated Xray-core `remnanode` on each server, both orchestrated by a single Remnawave Panel running on the EU host.

| Node | Role | Public IP | Management Addr | Inbounds |
| :--- | :--- | :--- | :--- | :--- |
| **RU-Entry** | Client ingress + optional RU direct exit | `203.0.113.10` | `203.0.113.10:2222` | `:443` (`inbound-clients`), `:8443` (`inbound-ru-direct`) |
| **EU-Exit** | Global internet egress | `198.51.100.20` | `172.30.0.1:2222` | `:8443` (`inbound-from-ru`) |

## 2. How the Cascade Works

1. **Client → RU-Entry (`edge.example.com:443`)**:
   - Client connects using VLESS + XTLS-Reality (`xtls-rprx-vision`, `chrome` fingerprint, SNI `www.apple.com`).
   - Xray on `RU-Entry` terminates the client's Reality session at `inbound-clients`.
2. **RU-Entry → EU-Exit (`198.51.100.20:8443`)**:
   - Xray routing rule matches `inboundTag: ["inbound-clients"]` and forwards traffic through outbound `to-eu-exit`.
   - `to-eu-exit` opens a second VLESS + Vision + Reality tunnel (`dl.google.com` SNI) to `EU-Exit:8443` authenticating with the dedicated `cascade_bridge` user's `vlessUuid`.
3. **EU-Exit → Internet**:
   - `EU-Exit` validates `cascade_bridge` against `Cascade-Bridge-Squad` and routes traffic out via `freedom` (`direct`).

## 3. Optional Dual-Exit (`exitRU` on `:8443`)

![Cascade with RU Direct](images/cascade-with-ru-direct.png)

When users need a Russian IP (for domestic banking or local services), `RU-Entry` also listens on `:8443` (`inbound-ru-direct`):
- **Same server, different port & inbound tag.**
- Xray routing matches `inboundTag: ["inbound-ru-direct"]` → `outboundTag: "direct-out"` (`freedom`).
- In Remnawave Panel, users assigned to both `Default-Squad` and `RU-Direct-Squad` receive two entries in their subscription: **`exitEU`** and **`exitRU`**.

## 4. SNI Selection Guidelines

- **RU-Entry SNI (`www.apple.com`):** Choose a high-availability domain that is **not** blocked in Russia, supports TLS 1.3 + HTTP/2, and does not use aggressive CDN bot challenges on the handshake path.
- **EU-Exit SNI (`dl.google.com`):** Any reliable TLS 1.3 destination reachable from the EU server without interference.
- Always test candidate SNIs from the target server before deploying:
  ```bash
  openssl s_client -connect www.apple.com:443 -tls1_3 -alpn h2 </dev/null
  ```
