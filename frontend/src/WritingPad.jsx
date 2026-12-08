import {useEffect, useRef, useState} from 'react'
import {Tablet, Wifi, RefreshCw, ArrowLeft, Download, Share2} from 'lucide-react'
import QRCode from 'qrcode'
import './writing-pad.css'

async function api(method, options) {
  const bridge=window.pywebview?.api
  if(!bridge?.[method])throw new Error('Reopen the desktop app to use the writing pad.')
  const result=options===undefined?await bridge[method]():await bridge[method](options)
  if(!result.ok)throw new Error(result.message)
  return result
}

export default function WritingPad({userId,gameOpen,onBack}) {
  const [connection,setConnection]=useState(null),[snapshot,setSnapshot]=useState(null)
  const [message,setMessage]=useState('Pair a device here, then launch Game 6 from Assessment Games.')
  const [busy,setBusy]=useState(false),[qr,setQr]=useState(null),[confirmInterrupt,setConfirmInterrupt]=useState(false)
  const [result,setResult]=useState(null)
  const cursor=useRef(0),events=useRef([]),canvases=useRef([])
  useEffect(()=>{
    let cancelled=false;setQr(null)
    if(connection?.url)QRCode.toDataURL(connection.url,{width:360,margin:4,errorCorrectionLevel:'M'})
      .then(image=>{if(!cancelled)setQr(image)}).catch(()=>{if(!cancelled)setMessage('QR generation failed. Use the full link or refresh addresses.')})
    return()=>{cancelled=true}
  },[connection?.url])
  useEffect(()=>{
    if(!connection)return
    let cancelled=false,timer
    async function poll(){
      try{
        const data=await api('writing_pad_state',{after:cursor.current})
        if(cancelled)return
        events.current.push(...data.events);cursor.current=data.cursor;setSnapshot(data)
      }catch(e){if(!cancelled)setMessage(e.message)}
      if(!cancelled)timer=setTimeout(poll,400)
    }
    poll();return()=>{cancelled=true;clearTimeout(timer)}
  },[connection?.sessionId])
  useEffect(()=>{
    if(!gameOpen)return
    for(let index=0;index<(snapshot?.words?.length||0);index++){
      const ctx=canvases.current[index]?.getContext('2d');if(!ctx)continue
      ctx.clearRect(0,0,1200,400);ctx.lineWidth=4;ctx.lineCap=ctx.lineJoin='round';ctx.strokeStyle=ctx.fillStyle='#18383e'
      let last=null
      for(const e of events.current){
        if(e.wordIndex!==index)continue
        if(e.kind==='clear'){ctx.clearRect(0,0,1200,400);last=null;continue}
        const x=e.x*1200,y=e.y*400
        if(last&&last.stroke===e.stroke&&e.kind!=='down'){ctx.beginPath();ctx.moveTo(last.x*1200,last.y*400);ctx.lineTo(x,y);ctx.stroke()}
        else{ctx.beginPath();ctx.arc(x,y,2,0,Math.PI*2);ctx.fill()}
        last=['up','cancel'].includes(e.kind)?null:e
      }
    }
  },[gameOpen,snapshot?.cursor,snapshot?.words?.join(',')])
  useEffect(()=>{
    if(!snapshot?.finished||result)return
    let cancelled=false
    api('handwriting_result').then(data=>{if(!cancelled)setResult(data)}).catch(e=>{if(!cancelled)setMessage(e.message)})
    return()=>{cancelled=true}
  },[snapshot?.finished,result])
  async function start(){
    if(!userId.trim()){setMessage('Enter or generate a User ID above first.');return}
    setBusy(true)
    try{const data=await api('start_writing_pad',{userId});cursor.current=0;events.current=[];setResult(null);setConnection(data);setSnapshot(data);setMessage(data.message)}catch(e){setMessage(e.message)}finally{setBusy(false)}
  }
  async function refresh(address){setBusy(true);try{const data=await api('writing_pad_connection',address?{address}:{});setConnection(data);setMessage(data.message)}catch(e){setMessage(e.message)}finally{setBusy(false)}}
  async function stop(interrupted=false){setBusy(true);try{const data=await api(interrupted?'interrupt_writing_pad':'stop_writing_pad');setConnection(null);setSnapshot(null);setResult(null);setConfirmInterrupt(false);setMessage(data.message)}catch(e){setMessage(e.message)}finally{setBusy(false)}}
  async function action(method){setBusy(true);try{setMessage((await api(method)).message)}catch(e){setMessage(e.message)}finally{setBusy(false)}}
  const state=!connection?'Not connected':snapshot?.finished?'Page saved':snapshot?.connected?'Device connected':snapshot?.paired?'Reconnecting':'Waiting for device'
  if(gameOpen)return <section className="writing-pad panel quest-game">
    <button className="outline-button" onClick={onBack}><ArrowLeft size={16}/>Back to dashboard</button>
    <div className="quest-title"><span className="game-number">06</span><div><h1>Handwriting Quest</h1><p>Copy each short word on your tablet. Take your time.</p></div><span className="pad-status">{state}</span></div>
    <div className="quest-note">User: <strong>{snapshot?.userId||userId}</strong> · {snapshot?.eventCount||0} recorded events · Prompts and handwriting are saved together for professional review.</div>
    {result?<><h2>Your saved review sheet</h2><div className="quest-results"><img src={result.image} alt="Saved sheet containing the given words and the user's handwriting"/><div><h3>Ready for review</h3><p>The original PNG and stroke data are saved on this laptop. No diagnosis or automatic word score has been assigned.</p><button className="primary-button" disabled={busy} onClick={()=>action('export_handwriting_image')}><Download size={16}/>Save image copy</button><button className="outline-button" disabled={busy} onClick={()=>action('share_handwriting_whatsapp')}><Share2 size={16}/>Share image via WhatsApp</button><p>Opens WhatsApp and the image folder. Choose your recipient and attach the image yourself.</p><p className="pad-save-path">{result.path}</p></div></div></>:
    <><div className="quest-sheet">{(snapshot?.words||[]).map((word,index)=><article className="quest-word" key={word}><div><span>WORD {index+1}</span><strong>{word}</strong><small>{word.length} letters</small></div><canvas ref={el=>{canvases.current[index]=el}} width="1200" height="400" aria-label={`Handwriting for ${word}`}/></article>)}</div><p>Use Next word on the tablet. When ready, tap <strong>Finish &amp; save page</strong> there to sync all strokes and save the full review image.</p></>}
    <p className="pad-message" role="status">{message}</p>
  </section>
  return <section className="writing-pad panel" aria-labelledby="pad-title">
    <div className="pad-heading"><span className="pad-icon"><Tablet/></span><div><h2 id="pad-title">Connect phone or tablet</h2><p>Pair here · write in Game 6</p></div><span className="pad-status"><Wifi size={14}/>{state}</span></div>
    {!connection?<div className="pad-start"><p>Join the same Wi-Fi or laptop hotspot, then scan the QR code. Your device will wait until you launch Handwriting Quest.</p><button className="primary-button" onClick={start} disabled={busy}>{busy?'Starting…':'Connect writing pad'}</button></div>:
    <div className="pad-connection-only">{qr?<img className="pad-qr" src={qr} alt="Scan to pair your phone or tablet"/>:<p>Preparing QR…</p>}<div className="pad-pairing"><p>Scan with your phone’s camera. Once connected, launch <strong>Game 6: Handwriting Quest</strong> from Assessment Games.</p><label>Laptop network address<select value={connection.address} onChange={e=>refresh(e.target.value)} disabled={busy}>{(connection.addresses.length?connection.addresses:['127.0.0.1']).map(a=><option key={a}>{a}</option>)}</select></label><label>Full pairing link<input aria-label="Writing pad connection URL" value={connection.url} readOnly onFocus={e=>e.target.select()}/></label><div className="pad-actions"><button className="outline-button" onClick={()=>refresh()} disabled={busy}><RefreshCw size={14}/>Refresh addresses</button><button className="outline-button" onClick={()=>stop()} disabled={busy}>Disconnect</button></div><details><summary>Connection help</summary><p>Use the same Wi-Fi or laptop hotspot. Allow Python on your private network if Windows asks. VPNs and guest Wi-Fi may block local connections.</p></details>{snapshot?.gameStarted&&!snapshot?.finished&&<button className="pad-text-button" onClick={()=>setConfirmInterrupt(true)}>End interrupted session</button>}{confirmInterrupt&&<div className="pad-confirm"><p>Unsynced tablet strokes will not be received afterward. Download a backup on the tablet first.</p><button onClick={()=>stop(true)} disabled={busy}>End connection</button><button onClick={()=>setConfirmInterrupt(false)}>Keep connected</button></div>}</div></div>}
    <p className="pad-message" role="status">{message}</p>
  </section>
}
