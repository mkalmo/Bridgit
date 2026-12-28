"""The calls of a deal, with their notes."""

from dataclasses import dataclass

from .calls import PASS, Call, parse_call
from .contract import ContractState
from .errors import AuctionError


@dataclass
class AnnotatedCall:
    call: Call
    note: str | None = None

    @property
    def has_note(self):
        return bool(self.note)


class Auction(list):
    """A list of AnnotatedCall, starting with the dealer. Legality is not enforced."""

    def add(self, call, note=None):
        self.append(AnnotatedCall(call, note))

    @property
    def calls(self):
        return [annotated.call for annotated in self]

    def parse(self, text):
        """Replaces the auction with calls separated by spaces.

        Note references (=1=), annotation glyphs ($2) and "+" are ignored.
        """
        self.clear()
        for token in (text or "").split(" "):
            if token and not token.startswith(("=", "$")) and token != "+":
                self.add(parse_call(token))

    def is_valid(self, dealer):
        try:
            ContractState.from_calls(dealer, self.calls)
        except AuctionError:
            return False
        return True

    def to_pbn(self, dealer):
        """The [Auction] section and its notes, or "" for no calls."""
        if not self:
            return ""
        lines = [f'[Auction "{dealer}"]']
        line = []
        notes = []
        passes = 0
        passes_to_end = 4
        for i, annotated in enumerate(self):
            text = str(annotated.call)
            if annotated.has_note:
                if annotated.note not in notes:
                    notes.append(annotated.note)
                text += f" ={notes.index(annotated.note) + 1}="
            if annotated.call == PASS:
                passes += 1
            else:
                passes = 0
                passes_to_end = 3
            if i + 1 == len(self) and passes < passes_to_end:
                text += " +"
            line.append(text)
            if len(line) == 4:
                lines.append(" ".join(line))
                line = []
        if line:
            lines.append(" ".join(line))
        lines += [f'[Note "{n}:{note}"]' for n, note in enumerate(notes, 1)]
        return "".join(f"{text}\n" for text in lines)
