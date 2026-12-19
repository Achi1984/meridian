const endpoint='http://meridian-ai-scalper:8080/status.json';
export function makeScalperReader(request=fetch,now=Date.now){
  let pending,latest,until=0;
  async function snapshot(){
    const response=await request(endpoint,{redirect:'error',signal:AbortSignal.timeout(2500)});
    if(!response.ok)throw Error('offline');
    let body='';
    const decoder=new TextDecoder('utf-8',{fatal:true});
    let size=0;
    for await(const part of response.body){
      size+=part.byteLength;
      if(size>65536)throw Error('oversize');
      body+=decoder.decode(part,{stream:true});
    }
    const data=JSON.parse(body+decoder.decode());
    if(data?.mode!=='paper'||!Number.isSafeInteger(data.asof)||data.asof<=0||
      !Array.isArray(data.bots)||data.bots.length!==3||
      data.bots.map(b=>b.id).sort().join(',')!=='S1,S2,S3'||
      data.bots.some(b=>!Number.isFinite(b.equity)))throw Error('invalid');
    latest=data;
    until=now()+4000;
    return latest;
  }
  return ()=>now()<until?Promise.resolve(latest):(pending??=snapshot().finally(()=>{pending=null;}));
}
export const readScalpers=makeScalperReader();
