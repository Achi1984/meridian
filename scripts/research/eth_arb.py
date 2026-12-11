"""Read-only Ethereum mainnet forward sample. All PnL arithmetic is integer wei."""
import concurrent.futures
import json
import os
import time
import urllib.request

WETH = "c02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"
USDC = "a0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"
QUOTER = "0x61ffe014ba17989e743c5f6cb21bf9697530b21e"
INPUT = 30_000_000_000_000_000
# Fixed model for a single atomic two-hop execution including ETH wrapping/unwrapping.
GAS_UNITS = 300_000
TIP_WEI = 1_000_000_000


def rpc(url, method, params):
    body = json.dumps(dict(jsonrpc="2.0", id=1, method=method, params=params)).encode()
    request = urllib.request.Request(url, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=12) as response:
        payload = json.load(response)
    if payload.get("result") is None:
        raise ValueError(f"{method} returned no result: {payload.get('error')}")
    return payload["result"]


def quote(url, block_hash, token_in, token_out, amount, fee):
    args = [int(token_in, 16), int(token_out, 16), amount, fee, 0]
    data = "0xc6a5026a" + "".join(f"{word:064x}" for word in args)
    value = rpc(url, "eth_call", [{"to": QUOTER, "data": data},
                                  {"blockHash": block_hash, "requireCanonical": True}])
    if len(value) != 258 or int(value[2:66], 16) <= 0:
        raise ValueError("Invalid QuoterV2 quote")
    return int(value[2:66], 16)


def snapshot(url, block):
    gas = GAS_UNITS * (int(block["baseFeePerGas"], 16) + TIP_WEI)

    def route(fees):
        first, second = fees
        usdc = quote(url, block["hash"], WETH, USDC, INPUT, first)
        weth = quote(url, block["hash"], USDC, WETH, usdc, second)
        return dict(feeTiers=list(fees), usdcMicro=usdc, returnWei=str(weth),
                    modeledNetWei=str(weth - INPUT - gas))

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        routes = list(pool.map(route, [(100, 500), (500, 100)]))
    return dict(block=int(block["number"], 16), hash=block["hash"], timestamp=int(block["timestamp"], 16),
                baseFeeWei=block["baseFeePerGas"], modeledGasWei=str(gas), routes=routes)


def sample(url):
    if int(rpc(url, "eth_chainId", []), 16) != 1:
        raise ValueError("Expected Ethereum mainnet")
    def block(tag):
        return rpc(url, "eth_getBlockByNumber", [tag, False])

    signal = snapshot(url, block("latest"))
    # Discard stale signals that were already overtaken while collecting quotes.
    if block("latest")["hash"] != signal["hash"]:
        raise ValueError("Signal overtaken during quote collection")
    for _ in range(45):
        time.sleep(2)
        if int(rpc(url, "eth_blockNumber", []), 16) > signal["block"]:
            break
    following = block(hex(signal["block"] + 1))
    if following["parentHash"] != signal["hash"]:
        raise ValueError("Signal block reorganized")
    result = snapshot(url, following)
    if block(following["number"])["hash"] != following["hash"]:
        raise ValueError("Following block reorganized")
    return dict(inputWei=str(INPUT), gasUnits=GAS_UNITS, tipWei=str(TIP_WEI),
                signal=signal, nextBlock=result)


if __name__ == "__main__":
    for endpoint in ["https://ethereum-rpc.publicnode.com", "https://eth.drpc.org", "https://eth.llamarpc.com"]:
        try:
            observation = sample(endpoint)
        except (ValueError, OSError) as exc:
            print(f"{endpoint}: {exc}", flush=True)
            continue
        with open("eth-usdc-arbitrage.json", "w") as journal:
            json.dump(observation, journal, indent=2)
        summary = os.environ.get("GITHUB_STEP_SUMMARY")
        for before, after in zip(observation["signal"]["routes"], observation["nextBlock"]["routes"]):
            line = (f"Pools {after['feeTiers']}, blocks {observation['signal']['block']} → "
                    f"{observation['nextBlock']['block']}, modeled net wei "
                    f"{before['modeledNetWei']} → {after['modeledNetWei']}")
            print(line)
            if summary:
                with open(summary, "a") as out:
                    print(line + "\n", file=out)
        break
    else:
        raise SystemExit("No complete canonical forward sample")
