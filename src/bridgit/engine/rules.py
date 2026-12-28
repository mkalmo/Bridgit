"""What a bidding system says about calls.

A rule list holds BidRules (when a call is right and what it shows),
CallProperties (what it sets up for the partnership) and CallAnnotations.
A CallProperties or annotation whose call is None applies to the whole list.
"""

from enum import Enum

from bridgit.constraints import (
    HandConstraint,
    PairShowsMinShape,
    PairShowsPoints,
    ShowsPoints,
    ShowsShape,
    StaticConstraint,
    flatten,
)
from bridgit.inference import HandSummary

# The order in which a rule is put into words; the rest follow as written.
_DESCRIPTION_ORDER = {ShowsPoints: 0, PairShowsPoints: 1, ShowsShape: 2, PairShowsMinShape: 3}


class CallFeature:
    def __init__(self, call, constraints=()):
        self.call = call
        self.constraints = list(flatten(constraints))
        self.static = [c for c in self.constraints if isinstance(c, StaticConstraint)]
        self.dynamic = [c for c in self.constraints if isinstance(c, HandConstraint)]

    def satisfies_static(self, ps):
        return all(c.conforms(self.call, ps) for c in self.static)

    def failing_static(self, ps):
        return [c for c in self.static if not c.conforms(self.call, ps)]


class BidRule(CallFeature):
    def satisfies_hand(self, ps, hs):
        return all(c.conforms(self.call, ps, hs) for c in self.dynamic)

    def failing_hand(self, ps, hs):
        return [c for c in self.dynamic if not c.conforms(self.call, ps, hs)]

    def show_hand(self, ps):
        summary = HandSummary()
        for constraint in self.constraints:
            if show := getattr(constraint, "show", None):
                show(self.call, ps, summary)
        return summary

    def descriptions(self, ps):
        """The rule in words, or None if there is nothing to say."""
        result = []
        points_done = False
        ordered = sorted(self.constraints, key=lambda c: _DESCRIPTION_ORDER.get(type(c), 4))
        for constraint in ordered:
            if type(constraint) is ShowsPoints:
                if not points_done:
                    points_done = True
                    every = [c for c in self.constraints if type(c) is ShowsPoints]
                    result.append(constraint.describe_all(self.call, ps, every))
            elif describe := getattr(constraint, "describe", None):
                if (text := describe(self.call, ps)) is not None:
                    result.append(text)
        return result or None


class CallProperties(CallFeature):
    def __init__(self, call, partner_bids=None, forcing_1_round=False, forcing_to_game=False,
                 trump_suit=None, constraints=()):
        super().__init__(call, constraints)
        self.partner_bids = partner_bids  # (ps) -> PositionCalls
        self.forcing_1_round = forcing_1_round
        self.forcing_to_game = forcing_to_game
        self.trump_suit = trump_suit


class AnnotationType(Enum):
    ALERT = "Alert"
    ANNOUNCE = "Announce"
    CONVENTION = "Convention"


class CallAnnotation(CallFeature):
    def __init__(self, call, kind, text, constraints=()):
        super().__init__(call, constraints)
        self.kind = kind
        self.text = text

    def __str__(self):
        return f"{self.kind.value}: {self.text}"


class FeatureGroup:
    """Several features returned as one."""

    call = None

    def __init__(self, features):
        self.features = features


def shows(call, *constraints):
    return BidRule(call, constraints)


def properties(calls, partner_bids=None, forcing_1_round=False, forcing_to_game=False,
               agree_trump=False, trump=None, alert=None, announce=None, convention=None,
               only_if=None):
    """For one call or several. With agree_trump the suit of the bid becomes trumps."""
    constraints = () if only_if is None else (only_if,)
    if isinstance(calls, (list, tuple)):
        return FeatureGroup([
            properties(call, partner_bids, forcing_1_round, forcing_to_game, agree_trump,
                       trump, alert, announce, convention, only_if)
            for call in calls
        ])
    trump_suit = calls.suit if agree_trump else trump
    features = [CallProperties(calls, partner_bids, forcing_1_round, forcing_to_game,
                               trump_suit, constraints=constraints)]
    for kind, text in ((AnnotationType.ALERT, alert), (AnnotationType.ANNOUNCE, announce),
                       (AnnotationType.CONVENTION, convention)):
        if text is not None:
            features.append(CallAnnotation(calls, kind, text, constraints))
    return FeatureGroup(features)


def convention(call, text):
    """With call None, for every call of the rule list."""
    return CallAnnotation(call, AnnotationType.CONVENTION, text)
