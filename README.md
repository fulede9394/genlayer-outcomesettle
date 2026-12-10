# OutcomeSettle — prediction markets that settle themselves

A prediction market is only as good as its settlement. When the answer to
"did X happen?" is decided by one person, one screenshot or one website,
the market is not a market, it is a promise. OutcomeSettle makes the
settlement a rule anyone can re-check: the market creator pins, on-chain
and before a single bet is placed, a YES/NO question, a resolution date,
and TWO independent source pages that will state the outcome.

## How it works

1. **Open.** Anyone opens a market with a YES/NO question, a resolution
   date in the future, and two independent source URLs.
2. **Bet.** Bettors stake GEN on YES or NO (minimum 1 GEN per bet). Betting
   closes on the resolution date.
3. **Resolve.** After the resolution date, anyone may resolve the market.
   Validators fetch BOTH pinned sources and judge each one on its own:

   | Verdict | Meaning | Payout |
   |---|---|---|
   | `YES` | Both sources state the outcome happened | YES bettors split the whole pool pro-rata by stake |
   | `NO` | Both sources state it did not happen | NO bettors split the whole pool pro-rata by stake |
   | `UNDECIDED` | Sources disagree, one cannot be read, or neither states the outcome | Every bettor refunded in full |

   The payout — or the refund — moves in the same resolution call.

## Protections

- **Time-delayed double confirmation.** A market can only be resolved after
  its resolution date, and the verdict needs both sources to agree. One
  source alone can never settle a market, and a market can never be settled
  early while its outcome is still open. A premature resolution is rejected
  and the market stays open.
- **No winners, no windfall.** If the winning side has no bets at all, the
  pool is refunded to every bettor instead of being left for anyone to
  claim — the house never keeps a pool nobody won.
- **Stakes are reserved.** Bets are held in the contract while a market is
  open; the owner may only withdraw GEN that is not staked in open markets.
- **Evidence before verdict.** The verdict word is agreed under
  `strict_eq`; the evidence — what each source says about the outcome — is
  agreed under `prompt_comparative` and stored with the market.

## Contract

`contracts/outcome_settle.py` — `OutcomeSettle`, no constructor args.

- `create_market(question, resolution_date, source_a_url, source_b_url)` —
  returns the market id.
- `place_bet(market_id, side)` — payable, side `YES` or `NO`, minimum
  1 GEN. Returns the bet id.
- `resolve_market(market_id)` — settles after the resolution date; returns
  the verdict word.
- `withdraw(amount_wei)` — owner only, capped at the balance not staked in
  open markets.
- Views: `get_market`, `get_bet`, `get_market_status`, `get_balance`,
  `get_unresolved_wei`, `get_market_count`, `get_bet_count`.

## Evidence

The seeded test markets all use the same two sources, both verified
fetchable as plain text on 2026-12-07:

- Source A — Wikipedia, "2022 FIFA World Cup final":
  https://en.wikipedia.org/wiki/2022_FIFA_World_Cup_final
  ("Argentina won the ensuing penalty shoot-out 4–2 to win their third
  World Cup")
- Source B — Sports Mole match report:
  https://www.sportsmole.co.uk/football/argentina/world-cup-2022/match-analysis/argentina-3-3-france-argentina-win-4-2-on-penalties-highlights-man-of-the-match-stats_502268.html
  ("Argentina won the World Cup for the first time since 1986 courtesy of
  a pulsating penalty shootout victory over France in the 2022 final")

Markets 0 and 1 ask the decided 2022 questions (YES and NO cases);
market 2 asks about the 2026 final, which neither source states
(`UNDECIDED`); market 3 is a YES outcome with bets only on NO (refund
rule).

## Demo

The dApp in `app/` (static site: `index.html`, `app.js`, `style.css`) drives
the full lifecycle — open a market, place a bet, resolve — against the
contract on StudioNet through `genlayer-js`. Deploy it on Vercel with the
root directory set to `app`.

- Demo: https://genlayer-outcomesettle.vercel.app/
- GitHub: https://github.com/fulede9394/genlayer-outcomesettle

## Deployed

- Contract: `0x9d8c7Fc7c1F1ec2e8D1952A128E65de3F51FC017`
- Deploy tx: `0x8e9f18f6643a5761799dff00121199041822fd4374fac5171137de13309d240b` (FINALIZED, 2026-12-07)
- Network: GenLayer StudioNet (chain 61999)

## Tests

Full case list with expected and actual results: `tests/test_cases.md`.
Executed in GenLayer Studio on the deployed contract over a two-day
rhythm (open markets and place bets on 2026-12-07; resolve after the
resolution date on 2026-12-09) because the contract enforces both
gates with the agreed current date. All four markets resolved as
expected: market 0 YES (6 GEN pool paid), market 1 NO (7 GEN pool
split pro-rata in wei, paid 6999999999999999999 wei), market 2
UNDECIDED (4 GEN refunded), market 3 YES with no YES bets (4 GEN
refunded under the no-winners rule). The late-bet, duplicate-resolve
and unknown-market rejections and the owner dust withdrawal were also
verified. Final state: balance 1 wei, unresolved 0.

## Layout

```
contracts/outcome_settle.py — the contract
app/                          — static dApp (index.html, app.js, style.css)
tests/test_cases.md           — Studio test plan
SUBMISSION.md                 — portal submission texts (length-checked)
```
