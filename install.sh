#!/usr/bin/env bash
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo 'Run with sudo'; exit 1; }
# Keep installed code readable by the service account even when the caller
# uses a restrictive umask. Configuration permissions are set separately.
umask 022
source /etc/os-release
[[ $ID == ubuntu && ( $VERSION_ID == 22.04 || $VERSION_ID == 24.04 || $VERSION_ID == 26.04 ) ]] || { echo 'Ubuntu 22.04, 24.04 or 26.04 required'; exit 1; }
src=$(cd -- "$(dirname -- "$0")" && pwd)
app=/opt/tg-ws-proxy-ubuntu
cfg=/etc/tg-ws-proxy-ubuntu
apt-get update
apt-get install -y python3 python3-venv ca-certificates
getent group tgwsproxy >/dev/null || groupadd --system tgwsproxy
id tgwsproxy >/dev/null 2>&1 || useradd --system --gid tgwsproxy --no-create-home --shell /usr/sbin/nologin tgwsproxy
install -d -m 755 "$app"
cp -r "$src/proxy" "$src/utils" "$src/ubuntu" "$app/"
python3 -m venv "$app/venv"
"$app/venv/bin/pip" install -r "$app/ubuntu/requirements.txt"
# Repair existing installations created with a restrictive caller umask too.
chmod -R a+rX "$app/proxy" "$app/utils" "$app/ubuntu" "$app/venv"
install -d -o root -g tgwsproxy -m 750 "$cfg"
if [[ ! -e $cfg/config.json ]]; then
  (umask 077; python3 -c 'import json,secrets; print(json.dumps(dict(host="127.0.0.1",port=1443,secret=secrets.token_hex(16),extra_args=[]),indent=2))' > "$cfg/config.json")
fi
chown root:tgwsproxy "$cfg/config.json"
chmod 640 "$cfg/config.json"
install -m 644 "$src/ubuntu/tg-ws-proxy-ubuntu.service" /etc/systemd/system/
systemctl daemon-reload
systemctl enable tg-ws-proxy-ubuntu.service
systemctl restart tg-ws-proxy-ubuntu.service
systemctl --no-pager status tg-ws-proxy-ubuntu.service
