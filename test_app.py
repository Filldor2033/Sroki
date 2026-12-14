"""Проверка веб-интерфейса с временной БД."""

import io
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from urllib.parse import urlencode
import app


class TestApp(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        old = app.DB
        self.addCleanup(setattr, app, "DB", old)
        app.DB = Path(tmp.name) / "test.db"

    def visit(self, post=None, query="", code=200, origin="http://" + app.HOST):
        body = urlencode(post or {}).encode()
        env = dict(
            HTTP_HOST=app.HOST,
            HTTP_ORIGIN=origin,
            PATH_INFO="/",
            REQUEST_METHOD="POST" if post else "GET",
            QUERY_STRING=query,
            CONTENT_LENGTH=str(len(body)),
        )
        env["wsgi.input"] = io.BytesIO(body)
        status = []
        result = app.app(env, lambda s, h: status.append(s))
        self.assertEqual(int(status[0][:3]), code)
        return result[0].decode()

    def test_completion(self):
        self.visit(dict(title="Лекция", due="2026-10-10"), code=303)
        self.assertIn("Лекция", self.visit())
        self.visit(dict(toggle=1), code=303)
        self.assertIn("Готово", self.visit())
        self.assertNotIn("Лекция", self.visit(query="open=1"))
        self.visit(dict(toggle=1), code=303)
        self.assertIn("Лекция", self.visit(query="open=1"))

    def test_order_and_text(self):
        for title, due in [("Доклад", "2026-02-20"), ("<тест>", "2026-02-02")]:
            self.visit(dict(title=title, due=due), code=303)
        html = self.visit()
        self.assertLess(html.index("&lt;тест&gt;"), html.index("Доклад"))
        self.assertIn("Просрочено", html)

    def test_validation(self):
        for title, due in [
            ("   ", "2026-01-01"),
            ("Зачёт", "2026-02-30"),
            ("я" * 121, "2026-01-01"),
        ]:
            self.visit(dict(title=title, due=due), code=400)
        self.assertIn("Заданий пока нет", self.visit())

    def test_origin(self):
        self.visit(dict(toggle=1), code=403, origin="http://example.invalid")
