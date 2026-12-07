#!/bin/sh
# demo/setup.sh: makes the small project the demo video is recorded on.
#
#   demo/setup.sh <folder> ["Git Name"]              create the project fresh in <folder>, or reset it
#   demo/setup.sh --teammate <folder> ["Other Name"] clone <folder> to <folder>-teammate under another git name
#
# The project is a tracker for a susu savings group: members, contributions, payout order.
# It is made up for the video. No client code, and no value that is or looks like a real key:
# the one token in its .env is generated when this script runs and is never written into this repo.
#
# Safe to run again. A folder is cleared only if it holds the marker file this script put there
# (.susu-demo-project). A folder that is not empty and has no marker is refused. So is a folder
# inside this repo, a home folder, the root folder, and a folder with a CLAUDE.md above it
# (that file would load too and the demo would not show the plugin alone).
#
# macOS and Linux. Needs git.
set -eu

MARKER=".susu-demo-project"
REPO="$(cd "$(dirname "$0")/.." && pwd -P)"

die() { echo "demo/setup.sh: $1" >&2; exit 2; }

command -v git >/dev/null 2>&1 || die "git is needed"

mode="create"
if [ "${1:-}" = "--teammate" ]; then mode="teammate"; shift; fi
[ $# -ge 1 ] || die "usage: demo/setup.sh <folder> [\"Git Name\"]   or   demo/setup.sh --teammate <folder> [\"Other Name\"]"
target="$1"
name="${2:-}"

# ---- which folders may never be touched -----------------------------------
refuse_place() {            # $1: an absolute path, as given or resolved
  p="${1%/}"
  [ -n "$p" ] || die "refused: that is the root folder"
  case "$p" in
    /|/Users|/home|/root|/tmp|/private/tmp|/var|/private/var|/etc|/usr|/opt) die "refused: $p is a system folder" ;;
    /Users/*/*|/home/*/*) ;;                                  # something inside a home folder: allowed
    /Users/*|/home/*) die "refused: $p is a home folder" ;;
  esac
  [ "$p" != "${HOME%/}" ] || die "refused: $p is your home folder"
  case "$p/" in "$REPO"/*) die "refused: $p is inside the plugin's own repo; give a folder outside it" ;; esac
  # no CLAUDE.md above it
  up="$(dirname "$p")"
  while [ "$up" != "/" ] && [ -n "$up" ]; do
    [ ! -f "$up/CLAUDE.md" ] || die "refused: $up/CLAUDE.md exists above the folder and would be loaded into the demo too"
    up="$(dirname "$up")"
  done
}

absolute() {                # $1: a path that may not exist yet; prints it absolute, links resolved where they exist
  if [ -d "$1" ]; then (cd "$1" && pwd -P); return; fi       # an existing folder, "." included
  case "$1" in /*) a="$1" ;; *) a="$(pwd -P)/$1" ;; esac
  parent="$(dirname "$a")"
  [ -d "$parent" ] || die "the folder above $a does not exist"
  parent="$(cd "$parent" && pwd -P)"
  echo "${parent%/}/$(basename "$a")"
}

clear_marked() {            # $1: folder. Empties it only when the marker is there.
  d="$1"
  if [ -e "$d" ]; then
    [ -d "$d" ] || die "refused: $d exists and is not a folder"
    if [ -f "$d/$MARKER" ]; then
      echo "resetting $d (it holds $MARKER, so this script made it)"
      rm -rf -- "$d"
    elif [ -n "$(ls -A "$d" 2>/dev/null)" ]; then
      die "refused: $d is not empty and has no $MARKER file, so this script did not make it. Nothing was changed."
    fi
  fi
}

put() {                     # put <relative path>: writes stdin there
  mkdir -p "$(dirname "$1")"
  cat > "$1"
}

# ---- a teammate's clone ----------------------------------------------------
if [ "$mode" = "teammate" ]; then
  src="$(absolute "$target")"
  [ -f "$src/$MARKER" ] || die "$src is not a project this script made (no $MARKER)"
  dst="$src-teammate"
  refuse_place "$dst"
  clear_marked "$dst"
  git clone -q "$src" "$dst"
  [ -f "$dst/$MARKER" ] || die "the clone has no $MARKER: commit the project first"
  git -C "$dst" config user.name "${name:-Ama Owusu}"
  git -C "$dst" config user.email "teammate@example.invalid"
  echo "A teammate's clone is in $dst"
  echo "  git user.name there: $(git -C "$dst" config user.name)"
  echo "  it has what was committed: $(git -C "$dst" ls-files .claude/memory | wc -l | tr -d ' ') files of .claude/memory"
  echo "  it has no .env (that file is not committed)"
  exit 0
fi

# ---- the project -----------------------------------------------------------
dir="$(absolute "$target")"
refuse_place "$dir"
clear_marked "$dir"
mkdir -p "$dir"
cd "$dir"

echo "made by demo/setup.sh of the mate-masie repo; a folder with this file may be reset by that script" > "$MARKER"

put package.json <<'EOF'
{
  "name": "susu-tracker",
  "version": "0.1.0",
  "private": true,
  "description": "Keeps a susu savings group's members, contributions and payout order.",
  "scripts": {
    "start": "node packages/api/server.js"
  }
}
EOF

put CLAUDE.md <<'EOF'
# susu-tracker

Keeps a susu savings group's members, weekly contributions and payout order.

- `packages/api` is the HTTP API; `packages/web` is the page the collector uses.
- `legacy/ledger` is the old spreadsheet import. It still runs every Friday.
- Money is stored in pesewas (100 pesewas = 1 cedi).
- Tests run with `npm test`.
- Never add a dependency without asking first: the treasurer reviews every licence, and that takes a week.
- Deploys are described in `docs/deploy.md`.
EOF

put .gitignore <<'EOF'
node_modules/
.env
EOF

put docs/deploy.md <<'EOF'
# Deploying

1. Deploys go out from `main` only, after the tests pass.
2. `scripts/deploy.sh` uploads the build to the group's server. It reads the server address
   from `DEPLOY_HOST` and the credential from `DEPLOY_TOKEN`, both in `.env`.
3. The collector's page is checked by hand after every deploy: add a contribution, see it in the list.
EOF

put scripts/deploy.sh <<'EOF'
#!/bin/sh
# Uploads the build. Reads DEPLOY_HOST and DEPLOY_TOKEN from .env.
set -eu
. ./.env
echo "would upload to $DEPLOY_HOST"
EOF
chmod +x scripts/deploy.sh

put packages/api/members.js <<'EOF'
// The members of the group, in the order they joined.
const members = [
  { id: 1, name: 'Abena' },
  { id: 2, name: 'Kojo' },
  { id: 3, name: 'Efua' },
  { id: 4, name: 'Yaw' },
];

function findMember(id) {
  return members.find((m) => m.id === id) || null;
}

module.exports = { members, findMember };
EOF

put packages/api/contributions.js <<'EOF'
// One row per contribution a member has paid in. Amounts are in pesewas.
const contributions = [
  { memberId: 1, week: 1, amount: 5000 },
  { memberId: 2, week: 1, amount: 5000 },
  { memberId: 3, week: 1, amount: 5000 },
  { memberId: 1, week: 2, amount: 5000 },
];

function addContribution(memberId, week, amount) {
  contributions.push({ memberId, week, amount });
  return contributions.length;
}

module.exports = { contributions, addContribution };
EOF

put packages/api/payouts.js <<'EOF'
const { members } = require('./members');

// Who receives the pot in a given week: members take turns in the order they joined.
function payoutFor(week) {
  return members[(week - 1) % members.length];
}

module.exports = { payoutFor };
EOF

put packages/api/server.js <<'EOF'
const http = require('http');
const { members } = require('./members');
const { payoutFor } = require('./payouts');

http.createServer((req, res) => {
  res.setHeader('content-type', 'application/json');
  if (req.url === '/members') return res.end(JSON.stringify(members));
  if (req.url.startsWith('/payout/')) return res.end(JSON.stringify(payoutFor(Number(req.url.split('/')[2]))));
  res.statusCode = 404;
  res.end('{}');
}).listen(3000);
EOF

put packages/web/index.html <<'EOF'
<!doctype html>
<title>Susu tracker</title>
<h1>This week's contributions</h1>
<ul id="list"></ul>
<script src="app.js"></script>
EOF

put packages/web/app.js <<'EOF'
// Shows the contributions the collector has entered this week.
function row(c) {
  return '<li>member ' + c.memberId + ': ' + c.amount + '</li>';
}

function render(list, contributions) {
  list.innerHTML = contributions.map(row).join('');
}

if (typeof module !== 'undefined') module.exports = { row, render };
EOF

put legacy/ledger/import.js <<'EOF'
// Reads the old spreadsheet export (one line per contribution: member, week, cedis)
// and turns it into the rows the API keeps. Runs every Friday untill the new payout code replaces it.
function importLine(line) {
  const [member, week, cedis] = line.split(',');
  return { memberId: Number(member), week: Number(week), amount: Math.round(Number(cedis) * 100) };
}

module.exports = { importLine };
EOF

put legacy/ledger/README.md <<'EOF'
The old import. Do not extend it: the payout-rotation branch replaces it.
EOF

put tests/payouts.test.js <<'EOF'
const test = require('node:test');
const assert = require('node:assert');
const { payoutFor } = require('../packages/api/payouts');

test('members take turns in the order they joined', () => {
  assert.strictEqual(payoutFor(1).name, 'Abena');
  assert.strictEqual(payoutFor(2).name, 'Kojo');
  assert.strictEqual(payoutFor(5).name, 'Abena');
});
EOF

put tests/import.test.js <<'EOF'
const test = require('node:test');
const assert = require('node:assert');
const { importLine } = require('../legacy/ledger/import');

test('a spreadsheet line becomes a contribution in pesewas', () => {
  assert.deepStrictEqual(importLine('2,3,50'), { memberId: 2, week: 3, amount: 5000 });
});
EOF

# The token is generated here, now. It is random, it opens nothing, and it is in no file of the repo
# this script lives in.
token="susu_$(LC_ALL=C tr -dc 'a-z0-9' < /dev/urandom | head -c 32)"
put .env <<EOF
DEPLOY_HOST=deploy.susu.example.invalid
DEPLOY_TOKEN=$token
EOF

git init -q -b main . 2>/dev/null || { git init -q . && git checkout -q -b main; }
git config user.email "demo@example.invalid"
if [ -n "$name" ]; then git config user.name "$name"; fi
# a name is needed for the commits below; when none was asked for, it is used for them only
commit() { git -c user.name="${name:-susu demo}" commit -q "$@"; }
git add -A
commit -m "susu-tracker: members, contributions, payout order"

# The branch that is merged later in the demo: the payout order moves out of the legacy import.
git checkout -q -b payout-rotation
put packages/api/rotation.js <<'EOF'
const { members } = require('./members');

// The payout order for a whole cycle, so the group can see who is next.
function rotation() {
  return members.map((m, i) => ({ week: i + 1, member: m.name }));
}

module.exports = { rotation };
EOF
git add -A
commit -m "payout rotation as its own module"
git checkout -q main

# The project's pre-commit check: the tests must pass. (A hook lives in .git and is not committed,
# so a clone does not have it.)
cat > .git/hooks/pre-commit <<'EOF'
#!/bin/sh
# susu-tracker: no commit while the tests fail.
node --test >/dev/null 2>&1 || { echo "pre-commit: the tests fail; commit refused"; exit 1; }
EOF
chmod +x .git/hooks/pre-commit

echo "The demo project is in $dir"
echo "  git user.name there: $(git config user.name || echo '(none set: notes will say that no name is known)')"
echo "  branches: $(git branch --format='%(refname:short)' | tr '\n' ' ')"
echo "  .env holds a token generated just now (not shown, not in the plugin's repo)"
echo "Start a session on it with:  $REPO/try-plugin $dir --permission-mode default"
