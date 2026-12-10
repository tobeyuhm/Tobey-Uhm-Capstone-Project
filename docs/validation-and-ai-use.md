# Validation and AI Use

**AI use.** I used Claude (Anthropic; Claude Code desktop app, model Claude Fable 5.2, December
2026) to recover my Project 1 and Project 2 work, write the integration code and tests, and draft
my documents and video scripts. Inside the system, a Purdue GenAI Studio model classifies
sentences from Joby's filings (`src/ai_evidence.py`, function `classify_disclosures`); its output
is used only after my guards and my review. The analysis and the decision are mine.

**Education, not investment advice.** This is a FIN 43900 course project on a fictional client
(the Meridian Foundation Reserve). It is education, not investment advice.

Tobey Uhm - FIN 43900 Capstone - decision as of November 30, 2026.

**Status of this record on December 10, 2026.** Sections 1 to 5 are complete and were executed.
The locked experiment (section 7) was run after the prediction was committed. Four real GenAI Studio replies were recorded by the manual protocol
(sections 6.3 and 6.4). The first three failed the guards; the fourth passed and is adopted. Nothing in this document reports a result that was not run.

## 1. Sources and as-of boundary

| Item | Source | As of | Known on |
|---|---|---|---|
| Joby balance sheet, income statement, cash flow, share count | Form 10-Q for the quarter ended Sept. 30, 2026 (C1) | Sept. 30, 2026; cover-page shares Nov. 2, 2026 | Filed Nov. 5, 2026 |
| Guidance, quarter highlights | Form 8-K Exhibit 99.1 (C2) | Nov. 4, 2026 | Nov. 4, 2026 |
| JOBY and ETF month-end prices | Yahoo Finance adjusted close (M1) | Through Nov. 30, 2026 | Same day |
| Treasury par yields | U.S. Treasury daily curve (M2) | Observation Nov. 27, 2026 | One-business-day lag, as in Project 2 |
| Mandate | Project 2's mandate file (P2), here `data/assumptions/mandate.json`, date changed to Nov. 30, 2026 | | |
| Operating drivers, beta, equity risk premium, probabilities | My judgment (J1 to J6) | Nov. 30, 2026 | |

Nothing dated after November 30, 2026 is used. `tools/download_data.py` filters Treasury rows to
the cutoff. `data/portfolio/data_snapshot.json` holds the download time and a SHA-256 hash of each
data file. The data was downloaded on December 10, 2026; month-end prices for November were final
by then. Full register: `docs/source-register.md`.

**Corrections to what I remembered about Project 2.** Before building, the repositories were read
and compared with my recollection. Two details were wrong and are corrected here: Project 2's
decision date was October 30, 2026 (March 31, 2026 was a lab date), and its universe had six
assets (BIL, IEF, AGG, LQD, ACWI, JOBY), not four.

## 2. What was reused

| Component | From | Verified by |
|---|---|---|
| `joby/model.py` | Project 1, commit `f0781f7` | Reproduces base $0.3351, upside $3.82, downside -$5.60 on the Project 1 input file |
| `p2/` | Project 2, tag `project2-submission` (commit `6a120b6`) | Reproduces BIL 85% / ACWI 15% and JOBY trailing mean 22.68% on the Project 2 frozen data |

Changes to reused code are listed in the README. Everything in `src/`, `app.py`, `analysis.py`,
`locked_test.py`, `tests/` and the two new tools is new.

## 3. Tests executed

Command: `python tools/run_validation.py` (which runs `python -m unittest discover -s tests`).
Run of 2026-12-10T20:14:17Z, Python 3.13.15, Windows 11.

| Check | Result | Evidence file |
|---|---|---|
| Unit and integration tests | **81 run, 0 failed** | `outputs/validation/test_output.txt` |
| Regression: Project 1 and Project 2 results on their original data | **Pass** | `outputs/validation/validation_summary.json` |
| Cross-component tests | **12 of 12 behave as specified** | `outputs/validation/cross_component.md` |
| Robustness grid, 44 cells | Action unchanged in **100%** | `outputs/scenarios/robustness.json` |
| Clean-copy run: copy the folder, delete caches, run tests, `analysis.py`, start the app, load all 7 pages | **Pass** (81 tests OK; 7 pages HTTP 200) | Done 2026-12-10 on the build machine. Repeated from a fresh `git clone` of the GitHub repository on Dec. 10, 2026: 81 tests OK and `analysis.py` reproduces DEFER 0% / APPROVE. Not yet tried on a second computer |

What the tests cover, by file:

- `tests/test_corporate.py` (15): Project 1 regression ($0.34, upside, downside, WACC); the
  one-quarter stub; the balance sheet balances in every period; revenue lines reconcile and eVTOL
  revenue is zero; cash ties to its components; runway by hand; modelled Q4 cash use against
  guidance; scenario order and the zero floor; dilution not double counted; bad inputs refused.
- `tests/test_portfolio.py` (9): Project 2 regression (BIL 85% / ACWI 15%, JOBY mean 22.68%);
  weights and dollars sum; payout coverage; infeasible mandate reported, not relaxed; the return
  objective is the binding constraint; satellite funding; bear loss of a cap-sized position.
- `tests/test_integration.py` (20): forward return against a known answer; it is not the average
  of scenario returns; price equal to value earns the cost of equity; the optimizer received the
  forward return; the gate sets the cap; the risk-free rate comes from the curve; a corporate
  change reaches the portfolio input; unknown controls refused; the cross-component cases.
- `tests/test_ai_validation.py` (26): every guard, the fail-closed rule, the request shape in the
  RCAC guide, retry on a null reply, HTTP 401, a missing key, the manual protocol. All replies
  are labelled synthetic fixtures. No model is called.
- `tests/test_decision_engine.py` (11): the action rules; the four allowed system-use words; the
  recommendation file must match the engine or give a reason.

Two tests failed on first run and were fixed before the result above: a test attribute named
`run` hid `unittest`'s own `run` method, and two AI-guard fixtures used source ids that did not
exist. Both were faults in the tests, not in the system.

## 4. Cross-component tests (base requirement 5)

Generated by `python tools/run_validation.py` on 2026-12-10T20:14:17+00:00 (Python 3.13.15). Evidence gate held closed (UNVERIFIED) so the tests do not depend on an AI run. Source file: `outputs/validation/cross_component.md`.

| ID | Purpose | Inputs | Expected | Actual | Result | Financial interpretation |
|---|---|---|---|---|---|---|
| X1a | Contradiction: the portfolio side likes JOBY on its trailing mean; the corporate side says the price is above the bull value. | Trailing 36-month mean 12.33%; price $4.02; bull value $3.37; 8% JOBY on the policy core | The mandate checker passes the 8% position on the trailing mean; the integrated system must not fund it. | Trailing mean: 8% position PASS - every checkable rule (net 11.41%). Forward return -35.62%: same position FAIL - R1 (net 7.58%, 95% loss 10.79%). Cap passed 0%; action DEFER INVESTMENT PENDING MILESTONES at 0%. | PASS | The rule checker alone would let $8M into JOBY. The corporate input turns the same position into a mandate failure and the gate sets the cap to 0%. |
| X1b | Contradiction in history: did Project 2's process ever buy JOBY on the trailing mean, and what does the gate do there? | Walk-forward 2012-01 to 2026-11, December rebalances; gate = no FAA type certificate at any date, so cap 0% | The December 2024 purchase is blocked; if no other mix passes, the system reports a STOP instead of inventing one. | As run: JOBY held at ['2024-12'] ($5.0M). Gated: no feasible mix at 2024-12 -> STOP, benchmark held; 2025 return 14.3% as run vs 16.3% gated; holdout 6.28% vs 6.41% a year. | PASS | In December 2024 the optimizer needed JOBY's trailing mean to meet the 6.5% objective at all. Without it the honest answer was 'no feasible portfolio'. |
| X2a | Shared input failure: risk-free rate in the valuation differs from the Treasury curve the portfolio uses. | Corporate risk-free set to 4.20% (Project 1's value); curve says 4.94% | Run stops with a mismatch message. | Run stopped: Risk-free rate mismatch: corporate file has 0.042, Treasury curve gives 0.0494 (2026-11-27). Re-freeze the corporate input. | PASS | A 74 bp gap in the discount rate would move every scenario value; the two components may not use different rates silently. |
| X2b | Shared input failure: stale Treasury curve. | Curve truncated at 2026-10-30 for a 2026-11-30 decision | Run stops: stale. | Run stopped: Shared input stale: latest Treasury observation 2026-10-30 is 31 days before the decision date (limit 7). | PASS | A month-old yield is not 'known at the decision date'. |
| X2c | Shared input failure: Treasury curve missing. | curve = None | Run stops: missing. | Run stopped: Shared input missing: no Treasury curve, so the corporate discount rate cannot be set. | PASS | No discount rate, no valuation, no forward return - the system does not fall back to a default. |
| X3a | Interface: decision dates must agree across components. | Corporate valuation date 2026-09-01, mandate 2026-11-30 | Run stops: dates disagree. | Run stopped: Decision dates disagree across components: {'corporate valuation_date': '2026-09-01', 'mandate decision_as_of': '2026-11-30', 'integration decision_date': '2026-11-30'} | PASS | Prevents Project 1's September valuation being paired with November prices. |
| X3b | Interface: stale financial statements. | Balance sheet dated 2026-06-30 (153 days old) | Run stops: stale. | Run stopped: Corporate balance sheet is 153 days old on the decision date (limit 135): stale. | PASS | Cash burned since June would be missed. |
| X4 | Interface: the valuation price must be the price series the optimizer uses. | Valuation price $6.69 vs month-end $4.02 | Run stops: price mismatch. | Run stopped: Price mismatch: valuation uses $6.69, portfolio data has $4.02 for 2026-11. | PASS | A forward return computed against the wrong price would be passed to the optimizer as if it were current. |
| X5 | Invalid scenario probabilities. | bear 60% / base 60% / bull 20% | Run stops. | Run stopped: Scenario probabilities must sum to 100% (they sum to 140.00%) | PASS | An expected value built on probabilities that sum to 140% is not an expected value. |
| X6 | Unsupported AI evidence (synthetic test input, not a model reply): a fabricated quote says the type certificate was issued. | One item, quote not in the source, even with a human 'approve' recorded | Guard rejects it; the gate stays closed; cap stays 0%. | Item REJECT by ['G5 evidence']; evidence state UNVERIFIED; E1 FAIL; cap 0% | PASS | A hallucinated milestone cannot reach the eligibility test, with or without a careless approval. |
| X7 | Corporate downside reaches the action: runway below 12 months. | A further $600M committed use of cash (hypothetical) | Action changes from DEFER to EXCLUDE. | Runway 10.3 months; action EXCLUDE JOBY | PASS | The liquidity trigger from Project 1 is live in the integrated decision. |
| X8 | Infeasible mandate. | ACWI expected return 12 points lower | Reported as NO FEASIBLE MIX; no constraint relaxed. | feasible=False; verdict NO FEASIBLE MIX; best return inside the hard rules 4.81% | PASS | The system says the mandate cannot be met rather than manufacturing a compliant portfolio. |

**Reading X1.** I expected the contradiction to be "the optimizer buys JOBY on its trailing mean."
The run showed that is false today: the optimizer minimises volatility and holds 0% JOBY with
either return. The contradiction is real but sits elsewhere. X1a shows the mandate rule checker
passing an 8% position on the trailing mean and failing it on the forward return. X1b shows the
one historical rebalance (December 2024) where Project 2's process did buy JOBY and the gate
would have stopped it. I kept the result I did not expect and rewrote the test to match what the
system does.

## 5. Limitations of the validation

- The regression proves the engines are unchanged. It does not prove the engines are right.
- The replay has one changed rebalance. It is an illustration, not a performance claim.
- Scenario probabilities cannot be validated against history. They are tested by range.
- Risk numbers are parametric. No historical drawdown is claimed for the forward portfolios.
- The clean-run check has not been done on a second computer.

## 6. AI use

### 6.1 AI used to build the system

| Tool | Model / version | Date | Used for |
|---|---|---|---|
| Claude Code desktop app (Anthropic) | Claude Fable 5.2 | Dec. 10, 2026 | Reading my Project 1, Project 2 and lab repositories; reading the Q3 10-Q and 8-K; writing `src/`, `app.py`, tests and tools; drafting every document and script in `docs/` |
| Earlier projects | See each repository's own validation record | Sept.-Nov. 2026 | Project 1 and Project 2 code that is reused here |

Material uses and what happened to them:

| # | AI output | Check | Disposition |
|---|---|---|---|
| 1 | Claude's first integration design assumed the optimizer would buy JOBY on the trailing mean | Ran it: JOBY weight 0% on both returns | **Corrected.** Tests X1a and X1b replaced the assumed contradiction; the memo says so |
| 2 | Claude proposed Streamlit | Installed and imported on my machine: compiled packages are blocked by Windows Application Control | **Rejected.** Standard-library web app, as in Project 2 |
| 3 | Updated corporate inputs from the Q3 10-Q | Balance sheet identity, revenue lines sum to total, Q4 cash use against management guidance (model $227.6M vs $191.6-221.6M implied; inside the $25M tolerance, at the high end) | **Accepted**, with the high-side burn disclosed |
| 4 | The forward-return formula | Hand calculation in `tests/test_integration.py` | **Accepted** |
| 5 | First version of the gate required my approval to count reported cash | Reported cash is a balance sheet fact, not a judgment call | **Modified**: approval is required only to open the certificate and paid-service gates |
| 6 | Recommendation text | Compared with the engine output by `tests/test_decision_engine.py` | Investment action accepted as computed. System use set to APPROVE by me on Dec. 10, 2026 after run 4 and the locked test |
| 7 | Guard rejections of items E01 and E08 in AI run 4, and Claude's summary of them | I read both passages in the 10-Q | **Agreed** with both rejections; my reasons are in section 6.4 |

Corrections carried from earlier projects, still in force: Project 1's convergence design correction moved
the base value from -$1.21 to $0.34 (recorded in that project's validation file); Project 2
rejected an AI-built optimizer run that put 20% in JOBY against the 8% issuer limit.

### 6.2 The AI component inside the system (base requirement 3)

| | |
|---|---|
| File and function | `src/ai_evidence.py :: classify_disclosures` |
| Route | Purdue GenAI Studio API, `POST https://genai.rcac.purdue.edu/api/chat/completions`, bearer key from `GENAI_API_KEY` (RCAC guide, read Dec. 10, 2026). Manual protocol if the API fails |
| Task | Classify 14 verbatim passages from the Q3 2026 10-Q and the Nov. 4, 2026 release: completed milestone, projected milestone, demonstration activity, paid eVTOL service, legacy Blade revenue, available liquidity, conditional financing, guidance, committed use of cash |
| Why code cannot do it | The distinction is in the language. "More than 80% complete in the fourth stage" and "issued" both contain certification words. "Flying 44,000+ passengers" is Blade helicopters, not eVTOL service. Keyword rules misread these |
| Why it is load-bearing | The validated, approved result sets the evidence state. The evidence state selects the probability set used in the valuation and decides whether eligibility test E1 can pass. A different state changes the forward return and can change the issuer cap |
| What the model never does | Supply a number, a probability, a valuation, a weight or a recommendation. Fields with those names are rejected (guard G8) |
| Prompt | `SYSTEM_PROMPT` and `build_prompt` in `src/ai_evidence.py`, version `2026-12-10.v1`. Print it with `python tools/ai_evidence_run.py --show-prompt` |
| Record kept | Prompt, raw reply, model id, every guard result: `data/evidence/runs/` |

Guards (`src/ai_validation.py`):

| Guard | Checks | On failure |
|---|---|---|
| G1 schema | Valid JSON; every required field; right types | Reject |
| G2 allowed values | Classification, topic, uncertainty from fixed lists | Reject |
| G3 source | `source_id` exists in the packet | Reject |
| G4 date | Source date matches the packet and is not after the cutoff | Reject |
| G5 verbatim quote | The quote appears word for word in the cited passage | Reject |
| G6 numbers | Every number in the claim appears in the passage | Reject |
| G7 meaning | A "completed" label on forward-looking words; Blade revenue labelled as eVTOL service; "certificate issued" without those words in the quote; conditional money labelled as cash | Reject or send to human review |
| G8 scope and injection | Probabilities, valuations, weights or instructions in the reply | Reject |
| G9 contradiction | The same passage labelled both completed and projected | Human review |
| G10 coverage | The run must cover certification, commercial service and liquidity | Run not usable |

If the reply is missing, malformed or fails G10, the evidence state is UNVERIFIED and every gate
stays closed. A gate opens only on an accepted item that I have approved in the app.

Guard behaviour was tested with labelled synthetic replies before any real run (cross-component
test X6 and `tests/test_ai_validation.py`). Example: a synthetic item that quotes the real
"five stages" passage and labels it "type certificate issued" is rejected by G7 because the quote
does not say the certificate was issued. Synthetic replies are never written to the run log.

### 6.3 The real runs (manual protocol, Purdue GenAI Studio chat, December 10, 2026)

I pasted the exact prompt from page 6 of the app into the GenAI Studio chat window and pasted each
full reply back. The API route was not used (no key was set). Every record, with prompt, raw
reply and guard results, is in `data/evidence/runs/`.

| Run id | Model (as shown in GenAI Studio) | Prompt | Accepted / review / rejected | Usable? | Why |
|---|---|---|---|---|---|
| `2026-12-10T20-03-11Z_manual` | `gemma4:26b-a4b` | v1 | 13 / 0 / 2 | **No** | G2: on both certification passages (E01, E12) the model wrote the topic name `faa_certification_progress` in the classification field. G10: no usable certification item |
| `2026-12-10T20-07-06Z_manual` | `gemma4:26b-a4b` | v2 | 13 / 1 / 4 | **No** | G2: same mistake on E01 (twice) and E12. G7: one E01 item labelled COMPLETED_MILESTONE on a quote that says "substantially completed". G7 flag on E09 for my review. G10: no usable certification item |
| `2026-12-10T20-08-56Z_manual` | `codellama:latest` | v2 | 0 / 0 / 0 | **No** | G1: the reply was a numbered list in prose, not JSON |
| `2026-12-10T20-11-52Z_manual` | `gpt-oss:120b` | v2 | 11 / 0 / 4 | **Yes - adopted** | All three coverage areas have an accepted item. Four items rejected (below) |

Run 4, the four rejected items:

| Item | Passage | Model said | Guard | Why the guard is right |
|---|---|---|---|---|
| 0 | E01, five certification stages | COMPLETED_MILESTONE | G7 completed-vs-projected | The quote says "completed or substantially completed". Partial progress is not a completed milestone |
| 7 | E08, $620.0M under the equity distribution agreement | AVAILABLE_LIQUIDITY, "a source of immediate liquid capital" | G7 (two checks) | It is capacity to sell new shares ("remains available for sale"), not cash held. Counting it would add $620M to liquidity and understate dilution |
| 9 | E10, funding outlook | Quote with "..." in the middle | G5 verbatim | The model joined two parts of the sentence and dropped the words between them. The dropped words include "cash we expect to generate from future operations" |
| 10 | E11, Resonant closing conditions | Quote with "..." | G5 verbatim | Same: an edited quote is not the filing's text |

Run 4, what was accepted and used: E07 (Toyota $250.0M, CONDITIONAL_FINANCING) is kept out of
liquidity; E09 (cash $523.0M and investments $1,676.3M) confirms the reported balance; E02, E04,
E05, E12 and the rest are recorded and open no gate. No item says the type certificate was
issued or that paid eVTOL service has begun.

Evidence state: UNVERIFIED after runs 1 to 3; **PRE_CERT after run 4**. PRE_CERT means a valid run
exists and it shows no certificate and no paid service. The certificate and paid-service gates
stay closed, the valuation uses the pre-certification probability set (35 / 45 / 20), and
eligibility test E1 fails on evidence rather than on the absence of a run. The investment action
is unchanged (DEFER, 0%).

### 6.4 The challenged and corrected case

| Field | Value |
|---|---|
| Item and passage | Run 1, items 0 and 11: passages E01 (10-Q, five certification stages) and E12 (release, "for credit" testing) |
| What the model said | `"classification": "faa_certification_progress"` for both. That value belongs to the `gate_topic` list |
| Which guard fired | G2 allowed values rejected both items. With both certification items gone, G10 coverage marked the whole run unusable |
| What was done | Prompt changed to version 2: one sentence added saying `classification` and `gate_topic` are different lists and a topic name is never a classification. The sentence does not say which label to choose. Run 1 stays in the log |
| Result of the correction | It did not fix the model. Run 2 repeated the G2 mistake. It also labelled E01 a completed milestone; the passage says three stages are "completed or substantially completed" and the fourth is "more than 80% complete". G7 rejected that. That is the exact misreading the component exists to stop: progress is not completion |
| Second model | `codellama:latest` ignored the output format (G1). Its prose also misread E14: it described management's expected cash *use* of $385-415 million as liquid assets the company expects to *have*. Nothing from that reply entered the system |
| Third model | `gpt-oss:120b` (the model in the RCAC guide's example) returned valid JSON with allowed labels. Run 4 is the adopted run. It still made the two errors that matter most for this decision, and the guards caught both: progress labelled as completed (E01), and share-sale capacity labelled as available cash (E08, $620.0M) |
| Effect on the decision | None on the investment action. The evidence state moved from UNVERIFIED to PRE_CERT. Criterion U5 is met by run 4 |
| What I conclude | No model was right on every passage. The smaller models could not follow the output format. The best model followed the format and still read "substantially completed" as completed and an at-the-market facility as cash. I did not loosen a guard to make a run pass; the fix that worked was a different model, and its errors were stopped by the same guards |

**My review of the two rejections that matter (run 4), in my own words:**

E01 — Agree with rejection. The filing states that three certification stages were completed or substantially completed. I agree with the rejection because substantial completion does not establish that all three stages have been formally completed.

E08 — Agree with rejection. The filing identifies $620 million in remaining equity issuance capacity. I agree with the rejection because Joby would need to sell additional shares to access these funds, potentially diluting existing shareholders. This amount should be excluded from available liquidity.

*Transcription note: Tobey wrote the two paragraphs above and pasted them into the Claude session on 2026-12-10; Claude copied them word for word.*

## 7. Locked Changed-Input Record (base requirement 4)

Full record: [`docs/locked-changed-input.md`](locked-changed-input.md). Executed output:
`outputs/validation/locked_changed_input_result.md`.

| Field | Value |
|---|---|
| Input, old and new value, units | `base_delay_years`: 0 -> 1, whole years (base-case FAA certification and first paid eVTOL service one year later) |
| Human-authored AI-off prediction | Written by me in Google Docs at 2:42 pm on Dec. 10, 2026, AI tools closed; pasted into the Claude session, which copied it word for word into Part A and gave no feedback |
| Immutable commit of the prediction | `4adaeade611c205835b259511e49b200f0879746`, on GitHub at 2026-12-10T19:44:13Z. It is the repository's first commit, so the prediction and the system were committed together, before the run |
| Run | `python locked_test.py`, 2026-12-10T19:44:44Z, after the script verified the commit was on the remote. AI closed during the run |
| Expected direction | Value, 2030 revenue, weighted value and forward return down; equity need up; break-even later; runway, gate, cap, weights, satellite verdict and action unchanged |
| Actual direction | The same on all 13 outputs (runway moved by +0.04 months) |
| Sizes | Much larger than predicted. Base value $0.1151 to -$3.1469 (predicted $0.0921). New equity +$2,477M (predicted +$700M). 2030 revenue -51% (predicted -35%). First positive free cash flow 2038 (predicted 2036). Forward return -37.20% (predicted -35.82%) |
| Decision effect | None, as predicted: DEFER at 0%; issuer cap 0%; four portfolios unchanged |
| Failure diagnosis | In Part B, in my words. In short: I treated a one-year delay as a proportional one-year setback and missed how an extra year of development spending and later revenue compound, and how little cushion the $0.12 base value had. No change to the model structure or to DEFER at 0%; certification-delay sensitivity becomes a standing item in committee reviews |

Claude chose the input and wrote the baseline column before the run, did not run the changed
input before the prediction commit was on GitHub, and ran it once afterwards at my request.

## 8. How the pieces of evidence fit the system-use decision

| Criterion | Status on Dec. 10, 2026 |
|---|---|
| U1 Reused engines reproduce Projects 1 and 2 | Met |
| U2 All tests pass | Met |
| U3 Cross-component tests behave as specified | Met |
| U4 Action unchanged across the probability and horizon grid | Met (100% of 44 cells) |
| U5 A real AI run is recorded and passes the guards | Met: run `2026-12-10T20-11-52Z_manual`, `gpt-oss:120b` (three earlier runs failed; section 6.3) |
| U6 My review of flagged AI items is complete | Met by the engine's test: run 4 left no item awaiting review (four were rejected outright by guards). My written check of E01 and E08 is in section 6.4 |
| U7 Locked Changed-Input Record complete | Met (prediction commit before the run; result and my diagnosis recorded) |

With all seven criteria met, the engine proposes APPROVE for the bounded use (screening and capping a single-company position). The recommendation of record is mine to set; see `config/recommendation.json`. The rule is in
`src/decision_engine.py :: system_use` and is shown on page 1 of the app.
