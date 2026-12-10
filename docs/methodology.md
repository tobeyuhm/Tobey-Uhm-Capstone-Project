# Methodology

Tobey Uhm - FIN 43900 Capstone. Decision date and information cutoff: November 30, 2026.
Source ids (C1, M2, J1 ...) refer to `docs/source-register.md`.

## 1. Design in one picture

```
Q3 2026 10-Q, 8-K (C1, C2)                      Prices (M1), Treasury curve (M2)
        |                                                   |
        v                                                   v
 CORPORATE COMPONENT (Project 1, joby/model.py)    INVESTMENT COMPONENT (Project 2, p2/)
 three-statement forecast, FCFF, WACC               trailing estimates, mandate rules,
 bear / base / bull value per share                 minimum-volatility grid optimizer
        |                                                   ^      |
        |   10-year Treasury yield  <-----------------------+      |
        |   (interface 1: shared risk-free rate)                   |
        v                                                          |
 BRIDGE (src/valuation.py, src/integration.py)                     |
   forward expected return  ---- interface 2: mu_override_pct ---->|
   eligibility gate E1-E4   ---- interface 3: issuer_limit ------->|
        ^                                                          v
 AI EVIDENCE (src/ai_evidence.py + guards)          four portfolios, satellite test, replay
   evidence state -> probability set, test E1                      |
                                                                   v
                              DECISION ENGINE (src/decision_engine.py)
                              investment action + system-use criteria
```

## 2. Corporate component

Reused: Project 1's model. It forecasts revenue, costs, capital spending, working capital, taxes
with net operating losses, and funding for 2026 Q4 through 2031, converges to steady state by
2040, and discounts free cash flow to the firm at the WACC.

Updated for the capstone (file `data/corporate/joby_inputs_2026-11-30.json`):

- Balance sheet at September 30, 2026: cash and short-term investments $2,197.9M; convertible
  notes $690M principal; mortgage $30.75M; warrants $12.1M; Blade earnout settled, so zero.
- Shares: 1,016.6M basic at November 2, 2026, plus restricted units, awards and options: 1,077.0M diluted.
- Nine-month 2026 actuals are removed from the 2026 plan, leaving a one-quarter stub (Q4 2026).
- Services (Blade and other) revenue, R&D, SG&A and capital spending paths are re-based to the Q3
  run rate and the November 4 guidance (J2).
- Fleet, flight hours, revenue per flight hour, margins and the convergence block are unchanged
  from Project 1 (J2, J3).

Cost of equity = risk-free 4.94% + beta 1.8 x equity risk premium 5.0% = 13.94%. WACC 13.26%
uses the convertible notes at fair value for the debt weight and an 8% pre-tax cost of debt (J1).

Enterprise value to equity: add cash and short-term investments; subtract the convertible notes
at principal (the value is far below the $14.19 conversion price), the mortgage and the warrants
at fair value; divide by diluted shares.

**Scenarios** (`src/scenarios.py`, calling Project 1's helpers unchanged):

| Scenario | Definition |
|---|---|
| Bear | Certification and paid launch two years late; development spending runs two years longer |
| Base | Paid eVTOL service from 2027; 320 aircraft in average service by 2031 |
| Bull | Fleet 40% larger and utilization 10% higher |

**Liquidity** (`src/corporate_model.py::liquidity`). Available liquidity = cash and short-term
investments less committed uses (Resonant cash consideration, $450M). Conditional sources are
listed and excluded. Two burn rates: reported (Q3 operating cash use plus capital spending, per
month) and modelled (FY2027 base case). Runway = available liquidity / burn. The lower runway binds.

**Dilution** (`funding_and_dilution`). When cash would fall below $500M the model issues shares at
90% of the current price. The table shows total new equity, new shares and what today's holders own after.

## 3. Bridge: from scenario values to one return

`src/valuation.py::forward_return`:

1. Floor each scenario's value per share at zero (limited liability).
2. Grow each value at the cost of equity for the horizon T (3 years): the price if the market
   comes to agree with that scenario.
3. Probability-weight the three future prices.
4. Expected annual return = (expected future price / today's price)^(1/T) - 1.

With V = (0, 0.115, 3.366), probabilities (35%, 45%, 20%), cost of equity 13.94%, T = 3 and price
$4.02: expected future price $1.07, expected return -35.6% a year. This is not the average of the
three scenario returns; `tests/test_integration.py` checks that.

Why this form: the portfolio model needs an arithmetic expected annual return in the same units
as its trailing means. The horizon is a judgment (J4). It is tested from 1 to 5 years.

## 4. Eligibility gate

`src/integration.py::eligibility`. This is Project 1's initiate rule and Project 2's JOBY trigger.

| Test | Rule | Origin |
|---|---|---|
| E1 | FAA type certificate issued, per validated and human-approved AI evidence | Project 1 trigger |
| E2 | Price at or below 75% of base value | Project 1 margin of safety |
| E3 | Runway at least 12 months with conditional financing excluded | Project 1 liquidity trigger |
| E4 | Forward expected return at or above the mandate objective (CPI 2.5% + 4% = 6.5%) | New |

All four pass: the issuer cap stays at the mandate's 8%. Any fails: the cap passed to the
optimizer is 0%. E3 failing, or no certificate by December 31, 2027, makes the action EXCLUDE.

## 5. Investment component

Reused unchanged: Project 2's `run_decision`. Universe BIL, IEF, AGG, LQD, ACWI, JOBY. Expected
returns and covariances from 36 monthly returns (December 2023 to November 2026). An exhaustive
5% grid finds the minimum-volatility portfolio that meets every hard rule:

| Rule | Limit |
|---|---|
| O1 return objective | Net expected return at least 6.5% |
| M3 payout reserve | BIL + IEF at least 3% (four quarters of payouts) |
| M5 issuer limit | JOBY at most 8% (0% when the gate fails) |
| R1 loss limit | One-year 95% parametric loss at most 10% |
| G1 turnover | Above 25% needs committee approval (reported, not enforced) |

Four portfolios are compared: (1) Project 2's process with the trailing-mean JOBY return; (2) the
integrated run with the forward return and gated cap; (3) JOBY removed from the universe; (4) the
integrated run with JOBY's bear-case return. If no grid point meets every rule the system reports
"no feasible mix" and the best achievable return. It does not relax a rule.

Metrics reported and why: net expected return, volatility, Sharpe ratio (excess over BIL's
trailing mean) and the 95% one-year loss all follow from the mean-variance inputs. Payout
coverage is the reserve sleeve divided by annual payouts. I do not report maximum drawdown or
tracking error for the forward portfolios because the method does not produce them. The
walk-forward replay reports realised drawdown for history only.

**Satellite test** (`src/portfolio_model.py::satellite_analysis`). The optimizer never proposes
JOBY, so I test a proposal directly: 5% and 8% JOBY funded pro rata from the ACWI and AGG parts
of the policy core (ACWI 57.5 / AGG 37.5 / BIL 5; the payout reserve is untouched; J6), under
three JOBY return views (trailing, forward, bear). Each mix goes
through Project 2's rule checker. The bear-loss budget sizes any future position: the bear case
loses 100%, and I cap that loss at 3% of the reserve, one year of payouts.

**Replay** (`replay_gate`). Project 2's walk-forward (December rebalances, 2012 to 2026) is run
twice: as built, and with the JOBY cap at 0% because no type certificate existed at any date.

## 6. AI evidence component

See `docs/validation-and-ai-use.md` section 6. Summary: the model classifies 14 passages; ten
guards check the reply against the source text; I approve or reject; `derive_gate` turns accepted
items into an evidence state:

| Evidence state | Meaning | Probability set (bear / base / bull) |
|---|---|---|
| UNVERIFIED | No valid run. Gates closed | 35 / 45 / 20 (same as PRE_CERT) |
| PRE_CERT | Valid run; no certificate evidenced | 35 / 45 / 20 |
| CERTIFIED | Accepted, approved item says the certificate was issued | 20 / 50 / 30 |
| PAID_SERVICE | Accepted, approved item says fare-paying eVTOL service has begun | 10 / 50 / 40 |

The probability sets were written before any AI run (J5). The AI selects among them. It does not set them.

## 7. Decision engine

**Investment action** (`investment_action`): EXCLUDE if an exclusion condition holds; INITIATE A
LIMITED CONDITIONAL POSITION if all four tests pass, sized at the smaller of the issuer cap and
the bear-loss budget; otherwise DEFER INVESTMENT PENDING MILESTONES at 0%.

**System use** (`system_use`): REJECT if a regression or test fails (U1 to U3); DEFER if the action
changes inside the robustness grid (U4); REVISE if the AI run, human review or locked record is
incomplete (U5 to U7); APPROVE only when all seven are met.

**Robustness** (`robustness`): bull probability 0% to 100% in steps of 10 (the rest split between
bear and base in their baseline ratio), horizons 1, 2, 3 and 5 years: 44 cells.

"Net" expected return is after Project 2's trading costs on turnover. ETF adjusted prices are
already net of fund expenses, so expense ratios are not subtracted again.

## 8. Interface checks that stop the run

| Check | Tolerance |
|---|---|
| Risk-free rate in the corporate file equals the Treasury curve | 1 basis point |
| Treasury observation age | 7 days |
| Valuation price equals the month-end price in the portfolio data | 1% |
| Decision dates agree across the corporate file, the mandate and the integration file | exact |
| Balance sheet age at the decision date | 135 days |
| Scenario probabilities | each 0 to 1; sum 100% |

## 9. Assumptions that carry the result

| Assumption | Value | Tested |
|---|---|---|
| Fleet path (J2) | 320 aircraft in average service by 2031 | x0.7 and x1.3; reverse DCF |
| Revenue per flight hour (J2) | Project 1 value | x0.8 and x1.2 |
| Steady-state gross margin (J3) | Project 1 value | 35% and 45% |
| Beta, equity risk premium (J1) | 1.8, 5% | 1.4 to 2.2; 4% to 6% |
| Scenario probabilities (J5) | 35 / 45 / 20 | Bull 0% to 100% |
| Convergence horizon (J4) | 3 years | 1, 2, 3, 5 years |
| Issue price for new equity | 90% of current price | Not varied; disclosed |

## 10. Limitations

See page 7 of the app. The most important: the valuation rests on a business with no revenue
yet; the probabilities are judgment; ETF returns are trailing means; risk numbers assume
normality; the AI reads only what it is given.
