/* Same-origin local receiver; no cloud services or mobile installation. */
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const canvas = $('paper'), ctx = canvas.getContext('2d');
  const token = location.hash.slice(1), key = `writing-pad:${token}`;
  const id = () => Array.from(crypto.getRandomValues(new Uint8Array(16)), b => b.toString(16).padStart(2, '0')).join('');
  let state, storageOK = true;
  try { state = JSON.parse(localStorage.getItem(key)); } catch { /* New page or corrupt local cache. */ }
  if (!state || !Array.isArray(state.queue)) state = {deviceId:id(), next:1, queue:[], finish:false, done:false};
  const tabId = id(), leaseKey = `${key}:tab`;
  let paired = false, syncing = false, active = null, stroke = '', lastMove = 0, strokes = 0, halted = false;
  let visible = [...state.queue], words = [], started = false, resultFile = null, resultLoading = false;
  let wordIndex = state.wordIndex || 0;
  let last = null;
  function draw(event) {
    if(event.wordIndex !== wordIndex)return;
    if (event.kind === 'clear') { ctx.clearRect(0,0,1200,400); last = null; return; }
    const x = event.x*1200, y = event.y*400;
    ctx.strokeStyle = ctx.fillStyle = '#18383e'; ctx.lineWidth = 4; ctx.lineCap = ctx.lineJoin = 'round';
    if (last && last.stroke === event.stroke && event.kind !== 'down') {
      ctx.beginPath(); ctx.moveTo(last.x*1200,last.y*400); ctx.lineTo(x,y); ctx.stroke();
    } else { ctx.beginPath(); ctx.arc(x,y,2,0,Math.PI*2); ctx.fill(); }
    last = ['up','cancel'].includes(event.kind) ? null : event;
  }
  function repaint(){ctx.clearRect(0,0,1200,400);last=null;visible.forEach(draw);}
  function gameInfo(info){started=info.gameStarted;words=info.words||[];state.done=info.finished;}
  function selectWord(index){if(active!==null)return;wordIndex=index;state.wordIndex=index;persist();repaint();update();}
  async function loadResult(){
    if(resultFile||resultLoading)return;
    resultLoading=true;
    try{
      const result=await request('/result',{deviceId:state.deviceId});
      $('result-image').src=result.image;
      const bytes=Uint8Array.from(atob(result.image.split(',')[1]),c=>c.charCodeAt(0));
      resultFile=new File([bytes],result.filename,{type:'image/png'});
      $('result').hidden=false;
    }catch(error){$('notice').textContent='Image not loaded yet. Keep this page open to retry.';}
    finally{resultLoading=false;}
  }
  function downloadImage(){
    if(!resultFile)return;
    const url=URL.createObjectURL(resultFile),link=document.createElement('a');link.href=url;link.download=resultFile.name;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  $('download').onclick=downloadImage;
  $('share').onclick=async()=>{
    if(!resultFile)return;
    if(navigator.canShare?.({files:[resultFile]})&&navigator.share){
      try{await navigator.share({files:[resultFile],title:'Handwriting review page'});return;}
      catch(error){if(error.name==='AbortError')return;}
    }
    downloadImage();
    $('share-note').textContent='Image downloaded. Open WhatsApp, choose your reviewer, then attach the PNG from Downloads or Photos. Nothing is sent automatically.';
    $('whatsapp').hidden=false;
  };
  $('previous').onclick=()=>selectWord(Math.max(0,wordIndex-1));
  $('next').onclick=()=>selectWord(Math.min(words.length-1,wordIndex+1));
  repaint();
  function persist() {
    try { localStorage.setItem(key,JSON.stringify(state)); storageOK = true; return true; }
    catch { storageOK = false; $('notice').textContent = 'Browser storage is full or blocked. Drawing paused. Download a backup before leaving.'; return false; }
  }
  function ownTab() {
    try {
      const lease = JSON.parse(localStorage.getItem(leaseKey));
      if (lease && lease.id !== tabId && Date.now()-lease.time < 4000) return false;
      localStorage.setItem(leaseKey,JSON.stringify({id:tabId,time:Date.now()}));
      return true;
    } catch { return false; }
  }
  function update() {
    $('waiting').hidden=started||state.done;
    $('workspace').hidden=!started||state.done;
    $('writing-actions').hidden=!started||state.done;
    $('word').textContent=words[wordIndex]||'';
    $('word-number').textContent=`WORD ${wordIndex+1} OF ${words.length}`;
    $('progress').textContent=`${wordIndex+1} / ${words.length}`;
    $('previous').disabled=wordIndex===0||active!==null;
    $('next').disabled=wordIndex>=words.length-1||active!==null;
    $('clear').disabled = !started || !paired || state.finish || state.done || halted || !storageOK;
    $('finish').disabled = !started || !paired || state.finish || state.done || halted;
    $('sync').textContent = state.done ? 'All strokes saved on the laptop.' : `${state.queue.length} events waiting to sync${state.queue.length ? ' — keep this page open' : ' · received strokes saved'}`;
    $('finish').textContent = state.done ? 'Saved ✓' : state.finish ? 'Finishing — syncing…' : 'Finish & save page';
    if (state.done) { $('connection').textContent='Saved'; $('notice').textContent='Session complete. You can now close this page.'; }
  }
  async function request(path, data) {
    const controller = new AbortController(), timeout = setTimeout(()=>controller.abort(),4000);
    try {
      const response = await fetch(path,{method:'POST',headers:{'Content-Type':'application/json','X-Pad-Token':token},body:JSON.stringify(data),signal:controller.signal});
      const result = await response.json();
      if (!response.ok) { const error = new Error(result.message || 'Connection error'); error.permanent = response.status === 400 || response.status === 403; throw error; }
      return result;
    } finally { clearTimeout(timeout); }
  }
  async function sync() {
    if (state.done) {loadResult();return;}
    if (syncing || halted) return;
    if (!ownTab()) { $('notice').textContent = 'This pad is open in another tab. Close that tab to continue here.'; return; }
    syncing = true;
    try {
      if (!persist()) return;
      if (!paired) {
        const result = await request('/connect',{deviceId:state.deviceId,browser:navigator.userAgent});
        state.queue = state.queue.filter(e=>e.seq>result.lastSeq);
        state.next = Math.max(state.next,result.lastSeq+1);
        gameInfo(result);
        const restored=[];let after=0;
        do{const page=await request('/replay',{deviceId:state.deviceId,after});restored.push(...page.events);after=page.cursor;if(after>=page.eventCount)break;}while(true);
        visible=[...restored,...state.queue];repaint();paired=true;
        if (state.done) { persist(); update(); return; }
      }
      const batch = state.queue.slice(0,256);
      const result = await request('/events',{deviceId:state.deviceId,events:batch});
      state.queue = state.queue.filter(e=>e.seq>result.lastSeq);
      gameInfo(result);persist();
      $('connection').textContent = 'Connected';
      if (storageOK) $('notice').textContent = started ? 'Complete the words, then Finish & save page. Keep this page open until saved.' : 'Connected. Launch Game 6 on the laptop to begin.';
      if (state.finish && !state.queue.length) {
        await request('/finish',{deviceId:state.deviceId,lastSeq:state.next-1});
        state.done = true; persist(); $('connection').textContent = 'Saved';
        $('notice').textContent = 'Session complete. You can now close this page.';
      }
    } catch (error) {
      $('connection').textContent = error.permanent ? 'Needs attention' : 'Reconnecting…';
      $('notice').textContent = error.permanent ? error.message : 'Wi-Fi interrupted. Writing is buffered here and will sync automatically. Keep this page open.';
      if (error.permanent) halted = true;
    } finally { syncing = false; update(); }
  }
  function add(kind, e) {
    const rect = canvas.getBoundingClientRect();
    const event = {seq:state.next++, kind, stroke, wordIndex, t:performance.timeOrigin + (e?.timeStamp ?? performance.now()),
      x:e ? Math.max(0,Math.min(1,(e.clientX-rect.left)/rect.width)) : 0,
      y:e ? Math.max(0,Math.min(1,(e.clientY-rect.top)/rect.height)) : 0,
      input:e?.pointerType || 'unknown',
      pressure:e?.pointerType === 'pen' ? e.pressure : null,
      tiltX:e?.pointerType === 'pen' ? e.tiltX : null, tiltY:e?.pointerType === 'pen' ? e.tiltY : null};
    state.queue.push(event); visible.push(event); draw(event); update();
  }
  canvas.addEventListener('pointerdown',e=>{
    if (!started || !paired || state.finish || state.done || halted || !storageOK || active !== null || !ownTab()) return;
    if (state.next >= 199990) { state.finish=true; persist(); update(); sync(); return; }
    if ($('pen-only').checked && e.pointerType !== 'pen') return;
    if (state.queue.length >= 12000) { $('notice').textContent='Offline buffer is full. Wait for sync before writing more.'; return; }
    if (e.pointerType === 'mouse' && e.button !== 0) return;
    e.preventDefault(); active=e.pointerId; stroke=id(); canvas.setPointerCapture(active); add('down',e);
    strokes++; $('count').textContent=`${strokes} strokes this visit`; $('input-type').textContent=`Input: ${e.pointerType === 'pen' ? 'stylus' : e.pointerType}`;
  });
  canvas.addEventListener('pointermove',e=>{
    if(e.pointerId!==active || e.timeStamp-lastMove<16) return;
    if(state.queue.length>=12000 || state.next>=199990 || !storageOK) { end(e,'cancel'); return; }
    lastMove=e.timeStamp; add('move',e);
  });
  function end(e,kind='up') {
    if(e.pointerId!==active) return;
    add(kind,e); active=null; persist();
  }
  canvas.addEventListener('pointerup',e=>end(e));
  canvas.addEventListener('pointercancel',e=>end(e,'cancel'));
  canvas.addEventListener('lostpointercapture',e=>end(e,'cancel'));
  $('clear').onclick=()=>{if(active===null) {add('clear');persist();}};
  $('finish').onclick=()=>{if(active===null){state.finish=true;persist();update();sync();}};
  $('backup').onclick=()=>{
    const blob=new Blob([JSON.stringify({deviceId:state.deviceId,events:visible,pending:state.queue},null,2)],{type:'application/json'});
    const url=URL.createObjectURL(blob), link=document.createElement('a');link.href=url;link.download='writing-pad-backup.json';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  };
  window.addEventListener('pagehide',()=>{persist();try{const lease=JSON.parse(localStorage.getItem(leaseKey));if(lease?.id===tabId)localStorage.removeItem(leaseKey);}catch{}});
  window.addEventListener('beforeunload',e=>{if(state.queue.length){e.preventDefault();e.returnValue='';}});
  window.addEventListener('online',sync);
  if (!token) { halted=true; $('notice').textContent='Scan the QR code or open the full pairing link from the laptop dashboard.'; $('connection').textContent='Not paired'; }
  if(!window.PointerEvent){halted=true;$('notice').textContent='This browser does not support pen/touch input. Please use a current mobile browser.';}
  update(); sync(); setInterval(sync,500);
})();
