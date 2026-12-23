"""Checks the reference data and the Python command line against the C# one.

For every deal in a reference file, compares the calls, annotations and
descriptions of the reference, and everything `python -m bridgit bid` prints,
with the output of the bridgit:local image.
"""

import argparse
import contextlib
import io
import re
import subprocess

import generate_reference
import reference_data
from bridgit.__main__ import main as bridgit

IMAGE = "bridgit:local"
SCRIPT = """
while read -r vulnerable deal; do
    echo "=== DEAL"
    dotnet bridgit.dll bid --deal "$deal" --vulnerable "$vulnerable"
done
"""
CALL = re.compile(r"^([NESW]): (\S+)$")
# What C# adds when no rule fits a hand: the board and the auction so far.
DUMP = re.compile(r"^(?:\*\*\* OUCH!.*?\n)?ERROR:  No BestCall.*?(?=^[NESW]: \S+$)", re.MULTILINE | re.DOTALL)


def blocks(output):
    return output.split("=== DEAL\n")[1:]


def parse(output):
    """One list of (seat, call, annotations, descriptions) per deal."""
    result = []
    for block in blocks(output):
        calls = []
        details = False  # Whether indented lines belong to the last call.
        for line in block.splitlines():
            if match := CALL.match(line):
                calls.append((match[1], match[2], [], []))
                details = True
            elif details and line.startswith("      "):
                calls[-1][3].append(line[6:])
            elif details and line.startswith("   "):
                calls[-1][2].append(line[3:])
            else:
                # The final summary, or the board dump printed when no rule matches.
                details = False
        result.append(calls)
    return result


def run_cli(records):
    stdin = "".join(f"{r['vulnerable']} {r['deal']}\n" for r in records)
    command = ["docker", "run", "--rm", "-i", "--network", "none", "--entrypoint", "sh", IMAGE, "-c", SCRIPT]
    done = subprocess.run(command, input=stdin, capture_output=True, text=True, encoding="utf-8", check=True)
    return done.stdout


def run_python(record):
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        bridgit(["bid", "--deal", record["deal"], "--vulnerable", record["vulnerable"]])
    return output.getvalue()


def from_reference(record):
    return [
        (s["seat"], s["call"], s.get("annotations", []), s.get("descriptions", []))
        for s in record.get("steps", [])
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file", nargs="?", default=generate_reference.SAMPLE)
    records = reference_data.read(parser.parse_args().file)

    output = run_cli(records)

    results = parse(output)
    assert len(results) == len(records), f"{len(results)} CLI results for {len(records)} deals"
    checks = {
        "reference": [r for r, cli in zip(records, results) if from_reference(r) != cli],
        "Python": [r for r, text in zip(records, blocks(output))
                   if run_python(r) != DUMP.sub("", text)],
    }
    calls = sum(len(r) for r in results)
    for name, different in checks.items():
        for record in different[:10]:
            print(f"{name} differs:", record["id"], record["deal"])
        print(f"{name}: {len(records) - len(different)} of {len(records)} deals match ({calls} calls)")
    raise SystemExit(1 if any(checks.values()) else 0)


if __name__ == "__main__":
    main()
