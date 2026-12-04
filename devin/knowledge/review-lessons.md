---
name: Fineract review lessons - what reviewers ask for
trigger_description: When writing or changing code in apache/fineract, before committing
status: draft
---
Draft. `discovery/mine_reviews.py` writes candidate lessons to `discovery/output/review_lessons.md` from
review comments on merged pull requests. Keep only the lessons that:

1. appear in comments from at least two different reviewers or on at least three pull requests,
2. aren't already in `CONTRIBUTING.md`, `AGENTS.md` or the repository's skills, and
3. can be stated as one instruction with one example.

Then replace this text with those lessons, each with a link to one pull request where a reviewer asked
for it, and change `status` to `ready`. `harness/sync_primitives.py` doesn't upload drafts.
