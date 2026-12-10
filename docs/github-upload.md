# Putting the project on GitHub, and the order of the remaining steps

All commands are Windows PowerShell, run from the project folder (the one that contains `app.py`).
Run them one at a time. Nothing has been committed or pushed for you.

The order matters. The locked prediction must be committed **after** the first upload and
**before** the experiment runs.

## Step 1 - check that it runs

```powershell
python -m unittest discover -s tests
```
```powershell
python app.py
```

Open <http://127.0.0.1:8000>, click through the seven pages, then press Ctrl+C.

## Step 2 - first commit (everything except secrets)

```powershell
git init -b main
```
```powershell
git add .
```
```powershell
git status
```

Read the list. `.env` must not be in it. Then:

```powershell
git commit -m "Capstone: integrated JOBY / Meridian system (tests pass; AI run and locked test pending)"
```

## Step 3 - create the GitHub repository and push

With the GitHub CLI:

```powershell
gh repo create tobeyuhm/Tobey-Uhm-Capstone-Project --public --source . --remote origin --push
```

Without the CLI: on github.com choose New repository, name it `Tobey-Uhm-Capstone-Project`, leave it
empty (no README), then:

```powershell
git remote add origin https://github.com/tobeyuhm/Tobey-Uhm-Capstone-Project.git
```
```powershell
git push -u origin main
```

If you make the repository private, add the instructional team as collaborators. This does not
touch your Project 1 or Project 2 repositories.

## Step 4 - the locked prediction (you, with AI closed)

1. Close Claude and every other AI tool.
2. Open `docs/locked-changed-input.md`. Fill in every `TOBEY:` field in Part A in your own words.
3. Commit and push:

```powershell
git add docs/locked-changed-input.md
```
```powershell
git commit -m "LCI-01 locked prediction (AI off, before the run)"
```
```powershell
git push
```

4. Check the lock, then run once:

```powershell
python locked_test.py --check
```
```powershell
python locked_test.py
```

5. Fill in Part B from the printed table. Fill section 7 of `docs/validation-and-ai-use.md`.

## Step 5 - the real AI run (you)

1. Copy `.env.example` to `.env`:

```powershell
Copy-Item .env.example .env
```

2. Create a key at <https://genai.rcac.purdue.edu> (Settings > Account > API Keys). Paste it
   after `GENAI_API_KEY=` in `.env` using Notepad. Do not paste the key into any chat.
3. Run:

```powershell
python tools/ai_evidence_run.py --list-models
```
```powershell
python tools/ai_evidence_run.py --api
```

   If the default model id is not in your list, put one from the list after `GENAI_MODEL=` in
   `.env` and run `--api` again. If the API fails, use the manual protocol in the README.
4. Start the app, open page 6, read every flagged or rejected item against the passage, and
   record approve, modify or reject with your reason and your name.
5. Fill sections 6.3 and 6.4 of `docs/validation-and-ai-use.md` from the run record.

## Step 6 - regenerate and reconcile

```powershell
python tools/run_validation.py
```
```powershell
python analysis.py
```

Read page 1 of the app. If all seven system-use criteria are met and you agree, change
`system_use` in `config/recommendation.json` from `REVISE` to `APPROVE`, update its `status`
line, and update the memo (section 1 and section 4), the launch post and the scripts to match.
If you disagree with the engine, keep your own word and write why in `difference_reason`.

```powershell
git add -A
```
```powershell
git commit -m "AI evidence run, human review, locked result, final recommendation"
```
```powershell
git push
```

## Step 7 - videos, transcripts, tag, submit

1. Record the three videos (`docs/recording-guide.md`). Upload to YouTube as Unlisted or Public.
2. Save corrected transcripts in `docs/transcripts/`.
3. Fill every TO FILL cell in `docs/manifest.md`.
4. Commit, push, then tag:

```powershell
git add -A
```
```powershell
git commit -m "Videos, transcripts, manifest"
```
```powershell
git push
```
```powershell
git tag capstone-submission
```
```powershell
git push origin capstone-submission
```

5. Open every manifest link in a private browser window.
6. Brightspace: attach `docs/decision-memo.md`, `docs/validation-and-ai-use.md`,
   `docs/locked-changed-input.md`, `docs/launch-post.md`, `docs/manifest.md` and the three
   transcripts; paste the repository link and the three YouTube links.

## Check that no secret was committed

```powershell
git ls-files | Select-String "\.env$"
```

This must print nothing. (`.env.example` is fine; it holds no key.)
