# tg-ws-proxy-ubuntu

Серверная адаптация Flowseal/tg-ws-proxy 1.12.0 (MIT). Исходное ядро сохранено, оригинальные GUI и документация также оставлены. Ubuntu 22.04/24.04, systemd, Python venv.

## Установка
Распакуйте архив на Ubuntu, перейдите в каталог и выполните `sudo bash install.sh`. Требуется доступ к apt и PyPI. По умолчанию слушает только 127.0.0.1:1443; секрет генерируется один раз и сохраняется.

## Настройка
`sudoedit /etc/tg-ws-proxy-ubuntu/config.json` — JSON с host, port, secret и extra_args (список отдельных CLI аргументов). Для доступа с другого устройства можно изменить host на адрес интерфейса или 0.0.0.0 и разрешить порт только доверенным клиентам в firewall. Не открывайте порт без необходимости. После изменений: `sudo systemctl restart tg-ws-proxy-ubuntu`.

В Telegram добавьте MTProto прокси: адрес сервера, порт, секрет с префиксом dd. Для Fake TLS используйте extra_args: ["--fake-tls-domain", "example.com"] с подходящим доменом; ссылка ee выводится оригинальным ядром в логах. Логи содержат секрет — не публикуйте их.

## Управление
- `sudo systemctl status tg-ws-proxy-ubuntu`
- `sudo journalctl -u tg-ws-proxy-ubuntu -f`
- `sudo systemctl restart tg-ws-proxy-ubuntu`
- `sudo systemctl stop tg-ws-proxy-ubuntu`
- `sudo bash uninstall.sh` — удаляет сервис и программу, оставляет конфигурацию и системного пользователя.

Для полного списка аргументов: `/opt/tg-ws-proxy-ubuntu/venv/bin/python /opt/tg-ws-proxy-ubuntu/proxy/tg_ws_proxy.py --help`.

Оригинальная документация: docs/RU/README.linux.md. Лицензия: LICENSE.
