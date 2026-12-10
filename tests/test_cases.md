# OutcomeSettle — test cases

Run manually in GenLayer Studio after deploying
`contracts/outcome_settle.py` (no constructor args).
Payable calls need the value field set as noted. Use
three Studio wallet accounts for the bettors (A, B, C)
plus the deployer account for market creation; switch
accounts from Studio's wallet menu.

## Evidence

All seeded markets use the same two sources, both
verified fetchable as plain text on 2026-12-07:

- Source A — Wikipedia, "2022 FIFA World Cup final":
  https://en.wikipedia.org/wiki/2022_FIFA_World_Cup_final
  ("Argentina won the ensuing penalty shoot-out 4–2 to
  win their third World Cup")
- Source B — Sports Mole match report:
  https://www.sportsmole.co.uk/football/argentina/world-cup-2022/match-analysis/argentina-3-3-france-argentina-win-4-2-on-penalties-highlights-man-of-the-match-stats_502268.html
  ("Argentina won the World Cup for the first time since
  1986 courtesy of a pulsating penalty shootout victory
  over France in the 2022 final")

The first 3,000 characters of each page already state
the outcome, so the verdict does not depend on the tail
of a long page.

## Two-day rhythm

The contract enforces both date gates with the agreed
current date: a resolution date must be in the future
when the market is created, betting closes on the
resolution date, and a market can only be resolved after
it. So run the cases in two batches. The concrete dates
below assume deployment on 2026-12-07 — shift them to
the actual deployment day (resolution date = tomorrow,
resolve the day after).

## Day one — open markets, place bets (resolution date 2026-12-08)
All Day-1 cases verified 2026-12-07 on deployment
0x9d8c7Fc7c1F1ec2e8D1952A128E65de3F51FC017 (see the
case-9 deviation note; final state: balance 21 GEN,
unresolved 21 GEN, 4 markets OPEN).

Seeded state to build: four markets, all with
resolution date 2026-12-08 and the two sources above.

1. `create_market("Did Argentina win the 2022 FIFA World
   Cup final?", "2026-12-01", sourceA, sourceB)` (a
   resolution date in the past) — expect rejection
   ("resolution date must be in the future").
2. `create_market("…", "2026-12-08", sourceA, sourceA)`
   (the same URL twice) — expect rejection ("the two
   source URLs must differ").
3. `create_market("Did Argentina win the 2022 FIFA World
   Cup final?", "2026-12-08", sourceA, sourceB)` —
   expect market id 0. Repeat for market 1 ("Did France
   win the 2022 FIFA World Cup final?"), market 2 ("Will
   Argentina win the 2026 FIFA World Cup final?") and
   market 3 ("Did Argentina win the 2022 FIFA World Cup
   final?"), all with resolution date 2026-12-08.
4. `place_bet(0, "YES")` with value 0 — expect rejection
   ("a bet must be at least 1 GEN").
5. `place_bet(0, "MAYBE")` with value 1 GEN — expect
   rejection ("side must be YES or NO").
6. Market 0 bets: account A `place_bet(0, "YES")` 2 GEN,
   account B `place_bet(0, "YES")` 1 GEN, account C
   `place_bet(0, "NO")` 3 GEN. Expect `get_market(0)`
   totals YES 3000000000000000000 wei, NO
   3000000000000000000 wei.
7. Market 1 bets: account A `place_bet(1, "NO")` 1 GEN,
   account B `place_bet(1, "NO")` 2 GEN, account C
   `place_bet(1, "YES")` 4 GEN. Pool 7 GEN.
8. Market 2 bets: account A `place_bet(2, "YES")` 2 GEN,
   account B `place_bet(2, "NO")` 2 GEN. Pool 4 GEN.
9. Market 3 bets: account A `place_bet(3, "NO")` 2 GEN,
   account B `place_bet(3, "NO")` 1 GEN. Pool 3 GEN,
   nothing on YES.
   DEVIATION (2026-12-07, first run): B was unfunded (Studio
   faucet per-address limit), so the first run placed the 1 GEN
   leg from account C instead; the retry then added B's 1 GEN
   as well. Market 3 pool is therefore 4 GEN (A 2 + C 1 + B 1),
   still nothing on YES. Total staked across all markets is
   21 GEN, not 20. Day-2 case 18 below is updated to match.
10. `place_bet(99, "YES")` with value 1 GEN — expect
    rejection ("unknown market").
11. `resolve_market(0)` while the resolution date has not
    passed (2026-12-07) — expect rejection ("resolution
    date has not passed yet: markets settle after the
    resolution date") and `get_market_status(0)` still
    `OPEN`.
12. Owner `withdraw(1 GEN)` — the whole balance (20 GEN)
    is staked in open markets — expect rejection
    ("amount exceeds the balance that is not staked in
    open markets").
13. `withdraw(1 GEN)` from account A — expect rejection
    ("only the owner can withdraw").

## Day two — resolve (2026-12-09, after the resolution date)

14. `place_bet(0, "YES")` with value 1 GEN on 2026-12-09 —
    expect rejection ("betting is closed: the resolution
    date has arrived").
    ✓ Verified 2026-12-09 (tx 0x80db8916…). Note: the
    1 GEN sent with the rejected call stayed in the
    contract balance (see case 19).
15. `resolve_market(0)` — expect `YES`. The 2 GEN and
    1 GEN YES bets split the 6 GEN pool pro-rata as 4 GEN
    (account A) and 2 GEN (account B); the 3 GEN NO bet
    pays nothing. `paid_wei` 6000000000000000000.
    Evidence names both sources stating Argentina won
    4–2 on penalties.
    ✓ Verified 2026-12-09 (tx 0xd9e82b27…; YES,
    paid_wei 6000000000000000000).
16. `resolve_market(1)` — expect `NO`. The 1 GEN and
    2 GEN NO bets split the 7 GEN pool pro-rata as 2 GEN
    (account A) and 4 GEN (account B); the 4 GEN YES bet
    pays nothing. `paid_wei` 6000000000000000000, leaving
    1 GEN of integer-division dust in the contract.
    Evidence names both sources stating France lost.
    ✓ Verified 2026-12-09 with a correction (tx
    0xc6837d37…; NO, but paid_wei 6999999999999999999):
    the split is pro-rata in wei, not whole GEN, so the
    1 GEN and 2 GEN bets received 7/3 and 14/3 GEN and
    only 1 wei of dust remained — the 2/4 GEN split and
    1 GEN dust above were a wrong expectation, not the
    contract's behaviour.
17. `resolve_market(2)` — expect `UNDECIDED`. Both
    bettors are refunded in full (2 GEN each),
    `paid_wei` 4000000000000000000. Evidence states
    neither source says anything about a 2026 final.
    ✓ Verified 2026-12-09 (tx 0xa7a8b23d…; UNDECIDED,
    paid 4 GEN).
18. `resolve_market(3)` — expect `YES`, with the pool
    refunded in full: there are no YES bets, so the
    no-winners rule refunds the three NO bettors (A 2 GEN,
    C 1 GEN, B 1 GEN — see the case-9 deviation note)
    instead of leaving the pool unclaimed.
    `paid_wei` 4000000000000000000 (4 GEN, not 3).
    ✓ Verified 2026-12-09 (tx 0x783d8d2f…; YES with no
    YES bets, paid 4 GEN refund).
19. Owner `withdraw(1 GEN)` — the dust left by market
    1's pro-rata split — succeeds, leaving the balance at
    0 GEN. Owner `withdraw(1 GEN)` again — expect
    rejection ("amount exceeds the balance that is not
    staked in open markets").
    ✓ Verified 2026-12-09 (withdraw tx 0xc7b83dcb…
    succeeded; second attempt tx 0x29b7787b… rejected).
    The withdrawn 1 GEN was the value left in the
    contract by the rejected case-14 bet, not market-1
    dust (that was 1 wei, see case 16).
20. `resolve_market(0)` again — expect rejection
    ("market already resolved").
    ✓ Verified 2026-12-09 (tx 0xb6eb7500…).
21. `resolve_market(99)` — expect rejection ("unknown
    market").
    ✓ Verified 2026-12-09 (tx 0x36ccb655…).

Final state (actual, 2026-12-09): all four markets
resolved, balance 1 wei (the market-1 rounding dust),
`get_unresolved_wei()` 0.
