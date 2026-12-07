# Operator Manual

## 1. Initial Setup Checklist

1. Configure DNS `A` records:
   - `edge.example.com` → `203.0.113.10` (RU-Entry)
   - `adm.example.com` → `198.51.100.20` (EU-Exit)
   - `sub.example.com` → `198.51.100.20` (EU-Exit)
2. Run full Ansible deployment:
   ```bash
   cd remnawave-cascade
   ansible-playbook site.yml --ask-vault-pass
   ```
3. Open `https://adm.example.com`, create the administrator account, and **enable Passkey (WebAuthn) 2FA** immediately.
4. Create an API Token in **Settings → API Tokens** and run:
   ```bash
   python3 scripts/bootstrap_panel.py \
     --panel-url https://adm.example.com \
     --api-token YOUR_API_TOKEN \
     --ru-ip 203.0.113.10 \
     --eu-public-ip 198.51.100.20 \
     --entry-domain edge.example.com
   ```
5. Store the printed `SECRET_KEY` in `vault.yml` (`vault_ru_ssl_cert` and `vault_eu_ssl_cert`), encrypt `vault.yml`, and sync nodes:
   ```bash
   ansible-playbook nodes.yml --ask-vault-pass
   ```

## 2. Managing Users & Squads

The cascade uses three Internal Squads:

| Squad | Inbound | Purpose |
| :--- | :--- | :--- |
| **`Default-Squad`** | `RU-Entry :443` (`inbound-clients`) | Normal users — routes through EU Exit (`exitEU`) |
| **`RU-Direct-Squad`** | `RU-Entry :8443` (`inbound-ru-direct`) | Optional — gives user `exitRU` for domestic sites |
| **`Cascade-Bridge-Squad`** | `EU-Exit :8443` (`inbound-from-ru`) | **Internal only** — used exclusively by `cascade_bridge` |

- **Adding a regular user:** Create user → assign `Default-Squad` (and optionally `RU-Direct-Squad`). Never assign regular users to `Cascade-Bridge-Squad`.
- **Never delete `cascade_bridge`:** Deleting or disabling `cascade_bridge` breaks the RU → EU tunnel for all users.

## 3. Backups & Monitoring

- **Database backups:** `roles/remnawave_panel` installs a daily PostgreSQL `pg_dump` cron job on `EU-Exit` (stored locally with rotation).
- **Healthcheck:** A 5-minute systemd/cron healthcheck verifies node connectivity and can send alerts to your Telegram chat if configured in `vault.yml`.

## 4. Hot-Swapping the RU Entry Server

If the RU VPS IP is blocked or you migrate providers:
1. Update `ru_nodes` IP in `inventory/hosts.yml` and `ru_public_ip` in `group_vars/all.yml`.
2. Update DNS `A` record for `edge.example.com` to the new RU IP.
3. Run `ansible-playbook nodes.yml --ask-vault-pass` (deploys `common` + `remnanode` on the new RU server and updates UFW on EU-Exit to allow the new RU IP on `:8443`).
4. In Remnawave Panel → **Nodes**, update `RU-Entry` IP address. Client subscriptions update automatically without re-importing!
