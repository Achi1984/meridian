"""ECO174. Offline contract for a separately administered checkpoint service.
Only a synthetic in-memory authority is supplied. No production integration.
"""
import json,sys,sqlite3
from pathlib import Path
from contextlib import closing
from threading import Lock
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/k) for k in ('end170','eco166-170')]
from safe import digest,need,transact
class FixtureAuthority:
    def __init__(self):
        self._states={}
        self._lock=Lock()
    def register(self,scope,first):
        with self._lock:
            need(scope and scope not in self._states and first[0]==0,'scope')
            self._states[scope]=first
    def latest(self,scope):
        with self._lock:return self._states[scope]
    def advance(self,scope,prior,new):
        with self._lock:
            need(self._states.get(scope)==prior and new[0]==prior[0]+1 and new[1]!=prior[1],'stale')
            self._states[scope]=new

def read_local(path,witness):
    with closing(sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)) as db:
        db.execute('ATTACH DATABASE ? AS w',(Path(witness).resolve().as_uri()+'?mode=ro',))
        db.execute('BEGIN')
        (body,n,pin),=db.execute('SELECT s.body,c.count,c.pin FROM main.simulation s CROSS JOIN w.checkpoint c WHERE s.id=1 AND c.id=1')
        need(digest(body)==pin and len(json.loads(body)['events'])==n,'local mismatch')
        return n,pin

def simulate(path,witness,scope,authority,event,marks,age):
    """Stop on divergence. A service failure after local write requires reconciliation."""
    try:
        prior=authority.latest(scope)
        need(read_local(path,witness)==prior,'rollback or incomplete checkpoint')
        pin=transact(path,witness,prior[1],event,marks,age)
        need(pin!=prior[1],'already applied')
        after=read_local(path,witness)
        need(after==(prior[0]+1,pin),'unexpected state')
        authority.advance(scope,prior,after)
        need(authority.latest(scope)==after==read_local(path,witness),'gap')
        return dict(consistent=True,orders=False)
    except (OSError,ValueError,TypeError,KeyError,AttributeError,sqlite3.Error,OverflowError):
        return dict(consistent=False,orders=False)
