"""Maintenance-only worker adapter. Isolate recurring checkpoint cost from the feed."""
import logging, os, subprocess, sys, time
from legacy_recovery import Protected, STORE, valid, save

class Runtime(Protected):
    def __init__(self,db,folder=STORE):
        super().__init__(db,folder)
        self.guard.close()
        self.process=None
        self.retry=0
        self.monitor()

    def monitor(self):
        if self.process is not None and self.process.poll() is None:
            return
        now=time.monotonic()
        if now<self.retry:
            return
        self.retry=now+60
        if self.process is not None:
            logging.error('legacy snapshot process exited, retrying')
        try:
            self.process=subprocess.Popen(
                [sys.executable,'-Bu',str(self.folder/'legacy_recovery.py')],
                env={'PYTHONPATH':os.environ.get('PYTHONPATH','')},
                stdin=subprocess.DEVNULL,close_fds=True)
        except OSError:
            logging.exception('legacy snapshot process unavailable')

    def observe(self,group):
        self.f.observe(group)
        self.monitor()
        if self.failed:
            return
        try:
            self.v.observe(group)
            t=group[0]['ts']
            valid(self.state,t)
        except Exception:
            self.failed=True
            logging.exception('legacy observer mismatch')
            return
        if t-self.saved>=60:
            self.saved=t
            try:
                row=self.v.summary()
                row.update(mode='paper',historicalThrough=self.historical,reportedAt=int(time.time()),tapeLagSeconds=max(0,int(time.time())-t))
                save(self.out,row)
            except Exception:
                logging.exception('legacy V3 status unavailable')
