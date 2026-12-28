"""ECO154. Isolated snapshot gate, no live database or broker."""
import hashlib,json,sqlite3,sys
from pathlib import Path
from contextlib import closing
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'end145'),str(root/'eco141-145')]
from budget import Pool,Request,need
def replay(raw,pin,limits):
    need(hashlib.sha256(raw).hexdigest()==pin,'archive mismatch')
    archive=json.loads(raw)
    need(archive['limits']==list(limits) and archive['count']==len(archive['events'])>0,'coverage')
    ref=Pool(':memory:',*limits)
    try:
        for ev in archive['events']:
            if 'request' in ev:ev['request']=Request(**ev['request'])
            need(ref.apply(**ev),'duplicate')
        return ref
    except Exception:
        ref.close()
        raise

def compare(db,ref):
    db.execute('BEGIN')
    try:
        need(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)],'integrity')
        for table in ('limits145','orders145','charges145','messages145'):
            sql='SELECT * FROM '+table+' ORDER BY id'
            need(db.execute(sql).fetchall()==ref.db.execute(sql).fetchall(),table)
    finally:db.rollback()

def inspect(path,raw,pin,limits,candidate):
    # A decision applies solely to the snapshot. No mutation or order.
    try:
        with closing(replay(raw,pin,limits)) as ref:
            with closing(sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)) as db:
                compare(db,ref)
            need(candidate['action']=='reserve' and ref.apply(**candidate),'new reservation required')
            return {'offline_fit':True,'remaining':ref.state()['remaining'],'release':False}
    except (ValueError,TypeError,KeyError,AttributeError,sqlite3.Error,OSError,OverflowError) as err:
        return {'offline_fit':False,'reason':str(err),'release':False}

def restore(new_path,raw,pin,limits):
    with closing(replay(raw,pin,limits)) as ref:
        with open(new_path,'xb'):pass
        with closing(sqlite3.connect(new_path)) as db:
            ref.db.backup(db)
            compare(db,ref)
