# Plan: add Rannaruutu

Rannaruutu becomes a second system next to 2/1, which must not change. The bidding is defined in
[Rannaruutu.md](Rannaruutu.md). The rules are Python, in `src/bridgit/systems/rannaruutu/`.

**How to use this file:** do one step per session. Tick tasks as they are finished, update the
status table, and add decisions and open questions as they come up. Commit this file with the code.

## Progress

| Step | Status |
|---|---|
| 1. Openings and fallback | Done |
| 2. After 1NT, 1♥ and 1♠ | Done |
| 3. After 1♣ | Done |
| 4. After the other openings | Done |
| 5. Competitive bidding | Done |
| 6. Slam conventions | Done |

**Next:** nothing is planned.

## Steps

Each step leaves a system that can bid a whole auction. A step is done when its tasks are ticked
and all tests pass, including those of 2/1.

### 1. Openings and fallback

- [x] Package `systems/rannaruutu/` with `SYSTEM`, and its name in `systems/__init__.py`
- [x] Opening bids from 1♣ to the three level
- [x] Lighter openings in third seat
- [x] A simple natural fallback for everything not written yet, counting high card points only
- [x] Tests: hands for every opening, and random deals where every hand with 11+ points opens

### 2. After 1NT, 1♥ and 1♠

- [x] 1NT: Stayman, transfers, 2♠ for the minors, 2NT, three-level bids
- [x] 1♥ and 1♠: raises, 2NT, splinters, new suits, 1NT, strong jumps
- [x] Opener's rebids after them, and checkback after 1♥-1♠-1NT
- [x] Tests: hands for each table

### 3. After 1♣

The engine only records a game force, so the rules must not pass below game.

- [x] Responses
- [x] Rebids after 1♦, with Stayman
- [x] Bidding on to game after the game-forcing responses, with Stayman after 1NT
- [x] Tests: hands for each table, and random deals that never stop below game after a game force

### 4. After the other openings

- [x] 1♦, with checkback
- [x] 2♣, with the 2♦ relay
- [x] Weak twos, with the 2NT ask
- [x] 2NT and the three-level preempts
- [x] Tests: hands for each table, and random deals where nobody passes a forcing bid

### 5. Competitive bidding

- [x] Overcalls and takeout doubles, with their answers
- [x] Defence to the artificial 1♣ and 1♦, to 1NT, weak twos and preempts
- [x] Michaels, Drury, Lebensohl
- [x] Our own openings after the opponents come in
- [x] Tests

### 6. Slam conventions

- [x] RKCB with this system's answers, and Gerber over 1NT
- [x] The queen ask, DOPI and ROPI. The user does not want the king ask, Exclusion or Josephine
- [x] Cue bids after 1M-2NT, and in a game force once a major is agreed

## Decisions

- There is no 3NT opening: it is rare, and the system is simpler without it.
- Third seat: one-level suits open from 10 points, and a weak two can have five cards, but not both
  a point and a card weaker on the same hand.
- A five-card major is opened even with a longer minor, because the answers to 2♣ and 1♦ cannot
  show it. A hand that fits both 2♣ and 1♦ opens 2♣.
- With 11 points a hand opens at the one level (or 2♣), so weak openings are 6-10.
- The fallback (`fallback.py`) is natural and nothing in it is forcing. Once the opponents have
  come in, `compete.py` is used instead for calls without rules of their own.
- Three-level preempts are 6-10 points, with six cards only in clubs and with a good suit. A
  five-card weak two in third seat also needs a good suit.
- Weak openings in fourth seat are the same as elsewhere. It is rare, and can be looked at later.
- After 1NT: 8-9 points invite, 10+ is game, 16-17 bid 4NT. Opener's minimum is 15 and maximum
  16-17. The good six-card suit at the three level has 5-9 points.
- After 1♥ and 1♠: opener's minimum is 11-13 and maximum 14-16; responder invites with 11-12 and
  bids game with 13+. New suits at the two level need 11+, and 1♠ over 1♥ needs 6+.
- 1M-2M is 6-10 and 1M-2NT 11+. 1M-3M is 3-6 points with four cards, not balanced. A splinter is
  11-15 points with four cards.
- After 1M-2NT the autosplinter needs a maximum and six trumps. 4M is a maximum with nothing to show.
- 1♥-1♠-1NT is 11-15 balanced, and 2NT is 16. Checkback needs 11+ points and five spades.
- In 1♥-1♠-2♣/♦ the fourth suit is forcing to game, with five spades. Responder has no other
  forcing new suit in the second round yet: with game values it bids game.
- After 1♣: 1♦ is 0-7 points. With 8+ the longest suit is bid, the higher of two, but a balanced
  hand with a five-card minor bids no-trump.
- After 1♣-1♦: 1NT, 2NT and 3NT are also bid with 5-4-2-2 and a five-card minor; 26+ bids 4NT.
  Majors promise five cards. A 4-4-4-1 hand bids a four-card minor, clubs if it can.
- After 1♣-1♦ a suit without a jump is 17-21 points, and a jump is 22+ and forcing to game.
- After 1♣-1♦-1♥/♠/2♣/♦ a new suit by responder is forcing for one round. Game needs 24 points
  with a major fit and 25 without. These auctions are bid by `limited.py`.
- After 1♣-1♦-1NT responder needs 6 points to invite and 7 for game; after 2NT, 4 for game. Two of
  a suit is to play, and three of a major is five cards and forcing to game.
- After 1♣-2♥/♠ opener needs 18 points to invite and 20 for game with two cards in the suit. A new
  suit is 21+, five cards, and forcing to game.
- After a game force `game_force.py` bids for both: a fit or no-trump is bid to game at once with a
  minimum, and slowly with three or more points extra. 4NT without a fit invites a slam.
- Third seat: a 10-point hand with five clubs passes, because it would often have no rebid after 1♦.
- After 1♦: a four-card major comes before a minor. The strong jumps are 17+ points, so 1♦-1M with
  17+ is exactly four cards. 2♣/♦ is 11-16 not balanced, or 16+ balanced. 3NT is 13-15 balanced.
  With 0-5 points responder passes, whatever the diamonds.
- After 1♦-1M: a raise has four cards. 1NT is 10-14 balanced; 2♣ has four diamonds too.
- Checkback after 1♦ is 11-16 points and five cards. Opener's maximum is 13+, enough for game, and
  over a minimum responder bids game with 13+.
  After 1♦-1M-2♣/♦, two of the other major says the same, and is artificial.
  After 1♦-1♠-2♣/♦-2♥ opener does not raise hearts, so a 4-4 heart fit can be lost. This is left
  as it is unless it turns out to matter.
- After 2♣: 2♥/♠ is 6-10 with five cards. 3♥/♠ is 13+ with five or 11+ with six, and forcing to
  game. 2NT is 11-12 balanced without a four-card major. 3♣ is 8-10 with three clubs. Every other
  hand with 11+ bids 2♦.
- Weak twos: opener's minimum is 6-8 and maximum 9-10; a good suit has two of the ace, king and
  queen. 2NT is 15+, and game needs 15-17 by the answer. A new suit is 10-14 at the two level and
  15+ at the three level, also with a jump. Raises are to play.
- After 2NT: three of a minor is to play, five of a minor is 13+ with four cards, three of a major is
  16+ with six cards and forcing, 3NT is 17+.
- After a three-level preempt a new suit at the three level is 14-17 with six cards.
- An opponent's opening is artificial if it did not show its suit.
- Overcalls: 8-15 points and five cards at the one level; four-card overcalls are left out. At the
  two level 11-15 with five cards and a decent suit, or 8+ with six. At the three level 12-15.
  Over weak openings two-level overcalls are also 11-15. With 16+ a hand doubles first.
- Weak jump overcalls and the jump to 2NT are 6-10 points and are answered like our own weak
  openings. Over a weak two 2NT is natural, 16-18, and 4NT is both minors.
- 1NT overcall: 16-18, answered like the opening. In the pass-out seat 12-15.
- Takeout double: 12-15 with three cards in every unbid suit (four if there are two) and no
  five-card major, or 16+. With 10-11 it needs a singleton in their suit, or a doubleton in the
  pass-out seat. Four-level bids are doubled with 14+, not forcing.
- Over 1NT a double is 16+. Over an artificial 1C it is 8-15 with five clubs. 2C for the majors is
  at least 5-4 and 8-15. Michaels is 8+ and is only used directly over the opening.
- Drury needs three cards. After an overcall it is 11+ points and the good answers are 12+. After a
  third-seat opening it is 9-10, because a passed hand has no more, and the good answers are 14+
  instead of just an opening hand. The good answers are forcing to game. If they bid clubs, 2C is
  their suit with the same meaning.
- Lebensohl is used over 2D, 2H and 2S. Over 1NT a double is for penalty with four cards, a new
  major at the three level is forcing with 10+, and 8-9 points without a long suit pass.
  Over a doubled weak two the three-level bids are 9-11.
- After our 1C and an overcall: a double is 5-7 points. With 8+ responder bids a five-card suit,
  no-trump with a stopper, or else their suit, all forcing to game. Their suit asks for a stopper:
  opener bids no-trump with one, but shows a six-card major first. If their suit cannot be bid
  below 3NT, 3NT is bid without a stopper. Over an overcall above 3NT a double is 8+, for penalty.
- After our 1C and a double: a redouble is 5-7 points and a pass 0-4. The rest is unchanged, but
  1D is not used. If the pass comes back to opener, opener bids as after 1D, except that clubs are
  not bid: a hand with nothing else plays 1C doubled.
- After our other openings and an overcall: a double is for takeout up to 3C, with 6+ points at the
  one level and 8+ at the two level. A double of an overcalled 1H promises four spades, so 1S is
  five. New suits are 11+ at the two level, and 13+ and forcing to game at the three level. Their
  suit is 11+ with support for a major, and otherwise 13+ and forcing to game. A double by the
  opponents changes nothing except over 1C, and there is no other redouble.
- In a game-forcing auction a pass over their bid is forcing, and a double is for penalty.
- Vulnerability is not looked at.
- The last answers set up for a call in a rule list replace the earlier ones. A call with two
  meanings must get only the answers for the meaning it has.
- `partnership.py` has the shared helpers. `forcing()` marks a bid that partner must not pass.
- 4NT is RKCB for a major that both have shown (eight cards together), or that partner's last bid
  showed with five cards. Otherwise it is an invitation as before. Rules are in `slam.py`.
- RKCB asks from 31 points together with a fit. Six needs four key cards and the queen, or all five.
  If the queen can be missing the next suit that is not trumps asks for it. With hearts there is no
  room for that over 5D, and six is bid. Seven needs all five, the queen and 37 points.
- An answer with five key cards is the same as with two, and Gerber's with four aces as with one.
- Gerber is 16+ points and a six-card suit. It stops in game with two aces missing, in 4NT if the suit
  is a minor. Without such a suit 1NT-4NT and 1NT-6NT are on points.
- Slams in no-trump and the minors, after Stayman or a transfer, and where 4NT would not be RKCB,
  are still bid on points alone (33+).
- Cue bids (`cue_bids.py`) show the ace, king, a singleton or a void, the cheapest first, so a
  skipped suit has no control. They are used below game after 1M-2NT and opener's answer, and in a
  game force after 1C when partner has just agreed a major. An autosplinter shows a control, a
  natural suit does not.
- The first cue bid needs 31 points opposite partner's maximum: 18+ after 1M-2NT-3M and 15+ after
  opener's other answers. After 1C it also needs three points extra. Partner then always shows a
  control below game, without extra points.
- In these auctions 4NT needs a control in every side suit, by either hand, and 31 points. A hand
  that can not control a suit partner skipped bids game. A suit there was no room to show is not
  held to be open. There are no cue bids above game, or after splinters.
- DOPI and ROPI: double or redouble = 0 or 3, pass = 1 or 4, and the next two steps are 2 without
  and with the queen. There is no queen ask after them. Without a slam the asker doubles their bid
  or leaves partner's double in. Over 5NT and higher DOPI is not used.
  When an answer goes past five of the trump suit the pair must bid six, even with two key cards
  missing. This is rare and left as it is.
- Decisions about the system itself, such as 17+ points for 1♣, are in `Rannaruutu.md`.

## Open questions

None. Ask the user when `Rannaruutu.md` does not cover a hand, and write the answer above.
