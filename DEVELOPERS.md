# How the demo works

Monday takes a spoken or typed question, shows an early answer on a TV, then updates it as more information arrives. “Visualize it” should use the result I am looking at, including an older result selected with the arrows. “Make it bigger” and “Make the title blue” should change that display immediately without rewriting the answer.

**What I’ve seen in the room** · Sometimes the TV stays on Working, misses a follow-up during a slow answer, or replaces an answer with text describing the requested edit. Some isolated checks have worked since then. The live cause is still open. This kit starts at typed text and simulated events. It cannot test microphone pickup, speech recognition, the native app, model latency or reconnects.

## Optional local Python mode

You only need this mode to change the parser or try your own numbers. No packages, sign-in, API keys or setup files required.

1. Extract the ZIP. Find the folder containing `run.py`.
2. **Mac** · Open Terminal. Type `cd ` with a trailing space, drag the folder into Terminal and press Return. Check `python3 --version`. If your newer Python is named `python3.12`, use that name throughout.
3. **Windows** · In the extracted folder, click the File Explorer address bar, type `cmd` and press Enter. Check `py -3 --version`. Substitute `py -3` for `python3` in the commands below.
4. Use Python 3.10 or newer. If it is missing, you can keep using the sample buttons in START.html. To start the local demo run this command.

```sh
python3 -B run.py
```

Open the printed loopback URL. Stop with Ctrl+C. Reload the browser after JS or CSS edits. Restart the server after Python edits.

1. Choose **Compare & chart** then **Visualize it**. Verify North 12, South 8, West 16 hours. Use **Blue title**, **Larger title**, then **Undo** twice. The title should revert in two steps without changing the bars.
2. Choose **Ask another** and type `Graph apples ten, oranges twenty and pears eight`. The bars should be 10, 20 and 8. Go back to Studio hours with the left arrow. **Visualize it** should still use hours.
3. Try **Close out** during a slow answer. A late event should never reopen it. **Privacy** clears the demo history. Refresh to reset all state.

## Where help would be useful

| Priority | How to reproduce | What a good fix would do |
| --- | --- | --- |
| 1. Preview gap, reproduced in the parser | **Preview gap** feeds a comparison with an empty summary into `ScreenStream.feed`. The stream returns no preview. The same card produces a final chart. The four-second wait is artificial. | Render completed rows early without inventing data, showing partial fields or dropping a better first view. Cover split chunks and blank summaries. |
| 2. Pending state, simulated event loss | **Stuck working** injects a transcript, a working panel, then idle without a terminal answer. The TV remains pending until **Close out**. | Offer a useful stalled state with cancel or retry. Do not treat every idle signal as completion. Prove a canceled turn stays closed. |
| 3. Follow-ups, simulated timing | **Slow follow-up** queues “Visualize it” during a comparison. This shows the intended behavior. Run the transcript diagnostic below to check a different failure boundary. | Keep the first answer until a replacement is usable. Apply each request once to the intended result. Preserve explicit close, undo and privacy. |

```sh
python3 -B -m unittest discover -s tests -v
python3 -B -m diagnostics.busy
```

Baseline is 19 passes and one expected failure. Start with `LiveCards.test_empty_summary_should_still_stream_valid_rows` in `tests/test_monday.py`. Remove its expected-failure decorator when fixed. Run `python3 -B make_samples.py` to refresh file-mode fixtures after Python changes.

The reduced busy filter accepts “Undo that” in an open conversation and ignores it after expiry. “Hey Monday, undo that” passes both. These are simulated states, separate from the keyboard flow. Check the tradeoff with background speech before broadening the filter.

## Code map

| Area | Entry points |
| --- | --- |
| Question to card | `monday/room_first_view.py` parses values. `room_visual.py` checks units, builds chart points and contains the passive HTML renderer. Avoid plotting identifiers, dates or mixed units. |
| Streaming | `monday/room_stream.py` reads completed fields. Compare its validation with `visual-answer.schema.json` and `Card.from_panel`. `run.py → preview_gap()` supplies the fixture. |
| Selection and edits | `room_surface.py`, `room_style.py` and the extracted `router.py` interpret display commands. `room_history.py` holds the original history logic for tests. `diagnostics/busy.py` isolates the generic transcript gate. |
| TV rendering | `dashboard/TV14-board.html` and `board.css` contain the layout. In `board.js` follow `beginQuestion`, `receiveRoomFollowup`, `setMonday` and `finishRoomWait`. In `codex-room.js` follow `showCodexRoom`, `paintRoomChart`, `reportRoomSurface` and `applyRoomTransform`. |
| Demo only | `monday/demo.py` and `run.py` replace the live services. `dashboard/demo.js` simulates transport, queue, history and timing. `samples.js` contains generated examples. `demo.css` styles the demo controls. |

The TV and Monday modules are trimmed source extracts. The demo intentionally shows comparisons as rows first. The full app can chart them immediately or retain a local first view while streaming. This is why the parser mismatch alone cannot explain the live symptoms.

The adapter only serves the listed dashboard assets and handles `POST /respond` locally with the supplied text, visible surface and selected card. The hosted and downloaded browser versions use precomputed answers. Both modes omit the original repositories, user records, histories, recordings, private prompts, account connections, device access and native actions. The clock uses the viewing device. Use invented examples only.

## Send back

Open a pull request from a fork or privately send a patch. Include one failing example, the expected result and the test output. A screenshot using the demo numbers is helpful. Mention whether the change affects the extracted logic or only the simulation. Please avoid sending environment files, logs or credentials. Third-party notices are in [NOTICE.md](NOTICE.md).
