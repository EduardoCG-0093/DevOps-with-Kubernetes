"""Sentinel todo API. PostgreSQL in the cluster, memory for offline tests."""
import os
from threading import Lock

from flask import Flask, jsonify, request


def create_app():
    app = Flask(__name__)
    path = os.environ["TODO_PATH"]
    limit = int(os.environ["TODO_MAX_LENGTH"])
    app.config["MAX_CONTENT_LENGTH"] = int(os.environ["MAX_CONTENT_LENGTH"])
    if min(limit, app.config["MAX_CONTENT_LENGTH"]) < 1 or not path.startswith("/") or path.startswith("//"):
        raise ValueError("Invalid todo configuration")
    store = os.getenv("TODO_STORE")
    if store is None and "KUBERNETES_SERVICE_HOST" not in os.environ:
        store = "memory"
    if store == "postgres":
        import psycopg
        from psycopg.rows import dict_row

        for key in ("PGHOST", "PGPORT", "PGDATABASE", "PGUSER", "PGPASSWORD",
                    "PGCONNECT_TIMEOUT", "PGOPTIONS"):
            if not os.environ.get(key):
                raise RuntimeError(f"Missing {key}")

        def query(statement, params=()):
            with psycopg.connect(row_factory=dict_row) as conn:
                return conn.execute(statement, params).fetchall()

        @app.errorhandler(psycopg.Error)
        def unavailable(exc):
            app.logger.warning("Todo database unavailable (%s)", type(exc).__name__)
            return jsonify(error="Todo database unavailable."), 503

    elif store == "memory" and "KUBERNETES_SERVICE_HOST" not in os.environ:
        lock = Lock()
        todos = []
    else:
        raise ValueError("Invalid TODO_STORE")

    @app.get("/ready")
    def ready():
        if store == "postgres":
            query("SELECT id FROM public.todos LIMIT 1")
        return "", 204

    @app.after_request
    def prevent_caching(response):
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get(path)
    def index():
        if store == "postgres":
            return jsonify(query("SELECT id, text FROM public.todos ORDER BY id"))
        with lock:
            return jsonify(todos)

    @app.post(path)
    def create():
        if not request.is_json:
            return jsonify(error="Expected application/json."), 415
        data = request.get_json(silent=True)
        text = data.get("text") if isinstance(data, dict) else None
        if not isinstance(text, str) or not text.strip():
            return jsonify(error="Enter a todo."), 400
        try:
            length = len(text.encode("utf-16-le")) // 2  # Match HTML maxlength.
        except UnicodeEncodeError:
            return jsonify(error="Invalid Unicode."), 400
        if "\x00" in text:
            return jsonify(error="Invalid text."), 400
        if length > limit:
            return jsonify(error=f"Use at most {limit} characters."), 400
        if store == "postgres":
            rows = query("INSERT INTO public.todos (text) VALUES (%s) RETURNING id, text",
                         (text.strip(),))
            return jsonify(rows[0]), 201
        with lock:
            todo = {"id": len(todos) + 1, "text": text.strip()}
            todos.append(todo)
        return jsonify(todo), 201

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host=os.environ["HOST"], port=int(os.environ["PORT"]))
