import os
import shlex

from flask import Flask, render_template

app = Flask(__name__)

PORT = int(os.getenv("PORT", "8080"))
VERSION = os.getenv("EXERCISE_VERSION", "1.8")
METHOD = os.getenv("ACCESS_METHOD", "local").strip().lower()
URL = os.getenv("PUBLIC_URL", f"http://127.0.0.1:{PORT}/")

ACCESS = {
    "local": (
        "Verify the local Flask server.",
        "Start the local server",
        "uv run the-project",
        "LOCAL",
    ),
    "ingress": (
        "Verify access to Sentinel through the Kubernetes Ingress controller.",
        "Inspect the Ingress",
        "kubectl get ingress todo-app-ingress",
        "INGRESS",
    ),
    "nodeport": (
        "Verify access to Sentinel through the NodePort Service.",
        "Inspect the Service",
        "kubectl get service todo-app-svc",
        "NODEPORT",
    ),
}

if METHOD not in ACCESS:
    raise ValueError("ACCESS_METHOD must be local, ingress or nodeport")
if METHOD != "local" and not os.getenv("PUBLIC_URL"):
    raise ValueError("Set PUBLIC_URL to the browser URL for Kubernetes access")


@app.route("/")
def home():
    description, action, command, badge = ACCESS[METHOD]
    return render_template(
        "index.html",
        version=VERSION,
        lab_number=".".join(part.zfill(2) for part in VERSION.split(".")),
        description=description,
        action=action,
        command=command,
        badge=badge,
        curl_command=f"curl -i -- {shlex.quote(URL)}",
        log_command=(
            "Check the terminal running Flask"
            if METHOD == "local"
            else "kubectl logs deployment/todo-app --tail=15"
        ),
    )


@app.route("/favicon.ico")
def favicon():
    return app.send_static_file("images/favicon.svg")


def main():
    print(f"Server started in port {PORT}", flush=True)
    app.run(host=os.getenv("HOST", "0.0.0.0"), port=PORT)
