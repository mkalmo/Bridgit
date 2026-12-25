"""Bidding rules read from YAML files.

A file is a list of records, each one rule:

    Id: 1NT-2C            the parent's Id and the bid
    Parent: 1NT           partner's bid that this answers; empty for an opening
    Priority: 10          among the records of one parent the lowest that fits wins
    Condition: points 8+  see conditions.py; empty fits every hand
    Bid: 2C               or "6 trumps", in the agreed suit
    Convention, Announce, Forcing: optional, about the bid
    Trump: hearts         optional: the bid agrees this suit, from here on "trumps"
    Answers: blackwood    optional: partner answers from this table
    Overcalled: a table   optional: used instead when the next opponent bids another suit

Several records may share an Id: different hands for the same bid. Partner sees
only the bid, so they share the answers too. The optional fields need to be on just
one of them.

A table is the records whose Parent is its name instead of an Id. Answers can
name a table, or an Id to use the answers of another bid. A table that mentions
trumps gets the suit agreed in the auction that led to it.

One table can hold the records of another:

    Parent: general
    Priority: 10          their place among the records here
    Include: slam try
    If: trumps agreed     optional: leave them out when no suit is agreed

A bid that is in both can be made for either reason, so partner's answers and
the other optional fields must not differ. The exception is a bid that means
something else after partner's 1NT or 2NT, see _CASES in conditions.py.

When the opponents have bid:
- A table named by Answers still applies. Bids that are no longer possible drop out.
- Records written for one auction assumed silent opponents, so partner uses the
  table "general" instead. A double takes no room and changes nothing.
- A table named by Overcalled is built once for each overcall there can be. Only its
  records can use the words in overcall.py, such as "Bid: cue bid", and conditions
  like "they bid 1H", which leave a record out of the other cases.

Two table names are special: "general" is also used when partner passed, and
"overcall" is for the first turn of a side whose opponents opened.
"""

import yaml

from bridgit.engine import PositionCalls, Role, properties, shows
from bridgit.model import Bid, Suit, parse_call

from .conditions import case_of, fits_overcall, parse_condition
from .overcall import BID_WORDS, Overcall

_REQUIRED = {"Id", "Parent", "Priority", "Condition", "Bid"}
_INCLUDE = {"Parent", "Priority", "Include"}
_SPECIAL = {"general", "overcall"}
_ABOUT_BID = ("Convention", "Announce", "Forcing", "Trump", "Answers", "Overcalled")
_SUITS = {suit.name.lower(): suit for suit in Suit}


class _Loader(yaml.SafeLoader):
    """YAML keeps the last of two equal keys, so a forgotten "-" would lose a rule."""

    def construct_mapping(self, node, deep=False):
        keys = [self.construct_object(key, deep=deep) for key, _ in node.value]
        if repeated := {key for key in keys if keys.count(key) > 1}:
            raise ValueError(
                f"line {node.start_mark.line + 1}: {sorted(repeated)} twice in one record"
            )
        return super().construct_mapping(node, deep)


class RuleBook:
    """A bidding system for BiddingState. It passes where it has no rule."""

    def __init__(self, records):
        by_parent = {}
        for record in records:
            _check(record)
            by_parent.setdefault(record["Parent"], []).append(record)
        self._tables = _check_links(by_parent)
        self._by_parent = by_parent
        # (parent, trump, overcall) -> features, for every way to reach a table.
        # The overcall is None except in a table named by Overcalled.
        self._features = {}
        todo = [(None, None, None)]
        if "overcall" in by_parent:
            todo.append(("overcall", None, None))
        if "general" in by_parent:
            todo += [("general", trump, None) for trump in (None, *Suit)]
        while todo:
            if (key := todo.pop()) not in self._features:
                self._features[key], following = self._build(*key)
                todo += following

    @classmethod
    def load(cls, *paths):
        records = []
        for path in paths:
            try:
                records += yaml.load(path.read_text("utf-8"), _Loader) or []
            except ValueError as error:
                raise ValueError(f"{path.name}: {error}") from None
        return cls(records)

    def get_position_calls(self, ps):
        """The engine asks here when partner's last call has no answers of its own."""
        if ps.opening_bid is None:
            return self._choices(ps, (None, None, None))
        if ps.role is Role.OVERCALLER and ps.role_round == 1:
            return self._choices(ps, ("overcall", None, None))
        return self._choices(ps, ("general", ps.pair_state.trump_suit, None))

    def _choices(self, ps, key):
        return PositionCalls(ps).add_rules(self._features.get(key, []))

    def _answers(self, key, any_auction, bid, overcalled):
        def choose(ps):
            if overcalled is not None and Overcall.is_overcall(bid, ps.rho.bid):
                return self._choices(ps, (overcalled, key[1], Overcall(bid, ps.rho.bid)))
            if any_auction or ps.rho.passed or ps.rho.doubled:
                return self._choices(ps, key)
            return self.get_position_calls(ps)

        return choose

    def _build(self, parent, trump, overcall):
        """The engine's features for the records of one parent, and the
        (parent, trump, overcall) of what can follow."""
        siblings = []
        left_out = {}
        for record in _with_included(self._by_parent, parent, trump):
            if not fits_overcall(record["Condition"], overcall):
                left_out.setdefault(record["Id"], []).append(record)
            else:
                bid = _parse_bid(record["Id"], record["Bid"], trump, overcall)
                if bid is not None:
                    siblings.append((record, bid))
        about_bid = {}
        for record, bid in siblings:
            # By the bid and not the Id: included records have Ids of their own.
            about = about_bid.setdefault((bid, case_of(record["Condition"])), {})
            fields = {field: record[field] for field in _ABOUT_BID if field in record}
            if record["Id"] in self._by_parent:
                fields["Answers"] = record["Id"]
            _merge(about, fields, record["Id"])
        # One record per Id is enough for the optional fields, also if it was left out.
        for record, bid in siblings:
            about = about_bid[bid, case_of(record["Condition"])]
            for other in left_out.get(record["Id"], []):
                for field in _ABOUT_BID:
                    if field in other:
                        about.setdefault(field, other[field])
        for (bid, case), about in about_bid.items():
            if case is not None:
                _merge(about, about_bid.get((bid, None), {}), bid)
        features = []
        following = []
        for (bid, case), about in about_bid.items():
            agreed = _parse_trump(about["Trump"], overcall) if "Trump" in about else None
            answers = about.get("Answers")
            overcalled = about.get("Overcalled")
            key = answers, trump if agreed is None else agreed, None
            if answers is not None:
                following.append(key)
            if overcalled is not None:
                if not isinstance(bid, Bid):
                    raise ValueError(f"{bid} can not be overcalled")
                following += [(overcalled, key[1], other) for other in Overcall.all_over(bid)]
            features.append(properties(
                bid,
                self._answers(key, answers in self._tables, bid, overcalled),
                forcing_1_round="Forcing" in about,
                trump=agreed,
                convention=about.get("Convention"),
                announce=about.get("Announce"),
                only_if=case,
            ))
        for record, bid in siblings:
            try:
                constraints = parse_condition(record["Condition"], trump, overcall)
            except ValueError as error:
                raise ValueError(f"{record['Id']}: {error}") from None
            features.append(shows(bid, *constraints))
        return features, following


def _merge(about, fields, name):
    for field, value in fields.items():
        if about.setdefault(field, value) != value:
            raise ValueError(f"{name} has two values for {field}")


def _parse_trump(text, overcall):
    if text in _SUITS:
        return _SUITS[text]
    if overcall is None or text not in overcall.suits:
        raise ValueError(f"Trump: {text} needs an overcall, see the Overcalled field")
    return overcall.suits[text]


def _parse_bid(id_, text, trump, overcall):
    """The bid, or None if it would be too high over the overcall."""
    if text in BID_WORDS:
        bids = {} if overcall is None else overcall.bids()
        if text not in bids:
            raise ValueError(f"{id_}: {text!r} needs an overcall, see the Overcalled field")
        return bids[text]
    level, _, strain = str(text).partition(" ")
    if strain != "trumps":
        return parse_call(text)
    if trump is None:
        raise ValueError(f"{id_}: {text!r} needs an agreed suit, see the Trump field")
    if level not in tuple("1234567"):
        raise ValueError(f"{id_}: {text!r} is not a bid")
    return Bid(int(level), trump)


def _check_links(by_parent):
    """The names of the shared tables, if all names lead somewhere."""
    everything = [record for siblings in by_parent.values() for record in siblings]
    records = [record for record in everything if "Include" not in record]
    ids = {record["Id"] for record in records}
    answers = {
        record[field] for record in records for field in ("Answers", "Overcalled")
        if field in record
    }
    included = {record["Include"] for record in everything if "Include" in record}
    tables = answers | included
    if missing := by_parent.keys() - ids - tables - _SPECIAL - {None}:
        raise ValueError(f"No record has the Id of these parents: {sorted(missing)}")
    if missing := tables - by_parent.keys():
        raise ValueError(f"These tables have no records: {sorted(missing)}")
    for record in records:
        if "Answers" in record and record["Id"] in by_parent:
            raise ValueError(f"{record['Id']} has both Answers and records of its own")
    return tables - ids


def _with_included(by_parent, parent, trump, outer=()):
    """The records of a parent by priority, with those of included tables in place."""
    if parent in outer:
        raise ValueError(f"{parent} includes itself")
    siblings = sorted(by_parent[parent], key=lambda record: record["Priority"])
    result = []
    for i, record in enumerate(siblings):
        if i and record["Priority"] == siblings[i - 1]["Priority"]:
            first, second = (
                r.get("Id") or f"Include: {r['Include']}" for r in siblings[i - 1:i + 1]
            )
            raise ValueError(f"{first} and {second} both have priority {record['Priority']}")
        if "Include" in record:
            if trump is not None or "If" not in record:
                result += _with_included(by_parent, record["Include"], trump, (*outer, parent))
        else:
            result.append(record)
    return result


def _check(record):
    if not isinstance(record, dict):
        raise ValueError(f"{record!r} is not a record")
    if "Include" in record:
        if record.keys() - {"If"} != _INCLUDE or type(record["Priority"]) is not int:
            raise ValueError(f"{record}: Include needs only a Parent and a whole Priority")
        if record.get("If", "trumps agreed") != "trumps agreed":
            raise ValueError(f'{record}: If can only be "trumps agreed"')
        return
    name = record.get("Id")
    if missing := _REQUIRED - record.keys():
        raise ValueError(f"{name}: {sorted(missing)} missing")
    if unknown := record.keys() - _REQUIRED - set(_ABOUT_BID):
        raise ValueError(f"{name}: unknown fields {sorted(unknown)}")
    parent, bid = record["Parent"], record["Bid"]
    expected = bid if parent is None else f"{parent}-{bid}"
    if name != expected:
        raise ValueError(f"{name}: the Id must be {expected}, the parent and the bid")
    if type(record["Priority"]) is not int:
        raise ValueError(f"{name}: Priority must be a whole number")
    if record.get("Forcing", "1 round") != "1 round":
        raise ValueError(f'{name}: Forcing can only be "1 round"')
    if record.get("Trump", "partner's suit") not in (*_SUITS, "partner's suit"):
        raise ValueError(f"{name}: Trump must be one of {', '.join(_SUITS)}, partner's suit")
