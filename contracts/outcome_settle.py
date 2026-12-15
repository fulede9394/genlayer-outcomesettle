# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
from genlayer import *
import typing


@gl.evm.contract_interface
class _Wallet:
    class View:
        pass

    class Write:
        pass


def _pay(recipient: Address, amount: u256) -> None:
    # An account lives on the chain layer, so paying it is an
    # external message: it goes through this contract's ghost
    # contract and is delivered when the transaction finalizes.
    if int(amount) > 0:
        _Wallet(recipient).emit_transfer(value=amount)


def _is_real_date(value: str) -> bool:
    # True only for a real calendar date in exact YYYY-MM-DD
    # shape: ten characters, dashes in place, digits elsewhere,
    # a month of 1-12, and a day that exists in that month of
    # that year (leap years included). Strings such as
    # "zzzzzzzzzz", "2026-02-30" or "2026-13-01" are not dates
    # and must never be stored as one: a market pinned to a
    # date that does not exist could take bets it can never
    # settle.
    if len(value) != 10:
        return False
    if value[4] != "-" or value[7] != "-":
        return False
    digits = value[:4] + value[5:7] + value[8:10]
    if not digits.isdigit():
        return False
    year = int(value[:4])
    month = int(value[5:7])
    day = int(value[8:10])
    if year < 1 or month < 1 or month > 12 or day < 1:
        return False
    if month == 2:
        leap = (year % 4 == 0 and year % 100 != 0) or year % 400 == 0
        max_day = 29 if leap else 28
    elif month == 4 or month == 6 or month == 9 or month == 11:
        max_day = 30
    else:
        max_day = 31
    return day <= max_day


def _extract_date(page: str, marker: str) -> str:
    # Pull a YYYY-MM-DD date out of a JSON page, right after the
    # given marker. Returns "" when the marker or a well-formed
    # date is not there.
    if page == "":
        return ""
    parts = page.split(marker)
    if len(parts) < 2:
        return ""
    cand = parts[1][:10]
    if len(cand) != 10:
        return ""
    if cand[4] != "-" or cand[7] != "-":
        return ""
    digits = cand[:4] + cand[5:7] + cand[8:10]
    if not digits.isdigit():
        return ""
    if not _is_real_date(cand):
        return ""
    return cand


def fetch_today() -> str:
    # The current UTC date, read from public time sources. Two
    # independent sources are tried in order; the caller agrees
    # the result under strict_eq, so every validator must land
    # on the same date. Returns "" when neither source answers
    # readably - callers treat that as a safe, retryable failure,
    # never as a licence to skip the date rules.
    try:
        page = gl.nondet.web.render(
            "https://api.open-meteo.com/v1/forecast?latitude=51.50&longitude=0.00&current=temperature_2m&timezone=UTC",
            mode="text",
        )
    except Exception:
        page = ""
    found = _extract_date(page, '"current":{"time":"')
    if found == "":
        found = _extract_date(page, '"time": "')
    if found != "":
        return found
    try:
        page = gl.nondet.web.render(
            "https://worldtime.timezone.io/api/timezone/Etc/UTC",
            mode="text",
        )
    except Exception:
        page = ""
    found = _extract_date(page, '"utc_datetime": "')
    if found == "":
        found = _extract_date(page, '"datetime": "')
    return found


class OutcomeSettle(gl.Contract):
    """
    OutcomeSettle - a prediction market that settles itself
    from two independent sources.

    A prediction market is only as good as its settlement.
    When the answer to "did X happen?" is decided by one
    person, one screenshot or one website, the market is
    not a market, it is a promise. This contract makes the
    settlement a rule that anyone can re-check: the market
    creator pins, on-chain and before a single bet is
    placed, a YES/NO question, a resolution date, and TWO
    independent source pages that will state the outcome.
    Bettors stake GEN on YES or NO. After the resolution
    date, validators fetch both pinned sources and the
    market settles only when the two agree:

      YES        - both sources state the outcome happened;
                   YES bettors split the whole pool
                   pro-rata by stake
      NO         - both sources state it did not happen;
                   NO bettors split the whole pool
                   pro-rata by stake
      UNDECIDED  - the sources disagree, one cannot be
                   read, or neither states the outcome;
                   every bettor is refunded in full

    The payout - or the refund - moves in the same
    resolution call, so there is no second step where
    money can get stuck. Two guards sit around that core:

      Real dates only. The resolution date is validated as
      a real calendar date in exact YYYY-MM-DD form before
      the market is stored, so no market can be pinned to a
      date that does not exist and take bets it could never
      settle.

      Time-delayed double confirmation. A market can only
      be resolved after its resolution date, and the
      verdict needs both sources to agree. One source
      alone can never settle a market, and a market can
      never be settled early while its outcome is still
      open.

      No winners, no windfall. If the winning side has no
      bets at all, the pool is refunded to every bettor
      instead of being left for anyone to claim - the
      house never keeps a pool nobody won.

    The verdict word is agreed under strict_eq; the
    evidence - what each source says about the outcome -
    is agreed under prompt_comparative and stored with the
    market, so anyone can re-check what a settlement rests
    on. Bets are held in the contract while a market is
    open, and the owner may only withdraw GEN that is not
    staked in open markets.
    """

    owner: Address

    market_count: u256
    questions: TreeMap[u256, str]
    resolution_dates: TreeMap[u256, str]
    source_a_urls: TreeMap[u256, str]
    source_b_urls: TreeMap[u256, str]
    market_statuses: TreeMap[u256, str]
    market_evidence: TreeMap[u256, str]
    market_paid_wei: TreeMap[u256, str]
    total_yes_wei: TreeMap[u256, u256]
    total_no_wei: TreeMap[u256, u256]
    unresolved_wei: u256
    accounted_wei: u256

    bet_count: u256
    bet_markets: TreeMap[u256, u256]
    bettors: TreeMap[u256, Address]
    bet_sides: TreeMap[u256, str]
    bet_amounts: TreeMap[u256, str]

    OPEN = "OPEN"
    YES = "YES"
    NO = "NO"
    UNDECIDED = "UNDECIDED"

    def __init__(self):
        self.owner = gl.message.sender_address
        self.market_count = u256(0)
        self.bet_count = u256(0)
        self.unresolved_wei = u256(0)
        self.accounted_wei = u256(0)

    @gl.public.write
    def create_market(
        self,
        question: str,
        resolution_date: str,
        source_a_url: str,
        source_b_url: str,
    ) -> int:
        question = question.strip()
        resolution_date = resolution_date.strip()
        source_a_url = source_a_url.strip()
        source_b_url = source_b_url.strip()

        assert len(question) >= 10, "question too short"
        assert len(question) <= 200, "question too long"
        assert _is_real_date(
            resolution_date
        ), "resolution date must be a real calendar date in YYYY-MM-DD format"
        assert source_a_url.startswith("https://"), "first source URL must be https"
        assert source_b_url.startswith("https://"), "second source URL must be https"
        assert len(source_a_url) <= 300, "first source URL too long"
        assert len(source_b_url) <= 300, "second source URL too long"
        assert source_a_url != source_b_url, "the two source URLs must differ"

        # The market resolves in the future: nobody bets on a
        # question whose answer is already known to the
        # creator but not yet to the market.
        today = gl.eq_principle.strict_eq(fetch_today)
        assert today != "", "current date could not be confirmed"
        assert resolution_date > today, "resolution date must be in the future"

        mid = self.market_count
        self.questions[mid] = question
        self.resolution_dates[mid] = resolution_date
        self.source_a_urls[mid] = source_a_url
        self.source_b_urls[mid] = source_b_url
        self.market_statuses[mid] = self.OPEN
        self.market_evidence[mid] = ""
        self.market_paid_wei[mid] = "0"
        self.total_yes_wei[mid] = u256(0)
        self.total_no_wei[mid] = u256(0)
        self.market_count = mid + u256(1)
        return int(mid)

    @gl.public.write.payable
    def place_bet(self, market_id: int, side: str) -> int:
        mid = u256(market_id)
        assert mid in self.questions, "unknown market"
        assert self.market_statuses[mid] == self.OPEN, "market is not open"

        side = side.strip().upper()
        assert side == self.YES or side == self.NO, "side must be YES or NO"
        assert gl.message.value >= u256(10**18), "a bet must be at least 1 GEN"

        # Betting closes on the resolution date: no bets
        # once the outcome is due to be decided.
        today = gl.eq_principle.strict_eq(fetch_today)
        assert today != "", "current date could not be confirmed"
        assert (
            today < self.resolution_dates[mid]
        ), "betting is closed: the resolution date has arrived"

        bid = self.bet_count
        self.bet_markets[bid] = mid
        self.bettors[bid] = gl.message.sender_address
        self.bet_sides[bid] = side
        self.bet_amounts[bid] = str(int(gl.message.value))
        if side == self.YES:
            self.total_yes_wei[mid] = self.total_yes_wei[mid] + gl.message.value
        else:
            self.total_no_wei[mid] = self.total_no_wei[mid] + gl.message.value
        self.unresolved_wei = self.unresolved_wei + gl.message.value
        self.accounted_wei = self.accounted_wei + gl.message.value
        self.bet_count = bid + u256(1)
        return int(bid)

    @gl.public.write
    def resolve_market(self, market_id: int) -> str:
        mid = u256(market_id)
        assert mid in self.questions, "unknown market"
        assert self.market_statuses[mid] == self.OPEN, "market already resolved"

        # Copy storage into locals: non-deterministic blocks may not
        # touch contract storage, they may only capture local values.
        question = self.questions[mid]
        resolution_date = self.resolution_dates[mid]
        source_a_url = self.source_a_urls[mid]
        source_b_url = self.source_b_urls[mid]

        # Settlement happens only after the resolution date.
        # A premature resolution is rejected and the market
        # stays open, so it can be settled later.
        today = gl.eq_principle.strict_eq(fetch_today)
        assert today != "", "current date could not be confirmed"
        assert (
            today > resolution_date
        ), "resolution date has not passed yet: markets settle after the resolution date"

        def judge_outcome() -> str:
            try:
                page_a = gl.nondet.web.render(source_a_url, mode="text")
            except Exception:
                page_a = ""
            try:
                page_b = gl.nondet.web.render(source_b_url, mode="text")
            except Exception:
                page_b = ""
            prompt = f"""Decide the outcome of a prediction-market question using only the two source pages below. The question is: {question}

Each source must be checked on its own: does it state that the outcome happened, or that it did not happen? A source that does not mention the outcome at all states nothing about it.

--- Source A ---
{page_a[:3000]}

--- Source B ---
{page_b[:3000]}

Reply with exactly one word, nothing else:
YES - both sources state the outcome happened
NO - both sources state the outcome did not happen
UNDECIDED - the sources disagree, a source could not be read, or neither source states the outcome"""
            # Only an exact verdict word is accepted. Anything
            # else the model produces - extra words, negations,
            # partial matches - falls back to UNDECIDED instead
            # of being substring-matched into a verdict.
            raw = gl.nondet.exec_prompt(prompt).strip().upper()
            if raw == "YES":
                return "YES"
            if raw == "NO":
                return "NO"
            return "UNDECIDED"

        verdict = gl.eq_principle.strict_eq(judge_outcome)

        def summarize_evidence() -> str:
            try:
                page_a = gl.nondet.web.render(source_a_url, mode="text")
            except Exception:
                page_a = ""
            try:
                page_b = gl.nondet.web.render(source_b_url, mode="text")
            except Exception:
                page_b = ""
            prompt = f"""Summarize the evidence for a prediction-market question in one or two short sentences, using only the two source pages below. The question is: {question}

--- Source A ---
{page_a[:3000]}

--- Source B ---
{page_b[:3000]}

Name what each source says about the outcome, and whether a source could not be read or does not mention the outcome. For example: "Source A states Argentina won the 2022 World Cup final 4-2 on penalties; Source B states the same." If a source could not be read, say so for that source."""
            return gl.nondet.exec_prompt(prompt).strip()

        evidence = gl.eq_principle.prompt_comparative(
            summarize_evidence,
            principle="Two summaries are equivalent when they name the same outcome statement from each of the two sources, or the same failure to state it. Different wording does not make them different.",
        )

        # Settlement. The pool is every bet on this market.
        # Winners split it pro-rata by stake; with no
        # winners, or an UNDECIDED verdict, every bettor is
        # refunded in full. Either way the money moves in
        # this call, and the market closes.
        pool = self.total_yes_wei[mid] + self.total_no_wei[mid]
        paid = u256(0)
        if verdict == self.YES:
            winning_side = self.YES
            winning_total = self.total_yes_wei[mid]
        elif verdict == self.NO:
            winning_side = self.NO
            winning_total = self.total_no_wei[mid]
        else:
            winning_side = ""
            winning_total = u256(0)

        if winning_total > u256(0):
            for i in range(int(self.bet_count)):
                bid = u256(i)
                if self.bet_markets[bid] == mid and self.bet_sides[bid] == winning_side:
                    amount = u256(int(self.bet_amounts[bid]))
                    share = amount * pool // winning_total
                    _pay(self.bettors[bid], share)
                    paid = paid + share
        else:
            # No winners on the winning side, or UNDECIDED:
            # refund every bettor in full.
            for i in range(int(self.bet_count)):
                bid = u256(i)
                if self.bet_markets[bid] == mid:
                    amount = u256(int(self.bet_amounts[bid]))
                    _pay(self.bettors[bid], amount)
                    paid = paid + amount

        self.market_statuses[mid] = verdict
        self.market_evidence[mid] = evidence
        self.market_paid_wei[mid] = str(int(paid))
        self.unresolved_wei = self.unresolved_wei - pool
        # Payouts leave by external message and may not be
        # deducted from self.balance until finalization, so
        # the contract keeps its own ledger: accounted_wei is
        # what the contract holds for stakes, payouts and
        # dust, updated in the same call that moves money.
        self.accounted_wei = self.accounted_wei - paid
        return verdict

    @gl.public.write
    def withdraw(self, amount_wei: int) -> int:
        # The contract owner can take GEN back out - but only
        # the part that is not staked in open markets. Stakes
        # stay in the contract until their markets settle.
        assert gl.message.sender_address == self.owner, "only the owner can withdraw"
        amount = u256(amount_wei)
        assert amount > u256(0), "amount must be positive"
        free_wei = self.accounted_wei - self.unresolved_wei
        assert (
            amount <= free_wei
        ), "amount exceeds the balance that is not staked in open markets"
        self.accounted_wei = self.accounted_wei - amount
        _pay(self.owner, amount)
        return int(self.accounted_wei)

    @gl.public.view
    def get_market(self, market_id: int) -> typing.Any:
        mid = u256(market_id)
        assert mid in self.questions, "unknown market"
        return {
            "id": market_id,
            "question": self.questions[mid],
            "resolution_date": self.resolution_dates[mid],
            "source_a_url": self.source_a_urls[mid],
            "source_b_url": self.source_b_urls[mid],
            "status": self.market_statuses[mid],
            "evidence": self.market_evidence[mid],
            "paid_wei": self.market_paid_wei[mid],
            "total_yes_wei": str(int(self.total_yes_wei[mid])),
            "total_no_wei": str(int(self.total_no_wei[mid])),
        }

    @gl.public.view
    def get_bet(self, bet_id: int) -> typing.Any:
        bid = u256(bet_id)
        assert bid in self.bet_markets, "unknown bet"
        return {
            "id": bet_id,
            "market_id": int(self.bet_markets[bid]),
            "bettor": str(self.bettors[bid]),
            "side": self.bet_sides[bid],
            "amount_wei": self.bet_amounts[bid],
        }

    @gl.public.view
    def get_market_status(self, market_id: int) -> str:
        mid = u256(market_id)
        assert mid in self.questions, "unknown market"
        return self.market_statuses[mid]

    @gl.public.view
    def get_balance(self) -> int:
        # The contract's own ledger (stakes in, payouts and
        # withdrawals out). It matches the chain balance once
        # external payout messages finalize, and unlike the
        # raw balance it can never double-count a payout that
        # is still in flight.
        return int(self.accounted_wei)

    @gl.public.view
    def get_unresolved_wei(self) -> int:
        return int(self.unresolved_wei)

    @gl.public.view
    def get_market_count(self) -> int:
        return int(self.market_count)

    @gl.public.view
    def get_bet_count(self) -> int:
        return int(self.bet_count)
