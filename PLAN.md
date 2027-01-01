# Plan: remove conventions from Rannaruutu

Rannaruutu is a second system next to 2/1, which must not change. The bidding is defined in
[Rannaruutu.md](Rannaruutu.md). The rules are Python, in `src/bridgit/systems/rannaruutu/`, and
cover the whole auction. The user's partner does not accept new conventions, so the ones below go.
Do not put another convention in their place.

**Status:** done. Nothing else is planned.

**How to use this file:** tick tasks as they are finished, and add decisions and open questions as
they come up. Commit this file with the code.

## Tasks

For each one, remove the rules and their tests, give the hands that used it the natural bid below,
and update `Rannaruutu.md` and the decisions. All tests must pass, including those of 2/1.
The user agreed to the replacement bids.

- [x] 4-4-4-1 responses, 1♣-3♣/♦/♥/♠ (`strong_club.py`). Instead: no-trump by points
- [x] Splinters over 1♥/1♠, and autosplinters after 1M-2NT (`major_responses.py`; `cue_bids.py` goes
      on after an autosplinter). Instead: 2NT, and opener's other answers to it
- [x] Fourth suit forcing after 1♥-1♠-2♣/♦ (`major_rebids.py`). Instead: game
- [x] The artificial two of the other major after 1♦-1M-2♣/♦ (`one_diamond.py`). Instead: 2NT to
      invite, or game. Checkback 2♣ stays
- [x] Drury, after a third-seat opening and after an overcall (`drury.py`, used by
      `major_responses.py` and `advances.py`). Instead: 2M, or 3M to invite after an overcall
- [x] Michaels (`defence.py`, `advances.py`). Instead: overcall the higher suit
- [x] Lebensohl, after our 1NT and after a doubled weak two (`lebensohl.py`, used by
      `interference.py` and `advances.py`). Instead: suits and 2NT are natural
- [x] Gerber over 1NT (`slam.py`, used by `notrump.py`). Instead: the quantitative 4NT or a transfer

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
- 1M-2M is 6-10 and 1M-2NT 11+. 1M-3M is 3-6 points with four cards, not balanced.
- After 1M-2NT the fit is agreed and both show controls, the cheapest first (`major_raise.py`).
  Below 3M this promises no extra strength, so a minimum does it too. 3M is "nothing more" and can
  be passed. A minimum does not go on to the four level. Decided by the user.
- Responder bids game there with 13+, or with 11-12 if every side suit has a control. Otherwise it
  stops in 3M, and opener bids game over that with 14+.
- 1♥-1♠-1NT is 11-15 balanced, and 2NT is 16. Checkback needs 11+ points and five spades.
- After 1♥-1♠-2♣/♦ and 1♦-1M-2♣/♦ responder has no forcing new suit: with game values it bids game,
  usually 3NT, so a 5-3 fit in responder's major can be lost.
- After 1♣: 1♦ is 0-7 points. With 8+ the longest suit is bid, the higher of two, but a balanced
  hand with a five-card minor bids no-trump. So does 4-4-4-1, so no-trump can have a singleton.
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
  at least 5-4 and 8-15.
- After a major overcall three of the major is 11-13 with three cards, accepted with 12+, and game is
  14+. There is no weak raise to three; their suit is 15+ and asks for a stopper. After a third-seat
  opening a passed hand with support raises to two.
- If our 1NT is overcalled with 2D, 2H or 2S: a double is for penalty with four cards, a new major at
  the three level is forcing with 10+, three of a minor is 0-9 with six cards, 2NT is 8-9 with a
  stopper, and their suit is 10+ without one. The other hands with 0-9 points pass.
- Over a doubled weak two, 9-11 points bid a minor without a jump, because a jump would go past 3NT.
- After our 1C and an overcall: a double is 5-7 points. With 8+ responder bids a five-card suit,
  no-trump with a stopper, or else their suit, all forcing to game. Their suit asks for a stopper:
  opener bids no-trump with one, but shows a six-card major first. If their suit cannot be bid
  below 3NT, 3NT is bid without a stopper. Over an overcall above 3NT a double is 8+, for penalty.
- After that 5-7 point double (or redouble) a suit by opener is at least five cards, and at the one
  level it is forcing for one round. Decided by the user. Without five cards opener bids no-trump,
  even with no stopper. Over one of a major responder with three cards bids game with 7 points and
  three with 5-6, which opener accepts with 19. Otherwise it bids a five-card suit or 1NT.
- After 1C-1D and an overcall opener's suit is also at least five cards, but not forcing. Decided by
  the user. Without one opener bids no-trump with a stopper, or doubles for takeout up to 3C with
  four cards in an unbid major, whatever the length in their suit (decided by the user). Other hands
  double with 22+ and at most two cards in their suit, or pass.
- After our 1C and a double: a redouble is 5-7 points and a pass 0-4. The rest is unchanged, but
  1D is not used. If the pass comes back to opener, opener bids as after 1D, except that clubs are
  not bid: a hand with nothing else plays 1C doubled.
- After our 1C and their bid, if responder passes, opener with 17-20 bids a six-card suit up to the
  three level, and with 17-21 a five-card major up to the two level. With 21+ and six cards opener
  jumps, up to the three level. Responder may pass the jump, but bids four of the major with four
  cards, or with two and 3+ points, and 3NT with 4+ and a stopper. A double is for the other hands.
  The user decided on the jump, and on no takeout double with a good suit to bid.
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
- An answer with five key cards is the same as with two.
- Slams in no-trump and the minors, after Stayman or a transfer, and where 4NT would not be RKCB,
  are still bid on points alone (33+).
- Cue bids (`cue_bids.py`) show the ace, king, a singleton or a void, the cheapest first, so a
  skipped suit has no control. They are used below game after 1M-2NT and opener's answer, and in a
  game force after 1C when partner has just agreed a major. A natural suit does
  not show a control.
- After 1M-2NT a cue bid above 3M is a slam try. In other auctions the first cue bid needs 31
  points opposite partner's maximum, and after 1C also three points extra. Partner then always shows
  a control below game, without extra points.
- In these auctions 4NT needs a control in every side suit, by either hand, and 31 points. A hand
  that can not control a suit partner skipped bids game. A suit there was no room to show is not
  held to be open. There are no cue bids above game.
- DOPI and ROPI: double or redouble = 0 or 3, pass = 1 or 4, and the next two steps are 2 without
  and with the queen. There is no queen ask after them. Without a slam the asker doubles their bid
  or leaves partner's double in. Over 5NT and higher DOPI is not used.
  When an answer goes past five of the trump suit the pair must bid six, even with two key cards
  missing. This is rare and left as it is.
- A hand that has shown nothing does not pass partner's unlimited bid below game. It can pass if the
  next opponent bids, because partner has another turn. A hand that has shown its range can also
  pass: partner knows the range and must force with a strong hand. So new suits after an overcall
  are still not forcing. Decided by the user.
- If the next opponent bids over our takeout double, 6-10 points bid a five-card suit up to the three
  level or a four-card major at the two level, 7-10 bid 1NT, and 11+ bid game or their suit. 1NT is
  doubled for penalty with 11+. If that hand passes, the doubler doubles again with 18+ and at
  most four cards in their suit, or bids a five-card suit with 17-21. Opposite a second double
  7 points are enough for game.
- Decisions about the system itself, such as 17+ points for 1♣, are in `Rannaruutu.md`.

## Open questions

Ask the user when `Rannaruutu.md` does not cover a hand, and write the answer above.
