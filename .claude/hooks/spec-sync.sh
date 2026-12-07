#!/bin/sh
# Claude Code Stop hook (.claude/settings.json): ground rule 4, the spec and
# the code stay consistent. When the change set (uncommitted changes and
# commits not yet pushed) touches code but not the spec, it stops the agent
# once per change set and has it check the spec before it finishes.
set -eu

input=$(cat)
case $input in
  *'"stop_hook_active":true'* | *'"stop_hook_active": true'*) exit 0 ;;
esac
root=$(git rev-parse --show-toplevel 2>/dev/null) || exit 0
cd "$root"

upstream=$(git rev-parse --abbrev-ref --symbolic-full-name '@{upstream}' 2>/dev/null || true)
changed=$({
  git diff --name-only HEAD
  git ls-files --others --exclude-standard
  if [ -n "$upstream" ]; then git diff --name-only "$upstream...HEAD"; fi
} | sort -u)

# The spec: spec/ (in the template repository also template/spec/).
spec=$(printf '%s\n' "$changed" | grep -E '^(template/)?spec/' || true)
# Code: everything else, except files that tools write.
code=$(printf '%s\n' "$changed" | grep -vE '^(template/)?spec/|(^|/)\.copier-answers\.yml$|\.lock$|requirements_lock\.txt$' | grep . || true)
if [ -z "$code" ] || [ -n "$spec" ]; then
  exit 0
fi

# Once per change set: remember which one was checked.
ack=$(git rev-parse --git-path spec-sync-checked)
key=$({
  printf '%s\n' "$code"
  git diff HEAD
  git ls-files --others --exclude-standard | while IFS= read -r file; do
    git hash-object "$file"
  done
} | git hash-object --stdin)
if [ -f "$ack" ] && [ "$(cat "$ack")" = "$key" ]; then
  exit 0
fi
printf '%s\n' "$key" >"$ack"

{
  echo "Spec check (CLAUDE.md, ground rule 4): code changed, the spec did not:"
  printf '%s\n' "$code" | head -n 20 | sed 's/^/  /'
  echo "Before finishing, check the spec against this change: requirements,"
  echo "decisions, use cases and the Repository chapter (spec/repository/)."
  echo "- Behavior the spec describes changed: update the Repository chapter"
  echo "  yourself where it is generic; propose wording for spec/chapters/ to"
  echo "  the owner (the spec is written by people)."
  echo "- The spec is not affected: say so in one line of your report."
} >&2
exit 2
