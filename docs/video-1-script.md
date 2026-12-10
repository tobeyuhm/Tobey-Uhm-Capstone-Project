# Video 1 script - How I built it with AI

Limit 6:00. Target 5:20 (about 740 spoken words). Face on camera throughout; screen share where marked.
Lines in [brackets] are directions. The AI-run and locked-test sections were filled from the
records on December 10, 2026. Say only what is true for you. Change any sentence that is not.

Screen-share cues are in capitals: [SHARE SCREEN - Aid N.N] means switch to that browser tab; [STOP SHARING] means back to face only. The aids are listed in order, with addresses, in `docs/visual-aids.md`.


| Time | Section |
|---|---|
| 0:00 | Two statements |
| 0:25 | What I started with |
| 1:05 | How I worked with Claude |
| 2:00 | Three things I checked or changed |
| 3:25 | The AI inside the system |
| 4:20 | The locked prediction |
| 4:55 | What I would do differently |

---

**0:00 - Statements** [NO SCREEN SHARE - face on camera]

I'm Tobey Uhm. This is Video 1 of my FIN 43900 capstone.

I used Claude, from Anthropic, in the Claude Code desktop app, model Claude Fable 5.2, in December
2026. It recovered my Project 1 and Project 2 work, wrote the integration code and tests, and
drafted my documents and these scripts. Inside the system, a Purdue GenAI Studio model classifies
sentences from Joby's filings. Its output is used only after my guards and my review. The analysis
and the decision are mine.

This is a course project on a fictional client. It is education, not investment advice.

**0:25 - What I started with** [SHARE SCREEN - Aid 1.1: Project 1 repository, then Aid 1.2: Project 2 repository]

I started with two finished projects. Project 1 valued Joby Aviation with a discounted cash flow
model. Project 2 built a portfolio process for a fictional hundred-million-dollar foundation
reserve. Joby was one of its six assets.

They never shared a number. The portfolio model estimated Joby's return from 36 months of prices.
The valuation model had a completely different view. The capstone was to join them.

**1:05 - How I worked with Claude** [SHARE SCREEN - Aid 1.3: README, "What was reused" table]

My first instruction was to read my old repositories before writing anything, and not to trust my
memory of them. That mattered. I remembered Project 2 as four assets with a March decision date.
The repository says six assets and October 30. Claude checked and corrected me.

Then I set rules. Reuse the old engines. Do not rebuild them. Prove they still give the old
answers. So there are regression tests: Project 1 still returns 34 cents, and Project 2 still
returns 85 percent T-bills and 15 percent global stocks on its original data.

[point to table] The new code is the bridge between them. It is in the `src` folder.

**2:00 - Three things I checked or changed** [SHARE SCREEN - Aid 1.4: docs/validation-and-ai-use.md, section 6.1]

One. The plan assumed the optimizer would buy Joby on its trailing average, and the new gate
would stop it. We ran it. The optimizer held zero Joby either way, because it minimises
volatility. So the planned test was wrong. It was replaced with two tests that show where the
models really disagree. I kept the result I did not expect.

Two. Claude suggested Streamlit. My laptop blocks compiled Python packages, so it would not
import. The app uses only the standard library, like my Project 2 app. Anyone can run it with
one command and no install.

Three. The model's fourth-quarter cash use came out at 228 million dollars. Management's guidance
implies 192 to 222. That is inside my tolerance but on the high side, so I disclose it. A higher
burn makes my runway estimate conservative.

**3:25 - The AI inside the system** [SHARE SCREEN - Aid 1.5: app page 6]

The AI component is in `src/ai_evidence.py`, function `classify_disclosures`. It sends 14
passages from Joby's 10-Q and results release to Purdue GenAI Studio. The model labels each one:
completed, projected, conditional, and so on.

I do not trust the label. Ten guards check it. The quote must appear word for word in the filing.
A sentence that says "targeting" cannot be labelled completed. Blade helicopter passengers cannot
be labelled eVTOL service.

I ran it four times through the GenAI Studio chat window. The first three replies failed. Two
came from a smaller model that put a topic name where a classification belongs. One came from a
code model that did not return JSON at all. The system stayed closed each time.

The fourth reply, from gpt-oss 120b, passed. Eleven items accepted, four rejected. [show item 0
and item 7 on page 6] It labelled the certification stages a completed milestone. The filing
says "completed or substantially completed." Rejected. And it called 620 million dollars of
at-the-market capacity available liquidity. That is shares Joby could sell, not cash it holds.
Rejected.

I read both passages in the filing myself and I agree with both rejections. Substantial
completion does not establish that the stages are formally complete. And Joby would have to sell
new shares to get that 620 million, which dilutes shareholders. It stays out of liquidity.

**4:20 - The locked prediction** [SHARE SCREEN - Aid 1.6: docs/locked-changed-input.md Part A, then Aid 1.7: the GitHub commit]

Before running one changed input, I wrote my prediction myself with AI closed and committed it
to GitHub. The script will not run until that commit is on GitHub.

I predicted every direction correctly, and that the decision would not change. I was wrong on
size. I predicted the base value would fall to about 9 cents. It fell to minus 3 dollars 15. I
predicted 700 million dollars more equity. It was 2.5 billion. I treated a one-year delay as a
one-year setback. The extra year of spending compounds, and a 12-cent value has no cushion.

**4:55 - What I would do differently** [STOP SHARING - face on camera]

I would connect the models earlier. Each one looked finished alone. The useful finding came from
making one read the other's output.

And I would write the test before the story. I had a story about what the optimizer would do. The
test said otherwise.

Thank you.
