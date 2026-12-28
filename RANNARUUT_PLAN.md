# Plan: Rannaruut as a second system

Analysis of how to add the system in [Rannaruut.md](Rannaruut.md) next to 2/1. Nothing is built yet.

**Scope:** implement Rannaruut. All four players use the same system, 2/1 or Rannaruut. Playing the
two against each other, to compare them, comes [later](#later-comparing-the-systems).

## Summary

- **It fits.** The engine knows no particular system, and the YAML loader was made for this.
  Write Rannaruut as YAML tables in `systems/rannaruut/`, separate from the 2/1 Python rules.
- **The first obstacle is small:** the API and the batch command can not choose a system.
- **The real work is in three places:** a game force that holds, words the YAML notation lacks,
  and the auctions the document does not describe.
- **Keep `general.yaml` and `slam.yaml`.** `YAML_RULES.md` plans to delete the pilot, but these
  two are what a second system would start from.

## Decided

1. **A five-card major makes a hand not balanced**, also with 5-3-3-2 shape. So 16+ points with a
   five-card major open 1♣, and the 18+ limit is only for balanced hands without one. In a
   simulation of 200,000 hands every hand with 11+ points then has an opening.
2. **Points are high card points only**, everywhere in the system.
3. **"4 or fewer losers" is left out** of the 1♣ opening for now. These hands open 1♦, 1♥, 1♠ or 2♣
   with 11-15 points, and with less they make a weak opening or pass.
4. **2/1 is not changed.** That also holds for the later comparison: a defence to the artificial
   openings may come after it.
5. **After 1♣ and an overcall** responder passes with 0-4 points, doubles with 5-7, and makes another
   bid with 8+. So the double is about strength, not for takeout or penalty.
   Over an overcall of 3NT or higher, 3NT included, there is too little room: double shows 8+ without
   a good suit to bid, and 0-7 passes.

## What can be reused

| Part | Reuse |
|---|---|
| `model`, `inference`, `constraints`, `engine` | As they are |
| `yaml_rules` (the loader) | Yes, with the additions below |
| `yaml_pilot/general.yaml` | The structure: natural bidding from strength and fits. Its `pair points` count length and shortness, so it needs a version with high card points |
| `yaml_pilot/slam.yaml` | The structure. The answers differ: 5♣ = 0 or 3 and 5♦ = 1 or 4, the reverse of the 1430 answers in 2/1; kings and Gerber go 0 or 3, 1, 2 |
| `two_over_one/tables/1NT.yaml` | As a model to copy. 15-17, 2♦, 2♥ and most of Stayman agree; 2♠, all three-level bids and Stayman's 3♣/♦ differ, and weak Stayman must go |
| `two_over_one/transfers.py` | The major transfers, after splitting off 2♠, which is in the same rule list |
| `responder_overcalled.yaml` | Partly. It continues in `rebids.py`, which has 2/1 ranges |
| `opening.py`, `responses.py`, `rebids.py`, `strong_two_club.py`, `jacoby_2nt.py` | No |

## What has to change in the code

### 1. Choosing the system

`BiddingState(game, system)` takes any system already, and so do `bid_calls` and `bid_report`.

- A registry in `systems/__init__.py`: name -> system. Load a system only when it is asked for.
- `api.py`: `suggest_call`, `suggest_bid` and `bid_deal` have no way to pass a system. Read the name
  from the PBN tags `BidSystemNS` and `BidSystemEW`. They are parsed and written already, but any
  name except `LC-Basic` is an error now. Two different systems stay an error for now.
- Command line: `--system`; `"system"` in the batch input.
- `pyproject.toml`: add the new folder to `package-data`, or an installed copy lacks the tables.

### 2. A game force that holds

Most of 1♣ depends on it, and there is no general mechanism:

- YAML has only `Forcing: 1 round`. The engine has `forcing_to_game`, but the loader never sets it.
- The engine only remembers the flag. One rule reads it, in `compete.py`. In 2/1 the force holds
  because `rebids.py` has special rules for those auctions; general bidding can still pass.

Add `Forcing: game`, a condition `forced to game`, and a shared table for that state which has a
bid for every hand. Let `RuleBook` leave out Pass while the side is forced and below game. Do it
there and not in the engine, so that 2/1 does not change.

### 3. What a bid shows, apart from what it requires

A call shows only what all its records have in common. I tried 1♣ as two records, 16+ points, and
a strong shape with 11-15 points. Partner is then told **11-40** points instead of 16+, and all the
game decisions after it are wrong.

Add an optional field `Shows:` that replaces what one record tells partner. Opener's later rules
need care too: a hand with 12 points fits none of the rebids by points.

The first version does not need this, because it **leaves out "4 or fewer losers"** (decided). In
the simulation that rule alone accounts for 10% of the 1♣ openings (1,611 of 16,533).

### 4. New words for conditions

| Word | Needed for |
|---|---|
| `pair hcp 25+` | Game and slam decisions. `pair points` counts length and shortness |
| `losers 0-4` | 1♣, later. The hand summary has losers, but there is no constraint |
| `seat 3`, `passed hand`, `vulnerable` | Lighter third-seat openings, Drury |
| `they opened 1C`, `they opened 1NT` | The table `overcall` can not tell what was opened |
| `top honours clubs 3`, `diamonds no ace or king` | 3NT, and three-level answers to 1NT. `excellent` is not enough: it allows AKJ |
| Next step, step after | The queen ask, DOPI, ROPI, Exclusion |

`balanced` in the notation allows 5-3-3-2 with a major, so here it needs `& hearts 0-4 & spades 0-4`.
1♣ is then four records: 18+, and 16-17 with `not balanced`, `hearts 5+` or `spades 5+`.

Seat and vulnerability are on the list for 2/1 too. Shortness, 4-4-4-1, 6-4 and checkback can be
written today with suit lengths.

### 5. Artificial bids by the opponents

The opponents play Rannaruut too, so their 1♣ and 1♦ are always artificial and show no suit. There
is then no suit of theirs to stop, to cue bid or to leave out of a takeout double. The defence in the
document must be written for this: over 1♣, double = clubs and 2♣ = majors; over 1♦, double = an
opening hand. A natural 1♣ or 1♦ by the opponents never comes up.

## What the document leaves open

The bidder needs an answer for every hand. These need a decision; the default is what I would build.

| Question | Default |
|---|---|
| 16 points, not balanced, fits both 1♣ and a limited opening | 1♣ first |
| After 1♣-1♦, 16-17 points with 5-3-3-2 and a major | Bid the major; 1NT is 18-19 |
| 1♥-1♠-1NT-2♣: the raise to 2♠ shows a **maximum**. After 1♦ the same bid is a **minimum** | As written |
| Strength of 2♣/♦ over 1♦, and of a new suit at the two level over 1♥/♠ | 11+ |
| 13+ points, balanced, no major or fit, after 1♦, 1♥ or 1♠ | 3NT with 13-15 |
| 1♠-3♠ (only 1♥-3♥ is given) | Preemptive |
| 1♣ and an overcall below 3NT: which bid with 8+ points? All are forcing to game | New suit = 5+ cards; no-trump = balanced with a stopper (cheapest 8-11 or 14+, jump 12-13); their suit = everything else |
| 1♣ and an overcall below 3NT: 5-7 points and a six-card major | Double, not a weak jump |
| 1♣ and a double | The same answers as without it |
| 1♣-1♦-1♥/♠: when does responder bid? | With 5+ points, or support |
| 1♣-1NT with 14+: how is it shown later? | By going past 3NT |
| Answers to 2NT; raises of 2♣, weak twos and preempts | Preference; raises by fit and points |
| 2♣ after 1♣-(1♥): Drury or cue bid? | Cue bid |
| Gerber with 4 aces: the answers are only 0 or 3, 1, 2 | With 1: 1 or 4, as in RKCB |

A 1♦ opening can have a **single diamond** (4-4-1-4). In the simulation 13% of the 1♦ openings had
fewer than three diamonds. So `diamonds 1+` must be shown, and a raise needs 5 cards.

By contrast the answers to 1♣ are complete: with 8+ points and no 5-card suit a hand is balanced
or 4-4-4-1, and both have a bid.

The sections on leads and carding are outside a bidding program. Lightner doubles too: they need a
judgement about the lead.

## Steps

Each step gives a system that bids whole auctions, with `general.yaml` for what is missing.

1. **Choosing the system.** The registry, API, command line, `game_rate.py`. 2/1 must bid exactly as
   before: all its tests must still pass.
2. **Openings, and the auctions after 1NT, 1♥ and 1♠.** All opening bids, first and third seat.
   Move `general.yaml` and `slam.yaml` to a shared folder, with its own answers to 4NT. These
   auctions are the closest to what exists.
3. **The strong 1♣.** `Forcing: game` and its table, then the positive answers, 1♦ and the rebids.
   The largest step.
4. **1♦, 2♣, weak twos, 2NT and 3NT**, with checkback, the 2♦ relay and the 2NT ask.
5. **Competition.** Overcalls, doubles, the defence to 1♣ and 1♦, Michaels, Lebensohl, Drury, 1♣ and
   an overcall.
6. **The rest, if wanted.** `Shows:` and the losers rule, Exclusion, the queen ask, DOPI and ROPI,
   Josephine, cue bids. Slams are rare and these cost the most words; some are better in Python.

Update `YAML_RULES.md` with step 2: this replaces its candidate for a second system, and its plan to
remove the pilot should keep the two shared files.

## Tests

There is no reference program to compare with, so:

- **Tables:** a hand for each record, and a check that it bids differently when the record is
  broken, as in `test_tables.py`.
- **Whole auctions:** PBN files with the wanted auctions, using the `BidSystem` tags. These need
  review by someone who plays the system.
- **Rules that must always hold**, on random deals: every hand with 11+ points opens, in every
  seat; no auction stops below game after a game force; nobody passes a forcing bid.
- **Coverage:** count how often a side falls back on general bidding, and in which auctions. That
  shows what to write next.

## Decision needed before step 2

The defaults in the table above.

## Later: comparing the systems

Not part of this plan's steps. It makes sense after step 5, when Rannaruut can compete. It needs:

- **A system for each side.** `BiddingState` gives both pairs the same object, but each `PairState`
  has its own `system`, and the rest of the engine only uses that one. Then `--system-ns` and
  `--system-ew`, and different names in the PBN tags.
- **Counting tricks.** That needs a double-dummy solver, a new dependency for this tool only.
- **A match tool.** Bid each deal twice, with the systems changing sides, and turn the difference
  into IMPs. Report the average with its margin of error, also by opening bid, and list the largest
  losses: they are the best way to find errors in the rules.
- **Rannaruut's defence to a natural 1♣**, such as a takeout double: 2/1 opens one.

2/1 has no defence to an artificial 1♣ or 1♦, so some of what Rannaruut gains may come from that.
Over 4,000 random hands its takeout double of 1♣ became rarer (279 against 377 over a natural 1♣),
and 1NT more common (163 against 144).
