# Practice API

The interface for an app that shows or practises bidding: two Python functions, whose results can be
sent as JSON. Use only what is described here; everything else may change without notice.

- `bidding_turn` gives one turn of an auction, for practice.
- `full_auction` bids a whole deal.

For `bidding_turn` the app gives a deal and the auction so far. Bridgit explains every call made, lists the calls the
system has for the next seat, and says which one it would choose. Bridgit keeps no state between
calls: to make a call, send the auction with the call added; to undo, send a shorter auction.

## `bidding_turn`: the arguments

```python
from bridgit.api import bidding_turn

bidding_turn(
    deal="N:AQ32.K432.A2.K32 K4.Q875.K985.876 J865.AJ6.QJ7.A54 T97.T9.T643.QJT9",
    vulnerable="None",
    auction=["1NT", "Pass"],
    system="2-over-1",
)
```

| Parameter | Required | Value |
|---|---|---|
| `deal` | yes | PBN: the dealer, then four hands clockwise, suits as spades.hearts.diamonds.clubs. `-` is an unknown hand |
| `vulnerable` | no | `None` (default), `NS`, `EW` or `All`, as a string |
| `auction` | no | A list of the calls so far, starting with the dealer. Empty by default |
| `system` | no | `Rannaruutu` (default) or `2-over-1`, played by both sides |

Calls are written `Pass`, `X`, `XX` and `1C` to `7NT`.

## `bidding_turn`: the result

A dict of strings, booleans, lists and `None`, shown here as JSON. Shortened: `options` has more
calls than shown.

```json
{
  "auction": [
    {"seat": "N", "call": "1NT", "notes": [
      {"type": "announce", "text": "15 to 17"},
      {"type": "meaning", "text": "15–17 HCP, balanced"}
    ]},
    {"seat": "E", "call": "Pass", "notes": [
      {"type": "meaning", "text": "0–17 points"}
    ]}
  ],
  "turn": "S",
  "finished": false,
  "options": [
    {"call": "Pass", "notes": [
      {"type": "meaning", "text": "0–7 points"}
    ]},
    {"call": "2D", "notes": [
      {"type": "announce", "text": "Transfer to ♥"},
      {"type": "convention", "text": "Jacoby Transfer"},
      {"type": "meaning", "text": "5+ ♥", "alternatives": [
        "0–7 points, 5+ ♥, ♥ better than ♠",
        "8–9 points, 5+ ♥, 0–5 ♠",
        "10+ points, 5+ ♥, 0–4 ♠"
      ]}
    ]},
    {"call": "3NT", "notes": [
      {"type": "meaning", "text": "10–15 points, 0–4 ♥, 0–4 ♠"}
    ]}
  ],
  "recommended": "3NT"
}
```

| Field | Value |
|---|---|
| `auction` | The calls made so far, each with its `seat` and `notes` |
| `turn` | The seat to call next: `N`, `E`, `S` or `W`. `null` when finished |
| `finished` | `true` when the auction is over |
| `options` | The calls the system has a rule for, plus `Pass`, which is always listed. `Pass`, `X` and `XX` come first, then bids from the lowest. Empty when finished |
| `recommended` | The call the system would make, always one of `options`. `null` when finished or when the hand to call is unknown |

A legal call that is not in `options` can still be made. The system has no meaning for it.

## `full_auction`

```python
from bridgit.api import full_auction

full_auction(deal="N:...", vulnerable="None", system="2-over-1")
```

The system bids all four hands to the end. The parameters are as above, without `auction`. The result
is a list like `auction` above: `[{"seat": "N", "call": "1NT", "notes": [...]}, ...]`. An unknown hand
always passes.

## Notes

Every call has a `notes` list, which may be empty. The `type` of a note gives its level,
1 for the short label and 2 for the explanation. What to show, and when, is up to the client.

| Level | `type` | `text` |
|---|---|---|
| 1 | `announce` | What is announced at the table: `15 to 17` |
| 1 | `alert` | What is alerted at the table |
| 1 | `convention` | The name of the convention: `Stayman` |
| 2 | `meaning` | What the call says about the hand: points, suit lengths |

- Level 1 notes come first. A call can have several, and all of them are true together.
- A call has at most one `meaning`, and it is always last. Without one, there is nothing to explain.
- New types may be added later. Ignore a type you do not know.

### Alternatives

Some calls can be made on different kinds of hand. Their `meaning` also has `alternatives`: the
hand fits **at least one** of them.

`text` is then a summary that holds for every alternative. A range is widened to cover them all: for
`18+ HCP` or `17 HCP, not balanced` it is `17+ HCP`. If nothing useful holds for all of them, `text`
is `""`.

With only one kind of hand, `alternatives` is left out and `text` is the whole meaning. The list can
be long, over 20 entries for some Rannaruutu calls.

## A practice session

1. Send the deal with an empty `auction`.
2. If `turn` is not the player's seat, add `recommended` to the auction and send it again.
3. If it is, let the player choose any legal call. The response already contains `recommended`.
4. Compare the player's call with `recommended`. The notes in `options` explain both.
5. Add the player's call, or the recommended one, and send again until `finished` is `true`.

## Errors

Both functions raise an exception:

| Exception | Cause |
|---|---|
| `FormatError` | An invalid deal or vulnerability, or text that is not a call |
| `AuctionError` | A call that is not legal, or a call after the end of the auction |
| `ValueError` | An unknown system |

`FormatError` is a `ValueError`, but `AuctionError` is not. Both are in `bridgit.model`.

## Changes

Changes to this interface, newest first. Changes to the bidding rules are not listed.

- 2027-01-02: **Breaking**: the default `system` is `Rannaruutu`, not `2-over-1`. Calls that name the system
  are not affected.
- 2026-12-29: first version, with `bidding_turn` and `full_auction`.
