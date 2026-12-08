"""Launch the official Bot API server with this installation's MTProto proxy."""
import ipaddress
import json
import os
from pathlib import Path
import re
import sys


def build_environment(config, environment):
    env = dict(environment)
    api_id = env.get('TELEGRAM_API_ID', '')
    api_hash = env.get('TELEGRAM_API_HASH', '')
    if not re.fullmatch(r'[1-9][0-9]{0,9}', api_id) or int(api_id) > 2147483647:
        raise ValueError('Set TELEGRAM_API_ID from my.telegram.org in bot-api.env')
    if not re.fullmatch(r'[0-9a-fA-F]{32}', api_hash):
        raise ValueError('Set TELEGRAM_API_HASH from my.telegram.org in bot-api.env')
    host = ipaddress.ip_address(config['host'])
    if host.is_unspecified:
        host = ipaddress.ip_address('127.0.0.1' if host.version == 4 else '::1')
    port = config['port']
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError('Invalid MTProto port in config.json')
    secret = config['secret']
    if not isinstance(secret, str) or not re.fullmatch(r'[0-9a-fA-F]{32}', secret):
        raise ValueError('Invalid MTProto secret in config.json')
    # Always derive routing from the installed proxy, never a caller's overrides.
    env.update(TGWS_MTPROXY_HOST=str(host), TGWS_MTPROXY_PORT=str(port),
               TGWS_MTPROXY_SECRET='dd' + secret)
    return env


def main():
    try:
        config = json.loads(Path('/run/tgws/config.json').read_text())
        env = build_environment(config, os.environ)
    except (ValueError, KeyError, OSError, TypeError):
        print('Bot API configuration invalid: check bot-api.env and config.json. '
              'No direct connection was started.', file=sys.stderr)
        return 1
    command = [
        '/usr/local/bin/telegram-bot-api', '--http-ip-address=127.0.0.1',
        '--http-port=8081', '--dir=/data', '--temp-dir=/tmp',
        '--verbosity=0', '--memory-verbosity=0',
    ]
    os.execve(command[0], command, env)


if __name__ == '__main__':
    sys.exit(main())
