# Client Setup Guide

## 1. Recommended Apps

All listed clients support **VLESS + XTLS-Reality + Vision** and Remnawave subscription links.

| Platform | Recommended App | Notes |
| :--- | :--- | :--- |
| **iOS / macOS** | **Happ** or **v2RayTun** | Available in Russian App Store; supports auto-updating subscriptions |
| **iOS (Alt)** | **Streisand** or **V2Box** | Full VLESS + Reality support |
| **Android** | **v2rayNG** or **Happ** | Available on Google Play / GitHub Releases |
| **Windows / Linux** | **Hiddify** or **v2rayN** | Supports TUN mode & subscription auto-update |

## 2. Importing Your Subscription

1. Open the subscription URL sent by the operator (`https://sub.example.com/<token>`) in a mobile or desktop browser.
2. Tap **Open in App** (or copy the subscription URL and paste it into **Happ / v2RayTun / v2rayNG** → **Import from Clipboard / Add Subscription**).
3. Enable **Auto-update** (12h recommended) so server IP changes or new profiles sync automatically.

## 3. Choosing Between `exitEU` and `exitRU`

- **`exitEU`** (default): Use this for general browsing, YouTube, AI tools, and international services. Your traffic enters Russia (`RU-Entry`) and exits in Europe (`EU-Exit`).
- **`exitRU`** (if enabled on your account): Exits directly from Russia. Use only when a domestic Russian app (banking, government portals) blocks European IPs.

> **Tip:** Clients inside Russia may not be able to refresh `https://sub.example.com/...` directly if the EU domain is throttled by an ISP. If subscription refresh times out, connect to `exitEU` first, then tap **Refresh Subscription**.
