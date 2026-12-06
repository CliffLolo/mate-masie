"""Test only. Writes, for one hook event, which login variables this hook process can see:
the name and the length of the value, never the value. The file to write is named in PROBE_OUT."""
import json
import os
import sys

NAMES = ["CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CONFIG_DIR", "PROBE_PLAIN"]
out = os.environ.get("PROBE_OUT")
if out:
    with open(out, "a") as f:
        f.write(json.dumps({"event": sys.argv[1] if len(sys.argv) > 1 else "",
                            "seen": {n: len(os.environ[n]) if n in os.environ else None for n in NAMES}}) + "\n")
