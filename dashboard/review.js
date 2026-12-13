/* Local review notes. The target is always chosen from a fixed vocabulary.
   Never copy page text, input values, URLs or conversation state into a note. */
(() => {
  'use strict';
  const board = document.getElementById('board');
  const key = 'monday-hq-handoff.review.v1';
  const privateMode = () => document.body.classList.contains('privacy');
  const targets = [
    ['#roomResultPrevious','Previous result'], ['#roomResultNext','Next result'],
    ['#roomHistory','Result history'], ['#roomChart .room-chart-row','Chart bar'],
    ['#firstRoomChart .room-chart-row','Preview bar'], ['#roomChart','Chart'],
    ['#firstRoomChart','Preview chart'], ['#artifactTitle','Answer title'],
    ['#artifactSummary','Answer summary'], ['#artifactRows .artifact-item','Answer row'],
    ['#firstRoomRows .artifact-item','Preview row'], ['#firstRoomView','Early answer'],
    ['#artifactView','Answer'], ['#roomQueue','Follow-up queue'], ['#turnActivity','Activity'],
    ['#askInput','Question field'], ['#askBox','Question form'], ['#quick button','Quick action'],
    ['#wakeType','Ask another'], ['#sceneHome','Dashboard button'], ['#scenePrivacy','Privacy'],
    ['.voice-talk','Talk'], ['.voice-read','Read aloud'], ['.voice-stop','Stop audio'],
    ['#wake','Answer workspace'], ['#mAsk','Ask Monday'], ['#mClose','Close out'],
    ['#monday','Monday controls'], ['#startDemo','Compare and chart'],
    ['#alarm','Demo opener'], ['.clockstack','Clock'], ['.brand','Heading'],
    ['#tBookings','Studio bookings'], ['#tNeed','Try Monday'], ['#tSys','Systems'],
    ['#tConn','Connections'], ['[data-case="preview"]','Preview gap'],
    ['[data-case="slow"]','Slow follow-up'], ['[data-case="stall"]','Stuck working'],
    ['#tWorkspaces','Test cases'], ['#tToday','Today'], ['#tAlerts','Alerts'],
    ['#tUpdates','Recent updates'], ['#privBtn','Privacy'], ['#themeBtn','Theme'],
    ['.wb','Status strip'], ['#board','Dashboard']
  ];
  const valid = new Set(targets.map(([,label]) => label));
  const limit = 800;
  let notes = [], temporary = false, picking = false, highlight, opener;
  try {
    const stored = JSON.parse(localStorage.getItem(key) || '[]');
    for (const row of stored) {
      if (valid.has(row?.target) && typeof row.note === 'string' && row.note.trim()) {
        notes.push({target:row.target, ...(Number.isInteger(row.item) && row.item > 0 &&
          row.item <= 99 ? {item:row.item} : {}), note:row.note.slice(0,limit)});
      }
    }
  } catch { temporary = true; }

  function element(tag, text, cls) {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  }
  function button(label, action, cls) {
    const b = element('button', label, cls);
    b.type = 'button';
    b.addEventListener('click', action);
    return b;
  }
  const dialog = element('dialog', '', 'review-dialog');
  dialog.setAttribute('aria-labelledby','review-title');
  document.body.append(dialog);
  const strip = element('aside', '', 'review-strip');
  strip.hidden = true;
  strip.setAttribute('aria-label','Review mode');
  const hint = element('span','Select a detail to review');
  hint.setAttribute('role','status');
  const saved = button('Saved notes', () => showList());
  strip.append(hint, saved, button('Cancel', () => cancel(true)));
  board.prepend(strip);
  const buttons = ['.brand','#scenePrivacy'].map(selector => {
    const b = button('Review', () => {
      if (privateMode()) return;
      if (picking) return cancel(true);
      opener = b;
      picking = true;
      document.body.classList.add('review-picking');
      strip.hidden = false;
      updateCount();
      saved.focus({preventScroll:true});
    }, 'review-start');
    b.setAttribute('aria-pressed','false');
    document.querySelector(selector).before(b);
    return b;
  });
  function updateCount() {
    saved.textContent = 'Saved notes (' + notes.length + ')';
    for (const b of buttons) {
      b.setAttribute('aria-pressed',String(picking));
      b.title = picking ? 'Exit review mode' : 'Select a detail or view saved notes (' + notes.length + ')';
    }
  }
  updateCount();

  function mark(node) {
    if (highlight === node) return;
    highlight?.removeAttribute('data-review-mark');
    highlight = node;
    highlight?.setAttribute('data-review-mark','');
  }
  function cancel(restoreFocus = false) {
    picking = false;
    strip.hidden = true;
    document.body.classList.remove('review-picking');
    updateCount();
    mark(null);
    if (restoreFocus && !privateMode()) opener?.focus({preventScroll:true});
  }
  function identify(source) {
    for (const [selector, target] of targets) {
      const node = source.closest(selector);
      if (!node) continue;
      const group = document.querySelectorAll(selector);
      const item = group.length > 1 ? Array.from(group).indexOf(node) + 1 : 0;
      return {node, pos:item ? {target,item} : {target}};
    }
  }
  function eligible(e) {
    return picking && !privateMode() && e.target instanceof Element &&
      !e.target.closest('.review-start,.review-strip,.review-dialog');
  }
  function showMark(e) {
    if (eligible(e)) mark(identify(e.target)?.node);
  }
  window.addEventListener('pointermove', showMark, true);
  window.addEventListener('focusin', showMark, true);
  window.addEventListener('pointerdown', e => {
    if (!eligible(e)) return;
    e.stopImmediatePropagation();
    e.preventDefault();
    showMark(e);
  }, true);
  window.addEventListener('click', e => {
    if (!eligible(e)) return;
    e.preventDefault();
    e.stopImmediatePropagation();
    const hit = identify(e.target);
    if (!hit) return;
    cancel();
    mark(hit.node);
    editNote(hit.pos);
  }, true);
  window.addEventListener('keydown', e => {
    if (dialog.open) { e.stopPropagation(); return; }
    if (picking && e.key === 'Escape') {
      e.stopImmediatePropagation();
      e.preventDefault();
      cancel(true);
    }
  }, true);
  dialog.addEventListener('close', () => {
    dialog.replaceChildren();
    cancel(true);
  });
  new MutationObserver(() => {
    if (!privateMode()) return;
    if (dialog.open) dialog.close();
    if (picking) cancel();
  }).observe(document.body, {attributes:true, attributeFilter:['class']});

  function persist() {
    if (!temporary) {
      try {
        if (notes.length) localStorage.setItem(key, JSON.stringify(notes));
        else localStorage.removeItem(key);
      } catch { temporary = true; }
    }
    updateCount();
  }
  const name = pos => pos.target + (pos.item ? ' ' + pos.item : '');
  function show(title) {
    if (privateMode()) return;
    if (picking) cancel();
    const top = element('header');
    const heading = element('h2', title);
    heading.id = 'review-title';
    const close = button('Close', () => dialog.close(), 'review-quiet');
    top.append(heading, close);
    const status = element('p', temporary ?
      'Storage unavailable. Download before closing this tab. Older saved copies may remain.' :
      'Saved in this browser only. Use sample details.', temporary ? 'review-warning' : '');
    status.setAttribute('role','status');
    dialog.replaceChildren(top,status);
    if (!dialog.open) dialog.showModal();
    dialog.scrollTop = 0;
  }
  function editNote(pos, index = -1) {
    show('Review note');
    const label = element('label',name(pos));
    label.htmlFor = 'review-comment';
    const field = element('textarea');
    field.id = 'review-comment';
    field.placeholder = 'What should change here?';
    field.maxLength = limit;
    field.value = pos.note || '';
    field.autocomplete = 'off';
    field.spellcheck = false;
    const actions = element('div','','review-actions');
    const save = button(index < 0 ? 'Save note' : 'Save changes', () => {
      const note = field.value.trim();
      if (!note || privateMode()) return;
      if (index < 0) notes.unshift({...pos,note});
      else notes[index] = {...pos,note};
      persist();
      showList('Note saved');
    }, 'review-primary');
    field.addEventListener('input', () => save.disabled = !field.value.trim());
    save.disabled = !field.value.trim();
    actions.append(button('Saved notes (' + notes.length + ')', () => showList()),save);
    dialog.append(label, field, actions);
    field.focus();
  }
  function download() {
    const url = URL.createObjectURL(new Blob([JSON.stringify(notes, null, 2)], {type:'application/json'}));
    const link = element('a');
    link.download = 'monday-review.json';
    link.href = url;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
  }
  function draft(row) {
    if (privateMode()) return;
    const url = new URL('https://github.com/samuelabraham-eng/monday-hq-handoff/issues/new');
    url.searchParams.set('title','Review · ' + name(row));
    url.searchParams.set('body', row.note);
    window.open(url.href, '_blank','noopener,noreferrer');
  }
  function showList(title = 'Saved notes') {
    show(title);
    dialog.querySelector('header button').focus();
    mark(null);
    if (!notes.length) {
      dialog.append(element('p','Select Review, then choose a detail to leave a note.'));
      return;
    }
    const downloadButton = button('Download JSON',download,'review-primary');
    dialog.append(downloadButton, element('p',
      'Opening a draft sends that target and note to GitHub. It becomes public only if you click Create on GitHub.',
      'review-disclosure'));
    notes.forEach((row,index) => {
      const section = element('section');
      const actions = element('div','','review-actions');
      const remove = button('Delete', () => {
        if (remove.textContent !== 'Confirm delete') {
          remove.textContent = 'Confirm delete';
          return;
        }
        notes.splice(index,1);
        persist();
        showList('Note removed');
      }, 'review-quiet');
      actions.append(button('Edit',() => editNote(row,index)),remove,
                     button('Open GitHub draft',() => draft(row),'review-draft'));
      section.append(element('h3',name(row)),element('p',row.note,'review-text'),actions);
      dialog.append(section);
    });
  }
})();
