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

Copy the block below, or upload this file to your coding assistant. If it needs the source, give it the [project ZIP](https://github.com/samuelabraham-eng/monday-hq-handoff/archive/refs/heads/main.zip).

```text
Help me fix Monday's blank preview in this public project.
https://github.com/samuelabraham-eng/monday-hq-handoff

Open the repo or ask me for the ZIP. Read HANDOFF.md and DEVELOPERS.md.
Work only in this copy. The tests run offline with Python 3.10+.
Use invented data. Don't access credentials, sign in or publish anything.

First run python3 -B -m unittest discover -s tests -k empty_summary -v
It reports an expected failure. Compare ScreenStream.feed in
monday/room_stream.py with Card.from_panel in monday/room_visual.py.

Show complete rows when the summary is empty. Keep unfinished values
hidden and preserve the final chart. Add a test that splits a value
between chunks. Remove the expected-failure marker once the test passes.
Keep the replay delay so we can see the fix.

Run python3 -B -m unittest discover -s tests -v
Then run python3 -B make_samples.py
On Windows use py -3 instead of python3.

Check Preview gap in the local START.html. Rows should appear during
the pause, then the same chart. Give me a patch I can send back.
Explain what changed in plain English and flag anything you couldn't test.
If the preview already works, trace one missed follow-up instead. Show
how to reproduce it before proposing a fix. Separate simulated timing
from anything you can actually verify.
```

## Prefer to try it yourself?

- **[Review the design](https://samuelabraham-eng.github.io/monday-hq-handoff/)** Try **Compare & chart → Visualize it**. Can you read the bars from across the room? Click **Review**, pick a detail and tell me what you’d change.
- **[Talk to Monday](https://github.com/samuelabraham-eng/monday-hq-handoff#try-monday-live)** Use your own ChatGPT account with Codex access. Ask by voice, then type the same words. Tell me what Monday heard and what the screen showed. This version uses push-to-talk. The TV’s wake word and private integrations are out of scope.

**One example helps.** Send me a patch privately, or choose **Review → Saved notes → Download JSON** and send me the file. To post publicly, choose **Open GitHub draft** and click **Create** on GitHub. Leave out personal details, recordings and logs.
