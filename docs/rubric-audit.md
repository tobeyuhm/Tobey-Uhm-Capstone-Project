# Rubric audit

Audit of the package as it stood on December 10, 2026, against the capstone brief and the student
checklist (source K1). Written by Claude as a strict reviewer. No grading weights are assumed and
no grade is predicted.

Status words:

- **COMPLETE AND VERIFIED** - done, and checked by running it or reading it against the source.
- **COMPLETE BUT UNVERIFIED** - done, but a check is still owed (usually by Tobey or on GitHub).
- **REQUIRES MY ACTION** - only Tobey can do it.
- **INCOMPLETE** - not done.

## Audit table

| # | Requirement | Evidence | File location | Status | Remaining weakness | Recommended correction |
|---|---|---|---|---|---|---|
| 1 | Financial problem definition | One question, one client, one decision date; two prior views of JOBY that disagree | `README.md`; `docs/decision-memo.md` s.1-3 | COMPLETE AND VERIFIED | The client is fictional and the reserve size is an assumption from Project 2 | None; stated in both statements |
| 2 | Decision usefulness | Two-part recommendation, committee ask, triggers with numbers ($0.09, $0.89, 12 months, Dec. 31, 2027), position size rule (3%) | Memo s.1, 2, 6; app page 1 | COMPLETE BUT UNVERIFIED | The recommendation of record is a draft Tobey has not confirmed | Tobey confirms or edits `config/recommendation.json` |
| 3 | Corporate finance accuracy | Q3 10-Q values cross-checked to XBRL; balance sheet balances each period; revenue reconciles; Q4 cash use vs guidance; Project 1 regression $0.3351 | `data/corporate/joby_inputs_2026-11-30.json`; `tests/test_corporate.py`; app page 2-3 | COMPLETE AND VERIFIED | Modelled Q4 cash use ($227.6M) is above the guidance-implied range ($191.6-221.6M), inside tolerance. Operating drivers are judgment | Disclosed in validation s.6.1; Tobey should spot-check five values against the 10-Q |
| 4 | Investment analysis accuracy | Project 2 engine unchanged; regression BIL 85 / ACWI 15; four portfolios; only supported metrics reported | `p2/`; `tests/test_portfolio.py`; app page 4 | COMPLETE AND VERIFIED | All four portfolios are identical, which can look like "integration changed nothing" | Addressed head-on in memo s.3, satellite test and replay. Say it early in Videos 2 and 3 |
| 5 | Meaningful integration | Three inputs cross: risk-free rate, forward return, issuer cap. A test confirms the optimizer received the valuation's number | `src/integration.py::run_system`; `tests/test_integration.py`; app page 5 | COMPLETE AND VERIFIED | The integration changes the satellite verdict and the replay, not today's optimizer weights | Same as row 4 |
| 6 | Reuse of previous work | Reuse table with commit ids; regression tests on original data; changes to reused files listed | `README.md`; validation s.2 | COMPLETE AND VERIFIED | None found | None |
| 7 | Technical functionality | App starts with `python app.py`; 7 pages; inputs validated; reset; works with no key; clean-copy run passed | `app.py` | COMPLETE BUT UNVERIFIED | Not yet run from a fresh GitHub clone or on a second computer. Standard library, not Streamlit | Tobey: clone to a new folder and run after pushing. The Streamlit block is explained in `requirements.txt` and validation s.6.1 |
| 8 | AI contribution | Four real GenAI Studio replies recorded (manual protocol); run 4 `gpt-oss:120b` adopted; evidence state moved UNVERIFIED to PRE_CERT; Toyota $250M held out of liquidity | `src/ai_evidence.py::classify_disclosures`; `data/evidence/runs/`; app page 6 | COMPLETE AND VERIFIED | PRE_CERT uses the same probability set as UNVERIFIED, so the run changed the evidence state but no number. The API route itself was not exercised live | Say this plainly in Video 2. The what-if control on page 1 shows what a CERTIFIED state would change |
| 9 | AI validation | Three runs rejected by guards (G2, G1, G10); run 4 had 4 of 15 items rejected, including progress-as-completed (E01) and share capacity as cash (E08); prompt v1 to v2 documented | `docs/validation-and-ai-use.md` s.6.3-6.4 | COMPLETE BUT UNVERIFIED | Tobey's own sentence on what he checked for E01 and E08 is still a `TOBEY:` line. 4 of 15 rejected is 27%, under but near the one-third REVISE trigger | Tobey writes that sentence |
| 10 | Locked Changed-Input Record | Prediction commit `4adaead` on GitHub 19:44:13Z; run 19:44:44Z; before/after table; directions and decision effect recorded | `docs/locked-changed-input.md`; `outputs/validation/locked_changed_input_result.md` | COMPLETE AND VERIFIED | (1) Tobey's failure diagnosis is written in Part B. (2) The prediction is in the repository's first commit, 31 seconds before the run, so there is no earlier template commit to compare. (3) It was typed in Google Docs and pasted into an AI session for transcription | The record states (2) and (3) openly; keep the Google Doc and its version history as corroboration |
| 11 | Cross-component testing | 12 tests executed, 12 as specified, with inputs, expected, actual and interpretation | `outputs/validation/cross_component.md`; validation s.4 | COMPLETE AND VERIFIED | The headline contradiction (X1) is in the rule checker and the replay, not the optimizer | Stated in validation s.4 |
| 12 | Documentation quality | README, memo, validation record, methodology, source register, upload guide, recording guide | `docs/` | COMPLETE BUT UNVERIFIED | Drafted by AI in Tobey's voice. Sentences about what "I expected" or "I checked" are true of the build session, but Tobey must own them | Tobey reads every document and changes anything that is not true for him |
| 13 | Reproducibility | Frozen data with hashes; `analysis.py`; `run_validation.py`; no dependencies; Python version recorded | `data/portfolio/data_snapshot.json`; `outputs/` | COMPLETE AND VERIFIED | Yahoo adjusted prices are restated over time; a fresh download will not match the frozen file exactly | The frozen files are the record; noted in the source register |
| 14 | Presentation quality | Three scripts with timestamp tables inside the limits; recording guide; transcript checklist | `docs/video-*-script.md`; `docs/recording-guide.md` | REQUIRES MY ACTION | Videos not recorded; scripts contain PENDING lines | Tobey completes the PENDING lines, records, uploads, corrects transcripts |
| 15 | Investment recommendation | DEFER at 0%; computed; unchanged in 44 of 44 robustness cells; conditions and triggers | Memo; `outputs/baseline/report.md`; `outputs/scenarios/robustness.json` | COMPLETE AND VERIFIED | Rests on judgment probabilities and a base value of $0.12 that is very sensitive to fleet size | Sensitivity and reverse DCF are shown; say this in Video 3 |
| 16 | System-use recommendation | Seven criteria in code, all met; APPROVE for the bounded use confirmed by Tobey on Dec. 10, 2026; reversal triggers stated | `src/decision_engine.py::system_use`; `config/recommendation.json`; memo s.1 | COMPLETE AND VERIFIED | Approval rests on one passing AI run out of four | Stated in the memo; the reversal trigger covers a worse run on the next filing |
| 17 | Source credibility | Primary filings with accession numbers and links; Treasury; price source; hashes; judgments labelled J1-J6 | `docs/source-register.md` | COMPLETE BUT UNVERIFIED | Links were formed from accession numbers and read in a browser on Dec. 10; the 8-K exhibit link is to the filing index | Tobey clicks each link once before submitting |
| 18 | Submission completeness | Manifest drafted with every row; upload steps written | `docs/manifest.md`; `docs/github-upload.md` | REQUIRES MY ACTION | Not on GitHub; no videos, transcripts, tag or Brightspace submission | Follow `docs/github-upload.md` steps 2-7 |

## The five most likely reasons for a deduction, and what was done about each

1. **"The integration did not change the portfolio."** All four portfolios are BIL 80 / ACWI 20.
   A reader could conclude the bridge does nothing. *Done:* the memo, the app and the scripts say
   this first, explain why (minimum-volatility objective), and show the two places where the
   corporate input does change the result (satellite verdict; December 2024 replay). *Still to
   do:* say it in the first two minutes of Video 3, before anyone asks.

2. **The AI component has no real run on record.** A component that has never produced output is
   not load-bearing evidence. *Done:* the call, the guards, the fail-closed rule, the manual
   protocol and the review form are built and tested; the documents say plainly that the run is
   pending. *Still to do (Tobey):* run it, review it, document one real challenged case.

3. **The Locked Changed-Input Record is empty.** *Done:* input chosen, baseline column written,
   runner refuses to run before the prediction is committed and pushed, app control locked.
   *Still to do (Tobey):* prediction, commit, run, reconciliation. A wrong prediction with an
   honest diagnosis is acceptable evidence; a missing one is not.

4. **AI-written documents in the student's name.** The brief requires that the analysis and the
   decision are the student's. *Done:* the AI-use statement says what Claude did; the validation
   record lists AI outputs and their dispositions; the recommendation file is marked DRAFT.
   *Still to do (Tobey):* read everything, change what is not yours, add your own checks (row 7
   of the table in validation s.6.1), confirm the recommendation.

5. **Fragile valuation presented with false precision.** Base value $0.12 moves to -$2.27 or
   $2.13 with a 30% change in fleet. *Done:* sensitivity table, reverse DCF, 44-cell robustness
   grid, and a decision rule that does not depend on the exact value (price is above the bull
   case). *Still to do:* in the videos, say "about 12 cents" and lead with the price-above-bull
   comparison, not the decimal.

Other risks checked: no API key or `.env` in the folder; no emoji; units on every table; annual
versus cumulative returns labelled; nothing dated after November 30, 2026 used as an input (data
was downloaded December 10 and filtered to the cutoff).

## Checks performed for this audit

| Check | Result |
|---|---|
| `python -m unittest discover -s tests` | 81 tests, OK |
| `python tools/run_validation.py` | regression pass; 12 of 12 cross-component |
| Clean copy: tests, `analysis.py`, app on a spare port, 7 pages | all pass, HTTP 200 |
| Browser check of the app | pages render; invalid inputs show a message; POST forms refuse empty input |
| `python locked_test.py --check` | refuses to run (as intended) |
| `python tools/ai_evidence_run.py --api` with no key | "AI unavailable", nothing recorded (as intended) |
| Internal links in the Markdown files | checked by script; see `PROJECT_STATUS.md` |
| Numbers in memo vs `outputs/baseline/report.md` | checked by script and by reading |
