import importlib.util
from pathlib import Path
import unittest


spec = importlib.util.spec_from_file_location(
    'bot_api_entrypoint', Path(__file__).resolve().parents[1] / 'bot-api/entrypoint.py',
)
entrypoint = importlib.util.module_from_spec(spec)
spec.loader.exec_module(entrypoint)


class BotApiConfigTest(unittest.TestCase):
    def setUp(self):
        self.config = dict(host='0.0.0.0', port=1443, secret='11' * 16)
        self.env = dict(TELEGRAM_API_ID='12345', TELEGRAM_API_HASH='22' * 16)

    def test_derives_proxy_route_and_replaces_overrides(self):
        env = entrypoint.build_environment(self.config, dict(
            self.env, TGWS_MTPROXY_HOST='external.example', TGWS_MTPROXY_SECRET='bad',
        ))
        self.assertEqual(env['TGWS_MTPROXY_HOST'], '127.0.0.1')
        self.assertEqual(env['TGWS_MTPROXY_PORT'], '1443')
        self.assertEqual(env['TGWS_MTPROXY_SECRET'], 'dd' + self.config['secret'])

    def test_ipv6_listener_uses_ipv6_loopback(self):
        self.config['host'] = '::'
        self.assertEqual(entrypoint.build_environment(self.config, self.env)['TGWS_MTPROXY_HOST'], '::1')

    def test_invalid_credentials_stop_startup(self):
        for key, values in (
            ('TELEGRAM_API_ID', ['', '0', '-1', '2147483648', '1; echo bad']),
            ('TELEGRAM_API_HASH', ['', 'xyz', 'g' * 32]),
        ):
            for value in values:
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    entrypoint.build_environment(self.config, {**self.env, key: value})

    def test_invalid_proxy_config_stops_startup(self):
        for key, value in [('port', True), ('port', 0), ('port', 65536),
                           ('host', 'external.example'), ('secret', 'bad')]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                entrypoint.build_environment({**self.config, key: value}, self.env)
