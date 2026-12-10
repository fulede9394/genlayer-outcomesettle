# OutcomeSettle — portal submission draft (Projects, type 41)

Form: https://portal.genlayer.foundation/submit-contribution/?type=41
Submit with the account that owns this repo. Character counts
verified against the form limits.

## Project name
OutcomeSettle

## Primary tag
DeFi

## One-liner (limit 180)
Prediction markets that settle themselves: bet YES or NO on a pinned question, and validators resolve it from two independent sources — winners split the pool in the same call.

## What is this project? (limit 1000)
OutcomeSettle is a prediction market that settles itself from two independent sources. A market pins a YES/NO question, a resolution date and two source pages before anyone bets; bettors stake GEN on either side. After the resolution date, validators fetch both pinned sources: YES when both state the outcome happened, NO when both state it did not, UNDECIDED when they disagree, a source cannot be read, or neither states the outcome. Winners split the whole pool pro-rata by stake in the same resolution call; on UNDECIDED every bettor is refunded in full. If the winning side has no bets at all, the pool is refunded rather than kept. Betting closes on the resolution date, and the owner can only withdraw GEN not staked in open markets.

## How-to steps
1. Open the live demo (Website link below). The contract balance, staked amount, markets and bets load from the contract with no wallet connected.
2. Read market 0 (Did Argentina win the 2022 FIFA World Cup final?): YES — both pinned sources state Argentina won 4-2 on penalties; the YES bets split the 6 GEN pool 4/2.
3. Read market 1 (Did France win it?): NO — the same two sources state France lost, so the 1 GEN and 2 GEN NO bets split the 7 GEN pool pro-rata in wei (paid_wei 6999999999999999999, 1 wei of dust). Read market 2 (2026 final): UNDECIDED — neither source states a 2026 outcome, so every bettor was refunded.
4. Read market 3: a YES outcome with bets only on NO — the pool was refunded in full instead of being kept.
5. Or run your own cycle: open a market with a future date and two sources, place YES and NO bets, and resolve it after the date.

## Expected verification outcome (limit 500, stewards only)
Market 0 (Did Argentina win the 2022 FIFA World Cup final?) resolves YES: the 2 GEN and 1 GEN YES bets split the 6 GEN pool 4/2, and the 3 GEN NO bet pays nothing. Market 1 (Did France win it?) resolves NO: the 1 GEN and 2 GEN NO bets split the 7 GEN pool pro-rata in wei, paid 6999999999999999999 wei. Market 2 (2026 final) resolves UNDECIDED and refunds every bettor in full. Market 3 (YES outcome, bets only on NO) refunds all bettors. A premature resolution and a late bet are rejected.

## Website (required)
https://genlayer-outcomesettle.vercel.app/

## GitHub
https://github.com/fulede9394/genlayer-outcomesettle

## Contract link (optional field)
https://explorer-studio.genlayer.com/address/0x9d8c7Fc7c1F1ec2e8D1952A128E65de3F51FC017

## Evidence
- GitHub Repository (required): https://github.com/fulede9394/genlayer-outcomesettle
- GenLayer Explorer Contract: https://explorer-studio.genlayer.com/address/0x9d8c7Fc7c1F1ec2e8D1952A128E65de3F51FC017

## Logo
Optional in the form — none yet; one can be generated before submitting.
