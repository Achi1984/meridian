import os, subprocess, sys, tempfile, time, unittest
from pathlib import Path
from unittest.mock import patch
import watch

class Watch(unittest.TestCase):
    def test_uid(self):
        with patch.object(watch.os,'getuid',return_value=0),self.assertRaises(SystemExit):
            watch.watch()

    def test_start_retry_and_singleton(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td)
            src=Path(__file__).with_name('watch.py').read_text()
            (d/'watch.py').write_text(src.replace('!= 10001','!= %s'%os.getuid(),1)
                .replace('!= 10001','!= %s'%os.getgid()).replace('sleep(30)','sleep(.1)'))
            (d/'resume.py').write_text("""from pathlib import Path
import fcntl
def take(f):
    try:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        return True
    except BlockingIOError:
        return False
def main():
    with open('calls','a') as f: f.write('x')
    if not Path('ready').exists(): raise ValueError('not ready')
    Path('started').touch()
    print('resumed test')
""")
            cmd=[sys.executable,'-Bu',str(d/'watch.py')]
            p=subprocess.Popen(cmd,stdout=subprocess.PIPE,text=True)
            try:
                def wait(name):
                    for i in range(100):
                        if (d/name).exists(): return
                        time.sleep(.025)
                    self.fail(name)
                wait('calls')
                self.assertFalse((d/'started').exists())
                result=subprocess.run(cmd,capture_output=True,text=True,timeout=3)
                self.assertIn('already supervised',result.stderr)
                (d/'ready').touch()
                wait('started')
                self.assertGreaterEqual((d/'calls').stat().st_size,2)
            finally:
                p.terminate()
                p.communicate(timeout=3)
