# Locked Changed-Input Record LCI-01

**Who writes Part A:** Tobey Uhm, by hand, with every AI tool closed. Nothing in Part A may be
drafted, edited, hinted at or checked by an AI before the run. This file was created as an empty
template; the template text is not the prediction. Claude selected the input and wrote the
"before" column from the baseline output. Claude has not run the changed input and does not know
the result.

**Order of work (do not change it):**

1. Read the context below with AI open if you want. Then close every AI tool.
2. Fill in every `TOBEY:` field in Part A in your own words.
3. Commit and push (PowerShell, from the repository folder):

```powershell
git add docs/locked-changed-input.md
```
```powershell
git commit -m "LCI-01 locked prediction (AI off, before the run)"
```
```powershell
git push
```

4. Check the lock, then run the experiment once:

```powershell
python locked_test.py --check
```
```powershell
python locked_test.py
```

5. Fill in Part B from `outputs/validation/locked_changed_input_result.md`. Commit and push again.
   Do not edit Part A after the run. If a prediction was wrong, say so in Part B.

`locked_test.py` refuses to run while a `TOBEY:` field remains in Part A, while this file has
uncommitted changes, or while its commit is not on GitHub. It records the prediction commit id and
the run time itself. The app's "base-case certification delay" control stays locked until the
result file exists.

## Context (written before the run; contains no result)

**The one input changed**

| | |
|---|---|
| Input | `base_delay_years` (control in `src/integration.py::run_system`) |
| Old value | 0 years: base case has FAA type certification in time for paid eVTOL service from 2027 |
| New value | 1 year: certification and first paid eVTOL service slip one year, to 2028 |
| Units | whole years |
| Everything else | unchanged: prices, balance sheet, Treasury curve, mandate, scenario probabilities, bear and bull scenarios, evidence state |
| AI during the run | closed. `locked_test.py` calls no model; it reads the stored evidence gate |

**How the input enters the code.** `src/scenarios.py::build` passes the delay to Project 1's
`joby.model.delayed_certification`. That function moves the base-case commercial fleet, flight
hours and eVTOL margin one year later and holds development-stage R&D, SG&A and capital spending
for one more year. The corporate model then recomputes the base-case value per share. From there
`src/valuation.py::forward_return` recomputes the forward expected return,
`src/integration.py::eligibility` re-tests the gate, and Project 2's `p2.pipeline.run_decision`
re-optimises the four portfolios with the new return and issuer cap.

**Why this input is load-bearing.** The base case carries the largest probability weight, and the
certification date is the single event that Project 1's recommendation and Project 2's JOBY
trigger both wait for.

## Part A - my prediction (AI off, before the run)

**Transcription note:** Tobey wrote the answers below and pasted them into a Claude Code session
(Claude Fable 5.2, 2026-12-10). Claude copied them into this file word for word. It added no
content and gave no review, hint or feedback on them. The table gained one column to hold the
predicted values; the wording is unchanged. Claude had not run the changed input.

Date and time written: 2:42 pm on 12/10/2026 (as stated by Tobey; time zone not stated). Tobey wrote the prediction in Google Docs and copied and pasted it.

AI tools closed while writing (yes / no): Yes - "ai tools were closed" (as stated by Tobey).

| # | Output | Before (baseline, `outputs/baseline/report.md`) | Predicted direction | Predicted value |
|---|---|---|---|---|
| A1 | Base-case value per share | $0.1151 | Down ~20% | $0.0921 |
| A2 | Base-case new equity needed through 2040 | $5,142M | Up ~$700M | $5,842M |
| A3 | Base-case 2030 revenue | $1,156M | Down ~35% | $751M |
| A4 | First year of positive free cash flow | 2035 | Later by 1 year | 2036 |
| A5 | Probability-weighted value per share | $0.7250 | Down ~$0.012 | $0.7130 |
| A6 | JOBY forward expected annual return | -35.62% | Down ~0.2 percentage points | -35.82% |
| A7 | Binding liquidity runway | 15.7 months | Same | 15.7 months |
| A8 | Eligibility tests that fail | E1, E2, E4 | Same | E1, E2, E4 |
| A9 | Issuer cap passed to the portfolio | 0% | Same | 0% |
| A10 | Integrated portfolio weights | BIL 80% / ACWI 20% | Same | BIL 80% / ACWI 20% |
| A11 | Integrated portfolio net expected return | 6.76% | Same | 6.76% |
| A12 | Satellite test, forward view, core + 5% JOBY | PASS | Same, narrower margin | PASS |
| A13 | Investment action | DEFER, 0% | Same | DEFER, 0% |

**Expected decision effect.**

I expect the investment recommendation to remain DEFER with a 0% allocation to JOBY. The company already fails three eligibility tests, and a one-year commercialization delay would further weaken its investment case. Since JOBY is already excluded from the integrated portfolio, I would expect the portfolio allocation and expected return to remain unchanged.

I also expect the system-use recommendation to remain unchanged, provided the system appropriately incorporates the delay into its valuation and portfolio calculations. A deterioration in JOBY's fundamentals does not inherently indicate a deterioration in the reliability of the system.

**The finance reasoning behind my prediction.**

A one-year delay in FAA certification and paid commercial service would push revenue generation further into the future while JOBY continues incurring operating expenses, research and development costs, and capital expenditures. This would increase cumulative cash burn, create additional external financing requirements, and potentially dilute existing shareholders. Delaying future cash flows would also reduce their present value, resulting in a lower implied share price and a more negative forward expected return passed to the portfolio model.

Because only the base case changes, I expect the probability-weighted valuation to experience a relatively modest decline compared with the standalone base-case valuation.

I am least confident in A12, the satellite test, because its outcome depends on how close the existing portfolio is to its required performance threshold. Even a relatively small deterioration in JOBY's expected return could cause the satellite portfolio to fail if its existing margin of safety is sufficiently narrow.

## Part B - result (after the run)

Fill in after `python locked_test.py`. Copy numbers from
`outputs/validation/locked_changed_input_result.md`; do not retype from memory.

| Field | Value |
|---|---|
| Prediction commit id (printed by the script) | PENDING |
| Run time, UTC (printed by the script) | PENDING |
| Command | `python locked_test.py` |

| # | Output | Before | After | Predicted direction | Actual direction | Match? |
|---|---|---|---|---|---|---|
| A1 | Base-case value per share | $0.1151 | PENDING | | | |
| A2 | Base-case new equity needed | $5,142M | PENDING | | | |
| A3 | Base-case 2030 revenue | $1,156M | PENDING | | | |
| A4 | First positive free-cash-flow year | 2035 | PENDING | | | |
| A5 | Probability-weighted value today | $0.7250 | PENDING | | | |
| A6 | Forward expected annual return | -35.62% | PENDING | | | |
| A7 | Binding runway (months) | 15.7 | PENDING | | | |
| A8 | Eligibility tests that fail | E1, E2, E4 | PENDING | | | |
| A9 | Issuer cap passed | 0% | PENDING | | | |
| A10 | Integrated weights | BIL 80% / ACWI 20% | PENDING | | | |
| A11 | Integrated net expected return | 6.76% | PENDING | | | |
| A12 | Satellite forward, core + 5% JOBY | PASS | PENDING | | | |
| A13 | Investment action | DEFER, 0% | PENDING | | | |

**Decision effect (actual):** PENDING

**Where my prediction and the result differ, and why (failure diagnosis):** PENDING

**What I changed in the system or the recommendation because of this test:** PENDING
