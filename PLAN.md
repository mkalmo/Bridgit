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
| 5. Competitive bidding | Not started |
| 6. Slam conventions | Not started |

**Next:** step 5.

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

- [ ] Overcalls and takeout doubles, with their answers
- [ ] Defence to the artificial 1♣ and 1♦, to 1NT, weak twos and preempts
- [ ] Michaels, Drury, Lebensohl
- [ ] Our own openings after the opponents come in
- [ ] Tests

### 6. Slam conventions

- [ ] RKCB with this system's answers, and Gerber over 1NT
- [ ] The rest of the list, as wanted: the queen ask, kings, Exclusion, DOPI and ROPI, Josephine

## Decisions

- There is no 3NT opening: it is rare, and the system is simpler without it.
- Third seat: one-level suits open from 10 points, and a weak two can have five cards, but not both
  a point and a card weaker on the same hand.
- A five-card major is opened even with a longer minor, because the answers to 2♣ and 1♦ cannot
  show it. A hand that fits both 2♣ and 1♦ opens 2♣.
- With 11 points a hand opens at the one level (or 2♣), so weak openings are 6-10.
- The fallback (`fallback.py`) is natural and nothing in it is forcing. It also bids
  whatever comes after the opponents enter the auction, until step 5.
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
- `partnership.py` has the shared helpers. `forcing()` marks a bid that partner must not pass.
- Slams are bid on points alone (33+) until step 6.
- Decisions about the system itself, such as 17+ points for 1♣, are in `Rannaruutu.md`.

## Open questions

None. Ask the user when `Rannaruutu.md` does not cover a hand, and write the answer above.
