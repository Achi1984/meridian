"""Private service port. Expose only the worker's atomic paper snapshot."""

import gzip
import json
import os
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from ipaddress import ip_address, ip_network
from threading import Thread

MAX_BYTES = 65536
PRIVATE = tuple(
    ip_network(n)
    for n in (
        "127.0.0.0/8",
        "10.0.0.0/8",
        "192.168.0.0/16",
        "172.16.0.0/12",
        "100.64.0.0/10",
    )
)
BOT_FIELDS = [
    "id",
    "equity",
    "realized",
    "open_pnl",
    "fees",
    "slippage",
    "spread",
    "funding",
    "trades",
    "wins",
    "drawdown",
    "state",
    "valid",
    "signals",
    "rejected",
]
POSITION_FIELDS = ["symbol", "side", "qty", "entry", "mark", "stop", "target", "ts"]


def fields(row, names):
    return {key: row[key] for key in names.split()}


def paper_extras(data, result):
    if "gapStats" in data:
        try:
            stats = fields(data["gapStats"], "last missed max events24h missed24h")
            if all(type(v) is int or (k == "last" and v is None) for k, v in stats.items()):
                result["gapStats"] = stats
        except (KeyError, TypeError):
            pass
    try:
        s = data["sentinel"]
        if s["mode"] != "paper" or s["asof"] != data["asof"]:
            return
        view = fields(s, "version mode start asof state window gaps signals approved rejected "
                         "vetoes equity net trades wins")
        view["open"] = fields(s["open"], "symbol side entry ts") if s["open"] else None
        view["shadow"] = fields(s["shadow"], "trades wins net open skipped")
        view["recent"] = [fields(r, "ts symbol side score decision reason") for r in s["recent"][:5]]
        if data.get("error"):
            view["state"] = "Datenstopp"
        rows = [view["shadow"], view["open"] or {}, *view["recent"]]
        if any(isinstance(v, (list, dict)) for row in rows for v in row.values()):
            return
        if any(isinstance(v, (list, dict)) for k, v in view.items() if k not in ("open","shadow","recent")):
            return
        if len(json.dumps(view, allow_nan=False)) < 10000:
            result["sentinel"] = view
    except (KeyError, TypeError, ValueError):
        return


def maker_view(data):
    m = data["maker"]
    if m["asof"] != data["asof"] or m["mode"] != "paper" or m["version"] != 1:
        return None
    row = fields(m, "version mode start asof state window equity net fees trades wins orders "
                    "filled partial expired cancelled adverse sampled takerNet takerTrades")
    def scalar(values):
        return all(type(v) in (str, int, float) for v in values.values())
    if not scalar(row):
        return None
    for key, names in (("order", "symbol side price qty until"),
                       ("position", "symbol side entry qty ts")):
        row[key] = None if m[key] is None else fields(m[key], names)
        if row[key] is not None and not scalar(row[key]):
            return None
    if data.get("error"):
        row["state"] = "Datenstopp"
    try:
        v = fields(m["depth"], "version asof start state net realized baseRealized fees trades "
                   "wins partialExits reduced skipped filled qty symbol side baseMarked")
        if (v["asof"] == row["asof"] and v["start"] == row["start"] and
                all(x is None or type(x) in (str,int,float,bool) for x in v.values())
                and len(json.dumps(v,allow_nan=False)) < 1200):
            if data.get("error"):
                v.update(state="Datenstopp", net=None)
            row["depth"] = v
    except (KeyError, TypeError, ValueError):
        pass
    return row if len(json.dumps(row, allow_nan=False)) < 4096 else None


def project(raw):
    data = json.loads(raw)
    result = {k: data[k] for k in ("asof", "mode", "seconds", "gaps", "window")}
    if data["mode"] != "paper" or data["asof"] is None:
        raise ValueError("unavailable")
    if data.get("error"):
        result["error"] = "Datenstopp"
    paper_extras(data, result)
    try:
        if maker := maker_view(data):
            result["maker"] = maker
    except (KeyError, TypeError, ValueError):
        pass
    result["bots"] = []
    for row in data["bots"]:
        b = {k: row[k] for k in BOT_FIELDS}
        pos = row["position"]
        b["position"] = {k: pos[k] for k in POSITION_FIELDS} if pos else None
        result["bots"].append(b)
    return json.dumps(result, separators=(",", ":"), allow_nan=False).encode()


class InternalHTTPServer(HTTPServer):
    def verify_request(self, request, client_address):
        return any(ip_address(client_address[0]) in network for network in PRIVATE)


@contextmanager
def status_server(directory, host="0.0.0.0", port=8080):
    snapshot = directory / "status.json"

    class Status(BaseHTTPRequestHandler):
        timeout = 2

        def log_message(self, *_):
            pass  # Don't duplicate dashboard polling in the trading logs.

        def do_GET(self):
            if self.path != "/status.json":
                self.send_error(404)
                return
            try:
                # The writer replaces the file atomically. Read a single inode.
                with os.fdopen(
                    os.open(snapshot, os.O_RDONLY | os.O_NOFOLLOW), "rb"
                ) as f:
                    body = f.read(MAX_BYTES + 1)
            except OSError:
                self.send_error(503)
                return
            if not body or len(body) > MAX_BYTES:
                self.send_error(503)
                return
            try:
                body = project(body)
            except (TypeError, KeyError, ValueError):
                self.send_error(503)
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "private, no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Vary", "Accept-Encoding")
            if "gzip" in self.headers.get("Accept-Encoding", "").lower().split(", "):
                body = gzip.compress(body, compresslevel=1)
                self.send_header("Content-Encoding", "gzip")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            try:
                self.wfile.write(body)
            except (TimeoutError, ConnectionError):
                return

    # One thread, no SQLite access, no port on the standalone replay runner.
    with InternalHTTPServer((host, port), Status) as server:
        thread = Thread(target=server.serve_forever, args=(0.1,), daemon=True)
        thread.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            thread.join()
