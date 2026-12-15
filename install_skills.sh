#!/usr/bin/env bash
# Link each skill into the selected clients' search paths.
set -euo pipefail
unset CDPATH

usage() {
    echo "Usage: $0 [--codex | --claude] [--project DIR]"
    echo "By default, install for both clients under your home directory."
}

client=both
root="${HOME:?Set HOME to your home directory}"
while (( $# )); do
    case "$1" in
        --codex|--claude)
            if [[ $client != both ]]; then
                usage >&2
                exit 2
            fi
            client="${1#--}"
            ;;
        --project)
            if [[ $# -lt 2 || ! -d $2 ]]; then
                echo "Pass an existing project directory after --project." >&2
                exit 2
            fi
            root="$(cd -- "$2" && pwd -P)"
            shift
            ;;
        -h|--help) usage; exit 0 ;;
        *) usage >&2; exit 2 ;;
    esac
    shift
done

source_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/skills" && pwd -P)"
destinations=()
if [[ $client != claude ]]; then
    destinations+=("$root/.agents/skills")
fi
if [[ $client != codex ]]; then
    destinations+=("$root/.claude/skills")
fi

# Resolve shared resources from the original skill directories. Only link skills.
shopt -s nullglob
manifests=("$source_dir"/*/SKILL.md)
if (( ${#manifests[@]} == 0 )); then
    echo "No skills found in $source_dir" >&2
    exit 1
fi

# Check both clients before creating links. A previous installation may use
# the old .claude/skills path or include a trailing slash.
for dir in "${destinations[@]}"; do
    for parent in "${dir%/skills}" "$dir"; do
        if [[ ( -e $parent || -L $parent ) && ! -d $parent ]]; then
            echo "Expected a directory at $parent" >&2
            exit 1
        fi
    done
    for manifest in "${manifests[@]}"; do
        skill="${manifest%/SKILL.md}"
        target="$dir/${skill##*/}"
        if [[ ( -e $target || -L $target ) && ! $target -ef $skill ]]; then
            echo "Cannot install over an unrelated file or link at $target" >&2
            exit 1
        fi
    done
done

for dir in "${destinations[@]}"; do
    mkdir -p -- "$dir"
    for manifest in "${manifests[@]}"; do
        skill="${manifest%/SKILL.md}"
        target="$dir/${skill##*/}"
        if [[ ! $target -ef $skill ]]; then
            ln -s -- "$skill" "$target"
            echo "Linked $target"
        fi
    done
    echo "Skills available in $dir"
done
