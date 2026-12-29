# Plan: port Bridgit to Python

**The port is complete.** This is kept as a record of its design. The C# code, `tools/reference`
and the container it needed have been removed; commit 04d2b67 is the last one that has them.

## Goal

A Python package that makes the same calls as the C# `BridgeBidder` library for
every deal, with a cleaner structure and no .NET or container at runtime.

**Rule for the whole port: reproduce first, improve later.** Bidding changes and
fixes to C# quirks happen only after the port matches (phase 6).

### In scope

- The `BridgeBidder` library: model, constraints, inference, 2/1 rules
- PBN parsing, as needed for deals and the existing tests
- A small command line: bid one deal, or a batch as JSON lines

### Out of scope

- The interactive app, test editor and test generator in `bridgit/`
- SAYC (its tests are disabled in C#)
- HTTP API, double-dummy analysis, practice-deal selection
- Code the active rules never use: `Michaels`, `BetterMinor`, `AgreedStrain`,
  `Break`, `PairHasShownPoints`, `SuitLosers`, `ShowsReverseShape`, `HasMinShape`

## Baseline (measured at commit ee9ade9)

- C# tests: 660 of 660 pass (628 PBN bidding checks and 32 other tests).
- `LCStandard/New` is not in the C# regression suite. Adding it gives about
  4,400 more checks, of which 79 fail in C#. The port should fail the same ones.
- The `bridgit:local` image gives output identical to this commit on 300 random
  deals.
- The .NET 8 SDK image is available locally, so C# can be built without
  installing .NET.

## Layout

```
  pyproject.toml
  src/bridgit/
    model/          cards, calls, direction, errors, hand, contract, auction,
                    deal, pbn
    inference/      ranges, hand_summary, evaluator
    constraints/    base, points, shape, quality, key_cards, pair, auction_facts,
                    position
    engine/         rules, choices, position, pair, bidding_state
    systems/two_over_one/
                    opening, responses, rebids, overcalls, advances, compete,
                    notrump, stayman, transfers, strong_two_club, slam,
                    jacoby_2nt, doubles
    api.py          suggest_call(), bid_deal()
    __main__.py     command line
  tests/
    unit/  pbn/  parity/
  tools/            comparison with the reference data, speed, rule coverage
```

Dependencies point one way: `model` <- `inference` <- `constraints` <- `engine`
<- `systems` <- `api`. The one loop in the C# code is that constraints read the
auction state. They will depend on a small read-only protocol instead of on the
engine classes.

## Design decisions

| Topic | Decision |
|---|---|
| Python | 3.12+, standard library only at runtime; pytest for development |
| Rules | Declarative Python objects, not YAML/JSON: YAML tables were tried in December 2026 and dropped as too complicated. Runtime-dependent rules (Blackwood suit, bids over an overcall) are ordinary functions |
| Rule names | Stay close to C# (`shows`, `partner_bids`, `properties`) so files can be compared side by side |
| Constraints | One class per type with `conforms(...)` and, if it reveals something, `show(...)` |
| Values | Calls, cards and ranges are immutable; calls are shared constants |
| Auction state | Mutable at first, updated in the same order as C#. Immutable state would be cleaner, but some results depend on update order, so that change waits for phase 6 |
| Rule log | Off by default, on for parity tests. C# always builds it and so checks constraints twice |
| 1NT variants | One `NoTrumpRanges` object each for opening, overcall and balancing |

## C# behaviour to preserve

Found by reading the code. Each needs a parity or unit test, and a
`# C# quirk:` comment in the Python.

1. **Rule order is priority.** The first matching rule wins. Once a rule group
   has defined a call, later groups cannot add rules for that call.
2. **`LongestSuit` rules lose their meaning after the bid.** Pruning requires
   the suit's known *minimum* to exceed every other suit's *maximum*, which is
   almost never true of public information. The rule is dropped and tells
   partner nothing.
3. **Reverse rules are dropped the same way.** `IsReverse` looks at the player's
   latest bid, which by then is the reverse itself.
4. **`ForcedToBid` ignores the opponent's call.** It compares a `CallDetails`
   with a `Call`, which is never equal, so that half of the test is always true.
5. **Old bids are re-evaluated against the current auction**, not the auction as
   it was when they were made.
6. **State updates before the contract does.** A bid's inference runs before the
   contract records that bid.
7. **`Show` widens and `Merge` narrows a range.** Two point constraints in one
   rule give the union, not the intersection.
8. **If every rule for a call is pruned**, the call reveals nothing further.
9. **If no rule matches, pass.** This happened 60 times in the 300 baseline deals,
   so it is normal behaviour.
10. **Unknown calls get an empty placeholder rule**, so any legal auction can be
    replayed.
11. **Integer division** in `JumpOver` truncates in C# but floors in Python. Only
    illegal bids give a negative value, but use truncation anyway.
12. **A double is allowed before any bid.** The check only looks for a declarer.
    A redouble after it crashes C#; Python lets the auction continue.
13. **`ShowsFlat` shows "balanced"** (or "not balanced"), never "flat".

## How we prove it matches

`tools/reference` is a small C# program, built with the SDK image, that reads
deals and writes one JSON line per deal. For every call it records:

- the chosen call and its notes
- each rule considered, in order, with its outcome (accepted, rejected, ...)
- all four public hand summaries after the call
- pair state: forced to game, trump suit, shown suits, last shown suit

Comparing internal state as well as calls shows where a difference *starts*,
often several bids before the auctions diverge.

Three sets of input:

1. **Existing PBN tests**, now in `tests/pbn/files/`.
2. **Random deals** across all dealers and vulnerabilities, with fixed seeds.
3. **Biased deals** (strong, long-suited, weak two-suited hands), because random
   deals rarely reach slams, 2C openings or preempts.

We also record which Python rules ever fire. A rule no test reaches is listed as
unverified rather than assumed correct.

A sample of about 500 deals is committed compressed, so tests run without Docker.
Larger sets are generated on demand.

## Phases

### 0. Setup and reference tool
Package skeleton, virtual environment, pytest, `tools/reference`, first
reference data.
**Done when:** reference auctions match the `bridgit` command line on 300 deals.

### 1. Model
Cards, calls, hands, contract and auction legality, PBN deals and games.
**Done when:** the C# hand, direction, strain, game and invalid-argument tests
are ported and pass, and every PBN test file loads.

### 2. Inference and constraints
Ranges and combine rules, hand summary, hand evaluator, all constraints in use.
**Done when:** evaluated hands match the reference for every reference deal.

### 3. Engine, with opening bids and 1NT
Rule selection, position and pair state, pruning, re-evaluation loop. Then
opening bids, 1NT responses, Stayman, transfers, and the shared pieces they fall
back on (compete, Blackwood, Gerber, forced bids).
**Done when:** calls, rule outcomes and hand summaries all match for uncontested
1NT auctions and all opening bids.
**Decision point:** review how the rules read, and measure speed, before porting
the rest.

### 4. Remaining rules
In this order, comparing after each file:
1. Responses to suit openings, Jacoby 2NT, solid suits
2. Opener and responder rebids
3. Overcalls, advances, takeout and negative doubles
4. 2C, 2NT and 3NT openings

**Done when:** all 628 active PBN checks pass, and the `New` set gives the same
passes and failures as C#.

### 5. Full parity, speed and command line
- 10,000 random and 2,000 biased deals with **zero** differences in calls and notes
- Speed target: median under 50 ms per deal on one core. Profile first, then
  optimise if needed
- `python -m bridgit bid --deal ... --vulnerable ...`
- `python -m bridgit batch`: deals in, JSON lines out

**Done when:** all of the above hold. The container is then no longer needed.

### 6. Improvements (separate, after parity)
Fix the quirks above one at a time, reviewing which auctions change. Then
consider immutable auction state and new bidding rules.

Open questions about the bidding:

- **Responder with 13+ points, no fit and no new suit of 4 cards** passes after an overcall, also
  with their suit stopped: there is no 3NT bid. With 5 hearts and 11 or 12 points after 1C-(1S)
  there may be no bid either.
- **1S over a 1H overcall** is not forcing, as in C#, while 1H and 1S over 1D are.
- **3D after 1C-(1D)** is a weak jump in the opponents' suit.
- **Slams after a 1NT opening:** Gerber comes before the natural 4NT and 6NT, so in 3,000 deals with
  16+ points opposite 1NT those two were never bid.

## Risks

| Risk | Response |
|---|---|
| Inference differs subtly and shows up only later in the auction | Compare hand summaries after every call, not just calls |
| Rare rules are never exercised | Biased deals and the list of rules that never fired |
| Python is too slow | Measured in phase 3, before most rules are ported |
| C# changes during the port | Reference is pinned to ee9ade9; move it deliberately |

## Licence

Bridgit is MIT licensed. Keep the original copyright notice with the Python
package.
