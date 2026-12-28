"""The calls open to one seat at one turn, built from rule lists."""

from enum import Enum

from bridgit.inference import CombineRule, HandSummary
from bridgit.model import PASS

from .rules import BidRule, CallAnnotation, CallFeature, CallProperties, FeatureGroup, shows


class Outcome(Enum):
    ILLEGAL = "Illegal"
    DUPLICATE = "Duplicate"
    REJECTED = "Rejected"  # By the auction.
    NOT_CHOSEN = "NotChosen"  # The hand does not fit.
    ACCEPTED = "Accepted"  # Possible, with no hand to check.
    CHOSEN = "Chosen"  # The hand fits. The first such rule wins.


class CallDetails:
    """One possible call with all the rules that could explain it."""

    def __init__(self, group, call):
        self.group = group
        self.call = call
        self.rules = []
        self.properties = None
        self.annotations = []

    @property
    def position(self):
        return self.group.choices.position

    def add(self, feature):
        if isinstance(feature, BidRule):
            self.rules.append(feature)
        elif isinstance(feature, CallProperties):
            self.properties = feature
        elif isinstance(feature, CallAnnotation):
            self.annotations.append(feature)

    def partner_bids(self):
        """How partner should choose over this call, or None for the default."""
        if self.properties is not None and self.properties.partner_bids is not None:
            return self.properties.partner_bids
        if self.call != PASS and self.group.partner_calls is not None:
            return self.group.partner_calls.partner_bids
        return None

    def descriptions(self):
        ps = self.position
        return [text for rule in self.rules if (text := rule.descriptions(ps)) is not None]

    def show_hand(self):
        """What the call says about the hand: only what all its rules agree on."""
        ps = self.position
        if not self.rules:
            return ps.public_summary
        summary = HandSummary()
        rule_kind = CombineRule.SHOW
        for rule in self.rules:
            summary.combine(rule.show_hand(ps), rule_kind)
            rule_kind = CombineRule.COMMON_ONLY
        return summary

    def prune_rules(self, ps):
        """Drops rules that public information now rules out. True if any were."""
        kept = [r for r in self.rules if r.satisfies_hand(ps, ps.public_summary)]
        if len(kept) == len(self.rules):
            return False
        self.rules = kept
        return True


class CallGroup:
    """The calls that one rule list adds to the choices."""

    def __init__(self, choices):
        self.choices = choices
        self.calls = {}
        self.partner_calls = None
        self.annotations = []
        self.best_call = None

    def add_rules(self, features):
        self._add(features)
        for call, details in list(self.calls.items()):
            if details.rules:
                details.annotations.extend(self.annotations)
            else:
                del self.calls[call]

    def _add(self, features):
        choices = self.choices
        ps = choices.position
        for feature in features:
            if isinstance(feature, FeatureGroup):
                self._add(feature.features)
                continue
            if feature.call is None:
                if feature.satisfies_static(ps):
                    if isinstance(feature, CallProperties):
                        self.partner_calls = feature
                    else:
                        self.annotations.append(feature)
                continue
            is_rule = isinstance(feature, BidRule)
            if is_rule and choices.log is not None:
                choices.log_rule(feature)
            # A call that an earlier rule list defined is closed to later ones.
            if (
                ps.is_valid_next_call(feature.call)
                and feature.call not in choices
                and feature.satisfies_static(ps)
            ):
                details = self.calls.get(feature.call)
                if details is None:
                    details = self.calls[feature.call] = CallDetails(self, feature.call)
                details.add(feature)
                # Rule order is priority: the first rule the hand fits wins.
                if self.best_call is None and is_rule and ps.private_hand_conforms(feature):
                    self.best_call = details


class PositionCalls:
    """Call -> CallDetails, and the call this seat's hand would make."""

    def __init__(self, position):
        self.position = position
        self.best_call = None
        self.table = None  # The name of the YAML table it came from.
        self.log = [] if position.bidding_state.log_rules else None
        self._calls = {}

    def __contains__(self, call):
        return call in self._calls

    def __getitem__(self, call):
        return self._calls[call]

    def __iter__(self):
        return iter(self._calls)

    def add_rules(self, *features):
        """Adds one rule list: features, a list of them, or a function of the
        position that returns one. Returns self."""
        if len(features) == 1 and not isinstance(features[0], (CallFeature, FeatureGroup)):
            features = features[0]
            if callable(features):
                features = features(self.position)
        group = CallGroup(self)
        group.add_rules(features)
        self._calls.update(group.calls)
        if self.best_call is None:
            self.best_call = group.best_call
        return self

    def add_pass_rule(self, *constraints):
        return self.add_rules(shows(PASS, *constraints))

    def add_placeholder(self, call):
        """For a call the system does not know: it shows nothing."""
        self.add_rules(shows(call))

    def pass_call(self):
        """What to do when no rule fits the hand."""
        if PASS not in self:
            self.add_pass_rule()
        return self[PASS]

    def log_rule(self, rule):
        ps = self.position
        failing = []
        if not ps.is_valid_next_call(rule.call):
            outcome = Outcome.ILLEGAL
        elif rule.call in self:
            outcome = Outcome.DUPLICATE
        elif failing := rule.failing_static(ps):
            outcome = Outcome.REJECTED
        elif not ps.has_hand:
            outcome = Outcome.ACCEPTED
        elif failing := ps.private_hand_failing(rule):
            outcome = Outcome.NOT_CHOSEN
        else:
            outcome = Outcome.CHOSEN
        self.log.append((rule, outcome, failing))


def partner_bids(*args):
    """Partner's rule list after this call, or after any call of the current list.

    partner_bids(factory) or partner_bids(call, factory), where factory(ps) returns
    rules. They apply only if the next opponent passes or doubles.
    """
    *call, factory = args

    def choose(ps):
        if ps.rho.passed or ps.rho.doubled:
            return PositionCalls(ps).add_rules(factory(ps))
        return ps.pair_state.system.get_position_calls(ps)

    return CallProperties(call[0] if call else None, choose)


def partner_choices(*args):
    """Like partner_bids, but factory(ps) returns the PositionCalls itself."""
    *call, factory = args
    return CallProperties(call[0] if call else None, factory)
