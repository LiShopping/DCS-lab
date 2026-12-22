#!/usr/bin/env bash
# Check staged blobs only, including paths with whitespace or newlines.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
shopt -s nocasematch
git diff --cached --raw -z --no-abbrev --no-renames --no-ext-diff --diff-filter=AMT -- |
(
    status=0
    while IFS= read -r -d '' header && IFS= read -r -d '' path; do
        mode=${header#* }
        oid=${header% *}
        oid=${oid##* }
        case "$path" in
            assets/raw/*|assets/private/*|raw/*|survey/*|models/*|renders/*|delivery/*|scratch/*|tmp/*)
                printf '仅供本地使用，请移出暂存区：%s\n' "$path" >&2
                status=1
                continue ;;
        esac
        if [[ "$mode" == "160000 "* ]]; then continue; fi
        bytes=$(git cat-file -s "$oid")
        if (( bytes > 100 * 1024 * 1024 )); then
            printf '超过 100 MiB，请先拆分或精简：%s\n' "$path" >&2
            status=1
        elif (( bytes > 50 * 1024 * 1024 )); then
            printf '提示：%s 超过 50 MiB，建议拆分或压缩。\n' "$path" >&2
        fi
    done
    exit "$status"
)
