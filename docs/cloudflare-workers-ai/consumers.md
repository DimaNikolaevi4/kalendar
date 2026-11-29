# Потребители Workers AI — что проверять при еженедельном срезе

Файл ведётся вручную. Еженедельная автоматизация сверяет `limits.md` и
`changes.jsonl` **с этим списком**, а не просто констатирует изменения.
При кардинальном изменении пишет сигнал в `alerts.md` (см. ниже).

## MAX — утренний выпуск ainow

| Роль | Модель | Где зафиксировано |
| :--- | :--- | :--- |
| Основной писатель | `@cf/openai/gpt-oss-120b` | `E:\github\MAX\deploy\na100_config.php`, ключ `cloudflare_model` |
| Перевод en→ru (основной) | `@cf/meta/m2m100-1.2b` | там же, `cloudflare_translation_model` |
| Перевод, fallback 1 | `@cf/meta/llama-3.1-8b-instruct-fast` | там же, `cloudflare_translate_model` |
| Перевод, fallback 2 | `@cf/meta/llama-3.3-70b-instruct-fp8-fast` | там же, `cloudflare_translate_fallback2_model` |

Дополнительно:

- методика конвейера — `E:\github\MAX\local\na100-hosting-methodology.md`,
  разбор этапов — `E:\github\MAX\local\pipeline-walkthrough.md`;
- список доступных/недоступных моделей по факту вызовов —
  `E:\github\MAX\local\cf-candidates.txt`;
- таймауты, special-case для qwen3.8, лимит `max_tokens` —
  `E:\github\MAX\deploy\morning_prepare.php`, функция `mp_call_model`.

Недоступны на текущем аккаунте (410): `deepseek-r1-distill-qwen-32b`,
`deepseek-v4-flash-0731`, `qwen3-30b-a3b-fp8`, `llama-3.1-8b-instruct-fp8`,
`kimi-k2.6` — в конфигах не используются.

## Что считать кардинальным изменением

- одна из моделей вышла в список «require a paid billing method» или исчезла из прайса;
- дневная квота нейронов уменьшилась либо цена за 1 000 нейронов выросла;
- вырос/упал rate limit для Text Generation или Translation;
- у m2m100 изменились параметры или он перестал поддерживать Batch API.

При любом из этих случаев — запись в `alerts.md` и доклад владельцу.
Правки в `E:\github\MAX` и на хостинге **только по прямой команде владельца**;
автоматизация их не делает.
