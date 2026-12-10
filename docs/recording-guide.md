# Recording guide and transcript checklist

## Before you record anything

- The AI run, your review and the locked test are done (December 10, 2026) and the scripts were
  filled from those records. Read each script against the app and put it in your own words.
- The scripts can be read in the browser while the app runs: page 7, "Documents".
- `config/recommendation.json`, the memo and the scripts state the same two-part recommendation.
- Read each script aloud once with a timer. Cut until you are under the target.

| Video | Limit | Target | Must include |
|---|---|---|---|
| 1 How I built it with AI | 6:00 | 5:20 | Two statements first; what AI did; what you checked, changed or rejected; the in-system AI case; the locked prediction |
| 2 Technical overview | 10:00 | 9:00 | Two statements first; architecture; the three interfaces; the AI call and guards by file and function; tests run live; locked test; limits |
| 3 Committee presentation | 8:00 | 7:00 | **App running live in the first frame**; two statements; two-part recommendation; one changed input live; what the system cannot establish; triggers; the ask |

## Setup

1. Close anything with private information. Close `.env` in every editor. Never show the key.
2. Terminal font at 16 points or larger. Browser zoom 110 to 125 percent.
3. Start the app: `python app.py`. Open <http://127.0.0.1:8000>.
4. Open these tabs in order: the app; the GitHub repository; `docs/methodology.md` (the diagram);
   `docs/validation-and-ai-use.md`; `docs/locked-changed-input.md` and its commit page on GitHub.
5. Record with your face visible the whole time: Zoom (share screen, record to this computer,
   video on), or OBS with a webcam overlay.
6. For Video 2, run `python tools/run_validation.py` on camera. It takes under a minute.
7. For Video 3, type the changed input on camera and press Run. Then press Reset to baseline.

## While recording

- Say the two statements first, in full, in every video.
- Read numbers from the screen, not from memory. If the screen and the script differ, the screen
  is right; stop and fix the script.
- Do not say an experiment was run, or an AI call was made, unless the record is on screen.
- Stop at the limit. A video over the limit can lose credit for everything after it.

## Upload

- YouTube: visibility Unlisted or Public. Never Private.
- Title: `Tobey Uhm Capstone Video 1` (2, 3).
- Check that captions are available. Open the link in a private window to confirm it plays.

## Transcript checklist

For each video, download the YouTube captions, correct them, and save as
`docs/transcripts/transcript-video-N.txt`.

- [ ] Names and tickers: Joby Aviation, JOBY, Blade, Meridian, ACWI, AGG, BIL, IEF, LQD, eVTOL, FAA.
- [ ] Finance terms: WACC, cost of equity, free cash flow, issuer cap, at-the-market, convertible notes.
- [ ] Every material number matches the app: $4.02; $0.12; $3.37; -35.6%; +12.3%; 6.5%; 6.76%;
      80% / 20%; 15.7 months; $2.2 billion; $450 million; 81 tests; 12 cross-component tests; 44 cells.
- [ ] The two statements appear at the start, complete.
- [ ] The recommendation words match the memo exactly (DEFER; REVISE or APPROVE).
- [ ] AI tool and model names are right: Claude Fable 5.2; the GenAI Studio model id from your run record.
- [ ] First line of the file: video title, YouTube link, duration, date corrected.
- [ ] Filler words do not need fixing.

Then fill the duration, timestamp index, access check and YouTube id for each video in
`docs/manifest.md`. Use the real times from your recording, not the planned times in the scripts.
