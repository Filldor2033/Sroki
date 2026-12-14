"""Сроки. Однопользовательский учебный органайзер."""

from datetime import date
from html import escape
from pathlib import Path
import sqlite3
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server

DB = Path(__file__).with_name("tasks.sqlite3")
HOST = "127.0.0.1:8765"


def update(db, form):
    """Добавить задание или переключить отметку о выполнении."""
    if "toggle" in form:
        key = int(form["toggle"][0])
        if not 0 < key <= 2**63 - 1:
            raise ValueError
        db.execute("UPDATE task SET done=1-done WHERE id=?", (key,))
        return
    title = form["title"][0].strip()
    due = date.fromisoformat(form["due"][0])
    if not 1 <= len(title) <= 120:
        raise ValueError
    db.execute("INSERT INTO task(title,due) VALUES (?,?)", (title, due.isoformat()))


def page(db, only_open):
    """Показать задачи по сроку и выделить просроченные."""
    today = date.today().isoformat()
    tasks = db.execute(
        "SELECT id,title,due,done FROM task WHERE done=0 OR ? ORDER BY done,due,id",
        (not only_open,),
    ).fetchall()
    rows = []
    for key, title, due, done in tasks:
        status = (
            "Готово"
            if done
            else "Просрочено"
            if due < today
            else "Сегодня"
            if due == today
            else "В плане"
        )
        label = "Вернуть" if done else "Выполнено"
        rows.append(f"""<li><div><strong>{escape(title)}</strong>
        <small class="{"late" if not done and due < today else ""}">{date.fromisoformat(due):%d.%m.%Y} · {status}</small></div>
        <form method="post"><button name="toggle" value="{key}">{label}</button></form></li>""")
    return f"""<!doctype html><html lang="ru"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Сроки — учебный план</title><style>
    body{{font:17px/1.5 system-ui;background:#f2f5f4;color:#142d34;margin:6vh auto;padding:0 5%;max-width:820px}}
    h1{{font-size:52px;letter-spacing:-2px;margin:0}}p,small{{color:#42616b}}
    .add,li,nav{{display:flex;align-items:center;gap:12px;flex-wrap:wrap}}
    input,button{{font:inherit;border:1px solid #aac3bf;padding:10px;border-radius:8px;max-width:90%}}
    button{{background:#006354;color:white;cursor:pointer}}li button{{color:#006354;background:white}}
    .name{{flex:1;min-width:170px}}nav{{margin-top:32px}}a{{color:#006354}}ul{{padding:0}}
    li{{justify-content:space-between;padding:18px 20px;background:white;border-bottom:1px solid #d5e0dc}}
    small{{display:block}}strong{{overflow-wrap:anywhere}}.late{{color:#ab302c}}
    </style><main><h1>Сроки</h1><p>Учебные задания по дате сдачи</p>
    <form class="add" method="post">
    <input class="name" name="title" aria-label="Задание" maxlength="120" placeholder="Что нужно сделать?" required>
    <input name="due" aria-label="Срок сдачи" type="date" value="{today}" required>
    <button>Добавить</button></form>
    <nav><a href="/">Все задания</a><a href="/?open=1">Осталось выполнить</a></nav>
    <ul>{"".join(rows) or "<p>Заданий пока нет.</p>"}</ul></main></html>"""


def app(env, start):
    """Принять локальный запрос, проверить поля и вернуть страницу."""

    def reply(status, body="", headers=()):
        start(
            status,
            [
                ("Content-Type", "text/html; charset=utf-8"),
                ("Cache-Control", "no-store"),
                *headers,
            ],
        )
        return [body.encode()]

    if env.get("HTTP_HOST") != HOST or env.get("PATH_INFO") != "/":
        return reply("404 Not Found", "Страница не найдена")
    try:
        db = sqlite3.connect(DB)
        try:
            with db:
                db.execute("""CREATE TABLE IF NOT EXISTS task(
                    id INTEGER PRIMARY KEY, title TEXT NOT NULL, due TEXT NOT NULL,
                    done INTEGER NOT NULL DEFAULT 0 CHECK(done IN (0,1)))""")
                if env["REQUEST_METHOD"] == "POST":
                    if env.get("HTTP_ORIGIN") != "http://" + HOST:
                        return reply(
                            "403 Forbidden", "Откройте приложение по локальному адресу"
                        )
                    size = int(env.get("CONTENT_LENGTH") or "0")
                    if not 0 < size <= 4096:
                        raise ValueError
                    update(db, parse_qs(env["wsgi.input"].read(size).decode()))
                elif env["REQUEST_METHOD"] == "GET":
                    return reply(
                        "200 OK", page(db, env.get("QUERY_STRING") == "open=1")
                    )
                else:
                    return reply("405 Method Not Allowed", "Метод не поддерживается")
            return reply(
                "303 See Other",
                headers=[
                    (
                        "Location",
                        "/?open=1" if env.get("QUERY_STRING") == "open=1" else "/",
                    )
                ],
            )
        finally:
            db.close()
    except (ValueError, KeyError):
        return reply(
            "400 Bad Request", 'Проверьте название и дату. <a href="/">Вернуться</a>'
        )
    except sqlite3.Error:
        return reply(
            "500 Internal Server Error", "Проверьте доступ к файлу tasks.sqlite3"
        )


if __name__ == "__main__":
    with make_server("127.0.0.1", 8765, app) as server:
        print("Откройте http://" + HOST + "/")
        server.serve_forever()
