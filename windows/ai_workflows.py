"""Safe local AI workflows: sequential agent orchestration and web-app project generation."""
from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path
from typing import Callable

ALLOWED_PROJECT_FILES = {"index.html", "style.css", "app.js"}


def run_group_task(engine, task: str, members: list[str], emit: Callable[[str, str], None]) -> str:
    """Run a transparent sequential multi-role discussion using the currently loaded local model."""
    roles = [
        ("Координатор", "Разбей задачу на понятные шаги, определи критерии результата и назначь работу участникам."),
        ("Разработчик", "Предложи практическое решение и конкретную реализацию. Учитывай предыдущие сообщения."),
        ("Ревьюер", "Проверь предложенное решение, найди ошибки, недостающие требования и риски. Не соглашайся автоматически."),
    ]
    if members:
        roles = [(members[i % len(members)], prompt) for i, (_, prompt) in enumerate(roles)]
    transcript = []
    for name, instruction in roles:
        prompt = (
            "Ты участник рабочей группы AI STUDIO. Это отдельный этап общей работы. "
            "Отвечай по-русски, предметно, не выдумывай выполненные действия.\n"
            f"Общая задача: {task}\n"
            f"Инструкция твоей роли: {instruction}\n"
            "Предыдущие сообщения группы:\n"
            + ("\n\n".join(f"{speaker}: {text}" for speaker, text in transcript) or "Пока нет.")
            + "\nСформулируй свой вклад и, если нужно, задай следующему участнику конкретный вопрос."
        )
        result = engine.create_chat_completion(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=384,
            temperature=0.65,
        )
        answer = (result["choices"][0]["message"]["content"] or "").strip()
        if not answer:
            answer = "Не удалось получить ответ на этом этапе."
        transcript.append((name, answer))
        emit(name, answer)

    final_prompt = (
        "Ты координатор AI STUDIO. Сведи обсуждение группы в итоговый результат. "
        "Укажи выполненные выводы, нерешённые вопросы и следующие шаги. Не заявляй, что файлы или сборки созданы, если этого не было.\n"
        f"Задача: {task}\n"
        + "\n\n".join(f"{speaker}: {text}" for speaker, text in transcript)
    )
    result = engine.create_chat_completion(
        messages=[{"role": "user", "content": final_prompt}],
        max_tokens=512,
        temperature=0.45,
    )
    return (result["choices"][0]["message"]["content"] or "").strip()


def generate_web_project(engine, prompt: str, apps_dir: Path) -> tuple[Path, dict]:
    """Generate a small static web app. Never execute generated code."""
    instruction = (
        "Создай небольшой законченный веб-интерфейс по запросу. Верни ТОЛЬКО валидный JSON без markdown: "
        '{"name":"...","description":"...","files":{"index.html":"...","style.css":"...","app.js":"..."}}. '
        "Все три файла обязательны. Используй только HTML, CSS и JavaScript без внешних CDN, сетевых запросов, "
        "встроенных серверов, загрузчиков, команд ОС или доступа к файлам пользователя. "
        "Интерфейс на русском языке, адаптивный, аккуратный. Не добавляй опасные функции. "
        "Не используй markdown-блоки."
    )
    result = engine.create_chat_completion(
        messages=[
            {"role": "system", "content": instruction},
            {"role": "user", "content": prompt},
        ],
        max_tokens=2200,
        temperature=0.35,
    )
    raw = (result["choices"][0]["message"]["content"] or "").strip()
    raw = re.sub(r"^\`\`\`(?:json)?\\s*|\\s*\`\`\`$", "", raw, flags=re.I)
    data = json.loads(raw)
    if not isinstance(data, dict) or not isinstance(data.get("files"), dict):
        raise ValueError("Модель вернула неверный формат проекта.")
    files = data["files"]
    if set(files) != ALLOWED_PROJECT_FILES:
        raise ValueError("Проект должен содержать только index.html, style.css и app.js.")
    for name, content in files.items():
        if not isinstance(content, str) or len(content) > 120_000:
            raise ValueError(f"Файл {name} имеет неверный формат или слишком большой размер.")
    name = str(data.get("name") or "Новое приложение")[:80]
    description = str(data.get("description") or prompt)[:300]
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", name.lower()).strip("-_") or "app"
    apps_dir.mkdir(parents=True, exist_ok=True)
    target = apps_dir / slug
    suffix = 2
    while target.exists():
        target = apps_dir / f"{slug}-{suffix}"
        suffix += 1
    target.mkdir(parents=True)
    for filename, content in files.items():
        (target / filename).write_text(content, encoding="utf-8")
    metadata = {
        "name": name,
        "description": description,
        "platform": "Web",
        "status": "Проект создан · готов к проверке",
        "created_by": "AI STUDIO local model",
        "files": sorted(files),
    }
    (target / "app.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    archive = target / f"{target.name}.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
        for filename in sorted(ALLOWED_PROJECT_FILES):
            zf.write(target / filename, arcname=filename)
        zf.write(target / "app.json", arcname="app.json")
    return target, metadata
