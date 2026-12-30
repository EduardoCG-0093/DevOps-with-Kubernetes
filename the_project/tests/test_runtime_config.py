"""Exercise 2.6. Run as a standalone script. No external requests or cluster."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from threading import Thread
from unittest.mock import patch

from werkzeug.serving import make_server

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "todo_backend")]


class RuntimeTest(unittest.TestCase):
    def test_runtime_configuration(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {
            "HOST": "127.0.0.1", "PORT": "19094", "EXERCISE_VERSION": "2.6",
            "ACCESS_METHOD": "local", "PUBLIC_URL": "http://127.0.0.1:19094/",
            "TODO_BACKEND_HOST": "127.0.0.1", "TODO_PROXY_TIMEOUT": "3",
            "REPOSITORY_URL": "https://example.org/repository",
            "TODO_PATH": "/tasks", "TODO_MAX_LENGTH": "5", "MAX_CONTENT_LENGTH": "256",
            "TODO_TIMEOUT_MS": "3400", "TODO_RETRY_MS": "2300",
            "IMAGE_CACHE_DIR": directory, "IMAGE_CACHE_TTL": "47", "IMAGE_TIMEOUT": "2",
            "IMAGE_RETRY_SECONDS": "13", "IMAGE_SOURCE_URL": "https://example.org/photos",
            "IMAGE_USER_AGENT": "RuntimeTest", "IMAGE_SIZE": "48", "IMAGE_MAX_BYTES": "65536",
        }):
            import main
            with make_server("127.0.0.1", 0, main.app) as server:
                os.environ["TODO_BACKEND_PORT"] = str(server.server_port)
                import the_project as frontend
                from the_project import image_cache
                self.assertEqual(frontend.PORT, 19094)
                self.assertEqual(image_cache.URL, "https://example.org/photos/48")
                self.assertEqual(frontend.cache.ttl, 47)
                client = frontend.app.test_client()
                page = client.get("/").get_data(as_text=True)
                for fragment in ('maxlength="5"', 'data-todo-path="/tasks"', 'data-retry-ms="2300"',
                                 'data-timeout-ms="3400"', 'data-image-retry="13"', 'width="48"',
                                 'href="https://example.org/repository"'):
                    self.assertIn(fragment, page)
                self.assertNotIn("TODO_BACKEND_HOST", page)
                thread = Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    self.assertEqual(client.get("/todos").status_code, 404)
                    self.assertEqual(client.post("/tasks", json={"text": "hello"}).status_code, 201)
                    self.assertEqual(client.post("/tasks", json={"text": "longer"}).status_code, 400)
                    self.assertEqual(client.get("/tasks").json, [{"id": 1, "text": "hello"}])
                finally:
                    server.shutdown()
                    thread.join()


if __name__ == "__main__":
    unittest.main(verbosity=2)
