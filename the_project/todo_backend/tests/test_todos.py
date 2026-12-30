import os
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from unittest.mock import patch

with patch.dict(os.environ, TODO_PATH="/todos", TODO_MAX_LENGTH="140", MAX_CONTENT_LENGTH="4096"):
    from main import create_app


class TodoTests(unittest.TestCase):
    def setUp(self):
        settings = patch.dict(os.environ, TODO_PATH="/todos", TODO_MAX_LENGTH="140", MAX_CONTENT_LENGTH="4096")
        settings.start()
        self.addCleanup(settings.stop)
        self.app = create_app()
        self.client = self.app.test_client()

    def test_roundtrip(self):
        self.assertEqual(self.client.get("/todos").json, [])
        result = self.client.post("/todos", json={"text": "  Learn DNS  "})
        self.assertEqual(result.status_code, 201)
        self.assertEqual(result.json, {"id": 1, "text": "Learn DNS"})
        for _ in range(2):
            response = self.app.test_client().get("/todos")
            self.assertEqual(response.json, [result.json])
            self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_runtime_settings(self):
        with patch.dict(os.environ, TODO_PATH="/tasks", TODO_MAX_LENGTH="3", MAX_CONTENT_LENGTH="128"):
            client = create_app().test_client()
            self.assertEqual(client.get("/todos").status_code, 404)
            self.assertEqual(client.post("/tasks", json={"text": "abc"}).status_code, 201)
            self.assertEqual(client.post("/tasks", json={"text": "abcd"}).status_code, 400)
            self.assertEqual(client.post("/tasks", json={"text": "a"*150}).status_code, 413)

    def test_limit(self):
        for value in ["a" * 140, "🚀" * 70]:
            self.assertEqual(self.client.post("/todos", json={"text": value}).status_code, 201)
        for value in ["a" * 141, "🚀" * 71, "", "   ", 42, None]:
            self.assertEqual(self.client.post("/todos", json={"text": value}).status_code, 400)

    def test_bad_input(self):
        post = self.client.post
        self.assertEqual(post("/todos", data="text").status_code, 415)
        self.assertEqual(post("/todos", data="{", content_type="application/json").status_code, 400)
        self.assertEqual(post("/todos", json={"text": "x"*5000}).status_code, 413)
        self.assertEqual(self.client.get("/todos").json, [])

    def test_concurrent(self):
        def add(i):
            return self.app.test_client().post("/todos", json={"text": str(i)}).json["id"]
        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertEqual(sorted(pool.map(add, range(20))), list(range(1, 21)))

    def test_restart(self):
        self.client.post("/todos", json={"text": "Temporary"})
        self.assertEqual(create_app().test_client().get("/todos").json, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
