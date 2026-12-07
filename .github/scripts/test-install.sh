#!/usr/bin/env bash
# Integration check for disposable Ubuntu CI runners. Run as root.
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo 'Run with sudo'; exit 1; }
cfg=/etc/tg-ws-proxy-ubuntu/config.json
[[ ! -e $cfg ]] || { echo 'Use a clean CI runner, not an installed server'; exit 1; }
# Reproduce deployment from a root shell/script with private default modes.
umask 077

check_listener() {
  python3 - <<'PY'
import socket
import time

for attempt in range(50):
    try:
        with socket.create_connection(('127.0.0.1', 1443), timeout=1):
            break
    except OSError:
        if attempt == 49:
            raise
        time.sleep(0.2)
PY
  systemctl is-active --quiet tg-ws-proxy-ubuntu.service
}

bash install.sh
check_listener
original_config=$(sha256sum "$cfg")
[[ $(stat -c '%U:%G:%a' "$cfg") == root:tgwsproxy:640 ]]
runuser -u tgwsproxy -- test -r "$cfg"
systemd-analyze verify /etc/systemd/system/tg-ws-proxy-ubuntu.service

# Reinstall must preserve the secret and configuration and leave a working service.
bash install.sh
check_listener
[[ $(sha256sum "$cfg") == "$original_config" ]]

bash uninstall.sh
[[ ! -e /opt/tg-ws-proxy-ubuntu ]]
[[ ! -e /etc/systemd/system/tg-ws-proxy-ubuntu.service ]]
[[ $(sha256sum "$cfg") == "$original_config" ]]
! systemctl is-active --quiet tg-ws-proxy-ubuntu.service
