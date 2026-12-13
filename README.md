# Monday HQ · Talk, visualize, review

Monday should answer a question on a shared screen, turn the answer into a chart and understand the next request while keeping the right numbers in view.

**[Try the dashboard](https://samuelabraham-eng.github.io/monday-hq-handoff/)** · **[Download Monday Live](https://github.com/samuelabraham-eng/monday-hq-handoff/archive/refs/heads/main.zip)** · [Report a problem](https://github.com/samuelabraham-eng/monday-hq-handoff/issues)

| I want to... | Start here |
| --- | --- |
| Give design feedback | Open **Try the dashboard** on a phone or computer. No account needed. Click **Review**, pick a detail and save a note. |
| Talk to Monday for real | Download the ZIP and follow the setup below on a computer. You need your own ChatGPT account with Codex access. |
| Work on a fix | Open the unzipped folder in your editor. See the [code map and known issues](DEVELOPERS.md). |

## Try Monday Live

**First time only**

1. Download the ZIP above. On a Mac, double-click it. On Windows, right-click and choose **Extract All**. Open the extracted folder.
2. Install [Python 3.10 or newer](https://www.python.org/downloads/) if needed. On Windows, include the Python launcher.
3. Install the [official Codex CLI](https://developers.openai.com/codex/cli/) if needed. Choose the standalone installer for **macOS/Linux** or **Windows**. Follow OpenAI’s instructions for Terminal on Mac or PowerShell on Windows. Reopen your terminal afterward.
4. Double-click **Start Monday.command** on Mac or **Start Monday.cmd** on Windows. Choose **Sign in with ChatGPT** in the browser. Sign in on OpenAI’s page with your own account. Never put a password or key in the dashboard. Monday uses its own Codex sign-in folder, so you may be asked again even if you use Codex elsewhere.

**Every time** · Open the same shortcut and leave its window open. Look for **LIVE TEST** on the dashboard. If your browser didn’t open automatically, copy the local address printed in that window into a desktop browser. The public website and START.html play samples only.

### One minute to try it

1. Choose **Read aloud** if you want spoken answers. Choose **Talk → Start listening**, allow the microphone and pause after your question. Or choose **Ask Monday** to type.
2. Ask “Compare three studio bookings in minutes. Birch used two hours, Pine three hours and Elm one hour.” A real model answer should show **Live · Codex**. Look for 120, 180 and 60 minutes.
3. Tap **Talk** again and say “Visualize it.” Check the bars. Try “Make the title blue” and “Undo that.” These display commands run locally.
4. Ask “What’s the total in hours?” Expect 6 hours. Try another question while Monday is thinking. Did the screen acknowledge it? Use **Dashboard** or **Close out** to return.

Use invented examples. Only the question and the currently selected answer are supplied as conversation content. A fresh model turn has no earlier conversation unless that answer is still selected. The studio board and **Sample replays** remain fictional.

### Leave feedback

Click **Review** on the board or answer, then click a bar, title or control. Write what you expected and what happened. **Save note** keeps it in this browser. Open **Review → Saved notes** to find it again. The website and the local dashboard have separate storage.

- **Private** · Choose **Download JSON** and send that file privately. Save a copy before clearing browser data, changing browser or leaving private browsing.
- **Public** · **Open GitHub draft** sends that note and its target label to GitHub. Sign in if asked, check the preview and choose **Create**. A numbered issue in [Issues](https://github.com/samuelabraham-eng/monday-hq-handoff/issues) confirms it posted. Saving a local note alone does not notify anyone. Keep names, recordings, account details and logs out of public issues.

### If something goes wrong

| Symptom | What to try |
| --- | --- |
| I only see samples | Use the downloaded shortcut. The public preview has no connection to your computer. |
| Shortcut won’t start | From the extracted folder, open Terminal or PowerShell. On Mac run `python3 -B run.py --live`. On Windows run `py -3 -B run.py --live`. To get to that folder on Mac, type `cd ` with a space, drag in the folder, then press Return. On Windows, right-click inside the folder and choose **Open in Terminal**. |
| Codex is missing | Reopen the terminal and try `codex --version`. Use the current standalone CLI, including a native codex.exe on Windows. |
| Talk is unavailable | Try a current desktop Chrome browser, check microphone permissions or use **Type instead** with your computer’s dictation shortcut. |
| No reply or a sign-in error | Check your connection and Codex access. Close duplicate launchers. Press Ctrl+C, run the sign-out command below, then relaunch. If it still fails, report the on-screen error without logs. |

**To stop**, press Ctrl+C in the launcher window. To sign this copy out on a shared machine, run `python3 -B run.py --logout` in that folder, or `py -3 -B run.py --logout` on Windows. Delete any saved notes separately.

## What leaves your computer

Live questions and the selected answer go to OpenAI using [your ChatGPT plan’s Codex access](https://learn.chatgpt.com/docs/auth). Its access rules and usage limits apply. No API key is needed. [Browser speech recognition](https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition) may process audio online. Monday does not save recordings. Read-aloud uses a local English voice when available.

The source contains a dashboard and reduced Monday modules with synthetic data. It does not connect to anyone else’s machine, inbox, account or private records. This is a push-to-talk test for charts, follow-ups and timing. It does not reproduce a room’s always-on microphone or native wake word.

## Want to try a fix?

No coding experience is required to report a bug. If you already use a coding assistant, open the extracted folder and try this request.

> Read DEVELOPERS.md. Reproduce the blank preview in tests/test_monday.py. Make the smallest change to show complete rows when the summary is empty. Keep unfinished values hidden. Add a test for data arriving in chunks. Run the tests, regenerate the samples with make_samples.py, and tell me how to check it in the browser. Work only in this folder.

Send a patch privately or open a pull request from a fork. [Developer guide](DEVELOPERS.md) · [Third-party notices](NOTICE.md)
