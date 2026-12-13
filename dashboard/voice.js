// Only the live page loads this file. One user gesture starts one question.
// No recording, storage, wake word, automatic restart or direct network requests.
window.initMondayVoice = function initMondayVoice() {
  'use strict';
  if (window.mondayVoice) return window.mondayVoice;

  const byId = id => document.getElementById(id);
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  const synth = window.speechSynthesis;
  // Browsers may fill the local voice list asynchronously after first access.
  synth?.getVoices();
  const privateMode = () => document.body.classList.contains('privacy');
  const dictation = 'Choose Type instead. Use your keyboard mic or computer’s Dictation shortcut in the text box, then press Ask.';
  let mic = null, micTimer, captionTimer, speaking = null;
  let introduced = false, readAloud = false;

  const dialog = document.createElement('dialog');
  dialog.id = 'voiceDialog';
  dialog.setAttribute('aria-labelledby', 'voiceHeading');
  dialog.setAttribute('aria-describedby', 'voiceHelp');
  dialog.innerHTML = `
    <div class="voice-kicker">Monday · Voice</div>
    <h2 id="voiceHeading" role="status"></h2>
    <p id="voiceHelp"></p>
    <p id="voiceWords" dir="auto"></p>
    <div class="voice-choices">
      <button type="button" id="voiceStart">Start listening</button>
      <button type="button" id="voiceType">Type instead</button>
      <button type="button" id="voiceCancel">Cancel</button>
    </div>`;
  document.body.append(dialog);
  const start = byId('voiceStart'), type = byId('voiceType'), cancel = byId('voiceCancel');
  const controls = [], captions = [];

  function caption(text = '') {
    clearTimeout(captionTimer);
    for (const node of captions) node.textContent = text;
    if (text) captionTimer = setTimeout(() => caption(), 9000);
  }

  function paintAudio() {
    for (const {read, stop} of controls) {
      read.setAttribute('aria-pressed', String(readAloud));
      read.hidden = !!speaking || !synth || !window.SpeechSynthesisUtterance;
      stop.hidden = !speaking;
    }
  }

  function stopAudio() {
    if (!speaking) return;
    speaking = null;
    synth.cancel();
    paintAudio();
  }

  function spokenText(panel) {
    if (typeof panel === 'string') return panel;
    const card = panel?.card || panel;
    const chart = panel?.chart || card?.chart;
    const rows = (chart?.points || card?.rows || []).slice(0, 3).map(row =>
      [row.label, Number.isFinite(row.value) ? [row.value, chart?.unit].join(' ') : row.detail].filter(Boolean).join(', '));
    return [card?.title, card?.summary || card?.text || rows.join('. ')].filter(Boolean).join('. ');
  }

  function speak(panel) {
    stopAudio();
    if (!readAloud || !synth || dialog.open || privateMode() || document.hidden) return;
    const text = spokenText(panel).trim();
    if (!text) return;
    const voice = synth.getVoices().find(v => v.localService && /^en\b/i.test(v.lang));
    if (!voice) {
      readAloud = false;
      paintAudio();
      caption('No English voice is available on this device. You can still read the answer.');
      return;
    }
    const line = new SpeechSynthesisUtterance(text.length > 225 ? text.slice(0, 220).replace(/\s+\S*$/, '') + '…' : text);
    line.voice = voice;
    line.lang = voice.lang;
    speaking = line;
    paintAudio();
    line.onend = line.onerror = event => {
      if (speaking !== line) return;
      speaking = null;
      paintAudio();
      if (event.type === 'error') caption('Couldn’t read this aloud. The answer is on screen.');
    };
    try { synth.speak(line); } catch { line.onerror({type:'error'}); }
  }

  function endCapture() {
    clearTimeout(micTimer);
    const active = mic;
    // Invalidate pending callbacks before aborting, including late final results.
    mic = null;
    if (active) {
      try { active.abort(); } catch { /* The browser may already have ended capture. */ }
    }
    byId('voiceWords').textContent = '';
  }

  function stop() {
    endCapture();
    stopAudio();
    caption();
    if (dialog.open) dialog.close();
  }

  function prompt(title, help, buttonText) {
    byId('voiceHeading').textContent = title;
    byId('voiceHelp').textContent = help;
    start.hidden = !buttonText;
    if (buttonText) start.textContent = buttonText;
    if (!dialog.open) dialog.showModal();
    (buttonText ? start : mic ? cancel : type).focus();
  }

  function fallback(reason) {
    endCapture();
    const blocked = ['not-allowed', 'service-not-allowed'].includes(reason);
    const title = blocked ? 'Microphone blocked' : reason === 'no-speech' ? 'No speech detected' : 'Voice unavailable';
    const tip = blocked ? 'Allow microphone access for this page to try again. ' : '';
    prompt(title, tip + dictation, Recognition ? 'Try again' : '');
  }

  function listen() {
    if (mic || privateMode() || document.hidden) return;
    if (!Recognition) { fallback('unsupported'); return; }
    try {
      const turn = new Recognition();
      mic = turn;
      turn.lang = 'en-US';
      turn.continuous = false;
      turn.interimResults = true;
      turn.maxAlternatives = 1;
      turn.onstart = () => {
        if (turn !== mic) return;
        introduced = true;
        prompt('Listening…', 'Ask one question. Pause to send it or cancel to discard it.');
      };
      turn.onresult = event => {
        if (turn !== mic || privateMode() || document.hidden) return;
        const parts = Array.from(event.results);
        const words = parts.map(part => part[0].transcript.trim()).join(' ').trim();
        byId('voiceWords').textContent = words;
        if (!words || !parts.every(part => part.isFinal)) return;
        if (words.length > byId('askInput').maxLength) {
          endCapture();
          prompt('Question too long', 'Try a shorter question or choose Type instead.', 'Try again');
          return;
        }
        endCapture();
        dialog.close();
        sendQuestion(words);
        caption('You said “' + words + '”');
      };
      turn.onerror = event => { if (turn === mic) fallback(event.error); };
      turn.onend = () => { if (turn === mic) fallback('no-speech'); };
      prompt('Starting microphone…', 'Allow microphone access if your browser asks.');
      micTimer = setTimeout(() => { if (turn === mic) fallback('no-speech'); }, 30000);
      turn.start();
    } catch { fallback('unavailable'); }
  }

  function talk() {
    if (privateMode()) return;
    stopAudio();
    caption();
    if (!Recognition) fallback('unsupported');
    else if (introduced) listen();
    else prompt('Ask by voice', 'Pause to send one question to Monday. Your browser may send audio to its speech provider. Monday doesn’t save recordings.', 'Start listening');
  }

  start.onclick = listen;
  cancel.onclick = stop;
  dialog.oncancel = event => { event.preventDefault(); stop(); };
  type.onclick = () => {
    stop();
    if (byId('askBox').hidden) openComposer();
    byId('askInput').focus();
  };

  for (const anchor of [byId('mAsk'), byId('wakeType')]) {
    const group = document.createElement('div');
    group.className = 'voice-actions';
    group.innerHTML = `
      <button type="button" class="voice-talk" aria-haspopup="dialog" aria-controls="voiceDialog">
        <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true">
          <rect x="7" y="1.5" width="6" height="11" rx="3"/>
          <path d="M4 8.5v1a6 6 0 0 0 12 0v-1M10 15.5V19"/>
        </svg>Talk</button>
      <button type="button" class="voice-read" aria-pressed="false">Read aloud</button>
      <button type="button" class="voice-stop" hidden>Stop audio</button>`;
    const [trigger, read, stopButton] = group.querySelectorAll('button');
    controls.push({read, stop:stopButton});
    trigger.onclick = talk;
    read.onclick = () => {
      readAloud = !readAloud;
      paintAudio();
      if (!readAloud) return;
      if (!byId('artifactView').hidden) {
        const details = byId('artifactSummary').textContent || Array.from(
          document.querySelectorAll('#roomChart li, #artifactRows li')).slice(0,3)
          .map(row => row.innerText.trim().replace(/\s+/g, ' ')).join('. ');
        speak({title:byId('artifactTitle').textContent,summary:details});
      } else caption('Monday will read new answers aloud.');
    };
    stopButton.onclick = () => { stopAudio(); read.focus(); };
    const status = document.createElement('p');
    status.className = 'voice-caption';
    status.setAttribute('role', 'status');
    captions.push(status);
    if (anchor.id === 'mAsk') byId('mClose').before(status);
    else anchor.parentNode.before(status);
    anchor.before(group);
  }
  paintAudio();
  document.body.classList.add('with-voice');
  document.addEventListener('visibilitychange', () => { if (document.hidden) stop(); });
  window.addEventListener('pagehide', stop);
  byId('privBtn').addEventListener('click', stop);
  byId('askBox').addEventListener('submit', stopAudio);
  document.querySelectorAll('[data-ask],[data-case],#roomResultPrevious,#roomResultNext')
    .forEach(button => button.addEventListener('click', stopAudio));
  window.mondayVoice = {speak, stop};
  return window.mondayVoice;
};
