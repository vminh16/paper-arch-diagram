#!/usr/bin/env bash
# Install the paper-arch-diagram skill for every AI coding agent found on this machine.
#
#   bash install.sh                 # all detected agents
#   bash install.sh --only claude   # one agent: claude | codex | cursor | gemini | opencode | agents
#   bash install.sh --dry-run       # show what would be copied
#   bash install.sh --uninstall     # remove the copies this script made
#
# Run from a clone, or: curl -fsSL https://raw.githubusercontent.com/vminh16/paper-arch-diagram/main/install.sh | bash
set -euo pipefail

REPO="https://github.com/vminh16/paper-arch-diagram"
NAME="paper-arch-diagram"
ONLY="" DRY=0 UNINSTALL=0
while [ $# -gt 0 ]; do
  case "$1" in
    --only) ONLY="$2"; shift 2 ;;
    --dry-run) DRY=1; shift ;;
    --uninstall) UNINSTALL=1; shift ;;
    -h|--help) sed -n '2,9p' "$0"; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done

# Source: this checkout, or a shallow clone when piped from curl.
SRC_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" 2>/dev/null && pwd || true)"
if [ ! -f "$SRC_ROOT/skills/$NAME/SKILL.md" ]; then
  command -v git >/dev/null || { echo "git is required" >&2; exit 1; }
  TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
  git clone --depth 1 -q "$REPO" "$TMP/repo"
  SRC_ROOT="$TMP/repo"
fi
SKILL="$SRC_ROOT/skills/$NAME"

# agent id | marker dir that shows the agent is installed | skills dir
TARGETS="
claude|$HOME/.claude|$HOME/.claude/skills
codex|$HOME/.codex|$HOME/.codex/skills
cursor|$HOME/.cursor|$HOME/.cursor/skills
gemini|$HOME/.gemini|$HOME/.gemini/skills
opencode|$HOME/.config/opencode|$HOME/.config/opencode/skills
agents|$HOME/.agents|$HOME/.agents/skills
"

n=0
while IFS='|' read -r id marker dir; do
  [ -z "$id" ] && continue
  [ -n "$ONLY" ] && [ "$ONLY" != "$id" ] && continue
  [ -z "$ONLY" ] && [ ! -d "$marker" ] && continue
  dest="$dir/$NAME"
  if [ "$UNINSTALL" = 1 ]; then
    [ -d "$dest" ] || continue
    echo "remove  $id: $dest"
    [ "$DRY" = 1 ] || rm -rf "$dest"
  else
    echo "install $id: $dest"
    if [ "$DRY" = 0 ]; then
      mkdir -p "$dir"
      rm -rf "$dest"
      cp -R "$SKILL" "$dest"
      rm -rf "$dest/evals"   # test cases are for development only
    fi
  fi
  n=$((n + 1))
done <<EOF
$TARGETS
EOF

if [ "$n" = 0 ]; then
  echo "No supported agent found. Use --only <agent> to install anyway (see --help)."
  exit 1
fi
[ "$UNINSTALL" = 1 ] && exit 0

# Python dependencies of the drawing script.
if command -v python3 >/dev/null && ! python3 -c "import pptx, PIL" 2>/dev/null; then
  echo
  echo "The skill needs python-pptx and Pillow:  python3 -m pip install --user python-pptx Pillow"
fi
command -v soffice >/dev/null || echo "Optional: install LibreOffice (soffice) and poppler (pdftoppm) for PDF/PNG previews."
echo "Done. Ask your agent: \"draw the architecture of the model in this repo as a paper figure\"."
