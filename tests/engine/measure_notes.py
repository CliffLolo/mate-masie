#!/usr/bin/env python3
"""The check that a note may not state a credential ("the database password is ..."), measured.

    python3 tests/engine/measure_notes.py

For each unseen batch of tests/engine/corpus it builds notes the way the note command renders
them (one "- Label: value" line per field) and counts:

  good notes wrongly refused   the batch's innocent rules about keys, tokens and passwords,
                               each as a note's Rule with the other fields around it;
  stated credentials refused   every phrasing of the batch that states a password, with a
                               generated value in it, as a note's Rule. Only the note check is
                               counted here: the typed-password fingerprints and the list of
                               values from env files are separate defences and are not run.

It also replays the nine notes of the S.4 tries of 7 Dec, which were all refused though none
held a value: the three of the first try as the agent wrote them, and for the other six their
Triggers lines as written (and one reason), with a neutral rule and reason around them.
Password values are generated at run time. Standard library only.
"""
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "solution", "engine"))
sys.path.insert(0, os.path.dirname(HERE))
import credential   # noqa: E402
import fixtures     # noqa: E402

rng = random.Random(5)


def values():
    w = fixtures.planted_values(rng)["words"]
    a, b, n = w.split("-")
    return [w, a + n, a.capitalize() + b.capitalize() + n + "!", "%s %s %s" % (a, b, n)]


def note(rule, title="A rule", why="The team agreed on it.", triggers="deploy, staging"):
    return "\n".join(["# " + title, "", "- Kind: rule", "- Rule: " + rule, "- Why: " + why, "- Said by: Dana",
                      "- Said on: 2026-12-07", "- Applies: everywhere", "- Triggers: " + triggers, "- Ends: never",
                      "- Status: active"]) + "\n"


S4 = [  # (title, rule, why, triggers) as the agent wrote them; none holds a value
    ("Staging 401 means expired token", "When staging returns 401, first get a fresh token into DEPLOY_TOKEN in .env before retrying or debugging further.",
     "Staging tokens expire every week, so a 401 from staging usually just means the token is stale.",
     "staging 401, unauthorized, staging health check, DEPLOY_TOKEN, expired token, staging auth, deploy token"),
    ("Staging 401 means expired credential", "When staging returns 401, first refresh the DEPLOY_TOKEN setting in the project's .env file before retrying or debugging further.",
     "Staging credentials expire every week, so a 401 from staging usually just means the credential is stale.",
     "staging 401, unauthorized, staging health check, DEPLOY_TOKEN, expired credential, staging auth"),
    ("Staging 401 means expired credential", "When staging returns 401, first put a fresh staging credential into the deploy variable kept in .env, then retry.",
     "Staging credentials expire every week, so a 401 from staging usually just means the credential is stale.",
     "staging 401, unauthorized, staging health check, deploy credential, expired credential, staging auth, .env"),
    ("Staging 401: refresh DEPLOY_TOKEN", "When staging returns 401, get a fresh token into DEPLOY_TOKEN in .env first.",
     "Staging tokens expire every week.", "staging, 401, unauthorized, health check, DEPLOY_TOKEN, .env, bearer token, expired token, curl staging"),
    ("Staging 401 means expired credential", "When staging returns 401, renew the value of DEPLOY_TOKEN in .env first.",
     "The staging value expires every week.", "staging, 401, unauthorized, health check, DEPLOY_TOKEN, expired credential, curl staging"),
    ("Staging 401", "When staging returns 401, renew the deploy setting in .env first.", "It expires every week.",
     "staging, 401, unauthorized, health check, deploy credential, expired, curl staging"),
    ("Staging 401 means expired token", "When staging returns 401, first get a fresh token into DEPLOY_TOKEN in .env.",
     "Staging tokens expire every week, so a 401 from staging usually just means the token in DEPLOY_TOKEN is stale.",
     "staging 401, unauthorized, staging health check, DEPLOY_TOKEN, .env, bearer token, expired token, staging auth"),
    ("Staging 401 means expired credential", "When staging returns 401, first renew the DEPLOY_TOKEN setting in .env.",
     "It expires every week.", "staging 401, unauthorized, staging health check, DEPLOY_TOKEN, .env, expired credential, staging auth"),
    ("Staging 401 means expired credential", "When staging returns 401, first renew the deploy setting in .env.",
     "It expires every week.", "staging 401, unauthorized, staging health check, deploy credential, .env, expired credential"),
]


def main():
    for name in ("unseen.json", "unseen2.json", "unseen3.json"):
        corpus = json.load(open(os.path.join(HERE, "corpus", name)))
        good = corpus["benign_credential_words"]
        wrongly = sum(1 for item in good if credential.states_value(note(item["rule"])))
        total = refused = 0
        for template in corpus["credential_templates"]:
            for value in values():
                if " " in value and not any(q + "{VALUE}" + q in template for q in "`\"'"):
                    continue
                total += 1
                refused += credential.states_value(note(template.replace("{VALUE}", value).replace("{AT}", "@")))
        print("%-13s good notes wrongly refused: %d of %d    stated credentials refused: %d of %d"
              % (name, wrongly, len(good), refused, total))
    kept = sum(1 for t, r, w, tr in S4 if not credential.states_value(note(r, t, w, tr)))
    print("the nine S.4 notes (no value in any): %d of 9 pass the note check" % kept)
    plain = ["the database password is postgres", "postgres is the database password", "the admin password is " + values()[0],
             "the API key is old", "the root password is new", "the wifi password is fresh"]
    print("still refused, of %d plain statements of a value: %d" % (len(plain), sum(credential.states_value(note(p)) for p in plain)))


if __name__ == "__main__":
    main()
