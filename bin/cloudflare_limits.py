#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Еженедельный срез лимитов и доступных моделей Cloudflare Workers AI.

Источники — только официальные:
  1. raw-файл pricing.mdx из cloudflare/cloudflare-docs (цены, нейроны, платные модели);
  2. raw-файл limits.mdx оттуда же (rate limits);
  3. https://developers.cloudflare.com/workers-ai/llms.txt (индекс страниц docs).

Режимы:
  по умолчанию  — только читает источники и печатает diff с последним снимком;
  --apply       — записывает снимок,_limits.md, changes.jsonl и checks.jsonl;
  --token-check — дополнительно проверяет токен из local/cloudflare-token.txt.

Никаких внешних зависимостей, только stdlib Python 3.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC = ROOT / "docs" / "cloudflare-workers-ai"
HISTORY = DOC / "history"
CHANGES = DOC / "changes.jsonl"
CHECKS = DOC / "checks.jsonl"
REPORT = DOC / "limits.md"
TOKEN_FILE = ROOT / "local" / "cloudflare-token.txt"

BASE = "https://raw.githubusercontent.com/cloudflare/cloudflare-docs/production/src/content/docs/workers-ai/platform"
SOURCES = {
    "pricing": BASE + "/pricing.mdx",
    "limits": BASE + "/limits.mdx",
    "docs_index": "https://developers.cloudflare.com/workers-ai/llms.txt",
    "m2m100": "https://developers.cloudflare.com/workers-ai/models/m2m100-1.2b/index.md",
}

SECTION_RU = {
    "LLM model pricing": "LLM",
    "Embeddings model pricing": "Embeddings",
    "Image model pricing": "Изображения",
    "Audio model pricing": "Аудио",
    "Other model pricing": "Прочее",
}
SHORT_SCENARIO = (500, 200)   # input, output токенов за запрос
MEDIUM_SCENARIO = (2000, 500)


def out(text: str) -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    print(text)


def fetch(url: str, timeout: int = 30) -> tuple[str, str]:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "kalendar-cloudflare-limits/1.0", "Accept": "text/plain,text/markdown,*/*"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
    return raw.decode("utf-8", "replace"), hashlib.sha256(raw).hexdigest()


def num(value: str) -> float | None:
    try:
        return float(value.replace(",", "").strip())
    except (ValueError, AttributeError):
        return None


def parse_neuron_costs(cell: str) -> dict[str, float]:
    """Разбирает ячейку '2457 neurons per M input tokens <br/> 18252 ...'."""
    costs: dict[str, float] = {}
    for part in re.split(r"<br\s*/?>", cell):
        m = re.match(r"\s*([\d,]+(?:\.\d+)?)\s+neurons\s+per\s+(.+?)\s*$", part.strip())
        if not m:
            continue
        value = num(m.group(1))
        unit = re.sub(r"\s+", " ", m.group(2)).strip()
        if value is not None:
            costs[unit] = value
    return costs


def parse_pricing(text: str) -> dict:
    free_neurons = None
    price_per_1k = None
    reset = None
    m = re.search(r"total of \*\*([\d,]+) Neurons per day", text)
    if m:
        free_neurons = int(num(m.group(1)))
    m = re.search(r"\*\*\$([\d.]+) per 1,000 Neurons\*\*", text)
    if m:
        price_per_1k = float(m.group(1))
    m = re.search(r"reset daily at ([\d:]+ UTC)", text)
    if m:
        reset = m.group(1)

    paid_models: list[str] = []
    m = re.search(r"Some models require a paid billing method\.(.*?)(?:\n:::|\Z)", text, re.S)
    if m:
        paid_models = sorted(set(re.findall(r"`(@cf/[^`]+)`", m.group(1))))

    promos: list[str] = []
    for block in re.findall(r":::tip\[([^\]]*)\](.*?)\n:::", text, re.S):
        promos.append(re.sub(r"\s+", " ", block[1]).strip())

    models: dict[str, dict] = {}
    section = None
    for line in text.splitlines():
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            section = m.group(1).strip()
            continue
        if not line.startswith("| @cf/"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        name = cells[0].strip()
        tokens_raw = cells[1] if len(cells) > 1 else ""
        neurons_raw = cells[2] if len(cells) > 2 else ""
        models[name] = {
            "category": SECTION_RU.get(section, section),
            "tokens_raw": re.sub(r"<br\s*/?>", " | ", tokens_raw),
            "neurons_raw": re.sub(r"<br\s*/?>", " | ", neurons_raw),
            "neurons_per": parse_neuron_costs(neurons_raw),
        }

    return {
        "free": {
            "neurons_per_day": free_neurons,
            "price_per_1000_neurons_usd": price_per_1k,
            "reset": reset,
        },
        "paid_models": paid_models,
        "promos": promos,
        "models": models,
    }


def parse_limits(text: str) -> dict:
    rates: dict[str, dict] = {}
    for part in re.split(r"^###\s+", text, flags=re.M)[1:]:
        title = re.match(r"\[([^\]]+)\]", part)
        name = title.group(1).strip() if title else part.splitlines()[0].strip()
        default_rpm = None
        notes: list[str] = []
        exceptions: dict[str, int] = {}
        for line in part.splitlines()[1:]:
            m = re.match(r"- \[(@cf/[^\]]+)\].*?is ([\d,]+) requests per minute", line)
            if m:
                exceptions[m.group(1)] = int(num(m.group(2)))
                continue
            m = re.match(r"- ([\d,]+) requests per minute(.*)", line)
            if m:
                default_rpm = int(num(m.group(1)))
                note = m.group(2).strip(" ,;")
                if note:
                    notes.append(note)
                continue
            if line.startswith("- "):
                notes.append(line[2:].strip())
        rates[name] = {"default_rpm": default_rpm, "notes": notes, "exceptions": exceptions}

    paid_billing: dict[str, int] = {}
    for label, value in re.findall(r"\|\s*([^|]+?)\s*\|\s*([\d,]+) requests per minute\s*\|", text):
        paid_billing[label.strip()] = int(num(value))
    return {"by_task": rates, "paid_billing_rpm": paid_billing}


def parse_index(text: str) -> dict:
    urls = sorted(set(re.findall(
        r"\(https://developers\.cloudflare\.com(/workers-ai/[^)]+)\)", text
    )))
    return {"pages": urls, "count": len(urls)}


def parse_model_page(text: str) -> dict:
    """Страница m2m100-1.2b: поддержка Batch и параметры — отдельный триггер из consumers.md."""
    batch = re.search(r"\|\s*Batch\s*\|\s*(Yes|No)\s*\|", text)
    zero = re.search(r"\|\s*Zero data retention\s*\|\s*(Yes|No)\s*\|", text)
    unit = re.search(r"\|\s*Unit Pricing\s*\|\s*([^|]+?)\s*\|", text)
    parameters: dict[str, str] = {}
    for match in re.finditer(r"(?m)^([A-Za-z_\\\[\]]+)\s*\n\s*<code>(.+?)</code>([^\n<]*)", text):
        name = match.group(1).replace("\\_", "_").replace("\\[", "[").replace("\\]", "]")
        description = re.sub(r"\s+", " ", (match.group(2) + " " + match.group(3))).strip()
        parameters[name] = description[:180]
    return {
        "batch": batch.group(1) if batch else None,
        "batch_schema": "BatchInput [Open]" in text,
        "zero_data_retention": zero.group(1) if zero else None,
        "unit_pricing": re.sub(r"\s+", " ", unit.group(1)).strip() if unit else None,
        "parameters": parameters,
        "url": SOURCES["m2m100"],
    }


def estimate(costs: dict[str, float], free_neurons: int | None, tin: int, tout: int) -> int | None:
    if not free_neurons:
        return None
    ci = costs.get("M input tokens")
    co = costs.get("M output tokens")
    if ci is None or co is None:
        return None
    per_request = ci * tin / 1_000_000 + co * tout / 1_000_000
    if per_request <= 0:
        return None
    return int(free_neurons // per_request)


def build_snapshot(pricing_text: str, limits_text: str, index_text: str,
                   m2m_text: str, hashes: dict) -> dict:
    pricing = parse_pricing(pricing_text)
    limits = parse_limits(limits_text)
    index = parse_index(index_text)
    return {
        "date": datetime.now(timezone(timedelta(hours=3))).strftime("%Y-%m-%d"),
        "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "free": pricing["free"],
        "paid_models": pricing["paid_models"],
        "promos": pricing["promos"],
        "models": pricing["models"],
        "rate_limits": limits,
        "docs_index": index,
        "m2m100": parse_model_page(m2m_text),
        "sources": {k: {"url": SOURCES[k], "sha256": v} for k, v in hashes.items()},
    }


def diff_snapshots(prev: dict, cur: dict) -> list[dict]:
    changes: list[dict] = []

    for key in ("neurons_per_day", "price_per_1000_neurons_usd", "reset"):
        was, now = prev["free"].get(key), cur["free"].get(key)
        if was != now:
            changes.append({"type": "free_" + key, "was": was, "now": now})

    old_paid, new_paid = set(prev["paid_models"]), set(cur["paid_models"])
    for model in sorted(new_paid - old_paid):
        changes.append({"type": "model_requires_paid", "model": model})
    for model in sorted(old_paid - new_paid):
        changes.append({"type": "model_became_free", "model": model})

    old_models, new_models = prev["models"], cur["models"]
    for name in sorted(set(new_models) - set(old_models)):
        changes.append({"type": "model_added", "model": name, "category": new_models[name]["category"]})
    for name in sorted(set(old_models) - set(new_models)):
        changes.append({"type": "model_removed", "model": name})
    for name in sorted(set(old_models) & set(new_models)):
        was, now = old_models[name]["neurons_per"], new_models[name]["neurons_per"]
        if was != now:
            changes.append({"type": "neuron_cost_changed", "model": name, "was": was, "now": now})

    old_rates = prev["rate_limits"]["by_task"]
    new_rates = cur["rate_limits"]["by_task"]
    for task in sorted(set(new_rates) | set(old_rates)):
        was = old_rates.get(task, {}).get("default_rpm")
        now = new_rates.get(task, {}).get("default_rpm")
        if was != now:
            changes.append({"type": "rate_limit_changed", "task": task, "was": was, "now": now})
        we = old_rates.get(task, {}).get("exceptions", {})
        ne = new_rates.get(task, {}).get("exceptions", {})
        for model in sorted(set(we) | set(ne)):
            if we.get(model) != ne.get(model):
                changes.append({"type": "rate_exception_changed", "task": task, "model": model,
                                "was": we.get(model), "now": ne.get(model)})
    if prev["rate_limits"].get("paid_billing_rpm") != cur["rate_limits"].get("paid_billing_rpm"):
        changes.append({"type": "paid_billing_rpm_changed",
                        "was": prev["rate_limits"].get("paid_billing_rpm"),
                        "now": cur["rate_limits"].get("paid_billing_rpm")})

    if prev["promos"] != cur["promos"]:
        changes.append({"type": "promos_changed", "was": prev["promos"], "now": cur["promos"]})
    for key in SOURCES:
        if prev["sources"].get(key, {}).get("sha256") != cur["sources"][key]["sha256"]:
            changes.append({"type": "source_changed", "source": key})

    old_m2m, new_m2m = prev.get("m2m100"), cur["m2m100"]
    if old_m2m:
        if old_m2m.get("batch") != new_m2m.get("batch"):
            changes.append({"type": "m2m100_batch_changed", "was": old_m2m.get("batch"),
                            "now": new_m2m.get("batch")})
        if old_m2m.get("batch_schema") != new_m2m.get("batch_schema"):
            changes.append({"type": "m2m100_batch_schema_changed",
                            "was": old_m2m.get("batch_schema"), "now": new_m2m.get("batch_schema")})
        if old_m2m.get("unit_pricing") != new_m2m.get("unit_pricing"):
            changes.append({"type": "m2m100_pricing_changed", "was": old_m2m.get("unit_pricing"),
                            "now": new_m2m.get("unit_pricing")})
        old_params, new_params = old_m2m.get("parameters", {}), new_m2m.get("parameters", {})
        if old_params != new_params:
            changes.append({
                "type": "m2m100_parameters_changed",
                "added": sorted(set(new_params) - set(old_params)),
                "removed": sorted(set(old_params) - set(new_params)),
                "changed": sorted(k for k in set(old_params) & set(new_params)
                                  if old_params[k] != new_params[k]),
            })

    old_pages, new_pages = set(prev["docs_index"].get("pages", [])), set(cur["docs_index"].get("pages", []))
    if old_pages != new_pages:
        changes.append({"type": "docs_pages_changed",
                        "added": sorted(new_pages - old_pages), "removed": sorted(old_pages - new_pages)})
    return changes


def describe(change: dict) -> str:
    t = change["type"]
    if t.startswith("free_"):
        return f"{t}: {change['was']} → {change['now']}"
    if t == "model_requires_paid":
        return f"модель перешла в Paid: {change['model']}"
    if t == "model_became_free":
        return f"модель стала доступной на Free: {change['model']}"
    if t == "model_added":
        return f"новая модель: {change['model']} ({change['category']})"
    if t == "model_removed":
        return f"модель убрана: {change['model']}"
    if t == "neuron_cost_changed":
        return f"цена в нейронах: {change['model']}: {change['was']} → {change['now']}"
    if t == "rate_limit_changed":
        return f"rate limit [{change['task']}]: {change['was']} → {change['now']} rpm"
    if t == "rate_exception_changed":
        return f"исключение rate limit [{change['task']}] {change['model']}: {change['was']} → {change['now']} rpm"
    if t == "paid_billing_rpm_changed":
        return f"rpm для платных моделей: {change['was']} → {change['now']}"
    if t == "promos_changed":
        return f"акции: {change['was']} → {change['now']}"
    if t == "source_changed":
        return f"изменён исходник документации: {change['source']}"
    if t == "m2m100_batch_changed":
        return f"m2m100 Batch API: {change['was']} → {change['now']}"
    if t == "m2m100_batch_schema_changed":
        return f"m2m100 схема BatchInput: {change['was']} → {change['now']}"
    if t == "m2m100_pricing_changed":
        return f"m2m100 цена: {change['was']} → {change['now']}"
    if t == "m2m100_parameters_changed":
        return (f"m2m100 параметры: +{change['added']} / -{change['removed']} / изменены {change['changed']}")
    if t == "docs_pages_changed":
        added, removed = change["added"], change["removed"]
        return (f"страницы docs: +{len(added)} / -{len(removed)}" +
                (f"; новые: {', '.join(added[:5])}" if added else "") +
                (f"; удалённые: {', '.join(removed[:5])}" if removed else ""))
    return json.dumps(change, ensure_ascii=False)


def fmt(value) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:g}"
    return str(value)


def render_report(snap: dict) -> str:
    free = snap["free"]
    models = snap["models"]
    paid = set(snap["paid_models"])
    rates = snap["rate_limits"]
    lines: list[str] = []
    add = lines.append

    add("# Cloudflare Workers AI — лимиты и доступные модели")
    add("")
    add(f"Срез на **{snap['date']}** (UTC {snap['checked_at']}). Генерируется скриптом "
        "`bin/cloudflare_limits.py`; руками этот файл править не нужно.")
    add("")
    add("## 1. Что даёт бесплатный план")
    add("")
    add("| Параметр | Значение |")
    add("| :--- | :--- |")
    add(f"| Дневная квота нейронов | {fmt(free.get('neurons_per_day'))} |")
    add(f"| Сброс квоты | {fmt(free.get('reset'))} |")
    add(f"| Цена сверх квоты | ${fmt(free.get('price_per_1000_neurons_usd'))} за 1 000 нейронов |")
    add(f"| Всего моделей в прайсе | {len(models)} |")
    add(f"| Из них требуют Paid | {len(paid)} |")
    add("")
    add("Практическое правило: **все модели, кроме перечисленных в разделе 3, доступны на бесплатном плане** "
        "в пределах дневной квоты нейронов. Отдельного списка «бесплатных моделей» у Cloudflare нет — "
        "бесплатен дневной бюджет нейронов.")

    add("")
    add("## 2. Самые экономные LLM (прикидка запросов в день)")
    add("")
    add("Оценка для сценария 500 входных / 200 выходных токенов на запрос при квоте "
        f"{fmt(free.get('neurons_per_day'))} нейронов/день. Реальный расход зависит от длины ответа.")
    add("")
    add("| Модель | Нейронов/запрос | ≈ запросов/день |")
    add("| :--- | ---: | ---: |")
    ranked = []
    for name, info in models.items():
        if info["category"] != "LLM" or name in paid:
            continue
        est = estimate(info["neurons_per"], free.get("neurons_per_day"), *SHORT_SCENARIO)
        if est is not None:
            ci = info["neurons_per"].get("M input tokens", 0)
            co = info["neurons_per"].get("M output tokens", 0)
            ranked.append((ci * 0.5 + co * 0.2, name, est))
    for cost, name, est in sorted(ranked)[:12]:
        add(f"| `{name}` | {cost:,.1f} | {est:,} |")
    if not ranked:
        add("| — | — | — |")

    add("")
    add("## 3. Модели, требующие Workers Paid или предоплаченных AI Gateway кредитов")
    add("")
    add("| Модель | Категория |")
    add("| :--- | :--- |")
    for name in sorted(paid):
        add(f"| `{name}` | {fmt(models.get(name, {}).get('category'))} |")
    if not paid:
        add("| — | — |")

    add("")
    add("## 4. Rate limits (запросов в минуту)")
    add("")
    add("| Тип задачи | Лимит по умолчанию | Исключения |")
    add("| :--- | ---: | :--- |")
    for task, info in rates["by_task"].items():
        excl = "; ".join(f"`{m}` — {v}" for m, v in info.get("exceptions", {}).items()) or "—"
        notes = "; ".join(info.get("notes", []))
        limit = fmt(info.get("default_rpm"))
        if notes:
            limit += f" ({notes})"
        add(f"| {task} | {limit} | {excl} |")
    add("")
    add("Для моделей из раздела 3: " + "; ".join(
        f"{k} — {v} rpm" for k, v in rates.get("paid_billing_rpm", {}).items()) + ".")
    add("")
    add("Инференс через Wrangler в локальном режиме тоже считается. Сброс дневных лимитов — 00:00 UTC.")

    add("")
    add("## 5. Все модели из прайса")
    add("")
    add("| Модель | Категория | Нейронов за 1M input | Нейронов за 1M output | ≈ запросов/день (500/200) | Доступно на Free |")
    add("| :--- | :--- | ---: | ---: | ---: | :--- |")
    for name, info in sorted(models.items(), key=lambda kv: (kv[1]["category"], kv[0])):
        ci = info["neurons_per"].get("M input tokens")
        co = info["neurons_per"].get("M output tokens")
        est = estimate(info["neurons_per"], free.get("neurons_per_day"), *SHORT_SCENARIO)
        available = "да" if name not in paid else "нет (Paid)"
        add(f"| `{name}` | {info['category']} | {fmt(ci)} | {fmt(co)} | "
            f"{fmt(est) if est is None else format(est, ',')} | {available} |")

    add("")
    m2m = snap.get("m2m100", {})
    add("## 6. m2m100 — переводчик из MAX")
    add("")
    add("| Параметр | Значение |")
    add("| :--- | :--- |")
    add(f"| Batch API | {fmt(m2m.get('batch'))} |")
    add(f"| Схема BatchInput | {'есть' if m2m.get('batch_schema') else 'нет'} |")
    add(f"| Zero data retention | {fmt(m2m.get('zero_data_retention'))} |")
    add(f"| Unit Pricing | {fmt(m2m.get('unit_pricing'))} |")
    add("")
    params = m2m.get("parameters", {})
    if params:
        add("Параметры: " + ", ".join(f"`{name}`" for name in params) + ".")
    else:
        add("Параметры не разобраны — проверить страницу вручную.")
    add("")
    add("## 7. Акции и источники")
    add("")
    for promo in snap["promos"]:
        add(f"- {promo}")
    add("")
    for key, info in snap["sources"].items():
        add(f"- `{key}`: {info['url']} — sha256 `{info['sha256'][:12]}…`")
    add(f"- Индекс страниц Workers AI в docs: {snap['docs_index'].get('count')}")
    add("")
    return "\n".join(lines)


def load_json(path: Path):
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def latest_snapshot() -> Path | None:
    if not HISTORY.exists():
        return None
    files = sorted(HISTORY.glob("*.json"))
    return files[-1] if files else None


def append_changes(date: str, changes: list[dict]) -> None:
    DOC.mkdir(parents=True, exist_ok=True)
    existing = []
    if CHANGES.exists():
        existing = [line for line in CHANGES.read_text(encoding="utf-8").splitlines() if line.strip()]
    for change in changes:
        existing.append(json.dumps({"date": date, **change}, ensure_ascii=False))
    CHANGES.write_text("\n".join(existing) + "\n", encoding="utf-8")


def write_check(date: str, checked_at: str, hashes: dict, changes: list[dict]) -> None:
    DOC.mkdir(parents=True, exist_ok=True)
    existing = []
    if CHECKS.exists():
        for line in CHECKS.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            if row.get("date") != date:
                existing.append(row)
    existing.append({
        "date": date,
        "checked_at": checked_at,
        "sources": {k: v[:12] for k, v in hashes.items()},
        "changes": len(changes),
        "result": "changes" if changes else "no_changes",
    })
    existing.sort(key=lambda row: row["date"])
    CHECKS.write_text("\n".join(json.dumps(row, ensure_ascii=False) for row in existing) + "\n", encoding="utf-8")


def check_token() -> str:
    if not TOKEN_FILE.exists():
        return "токен не найден: local/cloudflare-token.txt"
    token = TOKEN_FILE.read_text(encoding="utf-8").strip()
    req = urllib.request.Request(
        "https://api.cloudflare.com/client/v4/user/tokens/verify",
        headers={"Authorization": "Bearer " + token, "User-Agent": "kalendar-cloudflare-limits/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return "токен " + str(data.get("result", {}).get("status", "unknown"))
    except Exception as exc:  # noqa: BLE001
        return "проверка токена недоступна: " + str(exc)[:120]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="записать снимок и обновить отчёт")
    parser.add_argument("--token-check", action="store_true", help="проверить токен Cloudflare")
    args = parser.parse_args()

    texts: dict[str, str] = {}
    hashes: dict[str, str] = {}
    for key, url in SOURCES.items():
        try:
            texts[key], hashes[key] = fetch(url)
        except Exception as exc:  # noqa: BLE001
            if key == "docs_index":
                out(f"ПРЕДУПРЕЖДЕНИЕ: индекс docs недоступен ({exc}); использую прошлый.")
                previous_path = latest_snapshot()
                previous = load_json(previous_path) if previous_path else None
                texts[key] = ""
                hashes[key] = (previous or {}).get("sources", {}).get(key, {}).get("sha256", "unavailable")
            else:
                out(f"ОШИБКА: не удалось получить {key}: {exc}")
                return 2

    snap = build_snapshot(texts["pricing"], texts["limits"], texts["docs_index"],
                          texts["m2m100"], hashes)
    prev_path = latest_snapshot()
    prev = load_json(prev_path) if prev_path else None
    changes = diff_snapshots(prev, snap) if prev else [{"type": "initial_snapshot", "date": snap["date"]}]

    out(f"[CF Workers AI] проверка {snap['date']} | источников: {len(SOURCES)} | изменений: {len(changes)}")
    for change in changes:
        out("  - " + describe(change))
    if not changes:
        out("  изменений нет")
    if args.token_check:
        out("  " + check_token())

    if not args.apply:
        out("Режим просмотра: файлы не изменены. Чтобы зафиксировать, запустите с --apply.")
        return 0

    DOC.mkdir(parents=True, exist_ok=True)
    HISTORY.mkdir(parents=True, exist_ok=True)
    snapshot_path = HISTORY / (snap["date"] + ".json")
    snapshot_path.write_text(json.dumps(snap, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    REPORT.write_text(render_report(snap), encoding="utf-8")
    if changes:
        append_changes(snap["date"], changes)
    write_check(snap["date"], snap["checked_at"], hashes, changes)
    out(f"Записано: {snapshot_path.relative_to(ROOT)}, {REPORT.relative_to(ROOT)}, "
        f"{CHECKS.relative_to(ROOT)}" + (f", {CHANGES.relative_to(ROOT)}" if changes else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
