"""Учебный анализ поставки и генерация реферата."""

import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"


def validate():
    """Проверить технические признаки в файлах и наличие сведений."""
    src = (ROOT / "app.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    deps = {
        a.name.split(".")[0]
        for n in ast.walk(tree)
        if isinstance(n, ast.Import)
        for a in n.names
    }
    deps.update(
        (n.module or "").split(".")[0]
        for n in ast.walk(tree)
        if isinstance(n, ast.ImportFrom)
    )
    checks = {
        "Только стандартная библиотека": deps <= sys.stdlib_module_names,
        "Русский интерфейс": all(
            s in src for s in ["Добавить", "Выполнено", "Вернуть"]
        ),
        "Локальный адрес сервера": 'make_server("127.0.0.1"' in src,
        "Указаны условия MIT": "MIT License"
        in (ROOT / "LICENSE").read_text(encoding="utf-8"),
        "Техническая документация и сведения о лицензировании": all(
            (DOCS / name).is_file()
            for name in ["technical.md", "licensing.md"]
        ),
    }
    evidence = json.loads((ROOT / "evidence.json").read_text(encoding="utf-8"))
    report = [
        f"{label} — {'да' if value else 'нет'}" for label, value in checks.items()
    ]
    report.extend(
        f"{label} — {value or 'нет подтверждения'}" for label, value in evidence.items()
    )
    report.append(
        "Готовность к подаче не подтверждена."
        if not all(checks.values()) or not all(evidence.values())
        else "Требуется экспертиза представленных сведений."
    )
    return "\n".join(report)


def abstract():
    """Сформировать реферат с фактическим объёмом исходного текста."""
    size = (ROOT / "app.py").stat().st_size
    text = (
        "Сроки\n\nПрограмма предназначена для индивидуального планирования учебных заданий "
        "школьниками и студентами. Пользователь вводит название работы и дату сдачи. "
        "Программа проверяет поля, сохраняет записи в локальной базе SQLite, "
        "упорядочивает их по сроку и выделяет просроченные задания. Пользователь "
        "может отметить работу как выполненную, скрыть завершённые задания или "
        "вернуть их в работу. Русскоязычный интерфейс открывается в браузере "
        "на том же компьютере. Подключение к Интернету не требуется.\n"
        "Язык программирования — Python. Среда проверки — Windows, CPython 3.12.\n"
        f"Объём исходного текста программы (app.py) — {size} байт."
    )
    if len(text) > 900:
        raise ValueError("Превышен объём реферата")
    return text


if __name__ == "__main__":
    report = validate()
    (DOCS / "result.txt").write_text(report + "\n", encoding="utf-8", newline="\n")
    (DOCS / "abstract.txt").write_text(
        abstract() + "\n", encoding="utf-8", newline="\n"
    )
    print(report)
