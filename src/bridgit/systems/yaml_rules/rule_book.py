"""Bidding rules read from YAML files.

A file is a list of records, each one rule:

    Id: 1NT-2C            the parent's Id and the bid
    Parent: 1NT           partner's bid that this answers; empty for an opening
    Priority: 10          among the records of one parent the lowest that fits wins
    Condition: points 8+  see conditions.py; empty fits every hand
    Bid: 2C               or "6 trumps", in the agreed suit; "2C or X" is a double
                          when the opponent before us bid 2C
    Convention, Announce, Forcing: optional, about the bid. Forcing is "1 round" or
                          "1 round unless passed hand"
    Trump: hearts         optional: the bid agrees this suit, from here on "trumps"
    Answers: blackwood    optional: partner answers from this table
    Overcalled: a table   optional: used instead when the next opponent bids another
                          suit; "same answers" when partner should not mind a bid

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

Tables work together with rules in Python, given to RuleBook by name:

    Answers: python 1NT replies     (names) -> the PositionCalls for a position
    Include: python transfers       (names) -> a rule list; no other field but Parent
                                    and Priority. A call in it can not be used again.

Python uses a table with RuleBook.answers, or RuleBook.over_overcall for one that
depends on the overcall. The same table can serve several point ranges, which have
names there:

    Names: 1NT opening
    For: 1NT              the table that uses them, and everything after it
    Words:
      weak: points 0-7    "Condition: weak & hearts 5" is now possible

Partner of a bid without answers uses the default of the bidding system.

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

from functools import cache
from typing import NamedTuple

import yaml

from bridgit.constraints import SimpleStaticConstraint, all_of
from bridgit.engine import PositionCalls, Role, properties, shows
from bridgit.model import DOUBLE, Bid, Suit, parse_call

from .conditions import case_of, expand, fits_overcall, parse_condition
from .overcall import BID_WORDS, Overcall

_REQUIRED = {"Id", "Parent", "Priority", "Condition", "Bid"}
_INCLUDE = {"Parent", "Priority", "Include"}
_NAMES = {"Names", "For", "Words"}
_SPECIAL = {"general", "overcall"}
_PYTHON = "python "
_OR_DOUBLE = " or X"
_SAME_ANSWERS = "same answers"
_FORCING = "1 round"
_FORCING_UNLESS_PASSED = "1 round unless passed hand"
_NOT_PASSED_HAND = SimpleStaticConstraint(lambda call, ps: not ps.is_passed_hand)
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


class _Place(NamedTuple):
    """A table, and what its words mean in the auction that led to it."""

    parent: str | None  # None for the openings.
    trump: Suit | None = None
    overcall: Overcall | None = None  # Only in a table named by Overcalled.
    names: str | None = None


class RuleBook:
    """Tables of rules. With openings it is a bidding system for BiddingState.

    python has the rules that the tables use by name, see above. overcalled is for
    the tables that Python uses with over_overcall: name -> the bids of partner.
    """

    def __init__(self, records, python=None, overcalled=None):
        self._python = python or {}
        self._words = {}  # The name of a set of words -> word -> condition.
        self._constraints = {}  # The same, with constraints for the conditions.
        by_parent = {}
        todo = []
        for record in records:
            _check(record)
            if "Names" in record:
                if record["Names"] in self._words:
                    raise ValueError(f"Names: {record['Names']} is there twice")
                self._words[record["Names"]] = record["Words"]
                self._constraints[record["Names"]] = {
                    word: all_of(*parse_condition(text)) for word, text in record["Words"].items()
                }
                todo.append(_Place(record["For"], names=record["Names"]))
            else:
                by_parent.setdefault(record["Parent"], []).append(record)
        todo += [
            _Place(table, overcall=overcall)
            for table, bids in (overcalled or {}).items()
            for bid in bids
            for overcall in Overcall.all_over(bid)
        ]
        entries = {place.parent for place in todo}
        self._tables = _check_links(by_parent, entries, self._python)
        self._by_parent = by_parent
        self._parts = {}  # _Place -> rule lists, for every way to reach a table.
        todo += [_Place(name) for name in (None, "overcall") if name in by_parent]
        if "general" in by_parent:
            todo += [_Place("general", trump) for trump in (None, *Suit)]
        while todo:
            if (place := todo.pop()) not in self._parts:
                self._parts[place], following = self._build(place)
                todo += following

    def answers(self, parent, names):
        """For Python: (ps) -> PositionCalls from a table, with one set of its names."""
        place = _Place(parent, names=names)
        if place not in self._parts:
            raise ValueError(f"No names {names!r} for the table {parent}")
        return lambda ps: self._choices(ps, place)

    def over_overcall(self, table):
        """For Python: (ps) -> PositionCalls after partner's bid and an overcall.

        The default of the system over no-trump or a bid in partner's own suit.
        """
        def choose(ps):
            if not Overcall.is_overcall(ps.partner.bid, ps.rho.bid):
                return ps.pair_state.system.get_position_calls(ps)
            place = _Place(table, overcall=Overcall(ps.partner.bid, ps.rho.bid))
            if place not in self._parts:
                raise ValueError(f"The table {table} is not for {ps.partner.bid}")
            return self._choices(ps, place)

        return choose

    def words(self, names):
        """For Python: word -> constraint."""
        return self._constraints[names]

    @classmethod
    def load(cls, *paths, python=None, overcalled=None, change=None):
        """change(records) returns the records to use instead, for comparisons."""
        records = []
        for path in paths:
            try:
                records += yaml.load(path.read_text("utf-8"), _Loader) or []
            except ValueError as error:
                raise ValueError(f"{path.name}: {error}") from None
        return cls(change(records) if change else records, python, overcalled)

    def get_position_calls(self, ps):
        """The engine asks here when partner's last call has no answers of its own."""
        if ps.opening_bid is None:
            return self._choices(ps, _Place(None))
        if ps.role is Role.OVERCALLER and ps.role_round == 1:
            return self._choices(ps, _Place("overcall"))
        return self._choices(ps, _Place("general", ps.pair_state.trump_suit))

    def _choices(self, ps, place):
        choices = PositionCalls(ps)
        choices.table = place.parent
        for part in self._parts.get(place, []):
            choices.add_rules(part)
        return choices

    def _partner_calls(self, place, bid, overcalled):
        """How partner answers, or None for the default of the system."""
        if place.parent is None and overcalled is None:
            return None
        if place.parent is not None and place.parent.startswith(_PYTHON):
            words = self._constraints.get(place.names, {})
            return self._python[place.parent.removeprefix(_PYTHON)](words)
        any_auction = place.parent in self._tables or overcalled == _SAME_ANSWERS

        def choose(ps):
            if overcalled not in (None, _SAME_ANSWERS) and Overcall.is_overcall(bid, ps.rho.bid):
                overcall = Overcall(bid, ps.rho.bid)
                return self._choices(ps, _Place(overcalled, place.trump, overcall, place.names))
            if place.parent is not None and (any_auction or ps.rho.passed or ps.rho.doubled):
                return self._choices(ps, place)
            return ps.pair_state.system.get_position_calls(ps)

        return choose

    def _build(self, place):
        """The rule lists of one table, and the places that can follow."""
        parts = [[]]
        left_out = {}
        for record in _with_included(self._by_parent, place.parent, place.trump):
            if "Include" in record:
                words = self._constraints.get(place.names, {})
                rules = self._python[record["Include"].removeprefix(_PYTHON)](words)
                parts += [rules, []]
                continue
            # From here on without names.
            words = self._words.get(place.names, {})
            record = record | {"Condition": expand(record["Condition"], words)}
            if not fits_overcall(record["Condition"], place.overcall):
                left_out.setdefault(record["Id"], []).append(record)
                continue
            for bid, case in _parse_bids(record, place):
                parts[-1].append((record, bid, case))
        bids = [{bid for _, bid, _ in part} for part in parts[::2]]
        if repeated := {b for i, some in enumerate(bids) for b in some & set().union(*bids[:i])}:
            raise ValueError(f"{place.parent}: {', '.join(map(str, repeated))} is both before and "
                             "after an included python rule list")
        following = []
        for i in range(0, len(parts), 2):
            parts[i] = self._features(parts[i], left_out, place, following)
        return [part for part in parts if part], following

    def _features(self, siblings, left_out, place, following):
        """The engine's features for some records of a table."""
        about_bid = {}
        for record, bid, case in siblings:
            # By the bid and not the Id: included records have Ids of their own.
            about = about_bid.setdefault((bid, case), {})
            fields = {field: record[field] for field in _ABOUT_BID if field in record}
            if record["Id"] in self._by_parent:
                fields["Answers"] = record["Id"]
            _merge(about, fields, record["Id"])
        # One record per Id is enough for the optional fields, also if it was left out.
        for record, bid, case in siblings:
            about = about_bid[bid, case]
            for other in left_out.get(record["Id"], []):
                for field in _ABOUT_BID:
                    if field in other:
                        about.setdefault(field, other[field])
        for (bid, case), about in about_bid.items():
            if case is not None:
                _merge(about, about_bid.get((bid, None), {}), bid)
        features = []
        for (bid, case), about in about_bid.items():
            agreed = _parse_trump(about["Trump"], place.overcall) if "Trump" in about else None
            trump = place.trump if agreed is None else agreed
            overcalled = about.get("Overcalled")
            next_place = _Place(about.get("Answers"), trump, names=place.names)
            if next_place.parent is not None and not next_place.parent.startswith(_PYTHON):
                following.append(next_place)
            if overcalled not in (None, _SAME_ANSWERS):
                if not isinstance(bid, Bid):
                    raise ValueError(f"{bid} can not be overcalled")
                following += [
                    _Place(overcalled, trump, overcall, place.names)
                    for overcall in Overcall.all_over(bid)
                ]
            answers = self._partner_calls(next_place, bid, overcalled)
            features.append(properties(
                bid,
                answers,
                forcing_1_round=about.get("Forcing") == _FORCING,
                trump=agreed,
                convention=about.get("Convention"),
                announce=about.get("Announce"),
                only_if=case,
            ))
            if about.get("Forcing") == _FORCING_UNLESS_PASSED:
                # Replaces the properties above when it applies.
                features.append(properties(
                    bid, answers, forcing_1_round=True, trump=agreed,
                    only_if=all_of(case, _NOT_PASSED_HAND),
                ))
        for record, bid, case in siblings:
            try:
                constraints = parse_condition(record["Condition"], place.trump, place.overcall)
            except ValueError as error:
                raise ValueError(f"{record['Id']}: {error}") from None
            if case is not None and case not in constraints:
                constraints.append(case)
            features.append(shows(bid, *constraints))
        return features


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


@cache
def _stolen(bid):
    return SimpleStaticConstraint(lambda call, ps: ps.rho.bid == bid)


def _parse_bids(record, place):
    """(bid, case) for a record; a second one for a double. See case_of."""
    text = str(record["Bid"])
    bid = _parse_bid(record["Id"], text.removesuffix(_OR_DOUBLE), place.trump, place.overcall)
    if bid is None:
        return []
    result = [(bid, case_of(record["Condition"]))]
    if text.endswith(_OR_DOUBLE):
        result.append((DOUBLE, _stolen(bid)))
    return result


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


def _check_links(by_parent, entries, python):
    """The names of the shared tables, if all names lead somewhere."""
    everything = [record for siblings in by_parent.values() for record in siblings]
    records = [record for record in everything if "Include" not in record]
    ids = {record["Id"] for record in records}
    answers = {
        record[field] for record in records for field in ("Answers", "Overcalled")
        if field in record and record[field] != _SAME_ANSWERS
    }
    included = {record["Include"] for record in everything if "Include" in record}
    tables = {name for name in answers | included if not name.startswith(_PYTHON)}
    in_python = {name.removeprefix(_PYTHON) for name in (answers | included) - tables}
    if missing := in_python - python.keys():
        raise ValueError(f"There are no python rules for these: {sorted(missing)}")
    tables |= entries - ids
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
        if "Include" in record and record["Include"].startswith(_PYTHON):
            result.append(record)
        elif "Include" in record:
            if trump is not None or "If" not in record:
                result += _with_included(by_parent, record["Include"], trump, (*outer, parent))
        else:
            result.append(record)
    return result


def _check(record):
    if not isinstance(record, dict):
        raise ValueError(f"{record!r} is not a record")
    if "Names" in record:
        words = record.get("Words")
        if record.keys() != _NAMES or not isinstance(words, dict) or not words:
            raise ValueError(f"{record}: Names needs only For, and Words with conditions")
        for word, text in words.items():
            try:
                parse_condition(text)
            except ValueError as error:
                raise ValueError(f"{record['Names']}, {word}: {error}") from None
        return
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
    parent, bid = record["Parent"], str(record["Bid"]).removesuffix(_OR_DOUBLE)
    expected = bid if parent is None else f"{parent}-{bid}"
    if name != expected:
        raise ValueError(f"{name}: the Id must be {expected}, the parent and the bid")
    if type(record["Priority"]) is not int:
        raise ValueError(f"{name}: Priority must be a whole number")
    if record.get("Forcing", _FORCING) not in (_FORCING, _FORCING_UNLESS_PASSED):
        raise ValueError(f'{name}: Forcing can only be "{_FORCING}" or "{_FORCING_UNLESS_PASSED}"')
    if record.get("Trump", "partner's suit") not in (*_SUITS, "partner's suit"):
        raise ValueError(f"{name}: Trump must be one of {', '.join(_SUITS)}, partner's suit")
