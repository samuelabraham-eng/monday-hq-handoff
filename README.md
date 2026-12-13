# Monday HQ · Try the dashboard

**Two minutes. No subscription, login or installation.** A phone or computer with a current browser is enough. The demo uses made-up data. No need to connect your ChatGPT account, microphone or any of your files.

**[Open the two-minute demo](https://samuelabraham-eng.github.io/monday-hq-handoff/)** · [Single-file demo](https://github.com/samuelabraham-eng/monday-hq-handoff/releases/download/v1.0.0/Monday-Preview.html) · [Source ZIP](https://github.com/samuelabraham-eng/monday-hq-handoff/archive/refs/heads/main.zip)

Open the demo link, tap **Try the dashboard** and follow the checks below. Tap **Dashboard** between tests. You can send feedback privately without a GitHub account.

## Prefer to test offline?

Download **Single-file demo** and open `Monday-Preview.html` in your desktop browser. It includes all the samples.

To edit the code, choose **Source ZIP** instead.

- **Mac** · Double-click the ZIP, open the extracted folder, then double-click **START.html**.
- **Windows** · Right-click the ZIP, choose **Extract All**, then open **START.html** inside the new folder.
- **If you see code** · Open the extracted file with a browser. Keep the dashboard folder beside it.

## How you can help

1. Tap **Try the dashboard → Compare & chart → Visualize it**. Check for North 12, South 8 and West 16 hours. Do the labels, bars and numbers agree?
2. Tap **Blue title → Larger title → Undo → Undo**. Do the numbers stay put and the title return to normal?
3. Tap **Slow follow-up**. Can you tell that Monday heard the second request? Use the arrows to compare the two results.
4. Try **Preview gap** or **Stuck working**. The first stays blank for four seconds. The second waits until you tap **Close out**. What would make it clear what to do next?

**Send a private reply to whoever shared the link.** A screenshot of just the demo helps. You can copy this sentence.

> I tried ___ on my ___. I expected ___. Instead, I saw ___. I’d change ___.

## What is real here?

The dashboard and chart rendering come from Monday. The browser plays sample answers. Try the buttons or type their labels. It returns to the dashboard about 45 seconds after a completed answer. Refresh to reset.

The blank preview reproduces a parser issue. The queue and missing final answer are simulations. The live AI service, wake word, microphone, personal records and device connections are intentionally left out. This copy cannot diagnose those parts.

## Want to try a fix with a coding assistant?

This is optional. Use your own editor or coding assistant if you already have one. Open the unzipped folder containing `run.py`. Paste the request below. You never need anyone else’s login or files.

> Work only in this demo. Read DEVELOPERS.md. Reproduce the blank preview test in tests/test_monday.py. Make the smallest change to show complete rows when the summary is empty. Keep unfinished values hidden. Add a test for data arriving in chunks. Run the test suite, refresh the sample answers with make_samples.py, and tell me what changed and how to check it in the browser.

Reopen **START.html** and try **Preview gap** again. If rows appear before the chart, send the changed files and the test result privately. Leave out logs and account details.

## Technical setup

[Developer guide](DEVELOPERS.md) · [Third-party notices](NOTICE.md)

Python 3.10+ is optional for custom numbers and parser tests. It uses only the standard library and runs on your computer. No API keys or paid services are required.
