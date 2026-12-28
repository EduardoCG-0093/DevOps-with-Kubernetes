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
