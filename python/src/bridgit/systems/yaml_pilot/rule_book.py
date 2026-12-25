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

Two table names are special: "general" is also used when partner passed, and
"overcall" is for the first turn of a side whose opponents opened.
"""

import yaml

from bridgit.engine import PositionCalls, Role, properties, shows
from bridgit.model import Bid, Suit, parse_call

from .conditions import case_of, parse_condition

_REQUIRED = {"Id", "Parent", "Priority", "Condition", "Bid"}
_INCLUDE = {"Parent", "Priority", "Include"}
_SPECIAL = {"general", "overcall"}
_ABOUT_BID = ("Convention", "Announce", "Forcing", "Trump", "Answers")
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
        # (parent, trump) -> features, for every way to reach a table.
        self._features = {}
        todo = [(None, None)]
        if "overcall" in by_parent:
            todo.append(("overcall", None))
        if "general" in by_parent:
            todo += [("general", trump) for trump in (None, *Suit)]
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
            return self._choices(ps, (None, None))
        if ps.role is Role.OVERCALLER and ps.role_round == 1:
            return self._choices(ps, ("overcall", None))
        return self._choices(ps, ("general", ps.pair_state.trump_suit))

    def _choices(self, ps, key):
        return PositionCalls(ps).add_rules(self._features.get(key, []))

    def _answers(self, key, any_auction):
        def choose(ps):
            if any_auction or ps.rho.passed or ps.rho.doubled:
                return self._choices(ps, key)
            return self.get_position_calls(ps)

        return choose

    def _build(self, parent, trump):
        """The engine's features for the records of one parent, and the
        (parent, trump) of what can follow."""
        siblings = _with_included(self._by_parent, parent, trump)
        about_bid = {}
        for record in siblings:
            # By the bid and not the Id: included records have Ids of their own.
            bid = _parse_bid(record["Id"], record["Bid"], trump)
            about = about_bid.setdefault((bid, case_of(record["Condition"])), {})
            fields = {field: record[field] for field in _ABOUT_BID if field in record}
            if record["Id"] in self._by_parent:
                fields["Answers"] = record["Id"]
            _merge(about, fields, record["Id"])
        for (bid, case), about in about_bid.items():
            if case is not None:
                _merge(about, about_bid.get((bid, None), {}), bid)
        features = []
        following = []
        for (bid, case), about in about_bid.items():
            agreed = _SUITS[about["Trump"]] if "Trump" in about else None
            answers = about.get("Answers")
            key = answers, trump if agreed is None else agreed
            if answers is not None:
                following.append(key)
            features.append(properties(
                bid,
                self._answers(key, any_auction=answers in self._tables),
                forcing_1_round="Forcing" in about,
                trump=agreed,
                convention=about.get("Convention"),
                announce=about.get("Announce"),
                only_if=case,
            ))
        for record in siblings:
            try:
                constraints = parse_condition(record["Condition"], trump)
            except ValueError as error:
                raise ValueError(f"{record['Id']}: {error}") from None
            features.append(shows(_parse_bid(record["Id"], record["Bid"], trump), *constraints))
        return features, following


def _merge(about, fields, name):
    for field, value in fields.items():
        if about.setdefault(field, value) != value:
            raise ValueError(f"{name} has two values for {field}")


def _parse_bid(id_, text, trump):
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
    answers = {record["Answers"] for record in records if "Answers" in record}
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
    if "Trump" in record and record["Trump"] not in _SUITS:
        raise ValueError(f"{name}: Trump must be one of {', '.join(_SUITS)}")
