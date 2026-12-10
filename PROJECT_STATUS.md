# Project status

Last updated: December 10, 2026 (end of the build session with Claude).

## Where things stand

| Phase | What | Status |
|---|---|---|
| 1 | Recover Project 1, Project 2, labs; read the capstone brief and checklist | Done |
| 2 | Architecture, decision date (Nov. 30, 2026), data, assumptions | Done |
| 3 | Corporate model updated to the Q3 2026 10-Q; portfolio engine on November data | Done; regressions pass |
| 4 | Purdue GenAI Studio component and ten guards | Four real runs by the manual protocol on Dec. 10, 2026; run 4 (`gpt-oss:120b`) passed and is adopted; evidence state PRE_CERT |
| 5 | Web app, 7 pages | Done; checked in a browser |
| 6 | Tests, cross-component tests, locked experiment prepared | 81 tests pass; 12 of 12 cross-component |
| 7 | Memo, validation record, methodology, sources, launch post, scripts, manifest | Drafted from executed output; PENDING lines marked |
| 8 | Locked experiment | Run once on Dec. 10, 2026 after prediction commit `4adaead` was on GitHub. Result and Tobey's diagnosis recorded |
| 9 | Final reconciliation, audit, package | Audit done on the current state (`docs/rubric-audit.md`); final reconciliation after phase 8 |

## Verified results (baseline, November 30, 2026)

- Action: DEFER INVESTMENT PENDING MILESTONES, JOBY 0%. System use (engine and record): APPROVE for the bounded use, confirmed by Tobey on Dec. 10, 2026.
- JOBY: price $4.02; values bear $0.00 / base $0.12 / bull $3.37; forward return -35.6% a year;
  trailing mean +12.3%; runway 15.7 months; issuer cap passed 0%.
- Portfolios: all four BIL 80% / ACWI 20%; net return 6.76%; volatility 2.21%.
- Tests: 81 run, 0 failed. Cross-component: 12 of 12. Robustness: 44 of 44 cells unchanged.

## What only Tobey can do (in order)

1. **Read the package.** README, memo, validation record. Change anything that is not true for you.
2. **Push to GitHub** (`docs/github-upload.md`, steps 1-3).
3. **Locked prediction.** AI closed. Fill Part A of `docs/locked-changed-input.md`. Commit. Push.
   Run `python locked_test.py`. Fill Part B.
4. **Real AI run.** Put your GenAI Studio key in `.env`. Run `python tools/ai_evidence_run.py --api`
   (or the manual protocol). Review every flagged item on page 6 of the app. Fill sections 6.3
   and 6.4 of the validation record.
5. **Confirm the recommendation.** Re-run `python tools/run_validation.py` and `python analysis.py`.
   Set the final system-use word in `config/recommendation.json`. Make the memo, launch post and
   scripts match.
6. **Record three videos**, upload to YouTube (Unlisted or Public), correct the transcripts.
7. **Fill the manifest**, tag `capstone-submission`, check every link logged out, submit in Brightspace.

## Open items and known weaknesses

- The API route was never exercised live (no key set); all four runs used the manual protocol, which the brief allows.
- Clean run done on a copy on the build machine, not yet from a GitHub clone on another computer.
- Modelled Q4 2026 cash use is at the high end of management's guidance (disclosed).
- Standard-library web app, not Streamlit: compiled packages are blocked on the build machine.

## What was not done, and why

- **The locked experiment was not run before the prediction was committed.** It was run once,
  at 2026-12-10T19:44:44Z, after commit `4adaead` (containing the prediction) was on GitHub.
- **No API call was made.** Tobey ran the manual protocol in the GenAI Studio chat window himself.
  No reply was simulated; all four are in `data/evidence/runs/`.
- Tobey's existing Project 1 and Project 2 repositories were only read. This project was pushed to a new repository, `tobeyuhm/Tobey-Uhm-Capstone-Project`, at Tobey's request.

## Commands

| Purpose | Command |
|---|---|
| Run the app | `python app.py` |
| Baseline outputs | `python analysis.py` |
| Tests | `python -m unittest discover -s tests` |
| Full validation | `python tools/run_validation.py` |
| Lock status | `python locked_test.py --check` |
| AI run | `python tools/ai_evidence_run.py --api` |
| Manual AI protocol | `python tools/ai_evidence_run.py --show-prompt`, then `--manual reply.txt --model-label "..."` |
