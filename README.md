# tg-ws-proxy-ubuntu

MTProto-прокси для **Ubuntu Server 22.04, 24.04 и 26.04**, который передаёт соединения Telegram через WebSocket и резервные транспорты. Работает без графического интерфейса как systemd-сервис, от отдельного системного пользователя, с зависимостями в Python venv.

Серверная сборка основана на ядре [Flowseal/tg-ws-proxy](https://github.com/Flowseal/tg-ws-proxy) 1.12.0, лицензия MIT. Этот репозиторий предназначен для установки на Ubuntu VPS.

Схема подключения: **Telegram на устройстве → ваш VPS в России → серверы Telegram**. Российский исходящий адрес обеспечивает размещение VPS в России; программа не выбирает страну размещения автоматически. Прокси использует прямой WebSocket и резервные транспорты, включая сторонние Cloudflare-прокси. Доступность зависит от сети VPS, Telegram и резервных маршрутов; непрерывная работа при любых блокировках не гарантируется. Если нужны только прямые подключения с VPS, добавьте `--no-cfproxy` в `extra_args` (это отключит резерв через Cloudflare).

## Установка
Требуется Ubuntu Server 22.04/24.04/26.04, доступ `sudo`, а также доступ к репозиториям apt и PyPI. Для российского исходящего IP используйте VPS в России.

Скачайте архив `tg-ws-proxy-ubuntu.zip` из [GitHub Releases](https://github.com/ChaChaCode/tg-ws-proxy-ubuntu/releases), распакуйте его и запустите:

```bash
cd tg-ws-proxy-ubuntu
sudo bash install.sh
```

Либо установите из репозитория, если Git уже установлен:

```bash
git clone https://github.com/ChaChaCode/tg-ws-proxy-ubuntu.git
cd tg-ws-proxy-ubuntu
sudo bash install.sh
```

Установщик размещает программу в `/opt/tg-ws-proxy-ubuntu`, создаёт пользователя `tgwsproxy` и включает автозапуск systemd-сервиса `tg-ws-proxy-ubuntu`. По умолчанию прокси слушает только `127.0.0.1:1443`; секрет генерируется один раз и сохраняется в `/etc/tg-ws-proxy-ubuntu/config.json`.

## Настройка
`sudoedit /etc/tg-ws-proxy-ubuntu/config.json` — JSON с host, port, secret и extra_args (список отдельных CLI аргументов). Для доступа с другого устройства можно изменить host на адрес интерфейса или 0.0.0.0 и разрешить порт только доверенным клиентам в firewall. Не открывайте порт без необходимости. После изменений: `sudo systemctl restart tg-ws-proxy-ubuntu`.

В Telegram добавьте MTProto прокси: адрес сервера, порт, секрет с префиксом dd. Для Fake TLS используйте extra_args: ["--fake-tls-domain", "example.com"] с подходящим доменом; ссылка ee выводится оригинальным ядром в логах. Логи содержат секрет — не публикуйте их.

Для подключения к российскому VPS с другого устройства:

1. В конфигурации задайте `"host": "0.0.0.0"`, сохранив сгенерированный `secret` и выбранный `port`.
2. Разрешите входящий TCP-порт (по умолчанию 1443) в firewall Ubuntu и панели провайдера. Например, при включённом UFW: `sudo ufw allow from CLIENT_IP to any port 1443 proto tcp`, где `CLIENT_IP` — внешний IP вашего устройства. Правило нужно обновлять при смене IP клиента.
3. Перезапустите сервис: `sudo systemctl restart tg-ws-proxy-ubuntu`.
4. В Telegram используйте **публичный IP VPS**, порт 1443 и `dd` + значение `secret`. Адрес `0.0.0.0` служит для прослушивания и не подходит как адрес прокси в Telegram. За NAT адрес из ссылки в журнале также может быть внутренним — замените его публичным IP VPS.

Сервис автоматически запускается после перезагрузки и перезапускается при аварийном завершении процесса. Это не проверка доступности Telegram: успешный статус systemd подтверждает работу процесса, а соединение проверяется из Telegram на клиентском устройстве.

## Управление
- `sudo systemctl status tg-ws-proxy-ubuntu`
- `sudo journalctl -u tg-ws-proxy-ubuntu -f`
- `sudo systemctl restart tg-ws-proxy-ubuntu`
- `sudo systemctl stop tg-ws-proxy-ubuntu`
- `sudo bash uninstall.sh` — удаляет сервис и программу, оставляет конфигурацию и системного пользователя.

Для полного списка аргументов: `/opt/tg-ws-proxy-ubuntu/venv/bin/python /opt/tg-ws-proxy-ubuntu/proxy/tg_ws_proxy.py --help`.

## Обновление

Распакуйте новую версию в отдельный каталог и снова выполните `sudo bash install.sh` из этого каталога. Установщик обновит программу и зависимости, сохранит существующий конфиг с секретом и перезапустит сервис. При установке из Git сначала выполните `git pull --ff-only` в каталоге репозитория.

Лицензия и авторство исходного проекта сохранены в [LICENSE](LICENSE).

## Проверка и публикация

Локальная проверка на Ubuntu:

```bash
sudo apt-get install -y python3-venv python3-tk
python3 -m venv .venv
.venv/bin/pip install -r ubuntu/requirements-dev.txt
PYTHONPATH=. .venv/bin/python -m pytest -q
.venv/bin/ruff check proxy utils ubuntu
```

GitHub Actions проверяет Ubuntu 22.04 и 24.04, включая установку, TCP-слушатель, повторную установку с сохранением секрета и удаление сервиса. `.github/scripts/test-install.sh` предназначен только для чистого временного CI-сервера: он устанавливает и удаляет программу.

После отправки проверенного коммита публикация нового тега `v*` запускает release workflow. После успешных проверок он создаёт GitHub Release с архивом `tg-ws-proxy-ubuntu.zip` и файлом `SHA256SUMS`.
