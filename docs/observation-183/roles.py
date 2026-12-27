"""Linux/bubblewrap synthetic mount tests only. No inputs or persistent state."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

# Only these freshly generated directories can be mounted in any child.
VIEWS = {
    "collector": (1201, ("inbox",), "inbox"),
    "monitor": (1202, ("status",), None),
    "developer": (1203, (), None),
    "bot": (1204, (), None),
    "reviewer_a": (1205, (), None),
    "reviewer_b": (1206, (), None),
    "recovery": (1207, ("backup", "anchor", "restore"), "restore"),
}
NET_GUARD = r'''
import os, sys
if os.readlink("/proc/self/ns/net") == sys.argv[1]:
    raise RuntimeError("network namespace unchanged")
with open("/proc/net/dev") as source:
    if [row.split(":")[0].strip() for row in source.readlines()[2:]] != ["lo"]:
        raise RuntimeError("unexpected network interface")
os.execv(sys.argv[2], sys.argv[2:])
'''

WORKER = r'''
import errno, os, sys, pathlib, subprocess, socket
P = pathlib.Path
role, uid = sys.argv[1:]
if os.getuid() != int(uid) or os.getgid() != int(uid):
    raise RuntimeError("namespace identity")
# UDP connect checks routing only. Never send a packet or use an external address.
for family, address in [(socket.AF_INET, "127.0.0.1"), (socket.AF_INET6, "::1")]:
    with socket.socket(family, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect((address, 1))
        except OSError as err:
            if err.errno not in (errno.ENETUNREACH, errno.EADDRNOTAVAIL):
                raise
        else:
            raise RuntimeError("loopback reachable")
def deny(op):
    try:
        op()
    except OSError as err:
        if err.errno in (errno.ENOENT, errno.EACCES, errno.EPERM, errno.EROFS, errno.EXDEV):
            return
        raise
    raise RuntimeError("unexpected access")

for name in "raw backup anchor status inbox restore".split():
    d = P("/vault") / name
    obj = d / "object"
    readable = (role == "monitor" and name == "status") or (
        role == "recovery" and name in ("anchor", "backup"))
    writable = (role, name) in (("collector", "inbox"), ("recovery", "restore"))
    if writable:
        # Empty staging area only. Never the immutable archive.
        if list(d.iterdir()):
            raise RuntimeError("not fresh")
        deny(lambda: os.link("/vault/raw/object", d / "alias"))
        continue
    if readable:
        if not obj.read_bytes():
            raise RuntimeError("missing positive control")
    else:
        deny(lambda: list(d.iterdir()))
        deny(obj.read_bytes)
    deny(lambda: obj.write_bytes(b"tamper"))
    deny(obj.unlink)
    deny(lambda: (d / "new").write_bytes(b"unexpected"))
    deny(lambda: os.link(obj, d / "alias"))
    deny(lambda: (d / "redirect").symlink_to(obj))
if role == "collector":
    with open("/vault/inbox/object", "xb") as f:
        f.write(b"SYNTHETIC-only")
elif role == "monitor":
    if P("/vault/status/object").read_bytes() != b"LOCKED":
        raise RuntimeError("status")
elif role == "recovery":
    b = P("/vault/backup/object")
    digest = subprocess.check_output(["/usr/bin/sha256sum", str(b)]).split()[0]
    if digest != P("/vault/anchor/object").read_bytes():
        sys.exit(42)
    with open("/vault/restore/object","xb") as f:
        f.write(b.read_bytes())
'''

def check(base, role, backup=None, expected=0):
    uid, views, writable = VIEWS[role]
    root = base / "empty" / role
    root.mkdir(exist_ok=True)
    for name in views:
        (root / name).mkdir(exist_ok=True)
    cmd = ["/usr/bin/unshare", "-Urn", "/usr/bin/python3", "-ISB", "-c",
           NET_GUARD, os.readlink("/proc/self/ns/net"), "/usr/bin/bwrap", "--unshare-user", "--unshare-pid", "--die-with-parent",
           "--clearenv", "--cap-drop", "ALL", "--uid", str(uid), "--gid", str(uid),
           "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib",
           "--symlink", "usr/lib64", "/lib64", "--symlink", "usr/bin", "/bin",
           "--ro-bind", str(root), "/vault"]
    for name in views:
        cmd.extend(["--bind" if name == writable else "--ro-bind", str(backup if name == "backup" else base/name), "/vault/"+name])
    result = subprocess.run(cmd + ["/usr/bin/python3", "-ISB", "-c", WORKER, role, str(uid)],
                            stdin=subprocess.DEVNULL, timeout=10)
    if result.returncode != expected:
        raise RuntimeError(f"{role} exit {result.returncode} expected {expected}")

def run():
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory(dir="/dev/shm") as other:
        base = Path(tmp)
        backup = Path(other) / "backup"
        corrupt = Path(other) / "corrupt"
        backup.mkdir()
        corrupt.mkdir()
        if base.stat().st_dev == backup.stat().st_dev:
            raise RuntimeError("same filesystem")
        for folder in "raw anchor status inbox restore empty".split():
            (base / folder).mkdir()
        def obj(name):
            return base / name / "object"
        sample = b"SYNTHETIC-only"
        digest = hashlib.sha256(sample).hexdigest().encode()
        obj("status").write_bytes(b"LOCKED")
        obj("anchor").write_bytes(digest)
        obj("raw").write_bytes(sample)
        (backup/"object").write_bytes(obj("raw").read_bytes())
        for role in VIEWS:
            if role != "recovery":
                check(base, role)
        if (obj("inbox").read_bytes() != sample or obj("raw").read_bytes() != sample
                or obj("status").read_bytes() != b"LOCKED"):
            raise RuntimeError("control")
        obj("raw").unlink()
        (corrupt/"object").write_bytes(b"changed")
        (corrupt/"receipt").write_text(hashlib.sha256(b"changed").hexdigest())
        check(base, "recovery", corrupt, 42)
        if obj("restore").exists():
            raise RuntimeError("corrupt recovery")
        check(base, "recovery", backup)
        if obj("restore").stat().st_dev == (backup/"object").stat().st_dev:
            raise RuntimeError("restore target on backup filesystem")
        if obj("restore").read_bytes() != sample or obj("anchor").read_bytes() != digest:
            raise RuntimeError("restore")
        return {"state":"LOCKED", "synthetic_mount_test":"PASS", "roles":len(VIEWS),
                "network_namespaces":"PASS", "distinct_filesystems":"PASS"}

if __name__ == "__main__":
    print(json.dumps(run()))
