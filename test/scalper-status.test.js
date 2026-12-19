import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {makeScalperReader} from '../scalper-status.js';
const paper={mode:'paper',asof:100,bots:['S1','S2','S3'].map(id=>({id,equity:1000}))};
test('fixed private GET shares reads, never forwards credentials and expires',async()=>{
  let t=1000,calls=0;
  const read=makeScalperReader(async(url,opts)=>{
    assert.equal(url,'http://meridian-ai-scalper:8080/status.json');
    assert.equal(opts.redirect,'error');
    assert.equal(opts.headers,undefined);
    return ++calls===1?Response.json(paper):new Response(null,{status:503});
  },()=>t);
  assert.deepEqual(await Promise.all([read(),read()]),[paper,paper]);
  t+=3999;assert.deepEqual(await read(),paper);
  t++;await assert.rejects(read());assert.equal(calls,2);
});
test('refuse wrong mode, oversized or incomplete responses',async()=>{
  for(const payload of [{...paper,mode:'live'},{...paper,bots:[]},{...paper,extra:'a'.repeat(65536)}])
    await assert.rejects(makeScalperReader(async()=>Response.json(payload))());
});
test('status route follows shared read gate and supports GET only',()=>{
  const src=readFileSync(new URL('../server-gateway.js',import.meta.url),'utf8');
  assert.match(src,/const PROTECTED_PREFIXES = \[[^\]]*"\/api\/private\/"/);
  assert.match(src,/if\(isProtected\(u.pathname\)&&!authorizedRead\(req\)\)\{[^}]*401[\s\S]*?if\(u.pathname==="\/api\/private\/scalpers"\)\{\s*if\(req.method!=="GET"\)/);
});
