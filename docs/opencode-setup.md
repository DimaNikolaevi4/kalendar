# OpenCode на машине: каналы, ключи, методика

Канон — репозиторий [opencode-setup](https://github.com/DimaNikolaevi4/opencode-setup)
(локально `E:\github\opencode-setup`). Здесь — короткая карта для остальных
репозиториев: что подключено, где ключи, куда смотреть за деталями.

## Пять каналов к моделям

| Канал | Провайдер в OpenCode | Что даёт | Ключ |
| :--- | :--- | :--- | :--- |
| Gemini через Cloudflare AI Gateway | `gemini-gw`, `gemini-gw2`, `gemini-gw3` | 3 ключа × 2 модели, ~3000 запросов/сутки, обход блокировки из РФ | `E:\github\secrets\gemini.txt` (строки 1/10/19) + токены шлюзов |
| Gemini нативно через AI Gateway | `gemini-native` | 2 модели на key1, прямой `generateContent`, надёжнее с инструментами | `local\key1.txt`, `local\token1.txt` |
| Cloudflare Workers AI | `cf-workers` | 10 000 нейронов/сутки, 5 моделей, без VPN | `E:\github\secrets\ai.txt` (`cfut_…`) + `CF_ACCOUNT_ID` |
| GigaChat (Сбер) | `gigachat` через локальный прокси | российский API, GigaChat-3 / GigaChat-2 | `E:\github\secrets\gigachat.txt` |
| OpenCode Go / Console | `opencode-go/*`, `opencode/*` | платные и бесплатные модели OpenCode | аккаунт OpenCode, `/connect` |

Текущее состояние (09.12.2026): модель по умолчанию —
`gemini-gw/google-ai-studio/gemini-flash-lite-latest`; fallback-плагин
`@azumag/opencode-rate-limit-fallback@2.1.1` с цепочкой из 6 звеньев
(три шлюза × две модели Gemini); `gigachat` подключён через
`http://127.0.0.1:18081/v1`.

## Правила выбора модели (важно для сессий с инструментами)

1. **Не переключать модель посреди сессии.** Gemini 3 требует, чтобы каждый
   прошлый вызов инструмента в отправляемой истории нёс `thoughtSignature`.
   История от другой модели таких подписей не имеет → `400 INVALID_ARGUMENT:
   Function call is missing a thought_signature`. Переходя на Gemini — начинать
   новую сессию.
2. Fallback-цепочку держать внутри Gemini (`gw → gw2 → gw3`): уход на другой
   провайдер ломает подписи при возврате.
3. Для Gemini-сессий с большим числом инструментов — `gemini-native/*`:
   прямой `generateContent` без OpenAI-трансляции.
4. `gemini-2.5-*` на этом шлюзе отдают 404 — только `gemini-flash-lite-latest`
   и `gemini-3.5-flash-lite`.
5. id провайдера Workers AI — **`cf-workers`**, не `cloudflare`: `cloudflare`
   занят встроенным провайдером OpenCode (он игнорирует `settings` и даёт
   `Authentication error`).

## Где что лежит

| Что | Где |
| :--- | :--- |
| Рабочая инструкция, быстрый старт | `E:\github\opencode-setup\README.md` |
| Gemini через шлюз (ключи, модели, fallback) | `opencode-setup\docs\gemini-via-gateway.md` |
| Cloudflare Workers AI (модели, квоты) | `opencode-setup\docs\cloudflare-workers-ai.md` |
| GigaChat (OAuth, прокси, ограничения) | `opencode-setup\docs\gigachat-sber.md` |
| OpenCode Go и Console | `opencode-setup\docs\opencode-go.md` |
| Восстановление на новой машине | `opencode-setup\docs\restore-new-machine.md` |
| Ошибки 401/429/503, TLS | `opencode-setup\docs\troubleshooting.md` |
| Журнал находок (симптом → причина) | `opencode-setup\docs\findings.md` |
| Фактический конфиг | `C:\Users\<user>\.config\opencode\opencode.json` |
| Секреты машины | `E:\github\secrets\` (вне git, см. `secrets\README.md`) |

Скрипты репозитория (PowerShell 5.1, запуск из корня репозитория):
`install.ps1`, `verify.ps1`, `test-fallback.ps1`, `update-plugin.ps1`,
`check-cloudflare.ps1`, `quota-check.ps1`, `check_gigachat.py`.

## Ключи: что где и почему

| Файл | Содержимое | Кто читает |
| :--- | :--- | :--- |
| `secrets\gemini.txt` | 3 ключа Gemini API (строки 1, 10, 19 — 0-based) | `local\secrets.txt` → `install.ps1` |
| `secrets\ai.txt` | токен Workers AI `cfut_…`, Account ID Cloudflare | конфиг `cf-workers`, `gptoss_news_post.py` в MAX |
| `secrets\gigachat.txt` | Client ID, Authorization Key (base64 id:secret), Scope | `local\gigachat.env` → прокси |
| `secrets\ftp-credentials.txt` | FTP хостинга | вручную |
| `opencode-setup\local\secrets.txt` | 7 полей для `install.ps1` (ключи + токены шлюзов + Account ID) | `install.ps1`, `verify.ps1` |
| `opencode-setup\local\key1-3.txt`, `token1-3.txt` | файлы для `{file:...}` (UTF-8 без BOM) | OpenCode |
| `opencode-setup\local\gigachat.env` | ключи GigaChat для прокси | `gigachat/proxy.mjs` |

Правила: ключи не попадают в git, посты, отчёты и переписку; в репозиториях —
только `local/` под `.gitignore`; в `opencode-setup` — ещё и `secrets.txt`.

## Как воспроизвести

Коротко (полностью — `docs/restore-new-machine.md`):

1. `git clone https://github.com/DimaNikolaevi4/opencode-setup.git E:\github\opencode-setup`
2. перенести `E:\github\secrets` (не через git), заполнить `local\secrets.txt`;
3. `install.ps1` → `verify.ps1` → при желании `install.ps1 -EnableFallback`;
4. Cloudflare: провайдер `cf-workers` уже в `templates\opencode.json.template`
   (рендерит `install.ps1`); для остальных каналов — блоки из
   `templates\opencode.example.jsonc`, проверка — `check-cloudflare.ps1`;
5. GigaChat: `local\gigachat.env` → `node gigachat\proxy.mjs` → `check_gigachat.py`;
6. OpenCode Go: `/connect` → OpenCode (учётная запись, из репозитория не переносится).

Проверено 09.12.2026 на этой машине: `verify.ps1` → `RESULT: OK`, три шлюза
отвечают 200; `check-cloudflare.ps1` → 5 из 5 моделей, HTTP 200; нативный
канал `gemini-native` выполнил цепочку из двух `shell` на обеих моделях;
`check_gigachat.py` → `RESULT: OK`; прокси GigaChat отвечает
на `/health`, `/v1/models`, `/v1/chat/completions` и стримит SSE; OpenCode
успешно выполнил запрос через `gigachat/GigaChat-3-Lightning`.

## Что изменилось 09.12.2026 (закрытые долги)

1. **`gemini-proxy` → `opencode-setup`.** Репозиторий переименован (история
   сохранена, старый URL перенаправляется), локальная папка тоже. Скрипты
   больше не содержат жёсткого пути `E:\github\gemini-proxy`.
2. **Ссылки на `Gemini.txt` исправлены.** Было: README ссылался на файл в корне
   машины. Стало: `E:\github\secrets\gemini.txt` (после переноса секретов) и
   `local/secrets.txt` внутри репозитория; номера строк 1/10/19 перепроверены.
3. **GigaChat добавлен как рабочий канал**, а не заметка: OAuth, прокси с
   обновлением токена, проверка, документация, провайдер в конфиге.
4. **OpenCode Go описан** (`docs/opencode-go.md`): подписка, префиксы
   `opencode-go/*` и `opencode/*`, лимиты, почему не воспроизводится копией папки.
5. **`Veronika`.** Из публичного репозитория удалён дамп сессии OpenCode
   `призентация/ses_*.json` (7,4 МБ); файл остаётся в истории git и
   восстанавливается при необходимости. В `.gitignore` добавлено `ses_*.json`.
6. **`MAX\local`.** Это рабочий каталог канала (gitignored), к настройке
   OpenCode не относится. Полезное там: `tokens.json`, `cf_config.json`,
   `post_cron.hosting.*`, `catden-v1-schedule.json`; остальное — одноразовые
   пробы и дампы. Чистка не делалась: риск задеть рабочее выше пользы.
7. **`cloudflare` → `cf-workers`.** `cloudflare` — id встроенного провайдера
   OpenCode: он перекрывает наш блок, игнорирует `settings` и отвечает
   `Authentication error` при рабочем токене. Проверено на 2.4.6: тот же
   конфиг под id `cf-workers` отвечает `pong`. Затронуты шаблоны, `verify.ps1`,
   `check-cloudflare.ps1`, README и документация.
8. **`gemini-native`.** Добавлен нативный канал Google (`package:
   @opencode/ai/providers/google`, baseURL `…/google-ai-studio/v1beta` через AI
   Gateway) — тот же ключ key1, но без compat-слоя. Разобран `thought_signature`:
   OpenAI-совместимый эндпоинт отдаёт его в
   `tool_calls[].extra_content.google.thought_signature`, а Google требует его на
   каждом прошлом вызове инструмента; иначе `400 INVALID_ARGUMENT`. Ошибка
   возникает при смешанной истории (модель переключили посреди сессии) — в
   чистой Gemini-сессии подписи сохраняются и через `gemini-gw*`.
9. **Два разных аккаунта Cloudflare.** AI Gateway — `43b8d91b…`, Workers AI —
   `07277dbc…`; в `local\secrets.txt` это `ACCOUNT_ID` и `CF_ACCOUNT_ID`.
   Смешивать нельзя: чужой аккаунт даёт 401/403.

## Связь с другими репозиториями

- **MAX** использует тот же аккаунт Cloudflare: `roles/blogger/tools/gptoss_news_post.py`
  (модель `@cf/openai/gpt-oss-120b`, ключ `E:\github\secrets\ai.txt`). Квота
  нейронов общая с OpenCode.
- **kalendar** хранит правила маршрутизации моделей:
  `docs/ai-orchestration/rules/model-routing.md`.
- API MAX (`platform-api2.max.ru`) требует тот же русский корневой сертификат,
  что и GigaChat; бандл лежит в `opencode-setup\certs\russian_ca_bundle.pem`.
