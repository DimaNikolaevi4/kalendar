# Cloudflare Workers AI — лимиты и доступные модели

Срез на **2026-12-21** (UTC 2026-12-21T07:22:16+00:00). Генерируется скриптом `bin/cloudflare_limits.py`; руками этот файл править не нужно.

## 1. Что даёт бесплатный план

| Параметр | Значение |
| :--- | :--- |
| Дневная квота нейронов | 10000 |
| Сброс квоты | 00:00 UTC |
| Цена сверх квоты | $0.011 за 1 000 нейронов |
| Всего моделей в прайсе | 76 |
| Из них требуют Paid | 10 |

Практическое правило: **все модели, кроме перечисленных в разделе 3, доступны на бесплатном плане** в пределах дневной квоты нейронов. Отдельного списка «бесплатных моделей» у Cloudflare нет — бесплатен дневной бюджет нейронов.

## 2. Самые экономные LLM (прикидка запросов в день)

Оценка для сценария 500 входных / 200 выходных токенов на запрос при квоте 10000 нейронов/день. Реальный расход зависит от длины ответа.

| Модель | Нейронов/запрос | ≈ запросов/день |
| :--- | ---: | ---: |
| `@cf/ibm-granite/granite-4.0-h-micro` | 2,802.6 | 3,568 |
| `@cf/meta/llama-3.2-1b-instruct` | 4,878.9 | 2,049 |
| `@cf/daily-co/phonellm-mini-alpha-2` | 7,091.1 | 1,410 |
| `@cf/meta/llama-3.2-3b-instruct` | 8,407.5 | 1,189 |
| `@cf/qwen/qwen3-30b-a3b-fp8` | 8,407.5 | 1,189 |
| `@cf/mistral/mistral-7b-instruct-v0.1` | 8,460.0 | 1,182 |
| `@cf/meta/llama-3.1-8b-instruct-fp8-fast` | 9,033.1 | 1,107 |
| `@cf/google/gemma-4-26b-a4b-it` | 10,000.1 | 999 |
| `@cf/zai-org/glm-4.7-flash` | 10,030.0 | 997 |
| `@cf/meta/llama-3-8b-instruct-awq` | 10,423.5 | 959 |
| `@cf/meta/llama-3.1-8b-instruct-awq` | 10,423.5 | 959 |
| `@cf/meta/llama-3.1-8b-instruct-fp8` | 12,114.6 | 825 |

## 3. Модели, требующие Workers Paid или предоплаченных AI Gateway кредитов

| Модель | Категория |
| :--- | :--- |
| `@cf/deepseek-ai/deepseek-v4-flash-0731` | LLM |
| `@cf/deepseek-ai/deepseek-v4-pro-0813` | LLM |
| `@cf/deepseek-ai/deepseek-v4.1-flash-1017` | LLM |
| `@cf/deepseek-ai/deepseek-v4.1-flash-1214` | LLM |
| `@cf/moonshotai/kimi-k2.6` | LLM |
| `@cf/moonshotai/kimi-k2.7-code` | LLM |
| `@cf/thinkingmachines/inkling-2-small` | LLM |
| `@cf/zai-org/glm-5.2` | LLM |
| `@cf/zai-org/glm-5.3` | LLM |
| `@cf/zai-org/glm-5.3-flash` | LLM |

## 4. Rate limits (запросов в минуту)

| Тип задачи | Лимит по умолчанию | Исключения |
| :--- | ---: | :--- |
| Automatic Speech Recognition | 720 | — |
| Image Classification | 3000 | — |
| Image-to-Text | 720 | — |
| Object Detection | 3000 | — |
| Summarization | 1500 | — |
| System One | 500 (for the System One models: [@cf/cloudflare/clef](/workers-ai/models/clef/), [@cf/cloudflare/clef-2](/workers-ai/models/clef-2/), [@cf/cloudflare/clef-flash](/workers-ai/models/clef-flash/), [@cf/cloudflare/clef-omni](/workers-ai/models/clef-omni/), [@cf/cloudflare/clairic](/workers-ai/models/clairic/), and [@cf/cloudflare/clairic-flash](/workers-ai/models/clairic-flash/)) | — |
| Text Classification | 2000 | — |
| Text Embeddings | 3000 | `@cf/baai/bge-large-en-v1.5` — 1500 |
| Text Generation | 300 (unless the model requires the Workers Paid plan) | — |
| Text-to-Image | 720 | `@cf/runwayml/stable-diffusion-v1-5-img2img` — 1500 |
| Translation | 720 | — |

Для моделей из раздела 3: Standard Workers AI billing — 20 rpm; Prepaid AI Gateway credits — 50 rpm.

Инференс через Wrangler в локальном режиме тоже считается. Сброс дневных лимитов — 00:00 UTC.

## 5. Все модели из прайса

| Модель | Категория | Нейронов за 1M input | Нейронов за 1M output | ≈ запросов/день (500/200) | Доступно на Free |
| :--- | :--- | ---: | ---: | ---: | :--- |
| `@cf/baai/bge-base-en-v1.5` | Embeddings | 6058 | — | — | да |
| `@cf/baai/bge-large-en-v1.5` | Embeddings | 18582 | — | — | да |
| `@cf/baai/bge-m3` | Embeddings | 1075 | — | — | да |
| `@cf/baai/bge-small-en-v1.5` | Embeddings | 1841 | — | — | да |
| `@cf/google/embeddinggemma-2` | Embeddings | 154 | — | — | да |
| `@cf/pfnet/plamo-embedding-1b` | Embeddings | 1689 | — | — | да |
| `@cf/qwen/qwen3-embedding-0.6b` | Embeddings | 1075 | — | — | да |
| `@cf/aisingapore/gemma-sea-lion-v4-27b-it` | LLM | 31876 | 50488 | 384 | да |
| `@cf/daily-co/phonellm-mini-alpha-2` | LLM | 5455 | 21818 | 1,410 | да |
| `@cf/deepseek-ai/deepseek-r1-distill-qwen-32b` | LLM | 45170 | 443756 | 89 | да |
| `@cf/deepseek-ai/deepseek-v4-flash-0731` | LLM | 40000 | 120000 | 227 | нет (Paid) |
| `@cf/deepseek-ai/deepseek-v4-pro-0813` | LLM | 120000 | 360000 | 75 | нет (Paid) |
| `@cf/deepseek-ai/deepseek-v4.1-flash-1017` | LLM | 27273 | 109091 | 282 | нет (Paid) |
| `@cf/deepseek-ai/deepseek-v4.1-flash-1214` | LLM | 27273 | 109091 | 282 | нет (Paid) |
| `@cf/google/gemma-3-12b-it` | LLM | 31371 | 50560 | 387 | да |
| `@cf/google/gemma-4-26b-a4b-it` | LLM | 9091 | 27273 | 999 | да |
| `@cf/ibm-granite/granite-4.0-h-micro` | LLM | 1542 | 10158 | 3,568 | да |
| `@cf/meta/llama-2-7b-chat-fp16` | LLM | 50505 | 606061 | 68 | да |
| `@cf/meta/llama-3-8b-instruct` | LLM | 25608 | 75147 | 359 | да |
| `@cf/meta/llama-3-8b-instruct-awq` | LLM | 11161 | 24215 | 959 | да |
| `@cf/meta/llama-3.1-70b-instruct-fp8-fast` | LLM | 26668 | 204805 | 184 | да |
| `@cf/meta/llama-3.1-8b-instruct` | LLM | 25608 | 75147 | 359 | да |
| `@cf/meta/llama-3.1-8b-instruct-awq` | LLM | 11161 | 24215 | 959 | да |
| `@cf/meta/llama-3.1-8b-instruct-fp8` | LLM | 13778 | 26128 | 825 | да |
| `@cf/meta/llama-3.1-8b-instruct-fp8-fast` | LLM | 4119 | 34868 | 1,107 | да |
| `@cf/meta/llama-3.2-11b-vision-instruct` | LLM | 4410 | 61493 | 689 | да |
| `@cf/meta/llama-3.2-1b-instruct` | LLM | 2457 | 18252 | 2,049 | да |
| `@cf/meta/llama-3.2-3b-instruct` | LLM | 4625 | 30475 | 1,189 | да |
| `@cf/meta/llama-3.3-70b-instruct-fp8-fast` | LLM | 26668 | 204805 | 184 | да |
| `@cf/meta/llama-4-scout-17b-16e-instruct` | LLM | 24545 | 77273 | 360 | да |
| `@cf/meta/llama-guard-3-8b` | LLM | 44003 | 2730 | 443 | да |
| `@cf/mistral/mistral-7b-instruct-v0.1` | LLM | 10000 | 17300 | 1,182 | да |
| `@cf/mistralai/mistral-small-3.1-24b-instruct` | LLM | 31876 | 50488 | 384 | да |
| `@cf/moonshotai/kimi-k2.5` | LLM | 54545 | 272727 | 122 | да |
| `@cf/moonshotai/kimi-k2.6` | LLM | 86364 | 363636 | 86 | нет (Paid) |
| `@cf/moonshotai/kimi-k2.7-code` | LLM | 86364 | 363636 | 86 | нет (Paid) |
| `@cf/nvidia/nemotron-3-120b-a12b` | LLM | 45455 | 136364 | 199 | да |
| `@cf/openai/gpt-oss-120b` | LLM | 31818 | 68182 | 338 | да |
| `@cf/openai/gpt-oss-20b` | LLM | 18182 | 27273 | 687 | да |
| `@cf/qwen/qwen2.5-coder-32b-instruct` | LLM | 60000 | 90909 | 207 | да |
| `@cf/qwen/qwen3-30b-a3b-fp8` | LLM | 4625 | 30475 | 1,189 | да |
| `@cf/qwen/qwen3.8-27b` | LLM | 40909 | 290909 | 127 | да |
| `@cf/qwen/qwq-32b` | LLM | 60000 | 90909 | 207 | да |
| `@cf/thinkingmachines/inkling-2-small` | LLM | 27273 | 90909 | 314 | нет (Paid) |
| `@cf/zai-org/glm-4.7-flash` | LLM | 5500 | 36400 | 997 | да |
| `@cf/zai-org/glm-5.2` | LLM | 127273 | 400000 | 69 | нет (Paid) |
| `@cf/zai-org/glm-5.3` | LLM | 127273 | 400000 | 69 | нет (Paid) |
| `@cf/zai-org/glm-5.3-flash` | LLM | 13636 | 45455 | 628 | нет (Paid) |
| `@cf/deepgram/aura-1` | Аудио | — | — | — | да |
| `@cf/deepgram/aura-2-en` | Аудио | — | — | — | да |
| `@cf/deepgram/aura-2-es` | Аудио | — | — | — | да |
| `@cf/deepgram/flux (WebSocket)` | Аудио | — | — | — | да |
| `@cf/deepgram/nova-3` | Аудио | — | — | — | да |
| `@cf/deepgram/nova-3 (WebSocket)` | Аудио | — | — | — | да |
| `@cf/myshell-ai/melotts` | Аудио | — | — | — | да |
| `@cf/openai/whisper` | Аудио | — | — | — | да |
| `@cf/openai/whisper-large-v3-turbo` | Аудио | — | — | — | да |
| `@cf/pipecat-ai/smart-turn-v2` | Аудио | — | — | — | да |
| `@cf/black-forest-labs/flux-1-schnell` | Изображения | — | — | — | да |
| `@cf/black-forest-labs/flux-2-dev` | Изображения | — | — | — | да |
| `@cf/black-forest-labs/flux-2-klein-4b` | Изображения | — | — | — | да |
| `@cf/black-forest-labs/flux-2-klein-9b` | Изображения | — | — | — | да |
| `@cf/leonardo/lucid-origin` | Изображения | — | — | — | да |
| `@cf/leonardo/phoenix-1.0` | Изображения | — | — | — | да |
| `@cf/ai4bharat/indictrans2-en-indic-1B` | Прочее | 31050 | 31050 | 460 | да |
| `@cf/baai/bge-reranker-base` | Прочее | 283 | — | — | да |
| `@cf/cloudflare/clairic` | Прочее | 21818 | — | — | да |
| `@cf/cloudflare/clairic-flash` | Прочее | 9091 | — | — | да |
| `@cf/cloudflare/clef` | Прочее | 21818 | — | — | да |
| `@cf/cloudflare/clef-2` | Прочее | 21818 | — | — | да |
| `@cf/cloudflare/clef-flash` | Прочее | 3455 | — | — | да |
| `@cf/cloudflare/clef-omni` | Прочее | 13636 | — | — | да |
| `@cf/huggingface/distilbert-sst-2-int8` | Прочее | 2394 | — | — | да |
| `@cf/meta/m2m100-1.2b` | Прочее | 31050 | 31050 | 460 | да |
| `@cf/microsoft/resnet-50` | Прочее | — | — | — | да |
| `@cf/moondream/moondream3.1-9B-A2B` | Прочее | 27273 | 90909 | 314 | да |

## 6. m2m100 — переводчик из MAX

| Параметр | Значение |
| :--- | :--- |
| Batch API | Yes |
| Схема BatchInput | есть |
| Zero data retention | Yes |
| Unit Pricing | $0.342 per M input tokens, $0.342 per M output tokens |

Параметры: `text`, `source_lang`, `target_lang`, `request_id`.

## 7. Акции и источники


- `pricing`: https://raw.githubusercontent.com/cloudflare/cloudflare-docs/production/src/content/docs/workers-ai/platform/pricing.mdx — sha256 `34b09faec427…`
- `limits`: https://raw.githubusercontent.com/cloudflare/cloudflare-docs/production/src/content/docs/workers-ai/platform/limits.mdx — sha256 `8f450f581627…`
- `docs_index`: https://developers.cloudflare.com/workers-ai/llms.txt — sha256 `257a264838b9…`
- `m2m100`: https://developers.cloudflare.com/workers-ai/models/m2m100-1.2b/index.md — sha256 `6ab4343aef3b…`
- Индекс страниц Workers AI в docs: 112
