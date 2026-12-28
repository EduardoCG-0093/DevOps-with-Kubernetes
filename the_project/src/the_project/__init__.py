import os
import time
from http.client import HTTPConnection, HTTPException

from flask import Flask, Response, render_template, request

from .image_cache import ImageCache, ImageUnavailable, RETRY_SECONDS

app = Flask(__name__)

PORT = int(os.getenv("PORT", "8080"))
VERSION = os.getenv("EXERCISE_VERSION", "2.2")
METHOD = os.getenv("ACCESS_METHOD", "local").strip().lower()
URL = os.getenv("PUBLIC_URL", f"http://127.0.0.1:{PORT}/")

cache = ImageCache()

if METHOD not in {"local", "ingress", "nodeport"}:
    raise ValueError("ACCESS_METHOD must be local, ingress or nodeport")
if METHOD != "local" and not os.getenv("PUBLIC_URL"):
    raise ValueError("Set PUBLIC_URL to the browser URL for Kubernetes access")


# Local development only. In Kubernetes Traefik routes /todos directly.
if METHOD == "local":
    @app.route("/todos", methods=["GET", "POST"])
    def local_todos():
        if request.method == "POST" and (request.content_length or 0) > 4096:
            return {"error": "Payload too large."}, 413
        conn = HTTPConnection("127.0.0.1", 9095, timeout=4)
        try:
            conn.request(request.method, "/todos", body=request.get_data(),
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
    app.run(host=os.getenv("HOST", "0.0.0.0"), port=PORT)
