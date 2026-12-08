#!/usr/bin/env bash
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo 'Run with sudo'; exit 1; }
systemctl disable --now tg-ws-bot-api.service || true
rm -f /etc/systemd/system/tg-ws-bot-api.service
systemctl disable --now tg-ws-proxy-ubuntu.service || true
rm -f /etc/systemd/system/tg-ws-proxy-ubuntu.service
systemctl daemon-reload
rm -rf /opt/tg-ws-proxy-ubuntu
# Keep configuration, Bot API session data and service account for safe reinstall.
