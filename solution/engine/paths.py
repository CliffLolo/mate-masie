"""Where things live. The project's memory is in the project; session state
is in the plugin's data folder, keyed by the project's path."""
import hashlib
import os

PLUGIN = "mate-masie"
MEMORY = os.path.join(".claude", "memory")
INDEX = os.path.join(MEMORY, "MEMORY.md")


def project_dir(data=None):
    return os.path.realpath(os.environ.get("MATE_MASIE_PROJECT") or os.environ.get("CLAUDE_PROJECT_DIR")
                            or (data or {}).get("cwd") or os.getcwd())


def memory_dir(proj):
    return os.path.join(proj, MEMORY)


def data_dir():
    return os.environ.get("CLAUDE_PLUGIN_DATA") or os.path.join(
        os.path.expanduser("~"), ".claude", "plugins", "data", PLUGIN)


def state_dir(proj):
    key = hashlib.sha256(os.path.realpath(proj).encode("utf-8")).hexdigest()[:16]
    return os.path.join(data_dir(), "projects", key)
