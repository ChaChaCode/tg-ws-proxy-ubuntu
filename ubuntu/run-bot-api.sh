#!/usr/bin/env bash
set -euo pipefail
cfg=/etc/tg-ws-proxy-ubuntu
python3 /opt/tg-ws-proxy-ubuntu/bot-api/validate_config.py "$cfg"
exec /usr/bin/docker run --rm --name tgws-bot-api \
  --network host \
  --user "$(id -u tgwsproxy):$(id -g tgwsproxy)" \
  --read-only --cap-drop=ALL --security-opt no-new-privileges \
  --tmpfs /tmp:rw,noexec,nosuid,size=512m \
  --env-file "$cfg/bot-api.env" \
  --mount "type=bind,source=$cfg/config.json,target=/run/tgws/config.json,readonly" \
  --mount type=bind,source=/var/lib/tg-ws-proxy-ubuntu/bot-api,target=/data \
  tg-ws-proxy-ubuntu-bot-api:1
