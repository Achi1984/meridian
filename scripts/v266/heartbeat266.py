import os, json, time, fcntl
from pathlib import Path


def sample():
    s = json.loads(Path("status.json").read_text())
    c = json.loads(Path("checkpoint.json").read_text())
    b = c["base"]
    levels = {"V2":None,"V3":0.5,"V4":0.3,"V5":0.75}
    a = s["accounts"]
    t = s["asof"]
    now = int(time.time())
    cursors = [b["depth_test"]["last"]] + [c[k]["last"] for k in ("V3","V4","V5")]
    if not (s["mode"] == "paper" and s["start"] == b["start"] == 1797800167 and
            set(a) == set(levels) and all(a[k]["arm"] == k and a[k]["initial"] == 1000 and
            a[k]["threshold"] == v for k,v in levels.items()) and
            all(type(x) is int for x in [t,s["reported"],s["missing"],*cursors]) and
            b["asof"] == t and cursors == [t]*4 and 0 <= now-t < 180 and
            t <= s["reported"] <= now and s["missing"] >= 0):
        raise ValueError("invalid")
    return [now,t,*cursors,s["missing"]]


if __name__ == "__main__":
    if os.getuid() != 10001:
        raise SystemExit(1)
    os.chdir(Path(__file__).resolve().parent)
    os.umask(0o077)
    guard = open("heartbeat266.lock","a")
    fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
    while True:
        for attempt in range(2):
            try:
                print("V266PULSE",*sample(),flush=True)
                break
            except Exception as e:
                if attempt:
                    print("V266PULSE ERROR",type(e).__name__,flush=True)
                else:
                    time.sleep(2)
        time.sleep(60)
