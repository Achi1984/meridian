"""Finite six-minute rehearsal on a disposable directory. No service activation."""
import asyncio,json,sys,tempfile
from pathlib import Path
from ops270 import backup,restore,verify,health,reader
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'wt240'))
from collector import record,archive,status

async def test(root):
    live,snapshot,new=[root/s for s in ('live.db','snapshot.db','restore.db')]
    with archive(live) as db:
        task=asyncio.create_task(record(db))
        try:
            await asyncio.sleep(120)
            before=health(live)
            saved=await asyncio.to_thread(backup,live,snapshot)
            checked=verify(snapshot,saved['sha256'])
            restored=restore(snapshot,new,saved['sha256'])
            assert saved==checked==restored
            await asyncio.sleep(30)
            source=status(db)
        finally:
            task.cancel()
            try:await task
            except asyncio.CancelledError:pass
    with archive(new) as db:
        baseline=status(db)
        assert baseline['beats']==saved['rows']['heartbeat']
        try:await asyncio.wait_for(record(db),210)
        except TimeoutError:pass
        after=status(db)
        result=dict(before=before,snapshot=saved,source=source,recovered=after,after=health(new))
        Path('rehearsal.json').write_text(json.dumps(result,indent=2)+'\n')
        assert baseline['beats'] and after['beats']>baseline['beats']
        assert after['connections']>baseline['connections'] and 'gap' in result['after']['issues']
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        asyncio.run(test(Path(d)))
