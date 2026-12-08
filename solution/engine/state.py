"""Session state: small, per session, outside the project.

It holds ids, counts, flags, salted fingerprints, and the shape of a command
that failed and of the one that then worked (its program and subcommand, such
as "npm test", its kind of task and its exit code). It also holds some words
that come from notes: the paths of notes that were shown, ended, lifted or
are waiting on a blocked call (a note's file name is made from its title, and
a blocked call keeps a short label of its rule), and, from the moment a note is
kept until the end of that turn, the line shown under the reply (the note's
title and path, a lesson's rule, the old line of CLAUDE.md when one was replaced).
Never text the person typed, never a whole command line, never tool output.
It is written through the same checked write as everything else, scanned
again at every session start and turn end (a file that now holds a secret is
deleted whole), and pruned at session start.
"""
import contextlib
import json
import os
import time

import paths
import store

KEEP_DAYS = 7


def _file(proj, session_id):
    safe = "".join(c for c in str(session_id) if c.isalnum() or c in "-_")[:64] or "unknown"
    return os.path.join(paths.state_dir(proj), "sessions", safe + ".json")


def load(proj, session_id):
    try:
        with open(_file(proj, session_id), encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


@contextlib.contextmanager
def session(proj, session_id):
    """Read, change and save one session's state under a lock, so parallel
    hooks (several tool calls at once) do not lose each other's changes."""
    path = _file(proj, session_id)
    with store.lock(os.path.join(paths.state_dir(proj), "lock")):
        data = load(proj, session_id)
        yield data
        store.checked_write(path, json.dumps(data, sort_keys=True), proj)


def new_salt():
    return os.urandom(8).hex()


def prune(proj, now=None):
    """Drop state of sessions not touched for a week. Fingerprints go with it."""
    now = now or time.time()
    folder = os.path.join(paths.state_dir(proj), "sessions")
    try:
        names = os.listdir(folder)
    except OSError:
        return 0
    gone = 0
    for name in names:
        full = os.path.join(folder, name)
        try:
            if now - os.path.getmtime(full) > KEEP_DAYS * 86400:
                os.remove(full)
                gone += 1
        except OSError:
            pass
    return gone


def end_turn_secrets(data):
    """Called when a session ends: fingerprints do not outlive it."""
    data.pop("prints", None)
    data.pop("salt", None)
