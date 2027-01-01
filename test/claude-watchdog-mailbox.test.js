import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { readFileSync, writeFileSync, mkdtempSync, mkdirSync, copyFileSync, existsSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { resolveMailbox, seenFingerprint } from '../scripts/watchdog-mailbox.mjs';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)),'..');
const MAILBOX_ISSUE = JSON.parse(readFileSync(join(ROOT,'MERIDIAN_LIVE_CHECKPOINT.json'),'utf8')).mailboxIssue;
const WORKFLOW = readFileSync(join(ROOT,'.github/workflows/claude-watchdog-15m.yml'),'utf8');
const H='a'.repeat(40), M='b'.repeat(40), B='c'.repeat(40), H2='d'.repeat(40), FP='e'.repeat(64);
const NOW=Date.parse('2026-10-07T06:30:00Z');
const OWNER={login:'Achi1984',id:319562141,type:'User'};
const BOT={login:'claude[bot]',id:209825114,type:'Bot'};
const OUTSIDER={login:'other-user',id:17,type:'User'};
function req(id='R130-REVIEW',o={}) {
  const {head=H,base=B,pr=595,commentId=1,user=OWNER,time=NOW-1800000}=o;
  return {id:commentId,user,created_at:new Date(time).toISOString().replace('.000Z','Z'),
    body:`@claude\n\nCROSS_MODEL_REQUEST ${id}`+(head?`\nexact_head_sha: ${head}`:'')+
      (base?`\nexact_base_sha: ${base}`:'')+(pr?`\npr: ${pr}`:'')};
}
function res(id='R130-REVIEW',o={}) {
  const {head=H,base=B,commentId=2,user=BOT,time=NOW-1500000,verdict='GREEN_LIGHT'}=o;
  return {id:commentId,user,created_at:new Date(time).toISOString().replace('.000Z','Z'),
    body:`**Claude finished @Achi1984's task in 1m** —— [View job](https://github.com/Achi1984/meridian/actions/runs/1)\n\n---\nCROSS_MODEL_RESPONSE ${id}\nverdict: ${verdict}\nreviewed_head: ${head}`+(base?`\nreviewed_base: ${base}`:'')};
}
function pr(o={}) { return {number:595,state:'open',head:{sha:H,ref:'r130-test'},base:{sha:B,ref:'main'},title:'R130 safety fix',draft:true,updated_at:'2026-10-07T06:00:00Z',...o}; }
function audit(pages,o={}) {return resolveMailbox({pages,prPages:[[pr()]],mainSha:M,nowMs:NOW,...o});}
const key=(id='R130-REVIEW',h=H,b=B)=>`${id}@${h}@${b||'NONE'}`;
const state=(comments,o={})=>audit([comments],o).items[0]?.state;
function status(o={}) {return {id:5,user:BOT,created_at:'2026-10-07T06:20:00Z',body:`CROSS_MODEL_STATUS CLAUDE-DEVELOPMENT-WATCHDOG\nfingerprint: ${FP}\nmain: ${M}\nactive_pr: NONE\nverdict: CHALLENGE`,...o};}
const fixedStatus=(o={})=>status({id:6198924473,user:OWNER,updated_at:'2026-10-07T06:25:00Z',body:status().body.replace('verdict: CHALLENGE','verdict: NEEDS_MORE_EVIDENCE'),...o});
const seen=(pages,o={})=>seenFingerprint({pages,fingerprint:FP,nowMs:NOW,...o});
function runScript(name) {
  const start=WORKFLOW.indexOf(`      - name: ${name}\n`);
  assert.ok(start>=0);
  const begin=WORKFLOW.indexOf('        run: |\n',start)+ '        run: |\n'.length;
  const end=WORKFLOW.indexOf('\n      - name: ',begin);
  assert.ok(begin>start&&end>begin);
  return WORKFLOW.slice(begin,end).split('\n').map(line=>line.startsWith('          ')?line.slice(10):line).join('\n');
}

// Product-owner hourly-only rule supersedes the old R129 event-driven trigger.
test('Watchdog: hourly :57 plus manual dispatch only, no event-driven trigger',()=>{
  const trigger=WORKFLOW.slice(WORKFLOW.indexOf('\non:'),WORKFLOW.indexOf('\npermissions:'));
  assert.match(trigger,/schedule:\n\s+- cron: '57 \* \* \* \*'/);
  assert.match(trigger,/workflow_dispatch:/);
  assert.equal((trigger.match(/cron:/g)||[]).length,1);
  assert.doesNotMatch(trigger,/workflow_run:|pull_request:|push:|issues:|issue_comment:/);
  assert.doesNotMatch(WORKFLOW,/github\.event_name != 'workflow_run'|github\.event\.workflow_run/);
});
test('R129: Claude, credential and cache-save gates remain decision-controlled',()=>{
  assert.equal((WORKFLOW.match(/if: steps\.decision\.outputs\.run_claude == 'true'/g)||[]).length,3);
  assert.match(WORKFLOW,/cancel-in-progress: false/);
  assert.match(WORKFLOW,/--disallowedTools Edit,Write/);
  assert.match(WORKFLOW,/MERIDIAN DEVELOPMENT COPILOT — STATE-CHANGE WATCHDOG/);
});
test('R130: no action-expression interpolation in either shell run script',()=>{
  assert.doesNotMatch(runScript('Compute cheap development fingerprint'),/\$\{\{/);
  assert.doesNotMatch(runScript('Decide whether Claude is needed'),/\$\{\{/);
  for(const key of ['CACHE_HIT','CI_PENDING','UNRESOLVED_REQUEST','TARGET_MODE','SELECTED_REQUEST','REQUEST_COMMENT_ID','MAILBOX_REVIEW_PENDING']) assert.match(WORKFLOW,new RegExp(`          ${key}: \\$\\{\\{`));
});
test('R130: permissions unchanged and Node runtime explicitly selected',()=>{
  assert.match(WORKFLOW,/permissions:\n  contents: read\n  issues: write\n  pull-requests: read\n  actions: read\n  id-token: write/);
  assert.match(WORKFLOW,/actions\/setup-node@v4\n        with:\n          node-version: '22'/);
});
test('response on another page resolves exact ID/head/base',()=>{
  const a=audit([[req()],[res()]]); assert.equal(a.unresolved,''); assert.equal(a.items[0].state,'ANSWERED');
});
test('two page-separated unresolved scopes become one stable output line',()=>{
  const a=req('R-A'),b=req('R-B',{commentId:2});
  assert.equal(audit([[b],[a],[a]]).unresolved,`${key('R-A')}|${key('R-B')}`);
  assert.equal(audit([[b],[a]]).unresolved,audit([[a,b]]).unresolved);
});
test('owner RETURN template cannot self-satisfy',()=>{
  const r=req();r.body+=`\n\nRETURN\nCROSS_MODEL_RESPONSE R130-REVIEW\nreviewed_head: ${H}\nreviewed_base: ${B}\nverdict: GREEN_LIGHT`;
  assert.equal(audit([[r]]).unresolved,key());
});
for(const [label,user] of [['non-owner',OUTSIDER],['wrong owner ID',{...OWNER,id:1}],['wrong owner type',{...OWNER,type:'Bot'}]]) {
  test(`reject request from ${label}`,()=>assert.deepEqual(audit([[req(undefined,{user})]]).items,[]));
}
for(const [label,user] of [['owner',OWNER],['outsider',OUTSIDER],['wrong reviewer ID',{...BOT,id:1}],['wrong reviewer type',{...BOT,type:'User'}]]) {
  test(`reject response from ${label}`,()=>assert.equal(state([req(),res(undefined,{user})]),'UNRESOLVED'));
}
for(const id of ['bad;id','bad"id','$(touch SENTINEL)','a|b','a:b','a b','a\r\nb','x'.repeat(129)]) {
  test(`reject unsafe/ambiguous ID ${JSON.stringify(id).slice(0,38)}`,()=>assert.deepEqual(audit([[req(id)]]).items,[]));
}
test('quoted response in bot status does not count',()=>{
  const r=res();r.body='CROSS_MODEL_STATUS EXPLANATION\n'+r.body;
  assert.equal(state([req(),r]),'UNRESOLVED');
});
test('code-block response does not count',()=>{
  const r=res();r.body='```text\n'+r.body+'\n```';assert.equal(state([req(),r]),'UNRESOLVED');
});
test('same head with another ID/PR reference cannot resolve a scope',()=>{
  const r=res('OTHER');r.body+='\npr: 595';assert.equal(state([req(),r]),'UNRESOLVED');
});
for(const change of [{head:H2},{base:H2},{base:null},{time:NOW-3600000},{verdict:'WORKING'}]) {
  test(`mismatched/old response remains open ${JSON.stringify(change)}`,()=>assert.equal(state([req(),res(undefined,change)]),'UNRESOLVED'));
}
test('same ID different bases produce distinct keys, not collapsed fingerprint',()=>{
  // Main audits have no PR-base retirement requirement.
  const a=req('SAME',{head:M,pr:null}),b=req('SAME',{head:M,pr:null,base:H2,commentId:3});
  assert.equal(audit([[a,b]],{prPages:[[]]}).unresolved,[key('SAME',M,B),key('SAME',M,H2)].sort().join('|'));
});
test('latest duplicate request cannot reuse a preceding response',()=>{
  assert.equal(state([req(),res(),req(undefined,{commentId:3,time:NOW-1200000})]),'UNRESOLVED');
});
test('duplicate metadata is rejected, never inferred',()=>{
  const r=res();r.body+=`\nreviewed_head: ${H}`;assert.equal(state([req(),r]),'UNRESOLVED');
});
test('missing exact request head is ignored without granting anything',()=>{
  const a=audit([[req(undefined,{head:null})]]);assert.equal(a.unresolved,'');assert.equal(a.reviewAuthorization,false);
});
for(const [age,expected] of [[599999,'YOUNG'],[600000,'UNRESOLVED'],[86400000,'UNRESOLVED'],[86401000,'EXPIRED']]) {
  test(`age boundary ${age} => ${expected}`,()=>{
    const r=req(undefined,{time:NOW-age});
    // GitHub API timestamps use full seconds; normalize the sub-second boundary upward.
    if(age===599999)r.created_at='2026-10-07T06:20:01Z';
    assert.equal(state([r]),expected);
  });
}
test('closed PR retires delivery, never review authority',()=>{
  const a=audit([[req()]],{prPages:[[]]});assert.equal(a.items[0].state,'RETIRED_TARGET');assert.equal(a.reviewAuthorization,false);
});
test('replaced PR head retires delivery',()=>assert.equal(state([req()],{prPages:[[pr({head:{sha:H2,ref:'new'}})]]}),'RETIRED_TARGET'));
test('changed PR base retires the old exact-base request',()=>assert.equal(state([req()],{prPages:[[pr({base:{sha:H2,ref:'main'}})]]}),'RETIRED_TARGET'));
test('current-main audit survives absence of open PRs',()=>assert.equal(audit([[req(undefined,{head:M,pr:null})]],{prPages:[[]]}).unresolved,key(undefined,M)));
test('head on a later PR page is not wrongly retired',()=>assert.equal(state([req()],{prPages:[[],[pr()]]}),'UNRESOLVED'));
test('explicit same-target supersedes retires only the named scope',()=>{
  const b=req('REPLACEMENT',{commentId:3,time:NOW-1200000});b.body+='\nsupersedes: R130-REVIEW';
  const a=audit([[req(),req('OTHER',{commentId:2}),b]]);
  assert.equal(a.items[0].state,'SUPERSEDED_DELIVERY');assert.ok(a.unresolved.includes(key('OTHER')));
});
test('cross-target supersedes is not a review or retirement',()=>{
  const b=req('REPLACEMENT',{head:M,pr:null,commentId:3});b.body+='\nsupersedes: R130-REVIEW';assert.equal(state([req(),b]),'UNRESOLVED');
});
test('head-less STALE_HEAD stops delivery only for one exact ID/base scope',()=>{
  const a=audit([[req(),res(undefined,{head:'none',verdict:'STALE_HEAD'})]]);
  assert.equal(a.items[0].state,'STALE_RESPONSE');assert.equal(a.reviewAuthorization,false);assert.equal(a.executionImpact,false);
});
test('head-less STALE_HEAD cannot consume same ID with multiple head/base scopes',()=>{
  const a=audit([[req(),req(undefined,{head:M,pr:null,commentId:3}),res(undefined,{commentId:4,head:'none',verdict:'STALE_HEAD',time:NOW-1000000})]]);
  assert.ok(a.items.every(x=>x.state==='UNRESOLVED'));
});
test('CHANGES_REQUIRED delivery is not approval',()=>{
  const a=audit([[req(),res(undefined,{verdict:'CHANGES_REQUIRED'})]]);assert.equal(a.items[0].state,'ANSWERED');assert.equal(a.reviewAuthorization,false);
});
for(const pages of [null,[],{},[{message:'API error'}],[[{id:1}]]]) {
  test(`invalid mailbox shape fails closed ${JSON.stringify(pages)}`,()=>assert.throws(()=>audit(pages)));
}
for(const prPages of [null,[],[{}],[[{number:595}]],[[pr({head:{sha:[H],ref:'x'}})]]]) {
  test(`invalid PR shape fails closed ${JSON.stringify(prPages).slice(0,35)}`,()=>assert.throws(()=>audit([[req()]],{prPages})));
}
test('conflicting copies from pagination abort',()=>{
  const x=req();assert.throws(()=>audit([[x],[{...x,body:'different'}]]),/conflicting/);
});
test('invalid API time aborts instead of ignoring all requests',()=>{
  assert.throws(()=>audit([[{...req(),created_at:'yesterday'}]]),/timestamp/);
});
test('real bot fingerprint across pages is recognized',()=>assert.equal(seen([[],[status()]]),true));
for(const [label,patch] of [['owner',{user:OWNER}],['wrong ID',{user:{...BOT,id:1}}],['quote',{body:'CROSS_MODEL_STATUS OTHER\n'+status().body}],['prefix-only',{body:status().body.replace(FP,FP+'ff')}],['duplicate-field',{body:status().body+'\nfingerprint: '+FP}]]) {
  test(`false fingerprint from ${label} cannot suppress review`,()=>assert.equal(seen([[status(patch)]]),false));
}

/** Real shell snippets extracted from the candidate workflow; gh/date are local fixtures. */
function shell(which, fixture={}, extraEnv={}) {
  const dir=mkdtempSync(join(tmpdir(),'meridian-r130-'));
  mkdirSync(join(dir,'scripts'));mkdirSync(join(dir,'bin'));
  copyFileSync(join(ROOT,'scripts/watchdog-mailbox.mjs'),join(dir,'scripts/watchdog-mailbox.mjs'));
  writeFileSync(join(dir,'fixture.json'),JSON.stringify({pages:[[req()],[res()]],prPages:[[pr()]],main:M,
    runPages:[{workflow_runs:[{name:'MERIDIAN Release Safety',head_sha:H,status:'completed',conclusion:'success',pull_requests:[{number:595,head:{sha:H},base:{sha:B}}]}]}],
    reviewRuns:{total_count:0,workflow_runs:[]},...fixture}));
  writeFileSync(join(dir,'bin','gh'),`#!${process.execPath}\nconst fs=require('node:fs');const f=JSON.parse(fs.readFileSync(process.env.FIXTURE,'utf8'));const a=process.argv.slice(2);const q=a.join(' ');fs.appendFileSync(process.env.GH_CALLS,q+'\\n');if(f.fail&&q.includes(f.fail))process.exit(17);let out;if(q.includes('commits/main')){process.stdout.write(f.main+'\\n');process.exit(0)}else if(q.includes('/pulls?'))out=f.prPages;else if(q.includes('/issues/${MAILBOX_ISSUE}/comments?'))out=f.pages;else if(q.includes('/actions/runs?')){const sha=/head_sha=([a-f0-9]{40})/.exec(q)?.[1];out=f.runPagesByHead?f.runPagesByHead[sha]:f.runPages;if(!out)process.exit(20)}else if(q.includes('/actions/workflows/')){console.log(JSON.stringify(f.reviewRuns));process.exit(0)}else process.exit(18);if(!a.includes('--paginate')||!a.includes('--slurp'))process.exit(19);console.log(JSON.stringify(out));`,{mode:0o755});
  writeFileSync(join(dir,'bin','date'),`#!${process.execPath}\nconsole.log(${NOW/1000});`,{mode:0o755});
  const script=runScript(which==='state'?'Compute cheap development fingerprint':'Decide whether Claude is needed');
  const output=join(dir,'output');const calls=join(dir,'calls');
  const run=spawnSync('bash',['-c',script],{cwd:dir,encoding:'utf8',timeout:10000,
    env:{...process.env,PATH:join(dir,'bin')+':'+process.env.PATH,FIXTURE:join(dir,'fixture.json'),GH_CALLS:calls,
      GITHUB_REPOSITORY:'Achi1984/meridian',GITHUB_OUTPUT:output,GH_TOKEN:'fixture-only',
      FIXED_STATUS_COMMENT_ID:'6198924473',STATE_FINGERPRINT:FP,CACHE_HIT:'',CI_PENDING:'false',UNRESOLVED_REQUEST:'',TARGET_MODE:'AUTO_PR',SELECTED_REQUEST:'',REQUEST_COMMENT_ID:'',MAILBOX_REVIEW_PENDING:'false',...extraEnv}});
  const text=existsSync(output)?readFileSync(output,'utf8'):'';
  const result={...run,text,values:Object.fromEntries(text.trim().split('\n').filter(Boolean).map(x=>{const n=x.indexOf('=');return[x.slice(0,n),x.slice(n+1)]})),
    calls:existsSync(calls)?readFileSync(calls,'utf8'):'',sentinel:existsSync(join(dir,'SENTINEL'))};
  rmSync(dir,{recursive:true,force:true});return result;
}
test('full state shell aggregates pages and writes valid single-line key=value output',()=>{
  const a=shell('state',{pages:[[req('R-A')],[req('R-B',{commentId:2})]]});
  assert.equal(a.status,0,a.stderr);assert.equal(a.values.unresolved_request,`${key('R-A')}|${key('R-B')}`);
  assert.ok(a.text.trim().split('\n').every(x=>/^[a-z_]+=/.test(x)));
});
test('full state shell validates exact page-separated response and full PR snapshot',()=>{
  const a=shell('state',{prPages:[[],[pr()]]});assert.equal(a.status,0,a.stderr);assert.equal(a.values.unresolved_request,'');assert.equal(a.values.active_pr,'595');
});
for(const fixture of [{fail:'/issues/'},{fail:'/pulls?'},{pages:[{message:'failure'}]},{prPages:[{}]},{runPages:[{message:'failure'}]},{reviewRuns:{message:'failure'}}]) {
  test(`state API failure does not write success outputs ${JSON.stringify(fixture)}`,()=>{
    const a=shell('state',fixture);assert.notEqual(a.status,0);assert.equal(a.text,'');
  });
}
for(const [env,reason] of [[{CACHE_HIT:'true'},'UNCHANGED'],[{CI_PENDING:'true'},'CI_PENDING'],[{UNRESOLVED_REQUEST:key(),TARGET_MODE:'REQUEST',SELECTED_REQUEST:key(),REQUEST_COMMENT_ID:'1',MAILBOX_REVIEW_PENDING:'true'},'MAILBOX_REVIEW_PENDING']]) {
  test(`real decision path suppresses ${reason}`,()=>{
    const a=shell('decision',{},env);assert.equal(a.status,0,a.stderr);assert.equal(a.values.reason,reason);assert.equal(a.values.run_claude,'false');assert.equal(a.calls,'');
  });
}
test('real decision path suppresses only authenticated fingerprint',()=>{
  const a=shell('decision',{pages:[[],[fixedStatus()]]});assert.equal(a.status,0,a.stderr);assert.equal(a.values.reason,'FINGERPRINT_ALREADY_COMMENTED');
  const b=shell('decision',{pages:[[status({user:OWNER})]]});assert.equal(b.status,0,b.stderr);assert.equal(b.values.reason,'STATE_CHANGED');
});
test('real decision fresh state authorizes only one invocation path',()=>{
  const a=shell('decision',{pages:[[]]});assert.equal(a.status,0,a.stderr);assert.equal(a.values.run_claude,'true');assert.equal(a.values.reason,'STATE_CHANGED');
});
for(const fixture of [{fail:'/issues/'},{pages:[{message:'error'}]}]) {
  test(`decision dedupe failure aborts rather than spending ${JSON.stringify(fixture)}`,()=>{
    const a=shell('decision',fixture);assert.notEqual(a.status,0);assert.equal(a.text,'');
  });
}
for(const value of ['$(touch SENTINEL)','x"; touch SENTINEL; #','x\nrun_claude=true']) {
  test(`shell boundary treats hostile environment as data ${JSON.stringify(value)}`,()=>{
    const a=shell('decision',{}, {UNRESOLVED_REQUEST:value});assert.notEqual(a.status,0);assert.equal(a.sentinel,false);assert.equal(a.text,'');assert.equal(a.calls,'');
  });
}
test('public forged request cannot inject shell text through complete state+decision path',()=>{
  const a=shell('state',{pages:[[req('$(touch SENTINEL)',{user:OUTSIDER})]]});
  assert.equal(a.status,0,a.stderr);assert.equal(a.values.unresolved_request,'');assert.equal(a.sentinel,false);
});

test('response with an earlier comment ID is not reused',()=>assert.equal(state([req(undefined,{commentId:10}),res(undefined,{commentId:9})]),'UNRESOLVED'));

test('duplicate response headers are ambiguous, never accepted',()=>{
  const r=res();r.body+='\nCROSS_MODEL_RESPONSE SECOND';assert.equal(state([req(),r]),'UNRESOLVED');
});
test('impossible calendar dates fail shape validation',()=>assert.throws(()=>audit([[{...req(),created_at:'2026-02-30T06:00:00Z'}]]),/timestamp/));
test('future response is not accepted',()=>assert.equal(state([req(),res(undefined,{time:NOW+300000})]),'UNRESOLVED'));
test('empty-but-successful paginated API snapshots are valid',()=>{
  const a=audit([[]],{prPages:[[]]});assert.equal(a.unresolved,'');assert.equal(a.reviewAuthorization,false);
});

// R130 follow-up to Claude watchdog comment 6033096578.
const decisionTrailer='\n\nCROSS_MODEL_STATUS NEEDS_USER_DECISION\nreason: approval required';
test('watchdog fingerprint remains recognized with the permitted user-decision trailer',()=>{
  assert.equal(seen([[status({body:status().body+decisionTrailer})]]),true);
});
test('action envelope and CRLF preserve the permitted watchdog decision trailer',()=>{
  const body=('**Claude finished @Achi1984\'s task in 1m** —— [View job](https://github.com/Achi1984/meridian/actions/runs/1)\n\n---\n'+status().body+decisionTrailer).replaceAll('\n','\r\n');
  assert.equal(seen([[status({body})]]),true);
});
test('decision-trailer metadata cannot replace the first watchdog fingerprint',()=>{
  const body=status().body+decisionTrailer+'\nfingerprint: '+'f'.repeat(64);
  assert.equal(seen([[status({body})]]),true);
  assert.equal(seen([[status({body})]],{fingerprint:'f'.repeat(64)}),false);
});
test('missing initial fingerprint cannot be supplied by a decision trailer',()=>{
  const body=status().body.replace(`fingerprint: ${FP}\n`,'')+decisionTrailer+`\nfingerprint: ${FP}`;
  assert.equal(seen([[status({body})]]),false);
});
for(const suffix of ['\nCROSS_MODEL_STATUS CLAUDE-DEVELOPMENT-WATCHDOG','\nCROSS_MODEL_STATUS OTHER',decisionTrailer]) {
  test(`ambiguous extra status after a decision trailer is rejected ${suffix}`,()=>{
    assert.equal(seen([[status({body:status().body+decisionTrailer+suffix})]]),false);
  });
}
test('permitted decision trailer never authenticates a non-reviewer status',()=>{
  assert.equal(seen([[status({user:OWNER,body:status().body+decisionTrailer})]]),false);
});
test('rejected owner request headers are counted across pages without double-counting',()=>{
  const malformed=req('BAD-FIELD',{commentId:3});malformed.body+=`\nexact_head_sha: ${H} (note)`;
  const missing=req('MISSING-HEAD',{commentId:4,head:null});
  const a=audit([[req(),malformed],[missing,malformed]]);
  assert.equal(a.diagnostics.rejectedOwnerRequestCount,2);
  assert.equal(a.unresolved,key());
  assert.equal(a.reviewAuthorization,false);
});
test('rejection diagnostics ignore outsiders and non-request owner discussion',()=>{
  const a=audit([[req('bad;id',{user:OUTSIDER}),{...req('DISCUSSION',{commentId:4}),body:'Planning discussion'}]]);
  assert.equal(a.diagnostics.rejectedOwnerRequestCount,0);
});
test('valid requests and valid retries are not counted as rejected owner records',()=>{
  const a=audit([[req(),req(undefined,{commentId:3,time:NOW-1200000})]]);
  assert.equal(a.diagnostics.rejectedOwnerRequestCount,0);
  assert.equal(a.unresolved,key());
});
test('real state shell exposes rejection count without changing its fingerprint',()=>{
  const plain=shell('state');
  const malformed=req('bad;id',{commentId:9});
  const rejected=shell('state',{pages:[[req()],[res(),malformed]]});
  assert.equal(plain.status,0,plain.stderr);assert.equal(rejected.status,0,rejected.stderr);
  assert.equal(plain.values.rejected_owner_requests,'0');
  assert.equal(rejected.values.rejected_owner_requests,'1');
  assert.equal(rejected.values.fingerprint,plain.values.fingerprint);
  assert.match(rejected.stdout,/rejected owner requests: 1/);
  assert.ok(rejected.text.trim().split('\n').every(x=>/^[a-z_]+=/.test(x)));
});
test('real decision shell dedupes decision-trailer status even without a cache hit',()=>{
  const a=shell('decision',{pages:[[],[fixedStatus({body:fixedStatus().body+decisionTrailer})]]},{CACHE_HIT:'false'});
  assert.equal(a.status,0,a.stderr);assert.equal(a.values.run_claude,'false');
  assert.equal(a.values.reason,'FINGERPRINT_ALREADY_COMMENTED');
});


test('canonical revision response retires delivery without granting approval',()=>{
 const a=audit([[req(),res(undefined,{verdict:'REVISION_REQUIRED'})]]);
 assert.equal(a.items[0].state,'ANSWERED');assert.equal(a.reviewAuthorization,false);
});
test('canonical stale delivery preserves retirement and exact scope restrictions',()=>{
 const stale=res(undefined,{head:'none',verdict:'NEEDS_MORE_EVIDENCE'});
 stale.body+='\ndelivery_status: STALE_HEAD';
 assert.equal(state([req(),stale]),'STALE_RESPONSE');
 assert.equal(audit([[req(),stale]]).reviewAuthorization,false);
 const ambiguous=res(undefined,{commentId:4,head:'none',verdict:'NEEDS_MORE_EVIDENCE',time:NOW-1000000});
 ambiguous.body+='\ndelivery_status: STALE_HEAD';
 assert.equal(audit([[req(),req(undefined,{head:M,pr:null,commentId:3}),ambiguous]]).items[0].state,'UNRESOLVED');
 for(const bad of ['GREEN_LIGHT','REVISION_REQUIRED']) {
  const r=res(undefined,{head:'none',verdict:bad});r.body+='\ndelivery_status: STALE_HEAD';
  assert.equal(state([req(),r]),'UNRESOLVED');
 }
 const duplicate={...stale,body:stale.body+'\ndelivery_status: STALE_HEAD'};
 assert.equal(state([req(),duplicate]),'UNRESOLVED');
 const wrongBase=res(undefined,{head:'none',base:H2,verdict:'NEEDS_MORE_EVIDENCE'});
 wrongBase.body+='\ndelivery_status: STALE_HEAD';
 assert.equal(state([req(),wrongBase]),'UNRESOLVED');
});

test('fixed owner status requires exact pin and canonical verdict',()=>{
 const pin={statusCommentId:6198924473};
 assert.equal(seen([[fixedStatus()]],pin),true);
 for(const patch of [{id:6198924474},{user:BOT},{user:{...OWNER,id:1}},
   {user:{...OWNER,login:'impostor'}},{body:status().body},
   {updated_at:'2026-10-07T07:00:00Z'}]) {
  assert.equal(seen([[fixedStatus(patch)]],pin),false);
 }
 assert.equal(seen([[fixedStatus()]]),false);
 assert.equal(seen([[status()]],pin),false);
 for(const verdict of ['GREEN_LIGHT','REVISION_REQUIRED','NEEDS_MORE_EVIDENCE'])
  assert.equal(seen([[fixedStatus({body:fixedStatus().body.replace('NEEDS_MORE_EVIDENCE',verdict)})]],pin),true);
 assert.throws(()=>seen([[fixedStatus()]],{statusCommentId:0}),/invalid fixed status/);
});

test('fixed status uses fresh edit on old seed and rejects missing edit timestamp',()=>{
 const pin={statusCommentId:6198924473};
 assert.equal(seen([[fixedStatus({created_at:'2026-01-01T00:00:00Z'})]],pin),true);
 assert.throws(()=>seen([[fixedStatus({updated_at:undefined})]],pin),/invalid API timestamp/);
 assert.equal(seen([[fixedStatus({updated_at:'2026-10-07T06:00:00Z'})]],pin),false);
});

const relay=(head=H2,o={})=>pr({number:2102,title:'permanent event relay',head:{sha:head,ref:'paper-dashboard-data'},
  base:{sha:B,ref:'cubrik-fib15m-relay-base'},updated_at:'2026-10-07T06:29:00Z',...o});
const other=(o={})=>pr({number:596,head:{sha:H2,ref:'another-draft'},updated_at:'2026-10-07T06:28:00Z',...o});
const link=(number,head,base=B)=>({number,head:{sha:head},base:{sha:base}});
const ciRow=(head,pending=false,links=[link(head===H?595:596,head)])=>({name:'MERIDIAN Release Safety',head_sha:head,status:pending?'in_progress':'completed',conclusion:pending?null:'success',pull_requests:links});
const ci=(head,pending=false)=>[{workflow_runs:[ciRow(head,pending)]}];

test('#3455: precise relay-only exclusion, case-sensitive branch pair; other drafts remain candidates',()=>{
 const a=audit([[]],{prPages:[[pr(),relay()]]});
 assert.equal(a.target.mode,'AUTO_PR');assert.equal(a.target.pr,595);assert.equal(a.prs.length,2);
 for(const p of [relay(H2,{number:2103}),relay(H2,{base:{sha:B,ref:'another-base'}}),relay(H2,{head:{sha:H2,ref:'another-head'}})]) {
  assert.equal(audit([[]],{prPages:[[pr(),p]]}).target.pr,p.number);
 }
 assert.equal(audit([[]],{prPages:[[relay()]]}).target.mode,'MAIN_ONLY');
});
test('#3455: full resolver accepts explicit exact request on relay',()=>{
 const a=audit([[req('RELAY',{head:H2,pr:2102})]],{prPages:[[pr()],[relay()]]});
 assert.equal(a.items[0].state,'UNRESOLVED');assert.equal(a.target.mode,'REQUEST');assert.equal(a.target.pr,2102);
 assert.equal(a.target.requestKey,key('RELAY',H2,B));assert.equal(a.reviewAuthorization,false);
});
test('#3455: malformed and conflicting base refs fail closed',()=>{
 for(const bad of [undefined,null,'','main\nother',123]) {
   assert.throws(()=>audit([[]],{prPages:[[relay(H2,{base:{sha:B,ref:bad}})]]}),/invalid open PR API shape/);
 }
 assert.throws(()=>audit([[]],{prPages:[[relay()],[relay(H2,{base:{sha:B,ref:'different'}})]]}),/conflicting PR snapshots/);
});
test('#3455: deterministic oldest unresolved comment, retry owns its comment, complete unresolved set preserved',()=>{
 const b=req('B',{head:H2,pr:596,commentId:2}),a=req('A',{commentId:1});
 const fixture={prPages:[[other()],[pr()]]};
 const first=audit([[b],[a]],fixture);
 assert.equal(first.target.pr,595);assert.equal(first.target.requestCommentId,1);
 assert.equal(first.unresolved,[key('A'),key('B',H2,B)].sort().join('|'));
 const retry=req('A',{commentId:3,time:NOW-1200000});
 const next=audit([[retry,a,b]],fixture);
 assert.equal(next.target.pr,596);assert.equal(next.target.requestCommentId,2);
 assert.equal(next.unresolved,first.unresolved);
 const wrong=res('A',{base:H2,commentId:4});
 assert.equal(audit([[a,b,wrong]],fixture).target.pr,595);
 const exact=res('A',{commentId:4});
 assert.equal(audit([[a,b,exact]],fixture).target.pr,596);
});
test('#3455: explicit request precedence is not limited by auto age, research title or relay filters',()=>{
 const old=pr({title:'Research draft',updated_at:'2026-10-01T06:00:00Z'});
 assert.equal(audit([[req()]],{prPages:[[old,other()]]}).target.pr,595);
});
test('#3455: relay head churn does not change automatic selection fingerprint or CI target',()=>{
 const fixture={pages:[[]]};
 const first=shell('state',{...fixture,prPages:[[pr(),relay()]]});
 const second=shell('state',{...fixture,prPages:[[pr(),relay(M)]]});
 assert.equal(first.status,0,first.stderr);assert.equal(second.status,0,second.stderr);
 assert.equal(first.values.fingerprint,second.values.fingerprint);
 assert.equal(first.values.active_pr,'595');assert.match(first.calls,new RegExp('head_sha='+H+'&'));
 assert.doesNotMatch(first.calls,new RegExp('head_sha='+H2+'&'));
});
test('#3455: only relay leaves existing architecture fallback and no CI lookup',()=>{
 const a=shell('state',{pages:[[]],prPages:[[relay()]]});
 assert.equal(a.status,0,a.stderr);assert.equal(a.values.target_mode,'MAIN_ONLY');
 assert.equal(a.values.active_pr,'');assert.doesNotMatch(a.calls,/\/actions\/runs\?/);
 const decision=shell('decision',{pages:[[]]},{STATE_FINGERPRINT:a.values.fingerprint});
 assert.equal(decision.values.reason,'STATE_CHANGED');
});
for(const pendingA of [false,true])for(const pendingB of [false,true]) {
 test(`#3455: exact old A request gets own CI, A pending=${pendingA}, newer B pending=${pendingB}`,()=>{
  const fixture={pages:[[req('A')]],prPages:[[pr(),other()]],runPagesByHead:{[H]:ci(H,pendingA),[H2]:ci(H2,pendingB)}};
  const a=shell('state',fixture);
  assert.equal(a.status,0,a.stderr);assert.equal(a.values.target_mode,'REQUEST');assert.equal(a.values.active_pr,'595');
  assert.equal(a.values.selected_request,key('A'));assert.equal(a.values.request_comment_id,'1');
  assert.match(a.calls,new RegExp('head_sha='+H+'&'));assert.doesNotMatch(a.calls,new RegExp('head_sha='+H2+'&'));
  assert.equal(a.values.ci_pending,String(pendingA));
  const decision=shell('decision',{pages:[[req('A')]]},{STATE_FINGERPRINT:a.values.fingerprint,UNRESOLVED_REQUEST:a.values.unresolved_request,TARGET_MODE:a.values.target_mode,SELECTED_REQUEST:a.values.selected_request,REQUEST_COMMENT_ID:a.values.request_comment_id,CI_PENDING:a.values.ci_pending});
  assert.equal(decision.status,0,decision.stderr);assert.equal(decision.values.reason,pendingA?'CI_PENDING':'STATE_CHANGED');
 });
}
test('#3455: requested current main uses own CI despite newer unrelated PR',()=>{
 const a=shell('state',{pages:[[req('MAIN',{head:M,pr:null,base:null})]],prPages:[[other()]],runPagesByHead:{[M]:ci(M),[H2]:ci(H2,true)}});
 assert.equal(a.status,0,a.stderr);assert.equal(a.values.target_mode,'REQUEST');assert.equal(a.values.active_pr,'');
 assert.equal(a.values.active_head,M);assert.match(a.calls,new RegExp('head_sha='+M+'&'));assert.equal(a.values.ci_pending,'false');
});
test('#3455: base-only change at same auto head changes fingerprint',()=>{
 const one=shell('state',{pages:[[]]}),two=shell('state',{pages:[[]],prPages:[[pr({base:{sha:H2,ref:'main'}})]]});
 assert.equal(one.status,0,one.stderr);assert.equal(two.status,0,two.stderr);
 assert.notEqual(one.values.fingerprint,two.values.fingerprint);
});
test('#3455: malformed or wrong-head CI rows are not evidence and produce no outputs',()=>{
 const a=shell('state',{pages:[[req()]],runPages:ci(H2)});
 assert.notEqual(a.status,0);assert.equal(a.text,'');
});
test('#3455: selected request and exact CI target are bound in the Claude prompt',()=>{
 assert.match(WORKFLOW,/Selected request comment ID: \$\{\{ steps\.state\.outputs\.request_comment_id/);
 assert.match(WORKFLOW,/Selected unanswered Claude request: \$\{\{ steps\.state\.outputs\.selected_request/);
 assert.match(WORKFLOW,/process only the selected exact CROSS_MODEL_REQUEST comment ID and tuple/);
 assert.match(WORKFLOW,/literal case-sensitive fields reviewed_head:, reviewed_base:/);
});

test('#3455: same head different PR and same PR different base pending runs do not block exact target',()=>{
 const fixture={pages:[[req('A')]],prPages:[[pr(),other({head:{sha:H,ref:'same-head'}})]],
  runPages:[{workflow_runs:[ciRow(H,false,[link(595,H)]),ciRow(H,true,[link(596,H)]),ciRow(H,true,[link(595,H,H2)])]}]};
 const a=shell('state',fixture);
 assert.equal(a.status,0,a.stderr);assert.equal(a.values.active_pr,'595');
 assert.equal(a.values.ci_pending,'false');
 assert.equal(a.values.ci_summary,'MERIDIAN Release Safety:completed:success');
});
test('#3455: same-head unrelated completed runs cannot supply successful CI while exact target pending',()=>{
 const a=shell('state',{pages:[[req('A')]],runPages:[{workflow_runs:[ciRow(H,true,[link(595,H)]),ciRow(H,false,[link(596,H)]),ciRow(H,false,[link(595,H,H2)])]}]});
 assert.equal(a.status,0,a.stderr);assert.equal(a.values.ci_pending,'true');
 assert.equal(a.values.ci_summary,'MERIDIAN Release Safety:in_progress:-');
});
test('#3455: only known same-head unrelated runs are not relevant CI',()=>{
 const a=shell('state',{pages:[[req('A')]],runPages:[{workflow_runs:[ciRow(H,true,[link(596,H)]),ciRow(H,false,[link(595,H,H2)])]}]});
 assert.equal(a.status,0,a.stderr);assert.equal(a.values.ci_pending,'false');assert.equal(a.values.ci_summary,'NO_RELEVANT_CI');
});
for(const links of [[],null,undefined,[link(595,H),link(596,H)],[{number:595,head:{sha:H}}]]) {
 test(`#3455: missing or ambiguous association is unknown, not proof: ${JSON.stringify(links)}`,()=>{
  for(const pending of [false,true]) {
   const row=ciRow(H,pending,links);if(links===undefined)delete row.pull_requests;
   const a=shell('state',{pages:[[req('A')]],runPages:[{workflow_runs:[row]}]});
   assert.equal(a.status,0,a.stderr);assert.equal(a.values.ci_pending,String(pending));
   assert.match(a.values.ci_summary,/UNKNOWN_PR_ASSOCIATION$/);
   assert.doesNotMatch(a.values.ci_summary,/success/);
  }
 });
}
test('#3455: main exact request still uses head-scoped CI without a PR association requirement',()=>{
 const row=ciRow(M,false,[]);const a=shell('state',{pages:[[req('MAIN',{head:M,pr:null,base:null})]],runPages:[{workflow_runs:[row]}]});
 assert.equal(a.status,0,a.stderr);assert.equal(a.values.ci_pending,'false');assert.equal(a.values.ci_summary,'MERIDIAN Release Safety:completed:success');
});

test('#3455: attempted oldest request without canonical receipt keeps dedupe, but emits explicit waiting reason',()=>{
 const a=req('A'),b=req('B',{head:H2,pr:596,commentId:3,time:NOW-1200000});
 const noncanonical=res('A',{verdict:'REVISION REQUIRED'});
 const exact=res('A',{verdict:'NEEDS_MORE_EVIDENCE'});
 const fixture={prPages:[[pr(),other()]],runPagesByHead:{[H]:ci(H),[H2]:ci(H2)}};
 const onlyA=shell('state',{...fixture,pages:[[a]]});
 const both=shell('state',{...fixture,pages:[[a,noncanonical,b]]});
 for(const result of [onlyA,both]) {
  assert.equal(result.status,0,result.stderr);assert.equal(result.values.selected_request,key('A'));
  assert.equal(result.values.request_comment_id,'1');
 }
 assert.equal(onlyA.values.fingerprint,both.values.fingerprint);
 assert.equal(both.values.unresolved_request,[key('A'),key('B',H2,B)].sort().join('|'));
 const cached=shell('decision',{pages:[[a,noncanonical,b]]},{
   STATE_FINGERPRINT:both.values.fingerprint,CACHE_HIT:'true',UNRESOLVED_REQUEST:both.values.unresolved_request,
   TARGET_MODE:both.values.target_mode,SELECTED_REQUEST:both.values.selected_request,REQUEST_COMMENT_ID:both.values.request_comment_id
 });
 assert.equal(cached.status,0,cached.stderr);assert.equal(cached.values.run_claude,'false');
 assert.equal(cached.values.reason,'REQUEST_ATTEMPTED_WITHOUT_CANONICAL_RECEIPT');
 assert.match(cached.stdout,/::warning::Selected request comment 1 was previously attempted but remains unresolved without a canonical receipt/);
 assert.match(cached.stdout,/Later requests wait for canonical receipt, expiry, or explicit handoff; no automatic retry/);
 assert.equal(cached.calls,'');
 const next=shell('state',{...fixture,pages:[[a,exact,b]]});
 assert.equal(next.status,0,next.stderr);assert.equal(next.values.selected_request,key('B',H2,B));
 assert.equal(next.values.request_comment_id,'3');assert.notEqual(next.values.fingerprint,both.values.fingerprint);
 assert.equal(next.values.unresolved_request,key('B',H2,B));
});
test('#3455: attempted request warning rejects unsafe or inconsistent selected tuple/comment outputs',()=>{
 const valid={UNRESOLVED_REQUEST:key(),TARGET_MODE:'REQUEST',SELECTED_REQUEST:key(),REQUEST_COMMENT_ID:'1',CACHE_HIT:'true'};
 for(const patch of [{REQUEST_COMMENT_ID:'1\n::error::injected'},{SELECTED_REQUEST:key('OTHER')},
    {TARGET_MODE:'AUTO_PR'},{UNRESOLVED_REQUEST:''},{REQUEST_COMMENT_ID:''}]) {
  const d=shell('decision',{}, {...valid,...patch});
  assert.notEqual(d.status,0);assert.equal(d.text,'');assert.equal(d.calls,'');
  assert.doesNotMatch(d.stdout,/::warning::/);
 }
});
