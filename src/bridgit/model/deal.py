"""A deal (four hands) and a game (a deal with everything around it)."""

import random

from .auction import Auction
from .cards import DECK
from .contract import ContractState
from .direction import Direction, Scoring, Vulnerable
from .errors import FormatError
from .hand import Hand


class Deal(dict):
    """Direction -> Hand, or None for an unknown hand."""

    def __init__(self):
        super().__init__(dict.fromkeys(Direction))

    @classmethod
    def parse(cls, text):
        """Reads "D:hand hand hand hand". Returns the first seat and the deal."""
        if text is None:
            raise TypeError("deal is required")
        if len(text) < 9:
            raise FormatError("deal parameter is too short to be valid PBN deal format")
        if text[1] != ":" or text[0] not in Direction.__members__:
            raise FormatError(f"Deal prefix {text[:2]} is invalid")
        first = Direction[text[0]]
        hands = text[2:].split(" ")
        if len(hands) != 4:
            raise FormatError("deal must contain 4 hands")
        deal = cls()
        direction = first
        seen = {}
        for hand_text in hands:
            hand = Hand.parse(hand_text)
            for card in hand or ():
                if card in seen:
                    raise FormatError(f"{card} duplicated in {seen[card]} and {direction}")
                seen[card] = direction
            deal[direction] = hand
            direction = direction.lho
        return first, deal

    def to_pbn(self, first):
        hands = []
        direction = first
        for _ in range(4):
            hand = self[direction]
            hands.append("-" if hand is None else str(hand))
            direction = direction.lho
        return f"{first}:{' '.join(hands)}"


class Game:
    def __init__(self):
        self.event = None
        self.board = 0
        self.scoring = Scoring.MP
        self.bid_system_ns = None
        self.bid_system_ew = None
        self.vulnerable = Vulnerable.NONE
        self.dealer = Direction.N
        self.deal = Deal()
        self.declarer = None
        self.contract = None
        self.auction = Auction()
        self.tags = {}
        self.tag_data = {}
        self.tag_commentary = {}

    @classmethod
    def from_deal(cls, deal, vulnerable):
        """A game from a deal string, whose prefix names the dealer."""
        game = cls()
        game.dealer, game.deal = Deal.parse(deal)
        if vulnerable is None:
            raise TypeError("vulnerable is required")
        try:
            game.vulnerable = Vulnerable(vulnerable)
        except ValueError:
            raise FormatError(f"Vulnerable value {vulnerable} is invalid.") from None
        return game

    def parse_deal(self, text):
        first, deal = Deal.parse(text)
        if first != self.dealer:
            raise FormatError(
                f"Deal direction prefix {first} does not match game Dealer {self.dealer}"
            )
        self.deal = deal

    def set_standard_board(self, board):
        """Dealer and vulnerability as on a duplicate board with this number."""
        if board <= 0:
            raise ValueError(f"Board number must be > 0.  Value is {board}")
        self.board = board
        self.dealer = Direction((board - 1) % 4)
        self.vulnerable = list(Vulnerable)[(board - 1 + (board - 1) // 4) % 4]

    def deal_random_hands(self, rng=random):
        deck = rng.sample(DECK, len(DECK))
        for direction in Direction:
            self.deal[direction] = Hand(deck[direction * 13 : (direction + 1) * 13])

    def update_contract_from_auction(self):
        contract = ContractState.from_calls(self.dealer, self.auction.calls)
        if contract.auction_complete:
            self.contract = contract
            self.declarer = None if contract.passed_out else contract.declarer
        else:
            self.contract = None
            self.declarer = None
