"""The bidding systems, by the name that the BidSystem tags of PBN use."""

from importlib import import_module

DEFAULT = "LC-Basic"

# Name -> the module that has it as SYSTEM.
_MODULES = {
    DEFAULT: "two_over_one",
    "yaml-pilot": "yaml_pilot",
}

NAMES = tuple(_MODULES)


def load_system(name):
    """The system with this name. Its rules are read when it is first asked for."""
    if name not in _MODULES:
        raise ValueError(f"Unknown bidding system {name}.")
    return import_module(f"{__name__}.{_MODULES[name]}").SYSTEM
