"""Which analyzer detectors count as fund-lock findings (spec §4.1).

Derived from the versioned rule table in flare/rules.py. A built-in Slither
detector is listed only with a written justification (see the rule's title and
the pattern in research/patterns.md).
"""

from flare.rules import RULES

# detector -> (fund-lock category, severity)
DETECTOR_MAP: dict[str, tuple[str, str]] = {r.detector: (r.category, r.severity) for r in RULES}
