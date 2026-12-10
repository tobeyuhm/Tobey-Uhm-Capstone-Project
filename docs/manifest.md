# Capstone submission manifest

Tobey Uhm - FIN 43900 Fall 2026 - Capstone, Integrated Financial Analysis System.

**Status on December 10, 2026: final, frozen at tag `capstone-submission`.** The repository is
public at `https://github.com/tobeyuhm/Tobey-Uhm-Capstone-Project`. File links point to the tag.
"Requested logged out" means the address was requested without signing in on December 10, 2026
and returned the page.

Research-Evolution is not submitted for the capstone (Editions A and B are mine to keep).

| # | Item | Required | Location | Title | Duration or as-of | Timestamp index | Access checked | Frozen commit / id | Notes |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Repository | yes | https://github.com/tobeyuhm/Tobey-Uhm-Capstone-Project | Tobey-Uhm-Capstone-Project | decision as of 2026-11-30 |  | Requested logged out 2026-12-10: opens | tag `capstone-submission` | Standard-library Python; `python app.py`; no install |
| 2 | AI component, by file and function | yes | https://github.com/tobeyuhm/Tobey-Uhm-Capstone-Project/blob/capstone-submission/src/ai_evidence.py | `src/ai_evidence.py :: classify_disclosures` |  |  | Requested logged out 2026-12-10: opens | tag `capstone-submission` | Purdue GenAI Studio call. Guards: `src/ai_validation.py :: validate_response`, `derive_gate`. Run log: `data/evidence/runs/` |
| 3 | Visible executed output | yes | https://github.com/tobeyuhm/Tobey-Uhm-Capstone-Project/blob/capstone-submission/outputs/baseline/report.md | Integrated JOBY / Meridian system: visible output | 2026-11-30 |  | Requested logged out 2026-12-10: opens | tag `capstone-submission` | Also `outputs/baseline/visible_output.json`, `outputs/validation/` |
| 4 | Decision memo | yes | https://github.com/tobeyuhm/Tobey-Uhm-Capstone-Project/blob/capstone-submission/docs/decision-memo.md | Decision Memo - Joby Aviation in the Meridian Foundation Reserve | 2026-11-30 |  | Requested logged out 2026-12-10: opens | tag `capstone-submission` | Same `.md` attached in Brightspace |
| 5 | Validation and AI use | yes | https://github.com/tobeyuhm/Tobey-Uhm-Capstone-Project/blob/capstone-submission/docs/validation-and-ai-use.md | Validation and AI Use | 2026-12-10 |  | Requested logged out 2026-12-10: opens | tag `capstone-submission` | Same `.md` attached in Brightspace |
| 6 | Locked Changed-Input Record | yes | https://github.com/tobeyuhm/Tobey-Uhm-Capstone-Project/blob/capstone-submission/docs/locked-changed-input.md | Locked Changed-Input Record LCI-01 | 2026-12-10 |  | Requested logged out 2026-12-10: opens | prediction commit `4adaead`; result commit `802fc26` | Result: `outputs/validation/locked_changed_input_result.md` |
| 7 | Video 1 - how I built it with AI | yes | https://youtu.be/RCBkXb812nw | Tobey Uhm Capstone Project Video 1 | 4:59 (limit 6:00) | 0:00 statements; 0:37 what I started with; 0:52 how I worked with Claude; 1:17 three things I checked or changed; 2:19 the AI inside the system; 4:00 locked prediction; 4:39 what I would do differently (from YouTube caption times) | Opened logged out 2026-12-10: plays, Unlisted | YouTube id `RCBkXb812nw` | Face on camera |
| 8 | Transcript Video 1 | yes | https://github.com/tobeyuhm/Tobey-Uhm-Capstone-Project/blob/capstone-submission/docs/transcripts/transcript-video-1.txt | Corrected transcript - Video 1 | 2026-12-10 |  | Requested logged out 2026-12-10: opens | tag `capstone-submission` | Corrected from YouTube automatic captions |
| 9 | Video 2 - technical overview | yes | https://youtu.be/gAToXmHvVGc | Tobey Uhm Capstone Project Video 2 | 8:20 (limit 10:00) | 0:01 statements; 0:44 architecture; 1:27 corporate component and data; 2:26 interface 1; 2:52 interface 2; 3:45 interface 3; 4:10 investment component; 4:58 AI component and guards; 6:48 cross-component tests; 7:06 locked test; 7:49 reproduce and limits (from YouTube caption times) | Opened logged out 2026-12-10: plays, Unlisted | YouTube id `gAToXmHvVGc` | Face on camera |
| 10 | Transcript Video 2 | yes | https://github.com/tobeyuhm/Tobey-Uhm-Capstone-Project/blob/capstone-submission/docs/transcripts/transcript-video-2.txt | Corrected transcript - Video 2 | 2026-12-10 |  | Requested logged out 2026-12-10: opens | tag `capstone-submission` | Corrected from YouTube automatic captions |
| 11 | Video 3 - committee presentation | yes | https://youtu.be/vo5u5HoLyC8 | Tobey Uhm Capstone Project Video 3 | 5:55 (limit 8:00) | 0:00 statements over the live app; 0:37 recommendation; 0:58 corporate view; 1:37 valuation and a changed input; 2:20 portfolio and where the models disagree; 3:18 can the system be trusted; 4:31 what the system cannot establish; 4:54 triggers; 5:26 the ask (from YouTube caption times) | Opened logged out 2026-12-10: plays, Unlisted | YouTube id `vo5u5HoLyC8` | Opens with the app running live |
| 12 | Transcript Video 3 | yes | https://github.com/tobeyuhm/Tobey-Uhm-Capstone-Project/blob/capstone-submission/docs/transcripts/transcript-video-3.txt | Corrected transcript - Video 3 | 2026-12-10 |  | Requested logged out 2026-12-10: opens | tag `capstone-submission` | Corrected from YouTube automatic captions |
| 13 | Launch post draft | yes | https://github.com/tobeyuhm/Tobey-Uhm-Capstone-Project/blob/capstone-submission/docs/launch-post.md | I asked my two finance models the same question | about 800 words |  | Requested logged out 2026-12-10: opens | tag `capstone-submission` | Publishing is optional and not graded |
| 14 | Frozen-file checklist | yes | https://github.com/tobeyuhm/Tobey-Uhm-Capstone-Project/tree/capstone-submission | Files frozen at tag `capstone-submission` | 2026-12-10 |  | Requested logged out 2026-12-10: opens | tag `capstone-submission` | README.md; app.py; analysis.py; locked_test.py; src/; joby/; p2/; tests/; tools/; data/ (hashes in `data/portfolio/data_snapshot.json`); config/recommendation.json; outputs/; docs/ |

Supporting documents (not manifest rows): `docs/methodology.md`, `docs/source-register.md`,
`docs/rubric-audit.md`, `PROJECT_STATUS.md`.

No deployed copy of the app exists. The app is run locally from the README.

## Before submitting

- [ ] Every link above opens in a private browser window (logged out).
- [x] Every TO FILL cell is filled with a real value.
- [ ] Videos are Unlisted or Public, never Private. Captions are on.
- [ ] `git ls-files | Select-String "\.env$"` prints nothing.
- [ ] The memo, the report, the transcripts and the validation record give the same recommendation and numbers.
