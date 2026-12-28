"""Documentation preflight for scripts/publish-release.sh. No network access."""
import posixpath
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

version, folder, notes, target = sys.argv[1:]
local = target == "WORKTREE"
base = f"docs/evidence/exercise-{version}"
repo = "https://github.com/EduardoCG-0093/DevOps-with-Kubernetes"
errors = []
warnings = []


def git(*args):
    return subprocess.check_output(["git", *args]).decode("utf-8")


def read(path):
    if path not in files:
        errors.append(f"Missing {path}")
        return ""
    text = Path(path).read_text(encoding="utf-8") if local else git("show", f"{target}:{path}")
    if not text.strip():
        errors.append(f"Empty {path}")
    return text


def links(path, text):
    # Check inline Markdown paths, ignoring examples inside fenced blocks.
    text = re.sub(r"(?ms)^ *```.*?^ *``` *$", "", text)
    found = []
    for image, raw in re.findall(r'(!?)\[[^\]\n]*\]\(<?([^\s)>]+)', text):
        url = urlsplit(raw)
        if url.scheme or url.netloc or not url.path:
            continue
        dest = posixpath.normpath(posixpath.join(posixpath.dirname(path), unquote(url.path)))
        if dest not in files and dest not in dirs:
            errors.append(f"{path} -> missing {dest}")
        found.append((image, dest))
    return found


if not re.fullmatch(r"[1-9]\d*\.[1-9]\d*", version):
    sys.exit("Invalid version")
if local:
    names = git("ls-files", "-z", "--cached", "--others", "--exclude-standard")
    files = {p for p in names.split("\0") if p and Path(p).is_file() and not Path(p).is_symlink()}
else:
    names = git("ls-tree", "-rz", target)
    files = {x.split("\t", 1)[1] for x in names.split("\0") if x.startswith("100")}
dirs = {str(parent) for f in files for parent in Path(f).parents}
print(f"Checking exercise {version} at {target}", flush=True)
v = re.escape(version)
root = read("README.md")


def prose(text):
    return re.sub(r"(?ms)^ *```.*?^ *``` *$", "", text)


def check_order(path, numbers):
    keys = [tuple(map(int, n.split("."))) for n in numbers]
    if not keys or keys != sorted(set(keys)):
        errors.append(f"{path}: missing, duplicate or unordered exercises: {numbers}")


def check_guides():
    # Compare numeric components so 1.10 follows 1.9.
    guides = {"README.md": prose(root)}
    for name in ("the_project", "log_output", "ping_pong"):
        path = f"{name}/README.md"
        guides[path] = prose(read(path))
    table = re.findall(r"(?m)^\|\s*(\d+\.\d+)\s*\|([^|]*)\|([^|]*)\|", guides["README.md"])
    check_order("README.md", [n for n, _, _ in table])
    steps = {}
    for n, title, submission in table:
        if not re.search(rf"/tree/{re.escape(n)}(?:/|\))", submission):
            errors.append(f"README.md: wrong submission tag for {n}")
        if "The Project" in title:
            match = re.search(r"\bStep +(\d+)\b", title)
            if not match:
                errors.append(f"README.md: missing Step for {n}")
            else:
                steps[n] = int(match[1])
    anchors = {}
    for path, text in guides.items():
        ids = set(re.findall(r'<a\s+id="([^"]+)"', text))
        for title in re.findall(r"(?m)^#{1,6} +(.+)$", text):
            slug = re.sub(r"[^\w -]", "", title.strip().lower()).replace(" ", "-")
            candidate, suffix = slug, 0
            while candidate in ids:
                suffix += 1
                candidate = f"{slug}-{suffix}"
            ids.add(candidate)
        anchors[path] = ids
        if path == "README.md":
            continue
        headings = re.findall(r"(?m)^## +Exercise +(\d+\.\d+)\b(.*)$", text)
        check_order(path, [n for n, _ in headings])
        if path == "the_project/README.md":
            for i, (n, title) in enumerate(headings, 1):
                if steps.get(n) != i or not re.search(rf"\bStep +{i}\b", title):
                    errors.append(f"{path}: expected Step {i} for exercise {n} in both guides")
            if list(steps) != [n for n, _ in headings]:
                errors.append("The Project exercises differ from the submission table")
    for path, text in guides.items():
        for raw in re.findall(r'\]\(<?([^\s)>]+)', text):
            url = urlsplit(raw)
            if url.scheme or url.netloc:
                continue
            dest = posixpath.normpath(posixpath.join(posixpath.dirname(path), unquote(url.path))) if url.path else path
            if dest not in files and dest not in dirs:
                warnings.append(f"{path}: review local target {dest}")
            if url.fragment and dest in anchors and unquote(url.fragment) not in anchors[dest]:
                errors.append(f"{path}: broken guide anchor {raw}")
    print(f"Reviewed exercise order and guide anchors in {len(guides)} READMEs")


check_guides()
rows = re.findall(rf"(?m)^\|\s*{v}\s*\|.*$", root)
expected = f"{repo}/tree/{version}" + (f"/{folder}" if folder else "")
if len(rows) != 1 or f"]({expected})" not in rows[0]:
    errors.append(f"README.md needs one submission row linking to {expected}")
links("README.md", "\n".join(x for x in root.splitlines() if re.search(rf"(?<![\d.]){v}(?![\d.])", x)))
body = read(notes)
if not re.match(r"^# +\S[^\n]*\n\s*\S", body):
    errors.append(f"{notes} needs a title and release body")
links(notes, body)
index = f"{base}/README.md"
links(index, read(index))
if not any(p.startswith(base + "/") and p.endswith((".txt", ".csv", ".json", ".log")) for p in files):
    errors.append(f"No evidence files under {base}")

apps = {"log_output", "ping_pong"} if version == "2.1" else set()
if folder:
    apps.add(folder.split("/")[0])
# Include other applications whose implementation changed since the last release.
ref = "HEAD" if local else target
tags = git("tag", "--merged", ref, "--sort=-v:refname").splitlines()
previous = next((t for t in tags if re.fullmatch(r"\d+\.\d+", t)
                 and tuple(map(int, t.split("."))) < tuple(map(int, version.split(".")))), None)
if previous and version not in tags:
    changed = set(git("diff", "--name-only", "-z", previous, ref).split("\0"))
    if local:
        changed.update(git("diff", "--name-only", "-z", "HEAD").split("\0"))
        changed.update(git("ls-files", "--others", "--exclude-standard", "-z").split("\0"))
    for p in changed:
        app = p.split("/")[0]
        if app in {"log_output", "ping_pong", "the_project"} and not p.endswith(".md"):
            apps.add(app)
elif not previous:
    warnings.append("No earlier reachable course tag. Review application coverage manually.")
if not apps:
    errors.append("Could not identify the application. Supply --path or check previous tags.")
for app in sorted(apps):
    path = f"{app}/README.md"
    doc = read(path)
    sections = re.findall(rf"(?ms)^## +Exercise +{v}(?=[ \t\n]|$)[^\n]*\n(.*?)(?=^## |\Z)", doc)
    if len(sections) != 1 or not sections[0].strip():
        errors.append(f"{path} needs one populated '## Exercise {version}' section")
        continue
    section = sections[0]
    refs = links(path, section)
    if not any(d == base or d.startswith(base + "/") for _, d in refs):
        errors.append(f"{path} needs an evidence link for {version}")
    if not any(img and d.startswith(f"docs/screenshots/exercise-{version}-") for img, d in refs):
        errors.append(f"{path} needs an embedded screenshot for {version}")
    if "```" not in section:
        warnings.append(f"{path} review reproduction steps and inline results")
    print(f"Reviewed {path}")
if not local and git("status", "--porcelain", "--untracked-files=all", "--", base, "scripts/dwk-evidence"):
    errors.append("Commit evidence and validator changes before checking the release commit")
elif "scripts/dwk-evidence" not in files:
    errors.append("Missing scripts/dwk-evidence")
elif subprocess.run([sys.executable, "-B", "scripts/dwk-evidence", "--check", version]).returncode:
    errors.append(f"dwk-evidence --check {version} failed")
for message in warnings:
    print("WARN:", message)
for message in errors:
    print("FAIL:", message)
if errors:
    sys.exit(1)
print("PASS: Documentation structure and evidence. Review technical accuracy manually.")
