import os
import time
from http.client import HTTPConnection, HTTPException

from flask import Flask, Response, render_template, request

from .image_cache import ImageCache, ImageUnavailable, RETRY_SECONDS, SIZE

app = Flask(__name__)

HOST = os.environ["HOST"]
PORT = int(os.environ["PORT"])
VERSION = os.environ["EXERCISE_VERSION"]
METHOD = os.environ["ACCESS_METHOD"].strip().lower()
URL = os.environ["PUBLIC_URL"]
REPOSITORY = os.environ["REPOSITORY_URL"]
TODO_PATH = os.environ["TODO_PATH"]
LIMIT = int(os.environ["TODO_MAX_LENGTH"])
TIMEOUT_MS = int(os.environ["TODO_TIMEOUT_MS"])
RETRY_MS = int(os.environ["TODO_RETRY_MS"])
app.config["MAX_CONTENT_LENGTH"] = int(os.environ["MAX_CONTENT_LENGTH"])
if not HOST or not 1 <= PORT <= 65535 or min(LIMIT, TIMEOUT_MS, RETRY_MS, app.config["MAX_CONTENT_LENGTH"]) < 1:
    raise ValueError("Invalid runtime settings")
if not TODO_PATH.startswith("/") or TODO_PATH.startswith("//") or chr(92) in TODO_PATH:
    raise ValueError("Expected a same-origin TODO_PATH")

cache = ImageCache()

if METHOD not in {"local", "ingress", "nodeport"}:
    raise ValueError("ACCESS_METHOD must be local, ingress or nodeport")
if METHOD != "local" and not os.getenv("PUBLIC_URL"):
    raise ValueError("Set PUBLIC_URL to the browser URL for Kubernetes access")


# In Kubernetes, Traefik routes the API path directly to the backend.
if METHOD == "local":
    backend_host = os.environ["TODO_BACKEND_HOST"]
    backend_port = int(os.environ["TODO_BACKEND_PORT"])
    proxy_timeout = int(os.environ["TODO_PROXY_TIMEOUT"])

    @app.route(TODO_PATH, methods=["GET", "POST"])
    def local_todos():
        conn = HTTPConnection(backend_host, backend_port, timeout=proxy_timeout)
        try:
            conn.request(request.method, TODO_PATH, body=request.get_data(),
                         headers={"Content-Type": request.content_type or "text/plain"})
            reply = conn.getresponse()
            return Response(reply.read(), status=reply.status,
                            content_type=reply.getheader("Content-Type"),
                            headers={"Cache-Control": "no-store"})
        except (OSError, HTTPException):
            return {"error": "Todo backend unavailable."}, 503
        finally:
            conn.close()


@app.get("/")
def home():
    return render_template(
        "index.html",
        version=VERSION,
        lab_number=".".join(part.zfill(2) for part in VERSION.split(".")),
        method=METHOD,
        public_url=URL,
        ttl=cache.ttl,
        repository=REPOSITORY, image_size=SIZE, image_retry=RETRY_SECONDS,
        todo_path=TODO_PATH, todo_limit=LIMIT, timeout_ms=TIMEOUT_MS, retry_ms=RETRY_MS,
    )


@app.get("/image")
def image():
    try:
        item = cache.get()
    except ImageUnavailable as error:
        app.logger.warning("Image unavailable: %s", error)
        return Response(
            "Snapshot unavailable. Please try again later.\n",
            status=503, mimetype="text/plain",
            headers={"Cache-Control": "no-store", "Retry-After": str(RETRY_SECONDS)},
        )

    response = Response(item.data, mimetype="image/jpeg")
    response.headers.update({
        "Cache-Control": "no-store",
        "X-Image-Cache": item.status,
        "X-Picsum-Id": item.image_id,
        "X-Saved-At": str(item.saved_at),
        "X-Remaining-Ms": str(max(0, int((item.expires_at - time.time()) * 1000))),
        "X-Retry-Seconds": str(RETRY_SECONDS),
    })
    return response


@app.route("/favicon.ico")
def favicon():
    return app.send_static_file("images/favicon.svg")


def main():
    print(f"Server started in port {PORT}", flush=True)
    app.run(host=HOST, port=PORT)
