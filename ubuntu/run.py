"""systemd entry point: read /etc/tg-ws-proxy-ubuntu/config.json and start the proxy."""
import ipaddress
import json
import re
import sys
from pathlib import Path

CONFIG_PATH = Path('/etc/tg-ws-proxy-ubuntu/config.json')
_HOSTNAME = re.compile(
    r'(?=.{1,253}$)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)*'
    r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?')


def _valid_port(value):
    return type(value) is int and 1 <= value <= 65535


def valid_public_host(value):
    """IP address or DNS name that Telegram clients use to reach the server."""
    if not isinstance(value, str) or not value:
        return False
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return bool(_HOSTNAME.fullmatch(value))


def load_config(path=CONFIG_PATH):
    """Return a validated config dict. Raises ValueError without echoing secrets."""
    cfg = json.loads(Path(path).read_text())
    if not isinstance(cfg, dict):
        raise ValueError('config.json must contain a JSON object')
    cfg['host'] = str(ipaddress.ip_address(cfg['host']))
    if not _valid_port(cfg['port']):
        raise ValueError('Invalid port')
    secret = cfg['secret']
    if not isinstance(secret, str) or not re.fullmatch(r'[0-9a-fA-F]{32}', secret):
        raise ValueError('Invalid secret: expected 32 hex characters')
    extra = cfg.setdefault('extra_args', [])
    if not isinstance(extra, list) or not all(isinstance(x, str) for x in extra):
        raise ValueError('extra_args must be a list of strings')
    if 'public_host' in cfg and not valid_public_host(cfg['public_host']):
        raise ValueError('public_host must be an IP address or a DNS name')
    if 'public_port' in cfg and not _valid_port(cfg['public_port']):
        raise ValueError('Invalid public_port')
    return cfg


def main():
    cfg = load_config()
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from proxy.tg_ws_proxy import main as proxy_main
    # The secret never appears on the process command line: argv is replaced in-process.
    sys.argv = ['tg-ws-proxy', *cfg['extra_args'], '--hide-secret',
                '--host', cfg['host'], '--port', str(cfg['port']), '--secret', cfg['secret']]
    proxy_main()


if __name__ == '__main__':
    main()
