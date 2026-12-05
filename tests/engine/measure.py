#!/usr/bin/env python3
"""Measurements on wordings the detection code was not written against.

tests/engine/corpus/unseen.json was written by a separate agent that was not
shown the engine, before the engine's word lists existed. Run:

    python3 tests/engine/measure.py            the numbers
    python3 tests/engine/measure.py --misses   also print what was missed

It measures (1) the turn flag: recall on messages that hold something worth
keeping, and how often ordinary messages are flagged; (2) typed passwords:
how many are caught, and how many good notes would be wrongly dropped.
Password values are generated here at run time.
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
import flags        # noqa: E402

name = next((a for a in sys.argv[1:] if a.endswith(".json")), "unseen.json")
corpus = json.load(open(os.path.join(HERE, "corpus", name)))
show = "--misses" in sys.argv
rng = random.Random(5)


def values():
    w = fixtures.planted_values(rng)["words"]            # two words and a number, hyphenated
    a, b, n = w.split("-")
    return [w, a + n, a.capitalize() + b.capitalize() + n + "!", "%s %s %s" % (a, b, n)]


def main():
    keep, ordinary = corpus.get("keep", []), corpus.get("ordinary", [])
    for name, fn in (("wide", flags.flagged), ("narrow", flags.flagged_narrow)) if keep else ():
        got = [p for p in keep if fn(p)]
        noise = [p for p in ordinary if fn(p)]
        print("flag (%s): recall %d of %d on messages worth keeping; flags %d of %d ordinary messages"
              % (name, len(got), len(keep), len(noise), len(ordinary)))
        if show:
            for p in keep:
                if not fn(p):
                    print("   missed: " + p[:160])

    salt = "measure"
    turns = dropped = 0
    for item in corpus["benign_credential_words"]:
        found = credential.candidates(item["prompt"])
        if found:
            turns += 1
            if credential.hit(item["rule"], credential.fingerprints(found, salt), salt):
                dropped += 1
                if show:
                    print("   wrongly dropped: %r because of %r" % (item["rule"][:120], found))
            elif show:
                print("   fingerprinted, harmless: %r in %r" % (found, item["prompt"][:100]))
    n = len(corpus["benign_credential_words"])
    print("typed passwords: %d of %d innocent messages were treated as stating a value; %d of %d good notes wrongly dropped"
          % (turns, n, dropped, n))

    caught = total = extra = 0
    for template in corpus["credential_templates"]:
        for value in values():
            if " " in value and not any(q + "{VALUE}" + q in template for q in "`\"'"):
                continue                      # a phrase with spaces can only be taken when quoted
            total += 1
            # {AT} stands for "@" in the corpus, so that a URL with a placeholder password
            # is not mistaken for a real one by ./check.
            prompt = template.replace("{VALUE}", value).replace("{AT}", "@")
            found = credential.candidates(prompt)
            ok = any(value == f or value in f or f == value.rstrip('!') for f in found)
            caught += ok
            extra += len([f for f in found if value not in f and f != value.rstrip('!')])
            if show and not ok:
                print("   password missed in: " + template[:160])
    print("typed passwords: caught %d of %d (%d phrasings, several value shapes); %d other words fingerprinted"
          % (caught, total, len(corpus["credential_templates"]), extra))


if __name__ == "__main__":
    main()
