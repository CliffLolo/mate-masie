#!/bin/sh
# Everything that needs a login given in the environment, in one sitting, in this order:
#   1. R.10 and R.11 with the plugin installed from a fresh clone (tests/installed.py)
#   2. the interactive suite in a Linux container (tests/linux/Dockerfile)
# The token is never printed, never put in an image and never written to a file: the container
# gets it at run time by name. Run from the repo's top folder:   sh tests/token-sitting.sh
set -u
cd "$(dirname "$0")/.." || exit 1
if [ -z "${CLAUDE_CODE_OAUTH_TOKEN:-}" ] && [ -z "${ANTHROPIC_API_KEY:-}" ]; then
  echo "No login in the environment (CLAUDE_CODE_OAUTH_TOKEN). Nothing was run."
  exit 2
fi
echo "== 1. installed copy: R.10 and R.11"
python3 tests/installed.py
echo "== 2. Linux container: build (no credential goes into the image)"
docker build -q --platform linux/arm64 -t nsit-linux tests/linux >/dev/null || { echo "image build failed"; exit 1; }
echo "== 2. Linux container: the interactive suite"
docker run --rm --platform linux/arm64 -e CLAUDE_CODE_OAUTH_TOKEN -e ANTHROPIC_API_KEY -e NSIT_RESULTS=/out \
  -v "$PWD":/repo:ro -v "$PWD/tests/results":/out nsit-linux sh -c '
    printf "%s" "{\"hasCompletedOnboarding\": true, \"theme\": \"dark\"}" > "$HOME/.claude.json"
    uname -sm; python3 --version; claude --version
    PYTHONDONTWRITEBYTECODE=1 python3 /repo/tests/interactive.py --only 1.1,2.1,2.2,3.1b,4.1,5.1,6.10,E.2 --run linux'
echo "== done: the token is no longer needed and can be revoked now"
