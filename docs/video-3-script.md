# Video 3 script - Committee presentation

Limit 8:00. Target 7:00 (about 950 spoken words). **Opens with the app running live.** Start
`python app.py` before recording and have page 1 on screen at 0:00. Face on camera in a corner.
The AI-run and locked-test paragraphs were filled from the records on December 10, 2026. Read
them against the app before recording and put them in your own words.

Screen-share cues are in capitals: [SHARE SCREEN - Aid N.N] means switch to that browser tab; [STOP SHARING] means back to face only. The aids are listed in order, with addresses, in `docs/visual-aids.md`.


| Time | Section |
|---|---|
| 0:00 | Two statements over the live app |
| 0:25 | The recommendation |
| 1:00 | Live demo: the corporate view |
| 2:00 | Live demo: the valuation and a changed input |
| 3:10 | Live demo: the portfolio and where the models disagree |
| 4:20 | Evidence that the system can be trusted, and what is open |
| 5:15 | What the system cannot establish |
| 5:50 | Triggers that reverse the recommendation |
| 6:30 | What I am asking the committee to do |

---

**0:00 - Statements** [SCREEN SHARE ON before recording starts - Aid 3.1: app page 1, live]

Good morning. I'm Tobey Uhm, lead analyst. This is the system running live.

I used Claude, from Anthropic, in the Claude Code desktop app, model Claude Fable 5.2, in December
2026, to recover my earlier projects, write the integration code and tests, and draft my documents
and scripts. Inside the system, a Purdue GenAI Studio model classifies sentences from Joby's
filings. Its output is used only after my guards and my review. The analysis and the decision are
mine. Meridian is a fictional client. This is education, not investment advice.

**0:25 - The recommendation** [SHARE SCREEN - Aid 3.1: page 1, decision box]

The question is whether the reserve should hold Joby Aviation stock.

My recommendation has two parts. One: defer. Hold zero percent Joby until specific milestones are
met. Two, on the system itself: approve it, for one use only. Screening and capping a
single-company position. Not for setting the whole allocation.

**1:00 - The corporate view** [SHARE SCREEN - Aid 3.2: click page 2]

Joby reported 55 million dollars of revenue last quarter. 53 million came from Blade, the
helicopter business it bought. Revenue from passengers on Joby's own aircraft was zero.

Cash is 2.2 billion. After the Resonant acquisition, and without counting financing that is
still conditional, that is about 16 months at the burn I model for 2027. It passes our 12-month
test. It is not a long runway.

[scroll to dilution] In my base case Joby needs about 5 billion dollars of new equity before it
funds itself. Today's shareholders would own about 42 percent of the company afterwards.

**2:00 - The valuation, and a changed input** [SHARE SCREEN - Aid 3.3: click page 3]

Three scenarios. If certification slips two years, the equity is worth nothing. My base case is
12 cents a share. My bull case is 3.37. The stock closed at 4.02. That is above my bull case.

Weighted by probability, the expected return is minus 35.6 percent a year.

[type 10, 20, 70 in the probability boxes; click Run]

Here I give the bull case 70 percent instead of 20. [read the new forward return and the action
from the screen] The return improves. The action does not change, because the price is still far
above 75 percent of base value and no certificate is evidenced.

[click Reset to baseline]

**3:10 - The portfolio, and where the models disagree** [SHARE SCREEN - Aid 3.4: click page 4]

Four portfolios under the mandate. All four hold zero Joby: 80 percent T-bills, 20 percent global
stocks, 6.76 percent expected return.

I want to be direct about this. The optimizer was never going to buy Joby. It minimises
volatility. So the two models agree, but for different reasons.

[SHARE SCREEN - Aid 3.5: click page 5, satellite table]

Here is where they disagree. Suppose a member proposes an 8 percent position. Our rule checker,
using the last three years of prices, passes it. Using the valuation, it fails the loss limit. In
the bear case that position loses 8 million dollars. That is almost three years of payouts.

[scroll to replay] And in December 2024, the old process did buy Joby, 5 percent, on its trailing
average. With the gate, it would have stopped. That is one observation. I do not claim more.

**4:20 - Can the system be trusted** [SHARE SCREEN - Aid 3.5: page 5, cross-component tests]

81 automated tests pass. The old models still reproduce their old answers. Twelve
cross-component tests behave as designed. For example, a stale Treasury rate stops the run.

I tested 44 combinations of probability and horizon. The action is defer in every one.

[SHARE SCREEN - Aid 3.6: click page 6]
A Purdue GenAI Studio model read 14 passages from the filings. Three replies from smaller
models failed my checks and were discarded. The fourth passed. Even then, the checks rejected
four of its fifteen items. It called "substantially completed" certification stages complete.
It counted 620 million dollars of shares Joby has not sold as cash. Neither reached the model.
The evidence says: no certificate, no paid service.

Before running a one-year certification delay, I committed my prediction. I had the direction
right and the decision right: still defer. I had the size wrong. The base value went from 12
cents to below zero, and the funding need rose by 2.5 billion dollars. One year of delay erases
my base case.


**5:15 - What the system cannot establish** [SHARE SCREEN - back to Aid 3.1: page 1, bottom]

It cannot tell you when the FAA will certify the aircraft. It cannot tell you what a paid seat
will earn; those drivers are my judgment. It does not prove the market is wrong. The scenario
probabilities are mine. And its risk numbers assume normal markets, which understated 2022.

**5:50 - Triggers** [SHARE SCREEN - Aid 3.1: page 1, reversal triggers]

The recommendation changes if these happen. A type certificate, stated in a filing and approved
through the evidence check. A price at or below 75 percent of base value. If all four tests pass,
defer becomes a limited position of at most 3 percent, sized so that the bear case costs no more
than one year of payouts.

In the other direction: if runway falls under 12 months, or there is no certificate by the end
of 2027, defer becomes exclude.

And the system itself: if any test fails or an old model stops reproducing, stop using it.

**6:30 - The ask** [STOP SHARING - face on camera]

I ask the committee for three things.

Vote to hold zero percent Joby and keep it on the watch list.

Adopt one rule: no single-company position is funded on a trailing average alone. It needs a
passed eligibility test.

And on the system: approve it for screening and capping a single-company position, on one
condition: it is re-run, with a fresh evidence check, at every Joby filing.

Thank you. I'm glad to take questions.
