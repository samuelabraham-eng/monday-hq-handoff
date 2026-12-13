'use strict';

// Only run.py opts into the stateless loopback adapter. A file preview uses literals.
const usePython = document.documentElement.dataset.adapter === 'local' &&
  location.protocol === 'http:' && location.hostname === '127.0.0.1';
const {questions, replies, visuals} = sample;
const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
function keyFor(text) {
  const norm = s => s.replace(/^(?:hey +)?monday[ ,]+/i,'').trim().replace(/[.!?]+$/,'').toLowerCase();
  const label = norm(text);
  const aliases = new Map([
    ['compare & chart','compare'],['compare and chart','compare'],['compare studio hours','compare'],
    ['graph fruit counts','graph'],['camera kit checklist','checklist'],['blue title','color'],
    ['larger title','bigger'],['undo','undo'],['visualise it','visual'],['visualize','visual'],
    ['next','next'],['previous','previous'],['dashboard','close'],['close','close']
  ]);
  return aliases.get(label) || Object.keys(questions).find(key => norm(questions[key]) === label);
}

async function resolveDemo(text, surface, selected) {
  if (usePython) {
    const result = await fetch('/respond', {
      method:'POST', credentials:'omit', redirect:'error', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({text, surface, selected}), cache:'no-store'
    });
    if (!result.ok) throw Error('Local adapter unavailable');
    return result.json();
  }
  const key = keyFor(text);
  if (key === 'visual') return visuals[selected?.title] || {notice:'Choose Compare & chart first.'};
  if (replies[key]) return structuredClone(replies[key]);
  return {notice:'Choose Ask another and type “Compare studio hours” or “Graph fruit counts”. This demo plays sample answers.'};
}

// Demo transport only. The TV code still consumes individual room events.
// The counter makes Close out invalidate timers and delayed HTTP responses.
class DemoSocket {
  readyState = 1;
  surface = {kind:'board'};
  results = [];
  index = -1;
  queue = [];
  epoch = 0;
  busy = false;
  emit(message) { this.onmessage({data:JSON.stringify(message)}); }
  panel(name,data) { this.emit({type:'panel',name,data}); }
  room(data) { this.panel('codex_room',data); }
  idle() { this.emit({type:'state',value:'idle'}); }
  clear() {
    this.results = []; this.index = -1;
    this.active = ''; this.surface = {kind:'board'};
    this.queue = []; this.busy = false; this.epoch++;
  }
  send(raw) {
    const m = JSON.parse(raw);
    if (m.type === 'room_surface') {
      this.surface = {...m.data,surfaceId:m.surfaceId};
      if (this.surface.kind === 'board' && !this.busy) { this.results = []; this.index = -1; }
      return;
    }
    if (m.type === 'cancel' || m.type === 'clear_room_history') {
      this.clear();
      queueMicrotask(() => {
        this.emit({type:'dismiss',source:'dashboard'}); this.idle();
      });
      return;
    }
    if (m.type === 'simulate') {
      const text = m.utterance.replace(/^(?:hey +)?monday[ ,]+/i,'').trim();
      const epoch = this.epoch;
      queueMicrotask(() => { if (epoch === this.epoch) this.ask(text); });
    }
  }
  present() {
    const panel = this.results[this.index];
    if (panel) this.room({...panel,history:{index:this.index+1,count:this.results.length}});
    else this.panel('room_notice',{text:'Start with the studio comparison.'});
  }
  follow(status) {
    this.panel('room_followup',{status, active:this.active, queue:this.queue, position:this.queue.length});
  }
  async ask(text) {
    const key = keyFor(text);
    if (key === 'close') { closeWake(); return; }
    if (document.body.classList.contains('privacy')) {
      closeWake(); showRoomVoiceNotice('Turn privacy off to run a sample.'); return;
    }
    if (this.busy) {
      if (this.queue.length >= 3) { this.follow('full'); return; }
      this.queue.push(text); this.follow('queued'); return;
    }
    const epoch = this.epoch;
    const valid = () => epoch === this.epoch;
    this.busy = true;
    this.active = text;
    const playback = ['preview','slow','stall'].includes(key);
    if (playback) {
      this.emit({type:'transcript',text,final:true});
      const detail = {
        preview:'Empty summary. Look for rows before the final chart at 4 seconds.',
        slow:'The demo will queue “Visualize it” during a slow comparison.',
        stall:'Simulated missing final event. Use Close out to return.'
      }[key];
      this.room({kind:'working',phase:'working',summary:detail});
      if (key === 'stall') {
        await wait(600);
        if (valid()) this.idle();
        return; // Deliberately leave the TV waiting for a terminal card.
      }
    }
    try {
      const command = key === 'slow' ? questions.compare : (questions[key] || text);
      const data = await resolveDemo(command, this.surface, this.results[this.index] || null);
      if (!valid()) return;
      if (key === 'preview') {
        if (data.liveCard) this.room({kind:'working',phase:'answering',liveCard:data.liveCard,public:true});
        await wait(4000);
      }
      if (key === 'slow') {
        this.room({kind:'working',phase:'working',summary:'Simulated slow answer',firstView:data.answer.card,public:true});
        await wait(700);
        if (!valid()) return;
        this.ask(questions.visual);
        await wait(3500);
      }
      if (!valid()) return;
      if (data.answer) {
        if (!playback) {
          this.emit({type:'transcript',text,final:true});
          this.room({kind:'working',phase:'answering',firstView:{...data.answer.card,chart:data.answer.chart},public:true});
          await wait(360);
          if (!valid()) return;
        }
        this.results.push(data.answer);
        if (this.results.length > 6) this.results.shift();
        this.index = this.results.length-1;
        this.present();
      } else if (data.navigate) {
        this.index = Math.min(this.results.length-1,Math.max(0,this.index+data.navigate));
        this.present();
      } else if (data.transform) {
        if (roomActivityLabel === 'Follow-up accepted') finishRoomWait();
        this.panel('room_transform',data.transform);
      } else if (data.dismiss) {
        closeWake(); return;
      } else {
        finishRoomWait();
        if (!hasRoomAnswer()) {
          this.room({kind:'status',title:'Try a sample',summary:data.notice || 'Choose a sample question.'});
        } else showRoomVoiceNotice(data.notice || 'Try a sample.');
      }
    } catch (error) {
      if (!valid()) return;
      this.room({kind:'error',title:'Demo unavailable',summary:'Reload the page and try the sample again.'});
      console.error(error);
    }
    if (!valid()) return;
    this.idle();
    if (this.queue.length) {
      await wait(850);
      if (!valid()) return;
      this.active = this.queue.shift();
      this.follow('started');
      this.busy = false;
      this.ask(this.active);
    } else {
      this.busy = false;
    }
  }
}

const now = new Date(), later = new Date(now);
later.setDate(later.getDate()+1);
const iso = d => [d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-');
renderBookings({state:'live',checkedAt:now.toISOString(),newCount:2,upcomingCount:1,
  inquiries:[{projectType:'Still life'}],shoots:[{date:iso(later),start:'10:00',title:'Sample shoot'}]});
renderBoard({
  connections:{rows:[{state:'live'},{state:'live'},{state:'live'}],age_s:0},
  systems:[['Dashboard','Ready'],['Monday','Text input'],['Charts','Local'],['History','In memory'],['Preview','Test card'],['Queue','3 slots']]
    .map(([name,detail])=>({name,detail,state:'live'})),
  today:[['Set up lights','9 am'],['Record demo','11 am'],['Review selects','3 pm']],
  alerts:[{text:'Preview missing on one sample',side:'test'},{text:'Slow response replay',side:'4 sec'}],
  updates:[
    {project:'Studio hours',note:'North 12 h, South 8 h, West 16 h',time:iso(now)+'T09:00'},
    {project:'Camera kit',note:'Three items ready to check',time:iso(now)+'T08:45'}
  ],
  lanes:[{machine:'Monday',note:'sample answers only'}]
});
$('demoMode').textContent = usePython ? 'Local Python · no mic' : 'Sample answers · no mic';
if (usePython) $('askTip').textContent = 'Custom numbers work here. Try “Graph North 8 hours and South 5 hours”.';
document.querySelectorAll('[data-ask],[data-case]').forEach(button => {
  button.addEventListener('click', () => sendQuestion(questions[button.dataset.ask || button.dataset.case]));
});
