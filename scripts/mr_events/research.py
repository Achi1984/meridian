import json
from urllib.request import Request, urlopen

URLS = {
    "help": "https://www.okx.com/help/category/announcements",
    "binance": "https://www.binance.com/bapi/composite/v1/public/cms/article/list/query?type=1&pageNo=1&pageSize=10&catalogId=48",
    "llama": "https://api.llama.fi/emissions",
    "sui": "https://sui-circulation.suiexplorer.com/api/sui_circulation",
    "okxus": "https://us.okx.com/api/v5/support/announcements",
    "spot": "https://api.exchange.coinbase.com/products",
    "okx": "https://www.okx.com/api/v5/support/announcements",
    "calendar": "https://tokenunlocks.org/api/unlocks.json",
    "supply": "https://tokenunlocks.org/api/tokens.json",
    "changes": "https://tokenunlocks.org/api/supply-events.json",
}


def fetch(url):
    with urlopen(Request(url, headers={"User-Agent":"MeridianResearch/1.0", "Accept":"application/json", "Accept-Language": "en-US"}), timeout=8) as res:
        return json.loads(res.read(32_000_000))


if __name__ == "__main__":
    for key, url in URLS.items():
        try:
            data = fetch(url)
            print(key, len(data), repr(data)[:1050])
        except Exception as exc:
            print(key, repr(exc))
