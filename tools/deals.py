"""Deterministic random and biased deals for comparing against the C# bidder."""

import random

SEATS = "NESW"
SUITS = "SHDC"
RANKS = "AKQJT98765432"
VULNERABILITIES = ("None", "NS", "EW", "All")
HCP = {"A": 4, "K": 3, "Q": 2, "J": 1}


def _hcp(hand):
    return sum(HCP.get(card[1], 0) for card in hand)


def _lengths(hand):
    return sorted((sum(card[0] == s for card in hand) for s in SUITS), reverse=True)


def _strong(hands):
    return any(_hcp(h) >= 20 for h in hands)


def _long_suit(hands):
    return any(_lengths(h)[0] >= 7 for h in hands)


def _two_suited(hands):
    return any(_lengths(h)[1] >= 5 and _hcp(h) <= 10 for h in hands)


def _slam(hands):
    return any(_hcp(hands[i]) + _hcp(hands[i + 2]) >= 31 for i in (0, 1))


BIASES = {
    "strong": _strong,
    "long": _long_suit,
    "two_suited": _two_suited,
    "slam": _slam,
}


def _shuffled(rng):
    deck = [s + r for s in SUITS for r in RANKS]
    rng.shuffle(deck)
    return [deck[i : i + 13] for i in range(0, 52, 13)]


def format_hand(hand):
    return ".".join(
        "".join(sorted((c[1] for c in hand if c[0] == s), key=RANKS.index)) for s in SUITS
    )


def _deals(kind, count, seed):
    accept = BIASES.get(kind, lambda hands: True)
    rng = random.Random(f"{kind}:{seed}")
    for i in range(count):
        hands = _shuffled(rng)
        while not accept(hands):
            hands = _shuffled(rng)
        dealer = SEATS[i % 4]
        yield {
            "id": f"{kind}-{seed}-{i}",
            "deal": f"{dealer}:" + " ".join(format_hand(h) for h in hands),
            # Changes every four deals, so each dealer gets each vulnerability.
            "vulnerable": VULNERABILITIES[(i // 4) % 4],
        }


def random_deals(count, seed=1):
    return list(_deals("random", count, seed))


def biased_deals(count, seed=1):
    """Split evenly between the kinds of bias."""
    result = []
    for n, kind in enumerate(BIASES):
        share = count // len(BIASES) + (n < count % len(BIASES))
        result.extend(_deals(kind, share, seed))
    return result
