# Submitting a fix

Devin never submits. Fineract requires signed commits and makes the person who submits a change
accountable for it (`CONTRIBUTING.md`: AI Policy, and Signing Your Commits). So every change goes through
you, and this guide is what you do with each branch Devin hands over.

## Once

- A signing key (GPG or SSH) registered with GitHub, and git set up to sign
  (`CONTRIBUTING.md` > Signing Your Commits).
- Your fork of apache/fineract cloned, with a remote called `upstream` pointing at apache/fineract.
- The GitHub command-line tool `gh`, logged in, if you want to open pull requests from the terminal.
- `KIT` set to where you cloned this repository, for example `export KIT=~/devin-at-fineract`.

## For each branch Devin hands over

1. **Open its review packet:** `runs/<id>/packets/<TICKET>.md`, written by
   `python3 pilot/review_packet.py runs/<id>`. Start with the red flags. Resolve each one, or send the branch
   back to Devin.
2. **Read every line as if a stranger wrote it**, because you're about to sign it. The packet's "Look
   hardest at" section says where Devin thinks the risk is.
3. **Check the evidence yourself.** The packet's "Before you sign" steps take the fix out so you can watch
   the new test fail, then put it back so you can watch it pass. The commands are ready to copy.
4. **Make it yours.** From your Fineract checkout:

   ```bash
   "$KIT"/checks/prepare_submission.sh . devin/FINERACT-1234-short-slug "FINERACT-1234: Fix the thing"
   ```

   It creates `submit/<branch>` from Devin's branch and brings it up to date with Fineract's latest code.
   Then it makes you the author of each commit and signs it, keeping the `Assisted-By` line, and runs the
   stricter version of the pre-review check, which adds signatures and the ticket's status. It pushes
   nothing.
5. **Record your review** in `runs/<id>/reviews.csv`: whether the check blocked and how many minutes you
   spent. Later, add whether you submitted it, the pull request's address, and whether it was accepted.
6. **Claim the ticket** with a comment on JIRA before you open the pull request, so nobody duplicates the work.
7. **Push and open the pull request yourself.** `prepare_submission.sh` prints the two commands. Use the
   description the packet drafted (`<TICKET>.pr.md`): edit it into your own words, and tick each box in
   Fineract's checklist only if it's true.
8. **Answer review comments yourself.** If you ask Devin for changes, review and sign them the same way.

## Limits

- At most three Devin-assisted pull requests open at a time. Reviewers' time is the customer's scarcest
  resource.
- If a maintainer asks you to pause, pause.

Back to [Run it yourself](../7-run-it-yourself.md) or [the documents](../README.md).
