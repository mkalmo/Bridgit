# Bidding rules in YAML

Status (December 2026): a working pilot for the 1NT opening, and for raises of a suit
opening followed by general bidding and Blackwood, also when the opponents overcall. The
normal app still uses the Python rules in `systems/two_over_one/`. The main problem is
repeated rules, see [Duplication](#duplication).

## Goal

Keep a bidding system in data files that can be read and edited without knowing the
code, so that other systems than 2/1 can be added. `PLAN.md` chose Python objects over
YAML; that was for matching C# first, which is done.

## How bidding works

1. **Candidates:** the rules whose `Parent` is partner's last bid. For an opening,
   the rules with an empty `Parent`.
2. **Match:** those whose `Condition` fits my hand.
3. **Choose:** the lowest `Priority` wins.

The hand makes the choice; `Parent` only limits which rules are considered. If nothing
fits, the call is Pass.

A condition is used twice: to choose the bid, and to work out what the bid tells
partner. That is why conditions are simple ranges.

## Format

```yaml
- Id: 1NT-2C
  Parent: 1NT
  Priority: 10
  Condition: points 8+ & hearts 4 & spades 0-4 & not flat
  Bid: 2C
  Convention: Stayman
  Forcing: 1 round
```

| Field | Meaning |
|---|---|
| `Id` | Parent's Id + `-` + bid; just the bid for an opening. Used for chaining |
| `Parent` | Id of partner's bid that this answers, or the name of a shared table. Empty for an opening |
| `Priority` | Compared among all records with the same parent, whatever their bid. Lowest wins, ties are an error. Leave gaps (10, 20, 30) |
| `Condition` | See below. Empty fits every hand |
| `Bid` | `2C`, `3NT`, `Pass`, or `6 trumps` for the agreed suit |
| `Convention`, `Announce`, `Forcing` | Optional. One record per Id is enough. `Forcing` can only be `1 round` |
| `Trump` | Optional: this bid agrees a suit, such as `hearts`. From here on it is called trumps |
| `Answers` | Optional: partner answers from this table instead of from records with this Id as `Parent` |

### Shared tables

A table is the records that have its name as `Parent`:

```yaml
- Id: 1H-3H-4NT
  Parent: 1H-3H
  Priority: 10
  Condition: pair trump points 32+
  Bid: 4NT
  Answers: blackwood

- Id: blackwood-5C
  Parent: blackwood
  Priority: 10
  Condition: key cards 1 or 4
  Bid: 5C
  Answers: blackwood result
```

`Answers` can also name an Id, to reuse the answers to another bid.

One table can hold the records of another. They take the place given by `Priority`:

```yaml
- Parent: 1H-3H
  Priority: 10
  Include: slam try
```

A bid that is in both can be made for either reason. Partner can not tell which, so the
answers must be the same; otherwise loading fails. The exception is `partner bid 1NT or 2NT`
against `partner did not bid 1NT or 2NT`: 4C is Gerber in one case and natural in the other.

`If: trumps agreed` on an `Include` leaves the records out when no suit is agreed.

### When the opponents bid

- A table named by `Answers` still applies; bids that are no longer possible drop out.
- Records written for one auction assumed silent opponents. Partner uses the table `general`
  instead.
- A double takes no room and changes nothing.

Two table names are special. `general` is also used when partner's last call was a pass.
`overcall` is for the first turn of a side whose opponents opened.

### Conditions

| Notation | Meaning |
|---|---|
| `hcp 15-17` | High card points |
| `points 8+` | High cards plus length |
| `dummy points 8-9` | Points in support of the suit being bid |
| `hearts 4`, `spades 0-3`, `clubs 5+` | Suit length: exact, range, minimum |
| `hearts >= spades`, `spades > hearts` | Compares length |
| `longest suit clubs` | Longer than every other suit |
| `pair hearts 8+` | Cards in both hands together, from what partner has shown |
| `pair points 25-31` | Points of both hands, counted for the suit being bid |
| `aces 1`, `kings 0 or 4`, `pair aces 3-4` | Aces and kings, in one hand or both |
| `decent spades`, `good spades`, `excellent spades` | Quality of the suit, at least |
| `opponents stopped` | Every suit the opponents have shown |
| `balanced`, `flat`, `not balanced`, `not flat` | Flat is 4-3-3-3 |

About the auction, not the hand:

| Notation | Meaning |
|---|---|
| `not a jump`, `single jump`, `jump of 1 or 2` | How many levels the bid skips |
| `not their suit` | The opponents have not shown the suit being bid |
| `opponents hold the contract`, `forced to bid` | |
| `partner bid 1NT or 2NT`, `partner did not bid 1NT or 2NT` | Partner's last call |

With an agreed suit also:

| Notation | Meaning |
|---|---|
| `trumps 4+`, `pair trumps 9+` | Length of the agreed suit |
| `pair trump points 32+` | Points of both hands, counted for the agreed suit |
| `key cards 2 or 5 with queen`, `without queen` | Aces and the king of trumps; the queen of trumps |
| `pair key cards 0-3` | The same for both hands |
| `contract in trumps` | About the auction, not the hand |

Terms are joined with `&`.

## Decisions

- **Records with the same parent and bid share an Id.** Stayman's 2C has five hand types,
  but partner sees only "2C", so all five must lead to the same answers. They stay
  separate records, each with its own priority, instead of one complex condition.
- **There is no "or"**, except for counts such as `key cards 1 or 4`. Write another
  record. This keeps conditions and priorities simple.
- **No `Level` field.** It follows from `Parent`.
- **Numbers are written directly in the rules.** Named ranges on the 1NT record
  (`weak: 0-7`) were confusing: they described the responder's hand, not the opener's.
- **One file per opening**, holding everything after it. All opening bids go together in
  `openings.yaml`, because they compete with each other.
- **No loops or logic in YAML.** The few cases that need them should call named Python
  functions.

## The pilot

In `src/bridgit/systems/yaml_pilot/`:

| File | Contents |
|---|---|
| `openings.yaml` | The 1NT and one of a suit openings, 1st seat rules |
| `1NT.yaml` | Natural replies and Stayman, to the end of the auction |
| `minors.yaml` | 1C-2C, 1C-3C, 1D-2D and 1D-3D |
| `majors.yaml` | 1H-3H and 1S-3S, then slam, game or pass |
| `overcalls.yaml` | Suit overcalls over a suit opening |
| `general.yaml` | Shared table: general bidding (`compete.py`) |
| `slam.yaml` | Shared tables: Blackwood and Gerber |
| `conditions.py` | Turns the condition notation into the existing constraint objects |
| `rule_book.py` | Loads and checks records; builds the engine's normal rule objects |

The engine itself did not change. `api.py` and the `bid` command only got a way to choose
the system. PyYAML is an optional extra; the Python rules do not need it.

    pip install '.[yaml]'
    python -m bridgit bid --rules yaml --deal "N:KQ4.A53.KQ72.K85 JT9.QT8.AJT.J942 A832.KJ94.64.Q73 765.762.9853.AT6"

### Checked against the Python rules

`tests/unit/test_yaml_pilot.py` bids 3,000 random deals with both and compares the calls,
the notes and what each call shows. A one-time run of 20,000 deals differed in 10 auctions,
of two kinds, listed in the test as `_PYTHON_GOES_ON`: Python's general competitive rules
bid on over a finished game, and the pilot has no such rules.

The comparison only uses 1NT openings, silent opponents, and responders with at most
15 points who would not transfer.

The suit openings, the raises and what follows them are compared in the same way. Some tests
force the first calls on random hands, to reach records that natural auctions rarely use.
Breaking each record of the shared tables in turn showed that the deals notice all but five,
which no auction of the pilot can reach: `general-2C`, `forced-2C`, `forced-2D`, `forced-1NT`
and `overcall-2S`.

Overcalls were the same on 20,000 hands, except where Python doubles or bids 1NT. So were 250
natural deals with a raise and an overcall. Known differences:

- Without an agreed suit there is no slam try. Python uses the suit shown last, for example
  after 1NT-2NT-3H and an overcall. This was decided: agreeing a suit is clearer.
- After Gerber, 4NT to play is passed. Python can bid on.
- 1NT doubled: Python transfers, the pilot has no transfers.
- With clubs agreed and too few key cards, YAML passes the answer 5C. Python can go on to
  6C, because it looks at the suit shown last instead of the agreed one.
- After 1S-3S Python can bid 4H with 8 hearts. No such hand opens 1S.

### Not covered

- Transfers. Most hands that need them pass 1NT. Gerber is only used in general bidding, not
  directly over 1NT with silent opponents.
- Special answers to interference: responder's bids after an overcall of partner's opening, and
  Stayman over an overcall or after one. General bidding is used, and not compared.
- Takeout doubles, 1NT overcalls, and the answers to any overcall.
- 1NT overcalls and balancing 1NT, which share the 1NT replies in the Python rules.
- Every other response to a suit opening: responder passes.
- Openings in other seats, and vulnerability: the 1st seat rules are always used. A few hands
  that should open 2NT open one of a suit.
- In `general.yaml`: game with fewer points when the side is forced to game. Nothing in the
  pilot forces to game.
- Every other opening, overcalls and general competitive bidding.

## Duplication

Decided: shared tables, built for Blackwood and general bidding. The rest is a plan.

### How bad it is

Measured in December 2026 by letting the Python engine write its rules out as flat
records, one per hand type for every auction, with silent opponents. Rules that what was
already shown makes impossible are left out, and so are the 12 and 13-card suit rules.

| Opening | First 4 answers | Whole auction |
|---|---|---|
| 1NT | 212 | 2,400 |
| 1S | 920 | 25,000 |
| 1H | 1,574 | 41,000 |
| 1D | 2,464 | 71,000 |
| 1C | 3,433 | over 89,000, stopped early |
| 2C | 1,025 | not measured |

1. **General bidding and slam conventions** are about 86% of the records in the first four
   answers. In Python they are one list (`compete.py`), Blackwood and Gerber.
2. **Interference** can not be listed by auction. 8,000 random deals had 6,421 different
   contested auctions, 3,999 of them seen once.
3. **The 2C opening** has 642 records of its own, 172 when equal tables are shared.
4. **Openings** depend on seat and vulnerability: 825 records for the 16 combinations, 330 of
   them different.
5. **1H and 1S**: 14 of the 17 first responses are mirrors. Sharing them saves only about
   100 records.

Without general bidding and slams, the first four answers after all openings are about 1,340
records, or 715 with equal tables shared.

### What to do about it

| Step | Helps with | State |
|---|---|---|
| 1. Shared answer tables: `Answers: blackwood` | Slams, 2C, 1NT overcalls | Built |
| 2. Words for the agreed suit: `6 trumps`, `key cards 1 or 4` | Tables for any suit | Built |
| 3. Tables inside tables: `Include: slam try` | The bids that start a convention | Built |
| 4. A general table: `Answers: general`. Not every auction may continue with it, so each bid has to say so | General bidding, interference | Built |
| 5. More words about the auction: `partner's suit`, `cheapest raise`, `seat 3`, `not vulnerable` | Answers after an overcall, openings | Begun: `not their suit`, `single jump` and others |
| 6. Named conditions, such as `opener accepts invite` | Reading; removes no records | Any time |
| 7. A suit variable, `1NT-2C-2M` | Majors | Only if the mirrors still bother |

The cost of shared tables is that an auction can not be read in one place. A command that
prints all the rules for a given auction would make up for that.

### What the shared tables showed

- After the six raises of the pilot, 38 records did the work of 1,241 flat ones, with silent
  opponents: 17 general, 19 for Blackwood, and the 4H and 4S bids over 1H-3H and 1S-3S.
- `Id` can stay parent + bid: a table's name takes the place of the parent, as in
  `blackwood-5C`.
- The suit is worked out when the files are loaded, by following every path from an opening.
  Using `trumps` where no suit is agreed is therefore an error at load time.
- The general table leads back to itself, so it also covers long auctions.
- It also works over interference without a record for any contested auction. What the
  opponents did is in the conditions (`opponents stopped`), not in the `Parent`.
- One table with `trumps` replaced the mirrored records after 1H-3H and 1S-3S.

## Other open questions

- **Special answers to interference.** Responder after an overcall needs bids relative to the
  auction, such as the cheapest raise or a cue bid. Such a table also needs a way to be chosen:
  an idea is an optional field on the opening, such as `Overcalled: raise or double`.
- **Missing conditions:** seat, vulnerability, passed hand.
- **Slams after a 1NT opening.** The Python rules try Gerber before the natural 4NT and
  6NT replies. In 3,000 deals with 16+ points opposite a 1NT opening, those two were never
  bid (they do occur elsewhere). Decide what is wanted when adding Gerber.

## Next steps

1. Responder after an overcall of a suit opening, see below.
2. Add transfers to `1NT.yaml` and widen `_in_scope` in the test. This completes the usual
   1NT replies.
3. Use Gerber over 1NT, then add the 1NT overcall and the takeout double with their answers.
4. Convert the suit openings, then overcalls and competitive bidding.
5. Write a second system. A candidate is the No Fear Bridge "American style" cheat sheet
   (`bridge_american.md`, not in the repository). Its text conversion lost suit symbols and
   separated point ranges from their bids, so it has to be translated by hand and reviewed.

For each step, compare with the Python rules as the pilot test does. Some Python rules never
fire in the reference deals (`unverified_rules.txt`), so check those by reading.

### Next: responder after an overcall

Goal: find out whether bids relative to the auction stay readable in YAML. Python has 36 rules
here, 314 records if written out by auction. Now the pilot uses `general` instead.

The Python rules:

- `responses.py`, `_opps_overcalled_suit`: raises, cue bid raise, new suits, no-trump.
- `doubles.py`, `initiate_negative`: negative doubles, only over 1-level suit overcalls.
- `responses.py`, `weak_jump_shift`, which comes before the raises.
- `responses.py`, `_opps_doubled`: after a takeout double. Leave for later, with the double.

To decide or build:

1. **How the table is chosen.** Records under `1C` give way to `general` when the opponents bid.
   The openings need a way to name another table, such as `Overcalled: responder overcalled`.
   It is `RuleBook._answers` that decides this now.
2. **Words for bids.** `Bid` only knows `2C` and `6 trumps`. Needed: the cheapest raise of
   partner's suit, one level higher (weak), and the cheapest bid in the opponents' suit (cue).
   These depend on the auction, but features are built when the files are loaded, per agreed
   suit. Either build them at bidding time or once for each combination of suits.
3. **Words for conditions:** `partner's suit`, for support when bidding something else, and the
   two unbid suits.
4. **What opener does next.** Python goes on with `rebids.py`, which the pilot does not have.
   Start with raises and use `Answers: general` or `major raise`; compare other bids by the
   first call only.

Start with the raises and the cue bid, then negative doubles, then new suits. If the relative
words get hard to read, stop and write down why before converting more.

### How to check a step

- Add tests to `tests/unit/test_yaml_pilot.py`. They compare the calls, the notes and what each
  call shows with the Python rules. `_bid_against` forces the first calls of all four seats,
  to reach auctions that are rare in natural deals.
- Mix random with very strong or long-suited hands, or the slam and jump records never fire.
- Break each new record in turn (`Condition: hearts 13`) and see that some deal then bids
  differently. Compare with the unbroken YAML and not with Python: one known difference would
  make every record look tested.
- For each difference from Python decide which is right. Known ones are listed under
  [Checked against the Python rules](#checked-against-the-python-rules).
