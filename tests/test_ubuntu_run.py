import json
import sys
from unittest.mock import patch

import pytest

from ubuntu.run import main


def config(**overrides):
    return dict(host='127.0.0.1', port=1443, secret='a' * 32, **overrides)


def test_starts_proxy_with_config_and_extra_args():
    cfg = config(extra_args=['--no-h2', '--host', '0.0.0.0'])
    with patch('ubuntu.run.Path.read_text', return_value=json.dumps(cfg)), \
            patch('proxy.tg_ws_proxy.main') as start, \
            patch.object(sys, 'argv', []), patch.object(sys, 'path', sys.path.copy()):
        main()
        start.assert_called_once_with()
        assert sys.argv == [
            'tg-ws-proxy', '--no-h2', '--host', '0.0.0.0',
            '--host', '127.0.0.1', '--port', '1443', '--secret', 'a' * 32,
        ]


@pytest.mark.parametrize(('key', 'value'), [
    ('host', 'not-an-ip'), ('port', 0), ('port', 65536),
    ('port', True), ('port', '1443'), ('secret', 'bad'),
    ('secret', 'z' * 32), ('secret', None),
    ('extra_args', '--no-h2'), ('extra_args', [1]),
])
def test_rejects_invalid_config_before_starting_proxy(key, value):
    cfg = config()
    cfg[key] = value
    with patch('ubuntu.run.Path.read_text', return_value=json.dumps(cfg)), \
            patch('proxy.tg_ws_proxy.main') as start:
        with pytest.raises(ValueError):
            main()
        start.assert_not_called()
