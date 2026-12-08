"""The one write path. Nothing the plugin keeps reaches disk except through
`checked_write`, which runs the secrets filter first and refuses on a hit.
"""
import contextlib
import os
import time

import credential
import notes
import paths
import secretfilter


class Refused(Exception):
    """The text was not written. The message says what kind of thing was found, never the value."""


@contextlib.contextmanager
def lock(path, wait=3.0, stale=10.0):
    """A lock made with mkdir, which is atomic everywhere. A lock older than
    `stale` seconds is taken over: a crashed hook must not block the session.
    If the lock cannot be had in `wait` seconds the work goes on without it."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    start, held = time.time(), False
    while time.time() - start < wait:
        try:
            os.mkdir(path)
            held = True
            break
        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(path) > stale:
                    os.rmdir(path)
                    continue
            except OSError:
                pass
            time.sleep(0.02)
        except OSError:
            break
    try:
        yield
    finally:
        if held:
            try:
                os.rmdir(path)
            except OSError:
                pass


def checked_write(path, text, proj, prints=None, salt=None, values=None):
    """Write `text` to `path` (absolute), or raise Refused. Atomic: a reader
    sees the old file or the new one, never half of one."""
    found = secretfilter.find(text, proj, values)
    if not found and prints and credential.hit(text, prints, salt or ""):
        found = "a password or similar value the person typed in this session"
    if found:
        raise Refused(found)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def exempt_test(st):
    """From a session's state: the test for 'this value was found harmless at session start'.
    State holds salted hashes of those values, not the values."""
    hashes, salt = set((st or {}).get("exempt") or ()), (st or {}).get("exempt_salt") or ""
    if not hashes:
        return None
    return lambda value: credential.fingerprint(value, salt) in hashes


NOT_ENFORCED = ("none: no command or file change can be matched to this rule, so it is told where it applies but can "
                "never be refused or blocked by the plugin")


def state_enforcement(note):
    """A prohibition that nothing can watch says so on the note, in words, so that nobody reading
    it takes "Status: active" to mean it is guarded. With a guard, or a place a guard is made
    from, the line is not needed and is removed."""
    import guard
    forbids = notes.kind_of(note) == "prohibition" or guard.is_prohibition(note)
    if forbids and notes.is_active(note) and not guard.of(note):
        note["enforcement"] = NOT_ENFORCED
    else:
        note.pop("enforcement", None)


def save_note(proj, note, st=None):
    """Keep one note and rebuild the index. `st` is the session's state: it carries the
    fingerprints of typed passwords and the values found harmless at session start.
    Returns the note's path, relative to the project."""
    st = st or {}
    rel = notes.path_for(note)
    state_enforcement(note)
    text = notes.render(note)
    if credential.states_value(text):
        raise Refused("a statement of a password or key (say where it lives, not what it is)")
    values = secretfilter.refuse_list(proj, exempt_test(st))
    with lock(os.path.join(paths.state_dir(proj), "lock")):
        checked_write(os.path.join(proj, rel), text, proj, st.get("prints"), st.get("salt"), values)
        rebuild_index(proj, values)
    return rel


def change_note(proj, rel, change, st=None):
    """Read a note, change it and write it back as one step under the lock, so that
    several hooks running at once (parallel tool calls) each see the other's change.
    `change` gets the note as a dict and alters it. Returns the note as written."""
    st = st or {}
    values = secretfilter.refuse_list(proj, exempt_test(st))
    with lock(os.path.join(paths.state_dir(proj), "lock")):
        with open(os.path.join(proj, rel), encoding="utf-8", errors="replace") as f:
            note = notes.parse(f.read())
        if note is None:
            return None
        change(note)
        state_enforcement(note)
        checked_write(os.path.join(proj, rel), notes.render(note), proj, st.get("prints"), st.get("salt"), values)
        rebuild_index(proj, values)
    note["path"] = rel
    return note


def rebuild_index(proj, values=None):
    all_notes = notes.read_all(proj)
    if not all_notes and not os.path.isdir(paths.memory_dir(proj)):
        return
    try:
        checked_write(os.path.join(proj, paths.INDEX), notes.render_index(all_notes), proj, values=values)
    except Refused:
        pass     # a note holds something the filter refuses; the re-scan removes it and rebuilds


def mend_index(proj):
    """Rebuild the index when it is missing, differs from what the notes say, or holds
    merge-conflict markers. The notes are the source of truth; the index is produced from them."""
    if not os.path.isdir(paths.memory_dir(proj)):
        return False
    want = notes.render_index(notes.read_all(proj))
    try:
        with open(os.path.join(proj, paths.INDEX), encoding="utf-8", errors="replace") as f:
            have = f.read()
    except OSError:
        have = None
    if have == want:
        return False
    with lock(os.path.join(paths.state_dir(proj), "lock")):
        rebuild_index(proj)
    return True


def write_cleaned(path, lines, changed, proj, values=None):
    """For the re-scan of CLAUDE.md only. That file may hold lines the plugin did not write and
    must not touch, a secret among them, so the whole text cannot be put through `checked_write`
    (it would refuse, and the plugin's own line would keep its secret). What is checked here is
    every line the plugin is changing: none of them may hold anything the filter refuses."""
    for i in changed:
        found = secretfilter.find(lines[i], proj, values)
        if found:
            raise Refused(found)
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    os.replace(tmp, path)


def rescan(proj, st=None, cleaned=None):
    """Scan every file the plugin owns with today's filter and remove any line
    that now holds a secret (for instance a value added to .env after the note
    was written). A note that loses its rule line is removed. The lines the plugin
    wrote into CLAUDE.md are scanned first, while the notes that say which lines
    those are can still be read; their numbers are added to `cleaned` when it is given.
    Returns the number of lines removed or changed."""
    import instructions
    values = secretfilter.refuse_list(proj, exempt_test(st))
    in_file = instructions.rescan(proj, values)
    if cleaned is not None:
        cleaned.extend(in_file)
    base = paths.memory_dir(proj)
    if not os.path.isdir(base):
        return len(in_file) + rescan_state(proj, values)
    removed = len(in_file)
    for folder, _dirs, files in os.walk(base):
        for name in files:
            if not name.endswith(".md"):
                continue
            full = os.path.join(folder, name)
            try:
                with open(full, encoding="utf-8", errors="replace") as f:
                    lines = f.read().splitlines()
            except OSError:
                continue
            kept = [ln for ln in lines if not secretfilter.find(ln, proj, values)]
            if len(kept) == len(lines):
                continue
            removed += len(lines) - len(kept)
            text = "\n".join(kept) + "\n"
            if name != "MEMORY.md" and notes.parse(text) is None:
                os.remove(full)
            else:
                checked_write(full, text, proj, values=values)
    if removed:
        rebuild_index(proj, values)
    removed += rescan_state(proj, values)
    return removed


def rescan_state(proj, values):
    """The same scan for what the plugin keeps outside the project: session state and the
    counters. Such a file holds ids and flags, and also the paths of notes that were shown;
    a note's file name is made from its title, so a word that has since become a secret can
    sit in an old session's state. (Played on 6 Dec: scenario S.5 found exactly that.) A state
    file that hits the filter is deleted whole: nothing in it is needed to rebuild the memory."""
    gone = 0
    base = paths.state_dir(proj)
    for folder, _dirs, files in os.walk(base):
        for name in files:
            if not name.endswith(".json"):
                continue
            full = os.path.join(folder, name)
            try:
                with open(full, encoding="utf-8", errors="replace") as f:
                    text = f.read()
            except OSError:
                continue
            if secretfilter.find(text, proj, values):
                try:
                    os.remove(full)
                    gone += 1
                except OSError:
                    pass
    return gone
