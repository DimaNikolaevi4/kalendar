# 06. VK-зеркало ainow: перенос автопостинга на хостинг

> Задача для ИИ-агента на другой машине. Цель — перенести уже работающее локальное
> текстовое зеркало `ainow → VK` на хостинг Beget так, чтобы оно работало без
> включённого OpenCode, **на существующих окнах крона** (как Telegram-зеркало).
> Дата постановки: 24.12.2026. Источник задачи: владелец (`source: owner`).

## 1. Что уже сделано (не переделывать)

- VK-сообщество: **AI**, `group_id = 244506301`, `https://vk.ru/club244506301`.
- Ключ сообщества лежит локально на машине-источнике в
  `E:\github\MAX\local\vk.json` (`{"ainow": {"token": "..."}}`); в git его нет.
  На хостинге токен должен лежать вне webroot:
  **`/0s3/blogger-data/vk_ainow_token.txt`** (только токен, без JSON).
- В VK уже опубликованы:
  - `/wall-244506301_2` (`mid.ffffba0066fb9aa301a2a3bd1b1906a0`, 23.12.2026) —
    первый пост, опубликован вручную; вручную же поправлен CTA (две ссылки);
  - `/wall-244506301_3` (`mid.ffffba0066fb9aa301a2a634b9a00e7f`, 24.12.2026) —
    первый пост, опубликованный автоматом (plain text).
  Эти два `mid` уже зеркалированы — повторно их публиковать нельзя.

### Проверенные ограничения VK API (24.12.2026)

- Ключ сообщества **умеет `wall.post` только текстом** при
  `owner_id = -244506301`, `from_group = 1`, `signed = 0`, `v = 5.199`.
  При неверном `owner_id` (например, положительном) VK отвечает
  `214: method is unavailable with group auth` — это не FLOOD.
- `wall.post` **не разбирает HTML-теги**: `<b>`, `<a href>` остаются в записи
  буквально. Поэтому автотекст — только **plain text**; ссылки в CTA — обычные
  URL, VK сам делает их кликабельными:
  `Подписывайтесь на AI во ВКонтакте: https://vk.ru/club244506301 и на AI в MAX: https://max.ru/channel_ainow — <фраза>`.
- Картинки в автозеркале не нужны (решение владельца: «чисто текст на автопилоте»).
  `photos.getWallUploadServer`/`saveWallPhoto`/`wall.edit`/`wall.get` ключу
  сообщества недоступны (`27: method is unavailable with group auth`).
- Лимит длины VK больше лимита MAX (4000), но итоговый текст проверять; при
  превышении — ошибка/пропуск, не обрезка.
- Ключ сообщества и права: `wall`, `photos`, `manage`, `messages`, `docs`, `stories`.
  В запросах: `POST https://api.vk.ru/method/<method>`, `Authorization: Bearer <token>`,
  `v=5.199`. Токен не логировать.

## 2. Референс реализации (в репозитории MAX)

Локальная рабочая версия (Python, только как эталон логики):

- `E:\github\MAX\roles\blogger\tools\vk_mirror_sync.py` — свежие посты + бэкафилл;
- `E:\github\MAX\roles\blogger\tools\vk_mirror.py` — VK API, состояние, формат;
- `E:\github\MAX\shared\vk_format.py` — проверки текста;
- `E:\github\MAX\roles\blogger\config\vk-mirror.json` — канал `ainow`, метки CTA,
  `community_url`, `group_id`, `since` (`2026-12-24T00:00:00+03:00`);
- `E:\github\MAX\docs\methodology\vk-mirror.md` — методика и все решения владельца;
- `E:\github\MAX\tests\test_vk_format.py` — тесты адаптера.

Поведение, которое нужно повторить на PHP:

1. **Источник** — не файлы репозитория, а опубликованные сообщения MAX:
   `GET https://platform-api2.max.ru/messages?chat_id=<ainow>&count=100` с
   пагинацией `from=<oldest_ts - 1>`; `body.mid`, `body.text`, `timestamp` (мс).
   Токен MAX — тот же, что у Telegram-зеркала (`na100_config()['token_file']`,
   `/0s3/blogger-data/na100_token.txt`). Для свежих хуков можно передавать `mid`
   из уже опубликованного поста MAX (как `tgmPublish`), а для бэкафилла — листать
   сообщения канала (как `tg_mirror_backfill.php`).
2. **Свежие посты:** все сообщения с `timestamp >= since` (2026-12-24 00:00 МСК),
   которых нет в `mirrors`/`skipped`; публиковать по одному в хронологическом
   порядке. Основной путь — синхронный вызов после успешной публикации в MAX
   (см. §3), плюс безопасный fallback-опрос в существующем окне, если удобно.
3. **Старые посты:** **один в день**, самый старый из ещё не зеркалированных
   (`timestamp < since`, нет в `mirrors`/`skipped`). При отказе (пустой текст,
   `forbidden_orgs`, слишком длинный) — записать `mid` в `skipped` и попробовать
   следующего кандидата, максимум 5 попыток за запуск, чтобы очередь не вставала.
   Транзиентные ошибки VK/сети — не в `skipped`, повтор на следующий день.
4. **Формат текста:** взять `body.text` из MAX (plain text), вырезать строку CTA
   `Подписывайтесь на ...` (фразу после `—`/`-` сохранить), сжать 3+ переводов
   строки до двух, в конце добавить plain-text CTA с двумя URL (см. §1). Если
   исходной фразы нет — дефолт `про ИИ-инструменты и агентов для работы`.
   HTML не экранировать и не генерировать теги — только обычный текст;
   проверить отсутствие `<b>`, `<a `, `**`, длины > 20000 (лучше 4000–5000).
5. **Гейт `forbidden_orgs`** — fail-closed на хостинге (механизмы
   `na100_load_patterns` / `na100_match_patterns` уже есть в
   `roles/blogger/hosting/na100_validator.php`/`morning_prepare.php`); при
   совпадении — не публиковать, `skipped[reason=forbidden]`.
6. **Идемпотентность:** ключ состояния — `mid` MAX. Перед `wall.post` проверять
   `mirrors[mid]`; писать состояние атомарно с `LOCK_EX` (как
   `tgmSaveState`/`mp_atomic`). `guid = substr(hash('sha256', "vk-mirror:ainow:$mid"), 0, 32)`.
   `wall.post` возвращает `post_id`; URL: `https://vk.ru/wall-244506301_<post_id>`.
   После успеха в `mirrors[mid]`: `vk_post_id`, `vk_owner_id: -244506301`,
   `vk_url`, `mode: fresh|backfill`, `published_at`, `hash`. Лог — в
   `/0s3/blogger-data/vk-mirror-<дата>-<kind>.txt` (или общий лог, решай по
   стилю хостинга), в логе не должно быть токена.
7. **Ошибки VK:** `6`/`9` — backoff; `214`/`27` с `group auth` — не повторять
   вслепую, писать `FAIL`; сбой VK **никогда не должен ломать публикацию в MAX
   и Telegram** (вызов в `try/catch`).

## 3. Что сделать на хостинге (существующие окна, новых cron не создавать)

Хостинг Beget, аккаунт `mitiba`:

- боевые скрипты: `/home/m/mitiba/0s3/blogger-cron/` (= зеркало
  `E:\github\MAX\roles\blogger\hosting/`);
- данные/секреты: `/home/m/mitiba/0s3/blogger-data/` (вне webroot);
- PHP 8.3: `/usr/local/bin/php8.3`;
- текущие окна (МСК): 07:00 `morning_publish.php --channel ainow`;
  12:00 `post_cron.php`; 19:30 `post_cron.php`; 16:00 `tg_mirror_backfill.php`
  (1 старый пост/день); 02:00 `stats_cron.php` и т.д. Новые cron-записи **не
  добавлять**.

План правок (минимальными патчами, с бэкапом remote-файлов
`*.backup-YYYY-MM-DD.php` и сверкой sha256, правила — в
`roles/blogger/hosting/README.md`):

1. Добавить `roles/blogger/hosting/vk_mirror_lib.php` (или `vk_mirror.php`):
   константы канала `ainow` (`VK_GROUP_ID=244506301`, URL, метки CTA, `since`),
   чтение токена из `$dataDir . '/vk_ainow_token.txt'`, API-обёртку VK, чтение
   MAX-сообщений, сборку plain-text CTA, состояние, `vkmPublish($sourceMid,
   $dataDir, $kind)` по аналогии с `tgmPublish`.
2. Добавить `roles/blogger/hosting/vk_mirror_backfill.php` (DRY по умолчанию,
   `--run`/`--dry`, `--mid=...` при необходимости) — выбор одного старого поста
   и вызов `vkmPublish(..., 'backfill')`.
3. **Свежие посты — в существующие хуки (как TG):**
   - `post_cron.php`: в блоке успешной публикации `ainow` рядом с
     `tgmPublish(...)` (сейчас ~строки 364–372) добавить `vkmPublish($mid,
     $dataDir, 'fresh')` в `try/catch` с записью `WARN vk-mirror` в лог.
   - `morning_publish.php`: в блоке `if ($channel === 'ainow')` рядом с
     `tgmPublish(...)` (сейчас ~строки 250–258) добавить такой же вызов
     `vkmPublish($mid, ..., 'fresh')`; так покрываются утренний выпуск 07:00 и
     дневной Deep Dive (`--label noon`), которые идут через этот скрипт.
   - Проверить, что нет двойного вызова (например, `morning_publish` не должен
     зеркалироваться ещё и из `post_cron.php`).
4. **Старые посты — в существующее окно 16:00, без нового cron:**
   `tg_mirror_backfill.php` запускается по cron в 16:00 и имеет ранние `exit`
   (в т.ч. `exit(0)` при отсутствии кандидатов TG). Нельзя просто дописать вызов
   в конец файла после этих exit. Сделать либо:
   - вызов VK-бэкафилла в начале/в общем `try` до ранних exit (например,
     `require_once vk_mirror_backfill.php` + вызов функции `vkmBackfillRun(...)`
     сразу после загрузки конфига, до TG-логики; `--dry` пробрасывать), или
   - встроить VK-вызов в обработчик окна 16:00, который гарантированно
     выполняется до `exit` TG-скрипта.
   Главное: в сутки публикуется не более одного старого поста в VK, даже если
   TG-бэкафилл в этот день сделал `exit`. Идемпотентность по состоянию.
5. Положить токен в `/0s3/blogger-data/vk_ainow_token.txt` (chmod 600, вне
   git; способ передачи токена с машины-источника согласовать с владельцем —
   в репозитории его нет). Если токена нет/пуст — VK-мирроринг тихо
   пропускается с `WARN`, MAX и TG работают.
6. **Состояние на хостинге:** `/0s3/blogger-data/vk-mirror-state.json`
   (или `/0s3/blogger-data/state/vk-mirror-state.json` — зафиксировать путь в
   lib и README). Обязательно засидить уже опубликованные посты, чтобыfresh/
   backfill не задублировали их:
   - `mirrors["mid.ffffba0066fb9aa301a2a3bd1b1906a0"]` → `vk_post_id: 2`,
     `vk_owner_id: -244506301`, `vk_url: https://vk.ru/wall-244506301_2`,
     `mode: manual`;
   - `mirrors["mid.ffffba0066fb9aa301a2a634b9a00e7f"]` → `vk_post_id: 3`,
     `vk_url: https://vk.ru/wall-244506301_3`, `mode: fresh`.
   `skipped: {}`. Если состояние скопировать нельзя, при первом запуске
   добавить эти два `mid` в seed-код/инициализацию состояния (не в `skipped`).
7. Обновить документацию: `E:\github\MAX\docs\methodology\vk-mirror.md`,
   `roles/blogger/hosting/README.md` (состав, расписание, состояние), при
   необходимости `docs\scheduled-tasks.md`. Деплой и сверка — по правилам
   `roles/blogger/hosting/README.md` (`sync_check.py` / FTP из
   `E:/github/cross-autoposting/local/ftp-creds.json`; на машине-источнике
   этого файла не было, SSH-пароль из `Documents/1.txt` не проходил — на
   другой машине доступы должны быть; если нет — использовать панель Beget).
8. **Локальные автоматизации OpenCode на машине-источнике удалены** (не нужно
   ничего отключать/переносить в коде OpenCode). Новый автопилот — только
   хостинговый.

## 4. Проверка после деплоя (критерии приёмки)

- В `post_cron.php`/`morning_publish.php` при публикации в `ainow` уходит
  текстовый VK-пост с plain-text CTA из двух URL; ошибка VK не ломает MAX/TG.
- `tg_mirror_backfill.php` в окне 16:00 (или существующий обработчик этого
  окна) публикует не более 1 старого поста в VK в сутки; при отсутствии
  кандидатов — без ошибок.
- Повторный запуск с тем же `mid` не создаёт дубль (проверка `mirrors`).
- Уже опубликованные `/wall-244506301_2` и `/wall-244506301_3` не дублируются.
- Текст без HTML-тегов; в CTA две рабочие ссылки:
  `https://vk.ru/club244506301` и `https://max.ru/channel_ainow`.
- Токен не в git, не в логах; файл на хостинге с правами 600.
- Новых cron-записей не добавлено.

## 5. Доступы и ограничения машины-источника (для справки)

- `sync_check.py` ждёт `E:/github/cross-autoposting/local/ftp-creds.json`
  (`host`, `login`, `password`) — на машине-источнике файла не было.
- `local/beget_ssh_check.py` использует `C:\Users\Бардаковы\Documents\1.txt`
  против `narnia.beget.com`, пользователь `mitiba`; на машине-источнике
  авторизация не прошла (`Authentication failed`).
- В папке `roles/blogger/hosting/` лежат боевые копии; править локальную копию
  и деплоить минимальными патчами, перед загрузкой делать бэкап удалённого
  файла.
