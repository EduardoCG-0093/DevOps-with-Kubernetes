#!/usr/bin/env bash
# DWK course releases. Run inside the repository, or via the dwk-release function.
set -euo pipefail
die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
usage() {
    cat <<'HELP'
Usage: dwk-release VERSION [--verify | --docs-only | --dry-run | --publish | --resume] [--path DIR] [--notes FILE]
--verify checks a published annotated tag and main history without changing Git.
--docs-only checks local documentation without contacting GitHub.
Default: read-only preview. VERSION is a course tag such as 1.11.
--publish creates a new annotated tag and pushes main and tag together.
--resume reuses an existing annotated tag at HEAD after a partial failure.
--path selects the submission folder (default: repository root).
--notes defaults to docs/releases/VERSION.md. First line: # Release title
The rest of the Markdown file becomes the release body. Commit the file first.
Existing releases are never edited. No force push, commit or automatic cleanup.
HELP
}
[[ $# -gt 0 ]] || { usage; exit 2; }
case $1 in -h|--help) usage; exit 0;; esac
v=$1
shift
[[ $v =~ ^[1-9][0-9]*\.[1-9][0-9]*$ ]] || die 'Expected a version like 1.11'
mode=''
folder=''
notes="docs/releases/$v.md"
while (( $# )); do
    case $1 in
        --verify|--docs-only|--dry-run|--publish|--resume)
            [[ -z $mode ]] || die 'Choose one mode'
            mode=$1;;
        --path) folder=${2:?Missing directory}; shift;;
        --notes) notes=${2:?Missing notes file}; shift;;
        -h|--help) usage; exit 0;;
        *) die "Unknown option $1";;
    esac
    shift
done
mode=${mode:---dry-run}
owner=EduardoCG-0093
repo="$owner/DevOps-with-Kubernetes"
remote="git@github-pro:$repo.git"
ref="refs/tags/$v"
export GH_HOST=github.com GH_PROMPT_DISABLED=1 GIT_OPTIONAL_LOCKS=0
root=$(git rev-parse --show-toplevel) || die 'Run inside the DWK repository'
cd "$root"
[[ $(git remote get-url --all origin) == "$remote" &&
   $(git remote get-url --push --all origin) == "$remote" ]] || die 'Unexpected origin'
[[ $(git branch --show-current) == main ]] || die 'Expected main'
sha=$(git rev-parse --verify HEAD)
clean() {
    local status
    status=$(git status --porcelain --untracked-files=normal) || die 'Git status failed'
    [[ -z $status ]] || die 'Commit or resolve outstanding changes first'
}
[[ $mode == --dry-run || $mode == --docs-only || $mode == --verify ]] || clean
if [[ -n $folder ]]; then
    [[ $folder =~ ^[a-zA-Z0-9_-]+(/[a-zA-Z0-9_-]+)*$ ]] || die 'Invalid folder'
fi
check_docs() {
    python3 -B scripts/check-release-docs.py "$v" "$folder" "$notes" "$1" ||
        die 'Documentation check failed. Review the findings above.'
}
if [[ $mode == --docs-only ]]; then
    check_docs WORKTREE
    exit 0
fi
check_folder() {
    [[ -z $folder || $(git cat-file -t "$1:$folder" 2>/dev/null || true) == tree ]] || die 'Folder missing at target commit. Check path or fetch tags.'
}
if [[ $mode == --publish || $mode == --resume ]]; then
    ssh_status=0
    greeting=$(ssh -T git@github-pro 2>&1) || ssh_status=$?
    [[ $ssh_status == 1 && $greeting == *"Hi $owner! You've successfully authenticated,"* ]] ||
        die 'Could not confirm professional SSH identity. Check ssh -T git@github-pro'
fi
account=$(gh api user --jq .login)
[[ $account == "$owner" ]] || die "Unexpected GitHub account: $account"
info=$(gh repo view "$repo" --json nameWithOwner,viewerPermission --jq '.nameWithOwner + " " + .viewerPermission')
case "$info" in "$repo ADMIN"|"$repo MAINTAIN"|"$repo WRITE") ;; *) die "Check repository permission: $info";; esac
printf 'Mode: %s | %s | HEAD: %s\n' "$mode" "$info" "$sha"
remote_state() {
    local refs
    refs=$(git ls-remote origin refs/heads/main "$ref" "$ref^{}") || die 'SSH remote unavailable'
    main=$(awk '$2=="refs/heads/main"{print $1}' <<<"$refs")
    tag=$(awk -v r="$ref" '$2==r{print $1}' <<<"$refs")
    commit=$(awk -v r="$ref^{}" '$2==r{print $1}' <<<"$refs")
    [[ -n $main ]] || die 'Remote main missing'
}
release_state() {
    release=$(gh api --paginate "repos/$repo/releases?per_page=100" --jq         ".[] | select(.tag_name == \"$v\") | if .draft then \"draft\" elif .prerelease then \"prerelease\" else .html_url end") || die 'Release lookup failed'
}
show_urls() {
    printf 'Release: %s\nSubmission: https://github.com/%s/tree/%s%s\n' "$release" "$repo" "$v" "${folder:+/$folder}"
}
remote_state
release_state
if [[ $mode == --verify ]]; then
    [[ $release == "https://github.com/$repo/releases/tag/$v" ]] || die 'Expected a published stable release'
    [[ -n $tag && -n $commit && $(git cat-file -t "$ref") == tag ]] || die 'Expected local and remote annotated tags'
    [[ $(git rev-parse "$ref") == "$tag" && $(git rev-parse "$ref^{commit}") == "$commit" ]] || die 'Local and remote tags differ'
    [[ $main == "$sha" ]] || die 'Local HEAD and remote main differ'
    git merge-base --is-ancestor "$commit" "$main" || die 'Tagged commit missing from main history'
    check_folder "$commit"
    printf 'PASS: main %s | annotated tag %s at %s | stable release verified.\n' "$main" "$v" "$commit"
    show_urls
    exit 0
fi
if [[ -n $release ]]; then
    [[ $release == "https://github.com/$repo/releases/tag/$v" ]] || die "Review existing release: $release"
    [[ -n $tag ]] || die 'Release found but remote tag missing'
    check_folder "${commit:-$tag}"
    printf 'Already published at %s. No changes.\n' "${commit:-$tag}"
    show_urls
    exit 0
fi
check_folder "$sha"
check_docs "$sha"
git merge-base --is-ancestor "$main" "$sha" || die 'Fetch origin and review divergent main'
local_tag=$(git tag --list "$v")
if [[ -n $local_tag ]]; then
    [[ $(git cat-file -t "$ref") == tag && $(git rev-parse "$ref^{commit}") == "$sha" ]] || die 'Local tag must be annotated at HEAD'
fi
if [[ -n $tag ]]; then
    [[ $commit == "$sha" && $main == "$sha" ]] || die 'Remote tag or main differs from HEAD'
    [[ -z $local_tag || $(git rev-parse "$ref") == "$tag" ]] || die 'Tag objects differ'
fi
if [[ -n $tag || -n $local_tag ]]; then
    [[ $mode != --publish ]] || die 'Tag exists. Review before using --resume'
    printf 'Recovery: reuse existing tag %s\n' "$v"
else
    [[ $mode != --resume ]] || die 'No tag to resume'
    [[ $main != "$sha" ]] || echo 'Notice: main is already at this commit.'
    printf 'New annotated tag: %s\n' "$v"
fi
git log --oneline "$main..$sha"
git diff --check "$main" "$sha"
[[ $notes =~ ^[a-zA-Z0-9_./-]+\.md$ && $notes != /* && $notes != *..* ]] || die 'Use a relative Markdown path'
[[ $(git cat-file -t "$sha:$notes" 2>/dev/null || true) == blob ]] || die "Missing committed notes: $notes"
markdown=$(git show "$sha:$notes")
header=${markdown%%$'\n'*}
[[ $header == '# '* && $markdown == *$'\n'* ]] || die 'Expected # Title followed by Markdown notes'
title=${header#\# }
body=${markdown#*$'\n'}
[[ $title =~ [^[:space:]] && $body =~ [^[:space:]] ]] || die 'Empty title or notes'
printf 'Title: %s\nNotes: %s\n' "$title" "$notes"
if [[ $mode == --dry-run ]]; then
    status=$(git status --porcelain --untracked-files=normal) || die 'Git status failed'
    printf '%s\n' "$body"
    if [[ -z $status ]]; then
        echo 'Preview only. Working tree clean.'
    else
        printf '%s\n' "$status"
        echo 'Preview only. Working tree has pending changes. Publishing is blocked.'
    fi
    exit 0
fi
clean
[[ $(git rev-parse HEAD) == "$sha" && $(git branch --show-current) == main ]] || die 'HEAD changed'
if [[ -z $tag ]]; then
    [[ -n $local_tag ]] || git tag -a "$v" "$sha" -m "$title"
    expected=$(git rev-parse "$ref")
    git push --atomic --no-follow-tags origin "$sha:refs/heads/main" "$ref:$ref" || die 'Check remote state, then use --resume'
else
    expected=$tag
fi
remote_state
[[ $tag == "$expected" && $commit == "$sha" && $main == "$sha" ]] || die 'Remote verification failed'
printf '%s\n' "$body" | gh release create "$v" --repo "$repo" --verify-tag --title "$title" --notes-file - ||
    die 'Tag published. Check --dry-run, then --resume if needed.'
release_state
[[ $release == "https://github.com/$repo/releases/tag/$v" ]] || die 'Check release on GitHub before retrying'
remote_state
[[ $tag == "$expected" && $commit == "$sha" ]] || die 'Tag changed after publication'
show_urls
