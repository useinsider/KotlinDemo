#!/usr/bin/env bash
# Runs the Insider Android push audit (read-only). Needs Python 3 only.
#
#   run-audit.sh [--report FILE] [PROJECT_PATH]
#
# A plain-text copy of the output is saved to FILE (default: <cache>/last-report.txt).
#
# Exit codes: 0 no failures, 1 failures found, 2 the tool could not run.

set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TOOL="$SCRIPT_DIR/../tools/audit/insider_android_audit.py"
CACHE="${INSIDER_AUDIT_CACHE:-$HOME/Library/Caches/insider-android-audit}"

REPORT=""
ARGS=()
while [ $# -gt 0 ]; do
  case "$1" in
    --report) REPORT="$2"; shift 2 ;;
    *) ARGS+=("$1"); shift ;;
  esac
done
[ ${#ARGS[@]} -gt 0 ] || ARGS=("$(pwd)")

if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: Python 3 was not found. Install it (for example: xcode-select --install, or brew install python) and try again." >&2
  exit 2
fi

OUTPUT="$(python3 "$TOOL" "${ARGS[@]}" 2>&1)"
STATUS=$?
printf '%s\n' "$OUTPUT"

REPORT="${REPORT:-$CACHE/last-report.txt}"
mkdir -p "$(dirname "$REPORT")"
printf '%s\n' "$OUTPUT" | sed $'s/\x1b\\[[0-9;]*m//g' > "$REPORT"
echo "Report saved to: $REPORT" >&2
exit "$STATUS"
