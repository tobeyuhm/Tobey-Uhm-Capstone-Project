# Integrated Financial Analysis System: Joby Aviation and the Meridian Foundation Reserve

**AI use.** I used Claude (Anthropic; Claude Code desktop app, model Claude Fable 5.2, December
2026) to recover my Project 1 and Project 2 work, write the integration code and tests, and draft
my documents and video scripts. Inside the system, a Purdue GenAI Studio model classifies
sentences from Joby's filings (`src/ai_evidence.py`, function `classify_disclosures`); its output
is used only after my guards and my review. The analysis and the decision are mine.

**Education, not investment advice.** This is a FIN 43900 course project on a fictional client
(the Meridian Foundation Reserve). It is education, not investment advice.

Tobey Uhm - FIN 43900, Fall 2026 - Capstone. Decision date and information cutoff: **November 30, 2026**.

## The question

Should the Meridian Foundation Reserve (a fictional $100 million reserve that pays out $3 million
a year) hold Joby Aviation (JOBY) stock, and should its investment committee rely on this system
to make that kind of decision?

## The answer today

| Part | Recommendation | Status |
|---|---|---|
| 1. Investment action | **DEFER investment pending milestones - 0% JOBY** | Computed; robust across every tested probability and horizon |
| 2. System use | **REVISE** (target: APPROVE for screening and capping a JOBY position) | Three evidence items are still open: the real AI run, my review of it, and the Locked Changed-Input Record. See `PROJECT_STATUS.md` |

Why: at $4.02 the price is above my bull-case value ($3.37). My base case is worth $0.12 a share.
The forward expected return from the corporate model is -35.6% a year. Project 2 on its own would
have used JOBY's trailing 36-month mean of +12.3% a year.

## Run it (Windows PowerShell)

You need Python 3.10 or newer. Nothing to install: the system uses only the standard library.

```powershell
git clone https://github.com/tobeyuhm/Tobey-Uhm-Capstone-Project.git
```
```powershell
cd Tobey-Uhm-Capstone-Project
```
```powershell
python app.py
```

Open <http://127.0.0.1:8000>. Stop with Ctrl+C. If port 8000 is busy: `python app.py --port 8050`.
On macOS or Linux use `python3` in place of `python`.

The app works with no API key and no internet. All data is frozen in `data/`.

### The seven pages

1. **Executive decision** - the two-part recommendation, four portfolios, triggers, limits.
2. **Corporate fundamentals** - revenue mix, liquidity, runway, dilution, forecast.
3. **Scenario valuation** - bear, base, bull values; the forward return; sensitivity; reverse DCF.
4. **Portfolio allocation** - the four portfolios, mandate rule check, binding constraints.
5. **Integration and stress tests** - what crosses between components, the eligibility gate, the
   satellite test, the walk-forward replay, cross-component tests, the locked experiment.
6. **AI evidence and validation** - run the Purdue GenAI Studio call or the manual protocol; see
   every guard result; record your approve / modify / reject decision.
7. **Methodology and limitations** - assumptions, limits, data provenance, validation status.

Use the controls on the left to change an input and press **Run**. **Reset to baseline** restores
the decision-date inputs. An invalid input shows a red message and the baseline value is used.

## Reproduce the numbers

```powershell
python analysis.py
```
```powershell
python -m unittest discover -s tests
```
```powershell
python tools/run_validation.py
```

`analysis.py` writes `outputs/baseline/report.md` (the visible executed output) and
`outputs/scenarios/`. `run_validation.py` runs the 81 tests, the regression against Projects 1 and
2, and the 12 cross-component tests, and writes `outputs/validation/`.

## The AI component (Purdue GenAI Studio)

1. Copy `.env.example` to `.env`.
2. Open <https://genai.rcac.purdue.edu>, sign in, and create an API key under Settings > Account.
3. Paste the key after `GENAI_API_KEY=` in `.env`. The file is in `.gitignore`. Never commit it.
4. See which model ids your key can use, then run the call:

```powershell
python tools/ai_evidence_run.py --list-models
```
```powershell
python tools/ai_evidence_run.py --api
```

Or press the button on page 6 of the app. The endpoint, authentication and request format follow
the RCAC guide (<https://docs.rcac.purdue.edu/services/genai/api/>): `POST
https://genai.rcac.purdue.edu/api/chat/completions` with a bearer key.

### If the API fails: manual protocol

```powershell
python tools/ai_evidence_run.py --show-prompt
```

Paste that exact prompt into the GenAI Studio chat window. Save the full reply to a text file, then:

```powershell
python tools/ai_evidence_run.py --manual reply.txt --model-label "model name shown in GenAI Studio"
```

Page 6 of the app has the same two steps as a form. The same guards run. The record is marked
`manual`. Nothing is ever simulated: with no recorded reply the evidence state is `UNVERIFIED`,
every gate stays closed, and the app says so.

## The locked experiment

`docs/locked-changed-input.md` holds one Locked Changed-Input Record (LCI-01). The prediction must
be written by me with AI closed, then committed and pushed, before `python locked_test.py` will
run. `python locked_test.py --check` shows the lock status without running anything.

## What was reused, repaired and added

| Part | Origin | What changed |
|---|---|---|
| `joby/model.py` | Project 1 (`tobeyuhm/Tobey-Uhm-Project-1`, commit `f0781f7`) | Reads a new Sept. 30, 2026 input file; the first forecast period can be one quarter (was a half year). The Project 1 inputs still reproduce $0.34 |
| `p2/` (data, estimates, mandate, optimizer, pipeline) | Project 2 (`tobeyuhm/Tobey-Uhm-Project-2`, tag `project2-submission`) | Only file paths in `p2/data.py`. Optimizer, mandate rules and walk-forward are unchanged |
| `tools/download_data.py` | Project 2 | New cutoff (Nov. 30, 2026) and output folder |
| `data/corporate/joby_inputs_2026-09-01.json`, `data/portfolio/p2_frozen_2026-10/`, `data/assumptions/mandate_p2_2026-10-30.json` | Projects 1 and 2 | Unchanged; kept for the regression tests |
| `src/`, `app.py`, `analysis.py`, `locked_test.py`, `tests/`, `tools/run_validation.py`, `tools/ai_evidence_run.py` | New for the capstone | The bridge, the gate, the AI component and guards, the decision engine, the app |
| `data/corporate/joby_inputs_2026-11-30.json`, `data/evidence/source_packet.json`, `data/assumptions/integration.json` | New | Q3 2026 10-Q facts, filing passages, integration assumptions |

Repairs to earlier work: (1) Project 1 typed its risk-free rate by hand (4.20%); the system now
takes it from Project 2's Treasury curve (4.94%). (2) Project 2 estimated JOBY's expected return
from 36 months of prices; the system replaces it with the forward return from the corporate
model. (3) Project 1's initiate rule and Project 2's JOBY trigger were sentences; they are now
four coded tests that set the issuer cap.

## Repository map

```
app.py                     the web app (python app.py)
analysis.py                baseline run -> outputs/
locked_test.py             Locked Changed-Input experiment (guarded)
src/                       new integration code
  integration.py           run_system(): the three interfaces and the whole pipeline
  valuation.py             scenario table, forward return, reverse DCF, sensitivity
  corporate_model.py       revenue mix, liquidity, dilution
  portfolio_model.py       four-portfolio comparison, satellite test, gate replay
  ai_evidence.py           classify_disclosures(): the Purdue GenAI Studio call
  ai_validation.py         guards G1-G10 and derive_gate()
  decision_engine.py       investment action, robustness grid, system-use criteria
joby/                      Project 1 valuation engine (reused)
p2/                        Project 2 portfolio engine (reused)
data/                      frozen inputs, assumptions, evidence packet and AI run log
config/recommendation.json the recommendation of record
tests/                     81 unit and integration tests
tools/                     data download, validation runner, AI run tool
outputs/                   baseline report, scenarios, validation results
docs/                      memo, validation record, methodology, sources, scripts, manifest
```

## Documents

- [Decision memo](docs/decision-memo.md)
- [Validation and AI use](docs/validation-and-ai-use.md), with the [Locked Changed-Input Record](docs/locked-changed-input.md)
- [Methodology](docs/methodology.md) and [source register](docs/source-register.md)
- [Launch post draft](docs/launch-post.md)
- [Manifest](docs/manifest.md)
- Video scripts: [1](docs/video-1-script.md), [2](docs/video-2-script.md), [3](docs/video-3-script.md); [recording guide](docs/recording-guide.md)
- [Rubric audit](docs/rubric-audit.md) and [project status](PROJECT_STATUS.md)

## Limits

One company, one mandate. Scenario probabilities are my judgment. ETF expected returns are
36-month trailing means. Risk measures are normal-distribution estimates. The AI component reads
only the passages it is given. See page 7 of the app and `docs/methodology.md`.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `python` is not recognised | Install Python 3 from python.org, or use `py app.py` |
| "Address already in use" | `python app.py --port 8050` |
| "AI unavailable: GENAI_API_KEY is not set" | Create `.env` as above, or use the manual protocol. The rest of the app is unaffected |
| "AI unavailable: HTTP 401" | The key is wrong or expired; create a new one |
| A model error on `--api` | Run `--list-models` and set `GENAI_MODEL` in `.env` to an id from that list |
| "LOCK NOT VERIFIED" | Expected until the prediction is written, committed and pushed |
