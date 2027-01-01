#!/bin/sh
# Claude Code PreToolUse hook (.claude/settings.json): ground rule 6, every
# session works in a git worktree of its own. The first edit of a session in
# the main checkout is refused with the way out; after that the agent may go
# on there, for the case that the owner asked for it.
set -eu

# A cloud session has a clone of its own.
[ "${CLAUDE_CODE_REMOTE:-}" != true ] || exit 0

input=$(cat)
field() {
  printf '%s' "$input" | sed -n "s/.*\"$1\"[[:space:]]*:[[:space:]]*\"\\([^\"]*\\)\".*/\\1/p" | head -n 1
}
file=$(field file_path)
[ -n "$file" ] || file=$(field notebook_path)
session=$(field session_id)

cd "${CLAUDE_PROJECT_DIR:-.}"
git_dir=$(git rev-parse --path-format=absolute --git-dir 2>/dev/null) || exit 0
common=$(git rev-parse --path-format=absolute --git-common-dir)
main=$(dirname "$common")
# Only files of the main checkout: none outside, none in a worktree within.
case $file in
  "$main"/.claude/worktrees/*) exit 0 ;;
  "$main"/*) ;;
  /*) exit 0 ;;
  *) [ "$git_dir" = "$common" ] || exit 0 ;;
esac

asked=$common/worktree-asked
if [ -f "$asked" ] && grep -qxF "$session" "$asked"; then
  exit 0
fi
printf '%s\n' "$session" >>"$asked"

{
  echo "Own worktree (CLAUDE.md, ground rule 6): this file is in the main"
  echo "checkout, which other sessions share. Work in a worktree of your own:"
  echo "use the EnterWorktree tool, or"
  echo "  git worktree add .claude/worktrees/<topic> -b <topic> origin/main"
  echo "The build cache is shared, so nothing is built again there."
  echo "Only if the owner asked for an edit in the main checkout, repeat it."
} >&2
exit 2
