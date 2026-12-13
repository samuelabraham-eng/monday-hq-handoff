'use strict';
var $ = function (id) { return document.getElementById(id); };

function paintClockTime(d) {
  var h = d.getHours(), m = d.getMinutes();
  var digits = (h % 12 || 12) + ':' + (m < 10 ? '0' + m : m);
  var period = h < 12 ? 'am' : 'pm';
  $('time').textContent = digits;
  $('mer').textContent = period;
  if (!$('roomCompanion').hidden) {
    $('companionClockDigits').textContent = digits;
    $('companionClockPeriod').textContent = period.toUpperCase();
  }
  if ($('roomClockDigits')) {
    $('roomClockDigits').textContent = digits;
    $('roomClockPeriod').textContent = period.toUpperCase();
  }
}
function clock() {
  var d = new Date();
  paintClockTime(d);
  $('date').textContent = d.toLocaleDateString('en-US',
    { weekday: 'long', month: 'long', day: 'numeric' }).toLowerCase();
}
clock();
setInterval(clock, 1000);
var CONN_BAD = ['needs_sign_in', 'needs_approval', 'broken', 'offline'];
var CONN_WARN = ['stale', 'unknown'];
var SYS_DOWN = ['down', 'offline', 'broken'];

function shortAge(sec) {
  if (sec === null || sec === undefined) return 'never';
  if (sec < 90) return 'just now';
  if (sec < 3600) return Math.floor(sec / 60) + 'm ago';
  if (sec < 86400) return Math.floor(sec / 3600) + 'h ago';
  return Math.floor(sec / 86400) + 'd ago';
}

function renderConnections(c) {
  var tile = $('tConn');
  if (!c || !c.rows || !c.rows.length) {
    tile.className = 't';
    $('connBig').textContent = 'Unchecked';
    $('connSub').textContent = (c && c.headline) || 'probe has not run';
    return null;
  }
  tile.dataset.lastSeen = String(Date.now());
  var bad = c.rows.filter(function (r) { return CONN_BAD.indexOf(r.state) >= 0; });
  var warn = c.rows.filter(function (r) { return CONN_WARN.indexOf(r.state) >= 0; });
  var live = c.rows.filter(function (r) { return r.state === 'live'; });

  tile.className = 't' + (bad.length ? ' hot' : '');
  $('connBig').textContent = bad.length
    ? String(bad.length) + ' need you'
    : String(live.length) + ' feeds';
  $('connSub').textContent = (warn.length
    ? warn.length + ' unproven'
    : (bad.length ? live.length + ' still live' : 'Sample data'))
    + ' · checked ' + shortAge(c.age_s);
  return bad.length ? bad[0] : null;
}
var lastNeedInputs = null;
var pendingInquiryCount = null;

function renderNeedsYou(worstConn, systems, today) {
  var tile = $('tNeed'), lab = $('needLab'), mid = $('needMid'), sub = $('needSub');
  var down = (systems || []).filter(function (s) { return SYS_DOWN.indexOf(s.state) >= 0; });
  var att = (systems || []).filter(function (s) { return s.state === 'attention'; });

  tile.className = 't w2 gold';
  var host = down.find(function (s) { return s.name === 'power' || s.name === 'disk'; });
  if (host) {
    tile.className = 't w2 host-action';
    var battery = host.name === 'power' && /on battery/i.test(host.detail || '');
    lab.textContent = battery ? 'TV POWER' : 'TV MAC';
    mid.textContent = battery ? 'Plug in the MacBook' :
      (host.name === 'disk' ? 'Free up space on the MacBook' : 'Check the MacBook power');
    var percent = battery && (host.detail || '').match(/(\d{1,3})%/);
    sub.textContent = percent ? 'Battery at ' + percent[1] + '%.' : host.detail || '';
    return;
  }
  if (worstConn) {
    lab.textContent = 'NEEDS YOU';
    mid.textContent = worstConn.headline || (worstConn.label + ' needs you');
    sub.textContent = worstConn.action || 'sign back in so this stops guessing';
    return;
  }
  if (pendingInquiryCount > 0) {
    lab.textContent = 'TRY MONDAY';
    mid.textContent = 'Compare studio hours';
    sub.textContent = 'Tap here, then select Visualize it.';
    return;
  }
  lab.textContent = 'STUDIO';
  mid.textContent = 'All caught up';
  sub.textContent = 'Sample data';
}
function renderSystems(systems, connections) {
  var g = $('sysGrid');
  g.innerHTML = '';
  var missing = [];
  (systems || []).forEach(function (s) {
    if (s.state === 'unknown' && s.detail === 'not reported') {
      missing.push((s.name || '').replace(/_/g, ' '));
      return;
    }
    var d = document.createElement('div');
    d.className = 'sysrow ' + (s.state || 'unknown');
    d.appendChild(Object.assign(document.createElement('span'), { className: 'd' }));
    var n = document.createElement('span');
    n.className = 'n';
    n.textContent = (s.name || '').replace(/_/g, ' ');
    n.title = s.detail || '';
    d.appendChild(n);
    var sd = document.createElement('span');
    sd.className = 'sd';
    sd.textContent = s.detail || '';
    sd.title = s.detail || '';
    d.appendChild(sd);
    g.appendChild(d);
  });
  $('sysMissing').hidden = missing.length === 0;
  $('sysMissingCount').textContent = missing.length + (missing.length === 1 ? ' system' : ' systems') + ' not reporting';
  $('sysMissingNames').textContent = missing.join(', ');
  if (!g.children.length) {
    g.innerHTML = '<div class="sysrow"><span class="d"></span><span class="n">no systems reported</span></div>';
  }
}
function tileRow(parent, main, side, cls) {
  var r = document.createElement('div');
  r.className = 'row' + (cls ? ' ' + cls : '');
  var m = document.createElement('span');
  m.className = 'nm'; m.textContent = main; m.title = main;
  r.appendChild(m);
  if (side) {
    var s = document.createElement('span');
    s.className = 'st' + (side === 'overdue' || side === 'today' ? ' warn' : '');
    s.textContent = side;
    r.appendChild(s);
  }
  parent.appendChild(r);
  return r;
}
function renderToday(items) {
  $('todayRows').replaceChildren();
  items.forEach(row => tileRow($('todayRows'),row[0],row[1]));
}
function renderAlerts(alerts) {
  var el = $('alertRows');
  el.innerHTML = '';
  if (!alerts || !alerts.length) {
    tileRow(el, 'no alerts reported', '', 'dim');
    return;
  }
  alerts.slice(0, 4).forEach(function (a) {
    var r = tileRow(el, a.text || '', a.side || '', a.severity === 'history' ? 'wrap dim' : 'wrap');
    if (a.severity === 'critical') r.querySelector('.nm').style.color = 'var(--alert)';
  });
}
function renderLanes(lanes) {
  var el = $('wbItems');
  el.innerHTML = '';
  if (!lanes || !lanes.length) {
    el.innerHTML = '<i>no active work reported</i>';
    return;
  }
  lanes.slice(0, 3).forEach(function (l) {
    var i = document.createElement('i');
    var b = document.createElement('b');
    b.textContent = (l.machine || 'unknown').toLowerCase() + ' ';
    i.appendChild(b);
    i.appendChild(document.createTextNode(l.note || ''));
    i.title = (l.machine || '') + ': ' + (l.note || '');
    el.appendChild(i);
  });
}

var updateRevision;
function renderUpdates(updates) {
  var entries = updates.slice(0, 4);
  var list = $('updateList');
  // Keep the reader's scroll position when the board polls between updates.
  var key = JSON.stringify(entries);
  if (updateRevision === key) return;
  updateRevision = key;
  list.replaceChildren();
  entries.forEach(function (entry) {
    var item = document.createElement('article'), heading = document.createElement('h3');
    var stamp = document.createElement('time'), note = document.createElement('p');
    var date = String(entry.time || '');
    heading.textContent = entry.project;
    stamp.textContent = date.slice(5, 16).replace('T', ' ');
    stamp.dateTime = date.replace(' ', 'T');
    note.textContent = entry.note;
    heading.appendChild(stamp);
    item.append(heading, note);
    list.appendChild(item);
  });
}

function renderBoard(d) {
  var worstConn = renderConnections(d.connections);
  renderSystems(d.systems, d.connections);
  renderUpdates(d.updates);
  lastNeedInputs = [worstConn, d.systems, d.today];
  renderNeedsYou(...lastNeedInputs);
  renderToday(d.today);
  renderAlerts(d.alerts);
  renderLanes(d.lanes);
  $('stamp').textContent = 'sample demo';
}
var clearRoomHistoryOnConnect = false;
$('privBtn').addEventListener('click', function () {
  var on = document.body.classList.toggle('privacy');
  this.classList.toggle('on', on);
  this.textContent = on ? 'privacy on' : 'privacy';
  if (on && isDemoRoom()) clearRoomHistoryOnConnect = !sendMonday({type:'clear_room_history'});
});
var THEMES = ['noir', 'espresso', 'clay'];
$('themeBtn').addEventListener('click', function () {
  var cur = document.documentElement.dataset.theme || 'noir';
  var next = THEMES[(THEMES.indexOf(cur) + 1) % THEMES.length];
  document.documentElement.dataset.theme = next;
  this.textContent = 'theme: ' + next;
});
function shootTime(shoot) {
  var date = new Date(shoot.date + 'T' + shoot.start + ':00Z');
  if (Number.isNaN(date.getTime())) return 'See studio for time';
  var day = date.toLocaleDateString('en-US', {month:'short', day:'numeric', timeZone:'UTC'});
  var time = date.toLocaleTimeString('en-US', {hour:'numeric', minute:'2-digit', timeZone:'UTC'});
  return day + ' · ' + time + ' ET';
}

function studioStamp(iso) {
  var date = new Date(iso);
  if (!iso || Number.isNaN(date.getTime())) return '';
  return date.toLocaleString('en-US', {month:'short', day:'numeric', hour:'numeric',
    minute:'2-digit', timeZone:'America/New_York'}) + ' ET';
}

function renderBookings(data) {
  var valid = data && data.state === 'live' && studioStamp(data.checkedAt)
    && Number.isInteger(data.newCount) && data.newCount >= 0
    && Number.isInteger(data.upcomingCount) && data.upcomingCount >= 0
    && Array.isArray(data.inquiries) && Array.isArray(data.shoots);
  var state = valid ? 'live' : data && data.state === 'stale' ? 'stale' : 'unavailable';
  pendingInquiryCount = valid ? data.newCount : null;
  if (lastNeedInputs) renderNeedsYou(...lastNeedInputs);
  $('tBookings').dataset.state = state;
  $('bookingSummary').hidden = !valid;
  $('bookingProblem').hidden = Boolean(valid);
  if (!valid) {
    var last = data && studioStamp(data.checkedAt);
    $('bookingProblem').textContent = state === 'stale' ? 'Studio update delayed' : 'Studio feed unavailable';
    $('bookingStamp').textContent = last ? 'Last verified ' + last : 'Open the studio to check bookings.';
    return;
  }

  var inquiry = data.inquiries[0];
  $('bookingInquiries').textContent = data.newCount ? data.newCount + ' to reply to' : 'All caught up';
  $('bookingLatest').textContent = inquiry ? 'Latest · ' + (inquiry.projectType || 'Project inquiry') : '';
  var shoot = data.shoots[0];
  $('bookingShoot').textContent = shoot ? shootTime(shoot) : data.upcomingCount ? 'See studio for details' : 'None scheduled';
  var more = data.upcomingCount > 1 ? ' · +' + (data.upcomingCount - 1) + ' more' : '';
  $('bookingTitle').textContent = shoot ? (shoot.title || 'Confirmed shoot') + more : '';
  $('bookingPrivate').textContent = data.upcomingCount ? data.upcomingCount + ' confirmed' : 'None scheduled';
  $('bookingStamp').textContent = 'Sample bookings';
}
var ws = null;
var hideTimer = null, hideDeadline = 0, suppressVeilUntil = 0;
var awaitingDashboardDismiss = false, reopenedAfterClose = false;
var micAvailable = null, micDisabled = false, mutedUntil = 0, composing = false, turnState = 'idle';
var returnFocus = null, browsingSaved = false, shownArtifact = null, stepContext = null;
var KIND_NAMES = {checklist:'Checklist', comparison:'Comparison', outline:'Outline', answer:'Answer'};
var LABEL = { idle: 'ready', listening: 'listening', thinking: 'thinking', speaking: 'speaking', connecting: 'voice' };

function roomText(value, limit = 1000) {
  return typeof value === 'string' ? value.trim().slice(0, limit) : '';
}

// The replay has no native bridge or secret. The demo API handles only display actions.
function isDemoRoom() { return true; }
function sendMonday(message) {
  try {
    if (ws && ws.readyState === 1) { ws.send(JSON.stringify(message)); return true; }
  } catch (e) {}
  return false;
}

function clearAnswer() {
  keepFollowupAnswer = false;
  if (typeof roomSelectionVersion === 'number') roomSelectionVersion++;
  if (typeof clearRoomDisplayEdits === 'function') clearRoomDisplayEdits();
  for (const id of ['artifactView','firstRoomView','wReply']) delete $(id).dataset.roomPublic;
  delete $('wReply').dataset.surfaceLabel;
  if (typeof resetCodexRoom === 'function') resetCodexRoom();
  $('wHeard').textContent = 'go ahead';
  $('wHeard').className = 'heard dim';
  $('wReply').textContent = '';
  $('artifactView').hidden = true;
  shownArtifact = null;
  ['artifactKind','artifactCount','artifactTitle','artifactSummary','artifactRows'].forEach(function (id) {
    $(id).replaceChildren();
  });
  $('wake').classList.remove('has-reply','has-artifact');
  $('answerBody').scrollTop = 0;
  hideDeadline = 0;
}

function displayWake() {
  if (!document.body.classList.contains('in-scene')) document.body.classList.add('in-scene');
  $('boardDeck').querySelector('.grid').inert = true;
  $('boardDeck').querySelector('.wb').inert = true;
  $('board').querySelector('.scene-controls').hidden = false;
  $('scenePrivacy').setAttribute('aria-pressed', String(document.body.classList.contains('privacy')));
  $('monday').inert = true;
  if (!$('veil').classList.contains('show')) returnFocus = document.activeElement;
  $('veil').inert = false;
  $('veil').setAttribute('aria-hidden', 'false');
  $('veil').classList.add('show');
}

function hideWake() {
  roomQueueNotice = roomMessageReceipt = '';
  if (typeof paintCodexSettings === 'function') paintCodexSettings('nextRoomSettings',null);
  roomQueuedRequests = [];
  roomUpdate = null;
  clearTimeout(roomLocalNoticeTimer);
  finishRoomWait();
  questionText = '';
  document.body.classList.remove('in-scene');
  delete document.body.dataset.scene;
  $('boardDeck').querySelector('.grid').inert = false;
  $('boardDeck').querySelector('.wb').inert = false;
  $('board').querySelector('.scene-controls').hidden = true;
  $('monday').inert = false;
  roomPhase = '';
  clearTimeout(hideTimer);
  stepContext = null;
  if ($('veil').contains(document.activeElement) || document.activeElement === $('sceneHome') || document.activeElement === $('scenePrivacy')) {
    var target = returnFocus && returnFocus !== document.body ? returnFocus : $('mAsk');
    target.focus({preventScroll:true});
  }
  $('veil').classList.remove('show');
  $('veil').inert = true;
  $('veil').setAttribute('aria-hidden', 'true');
  closeComposer();
  browsingSaved = false;
  clearAnswer();
  paintStatus();
}

function closeWake() {
  var fromProgress = document.activeElement === $('mClose');
  if (roomUpdate?.id) dismissedRoomUpdateId = roomUpdate.id;
  ignoreSceneResult = true;
  suppressVeilUntil = Date.now() + 1500;
  hideWake();
  if (fromProgress) $('mAsk').focus({preventScroll:true});
  awaitingDashboardDismiss = sendMonday({ type: 'cancel' });
  reopenedAfterClose = false;
}

function openComposer() {
  if (roomUpdate?.running) return;
  reopenedAfterClose = awaitingDashboardDismiss;
  var followingUp = answerPending || roomPhase === 'waiting';
  var alongside = followingUp || hasRoomAnswer();
  if (!alongside && !hasRoomAnswer()) document.body.dataset.scene = 'compose';
  clearTimeout(hideTimer);
  composing = true; browsingSaved = false;
  $('wake').classList.add('composing');
  $('wake').classList.toggle('asking-alongside',alongside);
  $('askLabel').textContent = followingUp ? 'ask a follow-up' : 'ask Monday';
  $('closeComposer').hidden = !alongside;
  $('askBox').hidden = false;
  $('askNotice').textContent = ws && ws.readyState === 1 ? '' : 'Monday is offline. Reconnecting…';
  $('wState').textContent = 'keyboard';
  $('wakeHint').textContent = alongside ? 'Escape closes the follow-up.' : 'Press Escape to return to the board.';
  displayWake();
  paintStatus();
  $('askInput').focus({preventScroll:true});
}

function closeComposer() {
  if ($('wake').classList.contains('asking-alongside')) $('wakeHint').textContent = 'Press Escape to return to the board.';
  composing = false;
  $('askBox').hidden = true;
  $('askInput').value = '';
  $('wake').classList.remove('composing','asking-alongside');
}

function sendQuestion(text) {
  var question = text.trim();
  if (!question) { $('askInput').focus(); return; }
  var utterance = /^(hey +)?monday\b/i.test(question) ? question : 'Hey Monday, ' + question;
  if (!sendMonday({type:'simulate', utterance:utterance})) {
    if (!composing) openComposer();
    $('askNotice').textContent = 'Monday is offline. Try again when it reconnects.';
    return;
  }
  reopenedAfterClose = awaitingDashboardDismiss;
  ignoreSceneResult = false;
  suppressVeilUntil = 0;
  var followup = answerPending || roomPhase === 'waiting';
  closeComposer();
  browsingSaved = false;
  if (followup) {
    roomLocalNotice = 'Follow-up sent';
    paintStatus(); $('wakeType').focus({preventScroll:true}); return;
  }
  if (!hasRoomAnswer()) hideWake();
  beginQuestion(question);
  if (answerPending && !$('veil').classList.contains('show')) $('mClose').focus({preventScroll:true});
}

$('sceneHome').addEventListener('click', closeWake);
$('mClose').addEventListener('click', closeWake);
$('scenePrivacy').addEventListener('click', function () {
  $('privBtn').click();
  this.setAttribute('aria-pressed', String(document.body.classList.contains('privacy')));
});
$('wakeClose').addEventListener('click', closeWake);
$('mAsk').addEventListener('click', openComposer);
$('wakeType').addEventListener('click', openComposer);
$('closeComposer').addEventListener('click', function () {
  closeComposer(); paintStatus(); $('wakeType').focus({preventScroll:true});
});
$('askBox').addEventListener('submit', function (e) { e.preventDefault(); sendQuestion($('askInput').value); });
document.addEventListener('keydown', function (e) {
  if (e.key === 'Tab') delete $('answerBody').dataset.voiceFocus;
  if (e.key === 'Escape' && answerPending && !$('veil').classList.contains('show')) {
    e.preventDefault(); closeWake(); return;
  }
  if ($('veil').classList.contains('show') && !document.querySelector('dialog[open]')) {
    if (e.key === 'Escape' && $('wake').classList.contains('asking-alongside')) {
      e.preventDefault(); $('closeComposer').click(); return;
    }
    if (e.key === 'Escape') { e.preventDefault(); closeWake(); return; }
    if (e.key === 'Tab') {
      var targets = Array.from($('board').querySelectorAll('.scene-controls button,#wake button,#wake input,#wake textarea,#wake select,#wake iframe,#wake summary,#wake [tabindex="0"]')).filter(function (el) {
        return !el.disabled && el.getClientRects().length > 0;
      });
      var index = targets.indexOf(document.activeElement);
      if (index === -1 || (e.shiftKey ? index === 0 : index === targets.length-1)) {
        e.preventDefault(); targets[e.shiftKey ? targets.length-1 : 0].focus();
      }
    }
  }
});

function paintStatus() {
  var online = !!ws && ws.readyState === 1;
  var updating = roomUpdate?.running === true;
  var waiting = answerPending || roomPhase === 'waiting' || updating;
  var interrupted = $('artifactView').dataset.roomError === 'true';
  $('wakeType').hidden = composing || updating;
  $('quick').hidden = composing || waiting || $('artifactView').hidden || document.body.classList.contains('privacy');
  $('wakeType').textContent = waiting ? 'Ask a follow-up' : interrupted ? 'Ask again' : 'Ask another';
  var homeLabel = answerPending || updating || interrupted ? 'Close out' : 'Dashboard';
  $('sceneHomeLabel').textContent = homeLabel;
  $('wakeTouchHint').textContent = composing && $('wake').classList.contains('asking-alongside') ?
    'Tap Cancel to close the follow-up.' : 'Tap ' + homeLabel + ' to return to the board.';
  $('mClose').hidden = !answerPending;
  var privateMode = document.body.classList.contains('privacy');
  var update = !answerPending ? roomUpdate : null;
  var progress = update ? (update.running && !online ? 'Reconnecting to Monday' : update.label) :
    roomActivityLabel || (answerPending ? 'Request accepted' : '');
  var active = privateMode ? '' : update?.title || (answerPending ? roomActiveQuestion : '');
  var detail = privateMode ? '' : update ? update.summary : roomActivityDetail;
  var localNotice = roomListeningNotice ? (privateMode ? 'Listening for a follow-up' : roomListeningNotice) :
    privateMode ? '' : roomLocalNotice;
  var receipt = localNotice || roomQueueNotice;
  var messageReceipt = privateMode ? '' : roomMessageReceipt || roomDetachedNotice;
  var queueLabel = roomQueueNotice || receipt;
  var extraNotice = roomQueueNotice ? localNotice : '';
  var activity = $('turnActivity');
  activity.hidden = !progress && !queueLabel && !messageReceipt && !$('roomVoiceNotice').textContent &&
    $('roomVoiceCue').hidden && $('roomCompanion').hidden && (privateMode || $('nextRoomSettings').hidden);
  activity.dataset.running = String(update ? update.running : answerPending);
  activity.dataset.outcome = update?.phase || '';
  if ($('roomProgress').textContent !== progress) $('roomProgress').textContent = progress;
  if ($('roomCurrentText').textContent !== active) $('roomCurrentText').textContent = active;
  if ($('roomActivityDetail').textContent !== detail) $('roomActivityDetail').textContent = detail;
  if ($('roomLocalNotice').textContent !== extraNotice) $('roomLocalNotice').textContent = extraNotice;
  if ($('roomQueueText').textContent !== queueLabel) $('roomQueueText').textContent = queueLabel;
  $('roomQueue').hidden = !queueLabel;
  var queue = privateMode ? [] : roomQueuedRequests;
  var list = $('roomQueueList');
  if (list.childElementCount !== queue.length || queue.some((item,i) => item !== list.children[i].textContent)) {
    list.replaceChildren();
    queue.forEach(item => appendText(appendText(list, 'li', '', ''), 'span', '', item));
    list.scrollTop = list.scrollHeight;
  }
  if ($('roomMessageReceipt').textContent !== messageReceipt) $('roomMessageReceipt').textContent = messageReceipt;
  paintRoomElapsed();
  var state = ignoreSceneResult ? 'idle' : turnState;
  var text = document.documentElement.dataset.adapter === 'live' ? 'Ask a question' : 'Try a sample';
  var hint = 'Keyboard only';
  if (!online) { state = 'down'; text = 'Monday is offline'; hint = 'Reconnecting…'; }
  else if (answerPending) { state = 'working'; text = progress || 'Request sent'; hint = receipt; }
  $('monday').className = 'monday ' + state;
  $('mState').textContent = LABEL[state] || state;
  if ($('mText').textContent !== text) $('mText').textContent = text;
  $('mText').toggleAttribute('data-idle-tip', text === 'Say “Hey Monday”');
  $('mText').className = 'tx' + (['idle','down','muted','mic-off'].includes(state) ? ' idle' : '');
  $('mHint').textContent = hint;
  $('mAsk').textContent = answerPending ? 'Ask a follow-up' : 'Ask Monday';
}

function setMonday(state) {
  turnState = state;
  paintStatus();
  if (composing || browsingSaved || ignoreSceneResult || Date.now() < suppressVeilUntil) return;
  if (roomPhase === 'waiting' || answerPending || roomUpdate?.running) return;
  var hasAnswer = hasRoomAnswer();
  var interrupted = $('artifactView').dataset.roomError === 'true';
  if (state === 'idle' || state === 'down') {
    if (!$('veil').classList.contains('show')) return;
    if (!hideDeadline) hideDeadline = Date.now() + (hasAnswer ? 45000 : 1400);
    $('wState').textContent = interrupted ? 'needs attention' : hasAnswer ? 'on screen' : (LABEL[state] || state);
    $('wakeHint').textContent = interrupted ? 'Ask again or press Escape to close out.' :
      micAvailable === true ? 'Say “Close out” to return to the board.' :
      'Press Escape to return to the board.';
    if (typeof roomPageHint === 'function') roomPageHint(state);
    clearTimeout(hideTimer);
    hideTimer = setTimeout(expireAnswer, Math.max(0, hideDeadline - Date.now()));
    return;
  }
  hideDeadline = 0;
  clearTimeout(hideTimer);
  $('wState').textContent = interrupted ? 'needs attention' :
    state === 'listening' && micAvailable === false ? (hasAnswer ? 'on screen' : 'ready') : LABEL[state] || state;
  $('wakeHint').textContent = state === 'listening' && hasAnswer
    ? 'Ask a follow-up, or say “close out”.' : 'Say “close out” to return to the board.';
  if (micAvailable !== true) $('wakeHint').textContent = 'Press Escape to return to the board.';
  if (interrupted) $('wakeHint').textContent = 'Ask again or press Escape to close out.';
  if (typeof roomPageHint === 'function') roomPageHint(state);
  if (hasAnswer) displayWake();
}

function hasRoomAnswer() {
  return !!$('wReply').textContent || !$('artifactView').hidden || !$('firstRoomView').hidden;
}
function expireAnswer() {
  if (document.querySelector('dialog[open]')) {
    hideTimer = setTimeout(expireAnswer, 5000);
    return;
  }
  hideWake();
}
function beginQuestion(text, accepted = false) {
  if (Date.now() < suppressVeilUntil || roomUpdate?.running) return;
  if (typeof keepCatalogForSpeech === 'function' && keepCatalogForSpeech(text)) return;
  if (typeof keepRoomResultForSpeech === 'function' && keepRoomResultForSpeech(text)) return;
  if (/^(?:hey )?monday[.!? ,]*$/i.test(text.trim())) return;
  if (composing && !$('wake').classList.contains('asking-alongside')) closeComposer();
  browsingSaved = false;
  if (!answerPending || (accepted && roomActivityLabel === 'Request sent')) {
    roomActivityLabel = accepted ? 'Request accepted' : 'Request sent';
    roomActivityDetail = '';
    roomLocalNotice = '';
  }
  if (!answerPending) {
    if ($('artifactView').dataset.roomError) clearAnswer();
    if (roomUpdate?.id) dismissedRoomUpdateId = roomUpdate.id;
    roomUpdate = null;
    roomMessageReceipt = '';
    keepFollowupAnswer = hasRoomAnswer();
  }
  questionText = text;
  roomActiveQuestion = roomText(text.replace(/^(?:hey\s+)?monday(?:[,\s]+|$)/i, ''), 240);
  stepContext = shownArtifact;
  if (roomPhase !== 'waiting') showAnswerPending();
}

var roomPhase = '', ignoreSceneResult = true;
var answerPending = false, keepFollowupAnswer = false, questionText = '';
var roomActivityLabel = '', roomActivityDetail = '', roomQueueNotice = '', roomLocalNotice = '', roomListeningNotice = '';
var roomTaskStarted = null, roomActiveQuestion = '', roomQueuedRequests = [], roomLocalNoticeTimer;
var roomUpdate = null, dismissedRoomUpdateId = '';
var roomMessageReceipt = '', roomDetachedNotice = '', roomDetachedTimer;
function finishRoomWait() {
  if (answerPending && typeof clearRoomVoiceNotice === 'function') clearRoomVoiceNotice();
  roomPhase = '';
  answerPending = false;
  keepFollowupAnswer = false;
  roomTaskStarted = null;
  roomActiveQuestion = '';
  clearTimeout(roomLocalNoticeTimer);
  roomActivityLabel = roomActivityDetail = roomLocalNotice = roomListeningNotice = '';
  if (typeof clearWorkingCodexSettings === 'function') clearWorkingCodexSettings();
  $('roomCompanion').hidden = true;
  paintStatus();
}

function showAnswerPending() {
  if (roomPhase === 'waiting') return;
  roomPhase = '';
  answerPending = true;
  if (roomTaskStarted === null) roomTaskStarted = performance.now();
  hideDeadline = 0;
  clearTimeout(hideTimer);
  $('wState').textContent = 'thinking';
  $('wakeHint').textContent = 'Press Escape to return to the board.';
  paintStatus();
}

function showWorkingRoom() {
  document.body.dataset.scene = 'answer';
  var dashboardControl = document.activeElement === $('mClose') || document.activeElement === $('mAsk');
  displayWake();
  if (dashboardControl) $('sceneHome').focus({preventScroll:true});
}

function setRoomActivity(label, detail = '') {
  roomActivityLabel = label;
  roomActivityDetail = detail;
  paintStatus();
}

function paintRoomElapsed() {
  var update = !answerPending ? roomUpdate : null;
  var started = update ? update.started : answerPending ? roomTaskStarted : null;
  var value = '';
  if (started !== null) {
    var now = update?.finishedAt ?? performance.now();
    var seconds = Math.max(0, Math.floor((now - started) / 1000));
    var minutes = Math.floor(seconds / 60);
    value = minutes + ':' + String(seconds % 60).padStart(2, '0') + ' elapsed';
  }
  if ($('roomElapsed').textContent !== value) $('roomElapsed').textContent = value;
}
setInterval(paintRoomElapsed, 1000);

function receiveRoomListening(data) {
  if (!isDemoRoom() || !answerPending || !data) return;
  roomListeningNotice = data.active === false ? '' : roomText(data.summary,160) || 'Listening for a follow-up';
  if (roomListeningNotice && !$('veil').classList.contains('show')) showWorkingRoom();
  paintStatus();
}

function syncRoomFollowups(data) {
  if (typeof data.active === 'string') roomActiveQuestion = roomText(data.active, 240);
  if (Array.isArray(data.queue)) {
    roomQueuedRequests = data.queue.slice(0, 6).map(item => roomText(item, 180)).filter(Boolean);
  }
  if (Number.isInteger(data.position) || Array.isArray(data.queue)) {
    var count = Number.isInteger(data.position) ? Math.max(0, Math.min(data.position, 6)) : roomQueuedRequests.length;
    roomQueueNotice = count ? count + (count === 1 ? ' follow-up queued' : ' follow-ups queued') : '';
    roomQueuedRequests = roomQueuedRequests.slice(0, count);
  }
  if (Number.isFinite(data.elapsed) && data.elapsed >= 0) {
    var reported = performance.now() - data.elapsed * 1000;
    roomTaskStarted = roomTaskStarted === null ? reported : Math.min(roomTaskStarted, reported);
  }
}

function receiveRoomFollowup(message) {
  if (!message || !['queued','full','working','started','notice'].includes(message.status)) return;
  if (message.status === 'started') {
    // The next turn can start before WebKit paints the last result. Keep its
    // live DOM, including preview loads and checklist state, until replacement.
    keepFollowupAnswer = hasRoomAnswer();
    beginQuestion(roomText(message.active, 240), true);
    roomTaskStarted = performance.now();
    setRoomActivity('Follow-up accepted');
    showWorkingRoom();
  }
  var settings = message.status === 'notice' && isDemoRoom() ? message.room_settings : null;
  if (settings) receiveConfirmedRoomSettings(settings,true);
  else syncRoomFollowups(message);
  clearTimeout(roomLocalNoticeTimer);
  roomLocalNotice = message.status === 'full' ? 'Follow-up queue full. Try again when one finishes.' :
    message.status === 'notice' && (!settings || $('nextRoomSettings').hidden) && !document.body.classList.contains('privacy') ?
      roomText(message.summary, 180) : '';
  if (roomLocalNotice) {
    roomLocalNoticeTimer = setTimeout(function () { roomLocalNotice = ''; paintStatus(); }, 6000);
  }
  if (answerPending && ['queued','full','working','notice'].includes(message.status) && !$('veil').classList.contains('show')) showWorkingRoom();
  paintStatus();
}

function showRoomReply(text, isLead = false, publicReply = false, label = '') {
  if (isLead && (keepFollowupAnswer || (typeof liveRoomCard !== 'undefined' && liveRoomCard))) return;
  if (isLead && typeof cleanRoomAnswerLead === 'function') {
    text = cleanRoomAnswerLead(text);
    if (!text) return;
  }
  if (answerPending || roomPhase === 'waiting' || !hasRoomAnswer()) {
    if (!isLead) finishRoomWait();
    clearAnswer();
    document.body.dataset.scene = 'answer';
    $('wHeard').textContent = document.body.classList.contains('privacy') ? '' : questionText;
    $('wHeard').className = 'heard';
  }
  if (!document.body.classList.contains('privacy')) {
    $('wReply').textContent = text;
    $('wReply').dataset.roomPublic = String(publicReply === true && !isLead);
    $('wReply').dataset.surfaceLabel = publicReply === true && !isLead ? roomText(label,80) : '';
  }
  $('wake').classList.add('has-reply');
  if (!isLead) roomPhase = 'ready';
  displayWake();
  setMonday(turnState);
}

function appendText(parent, tag, cls, text) {
  var node = document.createElement(tag);
  node.className = cls;
  node.textContent = text;
  parent.appendChild(node);
  return node;
}

function normalizeArtifact(data) {
  if (!data || !Object.hasOwn(KIND_NAMES,data.kind) || typeof data.id !== 'string' || !data.id ||
      typeof data.title !== 'string' || !data.title.trim() || !Array.isArray(data.rows)) return null;
  var rows = data.rows.filter(function (r) {
    return r && typeof r.label === 'string' && r.label.trim();
  }).slice(0,12).map(function (r) {
    return {label:r.label.slice(0,160),detail:typeof r.detail === 'string' ? r.detail.slice(0,360) : ''};
  });
  var checked = Array.isArray(data.checked) ? data.checked.filter(function (n) {
    return Number.isInteger(n) && n >= 0 && n < rows.length;
  }) : [];
  return {id:data.id.slice(0,128),kind:data.kind,title:data.title.slice(0,180),private:data.private === true,
    source:typeof data.source === 'string' ? data.source.slice(0,60) : '',
    summary:typeof data.summary === 'string' ? data.summary.slice(0,900) : '',rows:rows,checked:Array.from(new Set(checked))};
}
function artifactSurface() {
  finishRoomWait();
  document.body.dataset.scene = 'answer';
  clearTimeout(hideTimer);
  if (composing && !$('wake').classList.contains('asking-alongside')) closeComposer();
  clearAnswer();
  displayWake();
  $('artifactView').hidden = false;
  $('wake').classList.add('has-artifact');
}

function renderArtifact(item) {
  artifactSurface();
  shownArtifact = item;
  $('artifactKind').textContent = [item.source, KIND_NAMES[item.kind]].filter(Boolean).join(' · ');
  $('artifactTitle').textContent = item.title;
  $('artifactSummary').textContent = item.summary;
  var list = $('artifactRows');
  list.className = 'artifact-rows '+item.kind;
  var checklist = item.kind === 'checklist';
  function progress() { $('artifactCount').textContent = item.checked.length + ' of ' + item.rows.length + ' done'; }
  if (checklist) progress();
  var renderedRows = ['comparison','answer'].includes(item.kind) && item.room
    ? roomRowsAlongsideChart(item.rows,item.room.chart) : item.rows;
  renderedRows.forEach(function (part,index) {
    var li = appendText(list,'li','artifact-item','');
    var body = li;
    if (checklist) {
      var label = appendText(li,'label','','');
      var input = document.createElement('input');
      input.type = 'checkbox'; input.checked = item.checked.includes(index);
      input.addEventListener('change',function () {
        item.checked = item.checked.filter(function (n) { return n !== index; });
        if (input.checked) item.checked.push(index);
        progress();
      });
      label.appendChild(input); body = appendText(label,'span','','');
    } else if (item.kind === 'outline') {
      appendText(li,'span','artifact-n',String(index+1).padStart(2,'0'));
      body = appendText(li,'div','','');
    } else if (item.kind !== 'comparison') { body = appendText(li,'div','',''); }
    appendText(body,'strong','',part.label);
    appendText(body,'span','artifact-detail',part.detail);
  });
  if (item.room) paintRoomDetails(item.room,KIND_NAMES[item.kind]);
}

// Feed local events through the TV14 message handlers.
function connectMonday() {
  ws = new DemoSocket();
  var socket = ws;
  ws.onmessage = function (ev) {
    if (socket !== ws) return;
    var m;
    try { m = JSON.parse(ev.data); } catch (e) { return; }
    if (!m || typeof m.type !== 'string') return;
    if (m.type === 'panel' && ['room_transform','room_notice'].includes(m.name)) {
      if (isDemoRoom() && !awaitingDashboardDismiss) {
        if (m.name === 'room_transform') applyRoomTransform(m.data);
        else {
          var showNextSettings = !!m.data?.room_settings && $('veil').classList.contains('show');
          if (m.data?.room_settings) receiveConfirmedRoomSettings(m.data.room_settings,showNextSettings);
          if (m.data?.settled === true) {
            finishRoomWait();
            questionText = '';
            setMonday('listening');
          } else finishTypedRoomCommand();
          if (showNextSettings && !$('nextRoomSettings').hidden) paintStatus();
          else showRoomVoiceNotice(m.data?.text);
        }
      }
      return;
    }
    if (awaitingDashboardDismiss && !['state','dismiss'].includes(m.type)) return;
    if (m.type === 'state') setMonday(m.value);
    else if (m.type === 'transcript' && m.text && m.final !== false) {
      if (/^(?:(?:hey )?monday[, ]+)?(?:close out|(?:go |take me )?back(?: to (?:the )?(?:board|dashboard|home))?)[.?!]?$/i.test(m.text.trim())) {
        ignoreSceneResult = true;
        hideWake();
        return;
      }
      if (m.duringTask === true) return;
      suppressVeilUntil = 0; ignoreSceneResult = false;
      beginQuestion(m.text, true); setMonday('listening');
    } else if (m.type === 'reply' && m.text && Date.now() >= suppressVeilUntil) {
      if (ignoreSceneResult) return;
      if (m.duringTask === true) {
        if (!document.body.classList.contains('privacy')) showRoomVoiceNotice(m.text);
        return;
      }
      showRoomReply(m.text, m.partial === true, m.public === true, m.label);
    }
    else if (m.type === 'panel' && m.name === 'room_listening' && !ignoreSceneResult && Date.now() >= suppressVeilUntil)
      receiveRoomListening(m.data);
    else if (m.type === 'panel' && m.name === 'room_followup' && !ignoreSceneResult && Date.now() >= suppressVeilUntil)
      receiveRoomFollowup(m.data);
    else if (m.type === 'panel' && m.name === 'codex_page' && !ignoreSceneResult && Date.now() >= suppressVeilUntil) moveRoomPage(m.data?.direction);
    else if (m.type === 'panel' && m.name === 'codex_room' && !ignoreSceneResult && Date.now() >= suppressVeilUntil) showCodexRoom(m.data);
    else if (m.type === 'dismiss') {
      var preserveReopen = m.source === 'dashboard' && awaitingDashboardDismiss && reopenedAfterClose;
      awaitingDashboardDismiss = reopenedAfterClose = false;
      if (preserveReopen) return;
      if (roomUpdate?.id) dismissedRoomUpdateId = roomUpdate.id;
      ignoreSceneResult = true;
      hideWake();
    }
    else if (m.type === 'error' && m.text && !ignoreSceneResult && Date.now() >= suppressVeilUntil) {
      showRoomReply(m.text); setMonday('down');
    }
  };
  paintStatus();
  reportRoomSurface();
}
window.addEventListener('DOMContentLoaded',connectMonday);
