# Submitting Devin's work to Fineract

Devin never submits. Fineract requires signed commits and makes the human submitter accountable for
AI-assisted work (`CONTRIBUTING.md` > AI Policy, Signing Your Commits). So every change goes through you.

## One-time setup

- A GPG or SSH signing key registered with GitHub, and git configured to sign
  (`CONTRIBUTING.md` > Signing Your Commits).
- Your fork of apache/fineract cloned, with `upstream` pointing at apache/fineract.
- The GitHub CLI (`gh`) logged in, if you want to open pull requests from the terminal.

## For each branch Devin pushes

1. **Read the session's result** in `runs/<id>/sessions.jsonl` or the Devin session page: outcome, root
   cause, tests run, warnings explained, risk notes.
2. **Review the diff as if a stranger wrote it**, because you are about to sign it:
   `git diff upstream/develop...origin/<branch>`. Run the reproduction test yourself.
3. **Make it yours and sign it**:

   ```bash
   gate/prepare_submission.sh ~/src/fineract devin/FINERACT-1234-short-slug
   ```

   This creates `submit/<branch>` from Devin's branch, rebases it onto `upstream/develop`, makes you the
   author of each commit and signs it, keeping the `Assisted-By: Devin` trailer. Then it runs the pre-review
   check with the submit profile, which adds the signature and JIRA status checks. That matches how the
   project's AI-assisted commits already look: authored by a person, disclosed with a trailer.
4. **Record the review** in `runs/<id>/reviews.csv`: whether the check blocked, your minutes, and later
   whether it was submitted and merged.
5. **Claim the ticket** with a JIRA comment before you open the pull request, so nobody duplicates the work.
6. **Push and open the pull request** yourself. Use the PR title verbatim from the commit's first line.
   Say in the description that Devin assisted and what you checked:

   ```
   <What changed and why, two or three sentences.>

   How I tested it: <the reproduction test, and what else ran>.

   Written with Devin (Cognition) and reviewed, tested and signed by me, per the AI policy in CONTRIBUTING.md.
   ```

7. **Answer review comments yourself.** If you ask Devin for changes, review and re-sign them the same way.

## Limits

- At most three Devin-assisted pull requests open at a time. Reviewer time is the customer's scarcest resource.
- If a maintainer asks to pause, pause.
