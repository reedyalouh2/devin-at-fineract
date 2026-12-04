# Introducing the effort to Fineract's mailing list (draft)

Send this from your own address to dev@fineract.apache.org before posting on any ticket or opening any
Devin-assisted pull request. Edit it into your own words, then wait a few days for replies. If maintainers
object, change the plan or stop.

---

**Subject:** Proposal: a few AI-assisted bug fixes, reviewed and signed by me

Hi all,

I'm <name>, a student learning how AI coding agents can help open-source projects without adding to maintainers'
load. I'd like to try that on a small number of open Fineract bugs over the next few weeks, using Devin (Cognition's
coding agent), and I want to check with you before I start.

What I plan to do:

- Check a few older open bugs to see whether they still happen on today's code. Where one doesn't, I'd post
  on the ticket what I found (the test that now passes, and the commit that seems to have fixed it) and ask
  the reporter to confirm. Where one does, I'd post the failing test. A few tickets at a time, never a flood.
- Pick open, unassigned bugs from JIRA with a clear reproduction, and comment on each ticket before working on it.
- Have Devin reproduce each bug with a failing test first, then fix it.
- Review every change myself, make myself the author, sign the commits, and disclose the AI assistance with an
  `Assisted-By` trailer, as CONTRIBUTING.md asks. I'm accountable for every line, and I'll answer review comments.
- Keep at most three of these pull requests open at a time, so they don't crowd the review queue.

Along the way I noticed that since FINERACT-2069 the build needs Docker to compile (the QueryDSL code generation
starts PostgreSQL through Testcontainers), but CONTRIBUTING.md doesn't mention it yet: it lists Java 25 and Gradle
as prerequisites and says the unit tests need no services running. I'd be glad to send a small documentation fix
for that first, if that's welcome.

Are there bugs you'd especially like help with, or areas you'd rather I avoid? And if you'd prefer I didn't do this
at all, please say so.

Thanks,
<name>
