"""Sentinel todo API. One process owns the list until restart."""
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
    lock = Lock()
    todos = []

    @app.after_request
    def prevent_caching(response):
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get(path)
    def index():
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
        if length > limit:
            return jsonify(error=f"Use at most {limit} characters."), 400
        with lock:
            todo = {"id": len(todos) + 1, "text": text.strip()}
            todos.append(todo)
        return jsonify(todo), 201

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host=os.environ["HOST"], port=int(os.environ["PORT"]))
