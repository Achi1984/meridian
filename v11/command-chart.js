const DAY=86400000, STEP=300000;
const money=new Intl.NumberFormat('de-AT',{style:'currency',currency:'USD',currencyDisplay:'code'});
const signed=new Intl.NumberFormat('de-AT',{signDisplay:'exceptZero',minimumFractionDigits:2,maximumFractionDigits:2});
const stamp=t=>new Date(t).toLocaleString('de-AT',{timeZone:'Europe/Vienna',day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'});

export function mountCommandChart(card,value,note,access,now) {
  const doc=card.ownerDocument;
  function element(tag,cls,text=''){
    const node=doc.createElement(tag);node.className=cls;node.textContent=text;return node;
  }
  const change=element('p','command-change');
  const ranges=element('div','command-ranges');
  const coverage=element('small','command-coverage');
  const canvas=element('canvas','command-trend');
  const detail=element('p','command-detail');
  const foot=element('small','command-stamp');
  const source=element('p','command-sources','Pionex · Ledger · OKX');
  canvas.style.height='152px';
  canvas.tabIndex=0;
  canvas.setAttribute('aria-label','Gesamtvermögen in USD. Mit Pfeiltasten Messpunkte auswählen.');
  canvas.setAttribute('role','img');
  detail.setAttribute('aria-live','polite');
  card.insertBefore(source,value.nextSibling);
  card.append(change,ranges,coverage,canvas,detail,foot);
  let days=7, points=[], live=null, missing=[], selected=null, controller=null, nextRead=0, failed=false;
  let visible=[], frame=null;
  for(const [n,label] of [[1,'24 h'],[7,'7 T'],[30,'30 T']]){
    const b=element('button','',label);b.type='button';b.dataset.days=String(n);
    b.onclick=()=>{days=n;selected=null;draw();};ranges.append(b);
  }
  function draw(){
    if(!access.isUnlocked())return;
    const t=now(), start=t-days*DAY;
    const archived=points.findLast(row=>row[1]!==null);
    const last=live && (!archived || live[0]>=archived[0]) ? live : archived;
    let rows=points;
    if(last && last===live && live[0]<=t){
      // A newer incomplete archive row can follow the last full live valuation.
      const following=points.findIndex(([at])=>at>=live[0]);
      rows=following<0?[...points,live]:[
        ...points.slice(0,following),live,...points.slice(following+Number(points[following][0]===live[0]))
      ];
    }
    visible=rows.filter(([at,v])=>at>=start && at<=t && v!==null);
    value.textContent=last?money.format(last[1]):'—';
    note.textContent=missing.length?'Aktuelle Bewertung fehlt · '+missing.join(', '):'';
    note.hidden=!note.textContent;
    foot.textContent=last?'Zuletzt vollständig bewertet am '+stamp(last[0])+' Wien':'';
    for(const b of ranges.children)b.setAttribute('aria-pressed',String(Number(b.dataset.days)===days));
    const first=visible[0],end=visible.at(-1);
    change.textContent='';
    coverage.textContent='';
    frame=null;
    if(first && end && end[0]>first[0]){
      const delta=end[1]-first[1];
      change.textContent=signed.format(delta)+' USD'+(first[1]>0?' ('+signed.format(100*delta/first[1])+' %)' :'');
      change.dataset.sign=delta>0?'up':delta<0?'down':'flat';
    }
    canvas.hidden=visible.length<2;
    if(canvas.hidden){
      detail.textContent=failed?'Gesamtverlauf vorübergehend nicht verfügbar':'Gesamtverlauf wird aufgebaut';
      return;
    }
    const span=end[0]-first[0];
    const minutes=Math.floor(span/60000);
    const duration=[Math.floor(minutes/1440)+' T',Math.floor(minutes%1440/60)+' h',minutes%60+' min']
      .filter(part=>!part.startsWith('0 ')).join(' ')||'< 1 min';
    coverage.textContent='Messzeitraum '+duration+' · Auswahl '+(days===1?'24 h':days+' T');
    change.title='Veränderung zwischen den vollständigen Bewertungen vom '+stamp(first[0])+' und '+stamp(end[0])+' Wien';
    const w=Math.max(1,canvas.clientWidth),h=152,dpr=doc.defaultView.devicePixelRatio||1;
    canvas.width=w*dpr;canvas.height=h*dpr;
    const ctx=canvas.getContext('2d');ctx.scale(dpr,dpr);
    const from=first[0],to=end[0];
    const vals=visible.map(r=>r[1]),min=Math.min(...vals),max=Math.max(...vals);
    const pad=Math.max((max-min)*.08,.01),lo=Math.max(0,min-pad),hi=max+pad;
    const axis=new Intl.NumberFormat('de-AT',{maximumFractionDigits:hi-lo<3?2:0});
    ctx.font='11px system-ui';ctx.textBaseline='middle';
    const left=Math.ceil(Math.max(ctx.measureText(axis.format(lo)).width,ctx.measureText(axis.format(hi)).width))+8;
    const right=w-5,top=16,bottom=h-23;
    if(right<=left)return;
    const x=at=>left+(at-from)/(to-from)*(right-left);
    const y=v=>bottom-(v-lo)/(hi-lo)*(bottom-top);
    frame={from,to,left,right};
    ctx.fillStyle='#b9ccdc';ctx.fillText('USD',0,6);
    for(const level of [hi,(hi+lo)/2,lo]){
      const yy=y(level);
      ctx.fillStyle='#b9ccdc';ctx.fillText(axis.format(level),0,yy);
      ctx.strokeStyle='#304456';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(left,yy);ctx.lineTo(right,yy);ctx.stroke();
    }
    const label=at=>new Date(at).toLocaleString('de-AT',{timeZone:'Europe/Vienna',day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'});
    ctx.fillStyle='#b9ccdc';ctx.fillText(label(from),left,h-7);
    ctx.textAlign='right';ctx.fillText(label(to),right,h-7);ctx.textAlign='left';

    // Summarize actual measurements in time buckets. No segment crosses a missing archive slot.
    const bucketMs=Math.max(STEP,Math.ceil(span/Math.max(1,Math.floor((right-left)/6))/STEP)*STEP);
    let bucket=null,prev=null,gaps=0;
    function flush(){
      if(!bucket)return;
      const xx=x(bucket.last[0]);
      ctx.strokeStyle='#83cfff';ctx.fillStyle='#9adaff';ctx.lineWidth=2;
      if(prev){
        ctx.beginPath();ctx.moveTo(x(prev[0]),y(prev[1]));ctx.lineTo(xx,y(bucket.last[1]));ctx.stroke();
      }
      if(bucket.high>bucket.low){
        ctx.strokeStyle='#649ab7';ctx.lineWidth=2.5;
        ctx.beginPath();ctx.moveTo(xx,y(bucket.low));ctx.lineTo(xx,y(bucket.high));ctx.stroke();
      }
      if(!prev || bucket.last===end){ctx.beginPath();ctx.arc(xx,y(bucket.last[1]),2,0,Math.PI*2);ctx.fill();}
      prev=bucket.last;bucket=null;
    }
    let previousAt=null;
    for(const point of rows){
      const [at,v]=point;
      if(at<from||at>to)continue;
      if(v===null || previousAt!==null && Math.floor(at/STEP)-Math.floor(previousAt/STEP)>1){
        flush();
        if(prev)gaps++;
        prev=null;previousAt=null;
      }
      if(v===null)continue;
      const index=Math.floor((at-from)/bucketMs);
      if(bucket?.index!==index){flush();bucket={index,low:v,high:v,last:point};}
      bucket.low=Math.min(bucket.low,v);bucket.high=Math.max(bucket.high,v);
      bucket.last=point;previousAt=at;
    }
    flush();
    const focus=visible.find(r=>r[0]===selected);
    if(focus){
      ctx.fillStyle='#fff';ctx.beginPath();ctx.arc(x(focus[0]),y(focus[1]),4,0,Math.PI*2);ctx.fill();
    }
    detail.textContent=focus?stamp(focus[0])+' Wien · '+money.format(focus[1]):
      (bucketMs>STEP?'Spanne und letzter Wert je '+Math.round(bucketMs/60000)+' min':'Messwerte je 5 min')+
      (gaps?' · '+gaps+(gaps===1?' Datenlücke':' Datenlücken'):'')+(failed?' · Aktualisierung fehlgeschlagen':'');

  }
  function inspect(e){
    if(!frame || !visible.length)return;
    const at=frame.from+(e.clientX-canvas.getBoundingClientRect().left-frame.left)/(frame.right-frame.left)*(frame.to-frame.from);
    selected=visible.reduce((a,b)=>Math.abs(a[0]-at)<=Math.abs(b[0]-at)?a:b)[0];draw();
  }
  canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);inspect(e);};
  canvas.onpointermove=e=>{if(e.buttons)inspect(e);};
  canvas.onkeydown=e=>{
    if(!['ArrowLeft','ArrowRight'].includes(e.key)||!visible.length)return;
    e.preventDefault();const i=visible.findIndex(r=>r[0]===selected);
    selected=visible[Math.max(0,Math.min(visible.length-1,(i<0?visible.length:i)+(e.key==='ArrowRight'?1:-1)))][0];draw();
  };
  async function load(){
    const token=access.getToken();if(!token||controller||now()<nextRead||doc.hidden)return;
    const req=new AbortController();controller=req;nextRead=now()+60000;
    const timer=setTimeout(()=>req.abort(),10000);
    try{
      const r=await fetch('https://p01--achi-meridian--ttvk44grdlp7.code.run/api/private/command-history',{
        headers:{authorization:'Bearer '+token},credentials:'omit',cache:'no-store',redirect:'error',referrerPolicy:'no-referrer',signal:req.signal});
      if(controller!==req||token!==access.getToken())return;
      if(r.status===401||r.status===403){access.lock();return;}
      if(!r.ok)throw Error();
      const j=await r.json();
      if(controller!==req||token!==access.getToken())return;
      if(j.private!==true||!Array.isArray(j.points)||j.points.length>10000||
        !j.points.every((p,i)=>Array.isArray(p)&&Number.isSafeInteger(p[0])&&(!i||p[0]>j.points[i-1][0])&&(p[1]===null||Number.isFinite(p[1])&&p[1]>=0)))throw Error();
      points=j.points;failed=false;
    }catch{if(controller===req)failed=true;}
    finally{clearTimeout(timer);if(controller===req){controller=null;draw();}}
  }
  function clear(){
    controller?.abort();controller=null;points=[];visible=[];live=null;selected=null;frame=null;nextRead=0;failed=false;change.title='';
    value.textContent='—';change.textContent='';detail.textContent='';coverage.textContent='';foot.textContent='';note.textContent='';canvas.width=1;canvas.hidden=true;
  }
  const observer=new ResizeObserver(()=>draw());observer.observe(card);
  const timer=setInterval(()=>{if(access.isUnlocked()&&!doc.hidden){void load();draw();}},60000);
  return {update(total,absent){
    if(!access.isUnlocked()){clear();return;}
    missing=absent;
    if(Number.isFinite(total) && missing.length===0 && live?.[1]!==total)live=[now(),total];
    void load();draw();
  },dispose(){clearInterval(timer);observer.disconnect();clear();}};
}
