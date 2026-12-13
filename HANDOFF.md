# Help me get Monday working

I’m building Monday so I can talk to my TV and change what’s on screen from across the room. This is what I want it to feel like.

> **Me**  “Compare our three studio bookings.”
>
> **Monday**  Shows the hours as they come in.
>
> **Me**  “Visualize it.”
>
> **Monday**  Turns those same numbers into a chart.
>
> **Me**  “Make the title blue.” Then, “Undo that.”
>
> **Monday**  Changes the title, then changes it back. The numbers stay put.

If I go back to an older answer, **“it” means the answer I’m looking at.**

## What goes wrong

On the TV, Monday sometimes gets stuck on **Working**, misses a follow-up or describes an edit instead of making it. The **Stuck working** and **Slow follow-up** demos simulate those situations. The live cause is still open.

There’s one bug you can reproduce here. **Preview gap** has complete rows but an empty summary. Monday hides the rows until the final chart arrives. I added a four-second pause to make that gap easy to see.

## Give this to Claude or Codex

Copy this whole block into Claude Code or Codex. You can test offline. To send code back, use **your own GitHub account**. Your assistant can handle the Git steps. If it needs the source, give it the [project ZIP](https://github.com/samuelabraham-eng/monday-hq-handoff/archive/refs/heads/main.zip).

```text
Fix one Monday issue, test it, then open a pull request for review.
Use https://github.com/samuelabraham-eng/monday-hq-handoff

1. Prepare a safe copy
Read HANDOFF.md and DEVELOPERS.md. Use my own GitHub account to fork
the public repo or reuse my fork. Clone it and start a new fix branch
from the public project's latest main. If I started in a ZIP, preserve
my edits and transfer only the intended changes to that branch.
Use invented data. Never access private projects, credentials or logs.
If GitHub access is unavailable, work locally and prepare a patch.
The offline tests need Python 3.10+. On Windows use py -3 for python3.

2. Reproduce the problem
Reproduce the issue I described. For the default preview bug, run
python3 -B -m unittest discover -s tests -k empty_summary -v

An expected failure means the preview bug is still present, even if
the run says OK. Compare ScreenStream.feed in monday/room_stream.py
with Card.from_panel in monday/room_visual.py. If the bug is already
fixed, report that and avoid a duplicate pull request.

3. Fix and verify
Make a focused change. Add a test that fails before and passes after.
For the preview, split input inside a value. Show only complete rows
even with an empty summary. Keep the final chart and replay delay.
Remove the expected-failure marker once its assertion passes.

Rerun the focused test, then run both commands below.
python3 -B -m unittest discover -s tests -v
python3 -B make_samples.py

Open local START.html and check the changed behavior. For Preview gap,
look for rows during the pause, then the same chart. Also try Compare
& chart, Visualize it, Blue title and Undo. Check that North, South and
West stay at 12, 8 and 16 hours. Report anything you couldn't test.
If tests regress, fix them before submitting. Don't claim simulated
results prove live voice behavior.

4. Send the fix back
Review the diff, including any regenerated samples. Stage only relevant
files, run git diff --cached --check and inspect git diff --cached.
Exclude personal data, credentials, recordings, logs and review exports.
Commit the fix and push only the new branch to my fork.

Check for an existing PR from this branch first. Update it if present.
Otherwise use GitHub or gh pr create to open a public pull request.
Use my fork's fix branch as the source. Set the destination to
https://github.com/samuelabraham-eng/monday-hq-handoff on branch main.
Include a short title, what failed, what changed, steps to reproduce,
test results, remaining gaps and whether the fix affects a replay.
Never push to main, merge, deploy or change the private installation.

Open the PR on GitHub and verify its target and changed files. Return
the numbered PR link for me to share. If account access is missing,
ask me to sign in through GitHub. Never ask me to paste a token.
If blocked, give me a patch of just the fix and the test results.
For one committed fix, git format-patch -1 HEAD creates the patch.
Say clearly whether a PR was opened.
```

## How I get your fix

A submitted fix appears under [Pull requests](https://github.com/samuelabraham-eng/monday-hq-handoff/pulls). Send me the numbered link. I’ll review it, back up the working version and test the relevant changes in a separate copy before deciding what goes into the real Monday.

If your assistant pushed a branch and couldn’t open the PR, open [Compare](https://github.com/samuelabraham-eng/monday-hq-handoff/compare?expand=1) and choose **compare across forks**. Select your fork and fix branch as the source. Keep [this public repo](https://github.com/samuelabraham-eng/monday-hq-handoff) and **main** as the destination. Check the changes and click **Create pull request**.

## Prefer to try it yourself?

- **[Review the design](https://samuelabraham-eng.github.io/monday-hq-handoff/)** Try **Compare & chart → Visualize it**. Can you read the bars from across the room? Click **Review**, pick a detail and tell me what you’d change.
- **[Talk to Monday](https://github.com/samuelabraham-eng/monday-hq-handoff#try-monday-live)** Use your own ChatGPT account with Codex access. Ask by voice, then type the same words. Tell me what Monday heard and what the screen showed. This version uses push-to-talk. The TV’s wake word and private integrations are out of scope.

**For feedback only**, use **Review → Saved notes → Download JSON** and send me the file privately. **Open GitHub draft** prepares a comment. Clicking **Create** on GitHub makes that issue public. Code fixes go through **Pull requests**. Leave out personal details, recordings and logs.
