# OutcomeSettle — test cases

Deployment under test:
`0xD382E774a054b2F56DEaA6FED0155eE916860274`
(deploy tx
`0x060ea6891efca79ed89f0ced8b25407e9243226e20da8f51cba16a99e98cbb9a`,
2026-12-15). This is the corrected deployment: `create_market`
validates the resolution date as a real calendar date in exact
`YYYY-MM-DD` form before storing a market.

Run in GenLayer Studio after deploying
`contracts/outcome_settle.py` (no constructor args), or against
the deployment above with `genlayer-js`. Payable calls need the
value noted. Use three accounts for the bettors (A, B, C); A is
also the deployer/owner.

## Evidence

All seeded markets use the same two sources, both verified
fetchable as plain text:

- Source A — Wikipedia, "2022 FIFA World Cup final":
  https://en.wikipedia.org/wiki/2022_FIFA_World_Cup_final
  ("Argentina won the ensuing penalty shoot-out 4–2 to
  win their third World Cup")
- Source B — Sports Mole match report:
  https://www.sportsmole.co.uk/football/argentina/world-cup-2022/match-analysis/argentina-3-3-france-argentina-win-4-2-on-penalties-highlights-man-of-the-match-stats_502268.html
  ("Argentina won the World Cup for the first time since
  1986 courtesy of a pulsating penalty shootout victory
  over France in the 2022 final")

## Two-day rhythm

The contract enforces both date gates with the agreed current
date: a resolution date must be a real calendar date in the
future when the market is created, betting closes on the
resolution date, and a market can only be resolved after it.
The run below opened markets on 2026-12-15 with resolution date
2026-12-16 and resolves on 2026-12-17. Shift the dates to the
actual deployment day (resolution date = tomorrow, resolve the
day after).

## Day one — date validation, open markets, place bets (2026-12-15)

1. Invalid resolution dates — each
   `create_market("Did Argentina win the 2022 FIFA World
   Cup final?", <date>, sourceA, sourceB)` must be rejected
   ("resolution date must be a real calendar date in
   YYYY-MM-DD format") and store nothing:
   - `zzzzzzzzzz` (malformed) — ✓ rejected on-chain
     2026-12-15 (tx 0x1e8efa25…, execution ERROR).
   - `2026-02-30` (impossible day) — ✓ rejected on-chain
     (tx 0x229c28d0…, execution ERROR).
   - `2026-13-01` (impossible month) — ✓ rejected on-chain
     (tx 0xa2b9a244…, execution ERROR).
   - `2026-1-1` (wrong shape), `2027-02-29` (not a leap
     year) and `2026-04-31` (April has 30 days) — ✓ each
     rejected 2026-12-15; `get_market_count()` still 0
     after all six attempts.
2. `create_market("…", "2026-12-01", sourceA, sourceB)` (a
   real date in the past) — expect rejection ("resolution
   date must be in the future"). ✓ Verified 2026-12-15.
3. `create_market("…", "2026-12-16", sourceA, sourceA)`
   (the same URL twice) — expect rejection ("the two
   source URLs must differ"). ✓ Verified 2026-12-15.
4. Create four markets, all resolution date 2026-12-16,
   sources A and B: market 0 "Did Argentina win the 2022
   FIFA World Cup final?", market 1 "Did France win the
   2022 FIFA World Cup final?", market 2 "Will Argentina
   win the 2026 FIFA World Cup final?", market 3 "Did
   Argentina win the 2022 FIFA World Cup final?".
   ✓ Verified 2026-12-15, ids 0–3 (txs 0xa71b5658…,
   0xcd49f3f1…, 0x4179d322…, 0xb1e317eb…).
5. Bet rejections: `place_bet(0, "YES")` with value 0
   ("a bet must be at least 1 GEN"), `place_bet(0,
   "MAYBE")` ("side must be YES or NO"), `place_bet(99,
   "YES")` ("unknown market"). ✓ All verified 2026-12-15.
6. Market 0 bets: A YES 2 GEN, B YES 1 GEN, C NO 3 GEN.
   Market 1 bets: A NO 1 GEN, B NO 2 GEN, C YES 4 GEN.
   Market 2 bets: A YES 2 GEN, B NO 2 GEN. Market 3 bets:
   A NO 2 GEN, B NO 1 GEN (nothing on YES).
   ✓ Verified 2026-12-15: totals M0 YES 3 / NO 3, M1
   YES 4 / NO 3, M2 YES 2 / NO 2, M3 YES 0 / NO 3;
   balance 20 GEN, unresolved 20 GEN, 10 bets.
7. `resolve_market(0)` before the resolution date —
   expect rejection ("resolution date has not passed
   yet") and status still `OPEN`. ✓ Verified 2026-12-15.
8. Owner `withdraw(1 GEN)` while the whole balance is
   staked — expect rejection ("amount exceeds the balance
   that is not staked in open markets"). `withdraw(1 GEN)`
   from B — expect rejection ("only the owner can
   withdraw"). ✓ Both verified 2026-12-15.

## Day two — resolve (2026-12-17, after the resolution date)

9. `place_bet(0, "YES")` with value 1 GEN — expect
   rejection ("betting is closed: the resolution date has
   arrived").
10. `resolve_market(0)` — expect `YES`. The 2 GEN and
    1 GEN YES bets split the 6 GEN pool as 4 GEN (A) and
    2 GEN (B); `paid_wei` 6000000000000000000.
11. `resolve_market(1)` — expect `NO`. The 1 GEN and
    2 GEN NO bets split the 7 GEN pool pro-rata in wei;
    `paid_wei` 6999999999999999999 (1 wei of dust).
12. `resolve_market(2)` — expect `UNDECIDED`, both bettors
    refunded in full (2 GEN each), `paid_wei`
    4000000000000000000.
13. `resolve_market(3)` — expect `YES` with the pool
    refunded in full under the no-winners rule (A 2 GEN,
    B 1 GEN), `paid_wei` 3000000000000000000.
14. Owner `withdraw(1)` — the 1 wei of pro-rata dust —
    succeeds; a second `withdraw(1)` is rejected (the
    accounted balance is 0). Withdrawals are capped
    against the contract's own ledger, so a payout still
    in flight cannot be withdrawn twice. `resolve_market(0)` again is rejected
    ("market already resolved"); `resolve_market(99)` is
    rejected ("unknown market").

Expected final state: all four markets resolved, accounted
balance 0, `get_unresolved_wei()` 0.
