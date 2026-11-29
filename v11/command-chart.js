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
  const canvas=element('canvas','command-trend');
  const detail=element('p','command-detail');
  const foot=element('small','command-stamp');
  const source=element('p','command-sources','Pionex · Ledger · OKX');
  canvas.tabIndex=0;
  canvas.setAttribute('aria-label','Gesamtvermögen in USD. Mit Pfeiltasten Messpunkte auswählen.');
  canvas.setAttribute('role','img');
  detail.setAttribute('aria-live','polite');
  card.insertBefore(source,value.nextSibling);
  card.append(change,ranges,canvas,detail,foot);
  let days=7, points=[], live=null, missing=[], selected=null, controller=null, nextRead=0, failed=false;
  let visible=[], frame=null;
  for(const [n,label] of [[1,'24 h'],[7,'7 T'],[30,'30 T']]){
    const b=element('button','',label);b.type='button';b.dataset.days=String(n);
    b.onclick=()=>{days=n;selected=null;draw();};ranges.append(b);
  }
  function draw(){
    if(!access.isUnlocked())return;
    const t=now(), start=t-days*DAY;
    const rows=points;
    const archived=rows.findLast(row=>row[1]!==null);
    const last=live && (!archived || live[0]>=archived[0]) ? live : archived;
    visible=rows.filter(([at,v])=>at>=start && at<=t && v!==null);
    value.textContent=last?money.format(last[1]):'—';
    note.textContent=missing.length?'Aktuelle Bewertung fehlt · '+missing.join(', '):'';
    note.hidden=!note.textContent;
    foot.textContent=last?'Zuletzt vollständig bewertet am '+stamp(last[0])+' Wien':'';
    for(const b of ranges.children)b.setAttribute('aria-pressed',String(Number(b.dataset.days)===days));
    const first=visible[0],end=visible.at(-1);
    change.textContent='';
    if(first && end && end[0]>first[0]){
      const delta=end[1]-first[1];
      const period=first[0]-start<=2*STEP?(days===1?'in 24 h':'in '+days+' Tagen'):'seit '+stamp(first[0]);
      change.textContent=signed.format(delta)+' USD'+(first[1]>0?' ('+signed.format(100*delta/first[1])+' %)':'')+' · '+period;
      change.dataset.sign=delta>0?'up':delta<0?'down':'flat';
    }
    canvas.hidden=visible.length<2;
    if(canvas.hidden){
      detail.textContent=failed?'Gesamtverlauf vorübergehend nicht verfügbar':'Gesamtverlauf wird aufgebaut';
      return;
    }
    const w=Math.max(1,canvas.clientWidth),h=126,dpr=doc.defaultView.devicePixelRatio||1;
    canvas.width=w*dpr;canvas.height=h*dpr;
    const ctx=canvas.getContext('2d');ctx.scale(dpr,dpr);
    const from=Math.max(start,first[0]), x=at=>7+(at-from)/Math.max(t-from,1)*(w-14);
    frame={from,to:t,width:w};
    const vals=visible.map(r=>r[1]),min=Math.min(...vals),max=Math.max(...vals);
    const y=v=>max===min?h/2:10+(max-v)/(max-min)*(h-20);
    ctx.strokeStyle='#2c4057';ctx.lineWidth=1;
    for(const yy of [10,h/2,h-10]){ctx.beginPath();ctx.moveTo(0,yy);ctx.lineTo(w,yy);ctx.stroke();}
    ctx.strokeStyle='#8bd2ff';ctx.fillStyle='#8bd2ff';ctx.lineWidth=2;
    let prev=null;
    for(const [at,v] of rows){
      if(at<from || at>t || v===null){prev=null;continue;}
      if(prev && at-prev[0]<STEP*1.7){ctx.beginPath();ctx.moveTo(x(prev[0]),y(prev[1]));ctx.lineTo(x(at),y(v));ctx.stroke();}
      ctx.beginPath();ctx.arc(x(at),y(v),1.6,0,Math.PI*2);ctx.fill();prev=[at,v];
    }
    const focus=visible.find(r=>r[0]===selected);
    if(focus){ctx.beginPath();ctx.arc(x(focus[0]),y(focus[1]),4,0,Math.PI*2);ctx.fill();}
    detail.textContent=focus?stamp(focus[0])+' Wien · '+money.format(focus[1]):stamp(from)+' – '+stamp(t)+' Wien';
  }
  function inspect(e){
    if(!frame || !visible.length)return;
    const at=frame.from+(e.clientX-canvas.getBoundingClientRect().left-7)/(Math.max(frame.width-14,1))*(frame.to-frame.from);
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
    controller?.abort();controller=null;points=[];visible=[];live=null;selected=null;frame=null;nextRead=0;failed=false;
    value.textContent='—';change.textContent='';detail.textContent='';foot.textContent='';note.textContent='';canvas.width=1;canvas.hidden=true;
  }
  const observer=new ResizeObserver(()=>draw());observer.observe(card);
  const timer=setInterval(()=>{if(access.isUnlocked()&&!doc.hidden){void load();draw();}},60000);
  return {update(total,absent){
    if(!access.isUnlocked()){clear();return;}
    missing=absent;
    if(Number.isFinite(total) && (missing.length===0 && live?.[1]!==total || !live))live=[now(),total];
    void load();draw();
  },dispose(){clearInterval(timer);observer.disconnect();clear();}};
}
