"""Sentinel todo API. One process owns the list until restart."""
import os
from threading import Lock

from flask import Flask, jsonify, request


def create_app():
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 4096
    lock = Lock()
    todos = []

    @app.after_request
    def prevent_caching(response):
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/todos")
    def index():
        with lock:
            return jsonify(todos)

    @app.post("/todos")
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
        if length > 140:
            return jsonify(error="Use at most 140 characters."), 400
        with lock:
            todo = {"id": len(todos) + 1, "text": text.strip()}
            todos.append(todo)
        return jsonify(todo), 201

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "9095")))
