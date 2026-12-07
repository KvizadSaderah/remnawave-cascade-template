# Troubleshooting

## 1. `EU-Exit` Node Shows Disconnected / TLS Error in Panel

- **Cause:** `SECRET_KEY` on `remnanode` does not match the Panel's `/api/keygen` value.
- **Fix:** Run `python3 scripts/bootstrap_panel.py --panel-url https://adm.example.com --api-token TOKEN --print-keygen-only`, put the printed `SECRET_KEY` into `vault.yml` (`vault_eu_ssl_cert` and `vault_ru_ssl_cert`), and re-run `ansible-playbook nodes.yml --ask-vault-pass`.

## 2. Panel Cannot Reach Local `EU-Exit` (`172.30.0.1:2222`)

- **Cause:** Panel container (`network_mode: bridge`) tries to reach `remnanode` (`network_mode: host`) on `127.0.0.1`, which refers to the container itself, or UFW blocks `172.30.0.0/24`.
- **Fix:** Always set `EU-Exit` node address in Remnawave Panel to `172.30.0.1:2222` (the Docker bridge gateway) and ensure UFW allows `2222/tcp` from `172.30.0.0/24` (already handled by `roles/common`).

## 3. `exitEU` Connects to `RU-Entry` but Traffic Fails (`cascade_bridge` Error)

- **Check `cascade_bridge` user:** Verify `cascade_bridge` exists, is active, and belongs to `Cascade-Bridge-Squad` (which contains `EU-Exit`'s `inbound-from-ru`).
- **Check `flow`:** Ensure `to-eu-exit` outbound in `RU-Entry-Profile` specifies `"flow": "xtls-rprx-vision"`.
- **Check UFW on EU-Exit:** Confirm `8443/tcp` allows `203.0.113.10` (`sudo ufw status`).

## 4. `exitRU` Connects but Has No Internet / Times Out

- **Check Squad & Inbound:** Ensure `RU-Direct-Squad` contains `inbound-ru-direct` (`:8443`) and the user is assigned to `RU-Direct-Squad`.
- **Check UFW on RU-Entry:** Confirm `8443/tcp` is open on `RU-Entry` (`sudo ufw allow 8443/tcp`).

## 5. Subscription Refresh Fails Inside Russia

- **Cause:** `sub.example.com` is hosted on the EU server (`198.51.100.20`), which some Russian ISPs throttle or block.
- **Workaround:** Connect to `exitEU` first, then refresh the subscription inside Happ / v2RayTun / v2rayNG.

## 6. Panel Returns `502` or Login Redirect Loop Behind Caddy

- **Cause:** Missing `TRUST_PROXY=true`, `APP_SECRET`, or mismatched `METRICS_USER` / `METRICS_PASS` / `REDIS_SOCKET` in Panel `.env`.
- **Fix:** Verify `roles/remnawave_panel/templates/env.j2` is deployed cleanly and restart the stack with `docker compose up -d`.
