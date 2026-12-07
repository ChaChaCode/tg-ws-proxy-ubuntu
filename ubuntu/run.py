import json
import ipaddress
import re
import sys
from pathlib import Path


def main():
    cfg = json.loads(Path('/etc/tg-ws-proxy-ubuntu/config.json').read_text())
    host = str(ipaddress.ip_address(cfg['host']))
    port = cfg['port']
    secret = cfg['secret']
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError('Invalid port')
    if not isinstance(secret, str) or not re.fullmatch(r'[0-9a-fA-F]{32}', secret):
        raise ValueError('Invalid secret')
    extra = cfg.get('extra_args', [])
    if not isinstance(extra, list) or not all(isinstance(x, str) for x in extra):
        raise ValueError('extra_args must be a list of strings')
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from proxy.tg_ws_proxy import main as proxy_main
    sys.argv = ['tg-ws-proxy', *extra, '--host', host, '--port', str(port), '--secret', secret]
    proxy_main()


if __name__ == '__main__':
    main()
