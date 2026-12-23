"""Reading and writing games in Portable Bridge Notation."""

from dataclasses import dataclass, field
from pathlib import Path

from .contract import Contract
from .deal import Game
from .direction import Direction, Scoring, Vulnerable
from .errors import FormatError

# The mandatory tags, in the order they are written.
_MANDATORY = (
    "Event", "Site", "Date", "Board", "West", "North", "East", "South",
    "Dealer", "Vulnerable", "Deal", "Scoring", "Declarer", "Contract", "Result",
)


@dataclass
class _Tag:
    name: str
    value: str
    data: list = field(default_factory=list)


def _lines(text):
    return [line.strip() for line in text.split("\n")]


def _tokenize(text):
    tags = []
    for line in _lines(text):
        if not line or line.startswith(("%", ";")):
            continue
        if line.startswith("["):
            space = line.find(" ")
            start, end = line.find('"') + 1, line.rfind('"')
            if space < 1 or start == 0 or end < start:
                raise FormatError(f"Invalid tag line {line}")
            tags.append(_Tag(line[1:space], line[start:end]))
        elif tags:
            tags[-1].data.append(line)
    return tags


# C# quirk: a tag value that can not be read gives the first member of the type.
def _member(kind, value, default):
    try:
        return kind(value)
    except ValueError:
        return default


def _direction(value):
    return Direction.__members__.get(value, Direction.N)


def parse_game(text):
    """One game. Tags are read in order, so Dealer must come before Deal."""
    game = Game()
    for tag in _tokenize(text):
        name, value = tag.name, tag.value
        if name == "Note":
            continue
        match name:
            case "Event":
                game.event = value
            case "BidSystemEW":
                game.bid_system_ew = value
            case "BidSystemNS":
                game.bid_system_ns = value
            case "Dealer":
                game.dealer = _direction(value)
            case "Board":
                game.board = int(value) if value.strip().lstrip("+-").isdecimal() else 0
            case "Deal":
                game.parse_deal(value)
            case "Auction":
                game.auction.parse(" ".join(tag.data))
            case "Scoring":
                game.scoring = _member(Scoring, value, Scoring.MP)
            case "Vulnerable":
                game.vulnerable = _member(Vulnerable, value, Vulnerable.NONE)
            case "Declarer":
                game.declarer = _direction(value) if value else None
            case "Contract":
                game.contract = Contract.parse(value) if value else None
        game.tags[name] = value
        if tag.data:
            game.tag_data[name] = tag.data
    return game


def parse_games(text):
    """Games are separated by blank lines."""
    games = []
    block = []
    for line in [*_lines(text), ""]:
        if line:
            block.append(line)
        elif block:
            games.append(parse_game("\n".join(block)))
            block = []
    return games


def load_games(path):
    return parse_games(Path(path).read_text(encoding="utf-8-sig", errors="replace"))


def _tag(name, value):
    return f'[{name} "{"" if value is None else value}"]\n'


def format_game(game):
    values = {
        "Event": game.event,
        "Dealer": game.dealer,
        "Deal": game.deal.to_pbn(game.dealer),
        "Vulnerable": game.vulnerable,
        "Scoring": game.scoring,
        "Board": game.board or None,
        "Declarer": game.declarer,
        "Contract": game.contract,
    }
    parts = []
    for name in _MANDATORY:
        if name in values:
            parts.append(_tag(name, values[name]))
            continue
        parts.append(_tag(name, game.tags.get(name)))
        if name in game.tags:
            parts += [f"{line}\n" for line in game.tag_data.get(name, ())]
            if name in game.tag_commentary:
                parts.append(f"{{\n{game.tag_commentary[name]}\n}}\n")
    parts.append(game.auction.to_pbn(game.dealer))
    for name, value in (("BidSystemEW", game.bid_system_ew), ("BidSystemNS", game.bid_system_ns)):
        if value is not None:
            parts.append(_tag(name, value))
    return "".join(parts)


def clone(game):
    return parse_game(format_game(game))
