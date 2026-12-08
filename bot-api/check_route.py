"""Run inside the built image with --network none; no real Telegram credentials."""
import hashlib
import json
import os
from pathlib import Path
import socket
import struct
import subprocess
import time


def read_exact(connection, length):
    result = b''
    while len(result) < length:
        chunk = connection.recv(length - len(result))
        if not chunk:
            raise RuntimeError('Proxy connection closed before the handshake')
        result += chunk
    return result


def main():
    secret = '11' * 16  # Public dummy value used only in this isolated test.
    with socket.socket() as proxy:
        proxy.bind(('127.0.0.1', 0))
        proxy.listen()
        proxy.settimeout(30)
        config_dir = Path('/run/tgws')
        config_dir.mkdir(parents=True, exist_ok=True)
        (config_dir / 'config.json').write_text(json.dumps({
            'host': '0.0.0.0', 'port': proxy.getsockname()[1], 'secret': secret,
        }))
        env = dict(os.environ, TELEGRAM_API_ID='12345', TELEGRAM_API_HASH='22' * 16)
        process = subprocess.Popen(['python3', '/usr/local/bin/tgws-bot-api.py'],
                                   env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        try:
            for attempt in range(100):
                if process.poll() is not None:
                    raise RuntimeError('Bot API exited before listening: ' + process.stderr.read().decode())
                try:
                    request = socket.create_connection(('127.0.0.1', 8081), timeout=1)
                    break
                except OSError:
                    time.sleep(.1)
            else:
                raise RuntimeError('Bot API listener did not start')
            with request:
                token = '123456789:' + 'A' * 35
                request.sendall((f'GET /bot{token}/getMe HTTP/1.1\r\n'
                                 'Host: localhost\r\nConnection: close\r\n\r\n').encode())
                # HTTP processing is asynchronous. The fake proxy deliberately
                # never answers: a complete auth exchange would need real keys.
                with proxy.accept()[0] as connection:
                    connection.settimeout(5)
                    header = read_exact(connection, 64)
            key = hashlib.sha256(header[8:40] + bytes.fromhex(secret)).hexdigest()
            plain = subprocess.run([
                'openssl', 'enc', '-aes-256-ctr', '-d', '-K', key,
                '-iv', header[40:56].hex(),
            ], input=header, capture_output=True, check=True).stdout
            assert plain[56:60] == b'\xdd' * 4, 'HTTP getMe did not use the configured MTProto secret'
            assert 1 <= abs(struct.unpack('<h', plain[60:62])[0]) <= 5, 'Invalid Telegram DC'
            print('PASS: HTTP getMe produced an authenticated MTProto handshake at the configured proxy')
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            process.stderr.close()


if __name__ == '__main__':
    main()
