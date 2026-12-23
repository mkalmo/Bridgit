"""Rule sets that are not ported yet (phase 4)."""


def not_ported(name):
    def factory(*args):
        raise NotImplementedError(f"{name} is not ported yet")

    return factory
