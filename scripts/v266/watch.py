"""Start only the existing 20261220 paper run. Run as UID 10001."""
import contextlib, io, os, time
from pathlib import Path
import resume

def watch():
    if os.getuid() != 10001 or os.getgid() != 10001:
        raise SystemExit('unexpected paper user')
    os.chdir(Path(__file__).resolve().parent)
    os.umask(0o077)
    with open('watch.lock','a') as guard:
        if not resume.take(guard):
            raise SystemExit('already supervised')
        try:
            import subprocess, sys
            subprocess.Popen([sys.executable,"-IBu","heartbeat266.py"],stdin=subprocess.DEVNULL,close_fds=True)
        except Exception as e:
            print("V266PULSE ERROR",type(e).__name__,flush=True)
        while True:
            try:
                with contextlib.redirect_stdout(io.StringIO()) as log:
                    resume.main()
                if log.getvalue().startswith("resumed"):
                    print("V2-V5",log.getvalue().strip(),flush=True)
            except Exception as exc:
                print('V2-V5 recovery deferred',type(exc).__name__,str(exc)[:160],flush=True)
            try:
                while os.waitpid(-1,os.WNOHANG)[0]:
                    pass
            except ChildProcessError:
                pass
            time.sleep(30)

if __name__=='__main__':
    watch()
