import importlib

import pytest


@pytest.mark.parametrize(
    "name", ["model", "inference", "constraints", "engine", "systems.two_over_one"]
)
def test_subpackage_imports(name):
    importlib.import_module(f"bridgit.{name}")
