"""Which part of a reference auction the ported rules can bid."""


def ported_steps(record):
    """The number of leading steps that need only ported rules: up to the first
    call that is not a pass, or the whole auction after an uncontested 1NT."""
    calls = [step["call"] for step in record.get("steps", [])]
    opening = next((i for i, call in enumerate(calls) if call != "Pass"), None)
    if opening is None:
        return len(calls)
    if calls[opening] == "1NT" and all(c in ("Pass", None) for c in calls[opening + 1 :: 2]):
        return len(calls)
    return opening + 1
