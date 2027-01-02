"""Create one reading reminder through the Todo API. Never retry a POST."""
import json
import os
from http.client import HTTPConnection, HTTPException, HTTPSConnection
from urllib.parse import quote, unquote, urlencode, urljoin, urlsplit


def request(url, env, data=None):
    # Read Location without following it or downloading the article.
    target = urlsplit(url)
    cls = {"https": HTTPSConnection, "http": HTTPConnection}[target.scheme]
    conn = cls(target.hostname, target.port, timeout=float(env["HTTP_TIMEOUT"]))
    path = target.path + ("?" + target.query if target.query else "")
    headers = {"User-Agent": env["WIKI_USER_AGENT"]}
    if data is not None:
        headers["Content-Type"] = "application/json"
    try:
        conn.request("POST" if data is not None else "GET", path,
                     json.dumps(data).encode() if data is not None else None, headers)
        response = conn.getresponse()
        body = response.read(65536) if response.status in (200, 201) else b""
        return response.status, response.getheader("Location"), body
    finally:
        conn.close()


def article(source, location, limit):
    base = urlsplit(source)
    page = urlsplit(urljoin(source, location))
    if page.scheme != "https" or page.netloc != base.netloc or not page.path.startswith("/wiki/"):
        return None
    title = unquote(page.path[len("/wiki/"):])
    if not title or ":" in title or any(ord(c) < 32 for c in title):
        return None
    url = f"https://{base.netloc}/wiki/" + quote(title.replace(" ", "_"), safe="/(),'-")
    text = "Read " + url
    return text if len(text) <= limit else None


def choose(env):
    source = env["WIKI_RANDOM"]
    limit = int(env["TODO_MAX_LENGTH"])
    status, location, _ = request(source, env)
    print("Special:Random HTTP", status)
    if status in (301, 302, 303, 307, 308) and location:
        text = article(source, location, limit)
        if text:
            return text
    if status in (403, 429) or status >= 500:
        raise RuntimeError(f"Wikipedia unavailable (HTTP {status})")
    # A long title must not be truncated. Ask for other main-namespace pages.
    params = urlencode(dict(action="query", list="random", rnnamespace=0,
                            rnfilterredir="nonredirects", rnlimit=5, format="json"))
    status, _, body = request(env["WIKI_API"] + "?" + params, env)
    print("MediaWiki random HTTP", status)
    if status == 200:
        for row in json.loads(body)["query"]["random"]:
            text = article(source, "/wiki/" + quote(row["title"]), limit)
            if text:
                return text
    raise RuntimeError("No usable article within the todo limit")


def main(env):
    text = choose(env)
    endpoint = env["TODO_ORIGIN"].rstrip("/") + env["TODO_PATH"]
    status, _, body = request(endpoint, env, {"text": text})
    print("POST", endpoint, "HTTP", status)
    if status != 201:
        raise RuntimeError("Todo creation failed")
    item = json.loads(body)
    if type(item.get("id")) is not int or item.get("text") != text:
        raise RuntimeError("Unexpected API response")
    print("Created:", json.dumps(item))


if __name__ == "__main__":
    try:
        main(os.environ)
    except (OSError, HTTPException, RuntimeError, KeyError, ValueError) as exc:
        raise SystemExit(f"FAIL: {exc}") from None
