# I asked my two finance models the same question. They disagreed by 48 points.

*Draft launch post. About 800 words. Not yet published.*

**AI use.** I used Claude (Anthropic; Claude Code desktop app, model Claude Fable 5.2, December
2026) to recover my Project 1 and Project 2 work, write the integration code and tests, and draft
my documents and video scripts. Inside the system, a Purdue GenAI Studio model classifies
sentences from Joby's filings (`src/ai_evidence.py`, function `classify_disclosures`); its output
is used only after my guards and my review. The analysis and the decision are mine.

**Education, not investment advice.** This is a FIN 43900 course project on a fictional client
(the Meridian Foundation Reserve). It is education, not investment advice.

---

This semester at Purdue I built two models in FIN 43900. The first valued Joby Aviation, the
electric air taxi company, with a discounted cash flow model. The second built a portfolio for a
fictional $100 million foundation reserve. Joby was one of six assets it could buy.

Each model worked. Each passed its tests. And for a whole semester they never spoke to each other.

For my capstone I connected them. The first thing I did was ask both the same question: what
return should an investor expect from Joby stock?

The portfolio model said **+12.3% a year**. It got there the way most optimizers do: the average
of the last 36 months of returns.

The valuation model said **-35.6% a year**. It got there from three scenarios for the business,
weighted by probability, compared with a $4.02 share price.

Same stock, same date, same analyst. The two answers are 48 percentage points apart.

## Why they disagree

A trailing average tells you what the stock price did. It knows nothing about the business.

Joby's latest quarterly report (Q3 2026) showed $55 million of revenue. $53 million of it came
from Blade, the helicopter service Joby acquired. Paid passenger revenue from Joby's own aircraft
was zero. The company is still working through the last stages of FAA certification.

My valuation has three cases. In the bear case, certification slips two years and the equity is
worth nothing. In my base case the stock is worth about 12 cents. In my bull case, $3.37. The
price was $4.02. It was above my best case. For the price to be right, Joby would need about 1.7
times the fleet I assume, every year.

I could be wrong about all of that. But the portfolio model was not disagreeing with my reasoning.
It had never seen it.

## What I built

The system does three things between the two models.

1. **One risk-free rate.** My valuation used a rate I typed in by hand. Now it reads the same
   Treasury curve the portfolio model uses. If they differ, the system stops.
2. **A forward return.** The three scenario values become one expected annual return, and that
   number replaces the trailing average inside the portfolio model.
3. **A gate.** In my first project I wrote a rule: do not buy until the FAA certificate is issued
   and the price is at most 75% of my base value. That was a sentence in a memo. Now it is four
   tests in code. If any test fails, the portfolio model is not allowed to hold the stock.

## The surprise

I expected to show the optimizer buying Joby on its 12% average, and my new gate stopping it.

That is not what happened. The optimizer held 0% Joby either way. It minimises volatility, and
Joby's volatility is about 80% a year. The two models agreed on the answer for unrelated reasons.

That is a fragile kind of agreement, so I looked for where it breaks. Two places:

- If someone proposes an 8% Joby position directly, the mandate's rule checker approves it using
  the trailing average. With the forward return, the same position fails the loss limit. In my
  bear case that position loses $8 million, almost three years of the reserve's payouts.
- In December 2024 the old process actually did buy Joby, on a strong trailing average. With the
  gate, it would have stopped instead. That is one data point, and I do not claim more than that.

The lesson for me: a constraint that happens not to bind is not a control.

## Where AI fits, and where it does not

AI helped me write the code. That part is ordinary now.

The more interesting part is the AI inside the system. Company filings mix what happened with
what management hopes will happen. "More than 80% complete in the fourth stage" is not "certified."
"Flying 44,000 passengers" was helicopters. A keyword search cannot tell those apart. A language
model can, most of the time.

So a Purdue GenAI Studio model reads 14 passages from Joby's filings and labels each one:
completed, projected, conditional, and so on. Then code checks every label. The quote must appear
word for word in the filing. A "completed" label on a sentence that says "targeting" is rejected.
The model is not allowed to give a probability, a valuation or a recommendation. And nothing
changes in the model until I approve the item myself.

If the AI call fails, or the output is malformed, the system assumes nothing has been certified.
It fails closed. That happened. The first three replies I got, from two smaller models, were
rejected outright. The fourth, from a larger model, passed, and the checks still caught it
calling "substantially completed" a completed milestone and counting $620 million of unsold
shares as cash.

## The recommendation

Two parts, because the course asks for two:

- **The investment:** defer. Hold 0% Joby until the milestones are met. That answer held across
  all 44 combinations of probability and time horizon I tested.
- **The system:** approve it for one job, screening a single-company position, and not for
  setting the whole allocation.

## What I would tell another student

Connect your models early. Mine each looked finished. The most useful finding of the semester
came from making one of them read the other's output.

The code, the memo and the validation record are on GitHub: `tobeyuhm/Tobey-Uhm-Capstone-Project`.
