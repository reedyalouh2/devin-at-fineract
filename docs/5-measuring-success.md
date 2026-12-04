# 5. Measuring success

## The question

Does this deployment produce fixes that Fineract's maintainers accept, at a cost in money and attention
they would pay? And is it better than Devin without it?

## A fair comparison

Devin runs two ways, starting from the same list of tickets, chosen before any session starts:

| | Plain Devin | Devin with this deployment |
| --- | --- | --- |
| **Told** | The ticket, plus "open a pull request" and "follow the repository's contributing guidelines": what a busy maintainer would actually type ([prompt](../devin/prompts/baseline.md)) | The fix prompt and the fix skill ([prompt](../devin/prompts/deployed.md)) |
| **Knowledge** | None | This deployment's entries |
| **Backlog check first** | No: it tries to fix every ticket | Yes, on every ticket. Only bugs that still happen, and look small enough, go on to a fix. Its cost is counted. |
| **Pre-review check** | No | Yes |
| **Report** | Whatever Devin says | The structured result, checked on arrival |
| **Machine** | One that can build Fineract (Java 25, Docker, a warm build cache), saved before this deployment's files are added | The same machine, plus this deployment's skills and pre-review check |
| **Starting code** | The fork's `develop`, synced with Fineract's once before the pilot and then left alone | The same |

Both sides start from the same list, so the comparison is between two ways of working through it. Plain
Devin spends a full session on every ticket, including bugs that were already fixed. The deployment spends
a cheap check on each ticket and a full session only where the check found a real bug. That difference is
the point of the backlog check, and the scorecard charges every ACU of it to the deployment's side.

Plain Devin gets a machine that can build, because otherwise it would fail on the Docker requirement and
the comparison would measure a setup problem any engineer fixes in minutes. The comparison should measure
what the deployment adds, and nothing else. A fingerprint of each side's prompt, skill and Knowledge is
stored with every session, and the runner refuses to continue a run if they change, so neither side can
quietly change halfway through.

## The scorecard

[`pilot/score.py`](../pilot/score.py) builds one column per side from the run's log and my review notes:

| Row | What it means |
| --- | --- |
| Backlog checks run first | Bugs the deployment checked before fixing anything (none for plain Devin) |
| Fix sessions | Devin sessions that tried to fix a bug |
| Not started: the budget ran out | Shown only if it happens: tickets a side never reached. A warning above the table names them, since the two lists then differ. |
| Started, not finished yet | Shown only if it happens: sessions still running. Costs stay "n/a" until they're collected. |
| ACUs spent, all included | Everything Devin used, including failed sessions and, for the deployment, the backlog check |
| Devin said it was ready | Devin's own claim, not a check: the deployment's report said "ready for review", or plain Devin opened a pull request on the fork |
| Devin's claims and evidence agree | Of those, the fixes whose review packet raised no red flags. The deployment only: plain Devin's work has no report to check. |
| Structured output valid | Devin's report matched the agreed format (the deployment only) |
| Passed the pre-review check | My review notes say the branch passed |
| Review minutes per branch, median | My time reading and verifying each branch |
| Minutes checking the backlog report | My time checking the backlog check's evidence before posting its drafted comments |
| Submitted upstream / Accepted upstream | Changes I submitted, and changes the maintainers accepted |
| Maintainer comments per submitted change | How much the maintainers had to write, from [`learn_from_reviews.py`](../pilot/learn_from_reviews.py) |
| Change requests from maintainers | Times a maintainer formally asked for changes |
| **Maintainer comments per accepted fix** | Every maintainer comment on every pull request I submitted, accepted or not, divided by accepted fixes. The maintainers' attention each accepted fix cost. |
| **My review minutes per accepted fix** | All my review time, the backlog check's included, divided by accepted fixes |
| **ACUs per accepted fix** | All ACUs spent, divided by accepted fixes |
| **Dollars per accepted fix** | The same at your plan's price per ACU |

A number that can't be complete is shown as "n/a" with the reason under the table, never too low: when
some sessions' ACUs are unknown, when sessions haven't finished, or when a submitted pull request's
comments haven't been collected yet.

## The money

> **Cost per accepted fix** = every ACU spent (failed sessions included, and the backlog check for the
> deployment) ÷ fixes the maintainers accepted

For example, with made-up numbers: if the backlog check spends 12 ACUs on 10 bugs, fixes spend 32 ACUs on
the 5 that still happen, and the maintainers accept 4 of them, the cost is (12 + 32) ÷ 4 = 11 ACUs per
accepted fix. Every ACU counts, including those spent on bugs that turned out to be already fixed. That
overstates the cost of a fix a little, because closing stale tickets has value of its own, and I'd rather
overstate it.

Dividing by successful sessions only would flatter both sides. The customer pays for every session, so
the scorecard counts every session.

## Targets for the pilot

| Measure | Target |
| --- | --- |
| Fixes accepted from Devin-assisted work | 5 |
| Branches passing the pre-review check at hand-over | 80% or more |
| Accepted with no change requested | 60% or more |
| Automated-check failures caused by signing, title or style | 0 |
| Backlog check: tickets resolved or advanced with evidence | Reported for each verdict |
| Cost per accepted fix, failures included | Reported in ACUs and in dollars |
| Maintainer comments per accepted fix | Reported. It should be lower with the deployment than without it. |
| My review time per accepted fix | Reported. It should be lower with the deployment than without it. |

## What the numbers can and can't say

- **The sample is small.** About ten tickets per side gives a direction, not proof. What scales is the
  system and the measurement: the same scripts work for a hundred tickets.
- **Ticket choice matters more than anything else.** That's why tickets are chosen before any run, and why
  both sides get the same ones in the same order.
- **Maintainers' time isn't mine to schedule.** A fix can wait weeks for review. At most three are open at
  once, so the scorecard may report "pending" for a while.

## When to stop

- A maintainer asks to pause: pause, whatever the numbers say.
- My review time per accepted fix doesn't fall, or maintainers' comments per fix rise: the deployment is
  costing the customer attention, so stop and rethink.
- A side's budget is spent: the runner refuses to start a session that could exceed it, and the scorecard
  lists the tickets left out.

**Next:** [6. Feedback for Cognition](6-feedback-for-cognition.md)
