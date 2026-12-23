const {app,BrowserWindow,screen,Menu}=require('electron');
const path=require('node:path');
const readline=require('node:readline');
const states=new Set(['video','browse','mail','typing','coding','math','scan','clock','alarm','review','done','error','cancelled','chat','idle','thinking','working','speaking','happy','sleeping','listening','scout_outbound','scout_working','scout_returning']);
app.setPath('userData',path.join(app.getPath('temp'),'MR-Bablu-Pet'));
app.disableHardwareAcceleration();
const input=readline.createInterface({input:process.stdin});
let win,ready=false,state='idle';
function render(){
  if(ready && !win.isDestroyed()) {
    win.webContents.executeJavaScript('window.setBubbluState('+JSON.stringify(state)+')')
      .then(ok=>{if(ok)console.log('pose:'+state)});
  }
}
input.on('line',line=>{
  if(line==='quit')app.quit();
  if(states.has(line)){state=line;render()}
});
input.on('close',()=>app.quit());
app.whenReady().then(()=>{
  win=new BrowserWindow({width:96,height:108,transparent:true,frame:false,
    focusable:false,resizable:false,alwaysOnTop:true,skipTaskbar:true,show:false,
    webPreferences:{sandbox:true,contextIsolation:true,nodeIntegration:false}});
  function place(){
    const {x,y,width,height}=screen.getPrimaryDisplay().workArea;
    win.setPosition(x+width-102,y+height-108);
  }
  place();
  screen.on('display-metrics-changed',place);
  win.webContents.setWindowOpenHandler(()=>({action:'deny'}));
  win.webContents.on('will-navigate',e=>e.preventDefault());
  win.webContents.on('console-message',(e,details)=>{
    if(details.message==='bablu:wake')console.log('panel');
    if(details.message==='bablu:silence')console.log('silence');
  });
  win.webContents.on('context-menu',()=>Menu.buildFromTemplate(
    ['Wake','Hide','Sleep','Restart','Quit'].map(label=>({label,click:()=>console.log(label.toLowerCase())}))
  ).popup({window:win}));
  win.webContents.once('did-finish-load',()=>{
    ready=true;
    render();
    win.showInactive();
  });
  win.loadFile(path.join(__dirname,'pet.html'));
});
app.on('window-all-closed',()=>app.quit());
