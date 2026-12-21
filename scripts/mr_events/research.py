import json
from urllib.request import Request, urlopen

URLS = {
    "okx": "https://www.okx.com/api/v5/support/announcements",
    "calendar": "https://tokenunlocks.org/api/unlocks.json",
    "supply": "https://tokenunlocks.org/api/tokens.json",
    "changes": "https://tokenunlocks.org/api/supply-events.json",
}


def fetch(url):
    with urlopen(Request(url, headers={"Accept-Language": "en-US"}), timeout=20) as res:
        return json.loads(res.read(32_000_000))


if __name__ == "__main__":
    for key, url in URLS.items():
        try:
            data = fetch(url)
            print(key, len(data), repr(data)[:1050])
        except Exception as exc:
            print(key, repr(exc))
