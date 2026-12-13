# Visual runtime sources

`refreshRoomList` in `codex-room.js` adapts the change check and targeted refresh from MagicMirror². The upstream code checks a module's current markup before updating its content. HQ TV checks the rendered row with `isEqualNode`, retains equivalent nodes, and replaces only a changed row. The socket's existing `panel` dispatch identifies which room surface should update. [MagicMirror² `js/main.js`](https://github.com/MagicMirrorOrg/MagicMirror/blob/f138f5b690ceab6450f55c852ac81d268363f563/js/main.js#L173-L221).

Open WebUI's previous, next and version count controls informed HQ TV's controls. HQ TV implements its own controls in `TV14-board.html` and `codex-room.js` with daemon-owned history and the existing native voice command path. [Open WebUI `Artifacts.svelte`](https://github.com/open-webui/open-webui/blob/f8e9e6cef585b4bb83029d717ac4bef47ddb2a28/src/lib/components/chat/Artifacts.svelte#L98-L122).

## MagicMirror² MIT license

Copyright © 2016-2026 Michael Teeuw

Permission is hereby granted, free of charge, to any person
obtaining a copy of this software and associated documentation
files (the “Software”), to deal in the Software without
restriction, including without limitation the rights to use,
copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the
Software is furnished to do so, subject to the following
conditions:

The above copyright notice and this permission notice shall be
included in all copies or substantial portions of the Software.

The software is provided “as is”, without warranty of any kind,
express or implied, including but not limited to the warranties of
merchantability, fitness for a particular purpose and noninfringement.
In no event shall the authors or copyright holders be liable for any
claim, damages or other liability, whether in an action of contract,
tort or otherwise, arising from, out of or in connection with the
software or the use or other dealings in the software.
