const DAY=86400000, STEP=300000;
const money=new Intl.NumberFormat('de-AT',{style:'currency',currency:'USD',currencyDisplay:'code'});
const signed=new Intl.NumberFormat('de-AT',{signDisplay:'exceptZero',minimumFractionDigits:2,maximumFractionDigits:2});
const stamp=new Intl.DateTimeFormat('de-AT',{timeZone:'Europe/Vienna',day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'}).format;
const clock=new Intl.DateTimeFormat('de-AT',{timeZone:'Europe/Vienna',hour:'2-digit',minute:'2-digit'});
const date=new Intl.DateTimeFormat('de-AT',{timeZone:'Europe/Vienna',day:'2-digit',month:'2-digit'});

function priceScale(min,max){
  const padding=Math.max((max-min)*.06,.01,max*Number.EPSILON*32);
  const lo=Math.max(0,min-padding),hi=Math.min(Number.MAX_VALUE,max+padding);
  const target=(hi-lo)/4;
  const unit=10**Math.floor(Math.log10(target));
  const step=Math.max(.01,([1,2,2.5,5,10].find(n=>n*unit>=target)??10)*unit);
  const ticks=[];
  for(let i=Math.ceil(lo/step),last=Math.floor(hi/step);i<=last;i++)ticks.push(i*step);
  const digits=step<1?Math.min(2,Math.ceil(-Math.log10(step))+1):step%1?1:0;
  const format=new Intl.NumberFormat('de-AT',{maximumFractionDigits:digits});
  return {lo,hi,ticks,format};
}

function timeAxis(ctx,from,to,left,right){
  const short=to-from<2*DAY;
  const format=short?clock:date;
  const first=format.format(from),last=format.format(to);
  const labels=[[first,left]];
  const lastStart=right-ctx.measureText(last).width;
  if(lastStart<=left+ctx.measureText(first).width+8)return labels;
  labels.push([last,lastStart]);
  const span=to-from;
  // Align intraday ticks to whole Vienna hours; collect calendar changes in
  // Vienna so a DST transition never shifts a multi-day tick to the wrong date.
  const hour=3600000;
  const stride=short?Math.max(1,Math.ceil(span/hour/4)):1;
  let occupied=left+ctx.measureText(first).width;
  let previousDate=date.format(from);
  for(let at=(Math.floor(from/hour)+1)*hour;at<to;at+=hour){
    const localDate=date.format(at);
    const newDate=localDate!==previousDate;
    previousDate=localDate;
    if(short?Number(clock.format(at).slice(0,2))%stride!==0:!newDate)continue;
    const label=newDate?localDate:format.format(at);
    if(!short&&(label===first||label===last))continue;
    const width=ctx.measureText(label).width,x=left+(at-from)/span*(right-left);
    if(x-width/2<occupied+10||x+width/2>lastStart-10)continue;
    labels.push([label,x-width/2]);occupied=x+width/2;
  }
  return labels;
}

const causeLabels=new Map([
  ['SOURCE_UNAVAILABLE','Datenquelle nicht verfügbar'],
  ['MARKET_DATA_UNAVAILABLE','Marktdaten nicht verfügbar'],
  ['PIONEX_INCOMPLETE','Pionex-Bewertung unvollständig'],
  ['LEDGER_INCOMPLETE','Ledger-Bestand unvollständig'],
  ['LEDGER_PRICE_INCOMPLETE','Ledger-Kurse unvollständig'],
  ['OKX_INCOMPLETE','OKX-Bewertung unvollständig'],
  ['FX_INVALID','Wechselkurs ungültig'],
  ['FX_STALE','Wechselkurs veraltet'],
  ['VALUATION_INCOMPLETE','Gesamtbewertung unvollständig']
]);

function archiveSlots(points,start,end){
  const slots=new Map();
  for(const [at,total,codes] of points){
    if(at<start||at>end)continue;
    const slot=Math.floor(at/STEP);
    if(total!==null){
      slots.set(slot,null);
      continue;
    }
    if(slots.get(slot)===null)continue;
    const reasons=slots.get(slot)??new Set();
    if(Array.isArray(codes)){
      for(const code of codes)if(causeLabels.has(code))reasons.add(code);
    }
    slots.set(slot,reasons);
  }
  return slots;
}

function summarizeSlots(slots){
  let missing=0,incomplete=0,unknown=0,previous=null;
  const counts=new Map();
  for(const [slot,reasons] of slots){
    if(previous!==null)missing+=slot-previous-1;
    previous=slot;
    if(reasons===null)continue;
    incomplete++;
    if(!reasons.size)unknown++;
    for(const code of reasons)counts.set(code,(counts.get(code)??0)+1);
  }
  return {missing,incomplete,unknown,counts};
}

export function archiveGapSummary(points,start,end){
  return summarizeSlots(archiveSlots(points,start,end));
}

function describeGap(at,slots,start,end){
  const slot=Math.floor(at/STEP);
  const title=stamp(at)+' Wien · Datenlücke';
  const reasons=slots.get(slot);
  if(reasons===null)return title;
  if(reasons===undefined){
    return at>start&&at<end?title+' · Kein Archiveintrag im 5-Minuten-Intervall':title;
  }
  const labels=[...reasons].map(code=>causeLabels.get(code));
  return title+' · Bewertung unvollständig · '+(labels.join(', ')||'Ursache unbekannt');
}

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
  const diagnosis=element('details','command-gap-diagnosis');
  const diagnosisTitle=element('summary','','Lücken im Archiv');
  const causeNote=element('small','','Je Intervall können mehrere Ursachen vorliegen.');
  const diagnosisList=element('ul','');
  diagnosisList.style.cssText='padding:0 1rem 1rem 2rem;line-height:1.55';
  diagnosis.hidden=true;
  diagnosis.append(diagnosisTitle,diagnosisList,causeNote);
  const foot=element('small','command-stamp');
  const source=element('p','command-sources','Pionex · Ledger · OKX');
  const chartHeight=204;
  canvas.style.height=chartHeight+'px';
  canvas.style.touchAction='pan-y';
  canvas.tabIndex=0;
  canvas.setAttribute('aria-label','Gesamtvermögen in USD. Mit Pfeiltasten Messpunkte auswählen.');
  canvas.setAttribute('role','img');
  detail.setAttribute('aria-live','polite');
  card.insertBefore(source,value.nextSibling);
  card.insertBefore(foot,note);
  card.append(change,ranges,coverage,canvas,detail,diagnosis);
  let days=7, points=[], live=null, missing=[], selected=null, controller=null, nextRead=0, failed=false;
  let visible=[], frame=null, gapSelection=null, axes=null;
  for(const [n,label] of [[1,'24 h'],[7,'7 T'],[30,'30 T']]){
    const b=element('button','',label);b.type='button';b.dataset.days=String(n);
    b.onclick=()=>{days=n;selected=null;gapSelection=null;draw();};ranges.append(b);
  }
  // Rebuild on archive refresh or range changes. Pointer inspection only redraws the plot.
  let previousArchive=null,previousStart=null,previousEnd=null,slots=new Map();
  function showDiagnosis(start,end){
    if(previousArchive===points && previousStart===start && previousEnd===end)return;
    previousArchive=points;previousStart=start;previousEnd=end;
    slots=archiveSlots(points,start,end);
    const {missing,incomplete,unknown,counts}=summarizeSlots(slots);
    diagnosis.hidden=!(missing||incomplete);
    if(diagnosis.hidden)diagnosis.open=false;
    const lines=[];
    if(missing)lines.push('Ohne Archiveintrag: '+missing);
    causeNote.hidden=[...counts.values()].reduce((sum,n)=>sum+n,0)<=incomplete-unknown;
    if(incomplete)lines.push('Bewertung unvollständig: '+incomplete);
    for(const [code,label] of causeLabels){
      if(counts.has(code))lines.push(label+': '+counts.get(code));
    }
    if(unknown)lines.push('Ursache unbekannt: '+unknown);
    const affected=missing+incomplete;
    diagnosisTitle.textContent='Archiv · '+affected+(affected===1?' Intervall':' Intervalle')+' à 5 min betroffen';
    lines.push('Ein fehlender oder unvollständiger Messwert zählt pro 5-Minuten-Intervall einmal. Mehrere Intervalle können eine einzige Lücke in der Kurve bilden.');
    diagnosisList.replaceChildren(...lines.map(text=>element('li','',text)));
  }
  function draw(){
    if(!access.isUnlocked())return;
    const t=now(), start=t-days*DAY;
    // Slot counts are limited to archived measurements inside the selected window.
    const firstArchive=points.find(row=>row[0]>=start);
    const lastArchive=points.findLast(row=>row[0]<=t);
    showDiagnosis(firstArchive?.[0]??Infinity,lastArchive?.[0]??-Infinity);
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
    note.textContent=missing.length?'Für die aktuelle Summe fehlt: '+missing.join(', '):'';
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
    const w=Math.max(1,canvas.clientWidth),h=chartHeight,dpr=doc.defaultView.devicePixelRatio||1;
    const pixelsWide=Math.round(w*dpr),pixelsHigh=Math.round(h*dpr);
    if(canvas.width!==pixelsWide)canvas.width=pixelsWide;
    if(canvas.height!==pixelsHigh)canvas.height=pixelsHigh;
    const ctx=canvas.getContext('2d');
    ctx.setTransform(pixelsWide/w,0,0,pixelsHigh/h,0,0);
    ctx.clearRect(0,0,w,h);
    const from=first[0],to=end[0];
    const vals=visible.map(r=>r[1]),min=Math.min(...vals),max=Math.max(...vals);
    ctx.font='12px system-ui';ctx.textBaseline='middle';
    const right=w-6,top=18,bottom=h-27;
    if(!axes||axes.w!==w||axes.from!==from||axes.to!==to||axes.min!==min||axes.max!==max){
      const {lo,hi,ticks,format}=priceScale(min,max);
      const prices=ticks.map(level=>[level,format.format(level)]);
      const left=Math.ceil(Math.max(ctx.measureText('USD').width,...prices.map(([,label])=>ctx.measureText(label).width)))+9;
      axes={w,from,to,min,max,lo,hi,left,prices,times:timeAxis(ctx,from,to,left,right)};
    }
    const {lo,hi,left,prices,times}=axes;
    if(right<=left)return;
    const x=at=>left+(at-from)/(to-from)*(right-left);
    const y=v=>bottom-(v-lo)/(hi-lo)*(bottom-top);
    frame={from,to,left,right,gaps:[]};
    ctx.fillStyle='#b9ccdc';ctx.fillText('USD',0,6);
    for(const [level,label] of prices){
      const yy=y(level);
      ctx.fillStyle='#beccda';ctx.fillText(label,0,yy);
      ctx.strokeStyle='#34495c';ctx.lineWidth=.8;ctx.beginPath();ctx.moveTo(left,yy);ctx.lineTo(right,yy);ctx.stroke();
    }
    ctx.fillStyle='#beccda';
    for(const [label,xx] of times)ctx.fillText(label,xx,h-9);

    // Each run contains consecutive valuation slots. Separate paths keep outages visible.
    let previous=null,runStart=null,runLength=0;
    const fill=ctx.createLinearGradient(0,top,0,bottom);
    fill.addColorStop(0,'rgba(100,190,255,.21)');
    fill.addColorStop(1,'rgba(100,190,255,.015)');
    ctx.strokeStyle='#8fd5ff';ctx.lineWidth=2;
    ctx.lineJoin='round';ctx.lineCap='round';
    function finishRun(){
      if(runLength>1){
        ctx.stroke();
        ctx.lineTo(x(previous[0]),bottom);ctx.lineTo(x(runStart),bottom);
        ctx.closePath();ctx.fillStyle=fill;ctx.fill();
      }
      if(runLength===1){
        ctx.fillStyle='#a5dfff';
        ctx.beginPath();ctx.arc(x(previous[0]),y(previous[1]),2,0,Math.PI*2);ctx.fill();
      }
      runLength=0;
    }
    for(const point of rows){
      const [at,v]=point;
      if(at<from||at>to)continue;
      if(v===null){
        finishRun();
        continue;
      }
      if(runLength && Math.floor(at/STEP)-Math.floor(previous[0]/STEP)>1)finishRun();
      if(runLength)ctx.lineTo(x(at),y(v));
      else{
        if(previous)frame.gaps.push([previous[0],at]);
        runStart=at;ctx.beginPath();ctx.moveTo(x(at),y(v));
      }
      previous=point;
      runLength++;
    }
    finishRun();
    const gaps=frame.gaps.length;
    const gap=gapSelection!==null&&frame.gaps.some(([a,b])=>a<gapSelection&&gapSelection<b);
    const focus=visible.find(r=>r[0]===selected);
    const marker=focus||end;
    if(focus||gap){
      ctx.strokeStyle='#71859a';ctx.lineWidth=1;
      const guide=x(gap?gapSelection:focus[0]);
      ctx.setLineDash([3,3]);ctx.beginPath();ctx.moveTo(guide,top);ctx.lineTo(guide,bottom);ctx.stroke();ctx.setLineDash([]);
    }
    ctx.fillStyle=focus?'#fff':'#a5dfff';ctx.strokeStyle='#152438';ctx.lineWidth=1.5;
    ctx.beginPath();ctx.arc(x(marker[0]),y(marker[1]),4,0,Math.PI*2);ctx.fill();ctx.stroke();
    detail.textContent=gap?describeGap(gapSelection,slots,previousStart,previousEnd):
      focus?stamp(focus[0])+' Wien · '+money.format(focus[1]):
      'Tief '+money.format(min)+' · Hoch '+money.format(max);
    if(gaps&&!gap)detail.textContent+=' · '+gaps+(gaps===1?' Datenlücke':' Datenlücken')+' in der Kurve';
    if(failed)detail.textContent+=' · Aktualisierung fehlgeschlagen';

  }
  function inspect(e){
    if(!frame || !visible.length)return;
    const at=frame.from+(e.clientX-canvas.getBoundingClientRect().left-frame.left)/(frame.right-frame.left)*(frame.to-frame.from);
    const tolerance=5*(frame.to-frame.from)/(frame.right-frame.left);
    gapSelection=frame.gaps.some(([a,b])=>at>a+tolerance&&at<b-tolerance)?Math.round(at):null;
    selected=gapSelection===null?visible.reduce((a,b)=>Math.abs(a[0]-at)<=Math.abs(b[0]-at)?a:b)[0]:null;
    draw();
  }
  canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);inspect(e);};
  canvas.onpointermove=e=>{if(e.buttons)inspect(e);};
  canvas.onkeydown=e=>{
    if(!['ArrowLeft','ArrowRight'].includes(e.key)||!visible.length)return;
    e.preventDefault();
    if(gapSelection!==null){
      const next=e.key==='ArrowRight'?visible.find(r=>r[0]>gapSelection):visible.findLast(r=>r[0]<gapSelection);
      selected=next?.[0]??null;gapSelection=null;draw();return;
    }
    const i=visible.findIndex(r=>r[0]===selected);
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
    controller?.abort();controller=null;points=[];visible=[];live=null;selected=null;gapSelection=null;frame=null;nextRead=0;failed=false;change.title='';
    previousArchive=null;previousStart=null;previousEnd=null;slots.clear();axes=null;
    diagnosis.open=false;diagnosis.hidden=true;diagnosisTitle.textContent='Lücken im Archiv';diagnosisList.replaceChildren();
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
