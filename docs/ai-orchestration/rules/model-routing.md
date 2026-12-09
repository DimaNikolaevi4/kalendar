# Model routing rules (утверждено владельцем 30.11.2026)

Источник истины для выбора модели в оркестраторе `E:\github\kalendar`.

## Правила

1. **Сложные задачи** (архитектура, разбор ошибок, планирование, длинная аргументация):
   - `cloudflare/gpt-oss-120b` — основная;
   - `cloudflare/gpt-oss-20b` — более дешёвая/быстрая альтернатива.
   - Обе модели reasoning (`low`/`medium`/`high`), tool calling подтверждён.
2. **Структурный вывод из текста/PDF**: `clairic` **напрямую через Cloudflare API**, не через OpenCode.
   - Модель `@cf/cloudflare/clairic` (или `clairic-flash`).
   - OpenCode не используем: это не chat-модель, а типизированная экстракция с confidence.
3. **Всё остальное** — на бесплатных моделях OpenCode (`opencode/*`), без дневной квоты нейронов.

## Почему именно так

| Канал | Плюс | Ограничение |
|---|---|---|
| OpenCode free | Нет дневной квоты; 10 моделей, включая `hy4-flash-free`, `flint-40b-free`, `deepseek-v4.1-flash-free`, `nemotron-3.5-super-vl-free` | «Limited time»; у части моделей удержание/обучение на данных; `beam-free` недоступна в РФ |
| Cloudflare `gpt-oss-*` | Zero-retention,最强的 reasoning, работает в РФ | Квота 10 000 нейронов/день: 120b покрывает ~9 % среднего дня, 20b ~16 % |
| Cloudflare `clairic` | Типизированные поля, confidence/PDF/vision, output не тарифицируется | Promo $0.10/1M input до 01.12.2026, затем $0.24; только прямой API |

Расчёт квоты: средний день за 24–30.11.2026 (МСК) — 3,11 млн input + 0,21 млн output/reasoning; квота 10 000 нейронов = $0.11.

## clairic: вызов напрямую (PowerShell 5.1)

Токен читается **только** из файла секретов `E:\github\secrets\ai.txt` (вне git, строка `cfut_...`), в git и отчёты не попадает.

```powershell
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$token = (Get-Content 'E:\github\secrets\ai.txt' | Where-Object { $_ -match '^cfut_' } | Select-Object -First 1).Trim()
$acc = '914c784ab306fa4f9e07e498b73913b3'
$body = @{
  model = 'clairic'
  state = 'Invoice INV-2291 from Northwind Supply, issued 2026-09-02, net 30. 4 pallets at $250.00 each, shipping $80.00.'
  fields = @{
    invoice_number = @{ type = 'text' }
    due_date = @{ type = 'date'; instructions = 'Issue date plus net payment days' }
    total = @{ type = 'number'; decimals = 2; unit = 'USD'; instructions = 'Amount due including shipping' }
  }
} | ConvertTo-Json -Depth 10
$r = Invoke-RestMethod -Method Post `
  -Uri "https://api.cloudflare.com/client/v4/accounts/$acc/ai/run/@cf/cloudflare/clairic" `
  -Headers @{ Authorization = "Bearer $token" } -ContentType 'application/json' -Body $body
$r.answers | ConvertTo-Json -Depth 5
```

Лимиты clairic: до 4 изображений и/или PDF по 4 MiB каждое (8 MiB суммарно), 65 536 токенов контекста; `usage.passes` показывает число проходов.

## Не использовать

- Paid-модели Cloudflare: `deepseek-v4-flash/pro`, `deepseek-v4.1-flash`, `kimi-k2.6`, `kimi-k2.7-code`, `inkling-2-small`, `glm-5.2/5.3/5.3-flash`.
- Модели с HTTP 410 (удалены): `@cf/meta/llama-3.1-8b-instruct`, `@cf/qwen/qwen3-30b-a3b-fp8`.
- `opencode/beam-free` — недоступна в России по условиям провайдера.

Связанные документы: `docs/cloudflare-workers-ai/README.md`, `README.md` раздел «ИИ-модели через Cloudflare API».
