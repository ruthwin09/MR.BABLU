'use strict';
const $=id=>document.getElementById(id);
const paths={
 home:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
 chat:'M21 11a9 9 0 0 1-13 8l-5 2 1.5-5A9 9 0 1 1 21 11Z M8 10h8m-8 4h5',
 history:'M3 11a9 9 0 1 1 2 7M3 5v6h5M12 7v5l4 2',
 bell:'M6 9a6 6 0 0 1 12 0c0 5 3 6 3 8H3c0-2 3-3 3-8M10 20q2 3 4 0',
 ufo:'M6 10a6 6 0 1 1 12 0 M2 12c0-5 20-5 20 0s-20 5-20 0z M6 19l-1 2m7-2v3m6-3 1 2',
 cpu:'M5 5h14v14H5z M9 9h6v6H9z M9 2v3m6-3v3m-6 14v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3',
 settings:'M10 3h4l.8 2.4 2 .9 2.4-1 2 3.5-1.8 2v2.4l1.8 2-2 3.5-2.4-1-2 .9L14 21h-4l-.8-2.4-2-.9-2.4 1-2-3.5 1.8-2v-2.4l-1.8-2 2-3.5 2.4 1 2-.9z M15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
 terminal:'M3 4h18v16H3z M7 9l3 3-3 3m6 0h4',
 mic:'M9 6a3 3 0 1 1 6 0v6a3 3 0 1 1-6 0z M5 11v1a7 7 0 0 0 14 0v-1m-7 8v3',
 moon:'M21 14a9 9 0 0 1-11-11A9.2 9.2 0 1 0 21 14z',
 spark:'M10 4Q10 12 2 13Q10 13 10 22Q11 13 19 13Q11 12 10 4Z M19 2v6m-3-3h6',
 right:'M4 12h16m-6-6 6 6-6 6',up:'M12 20V4m-7 7 7-7 7 7',chevron:'M9 6l6 6-6 6',menu:'M3 6h18M3 12h18M3 18h18',
 chrome:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M16 12a4 4 0 1 1-8 0 4 4 0 1 1 8 0M12 8h9M8.5 14 4 6m11.5 8-4.5 8',
 youtube:'M3 6q9-2 18 0 2 6 0 12-9 2-18 0-2-6 0-12Z M10 9l5 3-5 3Z',
 scan:'M3 9V5q0-2 2-2h4m6 0h4q2 0 2 2v4m0 6v4q0 2-2 2h-4m-6 0H5q-2 0-2-2v-4m3-3h12',
 code:'M7 7l-5 5 5 5M17 7l5 5-5 5M14 4l-4 16',
 keyboard:'M2 5h20v14H2z M6 9h.1M10 9h.1M14 9h.1M18 9h.1M7 13h.1M11 13h.1M15 13h.1M9 16h6',
 close:'M6 6l12 12M18 6 6 18',plus:'M4 12h16M12 4v16',trash:'M3 6h18M6 6l1 15h10l1-15M9 6V3h6v3M10 10v7m4-7v7',
 wave:'M3 10v4m4-9v14m5-17v20m5-16v12m4-8v4',clock:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 6v6l4 2',
 power:'M12 2v10M6 5a9 9 0 1 0 12 0',pause:'M8 5v14m8-14v14',search:'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0M15 15l6 6'
};
const svg=k=>'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+paths[k]+'"/></svg>';
const icon=(k,cls='')=>'<i class="'+cls+'">'+svg(k)+'</i>';
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const time=t=>new Date(t*1000).toLocaleTimeString('en-US',{hour:'numeric',minute:'2-digit'});
const pages={overview:['Overview','home'],chat:['Conversation','chat'],activity:['Activity','history'],reminders:['Reminders','bell'],commands:['Commands','terminal'],scout:['Scout','ufo'],models:['AI models','cpu'],settings:['Settings','settings']};
const tools=[
 ['Open Chrome','chrome','blue','Open Chrome','Launch your browser'],
 ['YouTube','youtube','red','@youtube','Search for a video'],
 ['Read screen','scan','','Explain my screen','Review the primary display'],
 ['Check code','code','green','Check my code','Pick a saved source file'],
 ['Set reminder','bell','gold','@remind','Schedule a local alert'],
 ['Show Scout','ufo','pink','Show UFO','Preview a flight'],
 ['Type text','keyboard','blue','@type','Review and choose the target'],
 ['Fix code','code','green','Search for errors and fix my code','Review a file on your desktop'],
 ['Play first video','youtube','red','@play','Open the first regular result'],
 ['Google search','search','blue','@google','Search the web in Chrome'],
 ['Visual click','scan','','@click','Review a ShowUI target'],
 ['Visual drag','ufo','pink','@drag','Review a UI-TARS preview'],
 ['Open Notepad','terminal','','Open Notepad','Start a blank note'],
 ['Open Gmail','chat','red','Open Gmail','Open your inbox in Chrome'],
 ['Open GitHub','code','green','Open GitHub','Visit GitHub in Chrome'],
 ['Calculator','terminal','gold','Open calculator','Launch Windows Calculator'],
 ['Ask a question','spark','','@chat','Use your local chat model'],
 ['Calculate','cpu','green','@math','Ask a local model'],
 ['Write code','code','blue','@code','Generate code as text'],
 ['Open Paint','spark','pink','Open Paint','Launch Microsoft Paint'],
 ['Desktop panel','home','gold','@panel','Show the compact desktop UI']
];
const options={mic:'Microphone',continuous:'Continuous listening',speak:'Spoken replies',text_replies:'Text above Bablu',beep:'Wake sound',scout:'Animated Scout',dismiss:'Hide panel when clicking away'};
let page='overview',state=null,online=false,signature='',timer,lastId=0,dialogAction,filter='';
const token=location.hash.slice(1)||sessionStorage.getItem('bablu')||'';
if(location.hash){sessionStorage.setItem('bablu',token);history.replaceState(null,'',location.pathname)}
document.querySelectorAll('[data-icon]').forEach(el=>el.innerHTML=svg(el.dataset.icon));
$('nav').innerHTML=Object.entries(pages).map(([id,[title,key]])=>(id==='overview'?'<label>WORKSPACE</label>':id==='commands'?'<label>TOOLS</label>':'')+'<button data-page="'+id+'">'+icon(key)+title+'</button>').join('');
const tile=(t,i,full=false)=>'<button class="'+(full?'tool':'tile')+'" data-tool="'+i+'">'+icon(t[1],'chip '+t[2])+'<span>'+t[0]+(full?'<small>'+t[4]+'</small>':'')+'</span>'+(full?icon('chevron'):'')+'</button>';
$('quick').innerHTML=tools.slice(0,6).map((t,i)=>tile(t,i)).join('');
function toast(msg){$('toast').textContent=msg;$('toast').hidden=false;clearTimeout(timer);timer=setTimeout(()=>$('toast').hidden=true,4200)}
function notice(msg){$('notice').hidden=!msg;$('notice').textContent=msg}
async function api(action,value,more={}){
 if(!online)return toast('Open Dashboard from the Bablu desktop panel to reconnect.');
 try{
  const response=await fetch('/action',{method:'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:JSON.stringify({action,value,...more})});
  if(!response.ok)throw Error();
  if(action==='restart')notice('Restarting. Open Dashboard again from Bablu.');
  setTimeout(sync,130);return true;
 }catch{toast('Request failed. Check the connection and your input.');return false}
}
function cmd(text){
 if(!text.trim())return;
 if(/screen|code|^type |^click |^drag /i.test(text))toast('Check the desktop for the target, file picker or approval.');
 return api('command',text)
}
function show(id){
 page=id;signature='';filter='';
 $('pageTitle').textContent=pages[id][0];$('sidebar').classList.remove('open');
 document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('active',b.dataset.page===id));
 $('overview').hidden=id!=='overview';$('detail').hidden=id==='overview';
 $(id==='chat'?'promptChat':'promptHome').append($('prompt'));
 if(id==='models')api('models');
 if(state)render();
 window.scrollTo(0,0);
 if(id==='chat')$('ask').focus()
}
function line(k,text,value,ok=false){return '<div class="statusLine">'+icon(k)+esc(text)+'<span class="value '+(ok?'ok':'')+'">'+esc(value)+'</span></div>'}
function empty(key,title,copy){return '<div class="empty">'+icon(key,'chip')+'<strong>'+title+'</strong><p>'+copy+'</p></div>'}
function rows(entries,compact=false){
 if(!entries.length)return empty('history','No activity yet','Try a quick action or say “Hey Bablu” to get started.');
 return entries.map(e=>{
 const user=e.source==='Voice'||e.source==='Typed';
 let k=user?(e.source==='Voice'?'mic':'keyboard'):e.source==='Settings'?'settings':e.source==='Reminders'?'bell':'spark';
 return '<div class="item '+(compact?'compact':'')+'">'+icon(k,'chip '+(user?'blue':k==='bell'?'gold':''))+'<p><small>'+esc(e.source)+'</small>'+esc(e.text)+'</p><time>'+time(e.at)+'</time></div>'
 }).join('')
}
function toggle(k){return '<label class="statusLine">'+options[k]+'<input type="checkbox" role="switch" data-pref="'+k+'" '+(state.options[k]?'checked':'')+'></label>'}
function render(){
 const s=state,o=s.options,listening=o.mic&&s.listening,flight=s.scout!=='idle',sleep=s.pose==='sleeping';
 const mode=flight?'Scout '+s.scout:s.speaking?'Speaking':s.pending?'Awaiting approval':s.work?'Working':sleep?'Sleeping':listening?'Listening':o.mic?'On standby':'Text mode';
 document.body.classList.toggle('busy',flight);document.body.classList.toggle('listening',listening&&!flight);
 document.body.classList.toggle('thinking',!!s.work&&!flight);document.body.classList.toggle('sleep',sleep);
 $('heroState').textContent=mode.toUpperCase();
 $('greeting').textContent=flight?'Scout is on a mission.':listening?'I’m listening. What can I do for you?':sleep?'Wake me when you need me.':!o.mic?'The mic is off. Type a command below.':'I’m Bablu, your desktop companion.';
 $('wake').innerHTML=icon(listening?'pause':'mic')+(listening?'Pause listening':o.mic?'Wake Bablu':'Enable mic');
 $('voice').title=listening?'Pause listening':'Start listening';
 $('approval').hidden=!s.pending;
 if(s.pending)$('approval').firstElementChild.textContent=s.history.slice().reverse().find(e=>e.source==='Bablu'&&e.text.endsWith('Confirm or cancel.'))?.text||'Review the request on your desktop.';
 $('alertDot').hidden=!s.reminders.length;
 $('recent').innerHTML=rows(s.history.slice(-4).reverse(),true);
 $('tick').innerHTML=online?'<b class="dot"></b> Live':'Offline';
 $('health').innerHTML=line('mic','Microphone',!o.mic?'Off':listening?'Listening':'Enabled',o.mic)+line('wave','Speech engine',o.mic?s.speech:'Off')+line('ufo','Scout',o.scout?(flight?s.scout:'Docked'):'Off',flight)+line('bell','Reminders',s.reminders.length+' pending')+line('clock','Session started',time(s.started));
 const d=$('detail');
 if(page==='overview')return;
 const stamp=JSON.stringify([page,s.history.at(-1)?.id,s.reminders,o,s.models,s.checking,page==="scout"?s.scout:null,page==="scout"?s.position:null,s.speech]);
 if(stamp===signature || d.querySelector('input:focus'))return;
 signature=stamp;
 const clear='<button class="link" data-op="clear">Clear history</button>';
 const title=(str,btn='')=>'<div class="sectionTitle"><h3>'+str+'</h3>'+btn+'</div>';
 const latest=s.history.slice().reverse();
 if(page==='commands')d.innerHTML='<p class="lead">Choose a desktop action or describe a task in Conversation.</p><div class="catalog">'+tools.map((t,i)=>tile(t,i,true)).join('')+'</div>';
 if(page==='chat'){
  d.innerHTML='<article>'+title('Current session',clear)+'<div id="messages">'+rows(s.history)+'</div></article>';
  $('messages').scrollTop=$('messages').scrollHeight
 }
 if(page==='activity'){
  d.innerHTML='<article>'+title('Session activity',clear)+'<input id="filter" type="search" placeholder="Filter commands and replies" aria-label="Filter activity"><div id="results"></div></article>';
  $('filter').value=filter;
  $('filter').oninput=()=>{filter=$('filter').value;$('results').innerHTML=rows(latest.filter(e=>(e.source+' '+e.text).toLowerCase().includes(filter.toLowerCase())))};
  $('filter').oninput()
 }
 if(page==='reminders')d.innerHTML='<article>'+title('Upcoming reminders','<button class="primary" data-op="remind">'+icon('plus')+'Add reminder</button>')+(s.reminders.length?s.reminders.map(([id,due,text])=>'<div class="item">'+icon('bell','chip gold')+'<p>'+esc(text)+'<small>'+new Date(due*1000).toLocaleString()+'</small></p><button class="icon" aria-label="Remove reminder" data-remove="'+id+'" data-due="'+due+'">'+icon('trash')+'</button></div>').join(''):empty('bell','No upcoming reminders','Set a reminder and Bablu will alert you on this laptop.'))+'</article>';
 if(page==='scout')d.innerHTML='<div class="grid"><article>'+title('Scout controls')+'<svg class="radar" viewBox="0 0 400 170" aria-label="Scout position in desktop work area"><path d="M10 85H390M200 10V160" stroke="#443d5e" stroke-dasharray="3 5"/><circle cx="200" cy="85" r="62" fill="none" stroke="#423a5b"/><image href="/scout.png" width="48" height="39" x="'+(s.position[0]/s.screen[0]*350)+'" y="'+(s.position[1]/s.screen[1]*130)+'"/></svg>'+toggle('scout')+line('ufo','Flight',flight?s.scout:'Docked')+line('scan','Position',s.position.join(', ')+' px')+'<div class="row wrap"><button class="primary" data-cmd="Show UFO" '+(!o.scout||flight?'disabled':'')+'>Test flight</button><button class="secondary" data-cmd="cancel" '+(!flight?'disabled':'')+'>Cancel flight</button></div></article><article>'+title('Scout tasks')+'<div class="stack">'+[1,6,10,11].map(i=>tile(tools[i],i,true)).join('')+'</div></article></div>';
 if(page==='models'){
 const m=s.models;
 d.innerHTML='<article>'+title('Local models','<button class="link" data-op="models">'+(s.checking?'Checking…':'Refresh')+'</button>')+line('mic','Speech recognition',o.mic?s.speech:'Microphone off')+(!m||m.error?'<p class="lead">'+(m?.error||'Checking local services…')+'</p>':line('chat','Cached chat',m.cache||'None detected')+line('cpu','Ollama',m.ollama?m.ollama.length+' installed':'Offline',!!m.ollama)+(m.ollama||[]).map(name=>line('cpu',name,'Installed')).join('')+m.vision.map(name=>line('scan',name.split(' - ')[0],name.split(' - ')[1])).join('')+'<small>Last checked '+time(m.at)+'</small>')+'</article>'
 }
 if(page==='settings')d.innerHTML='<div class="grid"><article>'+title('Voice & interface')+Object.keys(options).map(toggle).join('')+'<label class="statusLine">Timeout <b id="seconds">'+o.delay+'s</b><input type="range" data-pref="delay" min="5" max="45" value="'+o.delay+'"></label></article><article class="stack">'+title('Desktop companion')+'<p class="lead">Changes are saved on this laptop. Sleep keeps wake detection active. Turn off the microphone to stop voice input.</p><div class="row wrap"><button class="secondary" data-op="panel">Show panel</button><button class="secondary" data-op="restart">Restart Bablu</button><button class="secondary danger" data-op="quit">Quit Bablu</button></div><p class="lead">The last 100 session entries stay in memory. Clearing history also clears the desktop conversation.</p>'+clear+'</article></div>'
}
function popup(title,html,button,run){
 $('dialogTitle').textContent=title;$('fields').innerHTML=html;$('accept').textContent=button;
 dialogAction=run;$('dialog').showModal()
}
function op(k){
 if(k==='panel'||k==='models')return api(k);
 if(['restart','clear','quit'].includes(k)){
  const title={restart:'Restart Bablu',clear:'Clear history',quit:'Quit Bablu'}[k];
  popup(title,'<p>'+(k==='clear'?'Clear the desktop conversation and session activity?':'Ends this session. Reopen Dashboard from Bablu after launching again.')+'</p>',title,()=>k==='quit'?cmd('Quit Bablu'):api(k));return
 }
 if(k==='remind'){
 const when=new Date(Date.now()+600000);when.setMinutes(when.getMinutes()-when.getTimezoneOffset());
 popup('Set reminder','<label>What should I remind you about?<input id="topic" required maxlength="240"></label><label>Local date and time<input required id="when" type="datetime-local" value="'+when.toISOString().slice(0,16)+'"></label>','Save reminder',()=>{
 if(new Date($('when').value)<=new Date()){ $('when').setCustomValidity('Choose a future time');$('when').reportValidity();return false }
 return api('remind',$('topic').value,{when:$('when').value})
 });$('when').oninput=()=>$('when').setCustomValidity('');return
 }
 const [title,start,end,label]={
 youtube:['Search YouTube','Search YouTube for ','','Search'],play:['Play first video','Search YouTube for ',' and play the first video','Play'],
 google:['Google search','Search Google for ','','Search'],type:['Type text','Type ','','Review on desktop'],click:['Click a target','Click ','','Preview click'],drag:['Drag a target','Drag ','','Preview drag'],
 chat:['Ask Bablu','Chat ','','Ask'],math:['Calculate','Math ','','Calculate'],code:['Write code','Code ','','Generate']}[k];
 popup(title,'<label>'+({click:'Target, e.g. the search box',drag:'Target and direction',type:'Text to type',youtube:'Video title',play:'Video title'}[k]||'Your request')+'<input id="topic" required maxlength="240" autocomplete="off"></label>',label,()=>cmd(start+$('topic').value.trim()+end))
}
$('close').onclick=()=>$('dialog').close();
$('dialogForm').onsubmit=async e=>{e.preventDefault();if($('topic')&&!$('topic').value.trim())return;if(await dialogAction()!==false)$('dialog').close()};
$('mascot').title='Double-click to stop speaking';
let lastMascotTap = -Infinity;
$('mascot').onclick=()=>{
 const now=performance.now();
 if(now-lastMascotTap<=500){lastMascotTap=-Infinity;api('silence')}
 else lastMascotTap=now
};
$('menu').onclick=()=>$('sidebar').classList.toggle('open');
document.addEventListener('click',e=>{
 if($('sidebar').classList.contains('open')&&!e.target.closest('aside,#menu')){$('sidebar').classList.remove('open');return}
 const b=e.target.closest('button');if(!b||b.disabled)return;
 const a=b.dataset;
 if(a.page)return show(a.page);
 if(a.cmd)return cmd(a.cmd);
 if(a.op)return op(a.op);
 if(a.remove)return popup('Remove reminder','<p>This reminder will no longer alert you.</p>','Remove',()=>api('dismiss',+a.remove,{due:+a.due}));
 if(a.tool){const task=tools[+a.tool][3];if(task.startsWith('@'))op(task.slice(1));else cmd(task)}
});
$('detail').oninput=e=>{if(e.target.dataset.pref==='delay')$('seconds').textContent=e.target.value+'s'};
$('detail').onchange=e=>{const el=e.target,k=el.dataset.pref;if(k){api('setting',k==='delay'?+el.value:el.checked,{name:k});el.blur();signature=''}};
$('wake').onclick=$('voice').onclick=async()=>{
 if(!state)return;
 if(!state.options.mic&&!await api('setting',true,{name:'mic'}))return;
 if(state.listening)cmd('Stop listening');else api('wake')
};
$('prompt').onsubmit=async e=>{e.preventDefault();const text=$('ask').value;if(await cmd(text)){$('ask').value='';show('chat')}};
document.onkeydown=e=>{if(e.key==='Escape')$('sidebar').classList.remove('open');if(e.ctrlKey&&e.key.toLowerCase()==='k'&&!$('dialog').open){e.preventDefault();if(!['overview','chat'].includes(page))show('chat');$('ask').focus()}};
let fetching=false,latest='';
async function sync(){
 if(fetching)return;fetching=true;
 try{
 if(!token)throw Error();
 const r=await fetch('/state',{headers:{Authorization:'Bearer '+token},signal:AbortSignal.timeout(4000)});
 if(!r.ok)throw Error();
 const raw=await r.text(),data=JSON.parse(raw);
 if(!data.options)throw Error();
 if(!online||latest!==raw){
  if(!online)signature="";
  const last=data.history.at(-1);
  if(online&&last&&last.id>lastId&&last.source==='Bablu'&&page!=='chat')toast(last.text.slice(0,140));
  lastId=last?.id||0;online=true;latest=raw;state=data;notice('');
  $('connection').innerHTML='<b class="dot"></b> Connected';
  document.body.classList.add('connected');render()
 }
 }catch{
 online=false;document.body.classList.remove('connected');
 $('connection').innerHTML='<b class="dot"></b> Offline';
 $('heroState').textContent='DISCONNECTED';$('greeting').textContent='Waiting for Bablu on this laptop.';
 $('tick').textContent='Offline';$('approval').hidden=true;
 notice('Open Dashboard from Bablu’s desktop panel to connect. Any previous activity shown here is paused.')
 }finally{
 document.querySelectorAll('[data-live],[data-tool],[data-cmd]').forEach(b=>{if(!online)b.disabled=true;else if(!b.closest('#detail'))b.disabled=false});
 fetching=false
 }
}
show('overview');sync();setInterval(sync,700);
