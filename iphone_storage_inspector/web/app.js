const GB=1024**3;
function gb(b){return (b/GB).toFixed(1);}
function fmt(b){return gb(b)+" GB";}
function hsize(b){b=b||0;if(b<1024)return b+' B';if(b<1048576)return (b/1024).toFixed(0)+' KB';if(b<1073741824)return (b/1048576).toFixed(1)+' MB';return (b/GB).toFixed(2)+' GB';}

async function scan(){
  const btn=document.getElementById('scan');
  btn.disabled=true; btn.innerHTML='<span class="spin"></span>Reading device…';
  try{
    const r=await fetch('/api/scan'); const data=await r.json();
    render(data);
  }catch(e){ document.getElementById('out').innerHTML='<div class="card err">Could not reach the local app. Is it still running in Terminal?</div>'; }
  btn.disabled=false; btn.innerHTML='⟳ Scan again';
}

function render(data){
  const rep=data.report, hist=data.history||[];
  const apps=(data.apps&&data.apps.apps)||[];
  const out=document.getElementById('out');
  if(!rep.ok){ out.innerHTML=errorCard(rep); return; }

  const b=rep.bytes;
  const cap=b.data_cap||(b.user_data_used+b.purgeable+b.real_free);
  const realFree=b.real_free, purge=b.purgeable, userData=b.user_data_used;
  const freeGB=realFree/GB;

  // segmented storage ribbon + legend (3uTools-style)
  const parts=[
    ['Your data', userData, 'var(--blue)'],
    ['System Data', purge, 'var(--orange)'],
    ['Free', realFree, 'var(--free)'],
  ];
  const seg=(val,color)=> val>0?`<div style="flex:${val};background:${color}">${val/cap>.10?fmt(val):''}</div>`:'';
  const segs=parts.map(p=>seg(p[1],p[2])).join('');
  const legend=`<div class="legend">`+parts.map(p=>`<span class="li"><span class="dot" style="background:${p[2]}"></span>${p[0]} <b>${fmt(p[1])}</b></span>`).join('')+`</div>`;

  // verdict from REAL free (AFC), not iOS's purgeable-inflated "available"
  let vc,vt;
  if(freeGB<5){vc='bad';vt=`Only <b>${fmt(realFree)} actually free</b> — your phone is critically full. (iOS claims ${fmt(b.data_avail)} "available", but ${fmt(purge)} of that is cache currently filling your disk.)`;}
  else if(freeGB<15){vc='warn';vt=`<b>${fmt(realFree)} actually free</b> — running low.`;}
  else {vc='ok';vt=`<b>${fmt(realFree)} actually free</b> — healthy headroom.`;}

  // The concrete breakdown card
  const breakdown=`<div class="card"><h2>Storage — exact numbers from your device</h2>
    <div class="gauge">${segs}</div>
    ${legend}
    <div class="big" style="margin-top:10px"><span class="n" style="color:${freeGB<5?'var(--red)':'var(--green)'}">${gb(realFree)}</span><span class="u"> GB actually free</span></div>
    <div class="verdict ${vc}" style="margin:8px 0 14px">${vt}</div>
    <div class="kv"><span class="k">Total capacity (NAND)</span><span class="v">${fmt(b.total)}</span></div>
    <div class="kv"><span class="k">iOS system partition</span><span class="v">${fmt(b.used_system)} used${b.sys_cap?' / '+fmt(b.sys_cap):''}</span></div>
    <div class="kv"><span class="k">Data partition capacity</span><span class="v">${fmt(b.data_cap)}</span></div>
    <div class="kv"><span class="k">› Your real data (apps, photos, files)</span><span class="v" style="color:var(--blue)">${fmt(userData)}</span></div>
    <div class="kv"><span class="k">› System Data (purgeable cache + logs)</span><span class="v" style="color:var(--orange)">${fmt(purge)}</span></div>
    <div class="kv"><span class="k">› Actually free right now</span><span class="v" style="color:${freeGB<5?'var(--red)':'var(--green)'}">${fmt(realFree)}</span></div>
    <div class="kv"><span class="k">iOS-reported "available" (misleading)</span><span class="v">${fmt(b.data_avail)}</span></div>
  </div>`;

  // Plain-English explanation of the user's exact question
  const explainCard=`<div class="card"><h2>What "System Data" actually means here</h2>
    <p class="muted">Your phone has <b>two partitions</b>. The <b>iOS</b> partition (${fmt(b.used_system)}) holds the operating system itself — you can't shrink it. The <b>Data</b> partition holds everything you control.</p>
    <p class="muted" style="margin-top:8px">On the Data partition, iOS reports only ${fmt(userData)} as "used" and calls ${fmt(b.data_avail)} "available" — but that's a lie of convenience: <b>${fmt(purge)} of that "available" space is actually full of caches and logs</b> ("System Data"). iOS labels it available because it <i>could</i> purge it under pressure, but it's occupying your disk right now, which is why you only truly have <b>${fmt(realFree)} free</b>. That <b>${fmt(purge)} is your problem</b>, and the plan below targets it.</p></div>`;

  // snapshot delta — real free & System Data change
  let deltaCard='';
  if(hist.length>=2){
    const prev=hist[hist.length-2], cur=hist[hist.length-1];
    const pf=(s)=> (s.bytes.real_free!=null? s.bytes.real_free : s.bytes.data_avail)||0;
    const pp=(s)=> (s.bytes.purgeable!=null? s.bytes.purgeable : 0)||0;
    const dFree=pf(cur)-pf(prev);
    const dSys=pp(cur)-pp(prev);
    deltaCard=`<div class="card"><h2>Since your last scan</h2>
      <div class="kv"><span class="k">Previous scan</span><span class="v">${new Date(prev.timestamp).toLocaleString()}</span></div>
      <div class="kv"><span class="k">Actually-free change</span><span class="v delta ${dFree>=0?'dn':'up'}">${dFree>=0?'▲':'▼'} ${fmt(Math.abs(dFree))}</span></div>
      <div class="kv"><span class="k">System Data change</span><span class="v delta ${dSys<=0?'dn':'up'}">${dSys<=0?'▼':'▲'} ${fmt(Math.abs(dSys))}</span></div>
      <p class="muted" style="margin-top:10px">This proves exactly how much your last cleanup step freed.</p></div>`;
  } else {
    deltaCard=`<div class="card"><h2>Measure your fixes</h2><p class="muted">Snapshot #${hist.length} saved. Do one step from the plan, plug back in, and scan again — you'll see the exact GB it freed.</p></div>`;
  }

  const d=rep.device;
  const batt = (d.battery!=null) ? `<div class="s"><div class="l">Battery</div><div class="vv"><span class="batt"><span class="cell"><span class="fill" style="width:${Math.max(6,Math.min(100,d.battery))}%"></span></span>${d.battery}%</span></div></div>` : '';
  const heroSvg=`<svg class="phone" viewBox="0 0 80 80" xmlns="http://www.w3.org/2000/svg">
    <rect x="22" y="6" width="36" height="68" rx="8" fill="#1b2330"/>
    <rect x="25" y="11" width="30" height="54" rx="3" fill="#2d8cff"/>
    <rect x="27.5" y="13.5" width="25" height="49" rx="2" fill="#eaf3ff"/>
    <rect x="34" y="8.5" width="12" height="2.4" rx="1.2" fill="#39424f"/>
    <circle cx="40" cy="69.5" r="2.4" fill="#39424f"/>
    <rect x="31" y="20" width="18" height="3" rx="1.5" fill="#2d8cff"/>
    <rect x="31" y="26" width="13" height="3" rx="1.5" fill="#9cc7ff"/>
    <rect x="31" y="40" width="18" height="10" rx="2" fill="#ffd27a"/></svg>`;
  out.innerHTML=`
  <div class="card hero">
    ${heroSvg}
    <div class="specs">
      <div class="s"><div class="l">Device</div><div class="vv">${esc(d.name)}</div></div>
      <div class="s"><div class="l">Model</div><div class="vv">${esc(d.marketing||d.model)}</div></div>
      <div class="s"><div class="l">iOS</div><div class="vv">${esc(d.ios)}</div></div>
      <div class="s"><div class="l">Capacity</div><div class="vv">${fmt(b.total||cap)}</div></div>
      ${d.serial?`<div class="s"><div class="l">Serial</div><div class="vv">${esc(d.serial)}</div></div>`:''}
      ${batt}
    </div>
  </div>

  ${infoCard(d,b,cap)}

  ${breakdown}

  ${nandCard(rep.nand)}

  ${explainCard}

  ${deltaCard}

  ${planCard(rep, apps)}

  <details class="card"><summary>Raw keys the device exposed (for the curious)</summary>
    <p class="muted" style="margin-top:8px">${rep.disk_keys_seen.join(', ')||'none'}</p>
    ${rep.disk_error?`<p class="muted">Note: ${esc(rep.disk_error)}</p>`:''}
  </details>`;
}

function humanKey(k){return String(k).replace(/^_+/,'').replace(/_/g,' ').replace(/([a-z0-9])([A-Z])/g,'$1 $2').replace(/\b\w/g,c=>c.toUpperCase());}
// Storage hardware panel from the device's NANDInfo (like 3uTools "Storage Details").
function nandCard(nand){
  if(!nand||typeof nand!=='object') return '';
  const rows=Object.entries(nand).filter(([k,v])=>v!==null&&typeof v!=='object'&&String(v)!=='').map(([k,v])=>
    `<div class="ig"><span class="igl">${esc(humanKey(k))}</span><span class="igv">${esc(String(v))}</span></div>`);
  if(!rows.length) return '';
  return `<div class="card"><h2>Storage hardware (NAND)</h2><div class="infogrid">${rows.join('')}</div></div>`;
}

// 3uTools-style device information panel — only shows fields the device reported.
function infoCard(d,b,cap){
  const mn = (d.model_number&&d.region)?`${d.model_number} ${d.region}`:(d.model_number||null);
  const fields=[
    ['Model name', mn],
    ['Model identifier', d.model + (d.regulatory?` (${d.regulatory})`:'')],
    ['iOS version', d.ios + (d.build?` (${d.build})`:'')],
    ['Serial number', d.serial],
    ['IMEI', d.imei],
    ['IMEI2', d.imei2],
    ['Phone number', d.phone],
    ['Sales region', d.region],
    ['Activation', d.activation],
    ['Wi-Fi address', d.wifi_mac],
    ['Bluetooth', d.bt_mac],
    ['Hardware model', d.hardware],
    ['Capacity', fmt(b.total||cap)],
    ['Available now', fmt(b.real_free)],
    ['UDID', d.udid],
  ].filter(r=>r[1]!=null && r[1]!=='' && r[1]!=='?');
  return `<div class="card"><h2>Device information</h2>
    <div class="infogrid">`+fields.map(r=>`<div class="ig"><span class="igl">${esc(r[0])}</span><span class="igv">${esc(String(r[1]))}</span></div>`).join('')+`</div></div>`;
}

// Bundle IDs of apps that hoard media/streaming caches counted as System Data.
const HEAVY_CACHE={
  'com.netflix.Netflix':'Netflix','com.google.ios.youtube':'YouTube',
  'com.google.ios.youtubemusic':'YouTube Music','com.toyopagroup.picaboo':'Snapchat',
  'com.burbn.instagram':'Instagram','com.facebook.Facebook':'Facebook',
  'com.facebook.Messenger':'Messenger','ph.telegra.Telegraph':'Telegram',
  'net.whatsapp.WhatsApp':'WhatsApp','com.banglalink.toffee':'Toffee',
  'com.spotify.client':'Spotify','com.zhiliaoapp.musically':'TikTok',
  'com.google.photos':'Google Photos','com.google.Maps':'Google Maps',
  'com.google.chrome.ios':'Chrome'
};
function fixBlock(level,title,body,steps){
  const color={High:'var(--red)',Medium:'var(--orange)',Low:'var(--gray)'}[level]||'var(--gray)';
  return `<div class="fix"><div style="display:flex;gap:10px;align-items:start">
    <span class="tag" style="background:${color}">${level}</span><div><h3>${title}</h3></div></div>
    <div style="margin-top:9px;font-size:14px;color:var(--ink2)">${body}</div>
    <details><summary>Steps</summary><ol>${steps.map(s=>`<li>${s}</li>`).join('')}</ol></details></div>`;
}
function planCard(rep, apps){
  const free=rep.bytes.real_free, freeGB=free/GB;
  const heavy=apps.filter(a=>HEAVY_CACHE[a.id]);
  let html=`<div class="card"><h2>Cleanup plan — built from THIS device, then re-scan to measure</h2>`;
  if(freeGB<5) html+=`<div class="verdict bad">Only ${fmt(free)} free. Work top-down and re-scan after each step to see the real gain.</div>`;

  // 1) The actual cache-heavy apps installed on THIS phone, with uninstall buttons.
  if(heavy.length){
    html+=`<div class="fix"><div style="display:flex;gap:10px;align-items:start">
      <span class="tag" style="background:var(--red)">High</span>
      <div><h3>Offload your cache-heavy apps</h3><div class="s">${heavy.length} found on your device</div></div></div>
      <div style="margin-top:9px;font-size:14px;color:var(--ink2)">These stream or cache lots of media, which iOS files under System Data. There's no reliable in-app "clear cache", so uninstalling is what frees it — your account & cloud data return on reinstall.</div>
      <div style="margin-top:10px">`+
      heavy.map(a=>`<div class="approw"><div class="nm"><b>${esc(HEAVY_CACHE[a.id])}</b><span>${esc(a.id)}</span></div>
        <button class="del" onclick="uninstall('${esc(a.id)}','${esc(HEAVY_CACHE[a.id])}',this)">Uninstall</button></div>`).join('')+
      `</div><details><summary>Tip</summary><ol><li>Start with the ones you use least.</li><li>Re-scan in Overview to measure the GB freed.</li><li>Reinstall from the App Store anytime.</li></ol></details></div>`;
  }

  // 2) Apple Intelligence — model-specific to THIS device.
  html+=fixBlock('High','Check Apple Intelligence',
    `Your <b>${esc(rep.device.marketing||'iPhone')}</b> supports on-device AI models, which can occupy 7–15 GB counted as System Data. If you don't use it, turning it off frees that space.`,
    ['Settings › Apple Intelligence &amp; Siri','Turn it off if you don\'t use it','Re-scan here to measure the drop']);

  // 3) Logs — this app can do it directly.
  html+=fixBlock('Medium','Clear crash &amp; diagnostic logs',
    'Real System Data this tool removes directly over USB — no phone tapping needed.',
    ['Open the <b>Logs</b> tab above','Click "Clear logs from device"','Re-scan to confirm']);

  // 4) Messages.
  html+=fixBlock('Medium','Cap Messages history',
    'iMessage photos, videos and GIFs accumulate silently into System Data.',
    ['Settings › Apps › Messages › Keep Messages','Change Forever → 1 Year (or 30 Days)']);

  // 5) Nuclear option only when genuinely full.
  if(freeGB<10) html+=fixBlock('High','Back up (encrypted) → erase → restore',
    'When System Data stays bloated, restoring rebuilds the filesystem clean — the most thorough fix. This tool measures the before/after for you.',
    ['Finder: connect, tick "Encrypt local backup", Back Up Now','Verify it finished, then Settings › General › Transfer or Reset iPhone › Erase All Content and Settings','Restore from that backup','Re-scan — used space should drop sharply']);

  html+=`<p class="muted" style="margin-top:6px">Order: clear logs &amp; offload apps → measure → Apple Intelligence → erase+restore only if still full.</p></div>`;
  return html;
}

function errorCard(rep){
  if(rep.error==='no_tools') return `<div class="card err"><b>libimobiledevice isn't installed yet.</b><br><br>
    Open Terminal and run the one-time setup:<br><code>brew install libimobiledevice</code><br>
    then come back and scan again.</div>`;
  if(rep.error==='no_device') return `<div class="card err"><b>No iPhone detected.</b><br><br>
    • Plug the iPhone into this Mac with a cable (not just charging from a hub)<br>
    • Unlock the phone<br>
    • If a <b>"Trust This Computer?"</b> prompt appears, tap <b>Trust</b> and enter your passcode<br>
    Then scan again.</div>`;
  if(rep.error==='read_failed') return `<div class="card err"><b>Found the device but couldn't read it.</b><br><br>
    Almost always this means the phone hasn't trusted this Mac yet. Unlock it, tap <b>Trust</b>, then scan again.<br>
    <span class="muted">Detail: ${esc(rep.reason||'')}</span></div>`;
  return `<div class="card err">Unexpected error: ${esc(JSON.stringify(rep))}</div>`;
}
function esc(s){return String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));}

/* ---------------- Tabs ---------------- */
const _tabInit={apps:()=>loadApps(), explore:()=>loadExplore('')};
const _tabLoaded={};
function tab(id,btn){
  document.querySelectorAll('.tab').forEach(t=>t.classList.remove('on'));
  document.getElementById(id).classList.add('on');
  document.querySelectorAll('.tabs button').forEach(b=>b.classList.remove('on'));
  btn.classList.add('on');
  const t=document.getElementById('mainTitle');
  if(t){ const nm=btn.getAttribute('data-tab')||id; t.textContent=nm.charAt(0).toUpperCase()+nm.slice(1); }
  // Lazy-load each tab ONCE so switching away and back keeps its state.
  if(_tabInit[id] && !_tabLoaded[id]){ _tabLoaded[id]=true; _tabInit[id](); }
}
function reloadTab(id){ _tabLoaded[id]=true; _tabInit[id] && _tabInit[id](); }

/* ---------------- Apps ---------------- */
async function loadApps(){
  const out=document.getElementById('appsOut');
  out.innerHTML='<p class="muted"><span class="spin"></span>Reading installed apps…</p>';
  try{
    const d=await (await fetch('/api/apps')).json();   // fast: names only
    if(d.error==='need_ideviceinstaller'){out.innerHTML=`<div class="err">The app manager needs <b>ideviceinstaller</b> or <b>pymobiledevice3</b>. Re-run <code>Install.command</code>.</div>`;return;}
    if(d.error==='no_device'){out.innerHTML='<div class="err">No iPhone detected. Plug it in, unlock, tap Trust.</div>';return;}
    if(d.error){out.innerHTML=`<div class="err">Could not list apps: ${esc(d.error)}</div>`;return;}
    if(!d.apps||!d.apps.length){out.innerHTML='<p class="muted">No user apps reported.</p>';return;}

    const hasPmd3 = d.backend==='pymobiledevice3';
    // Render the list INSTANTLY with names; sizes fill in afterwards.
    const banner=`<div id="sizeBanner"></div>`;
    const rows=d.apps.map(a=>`
      <div class="approw" data-id="${esc(a.id)}">
        <div class="nm"><b>${esc(a.name)}</b><span>${esc(a.id)}${a.version?' · v'+esc(a.version):''}</span></div>
        <span class="sz" id="appsz_${cssid(a.id)}" data-bytes="">${hasPmd3?'<span class="muted">…</span>':''}</span>
        ${hasPmd3?'':`<button class="szbtn measbtn" data-bundle="${esc(a.id)}" title="Measure real size incl. cache" onclick="measureApp('${esc(a.id)}',this)">📏</button>`}
        <button class="szbtn" title="See inside this app" onclick="browseApp('${esc(a.id)}','${esc(a.name)}','')">🔍</button>
        <button class="del" onclick="uninstall('${esc(a.id)}','${esc(a.name)}',this)">Uninstall</button>
      </div>`).join('');

    if(hasPmd3){
      out.innerHTML=`<div id="storageMap"></div>`+banner+`<div id="appList">${rows}</div>`;
      document.getElementById('sizeBanner').innerHTML=`<div class="warn"><span class="spin"></span> Calculating exact sizes (app + data + cache) on the device — this can take up to a minute. The list is usable now; sizes fill in and re-sort when ready.</div>`;
      fetchExactSizes();   // background
    } else {
      const note=`<div class="warn"><b>Exact sizes need pymobiledevice3.</b> Re-run <code>Install.command</code> to add it (installs into the local virtualenv). Until then, <b>📏</b> measures by walking each app's sandbox over USB.</div>`;
      out.innerHTML=note+`<button class="btn sec" onclick="measureAll(this)" style="margin-bottom:10px">📏 Measure all app sizes (live, slow)</button><div id="appList">${rows}</div>`;
    }
  }catch(e){out.innerHTML='<div class="err">Request failed — is the app still running in Terminal?</div>';}
}
async function fetchExactSizes(){
  const banner=document.getElementById('sizeBanner');
  try{
    const d=await (await fetch('/api/appsizes')).json();   // slow: device-computed
    if(!d.apps){banner.innerHTML=`<div class="warn">Couldn't calculate exact sizes${d.error?': '+esc(d.error):''}. The list still works; use uninstall→re-scan to size an app.</div>`;return;}
    const m={}; d.apps.forEach(a=>m[a.id]=a);
    const list=document.getElementById('appList');
    list.querySelectorAll('.approw').forEach(row=>{
      const a=m[row.dataset.id]; if(!a) return;
      const cell=row.querySelector('.sz');
      cell.innerHTML=`<b>${hsize(a.bytes)}</b>`;
      cell.title=`${hsize(a.static||0)} app + ${hsize(a.dynamic||0)} data/cache`;
      cell.dataset.bytes=a.bytes;
    });
    // sort biggest-first
    [...list.children].sort((x,y)=>(parseFloat(y.querySelector('.sz').dataset.bytes||'-1'))-(parseFloat(x.querySelector('.sz').dataset.bytes||'-1'))).forEach(r=>list.appendChild(r));
    const total=d.apps.reduce((s,a)=>s+(a.bytes||0),0);
    banner.innerHTML=`<div class="ok-toast">Exact sizes from the device (app + data + cache), the same totals Settings shows. ${d.apps.length} apps · ${fmt(total)} combined — sorted biggest-first.</div>`;
    buildStorageMap(total, d.apps.length);
  }catch(e){banner.innerHTML='<div class="warn">Exact-size calculation timed out. The list still works; use uninstall→re-scan to size an app.</div>';}
}
// The bundled picture: apps + photos/media + System Data + iOS + free = your whole phone.
async function buildStorageMap(appsTotal, appsCount){
  const map=document.getElementById('storageMap'); if(!map) return;
  map.innerHTML='<div class="card"><span class="muted"><span class="spin"></span> Building storage map…</span></div>';
  try{
    const rep=await (await fetch('/api/storage')).json();
    if(!rep.ok||!rep.bytes){map.innerHTML='';return;}
    const b=rep.bytes;
    const cap=b.total||((b.data_cap||0)+(b.used_system||0));
    const ios=b.used_system||0, sysdata=b.purgeable||0, free=b.real_free||0;
    const photos=Math.max((b.user_data_used||0)-appsTotal,0); // media+files residual
    const rowsData=[
      ['System (iOS)', ios, 'var(--gray)', ''],
      ['Apps ('+appsCount+')', appsTotal, 'var(--red)', ''],
      ['Photos, media & files', photos, 'var(--orange)', 'explore:PhotoData'],
      ['Other / System Data', sysdata, 'var(--purple)', 'explore:'],
      ['Free', free, 'var(--free)', ''],
    ];
    const segs=rowsData.map(r=>r[1]>0?`<div style="flex:${r[1]};background:${r[2]}"></div>`:'').join('');
    const rows=rowsData.map(r=>`
      <div class="kv"><span class="k"><span style="display:inline-block;width:10px;height:10px;border-radius:2px;background:${r[2]};margin-right:7px"></span>${r[0]}${r[3]?` <a class="cseg" onclick="mapAction('${r[3]}')">explore →</a>`:''}</span>
      <span class="v">${fmt(r[1])}</span></div>`).join('');
    map.innerHTML=`<div class="card"><h2>Storage map — your whole phone, bundled</h2>
      <div class="gauge" style="height:30px">${segs}</div>
      ${rows}
      <p class="muted" style="margin-top:10px">Bundled from device accounting: apps measured exactly, "Photos, media &amp; files" is the rest of your real user data, System Data is the purgeable cache pile. "explore →" opens what's browsable; the OS portion of System Data stays sealed by iOS.</p></div>`;
  }catch(e){map.innerHTML='';}
}
function mapAction(cmd){
  if(cmd.indexOf('explore:')===0) goExplore(cmd.slice(8));
}
function goExplore(path){
  _tabLoaded.explore=true;   // prevent tab() from auto-resetting to root
  const btn=document.querySelector('.tabs button[data-tab="explore"]');
  if(btn){ tab('explore',btn); }
  loadExplore(path||'');
}
async function measureApp(bundle,btn){
  btn.disabled=true;btn.innerHTML='<span class="spin"></span>';
  const cell=document.getElementById('appsz_'+cssid(bundle));
  try{
    const d=await (await fetch('/api/appdirsize?bundle='+encodeURIComponent(bundle))).json();
    if(d.error){cell.innerHTML='<span class="muted">err</span>';}
    else if(d.mode==='no access'){cell.innerHTML='<span class="muted">🔒 sandbox sealed</span>';cell.dataset.bytes='-1';}
    else{
      const partial = d.mode&&d.mode.indexOf('partial')>=0;
      cell.innerHTML=`<b>${hsize(d.bytes)}</b>${d.complete?'':'+'} <span class="muted">${partial?'· partial':'· incl. cache'}</span>`;
      cell.dataset.bytes=d.bytes;cell.style.color=partial?'var(--amber)':'var(--green)';
    }
    btn.style.display='none';
  }catch(e){btn.disabled=false;btn.innerHTML='📏';}
}
async function measureAll(btn){
  btn.disabled=true;btn.innerHTML='<span class="spin"></span>Measuring every app live…';
  const btns=[...document.querySelectorAll('.measbtn')].filter(b=>b.style.display!=='none');
  let i=0;
  for(const b of btns){ i++; btn.innerHTML=`<span class="spin"></span>Measuring ${i}/${btns.length}…`; await measureApp(b.dataset.bundle,b); }
  // sort rows by measured size (desc), unknown last
  const list=document.getElementById('appList');
  const rows=[...list.children];
  rows.sort((x,y)=>{
    const bx=parseFloat(x.querySelector('.sz').dataset.bytes||'-2');
    const by=parseFloat(y.querySelector('.sz').dataset.bytes||'-2');
    return by-bx;
  });
  rows.forEach(r=>list.appendChild(r));
  btn.innerHTML='✓ Measured — sorted by size';
}
async function browseApp(bundle,name,path){
  const out=document.getElementById('appsOut');
  out.innerHTML=`<button class="btn sec" onclick="loadApps()">← Back to app list</button>
    <div class="card" style="margin-top:10px"><h2>Inside ${esc(name)}</h2>
    <div id="appBrowseOut"><p class="muted"><span class="spin"></span>Opening sandbox…</p></div></div>`;
  const bo=document.getElementById('appBrowseOut');
  try{
    const d=await (await fetch('/api/appbrowse?bundle='+encodeURIComponent(bundle)+'&path='+encodeURIComponent(path))).json();
    if(d.error==='need_afcclient'){bo.innerHTML='<div class="err">Needs afcclient — brew reinstall --HEAD libimobiledevice</div>';return;}
    if(d.error==='app_no_access'){bo.innerHTML=`<div class="warn">${esc(d.note)}</div>`;return;}
    if(d.error){bo.innerHTML=`<div class="err">${esc(d.error)} ${esc(d.reason||'')}</div>`;return;}
    const segs=relpath(d.path).split('/').filter(Boolean);
    let acc='',crumb=`<span class="cseg" onclick="browseApp('${esc(bundle)}','${esc(name)}','')">${esc(name)}</span>`;
    segs.forEach(s=>{acc=(acc?acc+'/':'')+s;crumb+=` / <span class="cseg" onclick="browseApp('${esc(bundle)}','${esc(name)}','${esc(acc)}')">${esc(s)}</span>`;});
    const rows=d.entries.map(e=>{
      const child=(relpath(d.path)?relpath(d.path)+'/':'')+e.name;
      if(e.kind==='dir') return `<div class="frow dir">
        <span class="ic" onclick="browseApp('${esc(bundle)}','${esc(name)}','${esc(child)}')">📁</span>
        <span class="fn" onclick="browseApp('${esc(bundle)}','${esc(name)}','${esc(child)}')">${esc(e.name)}</span>
        <span class="fsz" id="asz_${cssid(child)}">${e.bytes?hsize(e.bytes):'—'}</span>
        <button class="szbtn" onclick="calcAppSize('${esc(bundle)}','${esc(child)}',this)">Σ</button></div>`;
      return `<div class="frow"><span class="ic">📄</span><span class="fn">${esc(e.name)}</span><span class="fsz">${hsize(e.bytes)}</span></div>`;
    }).join('');
    bo.innerHTML=`<div class="muted" style="margin-bottom:6px">Showing: <b>${esc(d.mode)}</b></div>
      <div class="crumb">${crumb}</div>${rows||'<p class="muted">(empty)</p>'}${d.truncated?'<p class="muted">First 500 items.</p>':''}`;
  }catch(e){bo.innerHTML='<div class="err">Request failed.</div>';}
}
async function calcAppSize(bundle,path,btn){
  btn.disabled=true;btn.innerHTML='…';
  const cell=document.getElementById('asz_'+cssid(path));
  try{
    const d=await (await fetch('/api/appdirsize?bundle='+encodeURIComponent(bundle)+'&path='+encodeURIComponent(path))).json();
    if(d.bytes!=null){cell.textContent=hsize(d.bytes)+(d.complete?'':'+');cell.style.color='var(--green)';}
    btn.style.display='none';
  }catch(e){btn.disabled=false;btn.innerHTML='Σ';}
}
async function uninstall(bundle,name,btn){
  if(!confirm(`Uninstall "${name}"?\n\nThis removes the app and ALL its local data/cache from the phone. You can reinstall it from the App Store afterwards.`)) return;
  btn.disabled=true;btn.textContent='Removing…';
  try{
    const d=await (await fetch('/api/uninstall?confirm=1&bundle='+encodeURIComponent(bundle),{headers:{'X-ISI-Action':'1'}})).json();
    if(d.ok){btn.textContent='Removed ✓';btn.style.background='var(--green-bg)';btn.style.color='var(--green)';}
    else{btn.disabled=false;btn.textContent='Uninstall';alert('Could not uninstall: '+(d.err||d.error||'unknown'));}
  }catch(e){btn.disabled=false;btn.textContent='Uninstall';alert('Request failed.');}
}

/* ---------------- Logs ---------------- */
async function previewLogs(){
  const out=document.getElementById('logsOut');const btn=document.getElementById('logPrevBtn');
  btn.disabled=true;btn.innerHTML='<span class="spin"></span>Reading…';
  try{
    const d=await (await fetch('/api/logs/list')).json();
    if(d.error){out.innerHTML=`<div class="err">${esc(d.error==='need_tool'?'idevicecrashreport not found — run: brew reinstall --HEAD libimobiledevice':d.error)}</div>`;}
    else if(!d.count){out.innerHTML='<div class="ok-toast">No crash/diagnostic logs on the device right now — nothing to clear.</div>';}
    else{out.innerHTML=`<p class="muted" style="margin:10px 0 4px">${d.count} log files · ${hsize(d.bytes)} total. They stay on the phone until you click Clear.</p>`+
      d.files.map(f=>`<div class="frow"><span class="ic">📄</span><span class="fn">${esc(f.name)}</span><span class="fsz">${hsize(f.bytes)}</span></div>`).join('');}
  }catch(e){out.innerHTML='<div class="err">Request failed.</div>';}
  btn.disabled=false;btn.innerHTML='👁 Preview logs on device';
}
async function clearLogs(){
  if(!confirm('Clear crash & diagnostic logs from the phone?\n\nThey are copied off and immediately discarded (not kept, not uploaded). This frees the log portion of System Data.')) return;
  const btn=document.getElementById('logBtn');const out=document.getElementById('logsOut');
  btn.disabled=true;btn.innerHTML='<span class="spin"></span>Clearing…';
  try{
    const d=await (await fetch('/api/logs/clear?confirm=1',{headers:{'X-ISI-Action':'1'}})).json();
    if(d.error==='no_device'){out.innerHTML='<div class="err">No iPhone detected.</div>';}
    else if(d.ok){out.innerHTML=`<div class="ok-toast">Cleared <b>${d.count}</b> log files (${hsize(d.bytes)}) from the device. Re-scan in Overview to see the change.</div>`;}
    else{out.innerHTML=`<div class="err">Could not clear logs: ${esc(d.err||'unknown')}<br><span class="muted">If it mentions idevicecrashreport, that tool ships with libimobiledevice — try <code>brew reinstall --HEAD libimobiledevice</code>.</span></div>`;}
  }catch(e){out.innerHTML='<div class="err">Request failed.</div>';}
  btn.disabled=false;btn.textContent='Clear logs from device';
}

/* ---------------- Explore ---------------- */
function relpath(p){return p.replace(/^\//,'');}
function breadcrumb(p){
  const parts=relpath(p).split('/').filter(Boolean);
  let acc='', html=`<span class="cseg" onclick="loadExplore('')">root</span>`;
  parts.forEach(seg=>{acc=(acc?acc+'/':'')+seg;
    html+=` / <span class="cseg" onclick="loadExplore('${esc(acc)}')">${esc(seg)}</span>`;});
  return `<div class="crumb">${html}</div>`;
}
async function loadExplore(path){
  const out=document.getElementById('exploreOut');
  out.innerHTML='<p class="muted"><span class="spin"></span>Reading…</p>';
  try{
    const d=await (await fetch('/api/explore?path='+encodeURIComponent(path))).json();
    if(d.error==='need_afcclient'){out.innerHTML=`<div class="err">${esc(d.note||'Needs afcclient.')}<br><code>brew reinstall --HEAD libimobiledevice</code></div>`;return;}
    if(d.error==='no_device'){out.innerHTML='<div class="err">No iPhone detected. Plug in, unlock, tap Trust.</div>';return;}
    if(d.error){out.innerHTML=`${breadcrumb(d.path||'/')}<div class="err">Could not read this folder: ${esc(d.error)} ${esc(d.reason||'')}</div>`;return;}
    if(d.is_file){out.innerHTML=`${breadcrumb(d.path)}<div class="card" style="margin-top:10px">📄 <b>${esc(d.path.split('/').pop())}</b><div class="muted" style="margin-top:6px">File · ${hsize(d.bytes)}</div></div>`;return;}
    const rows=d.entries.map(e=>{
      const child=(relpath(d.path)?relpath(d.path)+'/':'')+e.name;
      if(e.kind==='dir') return `<div class="frow dir">
        <span class="ic" onclick="loadExplore('${esc(child)}')">📁</span>
        <span class="fn" onclick="loadExplore('${esc(child)}')">${esc(e.name)}</span>
        <span class="fsz" id="sz_${cssid(child)}">${e.bytes?hsize(e.bytes):'—'}</span>
        <button class="szbtn" onclick="calcSize('${esc(child)}',this)">Σ</button></div>`;
      return `<div class="frow"><span class="ic">📄</span><span class="fn">${esc(e.name)}</span><span class="fsz">${hsize(e.bytes)}</span></div>`;
    }).join('');
    const note = d.truncated? '<p class="muted">Showing first 500 items.</p>':'';
    out.innerHTML=breadcrumb(d.path)+(rows||'<p class="muted">(empty folder)</p>')+note;
  }catch(e){out.innerHTML='<div class="err">Request failed — is the app still running?</div>';}
}
function cssid(s){return s.replace(/[^a-zA-Z0-9]/g,'_');}
async function calcSize(path,btn){
  btn.disabled=true;btn.innerHTML='…';
  const cell=document.getElementById('sz_'+cssid(path));
  try{
    const d=await (await fetch('/api/dirsize?path='+encodeURIComponent(path))).json();
    if(d.bytes!=null){cell.textContent=hsize(d.bytes)+(d.complete?'':'+');cell.style.color='var(--green)';}
    btn.style.display='none';
  }catch(e){btn.disabled=false;btn.innerHTML='Σ';}
}
