import WritingPad from './WritingPad'
import { useEffect, useRef, useState } from 'react'
import { Activity, Cable, CheckCircle2, Database, FileDown, FolderOpen, Music2, PencilLine, Play, Radio, Sparkles, Target, UserRound, Video, Volume2, VolumeX, WandSparkles } from 'lucide-react'

const games = [
  { id:'game1', number:'01', title:'Game 1: Character Drawing', description:'Draw letters shown on screen', detail:'Tracks drawing patterns and motor control', extra:'ESP32: Enhanced tracking', Icon:PencilLine, tone:'coral' },
  { id:'game2', number:'02', title:'Game 2: Action Mirroring', description:'Record movements, then mirror them', detail:'Assesses coordination and timing', Icon:Video, tone:'blue', video:true },
  { id:'game3', number:'03', title:'Game 3: Posture Alphabet', description:'Perform postures for different letters', detail:'Tests motor planning and execution', Icon:Activity, tone:'violet' },
  { id:'game4', number:'04', title:'Game 4: Letter Blaster', description:'Point and shoot b/d/p/q targets', detail:'Tests visual letter discrimination', Icon:Target, tone:'green' },
  { id:'game6', number:'06', title:'Game 6: Handwriting Quest', description:'Copy 3-4 letter words on your tablet', detail:'Save the full page for professional review', Icon:PencilLine, tone:'violet' },
]
const initialStatus = 'Ready - Select a user ID and choose a game to begin assessment'
async function callPython(method, payload) {
  const api = window.pywebview?.api
  if (!api?.[method]) throw new Error('Desktop connection is not ready. Please reopen the application.')
  return payload === undefined ? api[method]() : api[method](payload)
}

export default function App() {
  const [questOpen,setQuestOpen]=useState(false)
  const [userId,setUserId]=useState(''), [esp32Host,setEsp32Host]=useState(''), [esp32Port,setEsp32Port]=useState('8080')
  const [esp32Status,setEsp32Status]=useState('ESP32: Not connected'), [tutorVideo,setTutorVideo]=useState('')
  const [status,setStatus]=useState(initialStatus), [busy,setBusy]=useState('')
  const [musicOn,setMusicOn]=useState(false), audioRef=useRef(null), musicTimerRef=useRef(null), noteRef=useRef(0)
  const playTone=(frequency=440,duration=.12,volume=.035,delay=0)=>{const audio=audioRef.current;if(!audio)return;const oscillator=audio.createOscillator(),gain=audio.createGain(),start=audio.currentTime+delay;oscillator.type='sine';oscillator.frequency.setValueAtTime(frequency,start);gain.gain.setValueAtTime(.0001,start);gain.gain.exponentialRampToValueAtTime(volume,start+.015);gain.gain.exponentialRampToValueAtTime(.0001,start+duration);oscillator.connect(gain).connect(audio.destination);oscillator.start(start);oscillator.stop(start+duration+.03)}
  const musicStep=()=>{const melody=[523.25,659.25,783.99,659.25,587.33,698.46,880,698.46,523.25,659.25,783.99,1046.5];const index=noteRef.current++%melody.length;playTone(melody[index],.28,.022);if(index%4===0)playTone(melody[index]/2,.52,.012)}
  const toggleMusic=()=>{if(!audioRef.current)audioRef.current=new(window.AudioContext||window.webkitAudioContext)();if(audioRef.current.state==='suspended')audioRef.current.resume();if(musicOn){clearInterval(musicTimerRef.current);musicTimerRef.current=null;setMusicOn(false)}else{musicStep();musicTimerRef.current=setInterval(musicStep,420);setMusicOn(true)}}
  useEffect(()=>{ const receive=e=>setStatus(e.detail); window.addEventListener('python-status',receive); return()=>window.removeEventListener('python-status',receive)},[])
  useEffect(()=>()=>{clearInterval(musicTimerRef.current);audioRef.current?.close()},[])
  const generateId=async()=>{ if(userId.trim()&&!userId.startsWith('user_')){setStatus(`Using manual ID: ${userId.trim()}. Clear field to generate new ID.`);return} try{const r=await callPython('generate_user_id');setUserId(r.userId);setStatus(`Generated User ID: ${r.userId}`)}catch(e){setStatus(e.message)}}
  const testConnection=async()=>{if(!esp32Host.trim()){setEsp32Status('ESP32: No IP configured');return}setBusy('esp32');setEsp32Status(`ESP32: Testing connection to ${esp32Host}...`);try{const r=await callPython('test_esp32_connection',{host:esp32Host,port:esp32Port});setEsp32Status(r.message);setStatus(r.message)}catch(e){setEsp32Status('ESP32: Connection error');setStatus(e.message)}finally{setBusy('')}}
  const browseVideo=async()=>{try{const r=await callPython('browse_tutor_video');if(r.path)setTutorVideo(r.path);if(r.message)setStatus(r.message)}catch(e){setStatus(e.message)}}
  const launchGame=async(gameId)=>{if(gameId==='game6'){try{const r=await callPython('start_handwriting_game',{userId});if(!r.ok){setStatus(r.message);return}clearInterval(musicTimerRef.current);setMusicOn(false);setQuestOpen(true)}catch(e){setStatus(e.message)}return}if(!userId.trim()){setStatus('Please enter a User ID or generate one before starting a game.');document.querySelector('#user-id')?.focus();return}clearInterval(musicTimerRef.current);musicTimerRef.current=null;setMusicOn(false);setBusy(gameId);try{const r=await callPython('launch_game',{gameId,userId,esp32Host,esp32Port,tutorVideo});setStatus(r.message)}catch(e){setStatus(e.message)}finally{setBusy('')}}
  const runAction=async(method)=>{try{const r=await callPython(method);setStatus(r.message)}catch(e){setStatus(e.message)}}
  return <div className="desktop-shell">
    <header className="app-header"><div className="sky-shape cloud-one"></div><div className="sky-shape cloud-two"></div><span className="floating-star star-one">★</span><span className="floating-star star-two">✦</span><div className="app-symbol"><WandSparkles/></div><div className="header-copy"><h1>Dysgraphia Detection Suite</h1><p>Assessment Tools for Fine Motor Skills &amp; Writing Difficulties</p></div><button className={`music-button ${musicOn?'playing':''}`} onClick={toggleMusic}>{musicOn?<Volume2/>:<VolumeX/>}<span><b>Music</b><small>{musicOn?'On':'Off'}</small></span></button></header>
    <main className="app-content">
      <div hidden={questOpen}><section className="setup-grid">
        <article className="panel user-panel"><div className="panel-heading"><span className="panel-icon"><UserRound/></span><div><h2>User Session</h2></div></div><label htmlFor="user-id">User ID:</label><div className="control-row"><input id="user-id" value={userId} onChange={e=>setUserId(e.target.value)}/><button className="primary-button" onClick={generateId}><Sparkles size={16}/> Generate ID</button></div></article>
        <article className="panel device-panel"><div className="panel-heading"><span className="panel-icon"><Cable/></span><div><h2>ESP32-S3 Configuration (Optional)</h2></div><span className={`device-status ${esp32Status.includes('Connected')?'connected':''}`}><i></i>{esp32Status}</span></div><div className="device-controls"><label>ESP32 IP Address:<input value={esp32Host} onChange={e=>setEsp32Host(e.target.value)}/></label><label className="port-field">Port:<input value={esp32Port} onChange={e=>setEsp32Port(e.target.value)}/></label><button className="outline-button" onClick={testConnection} disabled={busy==='esp32'}><Radio size={16}/> Test Connection</button></div></article>
      </section>
      <section className="games-section"><div className="section-title"><span className="section-joystick"><Music2/></span><div><h2>Assessment Games</h2></div><span className="title-line"></span></div><div className="game-grid">
        {games.map(({Icon,...g})=><article className={`game-card ${g.tone}`} key={g.id}><span className="card-sparkle">✦</span><div className="card-top"><span className="game-number">{g.number}</span><span className="game-icon"><Icon/></span></div><h3>{g.title}</h3><p>{g.description}</p><p>{g.detail}</p>{g.extra&&<span className="esp32-note"><CheckCircle2 size={13}/> {g.extra}</span>}{g.video&&<div className="video-control"><label>Tutor Video (optional):</label><div><input value={tutorVideo} readOnly title={tutorVideo}/><button onClick={browseVideo}>Browse</button></div></div>}<button className="launch-button" onMouseEnter={()=>musicOn&&playTone(720,.07,.018)} onClick={()=>{musicOn&&playTone(523,.1,.035);musicOn&&playTone(784,.16,.03,.08);launchGame(g.id)}} disabled={Boolean(busy)}><Play size={15} fill="currentColor"/> {busy===g.id?'Launching...':'Launch Game'}</button></article>)}
      </div></section>
      </div><WritingPad userId={userId} gameOpen={questOpen} onBack={()=>setQuestOpen(false)}/>
      <section hidden={questOpen} className="analysis-panel panel"><div className="panel-heading"><span className="panel-icon"><Database/></span><div><h2>Data Analysis</h2></div></div><div className="analysis-actions"><button className="outline-button" onClick={()=>runAction('open_data_reports')}><FolderOpen size={17}/> View Data Reports</button><button className="outline-button" onClick={()=>runAction('export_data')}><FileDown size={17}/> Export Data</button></div></section>
    </main>
    <footer className="status-bar"><span className="status-dot"></span><span>{status}</span></footer>
  </div>
}
