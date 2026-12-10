# Decision Memo - Joby Aviation in the Meridian Foundation Reserve

**AI use.** I used Claude (Anthropic; Claude Code desktop app, model Claude Fable 5.2, December
2026) to recover my Project 1 and Project 2 work, write the integration code and tests, and draft
my documents and video scripts. Inside the system, a Purdue GenAI Studio model classifies
sentences from Joby's filings (`src/ai_evidence.py`, function `classify_disclosures`); its output
is used only after my guards and my review. The analysis and the decision are mine.

**Education, not investment advice.** This is a FIN 43900 course project on a fictional client
(the Meridian Foundation Reserve). It is education, not investment advice.

**To:** Meridian Foundation Reserve investment committee (fictional)
**From:** Tobey Uhm, lead analyst
**Decision as of:** November 30, 2026 (information cutoff the same day)
**Status:** system-use recommendation confirmed December 10, 2026, after the AI evidence run and the locked test.

## 1. Recommendation

1. **Investment action: DEFER investment pending milestones. Hold 0% of the reserve in JOBY.**
2. **System use: APPROVE, for one use only: screening and capping a single-company position
   such as JOBY.** All seven of my criteria are met: the reused engines reproduce Projects 1 and
   2; 81 tests pass; 12 cross-component tests behave as specified; the action is unchanged
   across 44 probability and horizon cells; a real Purdue GenAI Studio run passed the guards; no
   item is awaiting my review; and the locked prediction test is complete. The system is not
   approved for setting the core allocation. Project 2 rejected the optimizer for that use, and
   nothing here changes that.

## 2. What I am asking the committee to do

- Vote to hold 0% JOBY and keep it on the watch list.
- Adopt one standing rule: no single-company position is funded on a trailing-mean return alone.
  It needs a passed eligibility test from this system.
- Re-run the system at each Joby 10-Q, 10-K or milestone 8-K.

## 3. Why

The system joins two earlier pieces of work. Project 1 valued Joby with a free-cash-flow model.
Project 2 built the reserve's mandate and optimizer and estimated every asset's expected return
from 36 months of prices. Those two views of JOBY disagreed, and nothing connected them.

| | Project 2 alone | Integrated system |
|---|---:|---:|
| JOBY expected annual return | +12.3% (trailing 36-month mean) | **-35.6%** (scenario valuation) |
| JOBY issuer cap | 8% | **0%** (eligibility gate failed) |
| Risk-free rate in the valuation | 4.20%, typed by hand | 4.94%, from the Treasury curve |

**Corporate view (Q3 2026 10-Q, filed Nov. 5, 2026).** Q3 revenue was $55.1 million. $53.2
million of it was Blade passenger revenue from helicopter and seaplane flights. Paid passenger
revenue on Joby's own aircraft was zero. Cash and short-term investments were $2,198 million.
After the $450 million cash cost of the Resonant acquisition, and counting none of the
conditional financing (Toyota's $250 million second tranche, $620 million of at-the-market
capacity), the runway is 15.7 months at my modelled 2027 burn.

**Valuation.** Cost of equity 13.94%, WACC 13.26%.

| Scenario | Probability | Value per share | New equity needed to 2040 |
|---|---:|---:|---:|
| Bear: certification and launch two years late | 35% | $0.00 (model -$5.65) | $13,286M |
| Base: paid service from 2027 | 45% | $0.12 | $5,142M |
| Bull: 40% larger fleet, 10% more utilization | 20% | $3.37 | $3,805M |

The price on November 30 was $4.02. That is above the bull-case value. For $4.02 to be the base
value, the fleet would need to be 1.68 times my base case in every year (about 537 aircraft in
2031). The probability-weighted value is $0.73. Over a three-year horizon the expected return is
-35.6% a year, with an 80% probability of loss.

**Eligibility gate.** This is Project 1's initiate rule as code. Three of four tests fail: no FAA
type certificate is evidenced (E1); the price is far above 75% of base value, which is $0.09
(E2); the forward return is below the 6.5% objective (E4). Liquidity passes (E3). The issuer cap
passed to the portfolio is therefore 0%.

**Portfolio view.** All four portfolios come out the same: BIL 80% / ACWI 20%, net expected
return 6.76%, volatility 2.21%, 95% one-year loss 3.13%, and every checkable mandate rule passes.

| Portfolio | JOBY return used | JOBY weight |
|---|---:|---:|
| Project 2 process, trailing mean | +12.3% | 0% |
| Integrated: forward return and gate | -35.6% | 0% |
| JOBY excluded | n/a | 0% |
| Integrated, bear case | -100% | 0% |

I expected the optimizer to buy JOBY on its trailing mean. It does not. It minimises volatility,
and JOBY's 80% volatility keeps it out. The two components agree today for different reasons, and
that agreement is fragile. Two tests show where they disagree:

- **Satellite test.** An 8% JOBY position on the policy core passes every mandate rule when the
  rule checker uses the trailing mean. With the forward return the same position fails the loss
  limit. In the bear case an 8% position loses $8.0 million, which is 2.7 years of payouts.
- **Replay.** In December 2024 Project 2's process bought JOBY (5%, $5 million) on its trailing
  mean. With the gate, no portfolio passed the mandate and the process stopped. That is one
  observation. I do not claim the gate adds return.

**Robustness.** I varied the bull probability from 0% to 100% and the horizon from 1 to 5 years:
44 combinations. The action is DEFER at 0% in all 44. Three of them (6.8%) reach the 6.5%
objective, and the gate still fails on price and certification.

## 4. Validation in one paragraph

81 automated tests pass. The reused engines still reproduce Project 1's $0.34 and Project 2's
BIL 85% / ACWI 15% on their original data. 12 of 12 cross-component tests behave as specified,
including a stale Treasury curve, a price mismatch, probabilities that sum to 140%, a fabricated
AI quote and a liquidity shortfall. Details: `docs/validation-and-ai-use.md`.

- **AI evidence run:** four real replies were recorded on December 10, 2026 by the manual
  protocol. Three failed the guards (two from `gemma4:26b-a4b`, one from `codellama:latest`).
  The fourth, from `gpt-oss:120b`, passed: 11 items accepted, 4 rejected. The guards stopped it
  from labelling "substantially completed" certification stages as a completed milestone and
  from counting $620 million of share-sale capacity as cash. Evidence state: PRE_CERT, meaning
  no certificate and no paid service are evidenced. The decision does not depend on the AI
  opening a gate.
- **Locked Changed-Input Record (LCI-01, base case delayed one year):** run on December 10, 2026,
  after my prediction was committed (`4adaead`). I predicted every direction correctly and the
  decision effect (none). I underestimated the sizes: the base value fell from $0.12 to -$3.15,
  not to $0.09, and new equity needed rose by $2.5 billion, not $0.7 billion. A one-year slip
  erases the base case. That supports DEFER and shows how thin the base value is.

## 5. What the system cannot establish

- When, or whether, the FAA will issue the type certificate.
- What a paid eVTOL seat will earn. Fleet, utilization, fare and margins are my judgment.
- That the market price is wrong. The reverse DCF shows what the price needs, not that it is mispriced.
- The scenario probabilities. They are my judgment, written before the AI run.
- Tail risk. The 95% loss is a normal-distribution estimate; Project 2 showed it understates a year like 2022.
- Anything about a disclosure that is not in the 14 passages given to the AI component.

## 6. What would reverse the recommendation

| Monitor | Trigger | Effect |
|---|---|---|
| FAA type certificate | Issued and stated in a filing, validated by the guard, approved by me | Test E1 passes; probability set moves to CERTIFIED; re-run |
| Price against value | Price at or below $0.09 (75% of base value) with E1 passed | Test E2 passes |
| Forward return | Price at or below $0.89 on today's scenario values | Test E4 passes (forward return reaches 6.5%) |
| All four tests pass | Certificate, price, 12-month runway, forward return at or above 6.5% | DEFER becomes INITIATE A LIMITED CONDITIONAL POSITION of at most 3%: the size whose bear-case loss stays within 3% of the reserve (mandate cap 8%) |
| Liquidity | Runway under 12 months with conditional financing excluded (today 15.7) | DEFER becomes EXCLUDE |
| Deadline | No type certificate by December 31, 2027 | DEFER becomes EXCLUDE (Project 1 delay trigger) |
| Paid eVTOL service | Two reported quarters of fare-paying eVTOL revenue with fleet, hours and fare disclosed | Replace my judgment drivers with reported ones and re-value |
| System use | A reused engine stops reproducing Project 1 or 2, or any test fails | REJECT the system until repaired |
| System use | The action changes inside the tested probability and horizon grid | DEFER system use |
| System use | The AI guard rejects or flags more than a third of items on a new packet | REVISE |

## 7. Sources

Joby Form 10-Q for the quarter ended September 30, 2026 (filed November 5, 2026); Joby Form 8-K
Exhibit 99.1 (November 4, 2026); Yahoo Finance month-end adjusted prices; U.S. Treasury daily par
yield curve. Full list with links and dates: `docs/source-register.md`.
