"""The notes that explain a call to a player, see api.md.

The summary is made from the words of the rules, so that it reads like them.
"""

import re

# What can be counted as a range: "8+ HCP", "0–4 ♥", "20–24 pair points", "8+ pair ♥".
_RANGE = re.compile(r"(\d+)(?:(\+)|–(\d+))? (HCP|(?:pair |dummy )?points|(?:pair )?[♣♦♥♠])")
_NO_LIMIT = float("inf")


def call_notes(details):
    """The notes of a CallDetails. They depend on the auction, so ask before the call is made."""
    notes = [{"type": a.kind.value.lower(), "text": a.text} for a in details.annotations]
    if meaning := _meaning(details):
        notes.append(meaning)
    return notes


def _meaning(details):
    described = details.descriptions()
    # A rule without a description may be any hand, so then the others explain nothing.
    if not described or len(described) < len(details.rules):
        return None
    texts = list(dict.fromkeys(", ".join(phrases) for phrases in described))
    if len(texts) == 1:
        return {"type": "meaning", "text": texts[0]}
    return {"type": "meaning", "text": summarize(described), "alternatives": texts}


def summarize(alternatives):
    """What holds for every alternative, each a list of phrases. "" if nothing does."""
    first, *others = [_facts(phrases) for phrases in alternatives]
    result = []
    for key, limits in first.items():
        if any(key not in facts for facts in others):
            continue
        if limits is None:
            result.append(key)
            continue
        low = min(limits[0], *(facts[key][0] for facts in others))
        high = max(limits[1], *(facts[key][1] for facts in others))
        if low > 0 or high < _NO_LIMIT:
            result.append(f"{_range_text(low, high)} {key}")
    return ", ".join(result)


def _facts(phrases):
    """What is counted -> (low, high), and every other phrase -> None."""
    facts = {}
    for phrase in phrases:
        if (match := _RANGE.fullmatch(phrase)) is None:
            facts[phrase] = None
            continue
        low, plus, high, key = match.groups()
        low = int(low)
        high = _NO_LIMIT if plus else int(high or low)
        if key in facts:  # Both phrases hold.
            low, high = max(low, facts[key][0]), min(high, facts[key][1])
        facts[key] = (low, high)
    return facts


def _range_text(low, high):
    if low == high:
        return f"{low}"
    return f"{low}+" if high == _NO_LIMIT else f"{low}–{high}"
