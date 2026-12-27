"""Private synthetic rehearsal. No live input path and no network."""
from contextlib import contextmanager
import hashlib
import json
import os
import stat
from multiprocessing import get_context
from pathlib import Path
import tempfile

import blind

EXPECTED = bytes.fromhex("8ca66ca4a38617444466cbef9e36e790aae393942131cf7ef4f79a0e4326fed9")
OK = dict(state="LOCKED", integrity="OK", coverage="OK", timeliness="OK")
FAIL = dict(state="LOCKED", integrity="FAIL", coverage="UNKNOWN", timeliness="UNKNOWN")
ACTIONS = {"custodian": {"seal", "restore"}, "monitor": {"health"},
           "developer": set(), "bot": set(), "reviewer_a": set(), "reviewer_b": set()}


def _day():
    blind.require_locked()
    with blind.simulation() as box:
        rows = blind.fixture()
        for row in rows:
            box.append(row)
        box.seal()
        if box.health() != OK:
            raise ValueError("fixture failed")
        return b"".join(blind.encode(r)+b"\n" for r in rows)


def _matches(path, receipt):
    if type(receipt) is not bytes or receipt!=EXPECTED:
        return False
    try:
        fd=os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd,"rb") as stream:
            meta=os.fstat(fd)
            return (stat.S_ISREG(meta.st_mode) and meta.st_nlink==1 and
                    stat.S_IMODE(meta.st_mode)==0o400 and
                    hashlib.sha256(stream.read()).digest()==EXPECTED)
    except OSError:
        return False


def _worker(pipe, folder, receipt, role):
    # Role is assigned by the parent before launch, never supplied in a command.
    try:
        blind.require_locked()
        if folder is not None:
            primary, backup = (Path(folder)/f for f in ("primary","backup"))
        while True:
            command = pipe.recv_bytes(16)
            if command == b"quit":
                return
            action = command.decode("ascii")
            if action not in ACTIONS.get(role, set()):
                pipe.send_bytes(b"DENIED")
                continue
            if action == "seal":
                if receipt is not None:
                    pipe.send_bytes(b"DENIED")
                    continue
                raw = _day()
                if hashlib.sha256(raw).digest()!=EXPECTED:
                    raise ValueError("unexpected fixture")
                for path in (primary,backup):
                    with path.open("xb") as f:
                        f.write(raw)
                    path.chmod(0o400)
                receipt = hashlib.sha256(raw).digest()
                pipe.send_bytes(receipt)
            elif action == "restore":
                if primary.exists() or primary.is_symlink() or not _matches(backup,receipt):
                    pipe.send_bytes(b"DENIED")
                    continue
                with primary.open("xb") as f:
                    f.write(backup.read_bytes())
                primary.chmod(0o400)
                if not _matches(primary,receipt):
                    raise ValueError("restoration failed")
                pipe.send_bytes(b"RESTORED")
            elif action == "health":
                valid = all(_matches(p,receipt) for p in (primary,backup))
                pipe.send_bytes(blind.encode(OK if valid else FAIL))
    except (OSError, EOFError, ValueError):
        return
    finally:
        pipe.close()


@contextmanager
def _session(folder,receipt,role):
    context = get_context("spawn")
    local, remote = context.Pipe()
    if role not in ("custodian","monitor"):
        folder,receipt=None,None
    child = context.Process(target=_worker,args=(remote,folder,receipt,role))
    child.start()
    remote.close()
    try:
        def request(command):
            if type(command) is not str or not command.isascii() or len(command)>16:
                raise PermissionError("LOCKED")
            local.send_bytes(command.encode('ascii'))
            if not local.poll(10):
                raise TimeoutError("no technical receipt")
            reply=local.recv_bytes(128)
            if reply==b"DENIED":
                raise PermissionError("LOCKED")
            return reply
        yield request
    finally:
        try:
            local.send_bytes(b"quit")
        except OSError:
            pass
        local.close()
        child.join(3)
        if child.is_alive():
            child.terminate()
            child.join()


def monitor(folder,receipt):
    try:
        with _session(folder,receipt,'monitor') as request:
            raw=request("health")
            return OK.copy() if raw==blind.encode(OK) else FAIL.copy()
    except (OSError, EOFError, ValueError, TimeoutError):
        return FAIL.copy()


def rehearsal():
    with tempfile.TemporaryDirectory() as folder:
        with _session(folder,None,'custodian') as write:
            receipt=write('seal')
        if monitor(folder,receipt)!=OK:
            raise ValueError('seal failed')
        # Fault injection on a newly generated dummy file only.
        (Path(folder)/'primary').unlink()
        if monitor(folder,receipt)!=FAIL:
            raise ValueError('missing object not detected')
        with _session(folder,receipt,'custodian') as recover:
            if recover('restore')!=b'RESTORED':
                raise ValueError('restore failed')
        return monitor(folder,receipt)


if __name__=="__main__":
    print(json.dumps(rehearsal(),sort_keys=True))
