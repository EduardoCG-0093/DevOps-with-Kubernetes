import os

from flask import Flask, render_template

app = Flask(__name__)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/favicon.ico")
def favicon():
    return app.send_static_file("images/favicon.svg")


def main():
    port = int(os.getenv("PORT", "8080"))
    print(f"Server started in port {port}", flush=True)
    app.run(host="0.0.0.0", port=port)
