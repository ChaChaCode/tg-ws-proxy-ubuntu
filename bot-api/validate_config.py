"""Validate credentials without starting Bot API or printing secret values."""
import json
from pathlib import Path
import sys

from entrypoint import build_environment


def read_env(path):
    values = {}
    for line in Path(path).read_text().splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        key, separator, value = line.partition('=')
        if not separator or key not in ('TELEGRAM_API_ID', 'TELEGRAM_API_HASH'):
            raise ValueError('Use only TELEGRAM_API_ID and TELEGRAM_API_HASH in bot-api.env')
        if key in values:
            raise ValueError('Duplicate setting in bot-api.env')
        values[key] = value.strip()
    return values


def main():
    try:
        root = Path(sys.argv[1] if len(sys.argv) > 1 else '/etc/tg-ws-proxy-ubuntu')
        build_environment(json.loads((root / 'config.json').read_text()), read_env(root / 'bot-api.env'))
    except (ValueError, KeyError, OSError, TypeError) as error:
        # Validation errors deliberately contain no configuration values.
        if isinstance(error, ValueError) and not isinstance(error, json.JSONDecodeError):
            print(str(error), file=sys.stderr)
        else:
            print('Cannot read valid Bot API configuration files', file=sys.stderr)
        return 1
    print('Bot API configuration valid')
    return 0


if __name__ == '__main__':
    sys.exit(main())
