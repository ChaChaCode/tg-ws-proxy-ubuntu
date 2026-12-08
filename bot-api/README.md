# Bot API через tg-ws-proxy-ubuntu

Этот дополнительный компонент предоставляет обычный HTTP Bot API, а к Telegram подключается через MTProto-прокси проекта:

```text
aiogram / Telegraf / ваш backend
    → http://127.0.0.1:8081/bot<TOKEN>/<method>
    → Telegram Bot API Server + TDLib
    → локальный tg-ws-proxy-ubuntu
    → WebSocket / резервный транспорт
    → Telegram
```

Разработчикам подключаемых ботов достаточно собственного bot-токена и адреса API. Владелец шлюза один раз получает `api_id` и `api_hash` на https://my.telegram.org/apps. Они нужны официальному Bot API Server; сам MTProto-прокси работает без них.

## Установка на Ubuntu

1. Установите основной сервис командой `sudo bash install.sh` из корня проекта.
2. Установите Docker Engine для вашей Ubuntu и проверьте `sudo docker info`.
3. Выполните `sudo bash install-bot-api.sh`. Если образ ещё не собран, установщик соберёт его из закреплённого исходного кода. Это требует времени, свободного диска и памяти для компилятора C++.
4. Заполните `sudoedit /etc/tg-ws-proxy-ubuntu/bot-api.env`:

   ```dotenv
   TELEGRAM_API_ID=ваш_числовой_api_id
   TELEGRAM_API_HASH=ваш_api_hash
   ```

   Значения записываются без кавычек. Файл принадлежит root и имеет права 600. Не добавляйте его в Git.

5. Повторите `sudo bash install-bot-api.sh`.

При отсутствии ключей установщик завершится с кодом 2, не запуская новый сервис. Успешный запуск HTTP-слушателя ещё не подтверждает авторизацию конкретного бота: проверьте `getMe` со своим токеном.

Сервис `tg-ws-bot-api` запускает контейнер от UID/GID пользователя `tgwsproxy`, с read-only файловой системой, отдельными постоянными данными и временным каталогом. Адрес, порт и секрет MTProto берутся из `/etc/tg-ws-proxy-ubuntu/config.json`; дублировать их не требуется. После изменения этого конфига перезапустите оба сервиса. Перезапуск основного сервиса распространяется на Bot API через systemd.

Bot API слушает только **127.0.0.1:8081**. Он не меняет маршруты остальных приложений сервера. Для нескольких ботов используется один сервис с разными токенами.

## Подключение aiogram 3

```python
import asyncio
import os
from aiogram import Bot
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer

async def main():
    session = AiohttpSession(
        api=TelegramAPIServer.from_base("http://127.0.0.1:8081")
    )
    async with Bot(token=os.environ["BOT_TOKEN"], session=session) as bot:
        print((await bot.get_me()).username)

asyncio.run(main())
```

Настройка адреса сервера описана в [документации aiogram](https://docs.aiogram.dev/en/latest/api/session/custom_server.html). Шлюз запускается без `--local`, поэтому используется обычная передача файлов через HTTP, а не локальные пути файловой системы Bot API Server.

## Подключение Node.js

```javascript
const base = 'http://127.0.0.1:8081';
const token = process.env.BOT_TOKEN;
const response = await fetch(`${base}/bot${token}/getMe`, {
  signal: AbortSignal.timeout(60000),
});
const result = await response.json();
if (!result.ok) throw new Error(`Telegram API error ${result.error_code}`);
console.log(result.result.username);
```

При настройке библиотеки для ботов замените её API base URL на адрес шлюза. Адрес файлов: `http://127.0.0.1:8081/file/bot<TOKEN>/<file_path>`. Polling, загрузка файлов и обычные методы обслуживаются официальным Bot API Server. Не запускайте несколько `getUpdates` для одного токена одновременно.

## Разработка с другой машины

Оставьте HTTP-вход закрытым снаружи и создайте SSH-туннель:

```bash
ssh -N -L 8081:127.0.0.1:8081 user@SERVER_IP
```

Теперь `http://127.0.0.1:8081` на машине разработчика ведёт на серверный шлюз. Для публичного HTTPS endpoint нужен отдельный TLS reverse proxy и ограничение доступа; установщик его автоматически не публикует. Секреты и bot-токены не должны попадать в access-логи.

## Перенос работающего бота

Официальная [процедура миграции](https://github.com/tdlib/telegram-bot-api#moving-a-bot-to-a-local-server) требует вызвать `logOut` у прежнего Bot API Server перед переключением. После выхода из облачного сервера возврат к облачному API ограничен на 10 минут. Планируйте перенос до изменения рабочего polling/webhook.

1. Подготовьте шлюз и проверьте маршрут и конфигурацию.
2. Остановите прежний polling-процесс, сохраните его offset и настройки webhook.
3. Выполните `logOut` у прежнего API.
4. Укажите адрес нового шлюза в приложении и проверьте `getMe`.
5. Запустите один polling-процесс или настройте webhook на новом сервере. Не используйте `drop_pending_updates=true`, если нужно сохранить ожидающие обновления.

Файл состояния и сессии сервера находятся в `/var/lib/tg-ws-proxy-ubuntu/bot-api`. При обычной переустановке и удалении программы они сохраняются. Резервные копии этого каталога должны быть приватными.

## Проверки и исходники

Bot API Server: `tdlib/telegram-bot-api`, коммит `5df614c91dab8662cfbb24a501ec89949fdcfebb`, TDLib `f10611ee1f03f91ddae8185483a1ccfd3d664668`. Оба проекта лицензированы по Boost Software License; лицензии включены в Docker-образ. Патч `patch_upstream.py` добавляет обязательную настройку MTProto-прокси в TDLib и отключает сеть до его включения. При ошибке настройки авторизация прекращается.

Сборка и изолированная проверка маршрута без реальных Telegram-ключей:

```bash
docker build -f bot-api/Dockerfile -t tg-ws-proxy-ubuntu-bot-api:1 .
docker run --rm --network none --entrypoint python3 \
  --mount type=bind,source="$PWD/bot-api/check_route.py",target=/check_route.py,readonly \
  tg-ws-proxy-ubuntu-bot-api:1 /check_route.py
```

Проверка отправляет HTTP `getMe` с фиктивным токеном, принимает MTProto handshake на локальном тестовом прокси и проверяет его шифрование заданным секретом. Это проверка маршрутизации, а не успешной авторизации бота. Реальную авторизацию и доставку обновлений нужно проверять отдельно после настройки ключей.
