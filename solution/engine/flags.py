"""Flagging a turn: might this message hold something worth keeping?

The flag decides nothing any more. Until 7 Dec it decided whether a turn in which
the agent recorded nothing was held open once; played on 200 unseen messages that
held 27 of 100 ordinary turns and rescued no decision, so a turn is now held only
when the note command was tried and did not run. The flag is still counted per
turn (yes or no) in the plugin's own totals, and measured by the test tools. Measured on
wordings the lists were not written against (tests/engine/measure.py); the
numbers are in docs/design.md section 8.
"""
import re

# Each group is one reason a message may carry something durable.
GROUPS = {
    "choice": r"\b(?:use|using|uses|switch\w*|mov(?:e|ed|ing)\s+(?:to|off|away)|migrat\w*|go(?:ing|es)?\s+with|went\s+with|"
              r"stick\w*\s+(?:with|to)|settl\w+\s+on|land\w*\s+on|end\w*\s+up|decid\w+|agree\w*|chose|chosen|choos\w+|"
              r"pick\w*|prefer\w*|standardi[sz]\w+|adopt\w*|drop\w*|ditch\w*|replac\w+|deprecat\w+|retir\w+|"
              r"instead|rather\s+than|in\s+favou?r\s+of|over|not\s+\w+|no\s+longer|no\s+more|anymore|any\s+more)\b",
    "rule": r"\b(?:always|never|don'?t|do\s+not|doesn'?t|must(?:n'?t)?|should(?:n'?t)?|shall|need(?:s|ed)?\s+to|ha(?:s|ve)\s+to|"
            r"make\s+sure|ensure|remember|keep\s+in\s+mind|note\s+that|fyi|btw|by\s+the\s+way|heads?\s+up|rule|convention|"
            r"policy|standard|guideline|practice|only|avoid\w*|forbid\w*|banned|allowed|supposed\s+to|expected\s+to|"
            r"off[\s-]limits|off\s+the\s+table|hands\s+off|leave\s+\w+(?:\s+\w+)?\s+alone|touch|frozen|freeze|locked|"
            r"from\s+now\s+on|going\s+forward|in\s+future|every\s+time|each\s+time|whenever|by\s+default|default)\b",
    "condition": r"\b(?:until|till|for\s+now|for\s+the\s+(?:time\s+being|moment)|temporar\w+|while|once|as\s+long\s+as|"
                 r"as\s+soon\s+as|after|before|unless|this\s+(?:sprint|week|month|quarter|release)|by\s+(?:monday|tuesday|"
                 r"wednesday|thursday|friday|saturday|sunday|tomorrow|next\s+\w+|end\s+of)|meanwhile|in\s+the\s+meantime|"
                 r"interim|stopgap|placeholder)\b",
    "correction": r"(?:^|[.!?]\s+)(?:no|nope|nah|wrong|actually|wait|stop|hold\s+on|hang\s+on)\b|"
                  r"\b(?:that'?s\s+(?:not|wrong)|not\s+like\s+that|i\s+(?:said|told|asked|meant)|again|you\s+keep|keeps?|"
                  r"why\s+did\s+you|should\s+have|shouldn'?t\s+have|undo|revert|like\s+i\s+said|as\s+i\s+said|told\s+you|"
                  r"once\s+more|last\s+time|every\s+single\s+time|stop\s+\w+ing)\b",
    "reason": r"\b(?:because|cos|cuz|since|so\s+that|otherwise|or\s+else|turns?\s+out|the\s+reason|due\s+to|thanks\s+to|"
              r"learned|learnt|found\s+out|realis\w+|realiz\w+|bit\s+us|burned|burnt|broke\w*|breaks|fails?\s+(?:on|in|when|with)|"
              r"doesn'?t\s+work|won'?t\s+work|can'?t\s+\w+|cannot|thus|hence|therefore|found\s+that|now|these\s+days|nowadays)\b",
    "people": r"\b(?:we|we'?(?:re|ve|ll|d)|our|us|team|client|customer|boss|lead|manager|legal|security|compliance|"
              r"wants?|wanted|asked|insist\w*|said|says|signed\s+off|sign[\s-]off|approved|vetoed|happy\s+with|"
              r"\w+\s+and\s+i)\b",
}
COMPILED = {name: re.compile(rx, re.I) for name, rx in GROUPS.items()}

LIFT = re.compile(r"(?i)\b(?:you\s+can|you\s+may|go\s+ahead|it'?s\s+(?:ok|okay|fine)\s+to|allowed\s+to|this\s+once|just\s+this\s+time|"
                  r"lift|unblock|no\s+longer\s+applies|is\s+(?:done|over|merged|finished|signed\s+off)|forget\s+(?:that|the)\s+rule)\b")
COMPLAINT = re.compile(r"(?i)\b(?:again|you\s+keep|keeps?\s+\w+ing|told\s+you|i\s+said|stop\s+doing|how\s+many\s+times|"
                       r"second\s+time|third\s+time|once\s+more|every\s+time)\b")


def reasons(prompt):
    """The groups a prompt matches. Empty means: nothing here looks durable."""
    return sorted(name for name, rx in COMPILED.items() if rx.search(prompt))


def statements(prompt):
    """The message without its question sentences. A question states no decision:
    "which database is that for, and why did we pick it?" matched two groups of cue
    and made the fallback run for nothing (seen in the interactive runs of 6 Dec)."""
    parts = re.findall(r"[^.!?\n]+[.!?]*", prompt)
    return " ".join(s for s in parts if not s.strip().endswith("?"))


def flagged(prompt):
    """The narrow flag (counted, no longer acted on): two groups of cue, or a rule or condition word, counted on the
    sentences that are not questions.

    Measured on 100 unseen messages worth keeping and 100 ordinary ones: this flags
    88 and 36. The wide net below flags 97 and 52. The narrower one was chosen on
    5 Dec because the fallback it gates adds a turn, and it only matters on the few turns where the agent has already missed."""
    r = reasons(statements(prompt))
    return len(r) >= 2 or "rule" in r or "condition" in r


def flagged_wide(prompt):
    """Any one group. Kept for the measurement."""
    return bool(reasons(prompt))


def lift_request(prompt):
    return LIFT.search(prompt) is not None


def complaint(prompt):
    return COMPLAINT.search(prompt) is not None
