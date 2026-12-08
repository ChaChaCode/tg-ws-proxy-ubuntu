#!/usr/bin/env bash
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo 'Run with sudo'; exit 1; }
umask 022
src=$(cd -- "$(dirname -- "$0")" && pwd)
app=/opt/tg-ws-proxy-ubuntu
cfg=/etc/tg-ws-proxy-ubuntu
[[ -f $cfg/config.json ]] || { echo 'Install the base proxy with install.sh first'; exit 1; }
[[ -x /usr/bin/docker ]] || { echo 'Docker Engine is required for the optional Bot API gateway'; exit 1; }
/usr/bin/docker info >/dev/null
if ! /usr/bin/docker image inspect tg-ws-proxy-ubuntu-bot-api:1 >/dev/null 2>&1; then
  /usr/bin/docker build --build-arg BUILD_JOBS=2 -t tg-ws-proxy-ubuntu-bot-api:1 \
    -f "$src/bot-api/Dockerfile" "$src"
fi
install -d -m 755 "$app/bot-api" "$app/ubuntu"
cp "$src/bot-api/entrypoint.py" "$src/bot-api/validate_config.py" "$app/bot-api/"
chmod 644 "$app/bot-api/entrypoint.py" "$app/bot-api/validate_config.py"
install -m 644 "$src/ubuntu/run-bot-api.sh" "$app/ubuntu/"
install -d -o tgwsproxy -g tgwsproxy -m 750 /var/lib/tg-ws-proxy-ubuntu/bot-api
if [[ ! -e $cfg/bot-api.env ]]; then
  install -m 600 "$src/bot-api/bot-api.env.example" "$cfg/bot-api.env"
fi
chown root:root "$cfg/bot-api.env"
chmod 600 "$cfg/bot-api.env"
install -m 644 "$src/ubuntu/tg-ws-bot-api.service" /etc/systemd/system/
systemctl daemon-reload
if ! python3 "$app/bot-api/validate_config.py" "$cfg"; then
  echo "Gateway prepared. Fill $cfg/bot-api.env using sudoedit, then rerun this installer."
  echo 'The gateway has not been started.'
  exit 2
fi
systemctl enable tg-ws-bot-api.service
systemctl restart tg-ws-bot-api.service
python3 - <<'PY'
import socket
import time

for attempt in range(150):
    try:
        with socket.create_connection(('127.0.0.1', 8081), timeout=1):
            break
    except OSError:
        if attempt == 149:
            raise
        time.sleep(.2)
PY
systemctl is-active --quiet tg-ws-bot-api.service
echo 'Bot API HTTP listener ready: http://127.0.0.1:8081'
echo 'Verify getMe with your bot token before moving a running bot.'
