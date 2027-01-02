# Bridgit

A rule-based bridge bidder in pure Python (3.12+, no runtime dependencies).

**Current goal:** keep the second system, Rannaruutu, in `src/bridgit/systems/rannaruutu/`, simple.
`spec/rannaruutu.md` defines it. Do not add conventions to it. 2/1 must not change.
`spec/rannaruutu-decisions.md` has the decisions on what the definition leaves open: read it before
changing Rannaruutu, and add new decisions to it.

**Default system:** Rannaruutu (`DEFAULT` in `systems/__init__.py`), also for new work unless told
otherwise. Tests and tools for 2/1 must name it: `"2-over-1"`.

## Saving context

- Do not read the whole repo. Use the map below and open only what the task needs.
- Search before reading, and read parts of the long files (`rebids.py`, `responses.py`, `notrump.py`).
- Do not print `data/` or `tests/**/data/`, which also has the PBN files.
- Do not read deleted files from git history.

## Map of `src/bridgit/`

Each layer depends only on the ones above it.

| Path | Contents |
|---|---|
| `model/` | Cards, calls, hands, contract legality, deals, PBN |
| `inference/` | `HandSummary`: what is known about a hand, as ranges. `evaluate(hand)` fills one exactly |
| `constraints/` | Words for rules: `points.py`, `shape.py`, `quality.py`, `pair.py` (fit, pair points), `key_cards.py`, `auction_facts.py` (seat, jumps, vulnerability, new suit) |
| `engine/` | `rules.py` (`shows`, `properties`), `choices.py` (`PositionCalls`, `partner_bids`), `position.py` (a seat), `pair.py`, `bidding_state.py` |
| `systems/__init__.py` | Registry: system name -> module with `SYSTEM` |
| `systems/two_over_one/` | The 2/1 rules; `opening.py` is a good first example, `compete.py` is the fallback |
| `systems/rannaruutu/` | The Rannaruutu rules; `partnership.py` has shared helpers, `game_force.py` and `limited.py` go on after 1♣, `slam.py` asks for key cards, `cue_bids.py` shows controls, `major_raise.py` goes on after 1M-2NT, `defence.py` and `advances.py` bid when they opened, `interference.py` when they overcall us, `compete.py` and `fallback.py` whatever has no rules of its own |
| `notes.py` | What a call means, in words for a player |
| `api.py`, `__main__.py` | `suggest_bid`, `bid_deal`, `bidding_turn` and `full_auction` (for the app, see `spec/api.md`); the commands `bid` and `batch` |

## How rules work

- A system has `get_position_calls(ps)`, used when partner's last call set up nothing special.
- `shows(call, *constraints)` is one rule. Order is priority: the first rule the hand fits wins.
- A call defined in one rule list is closed to later lists. Properties hold only for their own list.
- What a call shows is only what all its rules have in common.
- `partner_bids(call, factory)`: the factory returns rules, used if the next opponent passes or
  doubles. `partner_choices(call, factory)`: it returns `PositionCalls` and is always used.
- `points()` counts length, `dummy_points()` counts shortness, `high_card_points()` neither.
  `pair_points()` counts length or shortness too.
- `forcing_to_game` is only recorded. The rules themselves must not pass below game.
- If no rule fits, the hand passes.

## Deploying

The web app dds has a copy of the runtime code in `bidding/`, made by `tools/deploy.py`. It uses only
what `spec/api.md` describes. When that interface changes, update `spec/api.md` and its "Changes" list, and
mark what breaks with **Breaking**.

    .venv/bin/python tools/deploy.py ../other/dds

## Conventions

- Rules are written in Python, not YAML.
- Commit on `main`, without branches.
- Rannaruutu counts high card points only, and a hand with a five-card major is not balanced.

## Tests

Run only what the change can break. The systems do not import each other.

| Changed | Run |
|---|---|
| `systems/rannaruutu/` | `.venv/bin/pytest -q tests/rannaruutu` (2 s) |
| `systems/two_over_one/` | `.venv/bin/pytest -q tests/two_over_one` (3 s) |
| Anything else in `src/` or `tools/` | `.venv/bin/pytest -q` (7 s) |
| Documents only | nothing |

Tests marked `slow` bid thousands of deals and are left out of all these. Run those of a system after a
large change to its rules, or when the user asks, but not for small changes or before every commit.
They need `-m slow`, also when named:

    .venv/bin/pytest -q -m slow tests/rannaruutu -k contested

To bid one deal:

    .venv/bin/python -m bridgit bid --deal "N:... ... ... ..." --system 2-over-1
