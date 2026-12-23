"""Errors raised by the model. Missing (None) arguments raise TypeError."""


class FormatError(ValueError):
    """Text that is not a valid card, call, hand, deal or game."""


class AuctionError(Exception):
    """A call that the auction does not allow."""
