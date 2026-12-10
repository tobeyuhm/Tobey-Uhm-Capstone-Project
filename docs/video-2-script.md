# Video 2 script - Technical overview

Limit 10:00. Target 9:00 (about 1,250 spoken words). Face on camera in a corner; screen share throughout.
Lines in [brackets] are directions. The AI-run and locked-test sections were filled from the records on December 10, 2026.

Screen-share cues are in capitals: [SHARE SCREEN - Aid N.N] means switch to that browser tab; [STOP SHARING] means back to face only. The aids are listed in order, with addresses, in `docs/visual-aids.md`.


| Time | Section |
|---|---|
| 0:00 | Two statements |
| 0:25 | Architecture |
| 1:20 | Corporate component and data |
| 2:25 | Interface 1: the shared risk-free rate |
| 2:55 | Interface 2: the forward return |
| 4:00 | Interface 3: the eligibility gate |
| 4:40 | Investment component and the four portfolios |
| 5:40 | The AI component and its guards |
| 6:50 | Tests, run live |
| 7:50 | Locked changed-input test |
| 8:25 | Reproduce it; limits |

---

**0:00 - Statements** [SCREEN SHARE ON from the start, face in a corner - Aid 2.1 ready on screen]

I'm Tobey Uhm. This is Video 2 of my FIN 43900 capstone, the technical overview.

I used Claude, from Anthropic, in the Claude Code desktop app, model Claude Fable 5.2, in December
2026, to recover my Project 1 and Project 2 work, write the integration code and tests, and draft
my documents and scripts. Inside the system, a Purdue GenAI Studio model classifies sentences from
Joby's filings. Its output is used only after my guards and my review. The analysis and the
decision are mine. This is a course project on a fictional client. It is education, not
investment advice.

**0:25 - Architecture** [SHARE SCREEN - Aid 2.1: docs/methodology.md, the diagram]

The system has five parts.

The corporate component is my Project 1 model, in the `joby` folder. It values Joby Aviation.

The investment component is my Project 2 engine, in the `p2` folder. It holds the mandate for the
Meridian reserve and an optimizer.

Between them is a bridge, in `src`. Three inputs cross it. The Treasury yield goes from the
portfolio side to the valuation. The forward return and the issuer cap go from the valuation to
the portfolio.

The fourth part is the AI evidence component. The fifth is a decision engine that turns the
numbers into an action.

Everything is standard-library Python. There is nothing to install.

**1:20 - Corporate component and data** [SHARE SCREEN - Aid 2.2: data/corporate/joby_inputs_2026-11-30.json]

The decision date is November 30, 2026. The newest filing before it is the third-quarter 10-Q,
filed November 5. Every number in this file carries a source id and a label: history, market,
guidance or judgment.

[SHARE SCREEN - Aid 2.3: app page 2] Cash and short-term investments are 2.2 billion dollars. I subtract 450 million
committed to the Resonant acquisition. I do not count Toyota's 250 million or the 620 million of
at-the-market capacity, because the filing says those are conditional. Runway at my modelled burn
is 15.7 months.

Revenue last quarter was 55 million. 53 of it was Blade helicopter revenue. eVTOL passenger
revenue was zero.

**2:25 - Interface 1** [SHARE SCREEN - Aid 2.4: src/integration.py, shared_risk_free]

Project 1 used a risk-free rate I typed in: 4.20 percent. Now `shared_risk_free` reads the 10-year
yield from Project 2's Treasury file, with a one-day lag: 4.94 percent. If the stored value and
the curve differ by more than one basis point, or the curve is more than seven days old, the run
stops with an error.

**2:55 - Interface 2** [SHARE SCREEN - Aid 2.5: app page 3, then Aid 2.6: src/valuation.py, forward_return]

Three scenarios. Bear: certification two years late. The model value is negative, so equity is
floored at zero. Base: 12 cents. Bull: 3 dollars 37. The price is 4.02.

`forward_return` converts these into one number. Each value grows at the cost of equity, 13.94
percent, for three years. I probability-weight the three future prices: 35, 45 and 20 percent.
The expected price is a dollar seven. Against 4.02 today, that is minus 35.6 percent a year.

[SHARE SCREEN - Aid 2.7: src/integration.py, the run_decision call with mu_override_pct]

That number goes into Project 2's `run_decision` as `mu_override_pct`. It replaces the trailing
36-month mean, which is plus 12.3 percent. A test confirms the optimizer received exactly the
number the valuation produced.

**4:00 - Interface 3** [SHARE SCREEN - Aid 2.8: app page 5, eligibility table]

Project 1 had an initiate rule in words. Here it is four tests. E1: is a type certificate
evidenced. E2: is the price at or below 75 percent of base value. E3: is the runway at least 12
months. E4: does the forward return meet the 6.5 percent objective.

Three fail today. So the issuer cap passed to the optimizer is zero instead of eight percent.

**4:40 - Investment component** [SHARE SCREEN - Aid 2.9: app page 4]

The optimizer is unchanged from Project 2. It searches a 5 percent grid for the lowest-volatility
portfolio that meets every mandate rule.

Four portfolios: the Project 2 process, the integrated run, Joby excluded, and the bear case. All
four are 80 percent T-bills and 20 percent global stocks. Net expected return 6.76 percent.
Volatility 2.2 percent.

So the optimizer never held Joby. That surprised me. The reason is that it minimises volatility
and Joby's is 80 percent.

[SHARE SCREEN - back to Aid 2.8: app page 5, scroll to the satellite table] The disagreement shows up here. An 8 percent Joby position
passes every mandate rule on the trailing mean. On the forward return it fails the loss limit.

**5:40 - The AI component** [SHARE SCREEN - Aid 2.10: src/ai_evidence.py, classify_disclosures, then Aid 2.11: src/ai_validation.py]

`classify_disclosures` posts to the Purdue GenAI Studio chat completions endpoint. The key comes
from an environment variable. It is never in the repository.

The prompt gives the model 14 passages and a fixed list of labels. The reply must be JSON.

Then `validate_response` runs ten guards. G5: the quote must be in the passage word for word. G7:
forward-looking words cannot be labelled completed. G8: any probability, valuation or weight in
the reply is rejected. G10: the run must cover certification, service and liquidity.

`derive_gate` turns accepted items into an evidence state. That state selects one of three
probability sets I wrote in advance, and it decides whether test E1 can pass. With no valid run,
the state is unverified and every gate is closed.

[SHARE SCREEN - Aid 2.12: data/evidence/runs/, then Aid 2.13: app page 6]

Four real replies are in the run log, all through the manual protocol. Runs one and two, from
gemma4, failed guard G2: a topic name in the classification field. Run three, from codellama,
failed G1: no JSON. Each time the evidence state stayed unverified.

Run four, from gpt-oss 120b, passed coverage. Eleven accepted, four rejected. G7 rejected
"substantially completed" labelled as a completed milestone. G7 also rejected 620 million of
share-sale capacity labelled as available liquidity. G5 rejected two quotes the model had
shortened with an ellipsis. The evidence state is now PRE_CERT. That uses the same probability
set as before, so no number moved. The run confirmed the closed gate; it did not open one.

**6:50 - Tests, run live** [SHARE SCREEN - Aid 2.14: terminal in the project folder]

[type: python tools/run_validation.py]

81 tests. They include the regression: Project 1 still gives 34 cents and Project 2 still gives
85 and 15 on their original data.

[SHARE SCREEN - Aid 2.15: outputs/validation/cross_component.md]

Twelve cross-component tests. A stale Treasury curve stops the run. A price mismatch stops the
run. Probabilities that sum to 140 percent stop the run. A fabricated AI quote is rejected. A
cash shortfall changes the action to exclude.

**7:50 - Locked changed-input test** [SHARE SCREEN - Aid 2.16: docs/locked-changed-input.md, then Aid 2.17: locked_test.py]

One input is locked: a one-year delay to base-case certification. `locked_test.py` refuses to run
until my prediction is committed and pushed. It records the commit id.

[SHARE SCREEN - Aid 2.18: outputs/validation/locked_changed_input_result.md]

Prediction commit 4adaead. The run was 31 seconds later. Base value went from 12 cents to minus
3.15. New equity from 5.1 to 7.6 billion. Forward return from minus 35.6 to minus 37.2 percent.
Weights, cap and action did not change. I had every direction right and the sizes too small.

**8:25 - Reproduce it; limits** [SHARE SCREEN - Aid 2.19: README, "Run it" section]

Clone the repository. Run `python app.py`. Run `python analysis.py` for the report.

Limits. The valuation rests on a business with no revenue yet. The probabilities are my judgment.
The ETF returns are trailing means. The risk numbers assume normal returns. The AI reads only the
passages I give it. And the system covers one company and one mandate.

Thank you.
