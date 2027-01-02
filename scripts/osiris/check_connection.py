"""One manual GET. Set OSIRIS_API_KEY through the isolated job's secret store."""
import os
import time

from probe import check_time, evaluate, https_transport


def check(key, factory=https_transport, clock=lambda: time.time_ns() // 1000000):
    if not key or not key.startswith("osk_") or len(key) <= 4:
        return "KEY_MISSING_OR_INVALID"
    try:
        start = clock()
        check_time(start)
    except ValueError:
        return "TIME_LOCKED"
    try:
        status, payload = factory(key)(
            "https://osiristrader.com/api/v1/metrics/BTCUSDT?interval=5m")
    except Exception:
        return "REQUEST_OR_JSON_ERROR"
    if status != 200:
        return {401: "AUTH_FAILED", 403: "ACCESS_DENIED",
                429: "RATE_LIMITED"}.get(status, "HTTP_ERROR")
    try:
        now = clock()
        if not 0 <= now - start <= 90000:
            return "CLOCK_OR_DELAY_ERROR"
        result = evaluate(payload, "BTCUSDT", now)
    except Exception:
        return "HTTP_200_SCHEMA_OR_TIME_ERROR"
    return "HTTP_200 " + " ".join(
        name + ("_INCOMPLETE" if result[name] is None else "_READY")
        for name in ("OS01", "OS02"))


if __name__ == "__main__":
    result = check(os.environ.get("OSIRIS_API_KEY"))
    print(result)
    raise SystemExit(0 if result == "HTTP_200 OS01_READY OS02_READY" else 1)
