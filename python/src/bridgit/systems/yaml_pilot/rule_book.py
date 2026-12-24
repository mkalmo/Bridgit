"""Bidding rules read from YAML files.

A file is a list of records, each one rule:

    Id: 1NT-2C            the parent's Id and the bid
    Parent: 1NT           partner's bid that this answers; empty for an opening
    Priority: 10          among the records of one parent the lowest that fits wins
    Condition: points 8+  see conditions.py; empty fits every hand
    Bid: 2C
    Convention, Announce, Forcing: optional, about the bid

Several records may share an Id: different hands for the same bid. Partner sees
only the bid, so they share the answers too. Convention, Announce and Forcing
need to be on just one of them.
"""

import yaml

from bridgit.engine import PositionCalls, properties, shows
from bridgit.model import parse_call

from .conditions import parse_condition

_REQUIRED = {"Id", "Parent", "Priority", "Condition", "Bid"}
_ABOUT_BID = ("Convention", "Announce", "Forcing")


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
        ids = {record["Id"] for siblings in by_parent.values() for record in siblings}
        if missing := by_parent.keys() - ids - {None}:
            raise ValueError(f"No record has the Id of these parents: {sorted(missing)}")
        self._features = {
            parent: self._build(siblings) for parent, siblings in by_parent.items()
        }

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
            return self._choices(ps, None)
        return PositionCalls(ps)

    def _choices(self, ps, parent):
        return PositionCalls(ps).add_rules(self._features.get(parent, []))

    def _answers(self, parent):
        def choose(ps):
            # The records assume that the opponents pass.
            return self._choices(ps, parent) if ps.rho.passed else PositionCalls(ps)

        return choose

    def _build(self, siblings):
        """The engine's features for the records of one parent."""
        siblings = sorted(siblings, key=lambda record: record["Priority"])
        for first, second in zip(siblings, siblings[1:]):
            if first["Priority"] == second["Priority"]:
                raise ValueError(
                    f"{first['Id']} and {second['Id']} both have priority {first['Priority']}"
                )
        about_bid = {}
        for record in siblings:
            about = about_bid.setdefault(record["Id"], {"Bid": record["Bid"]})
            for field in _ABOUT_BID:
                if field in record and about.setdefault(field, record[field]) != record[field]:
                    raise ValueError(f"{record['Id']} has two values for {field}")
        features = [
            properties(
                parse_call(about["Bid"]),
                self._answers(id_),
                forcing_1_round="Forcing" in about,
                convention=about.get("Convention"),
                announce=about.get("Announce"),
            )
            for id_, about in about_bid.items()
        ]
        for record in siblings:
            try:
                constraints = parse_condition(record["Condition"])
            except ValueError as error:
                raise ValueError(f"{record['Id']}: {error}") from None
            features.append(shows(parse_call(record["Bid"]), *constraints))
        return features


def _check(record):
    if not isinstance(record, dict):
        raise ValueError(f"{record!r} is not a record")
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
