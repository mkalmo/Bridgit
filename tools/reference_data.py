"""Reads the reference data, recorded from the original C# bidder."""

import gzip
import json


def read(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f]
