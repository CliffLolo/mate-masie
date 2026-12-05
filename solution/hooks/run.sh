#!/bin/sh
# Launcher for every hook and for the `nsit note` command.
# SPIKE CODE (Sat 5 Dec): throwaway, replaced by the real engine.
#
# It must never hang, never open a dialog and never fail the session:
# if Python 3 cannot be started safely it says so once and exits 0.

# The extractor's nested model call sets this; a hook that sees it does nothing.
[ -n "${NSIT_NESTED:-}" ] && exit 0

event="${1:-}"
root=$(cd "$(dirname "$0")/.." 2>/dev/null && pwd)

py=$(command -v python3 2>/dev/null) || py=""

# On a Mac without the Command Line Tools, /usr/bin/python3 is a stub that
# opens an "install developer tools" dialog when run. Never run it unless
# xcode-select (which answers at once, with no dialog) says the tools exist.
if [ "$py" = "/usr/bin/python3" ] && [ "$(uname -s 2>/dev/null)" = "Darwin" ]; then
  dev=$(xcode-select -p 2>/dev/null) || dev=""
  if [ -z "$dev" ] || [ ! -x "$dev/usr/bin/python3" ]; then
    py=""
  fi
fi

if [ -z "$py" ]; then
  if [ "$event" = "SessionStart" ]; then
    printf '%s\n' '{"systemMessage":"never-say-it-twice: project memory is off in this session because Python 3 was not found (python3 on PATH, 3.9 or later). Nothing else is affected."}'
  fi
  if [ "$event" = "note" ]; then
    echo "never-say-it-twice: not kept, Python 3 was not found." >&2
  fi
  exit 0
fi

exec "$py" "$root/engine/spike.py" "$@"
